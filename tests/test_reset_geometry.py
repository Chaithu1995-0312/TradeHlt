"""The ONE retrace / 1.618 extension reset rule (config_layer.reset_geometry, 2026-10-16).

Shared by ResetLogic.should_reset and CRTStateResolver. Floors:
  * the rule's arithmetic and reasons equal the engine's former inline code, every branch;
  * the resolver resets EXPANSION through it, keeps the HTF-flip protection, and counts it.
"""
from __future__ import annotations

import pytest

from config_layer.reset_geometry import evaluate_retrace_extension

PCT, FIB = 0.5, 1.618


def _old_engine(direction, close, disp_open, disp_close, sweep_price):
    """Verbatim arithmetic of ResetLogic.should_reset before the extraction."""
    if disp_open is not None:
        move = abs(disp_close - disp_open)
        retrace = 0.0
        if move > 0 and direction == 1 and close < disp_close:
            retrace = (disp_close - close) / move
        elif move > 0 and direction == -1 and close > disp_close:
            retrace = (close - disp_close) / move
        if retrace >= PCT:
            return True, f"50% retrace hit (retrace={retrace:.3f})"
    if sweep_price is not None and disp_open is not None:
        size = abs(disp_close - sweep_price) * FIB
        if direction == 1:
            lvl = sweep_price + size
            if close >= lvl:
                return True, f"1.618 extension hit @ {lvl:.5f}"
        else:
            lvl = sweep_price - size
            if close <= lvl:
                return True, f"1.618 extension hit @ {lvl:.5f}"
    return False, ""


@pytest.mark.parametrize("direction", [1, -1, 0])
@pytest.mark.parametrize("close", [95.0, 99.0, 100.0, 101.0, 102.5, 104.0, 108.0, 120.0])
@pytest.mark.parametrize("disp", [(98.0, 102.0), (102.0, 98.0), (100.0, 100.0), None])
@pytest.mark.parametrize("sweep_price", [96.0, 104.0, None])
def test_rule_equals_former_engine_code(direction, close, disp, sweep_price):
    o, c = disp if disp else (None, None)
    got = evaluate_retrace_extension(direction=direction, close=close, disp_open=o, disp_close=c,
                                     sweep_price=sweep_price, retrace_reset_pct=PCT,
                                     extension_reset_fib=FIB)
    assert got == _old_engine(direction, close, o, c, sweep_price)


def test_engine_calls_the_shared_rule():
    import inspect
    from config_layer import crt_engine_v2

    from config_layer import crt_transition_ops

    # B1 (CH-crt-combined-constructor): should_reset delegates the whole ordering to
    # crt_transition_ops.evaluate_setup_reset, which calls this rule. Was: the call sat
    # directly in should_reset.
    src = inspect.getsource(crt_engine_v2.ResetLogic.should_reset)
    rule = inspect.getsource(crt_transition_ops.evaluate_setup_reset)
    assert "evaluate_setup_reset(" in src
    assert "evaluate_retrace_extension(" in rule
    for text in (src, rule):
        assert "abs(disp.close - disp.open)" not in text      # no second copy left behind


def _resolver_in_expansion(direction=1):
    from features.crt_state_resolver import CRTStateResolver

    r = CRTStateResolver(instrument="XAUUSD")
    m = r._memory
    m.current_state = "EXPANSION"
    m.range_ready = True
    m.active_htf_id = m.range_htf_id = "H-1"
    m.displacement_direction = direction
    m.displacement_candle_open, m.displacement_candle_close = 100.0, 104.0   # bull body 4
    m.sweep_price = 99.0
    return r


def test_resolver_resets_expansion_on_retrace():
    r = _resolver_in_expansion()
    hit, why = r._setup_reset_hit({"close": 101.9})                          # retrace 0.525
    assert hit and why == "50% retrace hit (retrace=0.525)"
    assert r._setup_reset_hit({"close": 102.1}) == (False, "")              # retrace 0.475
    r._force_range_reset(why, kind="setup")
    assert r._memory.current_state == "RANGE"
    assert r.lifecycle_stats["setup_reset_count"] == 1
    assert r._memory.sweep_price is None and r._memory.displacement_candle_open is None


def test_resolver_resets_expansion_on_extension():
    r = _resolver_in_expansion()
    hit, why = r._setup_reset_hit({"close": 107.1})        # 99 + 5*1.618 = 107.09
    assert hit and why.startswith("1.618 extension hit")


def test_htf_flip_protects_expansion_like_the_engine():
    r = _resolver_in_expansion()
    assert r._setup_reset_applies()
    r._memory.active_htf_id = "H-2"                                          # clock flipped
    assert not r._setup_reset_applies()


def test_shadow_resume_restores_body_and_confirming_sweep_price():
    from features.crt_state_resolver import CRTStateResolver

    r = CRTStateResolver(instrument="XAUUSD")
    m = r._memory
    m.range_ready, m.range_h_ref, m.range_l_ref = True, 110.0, 90.0
    m.candle_index, m.current_state = 10, "SWEEP"
    m.candle_index += 1
    r._update_memory("DISPLACEMENT", {"open": 100.0, "close": 104.0, "high": 105.0, "low": 99.0})
    r._force_range_reset("HTF changed", kind="htf")
    assert (m.pending_displacement_open, m.pending_displacement_close) == (100.0, 104.0)
    m.candle_index += 1
    r._update_memory("RANGE", {})
    m.candle_index += 1
    # confirming sweep of the low: low below l_ref, close back inside -> LONG, price = low
    r._update_memory("SHADOW_PENDING", {"open": 91.0, "high": 92.0, "low": 89.0, "close": 91.0})
    assert m.pending_sweep_price == 89.0
    m.candle_index += 1
    r._update_memory("EXPANSION", {})
    assert (m.displacement_candle_open, m.displacement_candle_close) == (100.0, 104.0)
    assert m.sweep_price == 89.0 and m.displacement_direction == 1
    assert m.pending_sweep_price is None and m.pending_displacement_open is None


def test_unknown_displacement_open_skips_the_rule():
    r = _resolver_in_expansion()
    r._memory.displacement_candle_open = None
    assert r._setup_reset_hit({"close": 50.0}) == (False, "")
