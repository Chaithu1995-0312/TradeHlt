r"""day_open_trend_probe.py - DOT-20261129: long at the day open in a D1 uptrend, D1-sized exit, swap-matched control.

Pre-registration (owner-approved 2026-11-29: test period 2023-07..2024-11-19, horizon 480 bars, primary
comparison as written): docs/implementation_plan/day-open-d1-trend-long-prereg-2026-11-29.md. Tracked
one-shot PROBE; reuses `timing_flow_entry_probe.py` (corpus identity, account check, hashes) and
`buy_the_dip_probe.py` (point-in-time D1 table). Every run writes a manifest (script / reused / input
sha256, git commit) to results/studies/day_open_trend/<run>/.

  * entry: long at the close of the first M15 bar of each market day (17:00 New York calendar);
  * treated: the last COMPLETED D1 close > SMA50 of D1 closes; control: the other days (same bar, exit,
    horizon -> same swap schedule);
  * exit: `state_entry.walk.walk_all`, fixed_atr geometry with ``engine_atr`` = D1 ATR14 (stop 1x, TP2 2x
    from the active config), sl_first, horizon 480 M15 bars, active cost with swap per rollover;
  * D = mean net R treated - control; null = 1,000 circular rotations of the trend flag across market days
    (shift >= 20 days), one-sided p. PASS = p <= 0.05, treated > 0, treated one trade at a time > 0.

Periods: ``slice`` (train window 1, description), ``train`` (2024-11-21..2026-08-19, description only: the
idea was seen there, F-146), ``test`` (the ONE-SHOT test; refuses to run twice). The holdout is never read.

    venv\Scripts\python.exe scripts\research\day_open_trend_probe.py --period slice
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "src"))

SMA_PERIOD = 50
HORIZON = 480
ROTATIONS, MIN_SHIFT_DAYS, SEED, ALPHA = 1000, 20, 20261129, 0.05
TRAIN_START = pd.Timestamp("2024-11-21", tz="UTC")
TRAIN_END = pd.Timestamp("2026-08-20", tz="UTC")           # last train day 2026-08-19; holdout from 08-21
SLICE_END = pd.Timestamp("2025-02-21", tz="UTC")
OUT_ROOT = _ROOT / "results/studies/day_open_trend"


def _load(name: str, fname: str):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_rows(m15: pd.DataFrame, cal, btd) -> tuple[pd.DataFrame, dict]:
    from research.resample import bucket_floor
    from research.state_entry.extract import Bar, EntryUnit
    from research.state_entry.walk import ARM_SL_FIRST, GEOM_FIXED_ATR, walk_all
    from research.study.stack_walk import cost_model, geometry

    ts_naive = m15["ts"].dt.tz_convert("UTC").dt.tz_localize(None)
    bars = [Bar(timestamp=t.to_pydatetime(), open=o, high=h, low=lo, close=c, index=i)
            for i, (t, o, h, lo, c) in enumerate(zip(ts_naive, m15["open"], m15["high"], m15["low"], m15["close"]))]
    d1 = btd.htf_table(m15, "D1", SMA_PERIOD, cal)
    day = pd.Series([bucket_floor(t.to_pydatetime(), "D1", cal) for t in ts_naive])
    first = np.flatnonzero(np.r_[True, day.to_numpy()[1:] != day.to_numpy()[:-1]])
    decide = m15["ts"].iloc[first] + timedelta(minutes=15)
    iD = np.searchsorted(d1["avail"].to_numpy(), decide.to_numpy(), side="right") - 1
    ok = iD >= 0
    g = d1.iloc[np.clip(iD, 0, None)].reset_index(drop=True)
    if (ok & (g["avail"].to_numpy() > decide.to_numpy())).any():
        raise SystemExit("point-in-time violation: D1 bar read before availability")
    keep = ok & g["sma"].notna().to_numpy() & g["atr"].notna().to_numpy() & (g["atr"].to_numpy() > 0)
    days = pd.DataFrame({"entry_row": first[keep], "entry_ts": m15["ts"].iloc[first].to_numpy()[keep],
                         "d1_close": g["close"].to_numpy()[keep], "d1_sma": g["sma"].to_numpy()[keep],
                         "d1_atr": g["atr"].to_numpy()[keep], "d1_start": g["start"].to_numpy()[keep]})
    days["trend_up"] = days["d1_close"] > days["d1_sma"]
    units = [EntryUnit(entry_kind="DAY_OPEN", direction=d, entry_row=int(r.entry_row),
                       entry_price=bars[int(r.entry_row)].close, setup_sweep_row=int(r.entry_row),
                       sweep_row=int(r.entry_row), displacement_row=None, engine_atr=float(r.d1_atr),
                       event_ts=str(r.entry_ts)) for r in days.itertuples() for d in ("long", "short")]
    geo, cost = geometry(), cost_model("XAUUSD")
    rows, drops = walk_all(units, bars, geo, cost, horizons=(HORIZON,), arms=(ARM_SL_FIRST,),
                           geometries=(GEOM_FIXED_ATR,), calendar=cal)
    w = pd.DataFrame(rows)
    last = len(bars) - 1
    w["exit_ts"] = [pd.Timestamp(bars[min(int(r) + int(d), last)].timestamp).tz_localize("UTC")
                    for r, d in zip(w["entry_row"], w["duration"])]
    w["horizon_end_ts"] = [pd.Timestamp(bars[min(int(r) + HORIZON, last)].timestamp).tz_localize("UTC")
                           for r in w["entry_row"]]
    w["entry_ts"] = pd.to_datetime(w["entry_ts"], utc=True)
    w = w.merge(days[["entry_row", "trend_up", "d1_atr", "d1_close", "d1_sma", "d1_start"]], on="entry_row")
    # level audit: stop distance must be exactly the D1 ATR (fixed_sl_atr_mult x engine_atr)
    rep = {"market_days": len(days), "d1_bars": len(d1), "walk_drops": drops,
           "first_day": str(days["entry_ts"].min()), "geometry": geo.__dict__,
           "sl_over_d1_atr": [float((w["sl_atr"]).min()), float((w["sl_atr"]).max())],
           "atr_is_d1": bool(np.allclose(w["atr_abs"], w["d1_atr"]))}
    if not rep["atr_is_d1"]:
        raise SystemExit("walk did not use the D1 ATR")
    return w, rep


def rotation_p(flag: np.ndarray, y: np.ndarray, rng) -> tuple[float, float, list]:
    def diff(f):
        return float(y[f].mean() - y[~f].mean())
    d = diff(flag)
    n = len(flag)
    if n - 2 * MIN_SHIFT_DAYS < 1:
        return d, float("nan"), []
    nulls = [diff(np.roll(flag, int(rng.integers(MIN_SHIFT_DAYS, n - MIN_SHIFT_DAYS + 1)))) for _ in range(ROTATIONS)]
    p = (1 + sum(v >= d for v in nulls)) / (ROTATIONS + 1)
    return d, float(p), nulls


def summarize(sub: pd.DataFrame) -> dict:
    if sub.empty:
        return {"n": 0}
    return {"n": int(len(sub)), "mean_net_r": float(sub["y_net"].mean()), "mean_gross_r": float(sub["y_gross"].mean()),
            "mean_cost_r": float(sub["cost_r"].mean()), "mean_nights": float(sub["nights"].mean()),
            "se": float(sub["y_net"].std(ddof=1) / np.sqrt(len(sub))) if len(sub) > 1 else None,
            "exit_kind": sub["exit_kind"].value_counts(normalize=True).round(3).to_dict(),
            "outcome": sub["outcome"].value_counts(normalize=True).round(3).to_dict()}


def main(argv=None) -> int:
    tfe = _load("_tfe_probe", "timing_flow_entry_probe.py")
    btd = _load("_btd_probe", "buy_the_dip_probe.py")
    from features.market_calendar import calendar_for_instrument
    from core.firm_rules import payout_goal
    from research.study.stack_search import _payout_row, one_at_a_time, payout_trades

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--period", choices=("slice", "train", "test"), required=True)
    a = ap.parse_args(argv)
    if a.period == "test" and OUT_ROOT.exists() and any(p.name.endswith("-test") for p in OUT_ROOT.iterdir()):
        raise SystemExit("the one-shot test period has already been run: refusing a second look")
    t0 = datetime.now(timezone.utc)
    cal = calendar_for_instrument("XAUUSD")
    m15, src = btd.load_m15(tfe)
    w, rep = build_rows(m15, cal, btd)

    if a.period == "test":
        w = w[w["horizon_end_ts"] < TRAIN_START]            # every horizon ends before the train freeze
    else:
        end = SLICE_END if a.period == "slice" else TRAIN_END
        w = w[(w["entry_ts"] >= TRAIN_START) & (w["horizon_end_ts"] < end)]
    w = w.sort_values(["entry_ts", "direction"]).reset_index(drop=True)

    firm, pay, lim = tfe._account()
    rng = np.random.default_rng(SEED)
    out_rows = {}

    def side(direction: str, treated_col: np.ndarray) -> dict:
        s = w[w["direction"] == direction].reset_index(drop=True)
        flag = treated_col[w["direction"] == direction]
        d, p, nulls = rotation_p(flag, s["y_net"].to_numpy(float), rng)
        tr, ct = s[flag], s[~flag]
        res = {"D": d, "p": p, "null_q95": float(np.quantile(nulls, 0.95)) if nulls else None,
               "treated": summarize(tr), "control": summarize(ct), "all_days": summarize(s)}
        data_end = s["exit_ts"].max()
        for name, part in (("treated", tr), ("control", ct), ("all_days", s)):
            seq = one_at_a_time(part.sort_values("entry_ts").reset_index(drop=True))
            res[name]["seq_trades"] = int(len(seq))
            res[name]["seq_mean_net_r"] = float(seq["y_net"].mean()) if len(seq) else None
            tr_list = payout_trades(seq, lim["stop_budget_usd"])
            if tr_list:
                res[name]["payout"] = _payout_row(payout_goal(firm, pay, tr_list, own_daily_cap_usd=lim["own_daily_cap_usd"],
                                                             stop_budget_usd=lim["stop_budget_usd"], data_end=data_end))
        half = (tr["entry_ts"].dt.year.astype(str) + "H" + ((tr["entry_ts"].dt.month > 6) + 1).astype(str))
        res["treated_by_half_year"] = tr.groupby(half)["y_net"].agg(["count", "mean"]).round(3).to_dict("index")
        out_rows[direction] = s.assign(treated=flag)
        return res

    up = w["trend_up"].to_numpy(bool)
    long_res = side("long", up)
    short_res = side("short", ~up)          # mirror reference: short on D1-downtrend days
    lr = long_res
    verdict = None
    if a.period == "test":
        verdict = {"PASS": bool(lr["p"] <= ALPHA and lr["treated"]["mean_net_r"] > 0
                                and (lr["treated"]["seq_mean_net_r"] or 0) > 0),
                   "goal_bar_0_19": bool((lr["treated"]["seq_mean_net_r"] or 0) >= 0.19)}

    run = t0.strftime("%Y%m%dT%H%M%SZ") + "-" + a.period
    out = OUT_ROOT / run
    out.mkdir(parents=True, exist_ok=False)
    pd.concat([v.assign(side=k) for k, v in out_rows.items()]).to_csv(out / "rows.csv", index=False)
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=_ROOT, capture_output=True, text=True).stdout.strip()
    manifest = {"task": "DOT-20261129", "prereg": "docs/implementation_plan/day-open-d1-trend-long-prereg-2026-11-29.md",
                "period": a.period, "script": "scripts/research/day_open_trend_probe.py",
                "script_sha256": tfe._sha(Path(__file__)),
                "reused_sha256": {f: tfe._sha(Path(__file__).with_name(f))
                                  for f in ("timing_flow_entry_probe.py", "buy_the_dip_probe.py")},
                "git_commit": git, "started_utc": t0.isoformat(), "finished_utc": datetime.now(timezone.utc).isoformat(),
                "source": src, "build": rep, "entries_first": str(w["entry_ts"].min()), "entries_last": str(w["entry_ts"].max()),
                "horizon_end_last": str(w["horizon_end_ts"].max()), "rotations": ROTATIONS, "seed": SEED,
                "long_trend_up": long_res, "short_trend_down_reference": short_res, "verdict": verdict,
                "account": {"id": "D", **{k: lim[k] for k in ("own_daily_cap_usd", "stop_budget_usd")}},
                "holdout_read": False, "authority": "none (research probe)"}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"out": str(out.relative_to(_ROOT)), "build": rep, "entries": [manifest["entries_first"],
                      manifest["entries_last"], manifest["horizon_end_last"]], "verdict": verdict}, indent=1, default=str))
    for name, r in (("LONG in D1 uptrend", long_res), ("SHORT in D1 downtrend (reference)", short_res)):
        print(f"\n{name}: D={r['D']:+.3f}  p={r['p']:.4f}  null95={r['null_q95']}")
        for k in ("treated", "control", "all_days"):
            x = r[k]
            pay_ = x.get("payout", {})
            print(f"  {k:9s} n={x['n']:4d} net={x.get('mean_net_r', float('nan')):+.3f} gross={x.get('mean_gross_r', float('nan')):+.3f} "
                  f"cost={x.get('mean_cost_r', float('nan')):.3f} nights={x.get('mean_nights', float('nan')):.2f} "
                  f"seq n={x.get('seq_trades')} net={x.get('seq_mean_net_r')} p1={pay_.get('phase_1_pass_paths')}/{pay_.get('paths')} "
                  f"$20share={pay_.get('min_payout_path_share')} exits={x.get('exit_kind')}")
        print("  treated by half-year:", r["treated_by_half_year"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
