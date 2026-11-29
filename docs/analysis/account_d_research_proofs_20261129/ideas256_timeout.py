"""#245/#271 re-check: what a phase-1 TIMEOUT is made of (scratch, read-only, training windows only). 2026-11-28.
For the CRT kept book in the same 1,000 worlds (seed 7): TIMEOUT trials split into
  STUCK_AT_FLOOR  admission refused the remaining trades because equity after a $90 stop would fall below the max-loss floor
  PERIOD_END      the 365-day period ran out (stand-in for 'no time limit')
  DATA_END        the world's trades ran out first
with final net $ and trades taken."""
import random, sys
from collections import defaultdict, Counter
from datetime import timedelta
from pathlib import Path
import importlib.util
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import _rows, _trial, admission
from research.study import stack_search as ss
spec = importlib.util.spec_from_file_location("ss_script", "scripts/research/stack_search.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
firm, pay, lim = m._account(); cap, budget = lim["own_daily_cap_usd"], lim["stop_budget_usd"]
HERE = Path(__file__).parent
D = pd.read_parquet(HERE / "ideas236_pool.parquet"); C = D[D.set == "CRT"]
f = pd.DataFrame({"entry_ts": C.entry_ts.values, "exit_ts": pd.to_datetime(C.x_prod.values), "y_net": C.y_prod.values,
                  "cost_r": C.c_prod.values, "T": C["T"].values}).sort_values("entry_ts").reset_index(drop=True)
f["usd"] = f.y_net * budget / (1 + f.cost_r); k = ss.one_at_a_time(f)
tr = [(a.to_pydatetime(), b.to_pydatetime(), u) for a, b, u in zip(k.entry_ts, k.exit_ts, k.usd)]
print("floor", firm.max_loss_usd if hasattr(firm, "max_loss_usd") else "?", "target", firm.profit_target_usd, "period days", firm.period_calendar_days)


def worlds(tr, n, seed):
    r = random.Random(seed); by = defaultdict(list)
    for t in tr: by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); o = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); o += [(a + sh, b + sh, u) for a, b, u in by[src]]
        yield sorted(o)


kinds, nets, ntk, span = Counter(), defaultdict(list), defaultdict(list), []
for w in worlds(tr, 1000, 7):
    rows = _rows(w); res, taken = _trial(firm, rows, own_daily_cap_usd=cap, stop_budget_usd=budget)
    span.append((rows[-1][0] - rows[0][0]).days)
    if res != "TIMEOUT":
        kinds[res] += 1; continue
    end = rows[0][0] + timedelta(days=firm.period_calendar_days)
    later = [r for r in rows if r[0] < end and (not taken or r[0] > taken[-1][0])]
    reasons = Counter(admission(firm, now=o, trades=taken, floating_usd=0.0, stop_budget_usd=budget, own_daily_cap_usd=cap)[0] for o, _, _, _ in later[-20:])
    net = sum(p for _, _, p in taken)
    if later and reasons.most_common(1)[0][0] is not None and reasons.most_common(1)[0][0] == "firm_max_loss_room":
        kd = "STUCK_AT_FLOOR"
    elif rows[-1][0] >= end:
        kd = "PERIOD_END"
    else:
        kd = "DATA_END"
    kinds[kd] += 1; nets[kd].append(net); ntk[kd].append(len(taken))
print("world span days median", int(np.median(span)))
for kd, n in kinds.most_common():
    extra = f" net $ median {np.median(nets[kd]):+.0f} (p10 {np.percentile(nets[kd], 10):+.0f}, p90 {np.percentile(nets[kd], 90):+.0f}) trades median {int(np.median(ntk[kd]))}" if nets[kd] else ""
    print(f"{kd}: {n / 1000:.3f}{extra}")
