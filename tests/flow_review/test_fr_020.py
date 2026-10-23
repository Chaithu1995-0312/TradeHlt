"""FR-020: the trace's boundary-penetration quantity must match its candle.

Authority: SweepTraceLogger._cross_strength documents distance beyond the range
boundary. The trace stores this candle's OHLC and cross flags, not original-sweep
OHLC. An inside-range expiry candle has no boundary penetration.
"""
import io
import json

import pytest

from additional_probe import bar, review_engine


@pytest.mark.xfail(strict=True, reason="FR-020", raises=AssertionError)
def test_inside_range_expiry_candle_has_no_boundary_penetration(monkeypatch, tmp_path):
    from config_layer import crt_engine_v2 as crt
    from config_layer.crt_constructor import CRTConstructor
    from utils import sweep_trace_logger as trace

    monkeypatch.setattr(crt, "_CRT_TRANSITIONS_LOG", tmp_path / "transitions.jsonl")
    monkeypatch.setattr(trace, "_SWEEP_LIFECYCLE_LOG", tmp_path / "sweeps.jsonl")
    engine = review_engine(max_sweep_age_candles=1)
    engine.decider = "engine"
    engine.constructor = CRTConstructor(engine, profile="engine_compatible")
    state = engine.state
    state.current_state = crt.CRTState.SWEEP
    state.direction = crt.Direction.LONG
    state.atr_abs = 10.0
    state.current_candle_index = 3
    state.active_range = crt.Range(150.0, 100.0, 125.0, bar(0).timestamp, "FR-020")
    original = bar(0, close=102.0, low=95.0, high=104.0)
    state.sweep_event = crt.SweepEvent(crt.Direction.LONG, 95.0, original, candle_index=0)
    tracer = trace.SweepTraceLogger("FR-020", "XAUUSD")
    buffer = io.StringIO()
    tracer._fh = buffer
    engine._sweep_tracer = tracer
    # Doji wholly inside [100, 150]: cannot qualify as displacement or a sweep.
    expiry = bar(3, close=125.0, low=120.0, high=130.0)
    action = {}
    outcome = engine.constructor.step(expiry, action)
    assert outcome.state_after == "RANGE" and action["action"] == "SWEEP_EXPIRED"
    packet, = [json.loads(line) for line in buffer.getvalue().splitlines()]
    assert packet["expired"] and packet["candle_index"] == expiry.index
    assert not packet["cross_high"] and not packet["cross_low"]
    assert packet["candle"] == {"o": 125.0, "h": 130.0, "l": 120.0, "c": 125.0}
    assert packet["penetration_points"] == 0.0 and packet["penetration_atr"] == 0.0, packet
