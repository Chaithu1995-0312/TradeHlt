"""FR-107: unknown order actions must not turn into sell orders."""
import pytest
from test_fr_103 import bridge


@pytest.mark.xfail(strict=True, reason="FR-107")
def test_unknown_action_does_not_submit_sell(tmp_path, monkeypatch):
    mt5, requests = bridge(tmp_path, monkeypatch)
    try:
        mt5.send_order("XAUUSD", "BREAKOUT", 0.1, 90.0, 120.0)
    except ValueError:
        pass
    assert not requests, "invalid action BREAKOUT reached fake MT5 as SELL"
