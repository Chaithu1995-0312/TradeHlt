"""FRC-072: log_query's public functions promise never to raise."""
import pytest
from _t037_support import sandbox, log_sandbox, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-072", raises=AttributeError)
def test_run_query_skips_nonobject_json(log_sandbox):
    q = log_sandbox
    write_jsonl(q._RUN_INDEX_PATH, [42, {"run_id": "target"}])
    assert q.get_run("target") == {"run_id": "target"}
