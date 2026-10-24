"""FRC-073: get_trade's documented seek-miss fallback must scan other files."""
import pytest
from _t037_support import sandbox, log_sandbox, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-073", raises=AssertionError)
def test_trade_seek_miss_falls_back(log_sandbox):
    q = log_sandbox
    stale = write_jsonl(q._LOGS_DIR / "stale.jsonl", [])
    target = {"event": "ENTRY", "trade_id": "target"}
    write_jsonl(q._LOGS_DIR / "run_target" / "XAUUSD" / "XAUUSD_fusion.jsonl", [target])
    write_jsonl(q._TRADE_INDEX_PATH, [{"trade_id": "target", "log_path": str(stale), "offset": 0}])
    assert q.get_trade("target") == target
