"""FR-003: test the current adapter and reachable S5 confirmations, not old names."""
import pandas as pd
import pytest


def test_current_adapter_supplies_reachable_grid_confirmations(grid, candle):
    from features.feature_schema import CANONICAL_FEATURES
    from features.strategy_context import ZONE_KINDS
    from governance.strategy_backtest import StrategyBacktester

    row = {k: 0.0 for k in CANONICAL_FEATURES}
    row.update(last_swing_high_price=2700.0, last_swing_low_price=2600.0,
               # schema 13.0 canonical slot; a bare `atr` key is dropped by the adapter
               atr_relative=8.0 / candle["close"], volume_ratio=0.8, volatility_regime=1.0)
    row.update({f"{k}_zone_side": 0.0 for k in ZONE_KINDS})
    plain = StrategyBacktester._row_to_features(pd.Series(row))
    assert "zone_strength" not in plain and "rejection_wick" not in plain
    baseline = grid.compute(plain, candle)
    assert baseline.signal == "BUY", baseline
    row.update(order_block_zone_side=1.0, order_block_zone_low=2599.0,
               order_block_zone_high=2603.0)
    zoned = grid.compute(StrategyBacktester._row_to_features(pd.Series(row)), candle)
    row.update(pin_lower=1.0)
    rejected = grid.compute(StrategyBacktester._row_to_features(pd.Series(row)), candle)
    assert zoned.signal == rejected.signal == "BUY"
    assert zoned.confidence == pytest.approx(baseline.confidence + grid._cfg_s5["zone_step"])
    assert rejected.confidence == pytest.approx(zoned.confidence + grid._cfg_s5["rejection_step"])
