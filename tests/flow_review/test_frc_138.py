"""FRC-138: foreign scanner occupancy must not override an explicit run binding."""
import json
import pytest
from _t040_support import sandbox, dashboard, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-138", raises=AssertionError)
def test_linkage_uses_registry_for_unrelated_scanner(dashboard, sandbox, monkeypatch):
    from utils import run_linkage as linkage
    run = dashboard.RunContext(sandbox / "results/run_20261024_120000_EURUSD", "EURUSD")
    run.run_dir.mkdir(parents=True)
    linked = sandbox / "logs/bound_trace"
    write_jsonl(linked / "opportunities.jsonl", [{"run_id": run.run_id}])
    write_jsonl(sandbox / "logs/EURUSD/unrelated/opportunities.jsonl", [{"run_id": "other"}])
    registry = sandbox / "registry.json"
    registry.write_text(json.dumps({"EURUSD": {run.run_id: {"logs_dir": "logs/bound_trace"}}}), encoding="utf-8")
    for attr, value in (("REPO_ROOT", sandbox), ("LOGS_DIR", sandbox / "logs"), ("REGISTRY_PATH", registry)):
        monkeypatch.setattr(linkage, attr, value)
    monkeypatch.setattr(linkage, "_iter_runs", lambda *a: [run])
    # run_linkage module contract: resolve artifacts LINKED to the selected run.
    result = linkage.resolve_artifacts("EURUSD", run.run_id)
    assert result["logs"]["dir"] == str(linked), result
