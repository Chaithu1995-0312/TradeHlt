"""CRT state -> trade outcome, training windows only (scratch, read-only). 2026-11-28.
Per entry state (extract_units entry_kind), timeframe and direction: n, 2R-hit rate, net R after cost with
day-clustered error, vs the every-bar control of the same frames. Canonical load_window_rows, ACTIVE version."""
import json, sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_pooled import _utc
from research.study.stack_walk import STACK_ARM
HERE = Path(__file__).parent
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
REP = {d: json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FR}
ENG = {d: Path(REP[d]["train_run"]) / "entry_walk" / "engines.json" for d in FR}
from research.study.stack_walk import geometry, cost_model, calendar
G, C, CAL = geometry(), cost_model("XAUUSD"), calendar("XAUUSD")
fwd = sp.forward_candles(list(ENG.values()), "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
out = []
for wi, d in enumerate(FR):
    w = REP[d]["window"]
    L = sp.load_window_rows(ENG[d], date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD", forward=fwd)
    for T in ("M15", "H1"):
        rows, bars = L[T]; H = ss.HORIZON[T]
        for r in rows:
            if r["arm"] != STACK_ARM or r["horizon"] != H or r["geometry"] != ss.CRT_GEOMETRY:
                continue
            s = r["entry_row"]
            if len(bars[s + 1: s + 1 + H]) < H:
                continue
            out.append(dict(w=wi, T=T, kind=r["entry_kind"], direction=r["direction"], day=_utc(bars[s].timestamp).date(),
                            y=r["y_net"], c=r["cost_r"], k=r["exit_kind"]))
        eb, _ = ss.every_bar_outcomes(bars, date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), G, C, H, CAL)
        eb = eb.sample(min(len(eb), 4000), random_state=wi)
        for a in eb.itertuples():
            out.append(dict(w=wi, T=T, kind="EVERY_BAR", direction=a.direction, day=_utc(a.entry_ts).date(),
                            y=a.y_net, c=a.cost_r, k="TP_HIT" if a.y_gross > 1.5 else ("SL" if a.y_gross < -0.5 else "OTHER")))
    print("window", wi, len(out), flush=True)
df = pd.DataFrame(out); df.to_parquet(HERE / "state_zones_rows.parquet")
print(df.groupby(["T", "kind"]).size())
