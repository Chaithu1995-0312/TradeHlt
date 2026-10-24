"""FR-120: mark-to-market percentage must agree with quantity-scaled equity."""
from datetime import datetime, timezone
import pytest
from test_fr_103 import sandbox


@pytest.mark.xfail(strict=True, reason="FR-120")
def test_unrealized_percentage_agrees_with_equity(tmp_path, monkeypatch):
    sandbox(tmp_path, monkeypatch)
    from core.ultron_live_adapter import UltronLiveAdapter, LivePosition
    adapter = UltronLiveAdapter(object(), paper_balance=1000.0)
    pos = LivePosition("XAUUSD", 1, 3.0, 100.0, 90.0, 120.0, 1.0, 42,
                       datetime.now(timezone.utc))
    adapter.register_fill(pos, 1.0)
    adapter.mark_to_market("XAUUSD", 110.0)
    state = adapter.state()
    assert state.equity == 1030.0
    assert pos.unrealized_pct == pytest.approx(3.0), "percentage omits qty despite quantity-scaled equity"
