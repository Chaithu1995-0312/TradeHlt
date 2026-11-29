"""Payout-probability rotation null for the best FM-054 cells (scratch): rotate the gate mask over the
time-sorted short pool (100 offsets), score each rotated subset's P(any $20 payout) on 100 day-block worlds.
Observed value uses the same 100 worlds for like-for-like. Per-cell only (not family-wise)."""
import runpy, sys, random
import numpy as np
sys.argv = [sys.argv[0], "100"]
G = runpy.run_path(sys.path[0] + "/dir_fm054_payout_pools.py")
CRT, ss, worlds, firm, pay = G["CRT"], G["ss"], G["worlds"], G["firm"], G["pay"]
cap, budget, payout_path = G["cap"], G["budget"], G["payout_path"]
def payp(sel, n=100):
    f = ss.one_at_a_time(sel.sort_values("entry_ts").reset_index(drop=True))
    tr = [(o.to_pydatetime(), c.to_pydatetime(), u) for o, c, u in ss.payout_trades(f, budget)]
    k = 0
    for w in worlds(tr, n, 7):
        p = payout_path(firm, pay, w, own_daily_cap_usd=cap, stop_budget_usd=budget, data_end=max(c for _, c, _ in w))
        k += any(c["status"] == "PAID" for c in ((p["funded"] or {}).get("payouts") or []))
    return k / n
P = CRT[CRT.direction == "short"].sort_values("entry_ts").reset_index(drop=True)
rng = np.random.default_rng(11)
for gate in ("H1", "H4"):
    keep = P[gate].to_numpy() == -1.0; obs = payp(P[keep]); n = len(P)
    null = [payp(P[np.roll(keep, rng.integers(int(.05 * n), n - int(.05 * n)))]) for _ in range(100)]
    null = np.array(null)
    print(f"short {gate}: observed payout {obs:.3f}; rotated median {np.median(null):.3f}, 95th {np.quantile(null, .95):.3f}; p {(null >= obs).mean():.3f}", flush=True)
