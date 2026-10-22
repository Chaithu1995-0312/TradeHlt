"""FR-009: smallest real orchestrator boundary for the backtest ATR dict.

No replay of BacktestRunner.run is claimed. Dict construction reproduces
backtest_v2.py:3840-3846; real StrategyOrchestrator.compute dispatches S6.
EngineState.atr_abs is price-unit (crt_engine_v2.py:273-278,957-970).
The audit destination is redirected, without replacing the audit function.
"""
from pathlib import Path
from datetime import datetime, timezone

import pytest


@pytest.mark.xfail(strict=True, reason="FR-009")
def test_backtest_atr_dict_preserves_price_atr(isolate_sizing, candle, scalp_features):
    import strategies.strategy_orchestrator as module
    from config_layer.crt_engine_v2 import Candle, RangeDetector
    from features.feature_pipeline import CANONICAL_FEATURES
    from strategies.base_strategy import BaseStrategy

    orchestrator = module.StrategyOrchestrator("XAUUSD", "M15", config={
        "fail_open": False, "min_signal_strategies": 1,
        "min_agreement_ratio": 1.0, "weights": {"S6": 1.0},
        "enabled_strategies": ["S6"],
    })
    strategy = isolate_sizing(orchestrator._strategies["S6"])
    # Keep the real production S6 config; choose the middle of its session.
    scalp_features["hour_of_day"] = (
        strategy._cfg_s6["session_hours_start"] + strategy._cfg_s6["session_hours_end"]
    ) / 2
    vector = [scalp_features.get(name, 0.0) for name in CANONICAL_FEATURES]
    features = {name: vector[i] for i, name in enumerate(CANONICAL_FEATURES)
                if i < len(vector)}
    # spread_pct is an auxiliary input, supplied to isolate FR-009 from FR-006.
    features.update(spread_pct=scalp_features["spread_pct"], close=candle["close"])
    # compute_atr does not consult detector configuration; no producer is stubbed.
    detector = RangeDetector(config={})
    bars = [
        Candle(datetime(2026, 1, 1, 0, minute, tzinfo=timezone.utc),
               2602.0, 2606.0, 2598.0, 2602.0)
        for minute in (0, 15)
    ]
    true_price_atr = detector.compute_atr(bars, period=14)
    assert true_price_atr == pytest.approx(8.0)
    features["atr"] = true_price_atr  # backtest_v2.py:3846, engine.state.atr_abs
    original_audit_path = module._AUDIT_PATH
    module._AUDIT_PATH = Path(__file__).with_name("fr009.audit.jsonl")
    try:
        result = orchestrator.compute(features, candle)
    finally:
        module._AUDIT_PATH = original_audit_path
    assert result.is_actionable(), result
    assert len(result.all_results) == 1
    assert BaseStrategy._atr_price(features, candle["close"]) == pytest.approx(true_price_atr)
