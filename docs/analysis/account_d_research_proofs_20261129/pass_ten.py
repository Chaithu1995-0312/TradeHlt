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
                        "y_net": r["y_net"], "bars": r["duration"]})
D = pd.DataFrame(out)
print("trades", len(D), "pass", int(D["pass"].sum()))
print(D.groupby(["T", "pass"]).size().to_dict())
print("refusals:", D.loc[~D["pass"], "reason"].astype(str).str.split(":").str[0].value_counts().to_dict())
P = D[D["pass"]]
print("passers: TP2 booked", int((P.y_gross >= 1.999).sum()), "of", len(P),
      "win rate", round((P.y_gross >= 1.999).mean(), 3), "mean net R", round(P.y_net.mean(), 3))
W = P[P.y_gross >= 1.999].sort_values("time")
pick = W.iloc[[round(i * (len(W) - 1) / 9) for i in range(10)]]   # spread evenly over time, not cherry-picked by R
pd.set_option("display.width", 250)
print(pick[["T", "time", "dir", "kind", "entry", "sl", "tp", "stop_$dist", "lots", "loss_at_stop_usd",
            "net_at_tp_usd", "y_net", "bars"]].round(2).to_string(index=False))
