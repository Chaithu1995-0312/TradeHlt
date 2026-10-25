"""FRC-142: unreadable evidence cannot be presented as successful zero KPIs."""
import builtins
import pytest
from _t040_support import sandbox, dashboard, run, trades


@pytest.mark.xfail(strict=True, reason="FRC-142", raises=AssertionError)
def test_executive_discloses_unreadable_trades(dashboard, run, monkeypatch):
    trades(run, [{"opened_at": "2026-10-01", "pnl_rr_net": 3}])
    original = builtins.open
    attempted = []

    def unreadable(path, *args, **kwargs):
        if path == run.trades_path:
            attempted.append(path)
            raise PermissionError("synthetic unreadable trades")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", unreadable)
    result = dashboard.TradingDashboardAPI().executive_payload()
    assert attempted
    # CLAUDE.md 6.6: never fabricate observed values from unavailable evidence.
    assert result.get("error") or not result.get("ok") or result.get("kpis", {}).get("n_trades") is None, result
