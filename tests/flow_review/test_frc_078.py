"""FRC-078: throughput_snapshot's instrument argument is documented as a filter."""
import pytest
from _t037_support import sandbox, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-078", raises=AssertionError)
def test_snapshot_filter_does_not_count_other_instruments(sandbox, monkeypatch):
    from agent.modes import ops_mode as o
    monkeypatch.setattr(o, "_REPO", sandbox)
    write_jsonl(sandbox / "logs" / "collector.jsonl", [{"instrument": "EURUSD", "event": "ENTRY"}])
    result = o._throughput_snapshot("XAUUSD")
    assert result["trade_like_signals"] == 0, result
