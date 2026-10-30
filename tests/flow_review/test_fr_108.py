"""FR-108: the MT5 bridge refuses a bad lot size instead of rounding it up.

User decision 2026-10-30 (Risk Manager): hard-reject NaN/inf, zero, negative and
below-minimum sizes; cap oversize down to lot_max; floor to the 0.01 step (never up).
The earlier characterization of the documented up-clamp is archived at
logs/archive/test_fr_108.clamp_characterization_pre_decision_20261030.py.
"""
import pytest

from test_fr_103 import bridge


@pytest.mark.parametrize("size", [0.0, -0.5, 0.004, float("nan"), float("inf"), "x"])
def test_bad_size_sends_nothing(tmp_path, monkeypatch, size):
    mt5, requests = bridge(tmp_path, monkeypatch)
    assert mt5.send_order("XAUUSD", "BUY", size, 90.0, 120.0) is None
    assert requests == []


def test_size_is_floored_not_rounded_up(tmp_path, monkeypatch):
    mt5, requests = bridge(tmp_path, monkeypatch)
    assert mt5.send_order("XAUUSD", "BUY", 0.019, 90.0, 120.0) == 42
    assert requests[0]["volume"] == pytest.approx(0.01)


def test_oversize_is_capped_down_to_lot_max(tmp_path, monkeypatch):
    mt5, requests = bridge(tmp_path, monkeypatch)
    assert mt5.send_order("XAUUSD", "SELL", 1e6, 120.0, 90.0) == 42
    assert requests[0]["volume"] == mt5._lot_max
