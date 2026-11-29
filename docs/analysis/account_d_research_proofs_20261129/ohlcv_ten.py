"""Scratch: OHLCV of the entry bar, the next bar and the target bar for the 10 trades of pass_ten.py."""
import json, sys
from datetime import date
from pathlib import Path
import pandas as pd
sys.path.insert(0, "src")
from research.study import stack_pooled as sp
PICK = [("M15","2024-11-21 11:30","short",2663.61),("M15","2025-01-22 16:15","short",2750.81),
        ("M15","2025-03-31 15:00","short",3117.85),("H1","2025-05-27 04:00","short",3306.77),
        ("M15","2025-08-20 01:30","long",3329.16),("M15","2025-11-03 15:15","short",3973.65),
        ("M15","2026-01-14 13:00","short",4600.04),("M15","2026-03-27 14:00","long",4524.80),
        ("H1","2026-06-12 05:00","long",4209.97),("M15","2026-08-16 22:45","short",4381.89)]
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d/"frames_report.json").exists())
reps = [json.loads((d/"frames_report.json").read_text(encoding="utf-8")) for d in FR]
eng = [Path(r["train_run"])/"entry_walk"/"engines.json" for r in reps]
fwd = sp.forward_candles(eng, "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
idx = {}
for rep, e in zip(reps, eng):
    w = rep["window"]
    L = sp.load_window_rows(e, date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD", forward=fwd)
    for T in ("M15", "H1"):
        bars = L[T][1]
        for i, b in enumerate(bars):
            idx.setdefault((T, pd.Timestamp(b.timestamp).tz_localize(None).strftime("%Y-%m-%d %H:%M")), (bars, i))
print("bar fields:", [a for a in dir(idx[next(iter(idx))][0][0]) if not a.startswith("_")][:12])
for n, (T, t, d, tp) in enumerate(PICK, 1):
    bars, i = idx[(T, t)]
    hit = next(j for j in range(i + 1, i + 200) if (bars[j].low <= tp if d == "short" else bars[j].high >= tp))
    print(f"\n#{n} {T} {d} entry bar {t}, target {tp}")
    for tag, j in (("entry", i), ("next", i + 1), ("target", hit)):
        b = bars[j]
        print(f"  {tag:<7}{pd.Timestamp(b.timestamp).strftime('%Y-%m-%d %H:%M')}  O {b.open:.2f}  H {b.high:.2f}  "
              f"L {b.low:.2f}  C {b.close:.2f}  V {getattr(b, 'volume', float('nan')):.0f}")
