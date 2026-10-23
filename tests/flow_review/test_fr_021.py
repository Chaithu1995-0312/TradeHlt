"""FR-021: the documented 20k-dwell diagnostic must work at its minimum n=10."""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-021")
def test_ten_dwells_emit_unbounded_state_for_twenty_thousand_bar_outlier(monkeypatch):
    from config_layer import crt_engine_v2 as crt
    telemetry = crt.TelemetryCollector()
    events = []
    monkeypatch.setattr(crt, "emit_integrity_event", lambda *args: events.append(args))
    index = 0
    for dwell in [1] * 9 + [20000]:
        telemetry.on_state_entered("EXPANSION", index)
        telemetry.on_expansion_ended(index + dwell, "QUALIFIED", end_ts=None,
                                     shadow_used=False, candidate_age_at_entry=0,
                                     age_pct_of_threshold=0.0)
        index += dwell + 1
    telemetry.flush()
    assert any(args[0] == "UNBOUNDED_STATE" and args[1] == "CRITICAL" and
               20000 in args[3]["offenders"] for args in events), (
                   f"n=10, dwells={telemetry._expansion_dwells}, events={events}")
