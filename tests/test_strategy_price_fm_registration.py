"""Contracts for registered, non-vector strategy price observations."""
from pathlib import Path
from types import SimpleNamespace
import json
import math

import numpy as np
import pandas as pd
import pytest

from features.feature_pipeline import FeaturePipeline
from features.feature_schema import CANONICAL_FEATURES
from features.formula_registry import compute_derived, load_ontology, validate_registry
from features.smc import levels


def _bar(index, high, low, close=100.0):
    return SimpleNamespace(index=index, high=high, low=low, close=close,
                           timestamp=pd.Timestamp("2026-01-01") + pd.Timedelta(minutes=15 * index))


def test_six_identities_are_registered_without_model_vector_changes():
    ontology = load_ontology()
    for section, name, fid in (
        ("rolling_indicators", "bb_upper", "FM-147"),
        ("rolling_indicators", "bb_lower", "FM-148"),
        ("derived_metrics", "pdh_level", "FM-149"),
        ("derived_metrics", "pdl_level", "FM-150"),
        ("derived_metrics", "eqh_level", "FM-151"),
        ("derived_metrics", "eql_level", "FM-152"),
    ):
        spec = ontology[section][name]
        assert spec["id"] == fid
        assert spec["lifecycle"] == "registered"
        assert spec["lineage"]["vector_key"] == []
        assert name not in CANONICAL_FEATURES
    assert validate_registry() == []


def _indicators(closes):
    root = Path(__file__).resolve().parents[1]
    version = (root / "configs/production/ACTIVE_VERSION").read_text().strip()
    cfg = json.loads((root / "configs/production" / (version + ".json")).read_text())["feature_pipeline"]
    cfg = dict(cfg, bb_period=4, bb_std=2.0)
    series = pd.Series(closes, dtype=float)
    frame = pd.DataFrame({"close": series, "high": series + 1, "low": series - 1})
    holder = SimpleNamespace(df=frame, _fp_cfg=cfg)
    FeaturePipeline.compute_indicators(holder)
    return holder.df


def test_bollinger_preserves_sample_std_full_window_and_flat_price():
    frame = _indicators([1, 2, 3, 4, 10, 10, 10, 10])
    assert frame["bb_upper"].iloc[:3].isna().all()
    assert frame["bb_lower"].iloc[:3].isna().all()
    assert frame["bb_upper"].iloc[3] == pytest.approx(2.5 + 2 * math.sqrt(5 / 3))
    assert frame["bb_lower"].iloc[3] == pytest.approx(2.5 - 2 * math.sqrt(5 / 3))
    assert frame["bb_upper"].iloc[-1] == pytest.approx(10)
    assert frame["bb_lower"].iloc[-1] == pytest.approx(10)


def test_bollinger_is_unchanged_by_future_appended_bars():
    closes = [1, 2, 3, 4, 7, 3, 8, 2]
    complete = _indicators(closes)
    for length in (4, 5, 7):
        prefix = _indicators(closes[:length])
        for name in ("bb_upper", "bb_lower"):
            np.testing.assert_allclose(prefix[name], complete[name].iloc[:length], equal_nan=True)


def test_closed_parent_prices_are_exact_and_missing_is_not_zero():
    assert compute_derived("pdh_level", d1_parent_history=[]) is None
    assert compute_derived("pdl_level", d1_parent_history=[]) is None
    parents = [_bar(0, 2700.0, 2500.0, 2600.0)]
    assert compute_derived("pdh_level", d1_parent_history=parents) == 2700.0
    assert compute_derived("pdl_level", d1_parent_history=parents) == 2500.0
    distance, _ = levels.pdh_pdl_distance(2600.0, parents, 5.0)
    assert distance == 1.0  # tanh(20) is saturated; the exact price still survives.
    later = parents + [_bar(1, 2800.0, 2400.0, 2600.0)]
    assert compute_derived("pdh_level", d1_parent_history=later) == 2800.0
    assert compute_derived("pdh_level", d1_parent_history=parents) == 2700.0


@pytest.mark.parametrize("name,kind", [("eqh_level", "high"), ("eql_level", "low")])
def test_equal_prices_reuse_finder_selection_and_wait_for_confirmation(name, kind):
    if kind == "high":
        bars = [_bar(i, h, 90.0) for i, h in enumerate([100, 110, 100, 110.1, 100])]
        expected = 110.1
    else:
        bars = [_bar(i, 110.0, lo, 105.0) for i, lo in enumerate([100, 90, 100, 90.1, 100])]
        expected = 90.1
    args = {"k": 1, "atr": 2.0, "tolerance_atr": 0.1, "max_swings": 8}
    # A second pivot exists at bar 3 but cannot be known until bar 4.
    for length in range(5):
        assert compute_derived(name, window=bars[:length], **args) is None
    price = compute_derived(name, window=bars, **args)
    assert price == pytest.approx(expected)
    selected = levels.find_equal_clusters(bars, **args)[0 if kind == "high" else 1]
    assert price == selected.price
    assert compute_derived(name, window=bars, **dict(args, atr=0.0)) is None
    assert compute_derived(name, window=bars, **dict(args, tolerance_atr=0.001)) is None
