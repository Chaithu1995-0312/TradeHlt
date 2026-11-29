"""CH-stack-payout-cost-inside-stop-20261127 effect (scratch). Same 2,000 day-block worlds as breach_decode,
one trade at a time (production / stack_search), phase 1 + full payout path, OLD (y_net x $90) vs NEW
(stack_search.payout_trades: cost inside the $90). CRT pool and matched random control."""
import importlib.util, random, sys
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import _rows, _trial, payout_path
from research.study import stack_search as ss
spec = importlib.util.spec_from_file_location("ss_script", "scripts/research/stack_search.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
firm, pay, lim = m._account(); cap, budget = lim["own_daily_cap_usd"], lim["stop_budget_usd"]
FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
def ts(s):
    t = pd.to_datetime(s); return t.dt.tz_localize(None) if t.dt.tz is not None else t
rnd = random.Random(20261127)
crt, ctl = [], []
for d in FR:
    for T in ("M15", "H1"):
        c = pd.read_parquet(d / f"crt_{T}.parquet").drop_duplicates(["entry_ts", "direction"])
        eb = pd.read_parquet(d / f"every_bar_{T}.parquet")
        for f in (c, eb):
            f["entry_ts"], f["exit_ts"] = ts(f["entry_ts"]), ts(f["exit_ts"])
        pool = defaultdict(list)
        for r in eb.itertuples():
            pool[(r.entry_ts.date(), r.direction)].append(r)
        crt.append(c[["entry_ts", "exit_ts", "y_net", "cost_r"]])
        pick = [rnd.choice(pool[(r.entry_ts.date(), r.direction)]) for r in c.itertuples() if pool.get((r.entry_ts.date(), r.direction))]
        ctl.append(pd.DataFrame([{"entry_ts": e.entry_ts, "exit_ts": e.exit_ts, "y_net": e.y_net, "cost_r": e.cost_r} for e in pick]))
def lists(frames):
    f = ss.one_at_a_time(pd.concat(frames).sort_values("entry_ts").reset_index(drop=True))
    old = [(o.to_pydatetime(), c.to_pydatetime(), y * budget) for o, c, y in zip(f.entry_ts, f.exit_ts, f.y_net)]
    new = [(o.to_pydatetime(), c.to_pydatetime(), u) for o, c, u in ss.payout_trades(f, budget)]
    return f, old, new
def worlds(trades, n, seed):
    r = random.Random(seed); by = defaultdict(list)
    for t in trades: by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); out = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); out += [(o + sh, c + sh, x) for o, c, x in by[src]]
        yield sorted(out)
N = 2000
for name, fr in (("CRT", crt), ("RANDOM matched", ctl)):
    f, old, new = lists(fr)
    loss_o = np.array([x for *_, x in old if x < 0]); loss_n = np.array([x for *_, x in new if x < 0])
    print(f"\n=== {name}: one-at-a-time trades {len(f)}, mean cost_r {f.cost_r.mean():.3f}; net OLD ${sum(x for *_, x in old):.0f} NEW ${sum(x for *_, x in new):.0f}; "
          f"mean loss OLD ${loss_o.mean():.1f} NEW ${loss_n.mean():.1f}; losses beyond -$90 OLD {(loss_o < -budget - 1e-9).mean():.1%} NEW {(loss_n < -budget - 1e-9).mean():.1%}")
    for lab, tr in (("OLD", old), ("NEW", new)):
        p1, fund, paid = Counter(), 0, 0
        for w in worlds(tr, N, 7):
            p1[_trial(firm, _rows(w), own_daily_cap_usd=cap, stop_budget_usd=budget)[0]] += 1
            p = payout_path(firm, pay, w, own_daily_cap_usd=cap, stop_budget_usd=budget, data_end=max(c for _, c, _ in w))
            fund += bool(p["reached_funded"])
            paid += any(c["status"] == "PAID" for c in ((p["funded"] or {}).get("payouts") or []))
        print(f"  {lab}: phase 1 " + ", ".join(f"{k} {p1[k] / N:.3f}" for k in ("PASS", "DAILY_BREACH", "OVERALL_BREACH", "TIMEOUT"))
              + f" | funded {fund / N:.3f} | any $20 payout {paid / N:.3f}")
