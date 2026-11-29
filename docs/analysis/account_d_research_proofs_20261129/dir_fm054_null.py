"""Null for the FM-054 gate (scratch): does the gate beat dropping the same number of CRT trades at random?
For each direction x gate cell: keep a random subset of the same direction pool with the gate's keep share,
then one-at-a-time, mean net R. 2,000 draws. Family-wise: the max gain over the 15 gated cells vs the max of
the null draws (each draw draws all 15 cells). Reuses the pool built in dir_fm054_payout.py (imported pieces)."""
import runpy, sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0], "0"]  # build pools only; score() is not called
G = runpy.run_path(__file__.replace("dir_fm054_null.py", "dir_fm054_payout_pools.py"))
CRT, ss = G["CRT"], G["ss"]; TFS = G["TFS"]
rng = np.random.default_rng(20261127)
def mr(s):
    f = ss.one_at_a_time(s.sort_values("entry_ts").reset_index(drop=True)); return f.y_net.mean(), len(f)
cells, obs = [], []
for direction in ("long", "short", "both"):
    P = CRT if direction == "both" else CRT[CRT.direction == direction]
    base, _ = mr(P)
    sgn = np.where(P.direction == "long", 1.0, -1.0)
    for gate in TFS:
        keep = P[gate].to_numpy() == sgn
        m, n = mr(P[keep]); cells.append((direction, gate, P, keep.mean())); obs.append(m - base)
        print(f"{direction:5s} {gate:3s} keep {keep.mean():.2f} n1aat {n:4d} gated {m:+.3f} base {base:+.3f} gain {m - base:+.3f}", flush=True)
obs = np.array(obs); D = 2000; null = np.zeros((D, len(cells)))
for i in range(D):
    for j, (direction, gate, P, share) in enumerate(cells):
        k = rng.random(len(P)) < share
        null[i, j] = mr(P[k])[0]
base = np.array([mr(c[2])[0] for c in cells]); null -= base
p_cell = (null >= obs).mean(0)
p_fam = (null.max(1)[:, None] >= obs).mean(0)
for (direction, gate, *_), o, pc, pf in zip(cells, obs, p_cell, p_fam):
    print(f"{direction:5s} {gate:3s} gain {o:+.3f}  p(cell) {pc:.3f}  p(family max of 15) {pf:.3f}")
