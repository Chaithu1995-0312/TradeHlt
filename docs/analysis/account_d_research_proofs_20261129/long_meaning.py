"""Scratch, read-only: CRT trades (V4 train windows, stack contract walk) run through the active
account's own sizing (research.hand_execution.size_for_account) and min-net-target check
(core.position_sizing.evaluate_net_target, TP2 only). Prints pass counts and 10 passing TP2 winners."""
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, "src")
from core.position_sizing import AccountRules, NetTargetPolicy, evaluate_net_target
from research.hand_execution import size_for_account
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_walk import STACK_ARM

ver = Path("configs/production/ACTIVE_VERSION").read_text().strip()
cfg = json.loads(Path(f"configs/production/{ver}.json").read_text(encoding="utf-8"))
cm = cfg["capital_management"]
rules = AccountRules.from_capital_management(cm, consumer="scratch")
policy = NetTargetPolicy.from_capital_management(cm, consumer="scratch")
rate = float(cm["usd_to_inr_rate"])
print("version", ver, "account", rules.account_id, "stop budget $", round(rules.max_sl_inr / rate, 2),
      "min net $", None if policy is None else round(policy.min_net_target_inr(rules.capital_inr) / rate, 2))

FRAMES = sorted(Path("results/studies/stack_search").glob("20261126T12[45]*Z-*"))
FRAMES = [d for d in FRAMES if (d / "frames_report.json").exists()]
reps = [json.loads((d / "frames_report.json").read_text(encoding="utf-8")) for d in FRAMES]
engines = [Path(r["train_run"]) / "entry_walk" / "engines.json" for r in reps]
forward = sp.forward_candles(engines, "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
out = []
for rep, eng in zip(reps, engines):
    w = rep["window"]
    loaded = sp.load_window_rows(eng, date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), "XAUUSD",
                                 forward=forward)
    for T in ss.TRIGGER_TFS:
        rows, bars = loaded[T]
        seen = set()
        for r in rows:
            if r["arm"] != STACK_ARM or r["horizon"] != ss.HORIZON[T] or r["geometry"] != ss.CRT_GEOMETRY:
                continue
            ts = pd.Timestamp(bars[r["entry_row"]].timestamp)
            if (ts, r["direction"]) in seen:
                continue
            seen.add((ts, r["direction"]))
            s = size_for_account(cfg, "XAUUSD", r["entry"], r["sl"])
            ok, reason, det = (False, s["size_reason"], {})
            if s["lots"] is not None:
                if policy is None:
                    ok, reason = True, None
                else:
                    ok, reason, det = evaluate_net_target(
                        policy, instrument_specs=cfg.get("instrument_specs"), instrument="XAUUSD",
                        entry=r["entry"], tp1=r["tp2"], tp2=r["tp2"], tp1_fraction=0.0, lots=s["lots"],
                        capital_inr=rules.capital_inr, usd_inr_rate=rate, consumer="scratch")
            out.append({"T": T, "time": str(ts), "dir": r["direction"], "kind": r["entry_kind"],
                        "entry": r["entry"], "sl": r["sl"], "tp": r["tp2"], "stop_$dist": abs(r["entry"] - r["sl"]),
                        "lots": s["lots"], "loss_at_stop_usd": s["loss_at_stop_usd"],
                        "net_at_tp_usd": det.get("net_inr", float("nan")) / rate if det else float("nan"),
                        "pass": ok, "reason": reason, "outcome": r["outcome"], "y_gross": r["y_gross"],
                        "y_net": r["y_net"], "bars": r["duration"], "atr": r["atr_abs"], "sl_atr": r["sl_atr"]})
D = pd.DataFrame(out)
print("trades", len(D), "pass", int(D["pass"].sum()))
print(D.groupby(["T", "pass"]).size().to_dict())
print("refusals:", D.loc[~D["pass"], "reason"].astype(str).str.split(":").str[0].value_counts().to_dict())
P = D[D["pass"]]
print("passers: TP2 booked", int((P.y_gross >= 1.999).sum()), "of", len(P),
      "win rate", round((P.y_gross >= 1.999).mean(), 3), "mean net R", round(P.y_net.mean(), 3))

# ---- relative measures at entry (only bars up to the entry close) ----
import numpy as np
from datetime import timedelta
from data_ingestion import corpus_store
a = corpus_store.load("data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv", "XAUUSD", "M15", sequence_check=False)
f = a.frame(); t = pd.to_datetime(f["timestamp"]); t = t.dt.tz_localize(None) if t.dt.tz is not None else t
m = f.assign(t=t).set_index("t")[["open", "high", "low", "close", "volume"]].astype(float)
pos = {ts: i for i, ts in enumerate(m.index)}
O, H, L, C, V = (m[c].to_numpy() for c in ["open", "high", "low", "close", "volume"])
day = m.index.normalize()
daily = m.groupby(day).agg(h=("high", "max"), l=("low", "min"))
days = daily.index

P = P[P["dir"] == "long"].copy()
P["win"] = P["y_gross"] >= 1.999
feats = []
for _, p in P.iterrows():
    ts = pd.Timestamp(p["time"]); ts = ts.tz_localize(None) if ts.tzinfo else ts
    k = 1 if p["T"] == "M15" else 4
    last = pos[ts + timedelta(minutes=15 * (k - 1))]
    s = slice(last - k + 1, last + 1)
    o, h, l, c, v = O[s][0], H[s].max(), L[s].min(), C[s][-1], V[s].sum()
    atr, rng = p["atr"], h - l
    # same time-of-day volume over the prior 20 days that have that slot
    hist = []
    for d in range(1, 40):
        j = pos.get(ts - timedelta(days=d))
        if j is not None:
            hist.append(V[j: j + k].sum())
        if len(hist) == 20:
            break
    di = days.searchsorted(ts.normalize()) - 1
    pdh, pdl = daily["h"].iloc[di], daily["l"].iloc[di]
    look = 20 * k
    feats.append({
        "stop_atr": p["sl_atr"],
        "bar_range_atr": rng / atr,
        "close_in_bar": (c - l) / rng if rng else np.nan,
        "lower_wick": (min(o, c) - l) / rng if rng else np.nan,
        "body_atr": (c - o) / atr,
        "vol_vs_usual": v / np.median(hist) if hist else np.nan,
        "prior_day_pos": (p["entry"] - pdl) / (pdh - pdl),
        "above_20bar_low_atr": (p["entry"] - L[last - look + 1: last + 1].min()) / atr,
        "below_20bar_high_atr": (H[last - look + 1: last + 1].max() - p["entry"]) / atr,
        "move_1d_atr": (p["entry"] - C[last - 96]) / atr,
        "hour_utc": (ts + timedelta(minutes=15 * k)).hour,
    })
F = pd.concat([P.reset_index(drop=True), pd.DataFrame(feats)], axis=1)
cols = list(feats[0])
print("\nlong passers", len(F), "winners", int(F.win.sum()), "win rate", round(F.win.mean(), 3))
print("\nmedian: winners vs the rest, and win rate by third (low / mid / high)")
rows = []
for c in cols:
    if c == "hour_utc":
        continue
    q = pd.qcut(F[c], 3, labels=False, duplicates="drop")
    wr = F.groupby(q)["win"].agg(["mean", "size"])
    rows.append({"measure": c, "winners_med": F.loc[F.win, c].median(), "rest_med": F.loc[~F.win, c].median(),
                 "third_low": f"{wr['mean'].iloc[0]:.2f} ({wr['size'].iloc[0]})",
                 "third_mid": f"{wr['mean'].iloc[1]:.2f} ({wr['size'].iloc[1]})" if len(wr) > 2 else "",
                 "third_high": f"{wr['mean'].iloc[-1]:.2f} ({wr['size'].iloc[-1]})",
                 "cut_points": [round(x, 2) for x in F[c].quantile([1/3, 2/3])]})
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).round(2).to_string(index=False))
sess = pd.cut(F["hour_utc"], [0, 7, 12, 17, 24], right=False, labels=["Asia 0-7", "London 7-12", "NY 12-17", "late 17-24"])
print("\nby session:", F.groupby(sess, observed=True)["win"].agg(["mean", "size"]).round(3).to_dict("index"))
print("per-third SE at n~223, p=0.33: +/-", round(np.sqrt(.33 * .67 / 223), 3))

W = F[F.win].sort_values("time")
pick = W.iloc[[round(i * (len(W) - 1) / 9) for i in range(10)]]
pct = {c: F[c].rank(pct=True) for c in cols}
out10 = pick[["T", "time", "kind", "entry", "sl", "tp"] + cols].copy()
print("\nthe 10 long trades in relative terms")
print(out10.round(2).to_string(index=False))
print("\npercentile among all 670 longs (0 = lowest)")
print(pd.DataFrame({c: pct[c].loc[pick.index] for c in cols if c != "hour_utc"}).round(2).to_string(index=False))
