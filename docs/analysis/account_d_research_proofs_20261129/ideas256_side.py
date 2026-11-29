"""Ideas #256-#275 side checks on the ideas236 pool (scratch, read-only, training windows only). 2026-11-28.
  #263  kept vs skipped gross within stop/ATR thirds (does stop width alone explain the gap?)
  #264  stop / target / timeout shares per stop scale (kept book)
  #268  holdout size: expected trades in 2026-08-21..2026-11-20 from the training rate (calendar only, no holdout data read)
  #271  time-to-target arithmetic for phase 1 (+$480) from the kept book's $ mean / sd / trades per day
  #270  thin the book: random half of the kept trades (5 draws) -> payout
  #275  take every signal (overlap allowed) vs one at a time -> payout
Payout runs: 1,000 day-block worlds, seed 7, payout_path as in ideas236_score.py."""
import random, sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
import importlib.util
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import _rows, _trial, payout_path
from research.study import stack_search as ss
spec = importlib.util.spec_from_file_location("ss_script", "scripts/research/stack_search.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
firm, pay, lim = m._account(); cap, budget = lim["own_daily_cap_usd"], lim["stop_budget_usd"]
HERE = Path(__file__).parent; N = 1000
D = pd.read_parquet(HERE / "ideas236_pool.parquet"); C = D[D.set == "CRT"].reset_index(drop=True)


def frame(d, y="y_prod", c="c_prod", x="x_prod"):
    f = pd.DataFrame({"entry_ts": d.entry_ts.values, "exit_ts": pd.to_datetime(d[x].values), "y_net": d[y].values,
                      "cost_r": d[c].values, "T": d["T"].values, "g": d[y].values + d[c].values,
                      "sl_atr": (d.risk / d.atr).values, "i": np.arange(len(d))})
    f["usd"] = f.y_net * budget / (1 + f.cost_r)
    return f.sort_values("entry_ts").reset_index(drop=True)


def worlds(tr, n, seed):
    r = random.Random(seed); by = defaultdict(list)
    for t in tr: by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); o = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); o += [(a + sh, b + sh, u) for a, b, u in by[src]]
        yield sorted(o)


def run(name, k):
    tr = [(a.to_pydatetime(), b.to_pydatetime(), u) for a, b, u in zip(k.entry_ts, k.exit_ts, k.usd)]
    c = defaultdict(int)
    for w in worlds(tr, N, 7):
        res, _ = _trial(firm, _rows(w), own_daily_cap_usd=cap, stop_budget_usd=budget); c["p1_" + res] += 1
        p = payout_path(firm, pay, w, own_daily_cap_usd=cap, stop_budget_usd=budget, data_end=max(b for _, b, _ in w))
        ph = [x["result"] for x in p["phases"]]; end = (p["funded"] or {}).get("end", "") if p["funded"] else ""
        c["P1"] += len(ph) > 0 and ph[0] == "PASS"; c["funded"] += bool(p["reached_funded"])
        c["breach_any"] += any("BREACH" in e for e in ph + [end])
        c["paid"] += any(x["status"] == "PAID" for x in ((p["funded"] or {}).get("payouts") or []))
    row = dict(name=name, n=len(k), gross=k.g.mean(), **{a: b / N for a, b in c.items()})
    print({a: (round(b, 3) if isinstance(b, float) else b) for a, b in row.items()}, flush=True); return row


f = frame(C); k = ss.one_at_a_time(f); kept = np.isin(f.i, k.i); f["kept"] = kept
# #263
f["third"] = pd.qcut(f.sl_atr.rank(method="first"), 3, labels=["tight", "mid", "wide"])
t = f.groupby(["third", "kept"], observed=True).agg(n=("g", "size"), gross=("g", "mean"), sl_atr=("sl_atr", "median")).round(3)
print("#263 gross by stop third x kept\n", t)
# #264
for sc in ("prod", "S0.5", "S0.75", "S1.5", "S2.0"):
    y, c, x = ("y_prod", "c_prod", "x_prod") if sc == "prod" else (f"y_{sc}", f"c_{sc}", f"x_{sc}")
    kk = ss.one_at_a_time(frame(C, y, c, x)); g = kk.g
    print(f"#264 stop {sc}: n {len(kk)} stop {np.mean(g <= -0.95):.3f} target {np.mean(g >= 1.95):.3f} "
          f"timeout {np.mean((g > -0.95) & (g < 1.95)):.3f} timeout mean gross {g[(g > -0.95) & (g < 1.95)].mean():+.3f}")
# #268
days = pd.bdate_range(k.entry_ts.min().normalize(), k.entry_ts.max().normalize()); rate = len(k) / len(days)
hold = pd.bdate_range("2026-08-21", "2026-11-20"); nh = rate * len(hold)
dm = k.groupby(k.entry_ts.dt.date).g.sum(); se_tr = dm.std(ddof=1) * np.sqrt(len(dm)) / len(k)
se_h = se_tr * np.sqrt(len(k) / nh)
print(f"#268 training weekdays {len(days)} kept {len(k)} rate {rate:.3f}/weekday; holdout weekdays {len(hold)} expected trades {nh:.0f}; "
      f"se train {se_tr:.3f} -> holdout {se_h:.3f}; MDE 80% power 2-sided {2.8 * se_h:.3f}R, 1-sided {2.49 * se_h:.3f}R; "
      f"power for +0.052: z={0.052 / se_h:.2f}")
# #271
mu, sd = k.usd.mean(), k.usd.std(); n_all = len(k)
print(f"#271 $/trade mean {mu:+.2f} sd {sd:.1f}; trades {n_all} over {len(days)} weekdays; whole-span drift {mu * n_all:+.0f}$ "
      f"spread {sd * np.sqrt(n_all):.0f}$; trades for 1 sd = $480: {(480 / sd) ** 2:.0f}; at zero drift with a -$600 floor")
rows = [run("CRT kept (baseline)", k)]
# #270
rng = np.random.default_rng(20261128)
for j in range(5):
    h = k.iloc[np.sort(rng.choice(len(k), len(k) // 2, replace=False))].reset_index(drop=True)
    rows.append(run(f"half of kept trades draw {j}", h))
# #275
rows.append(run("every signal, overlap allowed", f))
pd.DataFrame(rows).to_csv(HERE / "ideas256_side.csv", index=False)
