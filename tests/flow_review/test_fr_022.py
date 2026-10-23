"""FR-022: instrument-specific transitions must retain the instrument identity.

Authority: events.event_fabric.make_event_envelope documents instrument as the
instrument symbol and reserves the empty string for system-level events.
"""
import json

import pytest

from additional_probe import bar, review_engine


@pytest.mark.xfail(strict=True, reason="FR-022", raises=AssertionError)
def test_instrument_transition_envelope_preserves_symbol(monkeypatch, tmp_path):
    from config_layer import crt_engine_v2 as crt

    target = tmp_path / "transitions.jsonl"
    monkeypatch.setattr(crt, "_CRT_TRANSITIONS_LOG", target)
    assert crt._ENVELOPE_OK, "event fabric must be available for this test"
    # review_engine uses the real production loader with instrument='XAUUSD'.
    engine = review_engine()
    candle = bar(1)
    moved = engine.sm._transition(
        engine.state, crt.CRTState.SWEEP, "FR-022 instrument-specific transition",
        candle, engine.ev_log,
    )
    assert moved and engine.state.current_state == crt.CRTState.SWEEP
    envelope, = [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines()]
    assert envelope["event_type"] == "STATE_TRANSITION"
    assert envelope["payload"] == engine.state.event_log[-1].to_dict()
    assert envelope["payload"]["candle_index"] == candle.index
    assert envelope["instrument"] == "XAUUSD", envelope
