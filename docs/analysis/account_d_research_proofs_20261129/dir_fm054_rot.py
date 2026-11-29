"""Rotation null for the FM-054 gate (scratch): keep the gate mask's time clustering by rotating it
circularly over the time-sorted pool (2,000 random offsets, min shift 5% of the pool). Family max over 15 cells.
Also: where the W1-short trades come from (weeks, windows, months)."""
import runpy, sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0], "0"]
G = runpy.run_path(sys.path[0] + "/dir_fm054_payout_pools.py")
CRT, ss, TFS = G["CRT"], G["ss"], G["TFS"]
rng = np.random.default_rng(7)
def mr(s):
    f = ss.one_at_a_time(s.sort_values("entry_ts").reset_index(drop=True)); return f.y_net.mean()
cells, obs = [], []
for direction in ("long", "short", "both"):
    P = (CRT if direction == "both" else CRT[CRT.direction == direction]).sort_values("entry_ts").reset_index(drop=True)
    sgn = np.where(P.direction == "long", 1.0, -1.0); base = mr(P)
    for gate in TFS:
        keep = P[gate].to_numpy() == sgn; cells.append((direction, gate, P, keep, base)); obs.append(mr(P[keep]) - base)
obs = np.array(obs); D = 2000; null = np.zeros((D, len(cells)))
for i in range(D):
    for j, (_, _, P, keep, base) in enumerate(cells):
        n = len(P); sh = rng.integers(int(0.05 * n), n - int(0.05 * n))
        null[i, j] = mr(P[np.roll(keep, sh)]) - base
pc = (null >= obs).mean(0); pf = (null.max(1)[:, None] >= obs).mean(0)
for (d, g, *_), o, a, b in zip(cells, obs, pc, pf):
    print(f"{d:5s} {g:3s} gain {o:+.3f}  rot p(cell) {a:.3f}  rot p(family) {b:.3f}")
P = CRT[(CRT.direction == "short") & (CRT.W1 == -1)].sort_values("entry_ts")
f = ss.one_at_a_time(P.reset_index(drop=True))
print("\nW1-short one-at-a-time:", len(f), "trades; months:", f.entry_ts.dt.to_period("M").value_counts().sort_index().to_dict())
print("net R by month:", f.groupby(f.entry_ts.dt.to_period("M")).y_net.sum().round(2).to_dict())
