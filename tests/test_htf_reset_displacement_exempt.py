"""htf_reset_exempt_displacement gates whether an HTF-window flip resets DISPLACEMENT.

False must reproduce the prior rule exactly. True removes only the HTF reset for DISPLACEMENT: the
state stays subject to the retrace and extension resets, and no other state's rule changes.
"""
from __future__ import annotations

import pytest

from config_layer.crt_transition_ops import evaluate_setup_reset

_RULE = dict(
    has_active_range=True, trade_live=False, state_name="DISPLACEMENT",
    current_clock_id="H2", range_clock_id="H1",
    htf_reset_exempt_sweep=False, htf_reset_exempt_displacement=False,
    direction=1, close=108.0, disp_open=100.0, disp_close=110.0, sweep_price=99.0,
    retrace_reset_pct=0.5, extension_reset_fib=1.618,
)


def _reset(**over):
    return evaluate_setup_reset(**{**_RULE, **over})


def test_flag_off_resets_displacement_on_flip():
    fired, reason = _reset()
    assert fired is True and reason.startswith("HTF changed")


def test_flag_on_survives_flip_when_setup_is_intact():
    assert _reset(htf_reset_exempt_displacement=True) == (False, "")


def test_flag_on_still_resets_on_retrace_after_flip():
    # close 104 retraces 60% of the 100 -> 110 displacement.
    fired, reason = _reset(htf_reset_exempt_displacement=True, close=104.0)
    assert fired is True and "retrace" in reason


def test_flag_on_still_resets_on_extension_after_flip():
    # 1.618 x |110 - 99| = 17.8 above the sweep price of 99.
    fired, reason = _reset(htf_reset_exempt_displacement=True, close=117.0)
    assert fired is True and "extension" in reason


@pytest.mark.parametrize("flag", [False, True])
def test_same_clock_rule_is_unchanged(flag):
    assert _reset(htf_reset_exempt_displacement=flag, current_clock_id="H1") == (False, "")
    fired, reason = _reset(htf_reset_exempt_displacement=flag, current_clock_id="H1", close=104.0)
    assert fired is True and "retrace" in reason


@pytest.mark.parametrize("state", ["RANGE", "SWEEP", "SHADOW_PENDING"])
def test_flag_does_not_touch_other_states(state):
    fired, reason = _reset(htf_reset_exempt_displacement=True, state_name=state)
    assert fired is True and reason.startswith("HTF changed")


@pytest.mark.parametrize("state", ["EXPANSION", "RETEST"])
@pytest.mark.parametrize("flag", [False, True])
def test_expansion_and_retest_stay_fully_protected(state, flag):
    # Protected from every reset: this close would otherwise be a retrace reset.
    assert _reset(htf_reset_exempt_displacement=flag, state_name=state, close=104.0) == (False, "")


def test_live_trade_is_never_reset():
    assert _reset(htf_reset_exempt_displacement=True, trade_live=True, close=104.0) == (False, "")


def test_engine_kwarg_reaches_the_rule():
    from tests.helpers.crt_config import crt_config_for_test, crt_engine_for_test

    eng = crt_engine_for_test(crt_config_for_test(), htf_reset_exempt_displacement=True)
    assert eng.reset_lg.htf_reset_exempt_displacement is True
    assert crt_engine_for_test(crt_config_for_test()).reset_lg.htf_reset_exempt_displacement is False


def test_crtconfig_has_no_new_field():
    from config_layer.state_identity import CRTConfig

    assert not hasattr(CRTConfig, "htf_reset_exempt_displacement")


def test_active_config_declares_the_flag_off():
    from config_layer.production_config import get_prod_section

    assert get_prod_section("backtest")["htf_reset_exempt_displacement"] is False
