"""FR-005: a tiny z-score cannot saturate a raw-histogram floor.

Raw producer: feature_pipeline.py:654; consumer: s06_scalping.py:124,182.
The raw value is below the raw configured floor, despite z=0.05.
"""
import pytest


@pytest.mark.xfail(strict=True, reason="FR-005")
def test_tiny_macd_z_does_not_saturate_raw_floor(scalper, candle, scalp_features):
    scalp_features.update(macd_hist_z=0.05, macd_hist_raw=1e-6)
    result = scalper.compute(scalp_features, candle)
    assert result.signal == "NO_TRADE" or result.score < 1.0, result
