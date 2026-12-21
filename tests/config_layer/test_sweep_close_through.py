"""backtest.sweep_close_through_reset (CR-SWEEP-CLOSE-THROUGH, 2026-12-21).

A SWEEP whose bar closes beyond the swept wick extreme turned into a breakout. With the optional
flag on, the constructor ends that setup (SWEEP -> RANGE). Absent / False = today's behaviour:
the sweep waits for a displacement until max_sweep_age_candles.
"""
from __future__ import annotations

import pytest

from config_layer import crt_transition_ops as ops
from config_layer.crt_engine_v2 import CRTState, Direction, SweepEvent
from tests.test_crt_constructor import _bar, _candle, _engine, _range


@pytest.mark.parametrize("direction, close, expected", [
    (-1, 111.01, True),    # SHORT: high swept at 111, close above it
    (-1, 111.0, False),    # close exactly at the wick keeps the sweep
    (-1, 109.0, False),
    (1, 88.99, True),      # LONG: low swept at 89, close below it
    (1, 89.0, False),
    (1, 95.0, False),
    (0, 200.0, False),     # direction NONE never fires
])
def test_closed_through_predicate(direction, close, expected):
    price = 111.0 if direction <= 0 else 89.0
    assert ops.sweep_closed_through(direction, close, price) is expected


def test_closed_through_needs_a_sweep_price():
    assert ops.sweep_closed_through(-1, 500.0, None) is False


def _in_sweep(engine, direction: Direction, price: float, sweep_idx: int = 10) -> None:
    st = engine.state
    st.active_range = _range()
    st.current_state = CRTState.SWEEP
    st.direction = direction
    st.sweep_event = SweepEvent(direction=direction, price=price,
                                candle=_candle(sweep_idx, 109.0, price, 108.0, 109.5),
                                candle_index=sweep_idx)
    st.atr_abs = 2.0


def _close_bar(engine, i: int, close: float):
    c = _bar(engine, i)
    c.open, c.high, c.low, c.close = close - 0.2, close + 0.1, close - 0.3, close
    return c


def test_flag_off_keeps_the_sweep_alive_after_a_close_through():
    engine = _engine()
    assert engine._sweep_close_through_reset is False
    _in_sweep(engine, Direction.SHORT, 111.0)
    step = engine.constructor.step(_close_bar(engine, 11, 112.0), {"action": "NONE"})
    assert step.fired_rule is None
    assert engine.state.current_state is CRTState.SWEEP


def test_flag_on_ends_a_short_sweep_closed_above_its_wick():
    engine = _engine()
    engine._sweep_close_through_reset = True
    _in_sweep(engine, Direction.SHORT, 111.0)
    action = {"action": "NONE"}
    step = engine.constructor.step(_close_bar(engine, 11, 112.0), action)
    assert step.fired_rule == "CR-SWEEP-CLOSE-THROUGH"
    assert action["action"] == "SWEEP_CLOSED_THROUGH"
    assert engine.state.current_state is CRTState.RANGE


def test_flag_on_ends_a_long_sweep_closed_below_its_wick():
    engine = _engine()
    engine._sweep_close_through_reset = True
    _in_sweep(engine, Direction.LONG, 89.0)
    step = engine.constructor.step(_close_bar(engine, 11, 88.0), {"action": "NONE"})
    assert step.fired_rule == "CR-SWEEP-CLOSE-THROUGH"
    assert engine.state.current_state is CRTState.RANGE


def test_flag_on_keeps_a_sweep_that_closes_back_inside():
    engine = _engine()
    engine._sweep_close_through_reset = True
    _in_sweep(engine, Direction.SHORT, 111.0)
    step = engine.constructor.step(_close_bar(engine, 11, 110.5), {"action": "NONE"})
    assert step.fired_rule is None
    assert engine.state.current_state is CRTState.SWEEP
