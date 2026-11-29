"""Rules #216-#235 validation checks (scratch, read-only, training windows only). 2026-11-27.
Pools from dir_fm054_payout_pools.py (CRT and matched RANDOM: same TF, direction, date). One trade at a time.
  #224/#217 match table: n, trades/day, mean gross R, mean cost R, win share, mean hold hours, mean $ loss.
  #224 cost-matched random: RANDOM gross with CRT's mean cost in place of its own (is the 13x the cost gap?).
  #216 three meanings of +$20 in phase 1 (closed-trade basis; intrabar open P/L not in these lists):
       close  running closed net >= $20 at some trade close; eod  a firm day ends with net >= $20;
       paid   a PAID funded payout (>= $20 share, the firm's minimum withdrawal).
  #219/#228 end states: breach anywhere, phase-1 timeout.
  #223 overlap-skipped CRT trades (pool minus one-at-a-time): their mean net R vs the kept ones."""
import runpy, random, sys
from collections import defaultdict
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.argv = [sys.argv[0], "0"]
G = runpy.run_path(__file__.replace("rules216_235_checks.py", "dir_fm054_payout_pools.py"))
CRT, CTL, ss, firm, pay, cap, budget = (G[k] for k in ("CRT", "CTL", "ss", "firm", "pay", "cap", "budget"))
from core.firm_rules import _rows, _trial, payout_path
N = 1000
def oat(P): return ss.one_at_a_time(P.sort_values("entry_ts").reset_index(drop=True))
C, R = oat(CRT), oat(CTL)
def desc(name, f):
    g = f.y_net + f.cost_r; days = f.entry_ts.dt.date.nunique(); usd = f.y_net * budget / (1 + f.cost_r)
    print(f"{name:22s} n {len(f):4d} per day {len(f) / days:.2f} gross {g.mean():+.3f} cost {f.cost_r.mean():.3f} net {f.y_net.mean():+.3f} "
          f"win {(f.y_net > 0).mean():.3f} hold_h {((f.exit_ts - f.entry_ts).dt.total_seconds() / 3600).mean():.1f} mean_loss_usd {usd[usd < 0].mean():.1f}")
desc("CRT", C); desc("RANDOM", R)
k = CRT.sort_values("entry_ts").reset_index(drop=True); key = set(zip(C.entry_ts, C.direction))
sk = k[[(a, b) not in key for a, b in zip(k.entry_ts, k.direction)]]
print(f"#223 overlap-skipped CRT trades {len(sk)} mean net {sk.y_net.mean():+.3f}  kept {len(C)} mean net {C.y_net.mean():+.3f}")
def worlds(f, n, seed):
    r = random.Random(seed); by = defaultdict(list)
    for t in zip(f.entry_ts.dt.to_pydatetime(), f.exit_ts.dt.to_pydatetime(), f.y_net.to_numpy(float), f.cost_r.to_numpy(float)):
        by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); o = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); o += [(a + sh, b + sh, y * budget / (1 + c)) for a, b, y, c in by[src]]
        yield sorted(o)
def run(name, f):
    k = defaultdict(float)
    for w in worlds(f, N, 7):
        res, taken = _trial(firm, _rows(w), own_daily_cap_usd=cap, stop_budget_usd=budget)
        x = np.array([v for *_, v in taken]) if taken else np.zeros(1)
        k["close20"] += np.cumsum(x).max() >= 20
        dn = defaultdict(float)
        for _, c, v in taken: dn[firm.day(c)] += v
        eod = np.cumsum([dn[d] for d in sorted(dn)]) if dn else np.zeros(1)
        k["eod20"] += eod.max() >= 20
        k["P1"] += res == "PASS"; k["P1_timeout"] += res == "TIMEOUT"
        p = payout_path(firm, pay, w, own_daily_cap_usd=cap, stop_budget_usd=budget, data_end=max(b for _, b, _ in w))
        ends = [ph["result"] for ph in p["phases"]] + ([(p["funded"] or {}).get("end", "")] if p["funded"] else [])
        k["breach_any"] += any("BREACH" in e for e in ends)
        k["paid"] += any(c["status"] == "PAID" for c in ((p["funded"] or {}).get("payouts") or []))
    row = {"set": name, "n": len(f), **{a: b / N for a, b in k.items()}}
    print({a: (round(b, 3) if isinstance(b, float) else b) for a, b in row.items()}, flush=True); return row
gC = C.y_net + C.cost_r
rows = [run("CRT", C), run("NE-SHIFT (CRT, zero edge)", C.assign(y_net=C.y_net - gC.mean())), run("RANDOM", R)]
gR = R.y_net + R.cost_r
rows.append(run("RANDOM with CRT mean cost", R.assign(y_net=gR - C.cost_r.mean(), cost_r=C.cost_r.mean())))
rows.append(run("RANDOM zero edge, CRT cost", R.assign(y_net=gR - gR.mean() - C.cost_r.mean(), cost_r=C.cost_r.mean())))
pd.DataFrame(rows).to_csv(Path(__file__).with_suffix(".csv"), index=False)
