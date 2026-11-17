"""The ONE DISPLACEMENT->EXPANSION rule (config_layer.expansion_geometry, 2026-10-16).

Shared by StateMachine.try_displacement_to_expansion and CRTStateResolver. Floors: the rule
equals the engine's former inline guard chain on every branch (same first failure reason), the
engine calls it, and the resolver's DISPLACEMENT gate goes through it.
"""
from __future__ import annotations

import inspect

import pytest

from config_layer import expansion_geometry as xg

MIN = 0.2


def _old_engine(direction, o, c, disp_close, atr_abs):
    """Verbatim guard order of try_displacement_to_expansion before the extraction."""
    if disp_close is None:
        return "no_displacement_candle"
    if direction == 1 and not (c > o):
        return "long_not_bullish_bar"
    if direction == -1 and not (c < o):
        return "short_not_bearish_bar"
    if direction == 1 and c <= disp_close:
        return "close_not_beyond_disp_close"
    if direction == -1 and c >= disp_close:
        return "close_not_beyond_disp_close"
    if atr_abs > 0 and abs(c - disp_close) < MIN * atr_abs:
        return "distance_below_atr_min"
    return None


@pytest.mark.parametrize("direction", [1, -1, 0])
@pytest.mark.parametrize("bar", [(100.0, 101.0), (101.0, 100.0), (100.0, 100.0), (99.0, 103.0)])
@pytest.mark.parametrize("disp_close", [100.5, 100.95, 102.9, None])
@pytest.mark.parametrize("atr_abs", [0.0, 0.5, 5.0])
def test_rule_equals_former_engine_code(direction, bar, disp_close, atr_abs):
    o, c = bar
    geo = xg.evaluate_displacement_to_expansion(direction=direction, open_=o, close=c,
                                                disp_close=disp_close, atr_abs=atr_abs,
                                                expansion_atr_min_distance=MIN)
    assert geo.failure_reason == _old_engine(direction, o, c, disp_close, atr_abs)


def test_engine_calls_the_shared_rule():
    from config_layer import crt_engine_v2

    src = inspect.getsource(crt_engine_v2.StateMachine.try_displacement_to_expansion)
    assert "evaluate_displacement_to_expansion(" in src
    assert "candle.close <= disp_close" not in src           # no second copy left behind


def test_resolver_gate_goes_through_the_shared_rule():
    from features.crt_state_resolver import CRTStateResolver

    src = inspect.getsource(CRTStateResolver._expansion_entry_allowed)
    assert "evaluate_displacement_to_expansion(" in src
    r = CRTStateResolver(instrument="XAUUSD")
    m = r._memory
    m.current_state, m.displacement_candle_close = "DISPLACEMENT", 2000.0
    m.displacement_direction = 0                              # NONE: engine skips direction checks
    assert r._expansion_entry_allowed({"open": 2004.0, "close": 2003.0, "atr": 0.001}) is True
    m.displacement_direction = 1
    assert r._expansion_entry_allowed({"open": 2004.0, "close": 2003.0, "atr": 0.001}) is False
