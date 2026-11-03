"""Narrow linked CRT DISPLACEMENT events by one structural FM condition; pick on Apr-Jun, test once on Jul-Sep.

Pre-declared (2026-10-31, before any outcome was looked at):
  population  linked DISPLACEMENT rows with an engine-walk R (eng_rr), BTCUSDT 2026-04..09
              (userinvestigation/crt_link/results_20261031/btcusdt_6m/*/linked_events.csv)
  FM set      ontology knowledge_class "Structural" ids with a per-bar vector value:
              FM-091 sweep_detected, FM-090 liquidity_sweep, FM-057 break_of_structure, FM-045 swing_high,
              FM-046 swing_low, FM-055 higher_high, FM-056 lower_low, FM-121 higher_low, FM-122 lower_high,
              FM-123 sideways, FM-054 trend_bias, FM-052 session  (FM-051 hour_of_day left out: 24 cells)
  conditions  binary, at the event bar's close; signed FMs read against the trade direction d
  selection   the ONE condition with the highest train mean eng_rr among n_train >= 15 (ties: larger n)
  test        that condition on Jul-Sep only. PASS needs test mean > 0 AND test n >= 30; n < 30 = INSUFFICIENT.
              Every other condition's test value is printed as description only (no reselection).
Gross R (engine position service, TP2 final). No cost/tax: BTCUSDT has no declared cost.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from config_layer.production_config import get_prod_section  # noqa: E402
from data_ingestion.corpus_store import load as corpus_load  # noqa: E402
from features.feature_pipeline import FeaturePipeline  # noqa: E402
from research.bar_pipeline.config_scope import registry_version  # noqa: E402

RESULTS = ROOT / "userinvestigation/crt_link/results_20261031/btcusdt_6m"
PARENT = ROOT / "data/binance/btcusdt_2020_2026/BTCUSDT_M15.csv"
REGISTRY = "v2_htfcrt_btcusd_shadow_2026_10"
SPLIT = pd.Timestamp("2026-07-01", tz="UTC")
MIN_TRAIN, MIN_TEST = 15, 30
FLAGS = ("sweep_detected", "swing_high", "swing_low", "higher_high", "lower_low",
         "higher_low", "lower_high", "sideways")


def utc(x):
    t = pd.Timestamp(x)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def conditions(f, d):
    """Binary structural conditions for one event. f = feature row, d = +1 long / -1 short."""
    c = {}
    for k in FLAGS:
        c[f"{k}=1"] = f[k] == 1
        c[f"{k}=0"] = f[k] == 0
    ls = f["liquidity_sweep"]   # +1 upper level swept, -1 lower level swept (FM-090)
    c["sweep_on_setup_side"] = (d > 0 and ls == -1) or (d < 0 and ls == 1)
    c["sweep_opposite_side"] = (d > 0 and ls == 1) or (d < 0 and ls == -1)
    c["no_sweep_this_bar"] = ls == 0
    for k in ("break_of_structure", "trend_bias"):
        v = f[k] * d
        c[f"{k}_with_trade"] = v > 0
        c[f"{k}_against_trade"] = v < 0
        c[f"{k}_none"] = v == 0
    for s in range(5):
        c[f"session={s}"] = f["session"] == s
    return c


def summary(rs):
    n = len(rs)
    if not n:
        return dict(n=0, mean_R=None, tp2_rate=None)
    return dict(n=n, mean_R=round(sum(r["R"] for r in rs) / n, 4),
                tp2_rate=round(sum(r["exit"] == "TP2" for r in rs) / n, 4))


def main():
    events = []
    for f in sorted(RESULTS.glob("W*/linked_events.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r["state"] == "DISPLACEMENT" and r.get("eng_rr") not in (None, ""):
                events.append(dict(ts=utc(r["timestamp"]), d=1 if r["direction"] == "long" else -1,
                                   R=float(r["eng_rr"]), exit=r["eng_exit"]))
    corpus = corpus_load(str(PARENT), "BTCUSDT", "M15")
    raw = corpus.frame(parse_dates=["timestamp"])
    raw = raw[(raw.timestamp >= "2026-02-15") & (raw.timestamp < "2026-10-01")].reset_index(drop=True)
    with registry_version(REGISTRY):
        enr, _ = FeaturePipeline(raw.copy(), cfg=get_prod_section("feature_pipeline"),
                                 timeframe="M15", calendar=corpus.calendar).run()
    feat = {utc(t): row for t, row in zip(enr["timestamp"], enr.to_dict("records"))}
    missing = [e for e in events if e["ts"] not in feat]
    events = [dict(e, c=conditions(feat[e["ts"]], e["d"])) for e in events if e["ts"] in feat]
    train = [e for e in events if e["ts"] < SPLIT]
    test = [e for e in events if e["ts"] >= SPLIT]

    table = {}
    for name in events[0]["c"]:
        table[name] = dict(train=summary([e for e in train if e["c"][name]]),
                           test=summary([e for e in test if e["c"][name]]))
    eligible = [(v["train"]["mean_R"], v["train"]["n"], k) for k, v in table.items()
                if v["train"]["n"] >= MIN_TRAIN]
    best = max(eligible)[2] if eligible else None
    t = table[best]["test"] if best else None
    verdict = ("NO_ELIGIBLE_CONDITION" if best is None else
               "INSUFFICIENT" if t["n"] < MIN_TEST else
               "PASS" if t["mean_R"] > 0 else "FAIL")
    out = dict(population=dict(all=summary(events), train=summary(train), test=summary(test),
                               missing_feature_rows=len(missing)),
               selected=best, selected_train=table[best]["train"] if best else None,
               selected_test=t, verdict=verdict, break_even_tp2_rate=round(1 / 3, 4),
               corpus=dict(path=corpus.path, sha256=corpus.sha256), registry=REGISTRY,
               conditions=table)
    target = RESULTS / "structural_narrow.json"
    target.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("population", "selected", "selected_train", "selected_test",
                                          "verdict")}, indent=1, default=str))
    print("\ncondition                         train n  mean    | test n  mean   (description only)")
    for k, v in sorted(table.items(), key=lambda kv: -(kv[1]["train"]["mean_R"] or -9)):
        a, b = v["train"], v["test"]
        print(f"{k:32s} {a['n']:6d} {a['mean_R'] if a['mean_R'] is not None else '-':>7} | "
              f"{b['n']:5d} {b['mean_R'] if b['mean_R'] is not None else '-':>7}")


if __name__ == "__main__":
    main()
