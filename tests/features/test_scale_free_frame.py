"""scale_free_frame: the whole-column form of FM-315..FM-334 (owner ruling 2026-11-23, step 2).

Synthetic bars only. Each column must equal the registered scalar conversion applied bar by
bar to the same sources, through compute_derived (the registry dispatch), so the column form
cannot drift from the scalar identity.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from features.feature_pipeline import FeaturePipeline
from features.level_lifecycle import nearest_active_levels
from features.market_calendar import UTC_CALENDAR
from features.registry import FORMULA_REGISTRY, compute_derived, load_ontology
from features.scale_free import scale_free_entries, scale_free_frame

ROOT = Path(__file__).resolve().parents[2]


def _fp_cfg():
    version = (ROOT / "configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    return json.loads((ROOT / "configs/production" / f"{version}.json").read_text(encoding="utf-8"))["feature_pipeline"]


@pytest.fixture(scope="module")
def frame():
    rng = np.random.default_rng(21)
    n = 700
    c = 2000 + np.cumsum(rng.normal(0, 2.5, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.uniform(0, 2, n)
    lo = np.minimum(o, c) - rng.uniform(0, 2, n)
    raw = pd.DataFrame({"timestamp": pd.date_range("2026-01-05", periods=n, freq="15min"),
                        "open": o, "high": h, "low": lo, "close": c,
                        "volume": rng.integers(100, 1000, n)})
    out, _vec = FeaturePipeline(raw, calendar=UTC_CALENDAR).run()   # synthetic: no corpus calendar tag
    return out


class TestScaleFreeFrame:
    def test_every_column_equals_the_scalar_identity_bar_by_bar(self, frame):
        ont, k = load_ontology(), _fp_cfg()["swing_window"]
        sf = scale_free_frame(frame, swing_window=k, ontology=ont)
        entries = scale_free_entries(ont)
        assert list(sf.columns) == list(entries) and len(sf) == len(frame)
        up, lo = nearest_active_levels(frame["high"].to_numpy(float), frame["low"].to_numpy(float),
                                       frame["close"].to_numpy(float), frame["swing_high"].to_numpy(),
                                       frame["swing_low"].to_numpy(), k=k)
        prim = FORMULA_REGISTRY[ont["primitives"]["total_wick"]["impl"]]      # FM-005, scalar
        tw = np.array([prim(o, h, lo_, c) for o, h, lo_, c in
                       frame[["open", "high", "low", "close"]].itertuples(index=False)])
        src = {"total_wick": tw,
               "nearest_active_swing_high_level": up, "nearest_active_swing_low_level": lo,
               "atr_absolute": frame["atr_14_raw"].to_numpy(float)}
        get = lambda name, i: (src[name][i] if name in src else float(frame[name].iloc[i]))
        checked = 0
        for name, spec in entries.items():
            deps = spec["depends_on"]
            for i in range(0, len(frame), 7):
                if spec["conversion"] == "size_over_atr":
                    if deps[0] == "spread_price":
                        assert math.isnan(sf[name].iloc[i]), name      # live quote: no history
                        continue
                    want = compute_derived(name, ontology=ont, size=get(deps[0], i), atr=get("atr_absolute", i))
                elif spec["conversion"] == "level_distance_atr":
                    want = compute_derived(name, ontology=ont, close=get("close", i), level=get(deps[1], i),
                                           atr=get("atr_absolute", i))
                else:                                                   # bar spread absent here
                    assert math.isnan(sf[name].iloc[i]), name
                    continue
                got = sf[name].iloc[i]
                assert (math.isnan(got) and math.isnan(want)) or math.isclose(got, want, rel_tol=1e-12,
                                                                              abs_tol=1e-12), (name, i)
                checked += 1
        assert checked > 1500
        # the synthetic path reaches real values, not only NaN
        for name in ("sweep_upper_overshoot_atr", "nearest_active_swing_low_distance_atr", "ema_fast_distance_atr"):
            assert np.isfinite(sf[name]).sum() > 100, name

    def test_bar_spread_column_uses_the_point(self, frame):
        f = frame.copy()
        f["spread"] = np.arange(len(f)) % 40
        point = 0.01
        sf = scale_free_frame(f, swing_window=_fp_cfg()["swing_window"], point=point)
        for i in range(0, len(f), 11):
            want = compute_derived("bar_spread_atr", size=None, points=float(f["spread"].iloc[i]), point=point,
                                   atr=float(f["atr_14_raw"].iloc[i]))
            got = sf["bar_spread_atr"].iloc[i]
            assert (math.isnan(got) and math.isnan(want)) or math.isclose(got, want, rel_tol=1e-12)

    def test_bar_spread_needs_a_point(self, frame):
        f = frame.assign(spread=10)
        with pytest.raises(ValueError, match="symbol point"):
            scale_free_frame(f, swing_window=2)
        with pytest.raises(ValueError, match="symbol point"):
            scale_free_frame(f, swing_window=2, point=0.0)

    def test_missing_pipeline_column_raises(self, frame):
        with pytest.raises(KeyError, match="bb_upper"):
            scale_free_frame(frame.drop(columns=["bb_upper"]), swing_window=2)
