"""Run PREREG.md: design (both arms) or, per arm that passed its design gate, the holdout once.

  venv\\Scripts\\python.exe userinvestigation\\btc_crt_range\\run.py --period design
  venv\\Scripts\\python.exe userinvestigation\\btc_crt_range\\run.py --period holdout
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

import crt_range as cr  # noqa: E402
from config_layer.crt_engine_v2 import Candle  # noqa: E402
from config_layer.production_config import get_prod_section  # noqa: E402
from core.position_sizing import AccountRules, NetTargetPolicy  # noqa: E402
from data_ingestion.corpus_store import load as corpus_load  # noqa: E402
from research.resample import resample  # noqa: E402

PARENT = ROOT / "data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv"
PERIODS = {"design": ("2020-01-01", "2025-01-01"), "holdout": ("2025-01-01", "2026-10-09")}
OUT = HERE / "results"


def account_a():
    cm = dict(get_prod_section("capital_management"))
    cm["active_account"] = "A"                       # user choice 2026-10-31: the 10 lakh account
    rules = AccountRules.from_capital_management(cm, consumer="btc crt range research")
    policy = NetTargetPolicy.from_capital_management(cm, consumer="btc crt range research")
    return dict(stop_budget_inr=rules.max_sl_inr, min_net_inr=policy.min_net_target_inr(rules.capital_inr),
                usd_inr=float(cm["usd_to_inr_rate"]), tax=policy.tax_rate_on_profit,
                capital_inr=rules.capital_inr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", choices=PERIODS, required=True)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    arms = ("H4", "H1")
    if a.period == "holdout":
        design = json.loads((OUT / "design.json").read_text(encoding="utf-8"))
        arms = tuple(r for r in arms if design[r]["gate_to_holdout"])
        if not arms:
            raise SystemExit("holdout refused: no arm passed its pre-registered design gate")
        if (OUT / "holdout.json").exists():
            raise SystemExit("holdout already spent")

    corpus = corpus_load(str(PARENT), "BTCUSDT", "M15")
    frame = corpus.frame(parse_dates=["timestamp"])
    ts = pd.to_datetime(frame["timestamp"], utc=True)
    candles = [Candle(timestamp=t.to_pydatetime(), open=float(r.open), high=float(r.high), low=float(r.low),
                      close=float(r.close), volume=float(r.volume), index=i)
               for i, (t, r) in enumerate(zip(ts, frame.itertuples()))]
    bars = [cr.Bar(high=c.high, low=c.low, close=c.close, open=c.open, index=c.index) for c in candles]
    m15_times = [c.timestamp for c in candles]
    start, end = (pd.Timestamp(x, tz="UTC").to_pydatetime() for x in PERIODS[a.period])
    acct = account_a()
    print("corpus", corpus.path, corpus.sha256[:16], "M15 rows", len(candles), "period", start, "->", end)

    result = dict(period=a.period, corpus=corpus.path, corpus_sha256=corpus.sha256, account=acct,
                  cost_round_trip_bps=cr.COST.round_trip_bps, btc_spec=cr.BTC_SPEC,
                  break_even_win_rate_after_tax_2R=round(1 / (1 + 2 * (1 - acct["tax"])), 4))
    rows = []
    for rule in arms:
        htf = resample(candles, rule, calendar=corpus.calendar)
        horizon = cr.HORIZON_CANDLES * {"H4": 16, "H1": 4}[rule]
        sig = [s for s in cr.find_signals(rule, htf, m15_times)
               if start <= m15_times[s.entry_pos] + pd.Timedelta(minutes=15) <= end]
        taken = cr.sequential(sig, bars, horizon)
        trades = []
        for s, w in taken:
            m = cr.money(s.entry, s.risk, w["rr_gross"], stop_budget_inr=acct["stop_budget_inr"],
                         min_net_inr=acct["min_net_inr"], usd_inr=acct["usd_inr"], tax=acct["tax"])
            lw = cr.walk(s.entry, "long", s.risk, bars, s.entry_pos, horizon)
            trades.append(dict(rule=rule, ts=str(m15_times[s.entry_pos]), direction=s.direction, entry=s.entry,
                               stop=s.stop, risk=s.risk, risk_pct=s.risk / s.entry, **w, **m,
                               long_only_rr_net=lw["rr_gross"] - cr.COST.cost_r(s.entry, s.risk)))
        adm = [t for t in trades if t["admitted"]]
        rnd = sorted(cr.random_side_control([s for (s, _), t in zip(taken, trades) if t["admitted"]],
                                            bars, horizon))
        p95 = rnd[int(0.95 * (len(rnd) - 1))] if rnd else None
        mean = lambda xs: (sum(xs) / len(xs)) if xs else None
        r = dict(signals=len(sig), taken=len(taken), admitted=len(adm),
                 rejected={k: sum(1 for t in trades if t.get("reject") == k)
                           for k in {t.get("reject") for t in trades if not t["admitted"]}},
                 win_rate_tp2=mean([1.0 if t["exit_kind"] == "TP_HIT" else 0.0 for t in adm]),
                 exits={k: sum(1 for t in adm if t["exit_kind"] == k) for k in ("TP_HIT", "SL_HIT", "TIMEOUT")},
                 mean_rr_gross=mean([t["rr_gross"] for t in adm]), mean_cost_r=mean([t["cost_r"] for t in adm]),
                 mean_rr_net=mean([t["rr_net"] for t in adm]),
                 median_risk_pct=sorted(t["risk_pct"] for t in adm)[len(adm) // 2] if adm else None,
                 inr_net_total=sum(t["inr_net"] for t in adm),
                 inr_net_per_trade=mean([t["inr_net"] for t in adm]),
                 by_direction={d: dict(n=sum(1 for t in adm if t["direction"] == d),
                                       mean_rr_net=mean([t["rr_net"] for t in adm if t["direction"] == d]))
                               for d in ("long", "short")},
                 by_year={y: dict(n=sum(1 for t in adm if t["ts"][:4] == y),
                                  mean_rr_net=mean([t["rr_net"] for t in adm if t["ts"][:4] == y]))
                          for y in sorted({t["ts"][:4] for t in adm})},
                 control_long_only_mean_rr_net=mean([t["long_only_rr_net"] for t in adm]),
                 control_random_side=dict(median=rnd[len(rnd) // 2] if rnd else None, p95=p95))
        beats = r["mean_rr_net"] is not None and p95 is not None and r["mean_rr_net"] > p95
        if a.period == "design":
            r["gate_to_holdout"] = bool(r["mean_rr_net"] is not None and r["mean_rr_net"] > 0 and beats)
        else:
            r["verdict"] = ("INSUFFICIENT" if len(adm) < 30 else
                            "PASS" if r["inr_net_total"] > 0 and beats
                            and r["mean_rr_net"] > r["control_long_only_mean_rr_net"] else "FAIL")
        result[rule] = r
        rows += trades
        print(rule, json.dumps(r, indent=1, default=str))
    (OUT / f"{a.period}.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    with open(OUT / f"{a.period}_trades.csv", "w", newline="", encoding="utf-8") as f:
        keys = sorted({k for t in rows for k in t})
        wr = csv.DictWriter(f, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)


if __name__ == "__main__":
    main()
