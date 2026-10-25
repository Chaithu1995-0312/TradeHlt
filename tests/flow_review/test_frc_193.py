"""FRC-193: NOTE's free structured fields must survive event serialization."""
import json
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-193", raises=AssertionError)
def test_note_preserves_custom_structured_payload(sandbox):
    from src.training.bar_semantic_tracker import BarSemanticTracker, Kind, ReasonCode
    path = sandbox / "journal.jsonl"
    tracker = BarSemanticTracker("test", "EURUSD", path).open()
    try:
        event = tracker.emit(Kind.NOTE, ReasonCode.PHASE_BEGIN, bar_index=0, timestamp=None,
                             extra={"custom_metric": 17, "note": "probe"})
    finally:
        tracker.close()
    on_disk = next(row for line in path.read_text(encoding="utf-8").splitlines()
                   if (row := json.loads(line))["kind"] == "NOTE")
    assert on_disk == event
    assert on_disk["payload"].get("custom_metric") == 17, on_disk["payload"]
