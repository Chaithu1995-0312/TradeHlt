"""FR-002: canonical flags must not replace the available swing prices.

Producer flags/prices: src/features/feature_pipeline.py:811-825.
Updated 2026-10-23 for the merged tree: S5 now also needs the FM-143/145 context
(zone sides + rejection slots + volume_ratio), supplied here as an empty-zone neutral context.
"""
import numpy as np
import pytest

_ZONE_KINDS = ("order_block", "fvg", "breaker", "mitigation_block", "rejection_bull", "rejection_bear")


def test_grid_uses_swing_prices_with_canonical_flags(grid, candle):
    features = {"swing_high": np.int8(1), "swing_low": np.int8(0),
                "last_swing_high_price": 2700.0,
                "last_swing_low_price": 2600.0,
                "atr_relative": 8.0 / candle["close"], "volatility_regime": np.int8(1),
                "volume_ratio": 1.0,
                "pin_lower": 0.0, "hammer": 0.0, "pin_upper": 0.0, "shooting_star": 0.0}
    features.update({f"{k}_zone_side": 0.0 for k in _ZONE_KINDS})
    result = grid.compute(features, candle)
    assert result.signal == "BUY", result
