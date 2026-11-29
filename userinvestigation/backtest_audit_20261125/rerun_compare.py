"""Old (close-only, partial, no swap) vs new (V3: resting stop, TP2 only, swap) stack results. Train only."""
import json

import pandas as pd

OLD_GRID = "results/studies/stack_search/20261124T192320Z-4224ae"
NEW_GRID = "results/studies/stack_search/20261126T041442Z-2a7e32"
OLD_STAGED = "results/studies/stack_staged/20261125T043121Z-e72437"
NEW_STAGED = "results/studies/stack_staged/20261126T041922Z-c61dad"
CLAIMS = "results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-{}/train_freeze.json"


def load(d, name):
    return json.load(open(f"{d}/{name}"))


for tag in ("V2", "V3"):
    f = json.load(open(CLAIMS.format(tag)))
    print(tag, "freeze family", f["family_size"], "survivors", len(f["survivors"]), f["train_verdicts"])

for label, d in (("old grid", OLD_GRID), ("new grid", NEW_GRID)):
    s = load(d, "search_summary.json")
    print(f"\n== {label}  baseline net R {s['every_bar_baseline_net_r']['M15']}"[:400])
    for t, v in s["tracks"].items():
        print(t, {k: v[k] for k in ("tested", "bh_survivors", "bh_survivors_positive", "bh_survivors_negative",
                                     "positive_survivors_meeting_window_rule", "confirmed_one_at_a_time", "min_p")})
    c = pd.read_csv(f"{d}/confirm_one_at_a_time.csv")
    if len(c):
        print(c[["track", "pair", "direction", "context", "setup", "trigger", "n", "days", "mean_excess_r",
                 "seq_trades", "seq_mean_excess_r", "seq_mean_net_r", "seq_p"]].to_string(index=False))
    p = pd.read_csv(f"{d}/payout.csv")
    cols = [c for c in ("seq_trades", "seq_mean_net_r", "min_payout_path_share", "breach_path_share") if c in p]
    print("payout candidates", len(p))
    print(p[cols].describe().loc[["mean", "min", "50%", "max"]].round(3).to_string())
    print("candidates with net R <= 0 yet some path paid:",
          int(((p["seq_mean_net_r"] <= 0) & (p["min_payout_path_share"] > 0)).sum()),
          "| long share", round(float((p["direction"] == "long").mean()), 2))

for label, d in (("old staged", OLD_STAGED), ("new staged", NEW_STAGED)):
    s = load(d, "staged_summary.json")
    print(f"\n== {label} final", s["final"])
    for stage, v in s["stages"].items():
        for t in ("A", "B"):
            if t in v:
                print(f"  {stage:<8}{t} tests {v[t]['family_tests']:>6} threshold {v[t]['threshold_p']} "
                      f"real min p {v[t]['real_min_positive_p']:.4g} passed {v[t]['passed']}")
