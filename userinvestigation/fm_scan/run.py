"""Run PREREG.md stage by stage. Results go to ./results; no backtest logs are written.

  venv\\Scripts\\python.exe userinvestigation\\fm_scan\\run.py features   # FeaturePipeline on H4/H1
  venv\\Scripts\\python.exe userinvestigation\\fm_scan\\run.py prefix     # lookahead check (H4)
  venv\\Scripts\\python.exe userinvestigation\\fm_scan\\run.py labels     # TP2-only walk, every candle
  venv\\Scripts\\python.exe userinvestigation\\fm_scan\\run.py design [--slice 2020-01-01:2020-03-01]
  venv\\Scripts\\python.exe userinvestigation\\fm_scan\\run.py holdout    # survivors only, once
"""
import argparse
import bisect
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "userinvestigation" / "btc_crt_range"))

import pandas as pd  # noqa: E402

import fm_scan as fs  # noqa: E402

OUT = HERE / "results"
PERIODS = {"design": ("2020-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-10-09")}
WORKERS = max(1, (os.cpu_count() or 2) - 1)
_M15 = {}


def load_m15():
    """BTCUSDT M15 corpus through the corpus SSOT, as engine candles."""
    if "candles" not in _M15:
        import importlib.util   # btc_crt_range/run.py (PARENT corpus + account_a); this file is also "run"
        spec = importlib.util.spec_from_file_location("btc_crt_run", ROOT / "userinvestigation/btc_crt_range/run.py")
        btc_run = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(btc_run)
        from config_layer.crt_engine_v2 import Candle
        from data_ingestion.corpus_store import load as corpus_load
        corpus = corpus_load(str(btc_run.PARENT), "BTCUSDT", "M15")
        f = corpus.frame(parse_dates=["timestamp"])
        ts = pd.to_datetime(f["timestamp"], utc=True)
        _M15["corpus"] = corpus
        _M15["candles"] = [Candle(timestamp=t.to_pydatetime(), open=float(r.open), high=float(r.high),
                                  low=float(r.low), close=float(r.close), volume=float(r.volume), index=i)
                           for i, (t, r) in enumerate(zip(ts, f.itertuples()))]
        _M15["bars"] = fs.make_bars(_M15["candles"])
        _M15["times"] = [c.timestamp for c in _M15["candles"]]
        _M15["account"] = btc_run.account_a()
    return _M15


def features_for(tf, candles=None):
    from features.feature_pipeline import FeaturePipeline
    from research.resample import resample
    m = load_m15()
    htf = resample(candles or m["candles"], tf, calendar=m["corpus"].calendar)
    df = pd.DataFrame([dict(timestamp=pd.Timestamp(c.timestamp), open=c.open, high=c.high, low=c.low,
                            close=c.close, volume=c.volume) for c in htf])
    df.attrs["instrument"] = "BTCUSDT"
    out, _ = FeaturePipeline(df, calendar=m["corpus"].calendar, timeframe=tf).run()
    out = fs.add_total_wick(out)
    keep = ["timestamp", "open", "high", "low", "close", "atr_14_raw"] + [c for _, c, _ in fs.CANDIDATES]
    return out[keep].reset_index(drop=True)


def stage_features():
    m = load_m15()
    print("corpus", m["corpus"].path, m["corpus"].sha256[:16], "M15 rows", len(m["candles"]))
    for tf, kids in fs.TIMEFRAMES.items():
        df = features_for(tf)
        width = timedelta(minutes=15 * kids)
        pos = []
        for t in df.timestamp:
            start = pd.Timestamp(t).tz_localize("UTC") if pd.Timestamp(t).tzinfo is None else pd.Timestamp(t)
            p = bisect.bisect_left(m["times"], (start + width).to_pydatetime()) - 1
            pos.append(p if p >= 0 and m["times"][p] >= start.to_pydatetime() else -1)
        df["m15_pos"] = pos
        df["close_time"] = [(pd.Timestamp(t) + width).strftime("%Y-%m-%d %H:%M") for t in df.timestamp]
        df.to_parquet(OUT / f"features_{tf}.parquet")
        print(tf, "candles", len(df), "unmapped", int((df.m15_pos < 0).sum()), df.close_time.iloc[0], "->", df.close_time.iloc[-1])


def stage_prefix():
    """PIT check before any outcome: a candidate's value on a candle must not change when later
    candles are removed. H4 only (the pipeline code path is the same on H1)."""
    full = pd.read_parquet(OUT / "features_H4.parquet").set_index("timestamp")
    m = load_m15()
    report = {}
    for k_m15 in (60000, 120000, 200000):
        pre = features_for("H4", m["candles"][:k_m15]).set_index("timestamp")
        tail = pre.index[-300:-1]           # the last candle may be partial (cut mid-bucket)
        for _, col, _ in fs.CANDIDATES:
            a, b = pre.loc[tail, col], full.loc[tail, col]
            bad = int((~((a == b) | (a.isna() & b.isna()) | ((a - b).abs() < 1e-9))).sum())
            report.setdefault(col, []).append(dict(prefix_m15=k_m15, compared=len(tail), mismatched=bad))
        print("prefix", k_m15, {c: r[-1]["mismatched"] for c, r in report.items()})
    ok = {c: all(x["mismatched"] == 0 for x in r) for c, r in report.items()}
    (OUT / "prefix_check.json").write_text(json.dumps(dict(report=report, causal=ok), indent=1), encoding="utf-8")
    print("causal:", ok)


def _label_chunk(args):
    tf, rows = args
    m = load_m15()
    a = m["account"]
    horizon = fs.HORIZON_CANDLES * fs.TIMEFRAMES[tf]
    out = []
    for i, entry, atr, pos in rows:
        risk = fs.STOP_ATR * atr
        r = dict(row=i)
        if pos < 0 or not risk > 0 or pos + horizon >= len(m["bars"]):
            r.update(admitted=False)
            out.append(r)
            continue
        lots, c = fs.money(entry, risk, a["stop_budget_inr"], a["min_net_inr"], a["usd_inr"], a["tax"])
        r.update(admitted=lots is not None, risk=risk, cost_price=c, lots=lots or 0.0)
        for side in ("long", "short"):
            rg, dur, ek = fs.walk_one(entry, side, risk, m["bars"], pos, horizon)
            r[f"rg_{side}"], r[f"dur_{side}"], r[f"exit_{side}"] = rg, dur, ek
            r[f"rn_{side}"] = fs.net_r(rg, entry, risk, lots, c, a["stop_budget_inr"], a["usd_inr"]) if lots else None
        out.append(r)
    return out


def stage_labels():
    for tf in fs.TIMEFRAMES:
        df = pd.read_parquet(OUT / f"features_{tf}.parquet")
        rows = list(zip(range(len(df)), df.close.astype(float), df.atr_14_raw.astype(float), df.m15_pos.astype(int)))
        chunks = [(tf, rows[k::WORKERS]) for k in range(WORKERS)]
        with ProcessPoolExecutor(WORKERS) as ex:
            res = [r for part in ex.map(_label_chunk, chunks) for r in part]
        lab = pd.DataFrame(res).sort_values("row").set_index("row")
        lab = df[["close_time", "m15_pos"]].join(lab)
        lab.to_parquet(OUT / f"labels_{tf}.parquet")
        print(tf, "labelled", len(lab), "admitted", int(lab.admitted.sum()))


def _eval_fm(args):
    """One FM: every condition x direction x timeframe. Runs in a worker."""
    fm_id, period, start, end = args
    a = load_m15()["account"]
    tz = lambda s: pd.Timestamp(s, tz="UTC")   # noqa: E731
    s0, s1 = tz(start), tz(end)
    results, trades_out = [], []
    for tf in fs.TIMEFRAMES:
        feat = pd.read_parquet(OUT / f"features_{tf}.parquet")
        lab = pd.read_parquet(OUT / f"labels_{tf}.parquet")
        ct = pd.to_datetime(feat.close_time, utc=True)
        dmask = (ct >= tz(PERIODS["design"][0])) & (ct < tz(PERIODS["design"][1]))
        conds = [c for c in fs.conditions(feat[dmask]) if c.fm_id == fm_id]
        inper = ((ct >= s0) & (ct < s1)).to_numpy()
        L = dict(ts=list(lab.close_time), m15_pos=list(lab.m15_pos), admitted=list(lab.admitted.fillna(False)))
        for side in ("long", "short"):
            L[f"rn_{side}"], L[f"dur_{side}"], L[f"exit_{side}"] = (list(lab[f"rn_{side}"]),
                                                                  list(lab[f"dur_{side}"].fillna(0).astype(int)),
                                                                  list(lab[f"exit_{side}"]))
        for side in ("long", "short"):
            pool = [(L["ts"][i][:7], L[f"rn_{side}"][i]) for i in range(len(lab)) if inper[i] and L["admitted"][i]]
            by_month = {}
            for mth, v in pool:
                by_month.setdefault(mth, []).append(v)
            pool_vals = [v for _, v in pool]
            drift = sum(pool_vals) / len(pool_vals) if pool_vals else None
            for c in conds:
                rows = [i for i in fs.entries(c.mask(feat)) if inper[i]]
                tr = fs.run_rule(rows, L, side, a["tax"], a["stop_budget_inr"])
                for t in tr:
                    t["dt"] = pd.Timestamp(t["ts"], tz="UTC")
                rid = f"{tf}|{side}|{c.cid}"
                n = len(tr)
                mean = sum(t["rn"] for t in tr) / n if n else None
                rnd = fs.random_control(tr, by_month, rid) if n else []
                p95 = rnd[int(0.95 * (len(rnd) - 1))] if rnd else None
                blocks = fs.block_signs(tr, s0, s1)
                results.append(dict(rule=rid, fm_id=c.fm_id, column=c.column, condition=c.label, tf=tf, side=side,
                                    n=n, mean_r=mean, sum_r=sum(t["rn"] for t in tr), inr_net=sum(t["inr"] for t in tr),
                                    tp2_rate=(sum(t["exit"] == "TP_HIT" for t in tr) / n) if n else None,
                                    random_p95=p95, random_median=rnd[len(rnd) // 2] if rnd else None,
                                    drift_mean=drift, blocks=blocks,
                                    p=fs.p_value(mean, n, pool_vals) if n else 1.0,
                                    threshold=dict(lo=c.lo, hi=c.hi, value=c.value)))
                trades_out += [dict(rule=rid, ts=t["ts"], r=round(t["rn"], 4), inr=round(t["inr"]), exit=t["exit"])
                               for t in tr]
    return results, trades_out


def stage_eval(period, start=None, end=None):
    start, end = start or PERIODS[period][0], end or PERIODS[period][1]
    fms = sorted({fm for fm, _, _ in fs.CANDIDATES})
    causal = json.loads((OUT / "prefix_check.json").read_text(encoding="utf-8"))["causal"]
    fms = [fm for fm in fms if all(causal.get(col, False) for f2, col, _ in fs.CANDIDATES if f2 == fm)]
    if period == "holdout":
        design = json.loads((OUT / "design.json").read_text(encoding="utf-8"))
        survivors = set(design["survivors"])
        if not survivors:
            raise SystemExit("holdout refused: no rule passed the pre-registered design gates")
        if (OUT / "holdout.json").exists():
            raise SystemExit("holdout already spent")
        fms = sorted({r.split("|")[2].split(":")[0] for r in survivors})
    with ProcessPoolExecutor(WORKERS) as ex:
        parts = list(ex.map(_eval_fm, [(fm, period, start, end) for fm in fms]))
    results = [r for p, _ in parts for r in p]
    trades = [t for _, ts in parts for t in ts]
    if period == "holdout":
        results = [r for r in results if r["rule"] in survivors]
    bh = fs.benjamini_hochberg({r["rule"]: r["p"] for r in results})
    for r in results:
        g = dict(n=r["n"] >= fs.MIN_TRADES, inr=r["inr_net"] > 0,
                 random=r["mean_r"] is not None and r["random_p95"] is not None and r["mean_r"] > r["random_p95"])
        if period == "design":
            g.update(drift=r["mean_r"] is not None and r["drift_mean"] is not None and r["mean_r"] > r["drift_mean"],
                     bh=r["rule"] in bh,
                     blocks=sum(1 for b in r["blocks"] if b is not None and b > 0) >= 3)
        r["gates"], r["pass"] = g, all(g.values())
    tag = period if (start, end) == tuple(PERIODS[period]) else f"{period}_slice_{start}_{end}"
    summary = dict(period=period, start=start, end=end, rules=len(results), fms=fms, workers=WORKERS,
                   bh_survivors=len(bh), survivors=[r["rule"] for r in results if r["pass"]],
                   gate_counts={k: sum(1 for r in results if r["gates"].get(k)) for k in results[0]["gates"]} if results else {},
                   results=results)
    (OUT / f"{tag}.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    pd.DataFrame(trades).to_csv(OUT / f"{tag}_trades.csv", index=False)
    print(tag, "rules", len(results), "gate counts", summary["gate_counts"], "survivors", summary["survivors"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["features", "prefix", "labels", "design", "holdout"])
    ap.add_argument("--slice", default=None, help="start:end inside the design period (dry run)")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.stage == "features":
        stage_features()
    elif a.stage == "prefix":
        stage_prefix()
    elif a.stage == "labels":
        stage_labels()
    else:
        s, e = (a.slice.split(":") if a.slice else (None, None))
        if a.stage == "holdout" and a.slice:
            raise SystemExit("no slices of the holdout")
        stage_eval(a.stage, s, e)


if __name__ == "__main__":
    main()
