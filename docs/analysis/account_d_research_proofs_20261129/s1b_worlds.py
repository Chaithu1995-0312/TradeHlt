"""PEP-20261127 S1b (scratch, read-only): Monte Carlo possible worlds for account D survival.

Trade lists, as stack_search builds them for payout: (entry_ts, exit_ts, y_net x stop budget USD).
  CRT      the V4 Track A CRT pool (M15 + H1, both directions, deduped), 7 train windows
  RANDOM   matched control: for each CRT trade, one random every-bar trade of the same timeframe,
           direction and UTC date (from the frames' every_bar_* tables)
Each world block-shuffles whole firm days (trades that open on one day stay together), re-dates each block
to the slot date it lands on (calendar-day shift of open and close), then runs core.firm_rules.payout_path:
phase 1 -> phase 2 -> funded, daily + overall breach, own daily cap. Usage: s1b_worlds.py [worlds] (2000)."""
import importlib.util
import json
import random
import sys
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from core.firm_rules import _rows, _trial, payout_goal, payout_path

spec = importlib.util.spec_from_file_location("ss_script", "scripts/research/stack_search.py")
ss_script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss_script)
firm, pay, lim = ss_script._account()
cap, budget = lim["own_daily_cap_usd"], lim["stop_budget_usd"]
print("firm", firm.program, "target", firm.profit_target_usd, "daily", firm.daily_loss_limit_usd, "max",
      firm.max_loss_usd, "own cap", cap, "stop budget", budget, "phases", pay.phase_targets_usd,
      "min withdrawal", pay.min_withdrawal_usd)

NWORLDS = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
rnd = random.Random(20261127)
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
assert len(FR) == 7


def ts(s):
    t = pd.to_datetime(s)
    return t.dt.tz_localize(None) if t.dt.tz is not None else t


crt, rnd_ctl, miss = [], [], 0
for d in FR:
    for T in ("M15", "H1"):
        c = pd.read_parquet(d / f"crt_{T}.parquet")
        eb = pd.read_parquet(d / f"every_bar_{T}.parquet")
        c["entry_ts"], c["exit_ts"] = ts(c["entry_ts"]), ts(c["exit_ts"])
        eb["entry_ts"], eb["exit_ts"] = ts(eb["entry_ts"]), ts(eb["exit_ts"])
        c = c.drop_duplicates(["entry_ts", "direction"])
        pool = defaultdict(list)
        for row in eb.itertuples():
            pool[(row.entry_ts.date(), row.direction)].append(row)
        for row in c.itertuples():
            crt.append((row.entry_ts.to_pydatetime(), row.exit_ts.to_pydatetime(), float(row.y_net) * budget))
            cand = pool.get((row.entry_ts.date(), row.direction))
            if not cand:
                miss += 1
                continue
            e = rnd.choice(cand)
            rnd_ctl.append((e.entry_ts.to_pydatetime(), e.exit_ts.to_pydatetime(), float(e.y_net) * budget))
crt.sort()
rnd_ctl.sort()
print(f"CRT trades {len(crt)} (net ${sum(x for _, _, x in crt):.0f}); matched random {len(rnd_ctl)} "
      f"(net ${sum(x for _, _, x in rnd_ctl):.0f}); unmatched {miss}")


def summarize(p):
    ph = p["phases"]
    r1 = ph[0]["result"] if ph else "NO_TRADES"
    r2 = ph[1]["result"] if len(ph) > 1 else None
    f = p["funded"] or {}
    paid = [c for c in (f.get("payouts") or []) if c["status"] == "PAID"]
    ends = [x["result"] for x in ph] + ([f.get("end")] if p["funded"] else [])
    breach = next((e for e in ends if e in ("DAILY_BREACH", "OVERALL_BREACH")), None)
    return {"phase1": r1, "phase2": r2, "funded": p["reached_funded"], "paid": bool(paid),
            "paid_usd": sum(c["paid_usd"] for c in paid), "breach": breach}


def world(trades, shuffle):
    by_day = defaultdict(list)
    for t in trades:
        by_day[firm.day(t[0])].append(t)
    days = sorted(by_day)
    order = days[:] if not shuffle else rnd.sample(days, len(days))
    out = []
    for slot, src in zip(days, order):
        shift = timedelta(days=(slot - src).days)
        out += [(o + shift, c + shift, x) for o, c, x in by_day[src]]
    out.sort()
    return out


def run(name, trades):
    real = world(trades, False)
    end = max(c for _, c, _ in real)
    def one(w):
        s = summarize(payout_path(firm, pay, w, own_daily_cap_usd=cap, stop_budget_usd=budget,
                                  data_end=max(c for _, c, _ in w)))
        _, taken = _trial(firm, _rows(w), own_daily_cap_usd=cap, stop_budget_usd=budget)
        s["phase1_net"] = sum(x for _, _, x in taken)
        s["phase1_trades"] = len(taken)
        return s
    res = [one(real)]
    for _ in range(NWORLDS):
        res.append(one(world(trades, True)))
    R = pd.DataFrame(res[1:])
    n = len(R)
    print(f"\n=== {name}: real order -> {res[0]} ===")
    print(f"{n} worlds | phase 1: " + ", ".join(f"{k} {v / n:.3f}" for k, v in Counter(R.phase1).items()))
    p1 = R[R.phase1 == "PASS"]
    print(f"phase 2 (of phase-1 passes {len(p1)}): " + ", ".join(f"{k} {v / max(len(p1), 1):.3f}" for k, v in Counter(p1.phase2).items()))
    print(f"reached funded {R.funded.mean():.3f} | any $20+ payout {R.paid.mean():.3f} | "
          f"breach anywhere {R.breach.notna().mean():.3f} (daily {(R.breach == 'DAILY_BREACH').mean():.3f}, "
          f"overall {(R.breach == 'OVERALL_BREACH').mean():.3f}) | mean paid ${R.paid_usd.mean():.0f}, "
          f"median ${R.paid_usd.median():.0f}")
    to = R[R.phase1 == "TIMEOUT"]
    print(f"phase-1 TIMEOUT worlds {len(to)}: median phase-1 net ${to.phase1_net.median():.0f}, "
          f"share ending below -$400 (stuck near the floor) {(to.phase1_net < -400).mean():.3f}, "
          f"median trades taken {to.phase1_trades.median():.0f}")
    se = np.sqrt(R.phase1.eq('PASS').mean() * (1 - R.phase1.eq('PASS').mean()) / n)
    print(f"P(phase-1 target before breach) {R.phase1.eq('PASS').mean():.3f} +/- {se:.3f} (Monte Carlo error)")
    g = payout_goal(firm, pay, real, own_daily_cap_usd=cap, stop_budget_usd=budget, data_end=end)
    print(f"real-order payout_goal: paths {g['paths']}, paid share {g['min_payout_path_share']}, "
          f"breach share {g['breach_path_share']}, phase-1 passes {g['phase_1_pass_paths']}")
    return R


A = run("CRT", crt)
B = run("RANDOM matched", rnd_ctl)
Path(__file__).with_name("s1b_worlds.json").write_text(json.dumps(
    {"worlds": NWORLDS, "crt": A.to_dict("list"), "random": B.to_dict("list")}, default=str), encoding="utf-8")
