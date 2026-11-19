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
        # level_retest (FM-311) reads these; values are the active config's.
        "retest_lookback": 10,
        "retest_atr_band_mult": 1.0,
    }
    pipeline.df = pd.DataFrame({
        "atr_relative": 0.01,   # schema 13.0 name of the close-relative ATR (F-135)
        "high": 100.5,
        "low": 99.5,
        "structure_break_event": 0,   # no structure break -> no level retest; isolates the sweep counter
        "structure_break_level": np.nan,
        "close": 100.0,
        "body_size": 0.2,
        "ema_fast": 100.0,
        "retest_flag": 0,
        "liquidity_sweep": 0,
    }, index=pd.RangeIndex(n))
    return pipeline


# Contract as of schema 13.0 (feature_pipeline.compute_canonical_temporal_features): before the first
# sweep the age is UNKNOWN (NaN, with candles_since_sweep_valid False), not 0; the sweep bar itself is 0;
# a missing liquidity_sweep column raises instead of falling back to retest events (no inferred founding).
@pytest.mark.parametrize("direction", [-1, 1])
def test_long_interval_counts_exactly_and_resets(direction):
    pipeline = _temporal_pipeline(65543)
    pipeline.df.loc[[2, 65540], "liquidity_sweep"] = direction

    pipeline.compute_canonical_temporal_features()
    counts = pipeline.df["candles_since_sweep"]

    assert counts.iloc[:2].isna().all()
    assert counts.iloc[2] == 0
    for elapsed in (1, 32767, 32768, 65535, 65536, 65537):
        assert counts.iloc[2 + elapsed] == elapsed
    assert counts.iloc[65540:].tolist() == [0, 1, 2]
    assert (counts.dropna() >= 0).all()
    assert counts.dtype == np.dtype("float64")
    assert pipeline.df["candles_since_sweep_valid"].tolist() == [False, False] + [True] * 65541


def test_missing_sweep_column_is_refused_not_inferred_from_retests():
    pipeline = _temporal_pipeline(10)
    pipeline.df = pipeline.df.drop(columns="liquidity_sweep")
    pipeline.df.loc[[2], "retest_flag"] = 1
    with pytest.raises(ValueError, match="missing liquidity_sweep dependency"):
        pipeline.compute_canonical_temporal_features()


def test_no_sweep_stays_unknown_beyond_int16_boundary():
    pipeline = _temporal_pipeline(32770)
    pipeline.compute_canonical_temporal_features()
    assert pipeline.df["candles_since_sweep"].isna().all()
    assert not pipeline.df["candles_since_sweep_valid"].any()
