"""One-shot test of live-scan leads L1 (Asia-range first break) and L2 (PDL sweep-reclaim long).
Pre-registered in assistant_project.md 2026-11-29 before this file ran. Read-only."""
import os, sys
os.chdir(r"D:\Tradelatest"); sys.path.insert(0, "src")
import numpy as np, pandas as pd
from data_ingestion import corpus_store

CORPUS = "data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv"
c = corpus_store.load(CORPUS, "XAUUSD", "M15", sequence_check=False)
assert c.sha256.startswith("af115c90"), c.sha256
f = c.frame().copy()
f["ts"] = pd.to_datetime(f["timestamp"], utc=True)
f = f[(f.ts >= "2023-07-20") & (f.ts < "2023-11-01")].sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
assert "spread" in f.columns
ny = f.ts.dt.tz_convert("America/New_York")
f["day"] = (ny + pd.Timedelta(hours=7)).dt.date          # market day starts 17:00 New York
f["h"] = f.ts.dt.hour
f["cost"] = f.spread.astype(float) * 0.01
START, END = pd.Timestamp("2023-08-01", tz="UTC"), pd.Timestamp("2023-11-01", tz="UTC")
rng = np.random.default_rng(20261129)

days = []
prev_low = prev_high = None
for day, g in f.groupby("day", sort=True):
    g = g.reset_index(drop=True)
    sess = g[(g.h >= 7) & (g.h < 17)]
    asia = g[g.ts < sess.ts.iloc[0]] if len(sess) else g.iloc[:0]
    rec = {"day": day, "pdl": prev_low, "pdh": prev_high}
    prev_low, prev_high = g.low.min(), g.high.max()
    if len(asia) < 8 or len(sess) < 20:
        continue
    if sess.ts.iloc[0] < START or sess.ts.iloc[0] >= END:
        continue
    exit_px = sess.close.iloc[-1]
    rec.update(exit=exit_px, day_open=g.open.iloc[0], day_close=g.close.iloc[-1])
    ah, al = asia.high.max(), asia.low.min(); rec["arng"] = ah - al
    # L1
    for _, b in sess.iterrows():
        up, dn = b.high > ah, b.low < al
        if up and dn: rec["l1"] = "skip"; break
        if up: rec.update(l1="long", l1_entry=ah, l1_cost=b.cost, l1_h=b.h); break
        if dn: rec.update(l1="short", l1_entry=al, l1_cost=b.cost, l1_h=b.h); break
    # L2 long and mirror short
    if prev_low is not None and rec["pdl"] is not None:
        below = False
        pre = asia
        below = bool((pre.low < rec["pdl"]).any())
        for _, b in sess.iterrows():
            if b.low < rec["pdl"]: below = True
            if below and b.close > rec["pdl"]:
                rec.update(l2=True, l2_entry=b.close, l2_h=b.h, l2_cost=b.cost, l2_ts=b.ts); break
        above = bool((pre.high > rec["pdh"]).any())
        for _, b in sess.iterrows():
            if b.high > rec["pdh"]: above = True
            if above and b.close < rec["pdh"]:
                rec.update(m2=True, m2_entry=b.close, m2_h=b.h, m2_cost=b.cost); break
    days.append(rec)
D = pd.DataFrame(days)
print("days", len(D), D.day.min(), "->", D.day.max())

# ---- L1
L = D[D.l1.isin(["long", "short"])].reset_index(drop=True)
dirv = np.where(L.l1 == "long", 1.0, -1.0)
move = (L.exit - L.l1_entry).to_numpy() / L.arng.to_numpy()
costr = L.l1_cost.to_numpy() / L.arng.to_numpy()
net = dirv * move - costr
daydir = np.sign((L.day_close - L.day_open).to_numpy())
match = (dirv == daydir).mean()
def rot_null(stat_fn, n, R=1000, min_shift=5):
    out = []; shifts = rng.integers(min_shift, n - min_shift, size=R)
    for s in shifts: out.append(stat_fn(np.roll(dirv, s)))
    return np.array(out)
obs = net.mean()
nul = rot_null(lambda d: (d * move - costr).mean(), len(L))
nulm = rot_null(lambda d: (d == daydir).mean(), len(L))
print(f"\nL1 Asia first break: n {len(L)} (long {int((dirv>0).sum())}, short {int((dirv<0).sum())}), skipped both-side {int((D.l1=='skip').sum())}")
print(f"  mean net r {obs:+.3f} Asia ranges (gross {(dirv*move).mean():+.3f}, cost {costr.mean():.3f}); se {net.std(ddof=1)/np.sqrt(len(net)):.3f}")
print(f"  rotation p {(nul >= obs).mean():.3f}  null 95% {np.quantile(nul,0.95):+.3f}")
print(f"  long mean {net[dirv>0].mean():+.3f}  short mean {net[dirv<0].mean():+.3f}")
print(f"  break side = day direction share {match:.3f}; rotation p {(nulm >= match).mean():.3f}, null mean {nulm.mean():.3f}")
print("  by month:", pd.Series(net, index=pd.to_datetime(L.day).dt.to_period('M')).groupby(level=0).agg(['mean','count']).round(3).to_dict('index'))
print("  verdict:", "PASS" if (nul >= obs).mean() <= 0.05 and obs > 0 else "FAIL")

# ---- L2: control = every M15 long in session window, same exit, by hour
S = f[(f.h >= 7) & (f.h < 17) & (f.ts >= START) & (f.ts < END)].copy()
S = S.merge(D[["day", "exit"]], on="day", how="inner")
S["r"] = (S.exit - S.close) / S.close * 100 - S.cost / S.close * 100
ctrl_h = S.groupby("h").r.mean()
def l2stat(T, entry, sign):
    r = sign * (T.exit - T[entry]) / T[entry] * 100 - T[entry.replace("entry", "cost")] / T[entry] * 100
    return r
for tag, col, sign in [("L2 PDL sweep-reclaim long", "l2", 1), ("mirror PDH sweep-reject short", "m2", -1)]:
    if col not in D: print(tag, "no events"); continue
    T = D[D[col] == True].reset_index(drop=True)
    r = l2stat(T, f"{col}_entry", sign).to_numpy()
    hrs = T[f"{col}_h"].astype(int).to_numpy()
    ch = ctrl_h if sign == 1 else -ctrl_h - 2 * (S.groupby("h").cost.mean() / S.groupby("h").close.mean() * 100)
    exc = r - ch.reindex(hrs).to_numpy()
    obs2 = exc.mean()
    # null: equal number of random (day, same hour) bars
    byh = {h: (sign * (g.exit - g.close) / g.close * 100 - g.cost / g.close * 100).to_numpy() for h, g in S.groupby("h")}
    nul2 = np.array([np.mean([rng.choice(byh[h]) for h in hrs]) - ch.reindex(hrs).mean() for _ in range(1000)])
    p2 = (nul2 >= obs2).mean()
    print(f"\n{tag}: n {len(T)}, mean net r {r.mean():+.3f}%  hour-matched control {ch.reindex(hrs).mean():+.3f}%  excess {obs2:+.3f}%  se {exc.std(ddof=1)/np.sqrt(len(exc)):.3f}")
    print(f"  null p {p2:.3f}  null 95% {np.quantile(nul2,0.95):+.3f}%  win share {(r>0).mean():.2f}")
    if sign == 1: print("  verdict:", "PASS" if p2 <= 0.05 and obs2 > 0 else "FAIL")
print("\nchecks: entries", START.date(), "..", END.date(), "| holdout not read (data cut at 2023-11-01)")
