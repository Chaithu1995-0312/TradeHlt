"""FRC-076: query promises the most recent limit records across runs."""
import pytest
from _t037_support import sandbox, log_sandbox, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-076", raises=AssertionError)
def test_query_limits_after_global_timestamp_order(log_sandbox, monkeypatch):
    q = log_sandbox
    old = {"event": "ENTRY", "timestamp": "2026-01-01", "trade_id": "old"}
    new = {"event": "ENTRY", "timestamp": "2026-10-24", "trade_id": "new"}
    paths = [write_jsonl(q._LOGS_DIR / "old.jsonl", [old]), write_jsonl(q._LOGS_DIR / "new.jsonl", [new])]
    monkeypatch.setattr(q, "_scan_fusion_paths", lambda *args: paths)
    assert q.query(limit=1) == [new]
