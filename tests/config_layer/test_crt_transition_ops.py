"""config_layer.crt_transition_ops — the shared CRT structural checks (CH-crt-combined-constructor B1).

Each op was extracted from crt_engine_v2; these floors pin its order, boundaries and failure
reasons so a later caller (resolver, combined constructor) cannot quietly get a different rule.
Engine parity on a real corpus is checked separately (BTCUSD M15 H4-clock baseline).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "src"))

from config_layer import crt_transition_ops as ops  # noqa: E402

_DISP = dict(  # a LONG bar that passes every displacement check
    direction=1, open_=100.0, close=110.0, body_ratio=0.8, candle_range=12.0,
    sweep_price=99.0, current_index=10, sweep_index=8, atr_abs=5.0,
    atr_min_displacement=1.0, max_sweep_age_candles=3, body_ratio_min=0.6,
    atr_multiplier_min=2.0,
)


def _disp(**over):
    return ops.evaluate_sweep_to_displacement(**{**_DISP, **over})


# ── SWEEP -> DISPLACEMENT ──────────────────────────────────────────────────────────────────

def test_displacement_passes_and_reports_move():
    r = _disp()
    assert r.passed and r.move == 10.0 and r.min_move == 5.0 and r.sweep_age == 2


def test_displacement_direction_none_fails_first():
    assert _disp(direction=0, close=90.0).failure_reason == ops.FAIL_DIRECTION_NONE


@pytest.mark.parametrize("direction,open_,close,reason", [
    (1, 100.0, 100.0, ops.FAIL_LONG_NOT_BULLISH),     # doji is not bullish
    (1, 100.0, 95.0, ops.FAIL_LONG_NOT_BULLISH),
    (-1, 100.0, 100.0, ops.FAIL_SHORT_NOT_BEARISH),
    (-1, 100.0, 105.0, ops.FAIL_SHORT_NOT_BEARISH),
])
def test_displacement_body_direction(direction, open_, close, reason):
    assert _disp(direction=direction, open_=open_, close=close,
                 sweep_price=None).failure_reason == reason


def test_displacement_must_clear_the_swept_level():
    assert _disp(close=99.0, open_=90.0).failure_reason == ops.FAIL_LONG_NOT_ABOVE_SWEEP
    assert _disp(direction=-1, open_=120.0, close=101.0, sweep_price=101.0
                 ).failure_reason == ops.FAIL_SHORT_NOT_BELOW_SWEEP


def test_displacement_without_sweep_skips_away_and_age_checks():
    r = _disp(sweep_price=None, sweep_index=None, close=101.0, open_=90.0)
    assert r.passed and r.sweep_age is None


def test_displacement_move_boundary_is_inclusive():
    assert _disp(close=105.0).failure_reason is not ops.FAIL_MOVE_BELOW_ATR_MIN  # move == min
    assert _disp(close=104.9).failure_reason == ops.FAIL_MOVE_BELOW_ATR_MIN


def test_sweep_age_is_strictly_greater_than():
    assert _disp(current_index=11, sweep_index=8).passed                 # age == max
    assert _disp(current_index=12, sweep_index=8).failure_reason == ops.FAIL_SWEEP_EXPIRED
    assert ops.sweep_age_exceeded(12, 8, 3) and not ops.sweep_age_exceeded(11, 8, 3)


def test_displacement_order_move_before_age_before_body():
    # move fails AND sweep is stale AND body is weak -> the move reason wins
    r = _disp(close=101.0, current_index=20, body_ratio=0.1)
    assert r.failure_reason == ops.FAIL_MOVE_BELOW_ATR_MIN
    r = _disp(current_index=20, body_ratio=0.1)
    assert r.failure_reason == ops.FAIL_SWEEP_EXPIRED
    assert _disp(body_ratio=0.1).failure_reason == ops.FAIL_BODY_RATIO_BELOW_MIN


def test_wick_check_needs_positive_atr():
    assert _disp(candle_range=9.9).failure_reason == ops.FAIL_WICK_BELOW_ATR_MULT
    assert _disp(candle_range=10.0).passed
    # atr 0: the move floor is 0 and the wick check is skipped (engine semantics)
    assert _disp(atr_abs=0.0, candle_range=0.0).passed


# ── Setup resets ───────────────────────────────────────────────────────────────────────────

_RESET = dict(
    has_active_range=True, trade_live=False, state_name="DISPLACEMENT",
    current_clock_id="H1", range_clock_id="H1", htf_reset_exempt_sweep=False,
    htf_reset_exempt_displacement=False,
    direction=1, close=105.0, disp_open=100.0, disp_close=110.0, sweep_price=99.0,
    retrace_reset_pct=0.5, extension_reset_fib=1.618,
)


def _reset(**over):
    return ops.evaluate_setup_reset(**{**_RESET, **over})


def test_reset_needs_a_range_and_no_live_trade():
    assert _reset(has_active_range=False, close=0.0) == (False, "")
    assert _reset(trade_live=True, current_clock_id="H2") == (False, "")


@pytest.mark.parametrize("state", ["EXPANSION", "RETEST"])
def test_htf_flip_protects_expansion_and_retest_from_every_reset(state):
    # close=0 would be a retrace reset on the same clock; after the flip nothing fires
    assert _reset(state_name=state, current_clock_id="H2", close=0.0) == (False, "")
    assert _reset(state_name=state, close=0.0)[0] is True


def test_htf_flip_resets_other_states_and_sweep_unless_exempt():
    hit, why = _reset(current_clock_id="H2")
    assert hit and why == "HTF changed: H1 → H2"
    assert _reset(state_name="SWEEP", current_clock_id="H2")[0] is True
    assert _reset(state_name="SWEEP", current_clock_id="H2",
                  htf_reset_exempt_sweep=True) == (False, "")


def test_same_clock_falls_through_to_retrace_and_extension():
    # C5.4 / TRS-03 (2026-11-11): the move is sweep wick (99) -> displacement close (110) = 11 points,
    # and the breach is strict: half of it is 104.5, which does not reset; 104.49 does.
    assert _reset(close=104.49)[0] is True
    assert _reset(close=104.5) == (False, "")
    assert _reset(close=105.0) == (False, "")        # 0.5 of the 10-point body: no longer the rule
    assert _reset(close=200.0)[1].startswith("1.618 extension hit")


# ── Shadow memory ──────────────────────────────────────────────────────────────────────────

def test_shadow_ttl_skips_the_creating_bar_and_expires_at_zero():
    assert ops.shadow_ttl_tick(3, 7, 7) == (3, False)
    assert ops.shadow_ttl_tick(3, 8, 7) == (2, False)
    assert ops.shadow_ttl_tick(1, 9, 7) == (0, True)
    assert ops.shadow_ttl_tick(0, 9, 7) == (0, False)


def test_shadow_direction_match():
    assert ops.shadow_direction_matches(True, 1, 1)
    assert not ops.shadow_direction_matches(True, 1, -1)
    assert not ops.shadow_direction_matches(False, 1, 1)
    assert not ops.shadow_direction_matches(True, 0, 1)


# ── EXPANSION TTL ──────────────────────────────────────────────────────────────────────────

def test_expansion_ttl_engine_boundary_is_strict():
    kw = dict(age_hours=None, max_candles=10, max_hours=0.0)
    assert not ops.expansion_ttl_exceeded(age_candles=10, **kw)
    assert ops.expansion_ttl_exceeded(age_candles=11, **kw)


def test_expansion_ttl_legacy_research_boundary_is_inclusive():
    kw = dict(age_hours=None, max_candles=10, max_hours=0.0,
              boundary=ops.EXPIRY_GE_LEGACY_RESEARCH)
    assert ops.expansion_ttl_exceeded(age_candles=10, **kw)
    assert not ops.expansion_ttl_exceeded(age_candles=9, **kw)


def test_expansion_ttl_hours_and_disabled_limits():
    assert ops.expansion_ttl_exceeded(age_candles=0, age_hours=24.5, max_candles=0, max_hours=24.0)
    assert not ops.expansion_ttl_exceeded(age_candles=0, age_hours=24.0, max_candles=0,
                                          max_hours=24.0)
    assert not ops.expansion_ttl_exceeded(age_candles=999, age_hours=None, max_candles=0,
                                          max_hours=24.0)


def test_unknown_expiry_boundary_is_rejected():
    with pytest.raises(ValueError):
        ops.expansion_ttl_exceeded(age_candles=1, age_hours=None, max_candles=1, max_hours=0,
                                   boundary="ge")


# ── Registry ───────────────────────────────────────────────────────────────────────────────

def test_registry_is_closed_and_callable():
    assert all(k.startswith("op.") and callable(v) for k, v in ops.OPS.items())
    with pytest.raises(TypeError):
        ops.OPS["op.new"] = lambda: None  # type: ignore[index]
