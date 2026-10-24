"""FR-114: a plan is not an observed closed-trade outcome."""
import json
import pytest
from test_fr_113 import hook_case


@pytest.mark.xfail(strict=True, reason="FR-114")
def test_unclosed_plan_is_not_recorded_as_actual_loss(tmp_path, monkeypatch):
    engine, data, seen, lines = hook_case(tmp_path, monkeypatch)
    result = engine.process(data, None, None)
    assert result["ks_blocked"] is True
    assert len(lines) == 1
    actual = json.loads(lines[0])["outcome"]["actual"]
    assert actual.get("win") is None and actual.get("rr") is None, (
        f"no close occurred but collector persisted actual={actual}"
    )
