"""PEP-20261127 breach decode (scratch, read-only). Phase 1 of account D on the CRT trade list, 2,000
whole-day worlds. For every DAILY_BREACH: what made the breach day's closed loss reach -$300 although the
$270 own cap is checked at each entry? Then two counterfactual admissions built only from canonical
firm_rules pieces (admission / _breach / trial_status), never edited:
  OPEN_RISK   each open trade counts as a full stop (floating = -stop budget x open trades) at admission
  ONE_AT_A_TIME   no new trade while one is open
"""
import importlib.util
import random
import sys
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from core.firm_rules import REASON_PASSED, _breach, _rows, _trial, admission, trial_status

spec = importlib.util.spec_from_file_location("ss_script", "scripts/research/stack_search.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
firm, pay, lim = m._account()
cap, budget = lim["own_daily_cap_usd"], lim["stop_budget_usd"]
rnd = random.Random(7)
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())


def ts(s):
    t = pd.to_datetime(s)
    return t.dt.tz_localize(None) if t.dt.tz is not None else t


crt = []
for d in FR:
    for T in ("M15", "H1"):
        c = pd.read_parquet(d / f"crt_{T}.parquet")
        c["entry_ts"], c["exit_ts"] = ts(c["entry_ts"]), ts(c["exit_ts"])
        for r in c.drop_duplicates(["entry_ts", "direction"]).itertuples():
            crt.append((r.entry_ts.to_pydatetime(), r.exit_ts.to_pydatetime(), float(r.y_net) * budget))
crt.sort()
pnl = np.array([x for _, _, x in crt])
print(f"trades {len(crt)}; losses {int((pnl < 0).sum())}; losses worse than -$90 (beyond -1R): "
      f"{int((pnl < -budget).sum())} ({(pnl < -budget).sum() / (pnl < 0).sum():.1%} of losses), worst ${pnl.min():.0f}, "
      f"mean loss ${pnl[pnl < 0].mean():.0f}")
hold_h = np.array([(c - o).total_seconds() / 3600 for o, c, _ in crt])
print(f"holding time hours: median {np.median(hold_h):.1f}, share closing on a later firm day "
      f"{np.mean([firm.day(c) != firm.day(o) for o, c, _ in crt]):.1%}")

by_day = defaultdict(list)
for t in crt:
    by_day[firm.day(t[0])].append(t)
days = sorted(by_day)


def world():
    order = rnd.sample(days, len(days))
    out = []
    for slot, src in zip(days, order):
        sh = timedelta(days=(slot - src).days)
        out += [(o + sh, c + sh, x) for o, c, x in by_day[src]]
    return _rows(sorted(out))


def trial_variant(rows, mode):
    """Same loop as firm_rules._trial; only the admission's floating input / skip rule changes."""
    taken = []
    end = rows[0][0] + timedelta(days=firm.period_calendar_days)
    for o, c, p, w in rows:
        if o >= end or trial_status(firm, now=o, trades=taken) is not None:
            break
        open_n = sum(1 for oo, cc, _ in taken if cc > o)
        if mode == "ONE_AT_A_TIME" and open_n:
            continue
        floating = -budget * open_n if mode == "OPEN_RISK" else 0.0
        reason, _ = admission(firm, now=o, trades=taken, floating_usd=floating, stop_budget_usd=budget,
                              own_daily_cap_usd=cap)
        if reason is not None:
            continue
        taken.append((o, c, p))
        b = _breach(firm, taken, c, opened_at=o, worst_open_usd=w)
        if b is not None:
            return b, taken
        if trial_status(firm, now=c, trades=taken) == REASON_PASSED:
            return "PASS", taken
    return "TIMEOUT", taken


causes, results = Counter(), {k: Counter() for k in ("CURRENT", "OPEN_RISK", "ONE_AT_A_TIME")}
detail = []
N = 2000
for _ in range(N):
    rows = world()
    res, taken = _trial(firm, rows, own_daily_cap_usd=cap, stop_budget_usd=budget)
    results["CURRENT"][res] += 1
    for mode in ("OPEN_RISK", "ONE_AT_A_TIME"):
        results[mode][trial_variant(rows, mode)[0]] += 1
    if res != "DAILY_BREACH":
        continue
    bday = firm.day(taken[-1][1])
    closing = [(o, c, x) for o, c, x in taken if firm.day(c) == bday]
    day_net = sum(x for _, _, x in closing)
    # trades open at the moment each closing trade was admitted (other taken trades not yet closed)
    conc = max(sum(1 for oo, cc, _ in taken if oo < o < cc) for o, _, _ in closing)
    carry = sum(1 for o, _, _ in closing if firm.day(o) != bday)
    over = sum(1 for *_, x in closing if x < -budget)
    losses = sum(1 for *_, x in closing if x < 0)
    tag = []
    if conc:
        tag.append("open_trades_not_counted")
    if carry:
        tag.append("carried_from_earlier_day")
    if over:
        tag.append("loss_beyond_1R")
    causes[" + ".join(tag) or "none_of_these"] += 1
    detail.append({"closing": len(closing), "losers": losses, "day_net": day_net, "max_open_at_entry": conc,
                   "carried": carry, "beyond_1R": over})

D = pd.DataFrame(detail)
print(f"\n{N} worlds, phase 1 only")
for k, v in results.items():
    print(f"{k:<14} " + ", ".join(f"{r} {v[r] / N:.3f}" for r in ("PASS", "DAILY_BREACH", "OVERALL_BREACH", "TIMEOUT")))
print(f"\ndaily breaches decoded: {len(D)}")
for k, v in causes.most_common():
    print(f"  {v / len(D):.3f}  {k}")
print("\nbreach day profile (medians, then shares):")
print(D.median().round(1).to_dict())
print({"share with >=1 trade open at a closing trade's entry": round((D.max_open_at_entry > 0).mean(), 3),
       "share with a trade carried from an earlier day": round((D.carried > 0).mean(), 3),
       "share with a loss beyond -1R": round((D.beyond_1R > 0).mean(), 3),
       "share where 3+ trades closed that day": round((D.closing >= 3).mean(), 3)})
print("closing trades on the breach day:", Counter(D.closing).most_common(6))
