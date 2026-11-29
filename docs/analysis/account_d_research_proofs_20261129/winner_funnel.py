"""Scratch, read-only: where do multi_tp_walk winners drop out of the V4 Track A staged tree?

1. Label every CRT pool trade (M15 and H1, 7 train windows) from the same walk rows the frames used
   (arm sl_first, structural, horizon 96 M15 / 24 H1): WINNER (booked +2R), STOPPED_FIRST (reached 2R
   only after the stop), SAME_BAR (stop and 2R on one bar), LOSER (never 2R in the horizon).
2. Rebuild the tree exactly as `stack_staged_tree.staged_tree` does (same frames, same code) and record,
   for each stage, which pool rows sit inside any tested / kept option.
3. Check A: every-bar winners vs the CRT pool (same bar and direction).
Nothing is written to the repo.
"""
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "src")
from research.state_entry.evaluate import N_MIN
from research.study import fm_roles
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study import stack_staged as st
from research.study import stack_staged_tree as tr
from research.study.stack_walk import STACK_ARM

FRAMES = sorted(Path("results/studies/stack_search").glob("20261126T12[45]*Z-*"))
FRAMES = [d for d in FRAMES if (d / "frames_report.json").exists()]
assert len(FRAMES) == 7, FRAMES
THR = json.loads(Path("results/studies/stack_staged_tree/20261126T141344Z-db8fc3/tree_summary.json")
                 .read_text(encoding="utf-8"))["threshold_p"]

# ---- 1. labels ---------------------------------------------------------------------------------------
reps = [json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FRAMES]
engines = [Path(r["train_run"]) / "entry_walk" / "engines.json" for r in reps]
forward = sp.forward_candles(engines, "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
labels = []
for wi, (rep, eng) in enumerate(zip(reps, engines)):
    w = rep["window"]
    loaded = sp.load_window_rows(eng, date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD",
                                 forward=forward)
    for T in ss.TRIGGER_TFS:
        rows, bars = loaded[T]
        rows = [r for r in rows if r["arm"] == STACK_ARM and r["horizon"] == ss.HORIZON[T]
                and r["geometry"] == ss.CRT_GEOMETRY]
        seen = set()
        for r in rows:
            ts = pd.Timestamp(bars[r["entry_row"]].timestamp)
            if (ts, r["direction"]) in seen:      # build_universe keeps the first per (time, direction)
                continue
            seen.add((ts, r["direction"]))
            long = r["direction"] == "long"
            risk = abs(r["entry"] - r["sl"])
            f2 = fs = None
            mfe = 0.0
            for i, b in enumerate(bars[r["entry_row"] + 1: r["entry_row"] + 1 + r["horizon"]], 1):
                fav = ((b.high - r["entry"]) if long else (r["entry"] - b.low)) / risk
                adv = ((r["entry"] - b.low) if long else (b.high - r["entry"])) / risk
                mfe = max(mfe, fav)
                f2 = f2 or (i if fav >= 2.0 else None)
                fs = fs or (i if adv >= 1.0 else None)
            if r["y_gross"] >= 1.999:
                lab = "WINNER"
            elif f2 is None:
                lab = "LOSER"
            elif fs is not None and fs == f2:
                lab = "SAME_BAR"
            elif fs is not None and fs < f2:
                lab = "STOPPED_FIRST"
            else:
                lab = "OTHER"                      # reached 2R, no stop, not booked (should not happen)
            labels.append({"T": T, "window": wi, "entry_ts": ts.tz_localize(None) if ts.tzinfo else ts,
                           "direction": r["direction"], "label": lab, "y_net": r["y_net"], "cost_r": r["cost_r"],
                           "sl_atr": r["sl_atr"], "entry_kind": r["entry_kind"], "mfe": mfe})
L = pd.DataFrame(labels)
print("labelled", len(L), L.groupby(["T", "label"]).size().to_dict())

# ---- 2. tree membership -----------------------------------------------------------------------------
roles = fm_roles.require_approved(fm_roles.load())
order = sorted(range(7), key=lambda i: reps[i]["window"]["start"])
windows = [{n: pd.read_parquet(FRAMES[i] / f"{n}.parquet") for n in reps[i]["files"]} for i in order]
uni = ss.build_universe(windows, roles)
stacks = {s["pair"]: s for s in roles["stacks"]}
opts = {p: ss.stack_options(uni, windows, s) for p, s in stacks.items()}
kinds = {T: sorted(uni["trig"][T]["crt"]["entry_kind"].astype(str).unique().tolist()) for T in ss.TRIGGER_TFS}
blocks = [tr._Rows(uni, stacks[p], opts[p], d, kinds[stacks[p]["trigger"]]) for p in stacks for d in tr.DIRECTIONS]

member = defaultdict(set)      # (T, step) -> set of (entry_ts, direction)
group_rates = defaultdict(list)
for R in blocks:
    ts = pd.to_datetime(R.rows["entry_ts"]).dt.tz_localize(None).to_numpy()
    ids = [(pd.Timestamp(t), R.d) for t in ts]

    def rec(stage, keys, n, mean, p, kept, R=R, ids=ids):
        anyopt = np.zeros(len(ids), bool)
        tested = np.zeros(len(ids), bool)
        keptm = np.zeros(len(ids), bool)
        under = np.zeros(len(ids), bool)
        kset = set(kept)
        for i, k in enumerate(keys):
            m = R.mask(k) & R.valid
            anyopt |= m
            if np.isfinite(p[i]):
                tested |= m
                if stage == "trigger" and mean[i] > 0 and p[i] <= THR:
                    under |= m
            if k in kset:
                keptm |= m
        for name, mm in (("contains", anyopt), ("tested", tested), ("kept", keptm)):
            member[(R.T, f"{stage}:{name}")] |= {ids[j] for j in np.flatnonzero(mm)}
        if stage == "trigger":
            member[(R.T, "trigger:under_bar")] |= {ids[j] for j in np.flatnonzero(under)}

    tr._tree(R, R.x, R.valid, N_MIN, tr.KEEP_MAX, rec)

steps = ["context:contains", "context:tested", "context:kept", "setup:contains", "setup:tested", "setup:kept",
         "trigger:contains", "trigger:tested", "trigger:under_bar"]
out = {}
for T in ss.TRIGGER_TFS:
    lt = L[L["T"] == T].copy()
    lt["id"] = list(zip(lt["entry_ts"].map(pd.Timestamp), lt["direction"]))
    print(f"\n=== {T}: pool {len(lt)} trades, winner rate {lt['label'].eq('WINNER').mean():.3f}, "
          f"mean net {lt['y_net'].mean():+.3f}R")
    print(f"{'step':<20}{'trades':>8}{'winners':>9}{'win rate':>10}{'mean net':>10}{'stopped1st':>11}")
    print(f"{'pool':<20}{len(lt):>8}{(lt.label == 'WINNER').sum():>9}{(lt.label == 'WINNER').mean():>10.3f}"
          f"{lt.y_net.mean():>+10.3f}{(lt.label == 'STOPPED_FIRST').sum():>11}")
    for s in steps:
        sub = lt[lt["id"].isin(member[(T, s)])]
        wr = sub["label"].eq("WINNER").mean() if len(sub) else float("nan")
        mn = sub["y_net"].mean() if len(sub) else float("nan")
        print(f"{s:<20}{len(sub):>8}{sub.label.eq('WINNER').sum():>9}{wr:>10.3f}{mn:>+10.3f}"
              f"{sub.label.eq('STOPPED_FIRST').sum():>11}")
    # winners never in a kept context, by entry kind and stop size
    w = lt[lt["label"] == "WINNER"]
    lost_ctx = w[~w["id"].isin(member[(T, "context:kept")])]
    print("winners outside every kept context:", len(lost_ctx), "of", len(w))
    # label mix by stop size
    lt["stop_band"] = pd.cut(lt["sl_atr"], [0, 0.5, 1.0, 1.5, 2.0, 99], right=False)
    print(lt.groupby("stop_band", observed=True).agg(trades=("label", "size"),
                                                      win_rate=("label", lambda s: (s == "WINNER").mean()),
                                                      stopped_first=("label", lambda s: (s == "STOPPED_FIRST").mean()),
                                                      mean_net=("y_net", "mean"), mean_cost=("cost_r", "mean")).round(3))
    print(lt.groupby("entry_kind").agg(trades=("label", "size"),
                                       win_rate=("label", lambda s: (s == "WINNER").mean()),
                                       mean_net=("y_net", "mean")).round(3))
    print("per window win rate / mean net / stopped-first share:")
    print(lt.groupby("window").agg(trades=("label", "size"), win_rate=("label", lambda s: (s == "WINNER").mean()),
                                   stopped_first=("label", lambda s: (s == "STOPPED_FIRST").mean()),
                                   mean_net=("y_net", "mean")).round(3))

# ---- 3. check A: every-bar winners vs the CRT pool ---------------------------------------------------
for T in ss.TRIGGER_TFS:
    crt = set(zip(L.loc[L["T"] == T, "entry_ts"].map(pd.Timestamp), L.loc[L["T"] == T, "direction"]))
    tot_w = tot_n = cov = 0
    for wd in windows:
        eb = wd[f"every_bar_{T}"]
        t = pd.to_datetime(eb["entry_ts"])
        t = t.dt.tz_localize(None) if t.dt.tz is not None else t
        win = eb["y_gross"].to_numpy() >= 1.999
        tot_n += len(eb)
        tot_w += int(win.sum())
        cov += sum((pd.Timestamp(a), d) in crt for a, d, k in zip(t, eb["direction"], win) if k)
    print(f"\ncheck A {T}: every-bar trades {tot_n}, winners {tot_w} ({tot_w / tot_n:.3f}); "
          f"winner bars that are also a CRT entry (same bar, direction): {cov} ({cov / max(tot_w, 1):.4f})")
