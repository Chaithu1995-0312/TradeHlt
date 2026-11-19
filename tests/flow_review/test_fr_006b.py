"""FR-006b: real backtest assembly supplies the configured spread fraction.

Missing governed replay dependencies are BLOCKED/skipped, never defect evidence.
Replay evidence is conditional on the probe-only FR-014 n=16 isolation stub.
"""
import pytest


@pytest.mark.slow  # real replay in a subprocess (up to 25 min); skip with -m "not slow"
def test_backtest_caller_supplies_spread_pct(bounded_orchestrator_calls):
    payload = bounded_orchestrator_calls
    calls, configured_spread = payload["calls"], payload["configured_spread"]
    assert calls, "real replay did not reach StrategyOrchestrator.compute"
    for call in calls:
        features, candle = call["features"], call["candle"]
        assert "spread_pct" in features, (candle, features)
        assert features["spread_pct"] == pytest.approx(configured_spread)
