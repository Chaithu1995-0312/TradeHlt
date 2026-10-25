"""FRC-140: breakeven observations must not dilute average losing RR."""
import pytest
from _t040_support import sandbox, dashboard, run, trades


@pytest.mark.xfail(strict=True, reason="FRC-140", raises=AssertionError)
def test_breakeven_does_not_dilute_average_loss(dashboard, run):
    trades(run, [{"trade_id": str(i), "opened_at": f"2026-10-{i+1:02d}", "pnl_rr_net": p}
                 for i, p in enumerate([2, -2, 0])])
    result = dashboard.TradingDashboardAPI().executive_payload()
    # Same function defines gross losses using strictly negative pnl.
    assert result["kpis"]["avg_rr_loss"] == 2.0, result["kpis"]
