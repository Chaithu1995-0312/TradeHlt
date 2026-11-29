"""Ideas #196-#215 (scratch, read-only): batch scorer. Pre-registered 2026-11-27 before measuring.
Pool: ideas196_215_pool.parquet (CRT, 7 V4 train windows). Training windows only; holdout sealed.
Ledger fixed before the run (#208): per trade set, 1,000 day-block worlds (seed 7), account D:
  P1 / FUND / PAY1 / PAY2 / mean paid $ / breach anywhere / race / near misses; plus mean net R with a
  day-cluster se. Gate cells are judged on mean net R gain vs a random keep-share null (2,000 draws),
  Bonferroni over the family; payout is reported next to R, never alone (#215).
Tests:
  #197 race       days to the first PAID payout vs days to the first breach; who comes first.
  #199 overlap    all deduped trades (overlap allowed) vs one at a time, CRT and no-edge shift.
  #207 remainder  terminal-state census; do payouts ever come from worlds that did not pass?
  #210 near       near-pass (phase-1 peak >= $384 = 80% of target, not passed); near-breach (passed
                  with a day <= -$240 = 80% of daily limit); near-payout (a CARRIED cycle, share < $20).
  #212 entropy    runs test of win/loss and lag-1 autocorrelation of net R in time order, vs 2,000 shuffles.
  #213 rest       K1 stop for the day after a loss; K2 wait 4 h after any exit; K3 stop after 2 losses in a day.
  #214 hour       UTC session of the phase-1 passing trade vs the phase-1 breaching trade; mean R by session.
  Gates (family of 6, Bonferroni x6):
  #202 story      bar s-2 range >= 1.5x median, bar s-1 rejection wick >= 0.4, bar s close_pos >= 2/3.
  #209 sentence   same three conditions on the signal bar itself.
  #204 fear-off   skip when range_ratio >= 2 or volume_ratio >= 2 or spread_ratio >= 2 (spread M15 only).
  #205 no-chase   skip when move24 >= 6 median ranges in the trade's side and body_shrink < 0.6.
  #203 permission keep only trades that are neither #204-fear nor #205-exhausted.
  #206 wait       enter one candle later (paired vs R0 on the same trades; skipped trades drop out).
NE-SHIFT = the same trades with the set's mean gross R removed (zero edge, same shape and costs)."""
import random, sys, importlib.util
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from core.firm_rules import _rows, _trial, _funded
from research.study import stack_search as ss
spec = importlib.util.spec_from_file_location("ss_script", "scripts/research/stack_search.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
firm, pay, lim = m._account(); cap, budget = lim["own_daily_cap_usd"], lim["stop_budget_usd"]
HERE = Path(__file__); N = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
D = pd.read_parquet(HERE.with_name("ideas196_215_pool.parquet")).sort_values("entry_ts").reset_index(drop=True)
rng = np.random.default_rng(20261127)
def oat(P): return ss.one_at_a_time(P.sort_values("entry_ts").reset_index(drop=True))
def se_mean(f, col="y_net"):
    dm = f.groupby(f.entry_ts.dt.date)[col].sum(); return dm.std(ddof=1) * np.sqrt(len(dm)) / len(f)
def noedge(f): g = f.y_net + f.cost_r; return f.assign(y_net=f.y_net - g.mean())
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
def session(h): return "Asia 00-07" if h < 7 else "London 07-12" if h < 12 else "NY 12-17" if h < 17 else "Late 17-24"
def path(w):
    rows = _rows(w); start = rows[0][0]; i = 0; rec = {}
    for k, (target, days) in enumerate(zip(pay.phase_targets_usd, pay.phase_min_trading_days), start=1):
        stage = replace(firm, profit_target_usd=float(target), min_trading_days=int(days))
        res, taken = _trial(stage, rows[i:], own_daily_cap_usd=cap, stop_budget_usd=budget)
        if k == 1:
            cum = np.cumsum([x for *_, x in taken]) if taken else np.array([0.0])
            dn = defaultdict(float)
            for _, c, x in taken: dn[firm.day(c)] += x
            rec.update(p1=res, peak=cum.max(), worst_day=min(dn.values()) if dn else 0.0,
                       last_hour=taken[-1][1].hour if taken else None)
        if res != "PASS":
            rec["end"] = f"P{k}_{res}"
            if "BREACH" in res: rec["breach_days"] = (taken[-1][1] - start).total_seconds() / 86400
            return rec
        passed = taken[-1][1]
        while i < len(rows) and rows[i][0] < passed: i += 1
    f = _funded(firm, pay, rows[i:], own_daily_cap_usd=cap, stop_budget_usd=budget, data_end=max(b for _, b, _ in w))
    cyc = f["payouts"]; paid = [c for c in cyc if c["status"] == "PAID"]
    rec.update(end="FUNDED_PAID" if paid else f"FUNDED_{f['end']}", npaid=len(paid), usd=sum(c["paid_usd"] for c in paid),
               carried=any(c["status"] == "CARRIED" for c in cyc), fbreach="BREACH" in f["end"])
    if paid: rec["pay_days"] = (pd.Timestamp(paid[0]["cycle_end"]).to_pydatetime() - start).total_seconds() / 86400
    if not paid and "BREACH" in f["end"]: rec["breach_days"] = np.nan  # funded breach, time not returned
    return rec
ROWS = []
def ladder(name, f, keep_paths=False):
    P = [path(w) for w in worlds(f, N, 7)]
    end = Counter(p["end"] for p in P)
    pdays = [p["pay_days"] for p in P if "pay_days" in p]; bdays = [p["breach_days"] for p in P if np.isfinite(p.get("breach_days", np.nan))]
    row = dict(set=name, n=len(f), meanR=f.y_net.mean(), se=se_mean(f),
               P1=np.mean([p["p1"] == "PASS" for p in P]), FUND=np.mean([p["end"].startswith("FUNDED") for p in P]),
               PAY1=np.mean([p.get("npaid", 0) >= 1 for p in P]), PAY2=np.mean([p.get("npaid", 0) >= 2 for p in P]),
               usd=np.mean([p.get("usd", 0.0) for p in P]),
               breach_before_pay=np.mean(["BREACH" in p["end"] for p in P]),
               pay_days_med=np.median(pdays) if pdays else np.nan, breach_days_med=np.median(bdays) if bdays else np.nan,
               near_pass=np.mean([p["p1"] != "PASS" and p["peak"] >= 0.8 * firm.profit_target_usd for p in P]),
               near_breach=np.mean([p["p1"] == "PASS" and p["worst_day"] <= -0.8 * firm.daily_loss_limit_usd for p in P]),
               near_pay=np.mean([p.get("carried", False) and p.get("npaid", 0) == 0 for p in P]))
    row.update({f"end:{k}": v / N for k, v in sorted(end.items())})
    ROWS.append(row); print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)
    return (row, P) if keep_paths else row

C = oat(D)
print(f"pool {len(D)} trades, one-at-a-time {len(C)}; mean net {C.y_net.mean():+.4f} +/- {se_mean(C):.4f}")
# ---- base ladders, #197 race, #207, #210, #214
base, BP = ladder("CRT one-at-a-time", C, keep_paths=True)
ladder("NE-SHIFT one-at-a-time", noedge(C))
# ---- #199 overlap allowed
Dall = D[["entry_ts", "exit_ts", "y_net", "cost_r"]]
ladder("#199 CRT overlap allowed", Dall); ladder("#199 NE-SHIFT overlap allowed", noedge(Dall))
# ---- #214 hour of the deciding phase-1 trade + mean R by session
hp = Counter(session(p["last_hour"]) for p in BP if p["p1"] == "PASS"); hb = Counter(session(p["last_hour"]) for p in BP if "BREACH" in p["p1"])
print("#214 phase-1 deciding trade by UTC session  PASS:", dict(hp), " BREACH:", dict(hb))
for sname, g in C.groupby(C.entry_ts.dt.hour.map(session)):
    print(f"#214 entry session {sname:12s} n {len(g):4d} mean net {g.y_net.mean():+.3f} +/- {se_mean(g):.3f}")
# ---- #212 path order
def runs_z(x):
    b = (x > 0).astype(int); n1, n0 = b.sum(), len(b) - b.sum(); r = 1 + (np.diff(b) != 0).sum()
    mu = 2 * n1 * n0 / len(b) + 1; var = (mu - 1) * (mu - 2) / (len(b) - 1); return (r - mu) / np.sqrt(var)
def ac1(x): return np.corrcoef(x[:-1], x[1:])[0, 1]
y = C.y_net.to_numpy(); oz, oa = runs_z(y), ac1(y)
sh = np.array([(runs_z(p), ac1(p)) for p in (rng.permutation(y) for _ in range(2000))])
print(f"#212 runs z {oz:+.2f} (shuffle p two-sided {np.mean(np.abs(sh[:, 0]) >= abs(oz)):.3f}); lag-1 autocorr {oa:+.3f} (p {np.mean(np.abs(sh[:, 1]) >= abs(oa)):.3f})")
# ---- #213 rest rules on the one-at-a-time sequence
def rest(f, rule):
    keep, stop_day, wait_until, losses = [], None, None, defaultdict(int)
    for r in f.itertuples():
        d = firm.day(r.entry_ts.to_pydatetime())
        if stop_day == d or (wait_until is not None and r.entry_ts < wait_until):
            continue
        keep.append(r.Index)
        if rule == "K1" and r.y_net < 0: stop_day = d
        if rule == "K2": wait_until = r.exit_ts + pd.Timedelta(hours=4)
        if rule == "K3" and r.y_net < 0:
            losses[d] += 1
            if losses[d] >= 2: stop_day = d
    return f.loc[keep]
def null_gain(f, share, draws=2000):
    base_m = f.y_net.mean(); return np.array([f[rng.random(len(f)) < share].y_net.mean() - base_m for _ in range(draws)])
gates = []
for rule, desc in (("K1", "stop for the day after a loss"), ("K2", "wait 4 h after any exit"), ("K3", "stop after 2 losses in a day")):
    k = rest(C, rule); r = ladder(f"#213 {rule} {desc}", k); ladder(f"#213 {rule} on NE-SHIFT", rest(noedge(C), rule))
    nul = null_gain(C, len(k) / len(C)); gain = k.y_net.mean() - C.y_net.mean()
    print(f"#213 {rule} keep {len(k) / len(C):.2f} gain {gain:+.3f} p(null) {np.mean(nul >= gain):.3f} (x3 Bonferroni)", flush=True)
# ---- gates family of 6
side_ok = lambda f: f
G = {
    "#202 story (3 bars)": (D.rng2 >= 1.5) & (D.wick1 >= 0.4) & (D.close_pos >= 2 / 3),
    "#209 sentence (signal bar)": (D.rng_ratio >= 1.5) & (D.wick_against >= 0.4) & (D.close_pos >= 2 / 3),
    "#204 fear-off": ~((D.rng_ratio >= 2) | (D.vol_ratio >= 2) | (D.spr_ratio >= 2)),
    "#205 no-chase": ~((D.move24 >= 6) & (D.body_shrink < 0.6)),
}
G["#203 permission"] = G["#204 fear-off"] & G["#205 no-chase"]
fam = []
for name, mask in G.items():
    sub = oat(D[mask.fillna(False)]); keep = mask.fillna(False).mean()
    if len(sub) < 10:
        print(f"{name}: only {len(sub)} trades one at a time, not scored"); fam.append((name, keep, len(sub), np.nan, np.nan)); continue
    r = ladder(name, sub)
    nul = np.array([oat(D[rng.random(len(D)) < keep]).y_net.mean() for _ in range(500)]) - C.y_net.mean()
    gain = sub.y_net.mean() - C.y_net.mean(); fam.append((name, keep, len(sub), gain, np.mean(nul >= gain)))
# #206 paired
W = D.dropna(subset=["W_y"]); Wf = W.assign(entry_ts=W.W_entry_ts, exit_ts=W.W_x, y_net=W.W_y, cost_r=W.W_c, base=W.y_net)
Wo = oat(Wf); gainW = (Wo.y_net - Wo.base); seW = se_mean(Wo.assign(g=gainW), "g")
print(f"#206 wait: skipped {len(D) - len(W)} of {len(D)} ({D.W_skip.value_counts().to_dict()}); skipped trades' R0 mean {D[D.W_y.isna()].y_net.mean():+.3f}")
print(f"#206 one-at-a-time {len(Wo)} paired gain {gainW.mean():+.3f} +/- {seW:.3f}")
ladder("#206 wait one candle", Wo[["entry_ts", "exit_ts", "y_net", "cost_r"]])
fam.append(("#206 wait one candle (paired z)", len(W) / len(D), len(Wo), gainW.mean(), float(0.5 * (1 - __import__("math").erf((gainW.mean() / seW) / 2 ** 0.5))) if seW > 0 else np.nan))  # one-sided p (gain > 0)
print("\nGATE FAMILY (6 cells, Bonferroni x6 -> pass needs p <= 0.0083):")
for name, keep, n, gain, p in fam:
    print(f"  {name:34s} keep {keep:.2f} n1aat {n:4d} gain {gain:+.3f} p {p:.3f}")
pd.DataFrame(ROWS).to_csv(HERE.with_suffix(".csv"), index=False)
