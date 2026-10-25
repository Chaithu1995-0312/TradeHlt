"""FRC-141: two cumulative PnL surfaces for the same run must agree."""
import pytest
from _t040_support import sandbox, dashboard, run, trades


@pytest.mark.xfail(strict=True, reason="FRC-141", raises=AssertionError)
def test_executive_curve_agrees_with_equity_curve(dashboard, run):
    trades(run, [{"opened_at": "2026-10-02", "pnl_rr_net": 2},
                 {"opened_at": "2026-10-01", "pnl_rr_net": -1}])
    api = dashboard.TradingDashboardAPI()
    equity = api.equity_curve_payload()["curve"]
    executive = api.executive_payload()["pnl_over_time"]
    assert executive == [{"date": p["date"], "cumulative_pnl_rr": p["cumulative_pnl_rr"]} for p in equity]
