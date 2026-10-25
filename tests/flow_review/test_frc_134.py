"""FRC-134: documented uniform scatter sampling must cover the file's tail."""
import pytest
from _t040_support import sandbox, dashboard, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-134", raises=AssertionError)
def test_scatter_sample_covers_late_records(dashboard, sandbox, monkeypatch):
    path = write_jsonl(sandbox / "opportunities.jsonl", [
        {"features": {"rsi_14": 10 if i < 500 else 90}, "rr_achieved": 1}
        for i in range(1000)
    ])
    api = dashboard.TradingDashboardAPI()
    monkeypatch.setattr(api, "_find_opportunity_file", lambda *a: path)
    monkeypatch.setattr(dashboard, "_estimate_line_count", lambda *a: 1000)
    monkeypatch.setitem(dashboard._CPL, "scatter_target_points", 2000)
    points = api.opportunity_analytics_payload()["scatter_points"]
    assert len(points) == 300
    assert {p["x"] for p in points} == {10.0, 90.0}
