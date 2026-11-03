"""Named rule sessions are encoded only when constructing a zone-model vector."""

from copy import deepcopy
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from engines.feature_cluster_similarity import _extract_vector, run_feature_cluster_similarity
from engines.zone_cluster_score import score_zone_cluster
from features.feature_schema import CANONICAL_FEATURE_ORDER


@pytest.mark.parametrize("label, ordinal", [
    ("asia", 0), ("london", 1), ("new_york", 2), ("overlap", 3), ("closed", 4),
    ("ASIA", 0), (" London ", 1), ("newyork", 2), ("ny", 2), ("asian", 0),
    ("off_session", 4), ("off-session", 4),
])
def test_named_session_uses_canonical_encoding_without_mutating_rule_inputs(label, ordinal):
    inputs = {"session": label, "close": 100.0, "ema_fast": 101.0,
              "rule_context": {"label": "leave named"}}
    before = deepcopy(inputs)
    assert _extract_vector(inputs, ["ema_fast", "session", "close"]) == [101.0, float(ordinal), 100.0]
    assert inputs == before


@pytest.mark.parametrize("value", [0, 1, 2, 3, 4, 0.0, 1.0, 2.0, 3.0, 4.0, "1.0"])
def test_preencoded_numeric_input_is_unchanged(value):
    assert _extract_vector({"session": value, "close": 100.0}, ["session", "close"]) == [float(value), 100.0]


def test_model_subset_without_session_does_not_validate_named_rule_session():
    inputs = {"close": 100.0, "session": "a label for a separate rule"}
    assert _extract_vector(inputs, ["close"]) == [100.0]
    assert inputs["session"] == "a label for a separate rule"


@pytest.mark.parametrize("invalid", ["unrecognised", "", None, {}])
def test_invalid_sessions_still_block_before_model_invocation(invalid):
    inputs = dict.fromkeys(CANONICAL_FEATURE_ORDER, 0.0)
    inputs["session"] = invalid
    model = Mock(return_value=1.0)
    result = run_feature_cluster_similarity(inputs, model, feature_order=["session"])
    assert result["passed"] is False
    assert result["valid"] is False
    model.assert_not_called()


def test_missing_model_input_still_raises():
    with pytest.raises(ValueError, match="required by the zone model"):
        _extract_vector({"close": 100.0}, ["session", "close"])


def test_non_session_strings_are_not_session_encoded():
    with pytest.raises(ValueError, match="coercion"):
        _extract_vector({"session": "london", "ema_fast": "london"}, ["ema_fast", "session"])


def test_real_pipeline_hook_store_reaches_zone_model_with_equivalent_vector():
    from core.feature_store import FeatureStore
    from features.feature_pipeline import FeaturePipeline, build_features
    from features.market_calendar import UTC_CALENDAR
    from runtime.live_engine_hook import _build_ohlcv_and_auxiliary

    n = 500
    rng = np.random.default_rng(42)
    raw = pd.DataFrame({
        "timestamp": pd.date_range("2024-01-01", periods=n, freq="15min"),
        "open": 100.0, "high": rng.uniform(102.0, 104.0, n),
        "low": rng.uniform(96.0, 98.0, n),
        "close": rng.uniform(99.0, 101.0, n), "volume": 100.0,
    })
    enriched, _ = FeaturePipeline(raw, calendar=UTC_CALENDAR).run()
    row = enriched.loc[enriched["session"] == 1].iloc[0]
    trade_data = build_features(row)
    trade_data["macd_hist"] = trade_data["macd_hist_z"]  # live feeder's explicit alias
    ohlcv, auxiliary = _build_ohlcv_and_auxiliary(trade_data)
    named = FeatureStore().process(0, row["timestamp"], ohlcv, auxiliary).features
    assert named["session"] == "london"
    before = deepcopy(named)
    model = Mock()
    model.feature_order = ["ema_fast", "session", "close"]
    model.check.return_value = {"score": 0.9, "top_scores": [0.9, 0.9]}
    options = dict(feature_cluster_similarity_cluster_threshold=0.25,
                   cluster_min_n=2, cluster_spread_max=0.15)

    named_result = score_zone_cluster(named, model, **options)
    numeric_result = score_zone_cluster({**named, "session": 1.0}, model, **options)

    assert named_result["passed"] is True
    assert named_result["vector"] == numeric_result["vector"]
    assert named_result["score"] == numeric_result["score"]
    assert model.check.call_count == 2
    assert named == before
