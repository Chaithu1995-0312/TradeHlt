"""FR-002 caller side: the real BacktestRunner hands S5 swing PRICES, not the 0/1 swing flags.

Same real bounded replay as FR-006b/FR-009 (cached by the bounded_orchestrator_calls fixture).
On BASE the orchestrator dict carried only the canonical swing_high/swing_low confirmation flags,
so S5's grid range was <= 1 and it could never trade on this path.
"""
import pytest


@pytest.mark.slow  # real replay in a subprocess (up to 25 min); skip with -m "not slow"
def test_backtest_caller_supplies_swing_prices(bounded_orchestrator_calls):
    first = bounded_orchestrator_calls["calls"][0]["features"]
    assert "last_swing_high_price" in first and "last_swing_low_price" in first, sorted(first)[:12]
    high, low = float(first["last_swing_high_price"]), float(first["last_swing_low_price"])
    assert high > low > 0.0, (high, low)
    # Not the flags: a price on XAUUSD is in the thousands, the canonical flags are 0/1.
    assert high > 100.0 and low > 100.0, (high, low)
