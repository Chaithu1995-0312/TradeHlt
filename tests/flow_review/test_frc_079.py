"""FRC-079: fail_reasons' registered instrument argument is an optional filter."""
import json
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-079", raises=AssertionError)
def test_fail_reason_filter_does_not_relabel_other_instrument(sandbox, monkeypatch):
    from agent.modes import ops_mode as o
    monkeypatch.setattr(o, "_REPO", sandbox)
    gov = sandbox / "docs" / "governance"
    gov.mkdir(parents=True)
    (gov / "crt_fail_reason_XAUUSD.json").write_text(json.dumps({"instrument": "XAUUSD", "top_fails": ["synthetic"]}))
    result = o._fail_reasons("EURUSD")
    assert result.get("skipped") or result.get("status") != "ok" or result.get("artifact", {}).get("instrument") != "XAUUSD", result
