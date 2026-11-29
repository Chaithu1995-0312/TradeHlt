r"""timing_flow_entry_probe.py - TFE-20261129: gold daily-timing-flow entries vs the every-bar entry.

Pre-registration (owner-approved 2026-11-29, rules frozen):
docs/implementation_plan/timing-flow-entry-prereg-2026-11-29.md. One-shot PROBE (owner: "throwaway is
fine but it needs to be tracked"): git-tracked, every run writes a manifest with this file's sha256, the git
commit and every input's sha256 to results/studies/timing_flow_entry/<run>/.

Six variants = {LO 08:00, AM 10:30, PM 15:00 Europe/London} x {WITH, FADE} the 60-minute pre-event move.
Entry at the close of the M15 bar that ENDS at the event (bar open stamp = T - 15 min, UTC, F-120).
Outcome = the every-bar row with that entry_ts and direction from the 7 V4 `stack_search` frames runs
(same sl_first walk, fixed_atr 1x/2x geometry, 96-bar horizon, active cost) -> no new walk or bar loop.
Test pieces reused from `research.study.stack_search` / `stack_staged` (F-140 / F-141). Train only: the
frames runs are the train freeze; the reserved holdout is never read. M15 only (owner 2026-11-29: this
hypothesis has no higher-timeframe context). Research only; no production authority (CLAUDE.md 6.5).

    venv\Scripts\python.exe scripts\research\timing_flow_entry_probe.py --windows 1      # slice
    venv\Scripts\python.exe scripts\research\timing_flow_entry_probe.py --windows 1-7    # full + null
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "src"))

FRAMES_RUNS = (  # the 7 V4 train windows, in date order (window 1 = 2024-11-21..2025-02-20)
    "20261126T124817Z-9178dc", "20261126T124903Z-e2723d", "20261126T124949Z-c603fc", "20261126T125047Z-ac34c5",
    "20261126T125135Z-a4aa44", "20261126T125223Z-6b35d6", "20261126T125311Z-4fd014")
CORPUS = "data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv"
CORPUS_SHA256 = "af115c901c8cb22ba987cedf0956a2ad7e09f87c61c7e289004ccb45182b684e"
HOLDOUT_START = pd.Timestamp("2026-08-21", tz="UTC")
LONDON = ZoneInfo("Europe/London")
EVENTS = {"LO": (8, 0), "AM": (10, 30), "PM": (15, 0)}     # local Europe/London
MODES = ("WITH", "FADE")
SIGNAL_MIN = 60
N_MIN, MIN_DAYS = 30, 20
ROTATIONS, SEED, NULL_ALPHA, MIN_SHIFT_DAYS = 200, 20261129, 0.10, 5.0
BAR = pd.Timedelta(minutes=15)
OUT_ROOT = _ROOT / "results/studies/timing_flow_entry"


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _windows_arg(s: str) -> list[int]:
    a, _, b = s.partition("-")
    lo, hi = int(a), int(b or a)
    if not 1 <= lo <= hi <= len(FRAMES_RUNS):
        raise SystemExit(f"--windows must be within 1-{len(FRAMES_RUNS)}")
    return list(range(lo, hi + 1))


def load_every_bar(windows: list[int]) -> tuple[pd.DataFrame, dict]:
    frames, inputs = [], {}
    for w in windows:
        p = _ROOT / "results/studies/stack_search" / FRAMES_RUNS[w - 1] / "every_bar_M15.parquet"
        d = pd.read_parquet(p)
        d["entry_ts"] = pd.to_datetime(d["entry_ts"], utc=True)
        d["exit_ts"] = pd.to_datetime(d["exit_ts"], utc=True)
        d["window"] = w
        frames.append(d)
        inputs[str(p.relative_to(_ROOT))] = _sha(p)
    eb = pd.concat(frames, ignore_index=True)
    if (eb["entry_ts"] >= HOLDOUT_START).any() or (eb["exit_ts"] >= HOLDOUT_START).any():
        raise SystemExit("every-bar rows reach the reserved holdout: refusing")
    base = eb.groupby(["window", "direction"])["y_net"].transform("mean")
    eb["x"] = eb["y_net"] - base
    return eb.sort_values(["window", "direction", "entry_ts"]).reset_index(drop=True), inputs


def load_closes() -> tuple[pd.Series, dict]:
    from data_ingestion import corpus_store
    c = corpus_store.load(CORPUS, "XAUUSD", "M15", sequence_check=False)
    if c.sha256 != CORPUS_SHA256:
        raise SystemExit(f"corpus sha256 {c.sha256} != the frames runs' {CORPUS_SHA256}")
    f = c.frame()
    ts = pd.to_datetime(f["timestamp"], utc=True)
    s = pd.Series(f["close"].astype(float).to_numpy(), index=ts)
    s = s[s.index < HOLDOUT_START]                       # the holdout is never read past this point
    return s[~s.index.duplicated(keep="first")], {"corpus": CORPUS, "corpus_sha256": c.sha256,
                                                   "clock_id": getattr(c.clock, "clock_id", None)}


def event_entries(eb: pd.DataFrame, close: pd.Series) -> tuple[pd.DataFrame, dict]:
    """One row per (event, trading day): entry bar open stamp, pre-event move sign."""
    stamps = pd.DatetimeIndex(eb["entry_ts"].unique()).sort_values()
    if not (stamps.minute % 15 == 0).all() or (stamps.second != 0).any():
        raise SystemExit("every-bar entry_ts is not on the M15 open grid")
    missing = (~stamps.isin(close.index)).sum()
    if missing:
        raise SystemExit(f"{missing} every-bar entry stamps are not corpus bars (clock mismatch)")
    end_local = (stamps + BAR).tz_convert(LONDON)
    rows, skipped = [], {}
    for ev, (hh, mm) in EVENTS.items():
        hit = stamps[(end_local.hour == hh) & (end_local.minute == mm)]
        days = end_local.normalize().unique()
        sk = {"no_event_bar": int(len(days) - len(hit)), "no_signal_bar": 0, "flat": 0}
        for ts in hit:
            prev = ts - pd.Timedelta(minutes=SIGNAL_MIN)
            if prev not in close.index:
                sk["no_signal_bar"] += 1
                continue
            pre = close[ts] - close[prev]
            if pre == 0:
                sk["flat"] += 1
                continue
            rows.append({"event": ev, "entry_ts": ts, "pre_sign": 1 if pre > 0 else -1})
        skipped[ev] = sk | {"event_bars": int(len(hit)), "local_days": int(len(days))}
    return pd.DataFrame(rows), skipped


def select(eb: pd.DataFrame, ev: pd.DataFrame) -> dict[str, pd.DataFrame]:
    key = eb.set_index(["entry_ts", "direction"])
    out = {}
    for e in EVENTS:
        sub = ev[ev["event"] == e]
        for mode in MODES:
            sign = sub["pre_sign"] if mode == "WITH" else -sub["pre_sign"]
            d = np.where(sign > 0, "long", "short")
            idx = pd.MultiIndex.from_arrays([sub["entry_ts"], d], names=["entry_ts", "direction"])
            r = key.reindex(idx).reset_index()
            if r["y_net"].isna().any():
                raise SystemExit(f"{e}_{mode}: {int(r['y_net'].isna().sum())} entries have no every-bar row")
            out[f"{e}_{mode}"] = r.sort_values("entry_ts").reset_index(drop=True)
    return out


def score(sel: pd.DataFrame, xcol: str = "x") -> dict:
    from research.study.stack_search import _cluster_test, _window_rule
    day = sel["entry_ts"].dt.tz_convert("UTC").dt.normalize()
    g = sel.assign(day=day).groupby(["window", "day"])[xcol].agg(["count", "sum"])
    n, mean, p, G = _cluster_test(g["count"].to_numpy()[None, :], g["sum"].to_numpy()[None, :], N_MIN, MIN_DAYS)
    gw = sel.groupby("window")[xcol].agg(["count", "sum"]).reindex(range(1, 8), fill_value=0)
    ok, cnt = _window_rule(gw["count"].to_numpy()[None, :], gw["sum"].to_numpy()[None, :])
    return {"n": int(n[0]), "days": int(G[0]), "mean_excess_r": float(mean[0]), "p": float(p[0]),
            "window_rule": bool(ok[0]), "windows_traded": int(cnt[0])}


def null_bar(eb: pd.DataFrame, ev: pd.DataFrame, rotations: int) -> dict:
    """Rotate every-bar excess within (window, direction) by >= MIN_SHIFT_DAYS of wall clock, re-score all 6
    variants on the same entry times and directions; bar = NULL_ALPHA quantile of the best positive-mean p."""
    from research.study.stack_staged import min_row_shift
    rng = np.random.default_rng(SEED)
    groups = [(k, g.index.to_numpy(), g["entry_ts"]) for k, g in eb.groupby(["window", "direction"], sort=True)]
    shifts_min = {k: min_row_shift(ts, MIN_SHIFT_DAYS) for k, _, ts in groups}
    best, infeasible = [], 0
    x = eb["x"].to_numpy()
    for _ in range(rotations):
        xr = np.empty_like(x)
        for k, ix, _ts in groups:
            m, lo = len(ix), shifts_min[k]
            if m - 2 * lo < 1:
                infeasible += 1
                xr[ix] = x[ix]
                continue
            s = int(rng.integers(lo, m - lo + 1))
            xr[ix] = np.roll(x[ix], s)
        ebr = eb.assign(x=xr)
        ps = [r["p"] for r in (score(s) for s in select(ebr, ev).values())
              if r["mean_excess_r"] > 0 and np.isfinite(r["p"])]
        best.append(min(ps) if ps else 1.0)
    b = np.asarray(best)
    return {"rotations": rotations, "seed": SEED, "bar": float(np.quantile(b, NULL_ALPHA)),
            "q05": float(np.quantile(b, 0.05)), "q50": float(np.quantile(b, 0.50)),
            "infeasible_group_rotations": infeasible}


def confirm_and_pay(sel: pd.DataFrame, firm, pay, lim, data_end) -> dict:
    from core.firm_rules import payout_goal
    from research.study.stack_search import _payout_row, _test, one_at_a_time, payout_trades
    seq = one_at_a_time(sel)
    x = seq["x"].to_numpy(float)
    mean, p = _test(len(x), x.sum(), (x * x).sum(), N_MIN)
    row = {"seq_trades": len(seq), "seq_mean_excess_r": float(mean), "seq_p": float(p),
           "seq_mean_net_r": float(seq["y_net"].mean()) if len(seq) else None}
    trades = payout_trades(seq, lim["stop_budget_usd"])
    if trades:
        row.update(_payout_row(payout_goal(firm, pay, trades, own_daily_cap_usd=lim["own_daily_cap_usd"],
                                           stop_budget_usd=lim["stop_budget_usd"], data_end=data_end)))
    return row


def _account():
    spec = importlib.util.spec_from_file_location("_stack_search_script", Path(__file__).with_name("stack_search.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod._account()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--windows", default="1", help="1-based train windows, e.g. 1 or 1-7")
    ap.add_argument("--rotations", type=int, default=ROTATIONS)
    a = ap.parse_args(argv)
    wins = _windows_arg(a.windows)
    t0 = datetime.now(timezone.utc)
    eb, inputs = load_every_bar(wins)
    close, src = load_closes()
    ev, skipped = event_entries(eb, close)
    sels = select(eb, ev)
    firm, pay, lim = _account()
    data_end = eb["exit_ts"].max()

    baseline = {d: float(eb.loc[eb.direction == d, "y_net"].mean()) for d in ("long", "short")}
    base_seq = {}
    for d in ("long", "short"):   # the every-bar comparison under the same one-at-a-time + payout rule
        b = eb[eb.direction == d].sort_values("entry_ts").reset_index(drop=True)
        base_seq[d] = confirm_and_pay(b, firm, pay, lim, data_end)

    nb = null_bar(eb, ev, a.rotations) if len(wins) == len(FRAMES_RUNS) else None
    res = []
    for name, s in sels.items():
        r = {"variant": name, **score(s), "mean_net_r": float(s["y_net"].mean()),
             "long_share": float((s["direction"] == "long").mean()), **confirm_and_pay(s, firm, pay, lim, data_end)}
        if nb is not None:
            r["passes"] = bool(r["mean_excess_r"] > 0 and r["p"] <= nb["bar"] and r["window_rule"]
                               and r["seq_mean_excess_r"] > 0 and r["seq_p"] <= nb["bar"])
        res.append(r)

    run = t0.strftime("%Y%m%dT%H%M%SZ") + "-w" + a.windows.replace("-", "to")
    out = OUT_ROOT / run
    out.mkdir(parents=True, exist_ok=False)
    pd.DataFrame(res).to_csv(out / "variants.csv", index=False)
    pd.concat([s.assign(variant=k) for k, s in sels.items()]).to_csv(out / "entries.csv", index=False)
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=_ROOT, capture_output=True, text=True).stdout.strip()
    manifest = {"task": "TFE-20261129", "prereg": "docs/implementation_plan/timing-flow-entry-prereg-2026-11-29.md",
                "script": "scripts/research/timing_flow_entry_probe.py", "script_sha256": _sha(Path(__file__)),
                "git_commit": git, "argv": sys.argv[1:], "windows": wins, "started_utc": t0.isoformat(),
                "finished_utc": datetime.now(timezone.utc).isoformat(), "inputs": inputs, "source": src,
                "rows_every_bar": len(eb), "baseline_mean_net_r": baseline, "baseline_seq": base_seq,
                "skipped": skipped, "null": nb, "account": {"id": "D", **{k: lim[k] for k in
                                                                       ("own_daily_cap_usd", "stop_budget_usd")}},
                "variants": res, "holdout_read": False, "authority": "none (research probe)"}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"out": str(out.relative_to(_ROOT)), "baseline": baseline, "null": nb, "skipped": skipped},
                     indent=1, default=str))
    print(pd.DataFrame(res)[[c for c in ("variant", "n", "days", "mean_net_r", "mean_excess_r", "p", "window_rule",
                                         "seq_trades", "seq_mean_net_r", "seq_p", "phase_1_pass_paths",
                                         "min_payout_path_share", "passes") if c in res[0]]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
