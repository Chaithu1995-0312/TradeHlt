"""Statistics on engine_numerics.py output. Run from the repository root."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ENGINES = ("crt", "ema_kernel", "zone", "candle", "fused")
RNG = np.random.default_rng(20261125)
P = pd.read_csv(OUT / "engine_scores_pool.csv")
P["cluster"] = P.window.astype(str) + "|" + P.day
GROUPS = [g.index.to_numpy() for _, g in P.groupby("cluster")]

calls = json.loads((OUT / "engine_gate_calls.json").read_text(encoding="utf-8"))[:19]
pool = pd.read_csv(OUT / "engine_exit_pool.csv", parse_dates=["entry_ts"])
appr = pool[(pool.tf == "M15") & (pool.stop == "engine") & (pool.kind == "EXECUTION_AT_APPROVAL")]
by_ts = {str(t.tz_convert(None)): n for t, n in zip(appr.entry_ts, appr.net)}
print("== 19 REAL GATE CALLS (consensus included)")
rows = []
for c in calls:
    ts = str(pd.Timestamp(c["ts"]).tz_localize(None)) if "+" not in c["ts"] else str(pd.Timestamp(c["ts"]).tz_convert(None))
    e = c.get("engines", {})
    rows.append({"ts": ts, "dir": c["direction"], "decision": c["decision"], "reason": c["reason"],
                 "regime": c.get("regime"), "crt": e.get("crt"), "ema": e.get("ema_momentum_kernel"),
                 "zone": e.get("feature_cluster_similarity"), "candle": e.get("candle_commitment"),
                 "consensus": e.get("strategy_consensus"), "fused": c.get("final"), "net_r": by_ts.get(ts)})
G = pd.DataFrame(rows)
print(G.round(4).to_string(index=False))
G.to_csv(OUT / "engine_gate_calls.csv", index=False)
for name, g in G.groupby(G.decision.str.lower().eq("execute")):
    print("kept" if name else "rejected", "n", len(g), "with outcome", int(g.net_r.notna().sum()),
          "mean net R", round(float(g.net_r.mean()), 4), "sum", round(float(g.net_r.sum()), 3))
k = G[G.decision.str.lower().eq("execute")].net_r.dropna().to_numpy()
r = G[~G.decision.str.lower().eq("execute")].net_r.dropna().to_numpy()
if len(k) and len(r):
    allv = np.concatenate([k, r])
    observed = k.mean() - r.mean()
    perm = np.array([(lambda s: s[:len(k)].mean() - s[len(k):].mean())(RNG.permutation(allv)) for _ in range(20000)])
    print("kept - rejected", round(float(observed), 4), "permutation p (two-sided)",
          round(float((np.abs(perm) >= abs(observed)).mean()), 4))


def boot(fn, runs=2000):
    out = []
    for _ in range(runs):
        idx = np.concatenate([GROUPS[i] for i in RNG.integers(0, len(GROUPS), len(GROUPS))])
        out.append(fn(idx))
    return np.nanquantile(out, [.025, .975]), np.nanquantile(out, [.005, .995])


print("\n== SCORE SPREAD on", len(P), "M15 pool entries")
for e in ENGINES:
    q = P[e].quantile([0, .05, .5, .95, 1]).round(4).tolist()
    print(f"{e:11s} min/p05/median/p95/max {q}  sd {P[e].std():.4f}  null {int(P[e].isna().sum())}")

print("\n== DOES A SCORE PREDICT NET R? (Spearman; top third minus bottom third; 95% and 99% day-cluster CI)")
net = P.net.to_numpy()
for e in ENGINES:
    d = P[e].notna().to_numpy()
    rank = P[e].rank(method="average").to_numpy()
    nrank = P.net.rank().to_numpy()
    rho = float(np.corrcoef(rank[d], nrank[d])[0, 1])
    ci, ci99 = boot(lambda i: np.corrcoef(rank[i][d[i]], nrank[i][d[i]])[0, 1])
    lo_cut, hi_cut = P[e].quantile([1 / 3, 2 / 3])
    v = P[e].to_numpy()

    def spread(i):
        a, b = net[i][v[i] >= hi_cut], net[i][v[i] <= lo_cut]
        return a.mean() - b.mean() if len(a) and len(b) else np.nan

    sci, _ = boot(spread)
    print(f"{e:11s} rho {rho:+.4f} ci95 [{ci[0]:+.3f},{ci[1]:+.3f}] ci99 [{ci99[0]:+.3f},{ci99[1]:+.3f}] | "
          f"top-bottom {spread(np.arange(len(P))):+.4f} ci95 [{sci[0]:+.3f},{sci[1]:+.3f}]")

print("\n== SINGLE THRESHOLDS on pool entries (pass share; mean net R passed / failed)")
for name, col, thr in (("fusion floor 0.25", "fused", .25), ("p_win 0.40 (ema)", "ema_kernel", .40),
                       ("score 0.55", "fused", .55), ("weak_setup (fused>=0.60)", "fused", .60),
                       ("zone 0.25", "zone", .25)):
    m = P[col] >= thr
    print(f"{name:26s} pass {m.mean():.4f}  passed {net[m.to_numpy()].mean() if m.any() else float('nan'):+.4f} (n {int(m.sum())})  "
          f"failed {net[~m.to_numpy()].mean() if (~m).any() else float('nan'):+.4f} (n {int((~m).sum())})")
print("\n== FULL GATE without consensus on pool entries")
print(P.decision.value_counts().to_dict())
print(P.reason.astype(str).str.slice(0, 60).value_counts().head(10).to_dict())
print(P.groupby(P.decision.astype(str).str.lower()).net.agg(["count", "mean"]).round(4).to_string())
print(P.regime.value_counts(dropna=False).to_dict())

# ── Scored rows only (the other rows were rejected on session before any engine ran) ──
S = P[P.crt.notna()].reset_index(drop=True)
GS = [g.index.to_numpy() for _, g in S.groupby("cluster")]
snet = S.net.to_numpy()
print("\n== SCORED ROWS ONLY n", len(S), "| mean net", round(float(snet.mean()), 4),
      "| session-rejected rows n", int(P.crt.isna().sum()), "mean net", round(float(P[P.crt.isna()].net.mean()), 4))


def sboot(frame, groups, fn, runs=4000):
    out = [fn(np.concatenate([groups[i] for i in RNG.integers(0, len(groups), len(groups))])) for _ in range(runs)]
    return np.nanquantile(out, [.025, .975]), np.nanquantile(out, [.005, .995])


for e in ENGINES:
    x, y = S[e].to_numpy(), snet

    def rho(i, x=x, y=y):
        return float(np.corrcoef(pd.Series(x[i]).rank(), pd.Series(y[i]).rank())[0, 1])

    ci, ci99 = sboot(S, GS, rho)
    by_window = [float(g[e].rank().corr(g.net.rank())) for _, g in S.groupby("window")]
    by_kind = {k: round(float(g[e].rank().corr(g.net.rank())), 3) for k, g in S.groupby("kind") if len(g) >= 40}
    lo_cut, hi_cut = S[e].quantile([1 / 3, 2 / 3])
    print(f"{e:11s} rho {rho(np.arange(len(S))):+.4f} ci95 [{ci[0]:+.3f},{ci[1]:+.3f}] ci99 [{ci99[0]:+.3f},{ci99[1]:+.3f}] "
          f"| windows with rho>0: {sum(v > 0 for v in by_window)}/7 | top third {S.net[S[e] >= hi_cut].mean():+.4f} "
          f"bottom third {S.net[S[e] <= lo_cut].mean():+.4f} | by kind {by_kind}")
for name, col, thr in (("fusion floor 0.25", "fused", .25), ("p_win 0.40 (ema)", "ema_kernel", .40),
                       ("zone 0.25", "zone", .25), ("score 0.55", "fused", .55), ("weak_setup 0.60", "fused", .60)):
    m = (S[col] >= thr).to_numpy()
    print(f"{name:18s} rejects {int((~m).sum())}/{len(S)} = {(~m).mean():.4f}")
d = S[S.decision.astype(str).str.lower() == "execute"].index.to_numpy()
mask = np.zeros(len(S), bool); mask[d] = True
ci, _ = sboot(S, GS, lambda i: snet[i][mask[i]].mean() - snet[i][~mask[i]].mean())
print("gate keep-minus-reject on scored pool", round(float(snet[mask].mean() - snet[~mask].mean()), 4), "ci95", ci.round(3).tolist(),
      "| kept mean", round(float(snet[mask].mean()), 4), "ci95",
      sboot(S, GS, lambda i: snet[i][mask[i]].mean())[0].round(3).tolist(), "n", int(mask.sum()))

# ── Missing strategy consensus on the 19 real calls: its weight stays in the denominator as a zero ──
W = json.loads(Path("configs/production/" + Path("configs/production/ACTIVE_VERSION").read_text().strip() + ".json")
               .read_text(encoding="utf-8"))["fusion_engine"]["regime_fusion_weights"]
norm = {"trend": "TRENDING", "range": "RANGING", "neutral": "UNKNOWN"}
print("\n== 19 CALLS: score with the absent consensus weight removed from the denominator (what-if, not a proposal)")
flips = 0
for _, g in G.iterrows():
    w = W[norm[g.regime]]
    total = sum(w.values())
    recompute = (w["crt"] * g.crt + w["ema_momentum_kernel"] * g.ema + w["feature_cluster_similarity"] * g.zone
                 + w["candle_commitment"] * g.candle + w["strategy_consensus"] * (0 if pd.isna(g.consensus) else g.consensus)) / total
    alt = recompute * total / (total - w["strategy_consensus"]) if pd.isna(g.consensus) else recompute
    const = (w["ema_momentum_kernel"] * 0.97) / total
    flip = (g.fused >= .6) != (alt >= .6)
    flips += flip
    print(f"{g.ts} {g.regime:7s} fused {g.fused:.4f} rebuilt {recompute:.4f} without-absent {alt:.4f} "
          f"consensus {'absent' if pd.isna(g.consensus) else 'present'} flips {bool(flip)} ema-constant part {const:.3f}")
print("flips", flips)
