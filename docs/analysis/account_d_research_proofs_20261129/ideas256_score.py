"""Ideas #256-#275 scoring of ideas256_pool.parquet (scratch, read-only, training windows only). 2026-11-28.
  #273  next-bar fill: CRT and RANDOM books, kept vs skipped gap under both fills, payout
  #272  CRT vs its 3 nearest every-bar entries (entry-bar features known at the signal close), stored fixed-ATR stop and
        re-walked with CRT's own stop in ATR units (stop-matched twin); paired difference with day-clustered error; payout of
        the twin book on CRT's own timing (CRT exit times used for the twin, an approximation)."""
import random, sys
from collections import defaultdict
from datetime import timedelta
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
D = pd.read_parquet(HERE / "ideas256_pool.parquet")


def frame(d, y, c, x):
    d = d[np.isfinite(d[y])]
    f = pd.DataFrame({"entry_ts": d.entry_ts.values, "exit_ts": pd.to_datetime(d[x].values), "y_net": d[y].values,
                      "cost_r": d[c].values, "T": d["T"].values, "g": d[y].values + d[c].values, "i": d.index.values})
    f["usd"] = f.y_net * budget / (1 + f.cost_r)
    return f.sort_values("entry_ts").reset_index(drop=True)


def se_day(k, col="g"):
    dm = k.groupby(k.entry_ts.dt.date)[col].sum(); return dm.std(ddof=1) * np.sqrt(len(dm)) / len(k)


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
    row = dict(name=name, n=len(k), gross=k.g.mean(), gross_se=se_day(k), net=k.y_net.mean(), cost=k.cost_r.mean(),
               **{a: b / N for a, b in c.items()})
    print({a: (round(b, 3) if isinstance(b, float) else b) for a, b in row.items()}, flush=True); return row


rows = []
for s in ("CRT", "RANDOM"):
    P = D[D.set == s]
    print(f"{s}: next-bar fill unusable (open beyond stop) {P.y_nb.isna().sum()} of {len(P)}; "
          f"pool gross close-fill {(P.y_prod + P.c_prod).mean():+.3f} next-bar {(P.y_nb + P.c_nb).mean():+.3f}; "
          f"cost {P.c_prod.mean():.3f} -> {P.c_nb.mean():.3f}")
    kp = ss.one_at_a_time(frame(P, "y_prod", "c_prod", "x_prod")); kept = P.index.isin(kp.i)
    for lab, y, c in (("close fill", "y_prod", "c_prod"), ("next-bar fill", "y_nb", "c_nb")):
        g = P[y] + P[c]
        for T in ("ALL", "M15", "H1"):
            sel = np.ones(len(P), bool) if T == "ALL" else (P["T"] == T).values
            a, b = g[kept & sel], g[~kept & sel]
            print(f"  #273 {s} {lab} {T}: kept {a.mean():+.3f} (n {a.notna().sum()}) skipped {b.mean():+.3f} (n {b.notna().sum()}) gap {b.mean() - a.mean():+.3f}")
    rows.append(run(f"{s} close fill (baseline)", kp))
    rows.append(run(f"{s} next-bar fill", ss.one_at_a_time(frame(P, "y_nb", "c_nb", "x_nb"))))
# #272
C = D[(D.set == "CRT") & D.m_stopmatch.notna()].copy(); C["g"] = C.y_prod + C.c_prod
print(f"#272 matched CRT trades {len(C)} of {(D.set == 'CRT').sum()}; median feature distance {C.m_dist.median():.2f}")
kp = ss.one_at_a_time(frame(D[D.set == "CRT"], "y_prod", "c_prod", "x_prod")); C["kept"] = C.index.isin(kp.i)
for lab, Q in (("pool", C), ("kept", C[C.kept])):
    for col in ("m_stored_g", "m_stopmatch_g"):
        dif = Q.g - Q[col]; dd = pd.DataFrame({"entry_ts": Q.entry_ts, "d": dif})
        print(f"  #272 {lab}: CRT gross {Q.g.mean():+.3f} vs twin {col} {Q[col].mean():+.3f}  diff {dif.mean():+.3f} +- {se_day(dd, 'd'):.3f}")
    for dr in ("long", "short"):
        q = Q[Q.direction == dr]; dif = q.g - q.m_stopmatch_g; dd = pd.DataFrame({"entry_ts": q.entry_ts, "d": dif})
        print(f"     {lab} {dr}: CRT {q.g.mean():+.3f} stop-matched twin {q.m_stopmatch_g.mean():+.3f} diff {dif.mean():+.3f} +- {se_day(dd, 'd'):.3f}")
# twin book on CRT timing: net = twin gross - CRT's cost on the same trade (cost on matched stop distance is close)
T2 = D[D.set == "CRT"].copy(); T2["y_tw"] = np.where(T2.m_stopmatch.notna(), T2.m_stopmatch, np.nan)
T2["c_tw"] = T2.m_stopmatch_g - T2.m_stopmatch
rows.append(run("stop-matched twin book (CRT timing)", ss.one_at_a_time(frame(T2, "y_tw", "c_tw", "x_prod"))))
pd.DataFrame(rows).to_csv(HERE / "ideas256_score.csv", index=False)
