import sys, runpy
import numpy as np, pandas as pd
S = sys.argv[1]
D = pd.read_parquet(S + "/ideas236_pool.parquet")
sys.argv = [sys.argv[0], "0"]
G = runpy.run_path(S + "/dir_fm054_payout_pools.py")
for name, P in (("CRT", G["CRT"]), ("RANDOM", G["CTL"])):
    k = set(zip(P.entry_ts, P.direction, P.y_net.round(9)))
    d = D[D.set == name]; m = set(zip(d.entry_ts, d.direction, d.y_prod.round(9)))
    print(name, "pool", len(P), "mine", len(d), "common", len(k & m), "only pool", len(k - m), "only mine", len(m - k))
