"""Idea #181 (scratch, read-only): can FM-246-style exits turn FM-054's better MFE into payout?
Pre-registered before measuring (2026-11-27):
  R0 baseline: whole position, TP2 = 2R or stop (production: TP1 partial OFF).   partial 0
  E1 FM-246 as built: 50% at TP1 = 1R, stop -> entry + 0.5*(TP1-entry), runner to 2R.  partial 0.5, trail 0.5
  E2 50% at 1R, stop stays at the original level.                               partial 0.5, trail None
  E3 no partial; stop -> +0.5R once 1R touched (partial 1e-9 makes TP1 an event).  partial 1e-9, trail 0.5
Subsets: all CRT; FM-054 agrees with side on the trigger TF; disagrees. 9 rule cells vs R0, Bonferroni x9.
Same V4 Track A CRT trades as s1_path.py (sl_first, structural, horizon 96 M15 / 24 H1, deduped), canonical
multi_tp_walk with walk_unit's settings, cost via the same cost_model.cost_r + swap_nights as walk_all.
Score: P(any $20 payout) on 1,000 day-block worlds, one trade at a time, payout_trades dollars;
plus paired net-R gain over R0 with a day-cluster se. Usage: idea181_exits.py [n_windows] [n_worlds]."""
import json, random, sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
import importlib.util
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from execution.primitives.multi_tp_walk import TIE_BREAK_PRODUCTION, multi_tp_walk
from features.market_calendar import calendar_for_instrument
from research.state_entry.walk import _CLOSE_ONLY_FILL, swap_nights
from research.study import stack_pooled as sp
from research.study import stack_search as ss
from research.study.stack_pooled import _utc
from research.study.stack_walk import STACK_ARM, cost_model, geometry
from core.firm_rules import _rows, _trial, payout_path

NW = int(sys.argv[1]) if len(sys.argv) > 1 else 7
N = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
RULES = {"R0": (0.0, 0.5), "E1": (0.5, 0.5), "E2": (0.5, None), "E3": (1e-9, 0.5)}
MIN = {"M15": 15, "H1": 60}
spec = importlib.util.spec_from_file_location("ss_script", "scripts/research/stack_search.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
firm, pay, lim = m._account(); cap, budget = lim["own_daily_cap_usd"], lim["stop_budget_usd"]

FR = sorted(d for d in Path("results/studies/stack_search").glob("20261126T12[45]*Z-*") if (d / "frames_report.json").exists())
reps = sorted(((json.loads((d / "frames_report.json").read_text(encoding="utf-8")), d) for d in FR), key=lambda x: x[0]["window"]["start"])[:NW]
eng = [Path(r["train_run"]) / "entry_walk" / "engines.json" for r, _ in reps]
fwd = sp.forward_candles(eng, "XAUUSD", sp.train_cutoff(date(2026, 8, 21)))
g, cost, cal = geometry(), cost_model("XAUUSD"), calendar_for_instrument("XAUUSD")
naive = lambda t: _utc(t).replace(tzinfo=None)

out, check = [], []
for wi, ((rep, d), e) in enumerate(zip(reps, eng)):
    w = rep["window"]; start, end = date.fromisoformat(w["start"]), date.fromisoformat(w["end"])
    L = sp.load_window_rows(e, start, end, "XAUUSD", forward=fwd)
    for T in ss.TRIGGER_TFS:
        fr = pd.read_parquet(d / f"frame_{T}.parquet")
        av = pd.to_datetime(fr["avail"]); av = av.dt.tz_localize(None) if av.dt.tz is not None else av
        av = av.to_numpy("datetime64[ns]"); fm = fr["FM-054"].to_numpy(float)
        rows, bars = L[T]; last = len(bars) - 1; seen = set()
        for r in rows:
            if r["arm"] != STACK_ARM or r["horizon"] != ss.HORIZON[T] or r["geometry"] != ss.CRT_GEOMETRY:
                continue
            key = (str(bars[r["entry_row"]].timestamp), r["direction"])
            if key in seen:
                continue
            seen.add(key)
            t0 = naive(bars[r["entry_row"]].timestamp)
            pos = np.searchsorted(av, np.datetime64(t0 + timedelta(minutes=MIN[T])), side="right") - 1
            b = fm[pos] if pos >= 0 else np.nan
            sgn = 1.0 if r["direction"] == "long" else -1.0
            fut = bars[r["entry_row"] + 1: r["entry_row"] + 1 + r["horizon"]]
            if len(fut) < r["horizon"]:
                continue
            risk = abs(r["entry"] - r["sl"])
            rec = {"T": T, "w": wi, "entry_ts": t0, "direction": r["direction"],
                   "agree": (b == sgn) if np.isfinite(b) else None}
            for name, (pf, tf) in RULES.items():
                o = multi_tp_walk(r["entry"], r["direction"], r["sl"], r["tp1"], r["tp2"], fut,
                                  partial_fraction=pf, tie_break=TIE_BREAK_PRODUCTION, trail_fraction=tf,
                                  max_forward=r["horizon"], adverse_fill=_CLOSE_ONLY_FILL, entry_index=r["entry_row"])
                xb = bars[min(r["entry_row"] + int(o.duration_candles), last)]
                nights = swap_nights(cal, cost, bars[r["entry_row"]].timestamp, xb.timestamp)
                c = cost.cost_r(r["entry"], risk, exit_kind=o.exit_kind, direction=r["direction"], nights_held=nights)
                rec[f"{name}_y"], rec[f"{name}_c"], rec[f"{name}_x"] = o.rr_gross - c, c, naive(xb.timestamp)
                rec[f"{name}_mfe"] = o.mfe / risk
            check.append(abs(rec["R0_y"] - r["y_net"]))
            out.append(rec)
    print(f"window {wi + 1} done, trades so far {len(out)}", flush=True)

D = pd.DataFrame(out)
print(f"\nR0 reproduces stored y_net: max |diff| {max(check):.2e}, share > 1e-6: {np.mean(np.array(check) > 1e-6):.3f}")
print("FM-054 agree share:", D.agree.value_counts(dropna=False).to_dict())
print("mean MFE_R (R0 walk) agree vs disagree:", D.groupby("agree").R0_mfe.mean().round(3).to_dict())

def worlds(trades, n, seed):
    r = random.Random(seed); by = defaultdict(list)
    for t in trades: by[firm.day(t[0])].append(t)
    days = sorted(by)
    for _ in range(n):
        order = r.sample(days, len(days)); o = []
        for slot, src in zip(days, order):
            sh = timedelta(days=(slot - src).days); o += [(a + sh, c + sh, x) for a, c, x in by[src]]
        yield sorted(o)

res = []
for sub, S in (("all", D), ("agree", D[D.agree == True]), ("disagree", D[D.agree == False])):
    for name in RULES:
        f = S.assign(base_y=S["R0_y"]).rename(columns={f"{name}_y": "y_net", f"{name}_c": "cost_r", f"{name}_x": "exit_ts"})[
            ["entry_ts", "exit_ts", "y_net", "cost_r", "base_y"]]
        f = ss.one_at_a_time(f.sort_values("entry_ts").reset_index(drop=True))
        gain = f.y_net - f.base_y; dm = gain.groupby(f.entry_ts.dt.date).sum(); k = len(dm)
        se = dm.std(ddof=1) * np.sqrt(k) / len(f)
        tr = [(a.to_pydatetime(), c.to_pydatetime(), u) for a, c, u in ss.payout_trades(f, budget)]
        p1, fund, paid = Counter(), 0, 0
        for wld in worlds(tr, N, 7):
            p1[_trial(firm, _rows(wld), own_daily_cap_usd=cap, stop_budget_usd=budget)[0]] += 1
            p = payout_path(firm, pay, wld, own_daily_cap_usd=cap, stop_budget_usd=budget, data_end=max(c for _, c, _ in wld))
            fund += bool(p["reached_funded"])
            paid += any(c["status"] == "PAID" for c in ((p["funded"] or {}).get("payouts") or []))
        z = gain.mean() / se if se > 0 else np.nan
        row = dict(subset=sub, rule=name, n=len(f), meanR=f.y_net.mean(), gain=gain.mean(), se=se, z=z,
                   win=(f.y_net > 0).mean(), p1=p1["PASS"] / N, daily=p1["DAILY_BREACH"] / N, funded=fund / N, payout=paid / N)
        res.append(row); print({k2: (round(v, 4) if isinstance(v, float) else v) for k2, v in row.items()}, flush=True)
pd.DataFrame(res).to_csv(Path(__file__).with_suffix(".csv"), index=False)
