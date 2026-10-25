"""FRC-192: disabling heartbeats must also work during warmup."""
import pytest
from _t040_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-192", raises=AssertionError)
def test_zero_heartbeat_survives_second_warmup_bar(sandbox):
    from src.training.bar_semantic_tracker import BarSemanticTracker
    tracker = BarSemanticTracker("test", "EURUSD", sandbox / "journal.jsonl", heartbeat_every=0).open()
    try:
        for i in range(2):
            tracker.on_streamed_bar(bar_index=i, timestamp=None, crt_state=None, crt_event=None, is_warmup=True, warmup_n=10)
    except ZeroDivisionError as exc:
        raise AssertionError("heartbeat_every=0 causes modulo by zero on the second warmup bar") from exc
    finally:
        tracker.close()
