"""FR-006: intended policy is refuse the bar when spread is unavailable.

Missing-spread default: src/strategies/s06_scalping.py:113.
"""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-006")
def test_missing_spread_refuses_bar(scalper, candle, scalp_features):
    control = scalper.compute(scalp_features, candle)
    assert control.signal == "BUY", "fixture must otherwise be actionable"
    del scalp_features["spread_pct"]
    result = scalper.compute(scalp_features, candle)
    assert result.signal == "NO_TRADE", result
