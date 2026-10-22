"""FR-024: the real TTL -> EXPIRED -> RANGE path must retain expiry attribution."""
import pytest
from additional_probe import bar, expanding_engine


@pytest.mark.xfail(strict=True, reason="FR-024")
def test_expansion_ttl_candidate_death_is_classified_as_expiry(monkeypatch):
    from config_layer import crt_constructor as constructor
    from config_layer.crt_engine_v2 import CRTState
    engine = expanding_engine()
    monkeypatch.setattr(constructor, "emit_integrity_event", lambda *args: None)
    action = {}
    engine.state.current_candle_index = 21
    engine.constructor.step(bar(21), action)
    assert engine.state.current_state == CRTState.EXPIRED
    engine.state.current_candle_index = 22
    engine.constructor.step(bar(22), action)
    assert action["action"] == "EXPANSION_TTL_RESET" and engine.state.current_state == CRTState.RANGE
    row = next(r for r in engine.telemetry.flush() if r["kind"] == "CANDIDATE_LIFECYCLE")
    # No new label is prescribed: any explicit expiry classification is acceptable.
    assert "expir" in row["death_reason"].lower() or "ttl" in row["death_reason"].lower(), row
