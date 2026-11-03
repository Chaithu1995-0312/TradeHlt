"""Run the pre-registered ORB rule (PREREG.md) on the design period or, once, on the holdout.

  venv\\Scripts\\python.exe userinvestigation\\orb\\run_orb.py --period design
  venv\\Scripts\\python.exe userinvestigation\\orb\\run_orb.py --period holdout   (refused unless design passed)
"""
import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

import pandas as pd  # noqa: E402

import orb  # noqa: E402
from config_layer.production_config import get_prod_section  # noqa: E402
from core.position_sizing import AccountRules, NetTargetPolicy, instrument_spec  # noqa: E402
from data_ingestion.corpus_store import load as corpus_load  # noqa: E402
from research.costs import xau_measured_cost_model  # noqa: E402

PERIODS = {
    "design": ("data/mt5/XAUUSD_M15.csv", "2024-05-22", "2026-04-20"),
    "holdout": ("data/mt5/XAUUSD_M15_2026-04-20_to_2026-10-06.csv", "2026-04-20", "2026-10-07"),
}
OUT = HERE / "results"


def account() -> orb.Account:
    cm = get_prod_section("capital_management")
    specs = get_prod_section("instrument_specs")
    rules = AccountRules.from_capital_management(cm, consumer="orb research")
    return orb.Account(stop_budget_inr=rules.max_sl_inr, capital_inr=rules.capital_inr,
                       usd_inr=float(cm["usd_to_inr_rate"]),
                       spec=instrument_spec(specs, "XAUUSD", consumer="orb research"),
                       instrument_specs=specs,
                       policy=NetTargetPolicy.from_capital_management(cm, consumer="orb research"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", choices=PERIODS, required=True)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.period == "holdout":
        design = json.loads((OUT / "design.json").read_text(encoding="utf-8"))
        if not design["gate_to_holdout"]:
            raise SystemExit("holdout refused: the design period did not pass the pre-registered gate")
        if (OUT / "holdout.json").exists():
            raise SystemExit("holdout already spent (results/holdout.json exists)")

    path, start, end = PERIODS[a.period]
    corpus = corpus_load(str(ROOT / path), "XAUUSD", "M15")
    frame = corpus.frame(parse_dates=["timestamp"])
    ts = pd.to_datetime(frame["timestamp"], utc=True)
    frame = frame[(ts >= pd.Timestamp(start, tz="UTC")) & (ts < pd.Timestamp(end, tz="UTC"))].reset_index(drop=True)
    print("corpus", corpus.path, corpus.sha256[:16], "rows", len(frame), frame.timestamp.iloc[0], "->",
          frame.timestamp.iloc[-1])

    bars = orb.kernel_bars(frame)
    cm = xau_measured_cost_model()
    acct = account()
    setups = orb.find_setups(frame)
    trades = []
    for s in setups:
        w = orb.walk(s.entry, s.direction, s.risk, bars, s.entry_idx)
        m = acct.money(s.entry, s.direction, s.risk, w["rr_gross"], w["exit_kind"], cm)
        lw = orb.walk(s.entry, "long", s.risk, bars, s.entry_idx)          # long_only control
        trades.append(dict(day=s.day, ts=str(frame.timestamp[s.entry_idx]), direction=s.direction,
                           entry=s.entry, stop=s.stop, risk=s.risk, **w, **m,
                           long_only_rr_net=lw["rr_gross"] - cm.cost_price(exit_kind=lw["exit_kind"],
                                                                           direction="long") / s.risk))
    adm = [t for t in trades if t["admitted"]]
    n = len(adm)
    rnd = sorted(orb.random_control([s for s, t in zip(setups, trades) if t["admitted"]], frame, bars, cm))
    p95 = rnd[int(0.95 * (len(rnd) - 1))] if rnd else None
    mean = lambda xs: (sum(xs) / len(xs)) if xs else None
    summary = dict(
        period=a.period, corpus=corpus.path, corpus_sha256=corpus.sha256, start=start, end_exclusive=end,
        days_with_setup=len(setups), admitted=n,
        rejected={r: sum(1 for t in trades if t.get("reject") == r) for r in {t.get("reject") for t in trades if not t["admitted"]}},
        win_rate_tp2=mean([1.0 if t["exit_kind"] == "TP_HIT" else 0.0 for t in adm]),
        mean_rr_gross=mean([t["rr_gross"] for t in adm]), mean_rr_net=mean([t["rr_net"] for t in adm]),
        mean_cost_r=mean([t["cost_r"] for t in adm]),
        inr_net_total=sum(t["inr_net"] for t in adm), inr_net_per_trade=mean([t["inr_net"] for t in adm]),
        exits={k: sum(1 for t in adm if t["exit_kind"] == k) for k in ("TP_HIT", "SL_HIT", "TIMEOUT")},
        by_direction={d: dict(n=len([t for t in adm if t["direction"] == d]),
                              mean_rr_net=mean([t["rr_net"] for t in adm if t["direction"] == d]))
                      for d in ("long", "short")},
        control_long_only_mean_rr_net=mean([t["long_only_rr_net"] for t in adm]),
        control_random_mean_rr_net=dict(median=rnd[len(rnd) // 2] if rnd else None, p95=p95),
        break_even_win_rate_after_tax_2R=round(1 / (1 + 2 * 0.688), 4),
    )
    beats = summary["mean_rr_net"] is not None and p95 is not None and summary["mean_rr_net"] > p95
    if a.period == "design":
        summary["gate_to_holdout"] = bool(summary["mean_rr_net"] and summary["mean_rr_net"] > 0 and beats)
    else:
        lo = summary["control_long_only_mean_rr_net"]
        summary["verdict"] = ("INSUFFICIENT" if n < 30 else
                              "PASS" if summary["inr_net_total"] > 0 and beats and summary["mean_rr_net"] > lo
                              else "FAIL")
    (OUT / f"{a.period}.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    with open(OUT / f"{a.period}_trades.csv", "w", newline="", encoding="utf-8") as f:
        keys = sorted({k for t in trades for k in t})
        wr = csv.DictWriter(f, fieldnames=keys)
        wr.writeheader()
        wr.writerows(trades)
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
