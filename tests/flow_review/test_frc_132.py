"""FRC-132: instrument selectors must not read outside the logs namespace."""
import pytest
from _t040_support import sandbox, dashboard, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-132", raises=AssertionError)
def test_opportunity_paths_stay_inside_logs(dashboard, sandbox):
    (sandbox / "logs").mkdir()
    path = write_jsonl(sandbox / "outside/run1/opportunities.jsonl", [{"rr_achieved": 9}])
    api = dashboard.TradingDashboardAPI()
    resolved = api._find_opportunity_file("../outside")
    jobs = api.scan_jobs_payload("../outside")
    # CLAUDE.md path-guard contract; no real secrets or outside-tree reads.
    assert resolved is None and not jobs["jobs"], (resolved, jobs, path)
