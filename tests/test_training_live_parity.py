"""F-131: live FeatureStore == batch on every canonical feature (semantic alignment is a hard constraint).

Pins three things:
  1. the live store measures FM-025/026 liquidity distance/pressure to the nearest still-ACTIVE level
     from a level book CARRIED across bars, so a level older than the max_history OHLCV ring is not
     forgotten (the defect: live rebuilt the book from the ring and disagreed with batch);
  2. FeatureStore.warm() replays earlier bars so a store started mid-history has the same book;
  3. the end-to-end probe (scripts/analysis/training_live_parity.py) reports zero mismatching
     features through the real live boundary (live_engine_hook -> FeatureStore).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from features.causal_structure import causal_structure_at_bar, causal_structure_series
from features.feature_schema import CANONICAL_FEATURES
from tests.test_fc1a_swing_causal import _synthetic

ROOT = Path(__file__).resolve().parents[1]
LIQ = ("liquidity_distance", "liquidity_proximity_score")
ATR = 0.01


def _process(store, raw, start=0):
    out = {k: [] for k in LIQ}
    for i, row in raw.iloc[start:].iterrows():
        ohlcv = {k: float(row[k]) for k in ("open", "high", "low", "close", "volume")}
        aux = {k: 0.0 for k in CANONICAL_FEATURES if k not in ohlcv}
        aux.update(atr_relative=ATR, session=1, volume_ratio=1.0)
        frame = store.process(i, row["timestamp"], ohlcv, aux)
        for k in LIQ:
            out[k].append(float(frame.features[k]))
    return {k: np.array(v) for k, v in out.items()}


def _batch(raw):
    return causal_structure_series(raw["high"].to_numpy(), raw["low"].to_numpy(), raw["close"].to_numpy(),
                                   np.full(len(raw), ATR))


def test_live_liquidity_uses_the_carried_level_book_not_the_ring():
    from core.feature_store import FeatureStore

    raw, ring = _synthetic(400), 30
    live = _process(FeatureStore(max_history=ring), raw)
    batch = _batch(raw)
    for k in LIQ:
        np.testing.assert_allclose(live[k], batch[k], rtol=1e-9, atol=1e-12, equal_nan=True, err_msg=k)
    # Non-vacuity: rebuilding the book from the last `ring` bars (the pre-F-131 live behaviour)
    # must disagree somewhere, or this test would not exercise the defect.
    h, lo, c = raw["high"].to_numpy(), raw["low"].to_numpy(), raw["close"].to_numpy()
    ring_only = np.array([
        causal_structure_at_bar(h[max(0, i - ring + 1): i + 1], lo[max(0, i - ring + 1): i + 1],
                                c[max(0, i - ring + 1): i + 1], np.full(min(ring, i + 1), ATR))["liquidity_distance"]
        for i in range(len(raw))])
    assert (~np.isclose(ring_only, batch["liquidity_distance"], equal_nan=True)).sum() > 0


def test_warm_replays_history_so_a_mid_history_store_matches_batch():
    from core.feature_store import FeatureStore

    raw, start = _synthetic(300), 120
    store = FeatureStore(max_history=40)
    n = store.warm([{"high": float(r.high), "low": float(r.low), "close": float(r.close)}
                    for r in raw.iloc[:start].itertuples(index=False)])
    assert n == start
    live = _process(store, raw, start)
    batch = _batch(raw)
    for k in LIQ:
        np.testing.assert_allclose(live[k], batch[k][start:], rtol=1e-9, atol=1e-12, equal_nan=True, err_msg=k)


def test_probe_reports_zero_mismatching_features_through_the_live_boundary():
    sys.path.insert(0, str(ROOT / "scripts" / "analysis"))
    import training_live_parity as tlp

    raw = _synthetic(600)
    raw.attrs["instrument"] = "XAUUSD"
    report = tlp.run_parity(raw, max_history=120)   # ring far shorter than the history
    assert report["compared_rows"] > 400 and report["warm_bars"] > 0
    assert report["features"] == len(CANONICAL_FEATURES)
    bad = {f["feature"]: f for f in report["per_feature"] if f["mismatch_rows"]}
    assert not bad, bad


def test_probe_compares_session_through_the_declared_encoder():
    sys.path.insert(0, str(ROOT / "scripts" / "analysis"))
    import pandas as pd
    import training_live_parity as tlp

    frame = pd.DataFrame({k: [0.0, 0.0] for k in CANONICAL_FEATURES})
    frame["timestamp"] = pd.date_range("2024-01-01", periods=2, freq="15min")
    batch = frame.copy()
    batch["session"] = np.array([1, 2], dtype=np.int8)
    live = frame.copy()
    live["session"] = ["london", "asia"]                 # row 1 disagrees
    res = {r["feature"]: r for r in tlp.compare(batch, live)}
    assert res["session"]["mismatch_rows"] == 1 and res["session"]["first_rows"] == [1]
