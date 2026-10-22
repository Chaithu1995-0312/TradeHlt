"""FR-001: producer upper tercile 2 must receive the legacy trend veto.

feature_pipeline.py:697-715 emits int8 0/1/2, with 2 the upper bucket.
Using 2 for this veto is the requested intended policy, not a claim that
volatility terciles measure trend (the producer disclaims that at :682).
Legacy price-valued swings isolate this defect from FR-002.
"""
import numpy as np
import pytest


@pytest.mark.xfail(strict=True, reason="FR-001")
def test_producer_upper_tercile_matches_legacy_trend_veto(grid, candle):
    features = {"swing_high": 2700.0, "swing_low": 2600.0,
                "atr": 8.0 / candle["close"], "volume_ratio": 0.8}
    control = grid.compute(dict(features, volatility_regime=np.int8(1)), candle)
    assert control.signal == "BUY", "fixture must reach the regime guard"
    legacy = grid.compute(dict(features, volatility_regime="TRENDING"), candle)
    producer = grid.compute(dict(features, volatility_regime=np.int8(2)), candle)
    assert legacy.signal == "NO_TRADE"
    assert producer.signal == legacy.signal, (producer.signal, legacy.signal)
