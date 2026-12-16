"""Causal reference regressions; exercise producers and registry, not copied feature math."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import math

import numpy as np
import pandas as pd
import pytest

from config_layer.crt_engine_v2 import Candle
from features.feature_pipeline import FeaturePipeline
from features.formula_registry import compute_derived, load_ontology
from features.registry.semantic_contracts import definition_hash
from features.smc.breaker import find_active_breaker
from features.smc.order_block import _find_break_events
from research.study.input_selection import (
    _column_for, candidate_inputs, input_unavailable_reason, tf_feature_frame, window_inputs,
)

CURRENT = {"normalization_basis": "atr_absolute", "sweep_semantics": "e01_lifecycle", "swing_window": 1}
DAY_FMS = ("FM-079", "FM-080", "FM-256", "FM-257")


def liquidity_frame():
    # Upper pivot 20 publishes at 2; upper pivot 18 at 4. Bar 5
    # sweeps 18 but leaves older 20 ACTIVE. No lower levels or BOS.
    close = np.array([15., 16., 15., 16., 15., 17., 16.])
    return pd.DataFrame({"high": [18., 20., 17., 18., 16., 19., 17.],
                         "low": 10., "close": close, "atr_relative": 2. / close,
                         "swing_high": [0, 0, 1, 0, 1, 0, 0], "swing_low": 0,
                         "last_swing_high_price": [np.nan, np.nan, 20., 20., 18., 18., 18.],
                         "break_of_structure": 0})


def run_liquidity(frame):
    pipeline = object.__new__(FeaturePipeline)
    pipeline.df = frame.copy()
    pipeline._fp_cfg = {"swing_window": 1, "liquidity_decay_coeff": -0.5}
    pipeline.compute_liquidity_distance()
    return pipeline.df


def test_fm025_uses_prior_active_book_not_latest_swing_or_bos():
    got = run_liquidity(liquidity_frame())
    assert got.loc[:2, "liquidity_distance"].isna().all()
    assert got.loc[4, "liquidity_distance"] == 2.5  # newly published 18 not admitted until next bar
    assert got.loc[5, "liquidity_distance"] == 0.5  # swept on this bar, still pre-open reference
    assert got.loc[6, "liquidity_distance"] == 2.0  # older 20 survives; latest 18 is consumed
    assert got.loc[6, "liquidity_proximity_score"] == pytest.approx(math.exp(-1.0))
    scalar = compute_derived("liquidity_distance", close=16., atr=2./16., levels=[20., math.nan])
    assert got.loc[6, "liquidity_distance"] == scalar


def test_fm025_prefix_stability_and_invalid_atr():
    frame = liquidity_frame()
    pd.testing.assert_series_equal(run_liquidity(frame).liquidity_distance.iloc[:6],
                                   run_liquidity(frame.iloc[:6]).liquidity_distance)
    frame["atr_relative"] = 0.
    assert run_liquidity(frame).liquidity_distance.isna().all()


def test_fm025_declaration_identifies_current_reference_selection():
    spec = load_ontology()["derived_metrics"]["liquidity_distance"]
    assert spec["version"] == 3
    assert "bos_level" not in spec["depends_on"] + spec["source_inputs"]
    assert "t-1" in spec["reference_selection"]
    assert "ACTIVE" in spec["reference_selection"]
    assert spec["definition_hash"] == definition_hash(spec)


def candles(ohlc, mirrored=False):
    result = []
    for i, (o, h, lo, c) in enumerate(ohlc):
        if mirrored:
            o, h, lo, c = 20-o, 20-lo, 20-h, 20-c
        result.append(Candle(timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc)+timedelta(hours=i),
                             open=o, high=h, low=lo, close=c, volume=1., index=i))
    return result


PRECONFIRM = [(8., 9., 8., 8.5), (10., 10., 8., 9.), (6., 7., 6., 7.), (11., 12., 11., 12.)]


@pytest.mark.parametrize("mirrored", [False, True])
def test_breaker_cannot_use_violation_before_ob_confirmation(mirrored):
    bars = candles(PRECONFIRM, mirrored)
    events = _find_break_events(bars, 1)
    assert events == [(3, not mirrored)]
    assert find_active_breaker(bars, 1) is None
    assert find_active_breaker(bars, 1, events) is None
    assert compute_derived("breaker_present", window=bars, k=1) == 0.
    assert compute_derived("breaker_distance", window=bars, k=1, atr=2.) == 0.
    assert math.isnan(compute_derived("breaker_distance_direct_atr", window=bars, k=1, atr=2.))


@pytest.mark.parametrize("mirrored", [False, True])
def test_breaker_forms_after_confirmation_and_retires_on_later_touch(mirrored):
    bars = candles(PRECONFIRM+[(7., 7.5, 6., 7.)], mirrored)
    zone = find_active_breaker(bars, 1)
    assert zone is not None and zone.bullish is mirrored
    assert compute_derived("breaker_present", window=bars, k=1) == 1.
    assert compute_derived("breaker_distance", window=bars, k=1, atr=2.) == pytest.approx(math.tanh(.5))
    assert compute_derived("breaker_distance_direct_atr", window=bars, k=1, atr=2.) == .5
    assert math.isnan(compute_derived("breaker_distance", window=bars, k=1, atr=0.))
    assert math.isnan(compute_derived("breaker_distance_direct_atr", window=bars, k=1, atr=0.))
    touched = candles(PRECONFIRM+[(7., 7.5, 6., 7.), (8.2, 8.5, 7.8, 8.1)], mirrored)
    assert find_active_breaker(touched, 1) is None


@pytest.mark.parametrize("mirrored", [False, True])
def test_breaker_violation_is_strict_not_edge_equality(mirrored):
    bars = candles(PRECONFIRM+[(8., 8., 8., 8.)], mirrored)
    assert find_active_breaker(bars, 1) is None


@pytest.mark.parametrize("fid", DAY_FMS)
def test_daily_distance_columns_cannot_be_admitted_on_weekly_bars(fid):
    ont = load_ontology()
    c = next(c for c in candidate_inputs(ont)[0] if c.fm_id == fid)
    key = (ont[c.section][c.name].get("lineage") or {}).get("vector_key")
    column = key if isinstance(key, str) else c.name
    assert _column_for(c, ont, [column], cfg=CURRENT, timeframe="W1") is None
    assert "D1_REFERENCE_UNAVAILABLE" in input_unavailable_reason(fid, "W1")
    for tf in ("M15", "H1", "H4", "D1"):
        assert _column_for(c, ont, [column], cfg=CURRENT, timeframe=tf) == column


@pytest.mark.parametrize("tf", ["M15", "H1", "H4", "D1", "W1"])
def test_fm325_requires_explicit_source_admission_even_if_column_is_present(tf):
    ont = load_ontology()
    c = next(c for c in candidate_inputs(ont)[0] if c.fm_id == "FM-325")
    assert _column_for(c, ont, [c.name], cfg=CURRENT, timeframe=tf) is None
    assert "QUOTE_SPREAD_NOT_ADMITTED" in input_unavailable_reason(c.fm_id, tf)


def test_feature_adapter_and_empty_window_report_expose_exclusions(monkeypatch):
    import features.feature_pipeline as pipeline_module
    import features.scale_free as scale_module
    import research.study.timeframe_stack as stack_module

    ont = load_ontology()
    cs, _ = candidate_inputs(ont)
    names = {c.name for c in cs}
    for c in cs:
        key = (ont[c.section][c.name].get("lineage") or {}).get("vector_key")
        if isinstance(key, str):
            names.add(key)
    enriched = pd.DataFrame({name: [1.] for name in names})
    enriched["timestamp"] = [datetime(2026, 1, 5, tzinfo=timezone.utc)]
    monkeypatch.setattr(pipeline_module, "FeaturePipeline", lambda *a, **kw:
                        SimpleNamespace(run=lambda: (enriched.copy(), None)))
    monkeypatch.setattr(scale_module, "scale_free_frame", lambda df, **kw: pd.DataFrame(index=df.index))
    monkeypatch.setattr(stack_module, "feature_cfg", lambda tf: CURRENT)
    bar = SimpleNamespace(timestamp=enriched.timestamp[0], open=1., high=2., low=.5, close=1., volume=1.)
    frame, measured, status = tf_feature_frame("W1", [bar], [bar], None, spread_frame=None,
                                              point=.01, ontology=ont, candidates=cs)
    excluded = set(DAY_FMS) | {"FM-325"}
    assert status == "OK" and not excluded.intersection(measured)
    assert set(frame.attrs["research_input_exclusions"]) == excluded
    _, report = window_inputs({tf: ([], [], []) for tf in stack_module.STACK}, None,
                              spread_frame=None, point=.01, ontology=ont)
    assert set(report["timeframes"]["W1"]["excluded_inputs"]) == excluded
