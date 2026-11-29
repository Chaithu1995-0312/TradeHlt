"""Idea #201 (scratch, read-only): profit ladder, CRT vs no-edge traders with the same trades, timing and costs.
Pre-registered 2026-11-27 before measuring. Training windows only (7 V4 train frames), one trade at a time.
Trade sets (all share CRT's one-at-a-time entry/exit times and per-trade cost_r):
  CRT        stored y_net.
  NE-SHIFT   CRT outcomes with CRT's mean gross R removed (gross mean = 0): same shape, zero edge.
  NE-COIN    gross +2R w.p. 1/3 else -1R (zero edge before cost), redrawn in every world; net = gross - cost_r.
  RANDOM     matched every-bar trades (same TF, direction, date), own one-at-a-time; reference only.
Rungs per world (1,000 day-block worlds, seed 7, core.firm_rules.payout_path, account D):
  r20  phase-1 running net touches +$20; P1 phase 1 pass; P2 phase 2 pass; FUND funded; PAY1 any PAID payout
  (>= $20 min withdrawal); PAY2 two or more PAID; mean paid $. Gap CRT - NE-SHIFT is the edge's whole effect;
  its error comes from CRT's mean gross R (day-cluster se), reported alongside."""
import runpy, random, sys
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.argv = [sys.argv[0], "0"]
G = runpy.run_path(__file__.replace("idea201_ladder.py", "dir_fm054_payout_pools.py"))
CRT, CTL, ss, firm, pay, cap, budget = (G[k] for k in ("CRT", "CTL", "ss", "firm", "pay", "cap", "budget"))
from core.firm_rules import _rows, _trial, payout_path
N = 1000
def oat(P):
    return ss.one_at_a_time(P.sort_values("entry_ts").reset_index(drop=True))
C = oat(CRT); R = oat(CTL)
gross = C.y_net + C.cost_r
dm = gross.groupby(C.entry_ts.dt.date).sum(); se = dm.std(ddof=1) * np.sqrt(len(dm)) / len(C)
print(f"CRT one-at-a-time n {len(C)}  mean net {C.y_net.mean():+.4f}  mean gross {gross.mean():+.4f} +/- {se:.4f} (day-cluster)  mean cost {C.cost_r.mean():.4f}")
print(f"RANDOM one-at-a-time n {len(R)}  mean net {R.y_net.mean():+.4f}")
S = C.assign(y_net=C.y_net - gross.mean())
def worlds(f, n, seed, coin=False):
    r = random.Random(seed); rc = np.random.default_rng(seed + 1)
    base = list(zip(f.entry_ts.dt.to_pydatetime(), f.exit_ts.dt.to_pydatetime(), f.y_net.to_numpy(float), f.cost_r.to_numpy(float)))
    by = defaultdict(list)
    for t in base: by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); o = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); o += [(a + sh, b + sh, y, c) for a, b, y, c in by[src]]
        o.sort()
        if coin:
            g = np.where(rc.random(len(o)) < 1 / 3, 2.0, -1.0)
            o = [(a, b, gi - c, c) for (a, b, _, c), gi in zip(o, g)]
        yield [(a, b, y * budget / (1 + c)) for a, b, y, c in o]
def ladder(name, f, coin=False):
    k = defaultdict(float)
    for w in worlds(f, N, 7, coin):
        _, taken = _trial(firm, _rows(w), own_daily_cap_usd=cap, stop_budget_usd=budget)
        k["r20"] += bool(len(taken)) and np.cumsum([x for *_, x in taken]).max() >= 20
        p = payout_path(firm, pay, w, own_daily_cap_usd=cap, stop_budget_usd=budget, data_end=max(b for _, b, _ in w))
        ph = p["phases"]
        k["P1"] += bool(ph) and ph[0]["result"] == "PASS"
        k["P2"] += len(ph) > 1 and ph[1]["result"] == "PASS"
        k["FUND"] += bool(p["reached_funded"])
        paid = [c for c in ((p["funded"] or {}).get("payouts") or []) if c["status"] == "PAID"]
        k["PAY1"] += len(paid) >= 1; k["PAY2"] += len(paid) >= 2; k["usd"] += sum(c["paid_usd"] for c in paid)
    row = {"set": name, "n": len(f), **{a: b / N for a, b in k.items()}}
    print({a: (round(b, 4) if isinstance(b, float) else b) for a, b in row.items()}, flush=True)
    return row
rows = [ladder("CRT", C), ladder("NE-SHIFT", S), ladder("NE-COIN", C, coin=True), ladder("RANDOM", R)]
# sensitivity: CRT shifted by +/- 1 se of its gross edge, to show how the ladder moves within the edge's error
rows += [ladder("CRT-1se", C.assign(y_net=C.y_net - se)), ladder("CRT+1se", C.assign(y_net=C.y_net + se))]
out = pd.DataFrame(rows); out.to_csv(Path(__file__).with_suffix(".csv"), index=False)
print("\n", out.round(3).to_string(index=False))
