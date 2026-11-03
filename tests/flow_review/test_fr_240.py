"""FR-240: elapsed sweep counts must not wrap at the int16 boundary."""

import numpy as np
import pandas as pd
import pytest

from features.feature_pipeline import FeaturePipeline


def _temporal_pipeline(n):
    # Exercise this stage with its declared inputs, independent of indicator warmup.
    pipeline = FeaturePipeline.__new__(FeaturePipeline)
    pipeline._fp_cfg = {
        "disp_strength_clip_low": 0.0,
        "disp_strength_clip_high": 3.0,
        "retest_depth_clip_low": 0.0,
        "retest_depth_clip_high": 3.0,
    }
    pipeline.df = pd.DataFrame({
        "atr": 0.01,
        "close": 100.0,
        "body_size": 0.2,
        "ema_fast": 100.0,
        "retest_flag": 0,
        "liquidity_sweep": 0,
    }, index=pd.RangeIndex(n))
    return pipeline


@pytest.mark.parametrize("direction", [-1, 1])
@pytest.mark.parametrize("sweep_column", [True, False])
def test_long_interval_counts_exactly_and_resets(direction, sweep_column):
    pipeline = _temporal_pipeline(65543)
    if sweep_column:
        pipeline.df.loc[[2, 65540], "liquidity_sweep"] = direction
    else:
        # Preserve the existing partial-pipeline fallback to retest events.
        pipeline.df = pipeline.df.drop(columns="liquidity_sweep")
        pipeline.df.loc[[2, 65540], "retest_flag"] = 1

    pipeline.compute_canonical_temporal_features()
    counts = pipeline.df["candles_since_sweep"]

    assert counts.iloc[:3].tolist() == [0, 0, 0]
    for elapsed in (1, 32767, 32768, 65535, 65536, 65537):
        assert counts.iloc[2 + elapsed] == elapsed
    assert counts.iloc[65540:].tolist() == [0, 1, 2]
    assert (counts >= 0).all()
    assert counts.dtype == np.dtype("int64")


def test_no_sweep_remains_zero_beyond_int16_boundary():
    pipeline = _temporal_pipeline(32770)
    pipeline.compute_canonical_temporal_features()
    assert pipeline.df["candles_since_sweep"].eq(0).all()
