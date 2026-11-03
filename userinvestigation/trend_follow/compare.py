"""Long-only Donchian (same entries as PREREG.md, shorts removed) vs buy-and-hold, design period only.

Descriptive comparison chosen AFTER the design results (user 2026-11-01: "Long-only vs buy-hold"),
so it grants nothing and does not touch the holdout.

  venv\\Scripts\\python.exe userinvestigation\\trend_follow\\compare.py
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pandas as pd  # noqa: E402

import run  # noqa: E402  (trend_follow/run.py)

import argparse  # noqa: E402

START, END = run.PERIODS["design"]
TAX = 0.312
MIN_TRADES = 30


def curve_stats(points):
    """points: list of (time, cumulative INR). Max drawdown from the running peak (starting at 0)."""
    peak, dd, worst_t = 0.0, 0.0, None
    for t, v in points:
        peak = max(peak, v)
        if v - peak < dd:
            dd, worst_t = v - peak, t
    return dd, worst_t


def buy_and_hold(invest):
    m = run.fmrun.load_m15()
    c = [(c.timestamp, c.close) for c in m["candles"]
         if pd.Timestamp(START, tz="UTC") <= c.timestamp < pd.Timestamp(END, tz="UTC")]
    p0 = c[0][1]
    daily = c[::96]
    cost = invest * run.fs.COST.round_trip_bps / 1e4
    pts = [(t, invest * (p / p0 - 1) - cost) for t, p in daily] + [(c[-1][0], invest * (c[-1][1] / p0 - 1) - cost)]
    gain = pts[-1][1]
    dd, when = curve_stats(pts)
    years = {}
    for t, v in pts:
        years[t.year] = v
    prev, by_year = 0.0, {}
    for y in sorted(years):
        by_year[y] = years[y] - prev
        prev = years[y]
    return dict(invest=invest, start_price=p0, end_price=c[-1][1], inr_pre_tax=gain,
                inr_after_tax=gain * (1 - TAX) if gain > 0 else gain, max_drawdown=dd,
                max_drawdown_at=str(when), by_year_pre_tax=by_year)


def main():
    global START, END
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", choices=("design", "holdout"), default="design")
    period = ap.parse_args().period
    START, END = run.PERIODS[period]
    target = run.OUT / ("long_only_vs_buy_hold.json" if period == "design" else "holdout_long_only.json")
    if period == "holdout" and target.exists():
        raise SystemExit("holdout already spent")
    rules = [(tf, arm, START, END, ("long",)) for tf in run.tr.TIMEFRAMES for arm in ("A", "B")]
    with ProcessPoolExecutor(len(rules)) as ex:
        parts = list(ex.map(run._rule, rules))
    out = dict(period=[START, END], rules=[],
               note=("descriptive, chosen after design results; holdout untouched" if period == "design"
                     else "pre-registered holdout run (PREREG.md addendum), run once"))
    for res, trades in parts:
        tt = sorted(trades, key=lambda t: pd.Timestamp(t["ts"]) + pd.Timedelta(days=t["days"]))
        cum, pts, by_year = 0.0, [], {}
        for t in tt:
            xt = pd.Timestamp(t["ts"]) + pd.Timedelta(days=t["days"])
            cum += t["inr"]
            pts.append((xt, cum))
            by_year[xt.year] = by_year.get(xt.year, 0.0) + t["inr"]
        dd, when = curve_stats(pts)
        out["rules"].append(dict(rule=res["rule"], n=res["n"], mean_r=res["mean_r"], inr_after_tax=res["inr_net"],
                                 first_trade=tt[0]["ts"] if tt else None, max_drawdown_closed=dd,
                                 max_drawdown_at=str(when), by_year_after_tax=by_year, exits=res["exits"],
                                 mean_days=res["mean_days"], top_trade_inr=max((t["inr"] for t in tt), default=0)))
    out["buy_and_hold"] = [buy_and_hold(1e5), buy_and_hold(1e6)]
    bh = out["buy_and_hold"][0]["inr_after_tax"]
    for r in out["rules"]:
        r["verdict"] = ("INSUFFICIENT" if r["n"] < MIN_TRADES else
                        "BEATS BUY-AND-HOLD" if r["inr_after_tax"] > bh else "DOES NOT BEAT BUY-AND-HOLD")
        r["profitable"] = r["inr_after_tax"] > 0
        print(r["rule"], r["verdict"], "profitable" if r["profitable"] else "not profitable")
    target.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    pd.DataFrame([dict(t, rule=res["rule"]) for res, ts in parts for t in ts]).to_csv(
        run.OUT / f"{period}_long_only_trades.csv", index=False)
    for r in out["rules"]:
        print(r["rule"], "n", r["n"], "meanR", r["mean_r"] and round(r["mean_r"], 3), "INR", round(r["inr_after_tax"]),
              "maxDD", round(r["max_drawdown_closed"]), "first", r["first_trade"], "top trade", round(r["top_trade_inr"]),
              "years", {k: round(v) for k, v in r["by_year_after_tax"].items()})
    for b in out["buy_and_hold"]:
        print("B&H", int(b["invest"]), "price", round(b["start_price"]), "->", round(b["end_price"]), "pre", round(b["inr_pre_tax"]),
              "after", round(b["inr_after_tax"]), "maxDD", round(b["max_drawdown"]), b["max_drawdown_at"][:10],
              "years", {k: round(v) for k, v in b["by_year_pre_tax"].items()})


if __name__ == "__main__":
    main()
