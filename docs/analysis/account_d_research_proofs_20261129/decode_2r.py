"""Scratch: CRT M15 trades of V4 train window 1 (stack contract arm sl_first, structural, h96) whose
price went 2R or more in favour. Read-only; writes nothing to the repo."""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, "src")
from research.study import stack_pooled as sp
from research.study.stack_search import HORIZON, CRT_GEOMETRY
from research.study.stack_walk import STACK_ARM

run = Path("results/studies/timeframe_stack/20261126T122935Z-bfac15")
eng = run / "entry_walk" / "engines.json"
loaded = sp.load_window_rows(eng, date(2024, 11, 21), date(2025, 2, 20), "XAUUSD")
rows, bars = loaded["M15"]
rows = [r for r in rows if r["arm"] == STACK_ARM and r["horizon"] == HORIZON["M15"] and r["geometry"] == CRT_GEOMETRY]
out = []
for r in rows:
    long = r["direction"] == "long"
    risk = abs(r["entry"] - r["sl"])
    fut = bars[r["entry_row"] + 1: r["entry_row"] + 1 + r["horizon"]]
    best, first2r, firstsl, path = 0.0, None, None, []
    for i, b in enumerate(fut, 1):
        fav = (b.high - r["entry"]) / risk if long else (r["entry"] - b.low) / risk
        adv = (r["entry"] - b.low) / risk if long else (b.high - r["entry"]) / risk
        best = max(best, fav)
        if first2r is None and fav >= 2.0:
            first2r = i
        if firstsl is None and adv >= 1.0:
            firstsl = i
    out.append({k: r[k] for k in ("entry_kind", "direction", "entry", "sl", "tp2", "atr_abs", "sl_atr", "outcome",
                                  "duration", "y_gross", "cost_r", "y_net", "nights")} |
               {"entry_ts": str(bars[r["entry_row"]].timestamp), "risk": risk, "mfe_r_96": round(best, 2),
                "bar_first_2r": first2r, "bar_first_sl": firstsl})
hit = [o for o in out if o["mfe_r_96"] >= 2.0]
print("rows", len(out), "mfe>=2R in 96 bars", len(hit),
      "of which TP2 booked", sum(o["y_gross"] >= 1.999 for o in hit))
for o in sorted(hit, key=lambda o: -o["mfe_r_96"]):
    print(json.dumps(o, default=str))

import statistics as S
miss = [o for o in hit if o["y_gross"] < 1.999]
same = [o for o in miss if o["bar_first_2r"] == o["bar_first_sl"]]
slfirst = [o for o in miss if o["bar_first_sl"] is not None and o["bar_first_sl"] < o["bar_first_2r"]]
print("\nmissed", len(miss), "same bar", len(same), "stop clearly first", len(slfirst))
for name, g in (("TP2 booked", [o for o in hit if o["y_gross"] >= 1.999]), ("missed", miss), ("all 129", out)):
    print(name, "median stop/ATR", round(S.median(o["sl_atr"] for o in g), 2), "median cost R", round(S.median(o["cost_r"] for o in g), 3),
          "median stop $", round(S.median(o["risk"] for o in g), 2))
print("stop < 0.5 ATR: n", sum(o["sl_atr"] < .5 for o in out), "mean net", round(S.mean(o["y_net"] for o in out if o["sl_atr"] < .5), 3))
print("stop >= 0.5 ATR: n", sum(o["sl_atr"] >= .5 for o in out), "mean net", round(S.mean(o["y_net"] for o in out if o["sl_atr"] >= .5), 3))
print("stop >= 1 ATR: n", sum(o["sl_atr"] >= 1 for o in out), "mean net", round(S.mean(o["y_net"] for o in out if o["sl_atr"] >= 1), 3))
ix = {str(b.timestamp): i for i, b in enumerate(bars)}
for ts in ("2024-12-24 11:15:00", "2024-11-22 15:45:00", "2025-01-13 00:00:00"):
    i = ix[ts]
    print("\n", ts)
    for b in bars[i:i + 4]:
        print("  ", b.timestamp, "O", b.open, "H", b.high, "L", b.low, "C", b.close)
