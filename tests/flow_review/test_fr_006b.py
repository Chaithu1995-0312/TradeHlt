"""FR-006b: real backtest assembly supplies the configured spread fraction.

Admission failures are BLOCKED/skipped, never evidence of the asserted defect.
"""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-006", raises=AssertionError)
def test_backtest_caller_supplies_spread_pct(bounded_orchestrator_calls):
    calls, configured_spread = bounded_orchestrator_calls
    assert calls, "real replay did not reach StrategyOrchestrator.compute"
    for features, candle, atr_abs in calls:
        assert "spread_pct" in features, (candle, features)
        assert features["spread_pct"] == pytest.approx(configured_spread)
