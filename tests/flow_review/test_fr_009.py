"""FR-009: flippable real BacktestRunner ATR assembly, with FR-014 isolated.

BASE failure and FR-009-only temporary-copy PASS were both observed.
This assertion consumes a real BacktestRunner
capture, made with the EXPLICIT TEST-ONLY FR-014 n=16 isolation stub.
The original orchestrator and transition producer are called. No feature
assembly is reproduced here. Tolerance allows float32 canonical-vector rounding.
"""
import pytest


@pytest.mark.slow  # real replay in a subprocess (up to 25 min); skip with -m "not slow"
def test_backtest_atr_dict_preserves_price_atr(bounded_orchestrator_calls):
    from strategies.base_strategy import BaseStrategy

    first = bounded_orchestrator_calls["calls"][0]
    true_price_atr = first["atr_abs"]  # Read from engine.state in the same-bar spy.
    if true_price_atr <= 0:
        raise RuntimeError("Invalid replay evidence: non-positive engine price ATR")
    actual = BaseStrategy._atr_price(first["features"], first["candle"]["close"])
    assert actual == pytest.approx(true_price_atr, rel=1e-6, abs=1e-8)
