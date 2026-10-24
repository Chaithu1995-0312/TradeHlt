"""FRC-075: query promises all ENTRY records for the requested run."""
import pytest
from _t037_support import sandbox, log_sandbox, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-075", raises=AssertionError)
def test_run_query_accepts_unenveloped_entry(log_sandbox):
    q = log_sandbox
    target = {"event": "ENTRY", "trade_id": "target", "instrument": "XAUUSD"}
    write_jsonl(q._LOGS_DIR / "run_target" / "XAUUSD" / "XAUUSD_fusion.jsonl", [target])
    assert q.query(run_id="target") == [target]
