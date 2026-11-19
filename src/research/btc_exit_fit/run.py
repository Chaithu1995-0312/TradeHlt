"""run.py — one-month BTC stop/target fit (B1 M15, B2 H4) and entry features (B3).

Order is fixed: the declaration is written and hashed BEFORE any outcome is computed.

Corpus: Binance BTCUSDT M15 (corpus SSOT), study month 2026-09-08 00:00 -> 2026-10-08 23:45 UTC
(the month of the 32 hindsight longs in tools/btc_chart). Features and ATR are computed from
2026-07-01 so no bar inside the month is lost to warm-up; only entries inside the month count,
and their walks may not run past the last bar.

Costs (all three reported, none is the verdict):
  gross              - no cost;
  spread_lower_bound - the MEASURED MT5 BTCUSD spread (median $5/BTC, 15.1M ticks), charged once
                       per round trip; commission/slippage UNMEASURED so this is a LOWER bound;
  flat_12bps         - execution.primitives.costs flat ruler (placeholder used by the cards page).
Passive same-side control = holding from the same entry to the horizon end, in the same R units.
One month is descriptive: no holdout, no economic claim, no authority.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from research.btc_exit_fit.walk import close_entry_grid, move_sizes, open_entry_grid

_ROOT = Path(__file__).resolve().parents[3]
CORPUS = _ROOT / "data" / "binance" / "btcusdt_2020_2026" / "BTCUSDT_M15.csv"
SPREAD_CSV = _ROOT / "results" / "research" / "btcusd_mt5_cost_calibration" / "spread_by_hour_LATEST.csv"
HINDSIGHT = _ROOT / "tools" / "btc_chart" / "btc_month_longs_linked.csv"

DECLARATION = {
    "id": "BTC-EXIT-FIT-MONTH-V1",
    "question": "Does any fixed stop/target geometry fit BTC moves better than holding the same side, "
                "and do entry features separate winners from losers on the best geometry?",
    "corpus": "Binance BTCUSDT M15 (corpus SSOT)",
    "month_utc": ["2026-09-08 00:00", "2026-10-08 23:45"],
    "context_from_utc": "2026-07-01 00:00",
    "b1": {"entry": "every M15 bar, at its close", "stops_atr": [0.5, 1.0, 1.5, 2.0, 3.0],
           "targets_r": [1.0, 1.5, 2.0, 3.0], "horizons_bars": [16, 48, 96], "atr": "M15 atr_14_raw (FM-074)",
           "walk": "multi_tp_walk single-target reduction (stop first, stop fills at stop, mark to close at horizon)"},
    "b2": {"entry": "open of the first M15 bar after each H4 candle completes",
           "stops_atr": [0.5, 1.0, 1.5, 2.0, 3.0], "targets_r": [1.0, 1.5, 2.0, 3.0],
           "horizons_h4": [4, 12, 24], "atr": "H4 atr_14_raw from FeaturePipeline(timeframe=H4)",
           "walk": "fixed_rr rules on M15 (open-gap first, stop first, mark to close at horizon)"},
    "control": "passive same-side hold from the same entry to the horizon end, same R units",
    "fit_rule": "a cell FITS if mean(r - passive) has a 95% block-bootstrap interval above 0 over the "
                "month AND is positive in both halves (split 2026-09-23 00:00, entries purged so no walk "
                "crosses the split). Block length = horizon in bars; 2000 resamples; seed 20261015.",
    "b3": {"geometry": "per timeframe x side, the cell with the highest lower interval bound of "
                       "mean(r - passive)", "label": "win = r > 0",
           "test": "AUC (Mann-Whitney) on entries thinned to one per horizon; BH-FDR q=0.05 across "
                   "features; a feature is noted only if BH passes AND both halves have AUC on the same side "
                   "of 0.5", "excluded_price_level_features": ["open", "high", "low", "close", "ema_fast",
                   "ema_slow", "macd_line", "macd_signal", "macd_hist_raw", "body_size", "candle_range"]},
    "costs": ["gross", "spread_lower_bound (MT5 BTCUSD measured spread, commission/slippage unmeasured)",
              "flat_12bps (placeholder)"],
    "multiple_comparisons": "B1 and B2 each test 120 cells; about 6 per grid would clear a 95% interval by "
                            "chance. Fits are descriptive of this month only.",
    "authority": "research only; no G001; no finding without user approval",
}

SEED = 20261015
B = 2000
SPLIT = pd.Timestamp("2026-09-23 00:00")
EXCLUDE = set(DECLARATION["b3"]["excluded_price_level_features"])


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def block_ci(x: np.ndarray, pos: np.ndarray, block: int, rng) -> tuple[float, float, float]:
    """Mean and 95% interval, resampling contiguous blocks of `block` bars (labels overlap)."""
    if len(x) == 0:
        return (float("nan"),) * 3
    keys = pos // max(block, 1)
    uniq, inv = np.unique(keys, return_inverse=True)
    sums = np.bincount(inv, weights=x)
    cnts = np.bincount(inv)
    idx = rng.integers(0, len(uniq), size=(B, len(uniq)))
    means = sums[idx].sum(1) / cnts[idx].sum(1)
    return float(x.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def _spread_usd() -> float:
    sp = pd.read_csv(SPREAD_CSV)
    return float(np.average(sp["median_spread_usd"], weights=sp["n_ticks"]))


def _cells(grid, ts, month_lo, month_hi, split_idx, block_of, entry_price, risk_of, costs, rng, label):
    rows = []
    for (s, t, H), cell in grid.items():
        pos, r, pas, ek = cell["pos"], cell["r"], cell["passive"], cell["exit_k"]
        last_bar = pos + (H if label == "M15" else (H - 1))
        m = (pos >= month_lo) & (last_bar <= month_hi)
        pos, r, pas, ek, lb = pos[m], r[m], pas[m], ek[m], last_bar[m]
        blk = block_of(H)
        edge = r - pas
        mean, lo, hi = block_ci(edge, pos, blk, rng)
        first = (pos < split_idx) & (lb < split_idx)
        second = pos >= split_idx
        row = {"tf": label, "stop_atr": s, "target_r": t, "horizon": H, "n": int(len(r)),
               "win_rate": float((r > 0).mean()) if len(r) else np.nan,
               "stop_rate": float((r <= -1 + 1e-12).mean()) if len(r) else np.nan,
               "r_gross": float(r.mean()) if len(r) else np.nan, "passive_r": float(pas.mean()) if len(r) else np.nan,
               "edge": mean, "edge_lo": lo, "edge_hi": hi,
               "edge_h1": float(edge[first].mean()) if first.any() else np.nan,
               "edge_h2": float(edge[second].mean()) if second.any() else np.nan,
               "mean_bars": float(ek.mean()) if len(ek) else np.nan}
        risk = risk_of(pos, s)
        for cname, cprice in costs.items():
            cr = cprice(entry_price[pos]) / risk
            row[f"r_{cname}"] = float((r - cr).mean()) if len(r) else np.nan
            row[f"cost_r_{cname}"] = float(np.median(cr)) if len(r) else np.nan
        row["fits"] = bool(lo > 0 and row["edge_h1"] > 0 and row["edge_h2"] > 0)
        rows.append((row, (pos, r, H)))
    return rows


def _features_auc(frame: pd.DataFrame, feats, pos, r, H, split_idx, rng):
    from scipy.stats import mannwhitneyu

    keep = pos[pos % H == 0] if H > 1 else pos
    idx = {p: i for i, p in enumerate(pos)}
    sel = np.array([idx[p] for p in keep])
    win = r[sel] > 0
    out = []
    for f in feats:
        x = frame.loc[keep, f].to_numpy(float)
        ok = np.isfinite(x)
        a, b = x[ok & win], x[ok & ~win]
        if len(a) < 5 or len(b) < 5 or np.nanstd(x[ok]) == 0:
            continue
        u, p = mannwhitneyu(a, b, alternative="two-sided")
        auc = u / (len(a) * len(b))
        halves = []
        for part in (keep < split_idx, keep >= split_idx):
            aa, bb = x[ok & win & part], x[ok & ~win & part]
            halves.append(float(mannwhitneyu(aa, bb).statistic / (len(aa) * len(bb))) if len(aa) > 2 and len(bb) > 2 else np.nan)
        out.append({"feature": f, "auc": float(auc), "p": float(p), "n_win": int(len(a)), "n_loss": int(len(b)),
                    "auc_h1": halves[0], "auc_h2": halves[1]})
    df = pd.DataFrame(out)
    if df.empty:
        return df
    df = df.sort_values("p").reset_index(drop=True)
    m = len(df)
    df["bh_threshold"] = 0.05 * (np.arange(1, m + 1)) / m
    passed = df["p"] <= df["bh_threshold"]
    k = passed[::-1].idxmax() if passed.any() else -1
    df["bh_pass"] = df.index <= k if k >= 0 else False
    same = np.sign(df["auc_h1"] - 0.5) == np.sign(df["auc_h2"] - 0.5)
    df["noted"] = df["bh_pass"] & same & (np.sign(df["auc"] - 0.5) == np.sign(df["auc_h1"] - 0.5))
    return df


def run(out_root: Path | None = None) -> tuple[Path, dict]:
    from data_ingestion.corpus_store import load as corpus_load
    from features.feature_pipeline import FeaturePipeline
    from features.feature_schema import CANONICAL_FEATURES
    from research.bar_pipeline.htf import build_htf_frame

    t0 = time.time()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = (out_root or _ROOT / "results" / "btc_exit_fit") / f"month_{stamp}"
    out.mkdir(parents=True, exist_ok=True)

    corp = corpus_load(CORPUS, "BTCUSDT", "M15", plausibility=True)
    decl = {**DECLARATION, "corpus_sha256": corp.sha256, "corpus_path": str(corp.path).replace("\\", "/")}
    decl_sha = _sha(decl)
    (out / "declaration.json").write_text(json.dumps({**decl, "declaration_sha256": decl_sha}, indent=2), encoding="utf-8")
    print(f"[btc_exit_fit] declaration {decl_sha[:12]} written before results | corpus {corp.path} "
          f"rows={corp.n_rows} sha256={corp.sha256}")

    raw = corp.frame(parse_dates=["timestamp"])
    raw = raw[(raw.timestamp >= DECLARATION["context_from_utc"])].reset_index(drop=True)
    raw = raw[["timestamp", "open", "high", "low", "close", "volume"]]
    raw["_pos"] = np.arange(len(raw))
    en, _ = FeaturePipeline(raw.copy(), calendar=corp.calendar).run()
    en = en.set_index(en["_pos"].astype(int))
    feats = [f for f in CANONICAL_FEATURES if f not in EXCLUDE and f in en.columns]
    atr = np.full(len(raw), np.nan)
    atr[en.index.to_numpy()] = en["atr_14_raw"].to_numpy(float)

    ts = raw["timestamp"]
    lo_t, hi_t = (pd.Timestamp(x) for x in DECLARATION["month_utc"])
    month_lo = int(np.searchsorted(ts, lo_t))
    month_hi = int(np.searchsorted(ts, hi_t, side="right")) - 1
    split_idx = int(np.searchsorted(ts, SPLIT))
    print(f"[btc_exit_fit] month bars {month_lo}..{month_hi} ({month_hi - month_lo + 1}) "
          f"{ts[month_lo]} -> {ts[month_hi]}")
    o, h, l, c = (raw[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    spread = _spread_usd()
    costs = {"spread_lb": lambda px: np.full(len(px), spread), "bps12": lambda px: px * 12e-4}
    rng = np.random.default_rng(SEED)
    summary = {"declaration_sha256": decl_sha, "spread_usd_round_trip": spread, "month_bars": month_hi - month_lo + 1}

    # ── B1: every M15 bar ─────────────────────────────────────────────────────────────
    b1 = []
    for side in ("long", "short"):
        g = close_entry_grid(o, h, l, c, atr, direction=side, stops=DECLARATION["b1"]["stops_atr"],
                             targets=DECLARATION["b1"]["targets_r"], horizons=DECLARATION["b1"]["horizons_bars"])
        for row, payload in _cells(g, ts, month_lo, month_hi, split_idx, lambda H: H, c,
                                   lambda pos, s: s * atr[pos], costs, rng, "M15"):
            b1.append(({**row, "side": side}, payload))
    mv = move_sizes(h, l, c, atr, DECLARATION["b1"]["horizons_bars"],
                    entries=np.arange(month_lo, month_hi + 1), entry_price=c[month_lo:month_hi + 1])
    summary["m15_move_sizes_atr"] = mv

    # ── B2: H4 signals, walked on M15 ────────────────────────────────────────────────
    from config_layer.crt_engine_v2 import Candle
    candles = [Candle(timestamp=t_, open=a, high=b_, low=d_, close=e_, volume=float(v), index=i)
               for i, (t_, a, b_, d_, e_, v) in enumerate(zip(raw.timestamp, o, h, l, c, raw.volume))]
    h4, h4_stats = build_htf_frame(candles, "H4", corp.calendar)
    h4f, _ = FeaturePipeline(h4[["timestamp", "open", "high", "low", "close", "volume"]].copy(),
                             calendar=corp.calendar, timeframe="H4").run()
    h4 = h4.drop(columns=[x for x in h4.columns if x in h4f.columns and x != "timestamp"]).merge(h4f, on="timestamp", how="left")
    entry_idx = np.searchsorted(ts.to_numpy(), h4["available_at"].to_numpy())
    ok = entry_idx < len(raw)
    h4, entry_idx = h4[ok].reset_index(drop=True), entry_idx[ok]
    h4_atr = h4["atr_14_raw"].to_numpy(float)
    b2 = []
    hz = [x * 16 for x in DECLARATION["b2"]["horizons_h4"]]
    for side in ("long", "short"):
        g = open_entry_grid(o, h, l, c, entry_idx, h4_atr, direction=side, stops=DECLARATION["b2"]["stops_atr"],
                            targets=DECLARATION["b2"]["targets_r"], horizons=hz)
        amap = dict(zip(entry_idx.tolist(), h4_atr.tolist()))
        for row, payload in _cells(g, ts, month_lo, month_hi, split_idx, lambda H: H, o,
                                   lambda pos, s: s * np.array([amap[p] for p in pos]), costs, rng, "H4"):
            row["horizon_h4"] = row["horizon"] // 16
            b2.append(({**row, "side": side}, payload))
    summary["h4"] = {"candles": int(len(h4)), "features": h4_stats.get("features")}

    cells = pd.DataFrame([r for r, _ in b1 + b2])
    cells.to_csv(out / "cells.csv", index=False)
    summary["fits"] = cells[cells["fits"]][["tf", "side", "stop_atr", "target_r", "horizon", "n", "edge",
                                             "edge_lo", "r_gross", "r_spread_lb", "r_bps12"]].to_dict("records")
    summary["cells_tested"] = int(len(cells))

    # ── B3: features on the best cell per timeframe x side ───────────────────────────
    h4_by_entry = h4.set_index(pd.Index(entry_idx))
    b3 = {}
    for tf, rows in (("M15", b1), ("H4", b2)):
        for side in ("long", "short"):
            cand = [(r, p) for r, p in rows if r["side"] == side and np.isfinite(r["edge_lo"])]
            best, (pos, r, H) = max(cand, key=lambda x: x[0]["edge_lo"])
            frame = en if tf == "M15" else h4_by_entry
            fs = [f for f in feats if f in frame.columns]
            m = np.isin(pos, frame.index.to_numpy())
            df = _features_auc(frame, fs, pos[m], r[m], H, split_idx, rng)
            df.to_csv(out / f"b3_{tf}_{side}.csv", index=False)
            b3[f"{tf}_{side}"] = {"geometry": {k: best[k] for k in ("stop_atr", "target_r", "horizon", "edge", "edge_lo", "fits")},
                                  "features_tested": int(len(df)),
                                  "bh_pass": int(df["bh_pass"].sum()) if len(df) else 0,
                                  "noted": df[df["noted"]][["feature", "auc", "p", "auc_h1", "auc_h2"]].to_dict("records") if len(df) else []}
    summary["b3"] = b3

    # ── overlay: the 32 hindsight longs, descriptive only ────────────────────────────
    if HINDSIGHT.exists():
        hs = pd.read_csv(HINDSIGHT, parse_dates=["entry_t"])
        pos = np.searchsorted(ts.to_numpy(), hs["entry_t"].to_numpy())
        summary["hindsight_overlay"] = {"n": int(len(hs)),
                                        "entry_close_matches": int(np.isclose(c[pos], hs["entry"].to_numpy()).sum())}
    summary["seconds"] = round(time.time() - t0, 1)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=float), encoding="utf-8")
    return out, summary
