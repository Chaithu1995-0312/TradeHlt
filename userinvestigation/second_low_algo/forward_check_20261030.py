"""Score the frozen second-low rule's forward window without editing the frozen tool.

The tool (sha 41b9818b) calls FeaturePipeline without `timeframe=`; since CH-timeframe-ssot-v1
(2026-10-10) that raises on H4 frames, so the scheduled live task has failed every run since.
Here the tool module is imported unchanged and only its FeaturePipeline name is wrapped to
declare the bar size it is actually given. Step 1 proves the wrapper reproduces the frozen
backtest; step 2 scores triggers on/after the forward start (MT5 history).
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(r"D:\Tradelatest")
TOOL = ROOT / "userinvestigation/second_low_algo/second_low_algo.py"
RULE = json.loads((TOOL.parent / "rule_frozen.json").read_text(encoding="utf-8"))
assert hashlib.sha256(TOOL.read_bytes()).hexdigest() == RULE["tool_sha256"], "tool changed"

spec = importlib.util.spec_from_file_location("sla", TOOL)
sla = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sla)
_FP = sla.FeaturePipeline
_TF_BY_MIN = {15: "M15", 60: "H1", 240: "H4"}


def _declared(df, cfg=None, **kw):
    minutes = int(pd.Series(df["timestamp"]).diff().dt.total_seconds().div(60).mode().iloc[0])
    # The frozen tool feeds broker-clock stamps; at freeze time the pipeline cut D1 (PDH/PDL) on
    # plain calendar days of whatever clock it was given. UTC_CALENDAR reproduces that grid;
    # step 1 checks it against the frozen rows.
    from features.market_calendar import UTC_CALENDAR
    return _FP(df, cfg=cfg, timeframe=_TF_BY_MIN[minutes], calendar=UTC_CALENDAR, **kw)


sla.FeaturePipeline = _declared
tf, cond = RULE["timeframe"], RULE["condition"]
out = {}

# ---- step 1: parity against the frozen backtest rows --------------------------------------
m15 = sla.load_csvs([str(ROOT / "data/mt5/XAUUSD_M15.csv"),
                     str(ROOT / "data/mt5/XAUUSD_M15_2026-04-20_to_2026-10-06.csv")])
print("parity corpus rows", len(m15), m15.timestamp.iloc[0], "->", m15.timestamp.iloc[-1])
new = sla.build_rows(m15, tf)
old = [json.loads(l) for l in (TOOL.parent / f"backtest_{tf}.jsonl").read_text().splitlines() if l]
keys = ("trigger_ts", "entry", "sl", "tp2", "pdl_distance", "status", "rr_gross")
mism = []
for a, b in zip(old, new):
    for k in keys:
        va, vb = a.get(k), b.get(k)
        if isinstance(va, float) and isinstance(vb, float):
            if abs(va - vb) > 1e-6:
                mism.append((a["trigger_ts"], k, va, vb))
        elif va != vb:
            mism.append((a["trigger_ts"], k, va, vb))
out["parity"] = dict(old_n=len(old), new_n=len(new), mismatches=len(mism), first=mism[:8])
print("parity", out["parity"])

# ---- step 2: forward window from MT5 -------------------------------------------------------
m15f = sla.fetch_mt5(90)
print("forward data", len(m15f), m15f.timestamp.iloc[0], "->", m15f.timestamp.iloc[-1])
rows = sla.build_rows(m15f, tf, eval_start=pd.Timestamp("2026-10-07"), include_closed_tail=True)
bars = sla.to_candles(sla.tf_frame(m15f, tf, True))
by_ts = {str(pd.Timestamp(b.timestamp)): i for i, b in enumerate(bars)}
fwd = []
for r in rows:
    r["passes_filter"] = bool(sla.CONDITIONS[cond](r))
    i = by_ts[r["trigger_ts"]]
    future = bars[i + 1:]
    # account-B view: TP2 is final, no partial, original stop (user hard rule 2026-10-29)
    tp2_only = None
    if future:
        o = sla.multi_tp_walk(r["entry"], "long", r["sl"], r["tp1"], r["tp2"], future,
                              partial_fraction=0.0, trail_fraction=None,
                              max_forward=len(future), entry_index=bars[i].index)
        tp2_only = dict(outcome=o.outcome, rr_gross=o.rr_gross if o.outcome != "TIMEOUT" else None,
                        mark_r=o.rr_gross, bars=o.duration_candles)
    fwd.append({k: r.get(k) for k in ("trigger_ts", "level", "entry", "sl", "tp2", "risk",
                                      "pdl_distance", "passes_filter", "status", "outcome",
                                      "exit_kind", "rr_gross", "mark_r_now")} | {"tp2_only": tp2_only})
out["forward"] = dict(data_first=str(m15f.timestamp.iloc[0]), data_last=str(m15f.timestamp.iloc[-1]),
                      triggers=len(fwd), taken=sum(r["passes_filter"] for r in fwd), rows=fwd)
print(json.dumps(out["forward"], indent=1, default=str))
Path(sys.argv[1]).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
