"""Exact target source -> typed context -> S16, including causal admission."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from features.feature_pipeline import FeaturePipeline, build_features
from features.feature_schema import CANONICAL_FEATURES
from features.market_calendar import UTC_CALENDAR
from features import strategy_context as sc
from features.structural_target_context import ExactTargetPublisher, available_target_price
from strategies.s16_structural_target import S16StructuralTarget


BAR = {"timestamp": "2026-01-02T00:00:00Z", "open": 2599.0, "high": 2602.0,
       "low": 2598.0, "close": 2600.0, "volume": 100.0}
CFG = {"sl_atr_mult": 1.0, "rr_multiple": 3.0, "base_confidence": 0.55,
       "rr_step": 0.05, "rr_cap": 5.0, "min_confidence": 0.5,
       "tp_rr_ratio": 2.0, "score_rr_scale": 2.0}


def _price(prefix, price, key=None):
    return {key or prefix: price, prefix + "_id": "fixture-" + prefix,
            prefix + "_formed_at": "2026-01-01T00:00:00Z",
            prefix + "_available_at": BAR["timestamp"]}


def _features(**values):
    return {**dict.fromkeys(CANONICAL_FEATURES, 0.0), "atr": 5.0 / 2600.0,
            "trend_bias": 1.0, **values}


def _score(**values):
    return S16StructuralTarget("XAUUSD", "M15", config=CFG).compute(_features(**values), BAR)


def test_saturated_distance_never_limits_exact_20_atr_target():
    result = _score(pdh_distance=1.0, **_price("pdh_level", 2700.0))
    assert result.signal == "BUY" and result.tp == 2700.0 and result.sl == 2595.0
    assert _score(pdh_distance=1.0).signal == "NO_TRADE"  # no approximate fallback


def test_sell_uses_nearest_exact_available_candidate_not_nearest_compressed_slot():
    result = _score(trend_bias=-1.0, eql_present=1.0, pdl_distance=1.0, eql_distance=1.0,
                    **_price("pdl_level", 2500.0), **_price("eql_level", 2580.0))
    assert result.signal == "SELL" and result.tp == 2580.0
    assert _score(**_price("pdh_level", 2590.0)).signal == "NO_TRADE"


@pytest.mark.parametrize("field,value", [
    ("pdh_level_id", ""), ("pdh_level_available_at", "2026-01-02T00:15:00Z"),
    ("pdh_level_formed_at", "2026-01-03T00:00:00Z"),
    ("pdh_level_available_at", "bad-time"), ("pdh_level_available_at", 0),
    ("pdh_level", float("inf")), ("pdh_level", -1.0), ("pdh_level", True),
])
def test_invalid_or_future_provenance_is_unavailable(field, value):
    values = {**_price("pdh_level", 2700.0), field: value}
    assert _score(**values).signal == "NO_TRADE"


def test_an_unavailable_candidate_does_not_hide_another_valid_target():
    values = {**_price("pdh_level", 2700.0), "pdh_level_available_at": "2026-01-03",
              **_price("eqh_level", 2620.0), "eqh_present": 1.0}
    assert _score(**values).tp == 2620.0


@pytest.mark.parametrize("trend,kind,side,near,far", [
    (1.0, "bear", -1.0, 2620.0, 2700.0), (-1.0, "bull", 1.0, 2580.0, 2500.0),
])
def test_rejection_targets_preserve_direction_and_near_edge(trend, kind, side, near, far):
    prefix = "rejection_" + kind + "_zone"
    edge = "low" if kind == "bear" else "high"
    other = "high" if kind == "bear" else "low"
    values = {**_price(prefix, near, prefix + "_" + edge), prefix + "_" + other: far,
              prefix + "_side": side, "rejection_" + kind + "_present": 1.0, "trend_bias": trend}
    assert _score(**values).tp == near
    assert _score(**{**values, prefix + "_side": -side}).signal == "NO_TRADE"


def _bar(index, timestamp, high=2602.0, low=2598.0, close=2600.0):
    return SimpleNamespace(index=index, timestamp=pd.Timestamp(timestamp), high=high, low=low,
                           open=close, close=close, volume=100.0)


def test_parent_price_is_published_only_after_closed_parent_admission():
    publisher = ExactTargetPublisher("XAUUSD", "M15")
    before = [_bar(0, "2026-01-01T23:45:00Z")]
    assert "pdh_level" not in publisher.publish(before, 2, 5.0, [], {})
    parent = _bar(0, "2026-01-01T00:00:00Z", 2700.0, 2500.0)
    current = before + [_bar(1, BAR["timestamp"])]
    first = publisher.publish(current, 2, 5.0, [parent], {})
    later = publisher.publish(current + [_bar(2, "2026-01-02T00:15:00Z")], 2, 5.0, [parent], {})
    assert first["pdh_level"] == 2700.0 and first["pdl_level"] == 2500.0
    assert first["pdh_level_available_at"] == pd.Timestamp(BAR["timestamp"]).isoformat()
    assert first["pdh_level_id"] == later["pdh_level_id"]
    assert first["pdh_level_available_at"] == later["pdh_level_available_at"]
    assert ExactTargetPublisher("", "M15").publish(current, 2, 5.0, [parent], {}) == {}


def test_cluster_publication_waits_for_confirmation_and_ids_ignore_array_offsets():
    bars = [_bar(i, pd.Timestamp("2026-01-01") + pd.Timedelta(minutes=15 * i), h, 90.0, 100.0)
            for i, h in enumerate([100, 110, 100, 110.1, 100])]
    publisher = ExactTargetPublisher("XAUUSD", "M15")
    for length in range(1, 5):
        prefix = bars[:length]
        assert "eqh_level" not in publisher.publish(prefix, 1, 2.0, [], sc.active_zone_bounds(prefix, 1))
    actual = publisher.publish(bars, 1, 2.0, [], sc.active_zone_bounds(bars, 1))
    assert actual["eqh_level"] == 110.1
    assert actual["eqh_level_formed_at"] == pd.Timestamp(bars[3].timestamp, tz="UTC").isoformat()
    assert actual["eqh_level_available_at"] == pd.Timestamp(bars[4].timestamp, tz="UTC").isoformat()
    shifted = [SimpleNamespace(**{**vars(bar), "index": bar.index + 100}) for bar in bars]
    other = ExactTargetPublisher("XAUUSD", "M15").publish(shifted, 1, 2.0, [], sc.active_zone_bounds(shifted, 1))
    assert actual["eqh_level_id"] == other["eqh_level_id"]


def test_pipeline_context_both_handoffs_and_s16_use_exact_source_prices():
    # Synthetic closed-bar fixture, explicit UTC test calendar; no historical P&L claim.
    n = 130
    index = np.arange(n, dtype=float)
    close = 2600.0 + 0.03 * index + np.sin(index / 5)
    f = pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=n, freq="15min"),
                      "open": close - 0.1, "close": close, "high": close + 1.5,
                      "low": close - 1.5, "volume": 100.0 + index % 11})
    f.loc[10, "high"] = 2700.0
    f.attrs["instrument"] = "XAUUSD"
    enriched, vectors = FeaturePipeline(f, timeframe="M15", calendar=UTC_CALENDAR).run()
    row = enriched.iloc[-1]
    canonical = build_features(row)
    arrays = sc.context_arrays(enriched, 2)
    identity = {"instrument": "XAUUSD", "timeframe": "M15", "timestamp": row["timestamp"]}
    live = sc.validate_context(sc.build_context(sc.context_for_row(arrays, len(enriched) - 1), **identity),
                               identity, canonical)
    replay = sc.row_context_values(arrays, len(enriched) - 1, identity, canonical)
    assert live == replay
    assert live["pdh_level"] == 2700.0
    assert all(name not in canonical for name in live)
    assert vectors.shape[1] == len(CANONICAL_FEATURES) == 79
    observed = {key: float(row[key]) for key in ("open", "high", "low", "close", "volume")}
    observed["timestamp"] = row["timestamp"]
    result = S16StructuralTarget("XAUUSD", "M15", config=CFG).compute(
        {**canonical, **live, "trend_bias": 1.0}, observed)  # controlled direction for target-path proof
    assert result.signal == "BUY" and result.tp == 2700.0
    prefix, _ = FeaturePipeline(f.iloc[:115].copy(), timeframe="M15", calendar=UTC_CALENDAR).run()
    before = prefix.iloc[-1]
    same = enriched.loc[enriched["timestamp"] == before["timestamp"]].iloc[0]
    for field in ("pdh_level", "pdh_level_id", "pdh_level_formed_at", "pdh_level_available_at"):
        assert before[field] == same[field]


def test_context_rejects_nonsensical_provenance_timestamp():
    identity = {"instrument": "XAUUSD", "timeframe": "M15", "timestamp": BAR["timestamp"]}
    with pytest.raises(ValueError, match="timestamp"):
        sc.validate_context(sc.build_context({"pdh_level_available_at": 0}, **identity), identity, {})
    assert available_target_price(_price("pdh_level", 2700.0), "pdh_level", "pdh_level", None) is None
