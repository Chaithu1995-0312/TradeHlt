"""Run PREREG.md. Results go to ./results; no backtest logs are written.

  venv\\Scripts\\python.exe userinvestigation\\trend_follow\\run.py design
  venv\\Scripts\\python.exe userinvestigation\\trend_follow\\run.py holdout    # survivors only, once
"""
import argparse
import bisect
import importlib.util
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

import pandas as pd  # noqa: E402

import trend as tr  # noqa: E402
from trend import fs  # noqa: E402

OUT = HERE / "results"
PERIODS = {"design": ("2020-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-10-09")}
_spec = importlib.util.spec_from_file_location("fm_scan_run", ROOT / "userinvestigation/fm_scan/run.py")
fmrun = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fmrun)


def features(tf):
    """D1 is built here; H4 is reused from the unused-FM scan (same pipeline, same corpus)."""
    if tf == "H4":
        return pd.read_parquet(ROOT / "userinvestigation/fm_scan/results/features_H4.parquet")
    path = OUT / f"features_{tf}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    m = fmrun.load_m15()
    df = fmrun.features_for(tf)
    width = timedelta(minutes=15 * tr.TIMEFRAMES[tf])
    pos = []
    for t in df.timestamp:
        start = pd.Timestamp(t).tz_localize("UTC") if pd.Timestamp(t).tzinfo is None else pd.Timestamp(t)
        p = bisect.bisect_left(m["times"], (start + width).to_pydatetime()) - 1
        pos.append(p if p >= 0 and m["times"][p] >= start.to_pydatetime() else -1)
    df["m15_pos"] = pos
    df["close_time"] = [(pd.Timestamp(t) + width).strftime("%Y-%m-%d %H:%M") for t in df.timestamp]
    df.to_parquet(path)
    return df


def _rule(args):
    tf, arm, start, end = args[:4]
    sides = args[4] if len(args) > 4 else ("long", "short")   # ("long",) = long-only comparison
    m = fmrun.load_m15()
    a = m["account"]
    df = features(tf).reset_index(drop=True)
    ct = pd.to_datetime(df.close_time, utc=True)
    s0, s1 = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    kids = tr.TIMEFRAMES[tf]
    busy, trades, skipped = -1, [], 0

    def outcome(i, side, entry, risk, lots, c):
        if arm == "A":
            rg, held, kind = fs.walk_one(entry, side, risk, m["bars"], df.m15_pos.iat[i], tr.HORIZON_A * kids)
            xp = entry + (1 if side == "long" else -1) * rg * risk
        else:
            stop = entry - risk if side == "long" else entry + risk
            xp, held, kind = tr.walk_b(i, side, entry, stop, df, m["bars"])
            rg = (xp - entry) / risk * (1 if side == "long" else -1)
        return rg, held, kind, xp, tr.net_r(rg, entry, risk, lots, c, held, a["stop_budget_inr"], a["usd_inr"])

    for i, side in tr.signals(df):
        if side not in sides or not (s0 <= ct.iat[i] < s1) or df.m15_pos.iat[i] < 0 or df.m15_pos.iat[i] <= busy:
            continue
        if df.m15_pos.iat[i] + tr.HORIZON_B * kids >= len(m["bars"]) and arm == "B" and i + 1 >= len(df):
            continue
        entry, risk = float(df.close.iat[i]), tr.STOP_ATR * float(df.atr_14_raw.iat[i])
        if not risk > 0:
            continue
        lots, c = fs.money(entry, risk, a["stop_budget_inr"], a["min_net_inr"], a["usd_inr"], a["tax"])
        if lots is None:
            skipped += 1
            continue
        rg, held, kind, xp, rn = outcome(i, side, entry, risk, lots, c)
        other = "short" if side == "long" else "long"
        rn_other = outcome(i, other, entry, risk, lots, c)[4]
        busy = df.m15_pos.iat[i] + held
        pre = rn * a["stop_budget_inr"]
        trades.append(dict(ts=df.close_time.iat[i], side=side, entry=round(entry, 2), risk_pct=round(risk / entry, 5),
                           exit=kind, exit_price=round(float(xp), 2), days=round(held / 96, 2), rg=round(rg, 4),
                           r=round(rn, 4), inr=round(pre * (1 - a["tax"]) if pre > 0 else pre),
                           r_long=round(rn if side == "long" else rn_other, 4),
                           r_short=round(rn if side == "short" else rn_other, 4)))
    rid = f"{tf}|exit_{arm}" + ("" if len(sides) == 2 else "|" + "+".join(sides))
    n = len(trades)
    mean = sum(t["r"] for t in trades) / n if n else None
    rnd = tr.random_direction([t["r_long"] for t in trades], [t["r_short"] for t in trades], fs.seed_of(rid))
    for t in trades:
        t["dt"] = pd.Timestamp(t["ts"], tz="UTC")
    blocks = fs.block_signs([dict(rn=t["r"], dt=t["dt"]) for t in trades], s0, s1)
    side_stats = {sd: dict(n=sum(t["side"] == sd for t in trades),
                           mean_r=(lambda v: sum(v) / len(v) if v else None)([t["r"] for t in trades if t["side"] == sd]),
                           inr=sum(t["inr"] for t in trades if t["side"] == sd)) for sd in ("long", "short")}
    res = dict(rule=rid, tf=tf, exit=arm, n=n, skipped=skipped, mean_r=mean, sum_r=sum(t["r"] for t in trades),
               inr_net=sum(t["inr"] for t in trades), by_side=side_stats,
               exits={k: sum(t["exit"] == k for t in trades) for k in {t["exit"] for t in trades}},
               mean_days=sum(t["days"] for t in trades) / n if n else None,
               random_p95=rnd[int(0.95 * (len(rnd) - 1))] if rnd else None, random_median=rnd[len(rnd) // 2] if rnd else None,
               p=(1 + sum(1 for x in rnd if mean is not None and x >= mean)) / (1 + len(rnd)),
               always_long=sum(t["r_long"] for t in trades) / n if n else None, blocks=blocks)
    for t in trades:
        t.pop("dt")
        t["rule"] = rid
    return res, trades


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("period", choices=PERIODS)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    rules = [(tf, arm) for tf in tr.TIMEFRAMES for arm in ("A", "B")]
    if a.period == "holdout":
        design = json.loads((OUT / "design.json").read_text(encoding="utf-8"))
        surv = set(design["survivors"])
        if not surv:
            raise SystemExit("holdout refused: no rule passed the pre-registered design gates")
        if (OUT / "holdout.json").exists():
            raise SystemExit("holdout already spent")
        rules = [r for r in rules if f"{r[0]}|exit_{r[1]}" in surv]
    features("D1")                       # build once before the pool
    start, end = PERIODS[a.period]
    with ProcessPoolExecutor(len(rules)) as ex:
        parts = list(ex.map(_rule, [(tf, arm, start, end) for tf, arm in rules]))
    results = [r for r, _ in parts]
    bh = fs.benjamini_hochberg({r["rule"]: r["p"] for r in results})
    for r in results:
        g = dict(n=r["n"] >= 30, inr=r["inr_net"] > 0,
                 random=r["mean_r"] is not None and r["random_p95"] is not None and r["mean_r"] > r["random_p95"])
        if a.period == "design":
            g.update(always_long=r["mean_r"] is not None and r["mean_r"] > r["always_long"], bh=r["rule"] in bh,
                     blocks=sum(1 for b in r["blocks"] if b is not None and b > 0) >= 3)
        r["gates"], r["pass"] = g, all(g.values())
        print(r["rule"], "n", r["n"], "skipped", r["skipped"], "meanR", r["mean_r"] and round(r["mean_r"], 4),
              "INR", round(r["inr_net"]), "rand p95", r["random_p95"] and round(r["random_p95"], 4),
              "alwaysLong", r["always_long"] and round(r["always_long"], 4), "p", round(r["p"], 4),
              "blocks", [None if b is None else round(b, 3) for b in r["blocks"]], "exits", r["exits"],
              "days", r["mean_days"] and round(r["mean_days"], 1), "PASS" if r["pass"] else "fail", g)
    summary = dict(period=a.period, start=start, end=end, survivors=[r["rule"] for r in results if r["pass"]],
                   results=results)
    (OUT / f"{a.period}.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    pd.DataFrame([t for _, ts in parts for t in ts]).to_csv(OUT / f"{a.period}_trades.csv", index=False)
    print("survivors", summary["survivors"])


if __name__ == "__main__":
    main()
