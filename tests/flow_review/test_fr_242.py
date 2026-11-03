"""FR-242: batch drift counts and warning honor the injected monitor threshold."""

from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from features import feature_pipeline
from features.feature_monitor import FeatureMonitor


@pytest.mark.parametrize("threshold, expected_flags", [(0.5, 12), (1.25, 1), (1.5, 1), (2.5, 1), (10.0, 0)])
def test_batch_uses_monitor_threshold_and_reports_it(monkeypatch, threshold, expected_flags):
    pipeline = feature_pipeline.FeaturePipeline.__new__(feature_pipeline.FeaturePipeline)
    pipeline.monitor = FeatureMonitor(soft_threshold=threshold)
    # Warmup alternates +/-1; the last row has a Z-score between 2.5 and 3.
    values = [-1.0, 1.0] * 20 + [3.0]
    frame = pd.DataFrame({
        "retest_depth": values,
        "body_ratio": values,
        "disp_strength": values,
    })
    vectors = np.zeros((len(frame), 3), dtype=np.float32)
    # Isolate run()'s monitoring integration; feature production is independent of drift.
    stages = """compute_price_features compute_volume_features compute_indicators
        compute_trend_features compute_volatility_regime compute_context
        compute_structure_liquidity compute_normalization compute_canonical_price_features
        compute_canonical_volatility_features compute_canonical_ema_features
        compute_canonical_trend_features compute_canonical_structure_features
        compute_canonical_temporal_features compute_liquidity_distance promote_volume_spike
        compute_canonical_session compute_smc_features compute_candle_patterns
        log_critical_feature_health""".split()
    for stage in stages:
        monkeypatch.setattr(pipeline, stage, lambda: None)
    monkeypatch.setattr(pipeline, "finalize", lambda: frame)
    monkeypatch.setattr(pipeline, "build_feature_vector", lambda: vectors)
    logger = Mock()
    monkeypatch.setattr(feature_pipeline, "logger", logger)

    out_frame, out_vectors = pipeline.run()

    assert out_frame is frame
    assert out_vectors is vectors
    assert pipeline.monitor.stats()["n_total"] == len(frame)
    assert pipeline.monitor.stats()["n_drift_detected"] == expected_flags
    if expected_flags:
        logger.warning.assert_called_once()
        args = logger.warning.call_args.args
        assert args[1:] == (expected_flags, len(frame), threshold)
        assert f"Z > {threshold}" in args[0] % args[1:]
    else:
        logger.warning.assert_not_called()
        logger.info.assert_called_once()
