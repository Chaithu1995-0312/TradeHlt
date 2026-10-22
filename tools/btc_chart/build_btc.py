"""Build the BTCUSD bar-features page — the same page as tools/xau_chart (XAUUSD), fed from the
MT5 BTCUSD pool on disk (data/research/btc_mt5_pool_20261014) instead of a live MT5 fetch.

Reuses tools/xau_chart's helpers unchanged (amd_state, smc_zone_prices, zone_study) and its page
template (xau_template.html, gold wording swapped at render time by render_btc.py). Run from the
repo root with the venv interpreter:

    venv/Scripts/python.exe tools/btc_chart/build_btc.py [--days 10]

Differences from the XAUUSD page, all shown on the page itself:
  * timestamps are UTC (the corpus SSOT normalises the pool's configured clock once);
  * "window" = the last --days of the pool; "full" = the whole pool (~60 days), where the gold page
    uses its 2-year file;
  * COST = 0 everywhere: BTCUSD CFD spread/commission/slippage are UNMEASURED, and the XAUUSD
    calibration is not substituted. Every R and $ figure is gross;
  * 1 lot is taken as 1 BTC (contract size not verified from the terminal).
Observation tooling only — no production authority, no economic claim.
"""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
XAU = ROOT / "tools" / "xau_chart"
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(XAU)); sys.path.insert(0, str(HERE))
from data_ingestion.corpus_store import load as corpus_load  # noqa: E402
from features.feature_pipeline import FeaturePipeline  # noqa: E402
from features.feature_schema import CANONICAL_FEATURES  # noqa: E402
import amd_btc  # noqa: E402  BTC day-state: gold C2 rules, Asia pool = live config ASIA window
import amd_state  # noqa: E402
import smc_zone_prices as SZ  # noqa: E402
import zone_study as ZS  # noqa: E402

ZS.COST = 0.0           # gross: BTCUSD costs unmeasured (see module docstring)
COST = 0.0
LOT_UNITS = 1.0         # 1 lot = 1 BTC (assumed)
TICK = 0.01
POOL = ROOT / "data" / "research" / "btc_mt5_pool_20261014"
SYMBOL = "BTCUSD"
TFS = ("M5", "M15", "H1", "H4", "D1")
NOW_FEATS = ["momentum_score", "disp_strength", "body_size", "body_ratio", "volatility_ratio", "candle_range",
             "rsi_14", "macd_hist_z", "volume_ratio", "break_of_structure", "higher_high", "lower_low"]


def load(tf: str) -> tuple[pd.DataFrame, object]:
    c = corpus_load(POOL / f"{SYMBOL}_{tf}.csv", SYMBOL, tf)
    df = c.frame(parse_dates=["timestamp"]).reset_index(drop=True)
    print(f"corpus {c.path} rows={c.n_rows} sha256={c.sha256} clock={c.clock.clock_id if c.clock else None}", flush=True)
    return df, c


def epoch(s: pd.Series) -> list[int]:
    # Unit-independent (pandas may hold s/ms/us/ns): subtract the epoch, divide by one second.
    return ((pd.to_datetime(pd.Series(s)) - pd.Timestamp(0)) // pd.Timedelta(seconds=1)).astype(int).tolist()


def oracle_chain(m15: list, direction: str) -> tuple[list, int]:
    """tools/xau_chart/xau_10d_features.py oracle, verbatim rules, COST = 0 (gross)."""
    trades, skipped, i, n = [], 0, 0, len(m15)
    while i < n - 1:
        entry = m15[i][4]
        fut = m15[i + 1:]
        if direction == "long":
            best = max(x[2] for x in fut)
            j = next(k for k, x in enumerate(fut) if x[2] == best)
            worst = min(x[3] for x in fut[: j + 1])
            tp, sl = best, min(entry, worst) - TICK
        else:
            best = min(x[3] for x in fut)
            j = next(k for k, x in enumerate(fut) if x[3] == best)
            worst = max(x[2] for x in fut[: j + 1])
            tp, sl = best, max(entry, worst) + TICK
        reward, risk = abs(tp - entry), abs(entry - sl)
        net = reward - COST
        if net <= 0:
            skipped += 1
            i += 1
            continue
        jb = i + 1 + j
        trades.append({"dir": direction, "entry_t": m15[i][0], "exit_t": m15[jb][0], "entry": entry,
                       "sl": round(sl, 2), "tp": tp, "risk": round(risk, 2), "reward": round(reward, 2),
                       "R": round(reward / risk, 2), "bars": jb - i, "cost": COST,
                       "net_oz": round(net, 2), "net_lot": round(net * LOT_UNITS, 2), "skipped_before": skipped})
        skipped = 0
        i = jb
    return trades, skipped


def zone_edge(df: pd.DataFrame, path: str, n_raw: int) -> dict:
    """tools/xau_chart/zone_edge.py on the full pool (same trade, same bins), COST = 0."""
    c = df["close"].to_numpy(float)
    atr_abs = df["atr"].to_numpy(float) * c
    hi_, lo_ = df["high"].to_numpy(float), df["low"].to_numpy(float)
    lw, sw = ZS.win_labels(df["open"].to_numpy(float), hi_, lo_, c, atr_abs)

    def trade_r(i, sgn):
        a, e = atr_abs[i], c[i]
        for j in range(i + 1, i + ZS.H + 1):
            if (lo_[j] <= e - ZS.STOP * a) if sgn > 0 else (hi_[j] >= e + ZS.STOP * a):
                return -1.0
            if (hi_[j] >= e + ZS.TGT * a) if sgn > 0 else (lo_[j] <= e - ZS.TGT * a):
                return ZS.TGT / ZS.STOP
        return sgn * (c[i + ZS.H] - e) / (ZS.STOP * a)

    n = len(c)
    R_L = np.full(n, np.nan); R_S = np.full(n, np.nan)
    for i in range(n):
        if atr_abs[i] > 0 and i + ZS.H < n:
            R_L[i], R_S[i] = trade_r(i, 1), trade_r(i, -1)
    RS = {"long": R_L, "short": R_S}
    half = n // 2
    idx = np.arange(n)

    def stats(mask, win):
        side = "long" if win is lw else "short"
        m = mask & ~np.isnan(win) & ~np.isnan(RS[side])
        if m.sum() == 0:
            return None
        g = RS[side][m]
        return {"n": int(m.sum()), "win": float(win[m].mean()), "R": float(np.nanmean(g)), "R_gross": float(np.nanmean(g))}

    out = {"corpus": {"path": path, "rows": n_raw, "bars": n, "first": str(df.timestamp.iloc[0]), "last": str(df.timestamp.iloc[-1])},
           "params": {"stop_atr": ZS.STOP, "target_atr": ZS.TGT, "horizon_bars": ZS.H, "cost": COST},
           "timeout_share": {s: float(np.nanmean((RS[s] != 2.0) & (RS[s] != -1.0))) for s in RS},
           "base": {}, "features": {}}
    for side, win in (("long", lw), ("short", sw)):
        allm = np.ones(n, bool)
        out["base"][side] = {"all": stats(allm, win), "h1": stats(allm & (idx < half), win), "h2": stats(allm & (idx >= half), win)}
    for f in NOW_FEATS:
        v = df[f].to_numpy(float)
        ok = ~np.isnan(v)
        uniq = np.unique(v[ok])
        if len(uniq) <= 12:
            bins = [(float(u), float(u)) for u in uniq]
            masks = [ok & (v == u) for u in uniq]
        else:
            qs = np.nanquantile(v, np.linspace(0, 1, 11))
            bins = [(float(qs[k]), float(qs[k + 1])) for k in range(10)]
            masks = [ok & (v >= qs[k]) & ((v < qs[k + 1]) if k < 9 else (v <= qs[k + 1])) for k in range(10)]
        out["features"][f] = [{"lo": lo, "hi": hi, **{side: {"all": stats(m, win), "h1": stats(m & (idx < half), win),
                                                            "h2": stats(m & (idx >= half), win)}
                                                     for side, win in (("long", lw), ("short", sw))}}
                              for (lo, hi), m in zip(bins, masks)]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=10, help="chart window: last N days of the pool")
    args = ap.parse_args(argv)

    m15_full, corp = load("M15")
    end = m15_full["timestamp"].iloc[-1]
    start = (end - timedelta(days=args.days)).normalize()

    # ── candles per timeframe (window), UTC epoch ──────────────────────────────────────────
    candles = {}
    for tf in TFS:
        d, _ = load(tf) if tf != "M15" else (m15_full, corp)
        w = d[d["timestamp"] >= start]
        candles[tf] = [[t, float(o), float(h), float(l), float(c), int(v)] for t, o, h, l, c, v in
                       zip(epoch(w["timestamp"]), w["open"], w["high"], w["low"], w["close"], w["volume"])]
        print(tf, len(candles[tf]))

    # ── window features ────────────────────────────────────────────────────────────────────
    raw = m15_full[m15_full["timestamp"] >= start][["timestamp", "open", "high", "low", "close", "volume"]].reset_index(drop=True)
    raw["_pos"] = range(len(raw))
    enriched, _ = FeaturePipeline(raw.copy()).run()
    first_pos = int(enriched["_pos"].iloc[0])
    print("window raw", len(raw), "warmup", first_pos, "rows", len(enriched))

    # ── D1_AMD (UTC days; BTC trades every day so every day has a 00:00 P0) ─────────────────
    a = m15_full[m15_full["timestamp"] >= start - timedelta(days=amd_state.ATR_DAYS + 6)].reset_index(drop=True)
    a["utc"] = a["timestamp"]
    states, trig, info, asia_end = amd_btc.run(a)
    print("AMD Asia pool 00:00 -", f"{asia_end:02d}:00 UTC (live config)")
    ep = epoch(a["timestamp"])
    win0 = int(pd.Timestamp(start).timestamp())
    amd = {"states": [[ep[i], states[i]] for i in range(len(a)) if ep[i] >= win0 and states[i]],
           "days": [{**{k: (float(v) if isinstance(v, (int, float)) and k not in ("start", "end", "asia_end", "anchor") else v)
                        for k, v in di.items() if k not in ("start", "end", "asia_end", "anchor", "events")},
                     "t0": ep[di["start"]], "t1": ep[di["end"]],
                     "asia_t1": ep[di["asia_end"]] if di["asia_end"] is not None else None,
                     "anchor_t": ep[di["anchor"]] if di["anchor"] is not None else None,
                     "events": [[e[0], ep[e[1]], e[2]] for e in di["events"]]}
                    for di in info if ep[di["end"]] >= win0],
           "triggers": [{**tr, "t": (ep[tr["t"]] if tr["t"] is not None else None)} for tr in trig]}

    # ── SMC zone prices + parity against the pipeline's distance features ────────────────────
    zp, k, mw = SZ.zone_prices(raw)
    feat_of = {"ob": "order_block_distance", "fvg": "fvg_distance", "brk": "breaker_distance", "mit": "mitigation_block_distance"}
    mis = {kk: 0 for kk in SZ.KINDS}
    for p, (_, row) in zip(enriched["_pos"].astype(int), enriched.iterrows()):
        re = SZ.parity(zp[p], float(row["close"]), float(row["atr"]) * float(row["close"]))
        for kk, f in feat_of.items():
            if abs(re[kk] - float(row[f])) > 1e-4:
                mis[kk] += 1
    print("SMC parity mismatches", mis)
    r2 = lambda v: round(float(v), 2)
    smc_z = {"k": k, "max_window": mw, "parity_mismatch": mis, "rows": len(enriched), "t": epoch(raw["timestamp"]),
             "z": [{kk: (None if z is None else [r2(z[0]), r2(z[1]), bool(z[2]), int(z[3])]) for kk, z in rec.items() if kk in SZ.KINDS}
                   | {kk: (None if rec[kk] is None else [r2(rec[kk][0]), r2(rec[kk][1]), int(rec[kk][2])]) for kk in ("rb_bear", "rb_bull")}
                   for rec in zp]}

    # ── table rows ─────────────────────────────────────────────────────────────────────────
    feats = list(CANONICAL_FEATURES)
    tbl = enriched[["timestamp"] + feats].copy()
    tbl["timestamp"] = tbl["timestamp"].dt.strftime("%Y-%m-%d %H:%M")
    rows = [[r[0]] + [None if pd.isna(v) else round(float(v), 6) for v in r[1:]] for r in tbl.itertuples(index=False)]

    # ── oracle chains ─────────────────────────────────────────────────────────────────────
    oracle = {}
    for dside in ("long", "short"):
        t, tail = oracle_chain(candles["M15"], dside)
        oracle[dside] = {"trades": t, "skipped_at_end": tail}
        print(dside, "oracle trades", len(t), "gross $/BTC", round(sum(x["net_oz"] for x in t), 2))

    # ── profitable zones: window + full pool ───────────────────────────────────────────────
    zf = [f for f in feats if f not in ("open", "high", "low", "close")]
    wdf = pd.DataFrame([r[1:] for r in rows], columns=feats, dtype=float)
    zones10 = ZS.study(wdf, zf)
    zones10["epoch"] = epoch(enriched["timestamp"])
    full_en, _ = FeaturePipeline(m15_full[["timestamp", "open", "high", "low", "close", "volume"]].copy()).run()
    full_en = full_en.reset_index(drop=True)
    zfull = ZS.study(full_en, zf)
    zfull.pop("labels", None)
    for s in ("long", "short"):
        zfull[s].pop("zones", None)
    zfull["corpus"] = {"path": str(corp.path), "rows": corp.n_rows, "first": str(m15_full.timestamp.iloc[0]),
                       "last": str(m15_full.timestamp.iloc[-1]), "post_warmup": len(full_en)}
    edge = zone_edge(full_en[["timestamp", "open", "high", "low", "close", "atr"] + NOW_FEATS], str(corp.path), corp.n_rows)

    # ── right now ─────────────────────────────────────────────────────────────────────────
    last = rows[-1]
    pl = {q["feature"]: q for q in zfull["long"]["profile"]}
    ps = {q["feature"]: q for q in zfull["short"]["profile"]}
    now = {"bar": last[0], "close": last[feats.index("close") + 1], "rows": [
        {"f": f, "v": last[feats.index(f) + 1], "L": pl[f]["s+0"], "S": ps[f]["s+0"], "base": pl[f]["base"],
         "pct": float(((full_en[f] < last[feats.index(f) + 1]).mean() + 0.5 * (full_en[f] == last[feats.index(f) + 1]).mean()) * 100),
         "aucL": pl[f]["auc"], "aucS": ps[f]["auc"]} for f in NOW_FEATS]}

    payload = {
        "amd": amd, "smc_z": smc_z, "oracle": oracle,
        "cost": {"round_trip_tp_exit": COST, "source": "none: BTCUSD CFD costs unmeasured (gross)",
                 "components": "not charged"},
        "meta": {"symbol": SYMBOL, "timeframe": "M15", "clock": "UTC (corpus SSOT, configured MT5 clock normalised once)",
                 "corpus_sha256": corp.sha256, "corpus_path": str(corp.path),
                 "raw_bars": len(raw), "raw_first": str(raw.timestamp.iloc[0]), "raw_last": str(raw.timestamp.iloc[-1]),
                 "amd_asia_utc": f"00:00-{asia_end:02d}:00", "warmup_bars": first_pos, "rows": len(tbl), "first_post_warmup": tbl["timestamp"].iloc[0],
                 "features": feats, "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")},
        "candles": candles, "epoch": epoch(enriched["timestamp"]), "rows": rows,
        "zones10": zones10, "zones_full": zfull, "zone_edge": edge, "now": now,
    }
    out = HERE / "btc_features.json"
    out.write_text(json.dumps(payload, default=float), encoding="utf-8")
    print("wrote", out, out.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
