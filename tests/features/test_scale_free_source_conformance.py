"""Source conformance for the 19 FMs behind FM-315..FM-333 (+ FM-074, their ATR denominator).

Owner 2026-11-23 ("Verify"): each source's implementation is checked against its DECLARED
formula with an oracle written here from the ontology text, on synthetic bars only. The oracle
never calls the implementation it checks. Active-config periods (feature_pipeline) are used.

Sources: FM-001..005 candle_math; FM-040 true_range, FM-074 atr_absolute, FM-147/148 Bollinger,
FM-047/048 MACD (compute_indicators); FM-043/044 EMA (compute_canonical_ema_features);
FM-066/067 last swing price (compute_structure_liquidity); FM-140/141 nearest active level and
FM-296/297 sweep overshoot (level_lifecycle, MKT-L01); FM-285 spread_price (mt5_measurements).
"""
import inspect
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from features.feature_pipeline import FeaturePipeline
from features.level_lifecycle import nearest_active_levels, swing_level_sweeps
from features.mt5_measurements import spread_price
from features.registry import FORMULA_REGISTRY, load_ontology

ROOT = Path(__file__).resolve().parents[2]


def _fp_cfg():
    version = (ROOT / "configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    return json.loads((ROOT / "configs/production" / f"{version}.json").read_text(encoding="utf-8"))["feature_pipeline"]


def _bars(n=400, seed=3):
    rng = np.random.default_rng(seed)
    close = 2000 + np.cumsum(rng.normal(0, 2.5, n))
    open_ = np.r_[close[0], close[:-1]] + rng.normal(0, 0.4, n)
    high = np.maximum(open_, close) + rng.exponential(1.5, n)
    low = np.minimum(open_, close) - rng.exponential(1.5, n)
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close})


def _holder(df, cfg):
    return SimpleNamespace(df=df.copy(), _fp_cfg=cfg)


# ── independent oracles (from the declared formula text) ───────────────────────────────────

def _ema(x, span):
    a, out = 2.0 / (span + 1.0), np.empty(len(x))
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def _sma(x, p):
    out = np.full(len(x), np.nan)
    for i in range(p - 1, len(x)):
        w = x[i - p + 1:i + 1]
        out[i] = np.nan if np.isnan(w).any() else w.mean()
    return out


def _sample_std(x, p):
    out = np.full(len(x), np.nan)
    for i in range(p - 1, len(x)):
        out[i] = np.std(x[i - p + 1:i + 1], ddof=1)
    return out


def _true_range(h, l, c):
    tr = np.full(len(c), np.nan)
    for i in range(1, len(c)):
        tr[i] = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
    return tr


def _strict_pivots(x, k, sign):
    """Centered pivot over 2k+1 bars, strict extreme (a tie is not a pivot); full window only."""
    out = np.zeros(len(x), dtype=bool)
    for t in range(k, len(x) - k):
        others = np.r_[x[t - k:t], x[t + 1:t + k + 1]]
        out[t] = (x[t] > others.max()) if sign > 0 else (x[t] < others.min())
    return out


def _last_swing_price(x, pivots, k):
    """FM-066/067: forward-fill of the pivot price, published k bars after the pivot (FC1-A)."""
    out, last = np.full(len(x), np.nan), np.nan
    for i in range(len(x)):
        t = i - k
        if t >= 0 and pivots[t]:
            last = x[t]
        out[i] = last
    return out


def _lifecycle(h, l, c, piv_h, piv_l, k):
    """MKT-L01 from the declaration: a pivot at t is a level available at t+k; tested from that bar;
    SWEPT = pierce strictly beyond and close strictly back inside; else BROKEN = close strictly beyond.
    Returns nearest active (upper, lower) after each bar, and per-bar max overshoot per side."""
    n = len(c)
    levels = []  # [price, side, available_at, alive]
    up_near, lo_near = np.full(n, np.nan), np.full(n, np.nan)
    up_os, lo_os = np.zeros(n), np.zeros(n)
    for i in range(n):
        t = i - k
        if t >= 0 and piv_h[t]:
            levels.append([h[t], "U", i, True])
        if t >= 0 and piv_l[t]:
            levels.append([l[t], "L", i, True])
        for lv in levels:
            price, side, avail, alive = lv
            if not alive or avail > i:
                continue
            if side == "U":
                if h[i] > price and c[i] < price:
                    lv[3] = False
                    up_os[i] = max(up_os[i], h[i] - price)
                elif c[i] > price:
                    lv[3] = False
            else:
                if l[i] < price and c[i] > price:
                    lv[3] = False
                    lo_os[i] = max(lo_os[i], price - l[i])
                elif c[i] < price:
                    lv[3] = False
        ups = [lv[0] for lv in levels if lv[3] and lv[1] == "U" and lv[2] <= i]
        los = [lv[0] for lv in levels if lv[3] and lv[1] == "L" and lv[2] <= i]
        up_near[i] = min(ups) if ups else np.nan
        lo_near[i] = max(los) if los else np.nan
    return up_near, lo_near, up_os, lo_os


# ── checks ─────────────────────────────────────────────────────────────────────────────────

class TestCandlePrimitives:
    def test_fm001_to_fm005_match_declared_formula(self):
        ont = load_ontology()["primitives"]
        oracle = {
            "body_size": lambda o, h, l, c: abs(c - o),
            "candle_range": lambda o, h, l, c: h - l,
            "upper_wick": lambda o, h, l, c: h - max(o, c),
            "lower_wick": lambda o, h, l, c: min(o, c) - l,
            "total_wick": lambda o, h, l, c: (h - max(o, c)) + (min(o, c) - l),
        }
        df = _bars(300)
        for name, f in oracle.items():
            fn = FORMULA_REGISTRY[ont[name]["impl"]]
            params = inspect.signature(fn).parameters
            for o, h, l, c in df[["open", "high", "low", "close"]].itertuples(index=False):
                bar = {"open_": o, "high": h, "low": l, "close": c}
                assert fn(**{p: bar[p] for p in params}) == pytest.approx(f(o, h, l, c), abs=1e-12), name


class TestIndicators:
    def test_true_range_atr_bollinger_macd_match_declared_formulas(self):
        cfg, df = _fp_cfg(), _bars()
        holder = _holder(df, cfg)
        FeaturePipeline.compute_indicators(holder)
        out = holder.df
        h, l, c = df["high"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy()
        tr = _true_range(h, l, c)
        np.testing.assert_allclose(out["true_range"], tr, rtol=1e-12, equal_nan=True)            # FM-040
        np.testing.assert_allclose(out["atr_14_raw"], _sma(tr, cfg["atr_period"]), rtol=1e-9,
                                   equal_nan=True)                                               # FM-074
        mid, sd = _sma(c, cfg["bb_period"]), _sample_std(c, cfg["bb_period"])
        np.testing.assert_allclose(out["bb_upper"], mid + cfg["bb_std"] * sd, rtol=1e-9, equal_nan=True)  # FM-147
        np.testing.assert_allclose(out["bb_lower"], mid - cfg["bb_std"] * sd, rtol=1e-9, equal_nan=True)  # FM-148
        line = _ema(c, cfg["macd_fast"]) - _ema(c, cfg["macd_slow"])
        np.testing.assert_allclose(out["macd_line"], line, rtol=1e-9, atol=1e-9)                  # FM-047
        np.testing.assert_allclose(out["macd_signal"], _ema(line, cfg["macd_signal"]), rtol=1e-9,
                                   atol=1e-9)                                                    # FM-048

    def test_ema_fast_slow_match_declared_formula_to_float32_storage(self):
        cfg, df = _fp_cfg(), _bars()
        df["atr_relative"] = 0.001
        holder = _holder(df, cfg)
        FeaturePipeline.compute_canonical_ema_features(holder)
        c = df["close"].to_numpy()
        for col, span in (("ema_fast", cfg["ema_fast_span"]), ("ema_slow", cfg["ema_slow_span"])):  # FM-043/044
            assert holder.df[col].dtype == np.float32
            np.testing.assert_allclose(holder.df[col].to_numpy(np.float64), _ema(c, span), rtol=1e-6)


class TestSwingAndLevels:
    def _structure(self, df, cfg):
        holder = _holder(df, cfg)
        FeaturePipeline.compute_indicators(holder)
        holder.df["atr_relative"] = holder.df["atr_14_raw"] / holder.df["close"]
        FeaturePipeline.compute_structure_liquidity(holder)
        return holder.df

    def test_last_swing_price_matches_declared_causal_publication(self):
        cfg, df = _fp_cfg(), _bars()
        k = cfg["swing_window"]
        out = self._structure(df, cfg)
        h, l = df["high"].to_numpy(), df["low"].to_numpy()
        np.testing.assert_allclose(out["last_swing_high_price"], _last_swing_price(h, _strict_pivots(h, k, +1), k),
                                   rtol=0, equal_nan=True)                                       # FM-066
        np.testing.assert_allclose(out["last_swing_low_price"], _last_swing_price(l, _strict_pivots(l, k, -1), k),
                                   rtol=0, equal_nan=True)                                       # FM-067

    def test_nearest_active_level_and_overshoot_match_mkt_l01(self):
        cfg, df = _fp_cfg(), _bars(600, seed=9)
        k = cfg["swing_window"]
        h, l, c = (df[x].to_numpy() for x in ("high", "low", "close"))
        ph, pl = _strict_pivots(h, k, +1), _strict_pivots(l, k, -1)
        sh, sl = np.r_[np.zeros(k), ph[:-k]].astype(int), np.r_[np.zeros(k), pl[:-k]].astype(int)
        exp_up, exp_lo, exp_uos, exp_los = _lifecycle(h, l, c, ph, pl, k)
        up, lo = nearest_active_levels(h, l, c, sh, sl, k=k)                                     # FM-140/141
        np.testing.assert_allclose(up, exp_up, rtol=0, equal_nan=True)
        np.testing.assert_allclose(lo, exp_lo, rtol=0, equal_nan=True)
        _u, _d, uos, los = swing_level_sweeps(h, l, c, sh, sl, k=k)[:2] + swing_level_sweeps(
            h, l, c, sh, sl, k=k, return_observations=True)[2:4]
        np.testing.assert_allclose(uos, exp_uos, rtol=0, atol=1e-12)                              # FM-296
        np.testing.assert_allclose(los, exp_los, rtol=0, atol=1e-12)                              # FM-297
        assert (exp_uos > 0).sum() > 5 and (exp_los > 0).sum() > 5     # the synthetic path exercises sweeps

    def test_pipeline_overshoot_columns_are_the_lifecycle_output(self):
        cfg, df = _fp_cfg(), _bars(500, seed=5)
        assert cfg["sweep_semantics"] == "e01_lifecycle"    # FM-296/297 exist only on this path
        out = self._structure(df, cfg)
        k = cfg["swing_window"]
        h, l, c = (df[x].to_numpy() for x in ("high", "low", "close"))
        _eu, _el, uos, los = _lifecycle(h, l, c, _strict_pivots(h, k, +1), _strict_pivots(l, k, -1), k)
        np.testing.assert_allclose(out["sweep_upper_overshoot"], uos, atol=1e-12)
        np.testing.assert_allclose(out["sweep_lower_overshoot"], los, atol=1e-12)

    def test_hand_built_sweep_and_break(self):
        """k=2. Pivot high 110 at bar 2 (published bar 4). Bar 5 pierces 112 and closes 108: SWEPT,
        overshoot 2. Pivot high 120 at bar 8 (published 10); bar 11 closes 121: BROKEN, no overshoot."""
        hi = [100, 105, 110, 104, 103, 112, 113, 103, 120, 102, 104, 122, 100]   # bar 6 keeps bar 5 off pivot
        lo = [x - 3 for x in hi]
        cl = [x - 1 for x in hi]
        cl[5], cl[6], cl[11] = 108, 100, 121
        lo[6], lo[9], lo[12] = 90, 92, 95
        h, l, c = np.array(hi, float), np.array(lo, float), np.array(cl, float)
        ph = _strict_pivots(h, 2, +1)
        assert list(np.flatnonzero(ph)) == [2, 8]
        sh = np.r_[np.zeros(2), ph[:-2]].astype(int)
        sl = np.zeros(len(h), dtype=int)
        up, _lo = nearest_active_levels(h, l, c, sh, sl, k=2)
        assert np.isnan(up[3]) and up[4] == 110 and np.isnan(up[5])      # active from 4, swept at 5
        assert up[10] == 120 and np.isnan(up[11])                         # active from 10, broken at 11
        uos = swing_level_sweeps(h, l, c, sh, sl, k=2, return_observations=True)[2]
        assert uos[5] == pytest.approx(2.0) and uos[11] == 0.0


class TestSpread:
    @pytest.mark.parametrize("bid,ask,expected", [(2000.10, 2000.35, 0.25), (2000.0, 2000.0, 0.0)])
    def test_spread_is_ask_minus_bid(self, bid, ask, expected):
        assert spread_price(bid, ask) == pytest.approx(expected, abs=1e-9)                       # FM-285

    @pytest.mark.parametrize("bid,ask", [(0.0, 1.0), (2.0, 1.0), (math.nan, 1.0), (1.0, math.inf)])
    def test_spread_unavailable_without_a_valid_quote(self, bid, ask):
        assert math.isnan(spread_price(bid, ask))
