"""Ideas #236-#255 scoring (scratch, read-only, training windows only). 2026-11-28. Usage: ideas236_score.py GROUP
GROUP tie    #236/#237/#238/#248  CRT and RANDOM under stop-first / target-first / coin-flip on tied bars
GROUP later  #240                 first signal (baseline) / later signal (lookahead, diagnostic only) / causal replace
GROUP stop   #241/#251            stop x {0.5,0.75,1,1.5,2}, fixed $ risk and fixed position size
GROUP curve  #242                 CRT gross shifted to edge e in {-0.05..+0.25}
Every run: 1,000 day-block worlds, seed 7, one trade at a time, payout_path (phase 1 -> phase 2 -> funded, $20 min).
Stage split (#246) and end states recorded on every run."""
import random, sys, pickle
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
import importlib.util
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import _rows, _trial, payout_path
from features.market_calendar import calendar_for_instrument
from research.state_entry.walk import swap_nights
from research.study import stack_search as ss
from research.study.stack_walk import cost_model
spec = importlib.util.spec_from_file_location("ss_script", "scripts/research/stack_search.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
firm, pay, lim = m._account(); cap, budget = lim["own_daily_cap_usd"], lim["stop_budget_usd"]
HERE = Path(__file__).parent; GROUP = sys.argv[1]; N = 1000
D = pd.read_parquet(HERE / "ideas236_pool.parquet"); MIN = {"M15": 15, "H1": 60}
OUT = HERE / f"ideas236_{GROUP}.csv"

def frame(d, y, c, x, usd=None):
    f = pd.DataFrame({"entry_ts": d.entry_ts.values, "exit_ts": pd.to_datetime(d[x].values), "y_net": d[y].values, "cost_r": d[c].values,
                      "T": d["T"].values, "g": d[y].values + d[c].values,
                      "w": d["w"].values, "direction": d["direction"].values, "entry": d["entry"].values, "risk": d["risk"].values, "i": np.arange(len(d))})
    f["usd"] = f.y_net * budget / (1 + f.cost_r) if usd is None else usd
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

def se_day(f, col):
    dm = f.groupby(f.entry_ts.dt.date)[col].sum(); return dm.std(ddof=1) * np.sqrt(len(dm)) / len(f)

def run(name, f, kept=False, stop_budget=None, **extra):
    k = f if kept else ss.one_at_a_time(f)
    tr = [(a.to_pydatetime(), b.to_pydatetime(), u) for a, b, u in zip(k.entry_ts, k.exit_ts, k.usd)]
    c = defaultdict(int); sb = stop_budget or budget
    for w in worlds(tr, N, 7):
        res, _ = _trial(firm, _rows(w), own_daily_cap_usd=cap, stop_budget_usd=sb)
        c["p1_" + res] += 1
        p = payout_path(firm, pay, w, own_daily_cap_usd=cap, stop_budget_usd=sb, data_end=max(b for _, b, _ in w))
        ph = [x["result"] for x in p["phases"]]
        c["P1"] += len(ph) > 0 and ph[0] == "PASS"; c["P2"] += len(ph) > 1 and ph[1] == "PASS"
        c["P2_tried"] += len(ph) > 1; c["funded"] += bool(p["reached_funded"])
        end = (p["funded"] or {}).get("end", "") if p["funded"] else ""
        c["breach_any"] += any("BREACH" in e for e in ph + [end])
        c["paid"] += any(x["status"] == "PAID" for x in ((p["funded"] or {}).get("payouts") or []))
    row = dict(group=GROUP, name=name, n=len(k), gross=k.g.mean(), gross_se=se_day(k, "g"), net=k.y_net.mean(), cost=k.cost_r.mean(),
               win=(k.y_net > 0).mean(), hold_h=((k.exit_ts - k.entry_ts).dt.total_seconds() / 3600).mean(),
               mean_usd=k.usd.mean(), **extra, **{a: b / N for a, b in c.items()})
    print({a: (round(b, 3) if isinstance(b, float) else b) for a, b in row.items()}, flush=True)
    return row

rows = []
C, R = D[D.set == "CRT"].reset_index(drop=True), D[D.set == "RANDOM"].reset_index(drop=True)
if GROUP == "tie":
    rng = np.random.default_rng(20261128)
    for name, P in (("CRT", C), ("RANDOM", R)):
        P = P.copy(); P["tie"] = (P.y_opt - P.y_prod).abs() > 1e-9
        P["sl_atr"] = P.risk / P.atr; P["hold_h"] = (pd.to_datetime(P.x_prod) - P.entry_ts).dt.total_seconds() / 3600
        flip = rng.random(len(P)) < 0.5
        for col in ("y", "c", "x", "g"):
            P[f"{col}_flip"] = np.where(P.tie & flip, P[f"{col}_opt"], P[f"{col}_prod"])
        # descriptives on the whole pool (before one-at-a-time) and the kept book
        k = ss.one_at_a_time(frame(P, "y_prod", "c_prod", "x_prod"))
        P["kept"] = np.isin(np.arange(len(P)), k.i.values)
        for lab, Q in (("pool", P), ("kept", P[P.kept])):
            print(f"{name} {lab}: n {len(Q)} tie share {Q.tie.mean():.3f}  stop/ATR median {Q.sl_atr.median():.2f}  hold_h {Q.hold_h.mean():.1f}  "
                  f"gross prod {Q.g_prod.mean():+.3f} opt {Q.g_opt.mean():+.3f} flip {Q.g_flip.mean():+.3f}  tie gross gap {(Q.g_opt - Q.g_prod).mean():+.3f}")
        Q = P[P.kept]; q = pd.qcut(Q.hold_h.rank(method="first"), 3, labels=["short", "mid", "long"])
        print(f"{name} kept tie share by hold third:", Q.groupby(q, observed=True).tie.mean().round(3).to_dict(),
              " hold_h cuts:", Q.groupby(q, observed=True).hold_h.max().round(1).to_dict())
        q2 = pd.qcut(Q.sl_atr.rank(method="first"), 3, labels=["tight", "mid", "wide"])
        print(f"{name} kept tie share by stop/ATR third:", Q.groupby(q2, observed=True).tie.mean().round(3).to_dict())
        for rule in ("prod", "opt", "flip"):
            rows.append(run(f"{name} {rule}", frame(P, f"y_{rule}", f"c_{rule}", f"x_{rule}"), set=name, rule=rule))
elif GROUP == "later":
    m15 = pickle.load(open(HERE / "ideas236_m15.pkl", "rb")); cost, cal = cost_model("XAUUSD"), calendar_for_instrument("XAUUSD")
    f = frame(C, "y_prod", "c_prod", "x_prod")
    rows.append(run("first signal (baseline)", f, rule="first"))
    # lookahead diagnostic: prefer the LATER of overlapping signals (greedy from the end)
    keep, nxt = [], None
    for i in range(len(f) - 1, -1, -1):
        if nxt is None or f.exit_ts[i] <= nxt:
            keep.append(i); nxt = f.entry_ts[i]
    rows.append(run("later signal (lookahead, not tradable)", f.iloc[sorted(keep)].reset_index(drop=True), kept=True, rule="later_lookahead"))
    # causal replace: a new signal while a trade is open closes it at market at the new entry's close, then enters
    out, cur, nrep, miss = [], None, 0, 0
    for r in f.itertuples(index=False):
        if cur is not None and r.entry_ts < cur["exit_ts"]:
            tc = r.entry_ts + timedelta(minutes=MIN[r.T]); px = m15[cur["w"]].get(tc - timedelta(minutes=15))
            if px is None or not np.isfinite(px):
                miss += 1; continue
            sg = 1.0 if cur["direction"] == "long" else -1.0
            cc = cost.cost_r(cur["entry"], cur["risk"], exit_kind="TP_HIT", direction=cur["direction"],
                             nights_held=swap_nights(cal, cost, cur["entry_ts"], tc))
            y = sg * (px - cur["entry"]) / cur["risk"] - cc
            cur.update(exit_ts=tc, y_net=y, cost_r=cc, g=y + cc, usd=y * budget / (1 + cc)); nrep += 1
            out.append(cur); cur = None
        if cur is None:
            cur = r._asdict()
        elif r.entry_ts >= cur["exit_ts"]:
            out.append(cur); cur = r._asdict()
    out.append(cur)
    g2 = pd.DataFrame(out); print(f"causal replace: trades {len(g2)}, replaced (closed early) {nrep}, no price {miss}")
    rows.append(run("causal replace (close open trade, take new)", g2, kept=True, rule="replace", replaced=nrep))
elif GROUP == "stop":
    for sc in (0.5, 0.75, 1.0, 1.5, 2.0):
        y, c, x = ("y_prod", "c_prod", "x_prod") if sc == 1.0 else (f"y_S{sc}", f"c_S{sc}", f"x_S{sc}")
        rows.append(run(f"stop x{sc} fixed $ risk", frame(C, y, c, x), scale=sc, mode="fixed_risk"))
        if sc != 1.0:
            usd = (C[y] * sc * budget / (1 + C.c_prod)).values
            f = frame(C, y, c, x, usd=usd)
            rows.append(run(f"stop x{sc} fixed size", f, stop_budget=budget * sc, scale=sc, mode="fixed_size"))
elif GROUP == "stopne":
    # #241 control: the same wider-stop books with gross edge removed (same trades, same costs)
    for sc in (1.5, 2.0):
        k = ss.one_at_a_time(frame(C, f"y_S{sc}", f"c_S{sc}", f"x_S{sc}")); g0 = k.g.mean()
        h = k.copy(); h["y_net"] = h.y_net - g0; h["g"] = h.g - g0; h["usd"] = h.y_net * budget / (1 + h.cost_r)
        rows.append(run(f"stop x{sc} fixed $ risk, zero edge", h, kept=True, scale=sc, mode="fixed_risk_NE"))
        for e in (0.052,):
            h = k.copy(); h["y_net"] = h.y_net - g0 + e; h["g"] = h.g - g0 + e; h["usd"] = h.y_net * budget / (1 + h.cost_r)
            rows.append(run(f"stop x{sc} fixed $ risk, gross set to +0.052", h, kept=True, scale=sc, mode="fixed_risk_E052"))
elif GROUP == "curve":
    f = frame(C, "y_prod", "c_prod", "x_prod"); k = ss.one_at_a_time(f); g0 = k.g.mean()
    for e in (-0.05, 0.0, 0.10, 0.15, 0.20, 0.25):
        h = k.copy(); h["y_net"] = h.y_net + (e - g0); h["g"] = h.g + (e - g0); h["usd"] = h.y_net * budget / (1 + h.cost_r)
        rows.append(run(f"CRT trades, gross edge {e:+.2f}", h, kept=True, edge=e))
pd.DataFrame(rows).to_csv(OUT, index=False)
