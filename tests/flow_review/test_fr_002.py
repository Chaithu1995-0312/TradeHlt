"""FR-002: canonical flags must not replace the available swing prices.

Producer flags/prices: src/features/feature_pipeline.py:811-825.
"""
import numpy as np
import pytest


@pytest.mark.xfail(strict=True, reason="FR-002")
def test_grid_uses_swing_prices_with_canonical_flags(grid, candle):
    features = {"swing_high": np.int8(1), "swing_low": np.int8(0),
                "last_swing_high_price": 2700.0,
                "last_swing_low_price": 2600.0,
                "atr": 8.0 / candle["close"], "volatility_regime": np.int8(1)}
    result = grid.compute(features, candle)
    assert result.signal == "BUY", result
