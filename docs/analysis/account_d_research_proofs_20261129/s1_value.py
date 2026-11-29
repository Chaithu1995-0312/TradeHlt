"""PEP-20261127 S1 (scratch, read-only): does the state k bars after entry change P(booked 2R)?

CRT pool = V4 Track A trades (stack contract: sl_first, structural, horizon 96 M15 / 24 H1), deduped as
build_universe does. Control = every-bar entries (fixed_atr, same arm/horizon) via the same walk_all call
stack_search.every_bar_outcomes makes, on a random sample of bars. State at bar k uses only bars 1..k
(canonical forward_walk.level_touches, max_forward=k) plus bar k's close. Only trades still open at k
(neither -1R nor +2R touched by bar k) are conditioned. Usage: s1_path.py [n_windows] (default 7)."""
import json
import random
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from execution.primitives.forward_walk import level_touches
from features.market_calendar import calendar_for_instrument
from research.state_entry.extract import EntryUnit
from research.state_entry.walk import ATR_PERIOD, GEOM_FIXED_ATR, walk_all
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_pooled import _utc
from research.study.stack_walk import STACK_ARM, cost_model, geometry

NW = int(sys.argv[1]) if len(sys.argv) > 1 else 7
KS = (1, 2, 4, 8)
EB_PER_WINDOW = 3000            # every-bar units per timeframe per window (sampled bars x 1 random direction)
rnd = random.Random(20261127)

FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
reps = sorted((json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FR), key=lambda r: r["window"]["start"])[:NW]
eng = [Path(r["train_run"]) / "entry_walk" / "engines.json" for r in reps]
fwd = sp.forward_candles(eng, "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
g, cost, cal = geometry(), cost_model("XAUUSD"), calendar_for_instrument("XAUUSD")


def states(r, bars, src, T, wi):
    risk = abs(r["entry"] - r["sl"])
    fut = bars[r["entry_row"] + 1: r["entry_row"] + 1 + r["horizon"]]
    win = r["y_gross"] >= 1.999
    out = []
    for k in KS:
        if len(fut) < k:
            continue
        t = level_touches(r["direction"], r["entry"], risk, fut, (2.0,), entry_index=bars[r["entry_row"]].index,
                          max_forward=k, stop_r=-1.0)
        if t.stop.bar is not None or t.levels[0].bar is not None:
            continue                                # already exited by bar k: no decision left
        sign = 1 if r["direction"] == "long" else -1
        out.append({"src": src, "T": T, "w": wi, "k": k, "win": win, "y_net": r["y_net"], "y_gross": r["y_gross"], "cost_r": r["cost_r"],
                    "close_r": sign * (fut[k - 1].close - r["entry"]) / risk,
                    "mfe_r": t.mfe / risk, "mae_r": t.mae / risk})
    return out


S, base = [], []
for wi, (rep, e) in enumerate(zip(reps, eng)):
    w = rep["window"]
    start, end = date.fromisoformat(w["start"]), date.fromisoformat(w["end"])
    L = sp.load_window_rows(e, start, end, "XAUUSD", forward=fwd)
    for T in ss.TRIGGER_TFS:
        rows, bars = L[T]
        seen = set()
        for r in rows:
            if r["arm"] != STACK_ARM or r["horizon"] != ss.HORIZON[T] or r["geometry"] != ss.CRT_GEOMETRY:
                continue
            key = (str(bars[r["entry_row"]].timestamp), r["direction"])
            if key in seen:
                continue
            seen.add(key)
            base.append({"src": "CRT", "T": T, "w": wi, "win": r["y_gross"] >= 1.999, "y_net": r["y_net"],
                         "stop_first": None})
            S += states(r, bars, "CRT", T, wi)
        idx = [i for i, b in enumerate(bars) if i >= ATR_PERIOD and start <= _utc(b.timestamp).date() <= end]
        pick = rnd.sample(idx, min(EB_PER_WINDOW, len(idx)))
        units = [EntryUnit(entry_kind="EVERY_BAR", direction=rnd.choice(("long", "short")), entry_row=i,
                           entry_price=bars[i].close, setup_sweep_row=i, sweep_row=i, displacement_row=None,
                           engine_atr=None, event_ts=str(bars[i].timestamp)) for i in pick]
        erows, _ = walk_all(units, bars, g, cost, horizons=(ss.HORIZON[T],), arms=(STACK_ARM,),
                            geometries=(GEOM_FIXED_ATR,), calendar=cal)
        for r in erows:
            base.append({"src": "EVERY_BAR", "T": T, "w": wi, "win": r["y_gross"] >= 1.999, "y_net": r["y_net"]})
            S += states(r, bars, "EVERY_BAR", T, wi)
    print(f"window {wi + 1} {start}..{end} done", flush=True)

B, S = pd.DataFrame(base), pd.DataFrame(S)
print("\n=== base rates (all trades) ===")
print(B.groupby(["T", "src"]).agg(n=("win", "size"), p_2r=("win", "mean"), mean_net=("y_net", "mean")).round(3))

BINS = {"close_r": [-1, -0.5, -0.25, 0, 0.25, 0.5, 1, 2.01],
        "mae_r": [-1.01, -0.75, -0.5, -0.25, 0.001],
        "mfe_r": [0, 0.25, 0.5, 1, 2.01]}
pd.set_option("display.width", 250)
rows = []
for (T, k), g_ in S.groupby(["T", "k"]):
    for src in ("CRT", "EVERY_BAR"):
        a = g_[g_.src == src]
        p0 = a.win.mean()
        for m, edges in BINS.items():
            q = pd.cut(a[m], edges, right=False)
            for b, s in a.groupby(q, observed=True):
                n = len(s)
                p = s.win.mean()
                rows.append({"T": T, "k": k, "src": src, "measure": m, "bin": str(b), "n": n, "p_2r": p,
                             "alive_p": p0, "z_vs_alive": (p - p0) / np.sqrt(p0 * (1 - p0) / n) if n else np.nan,
                             "mean_net": s.y_net.mean()})
R = pd.DataFrame(rows)
R.to_csv(Path(__file__).with_name(f"s1_path_w{NW}.csv"), index=False)

print("\n=== alive at bar k: share and P(2R) ===")
print(S.groupby(["T", "k", "src"]).agg(alive=("win", "size"), p_2r=("win", "mean"), mean_net=("y_net", "mean")).round(3))

# CRT vs every-bar in the same bin: does CRT's curve differ from the random-entry curve?
print("\n=== close_r at bar k: P(2R) CRT vs every-bar (bins with CRT n >= 30) ===")
c = R[(R.measure == "close_r")]
piv = c.pivot_table(index=["T", "k", "bin"], columns="src", values=["n", "p_2r"])
piv.columns = [f"{a}_{b}" for a, b in piv.columns]
piv = piv[piv["n_CRT"] >= 30].copy()
se = np.sqrt(piv.p_2r_EVERY_BAR * (1 - piv.p_2r_EVERY_BAR) / piv.n_CRT)
piv["z_crt_vs_eb"] = (piv.p_2r_CRT - piv.p_2r_EVERY_BAR) / se
print(piv.round(3).to_string())

print("\n=== gate: CRT bins (n>=30) with |z| > 2 against the alive rate / against every-bar ===")
crt = R[(R.src == "CRT") & (R.n >= 30)]
print("tests", len(crt), "| |z_vs_alive|>2:", int((crt.z_vs_alive.abs() > 2).sum()),
      "| expected by chance ~", round(0.0455 * len(crt), 1))
print("close_r bins vs every-bar: tests", len(piv), "| |z|>2:", int((piv.z_crt_vs_eb.abs() > 2).sum()),
      "| expected ~", round(0.0455 * len(piv), 1))
print(crt.loc[crt.z_vs_alive.abs() > 2, ["T", "k", "measure", "bin", "n", "p_2r", "alive_p", "z_vs_alive"]].round(3).to_string(index=False))

# ---- value of an exit at bar k vs holding (same trade, same costs; swap ignored) ----
# hold = booked y_gross; exit now = bar-k close in R. Difference > 0 means holding is worth more.
S["hold_minus_exit"] = S["y_gross"] - S["close_r"]
print("\n=== hold minus exit-at-bar-k, gross R, by close_r bin (CRT | every-bar), bins n>=30 ===")
S["bin"] = pd.cut(S["close_r"], BINS["close_r"], right=False).astype(str)
V = S.groupby(["T", "k", "bin", "src"]).agg(n=("hold_minus_exit", "size"), mean=("hold_minus_exit", "mean"),
                                           sd=("hold_minus_exit", "std")).reset_index()
V["se"] = V["sd"] / np.sqrt(V["n"])
V = V[V.n >= 30]
print(V.pivot_table(index=["T", "k", "bin"], columns="src", values=["n", "mean", "se"]).round(3).to_string())
print("\nall alive trades, any state:")
print(S.groupby(["T", "k", "src"])["hold_minus_exit"].agg(["size", "mean", "sem"]).round(3))
