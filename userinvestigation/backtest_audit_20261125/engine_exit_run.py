"""Engine-exit test (rules: ENGINE_EXIT_PROTOCOL.md). `parity` first; `pools` refuses unless parity passed.

Run from the repository root: venv\\Scripts\\python.exe userinvestigation\\backtest_audit_20261125\\engine_exit_run.py parity|pools
Research only; places no orders.
"""
import json
import sys
from datetime import date, timedelta, timezone
from pathlib import Path

sys.path.insert(0, "src")
import numpy as np
import pandas as pd

import config_layer.production_config as pc
import runtime.backtest_v2 as bt
from config_layer.crt_engine_v2 import Candle
from execution.primitives.costs import xau_measured_cost_model
from features.market_calendar import calendar_for_instrument
from research.bar_pipeline.config_scope import registry_version
from research.state_entry.engine_exit import stop_for, walk_engine_exit
from research.state_entry.extract import (EXECUTION_AT_APPROVAL, EXECUTION_LEGACY, bars_from_candles,
                                          extract_units, load_events, ts_key)
from research.state_entry.walk import atr_at
from research.study import stack_pooled as sp
from research.study.stack_engine import overrides_for
from research.study.stack_walk import horizons_for
from runtime.crt_bar_driver import CRTBarDriver

OUT = Path(__file__).resolve().parent
TFS = ("M15", "H1")
TF_MIN = {"M15": 15, "H1": 60}
FZ = json.load(open("results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V2/train_freeze.json"))
CAL = calendar_for_instrument("XAUUSD")
CM = xau_measured_cost_model()
SPEC = pc.get_prod_section("instrument_specs")["XAUUSD"]["round_trip_cost"]
SWAP = {"long": abs(SPEC["swap_long_per_night"]), "short": abs(SPEC["swap_short_per_night"])}
ORDER = {"TP2": "limit", "STOPPED": "stop"}


def utc(t):
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)


def engine_for(tf, scratch):
    """The CRTEngine the stack's `tf` run declared (active version + that timeframe's overrides)."""
    with registry_version(None) as version, pc.config_overrides(version, overrides_for(tf, scratch)):
        crt = pc.load_prod_config_from_registry(version, "XAUUSD")
        cfg = bt.BacktestConfig.from_prod_config(
            instrument="XAUUSD", pip_size=bt.MultiInstrumentRunner.INSTRUMENT_PIP.get("XAUUSD", 0.0001),
            crt_config=crt, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
        return CRTBarDriver.build_engine(cfg, crt), version


def nights(a, b):
    d, end, n = CAL.wall(utc(a)).date(), CAL.wall(utc(b)).date(), 0.0
    while d < end:
        if d.weekday() < 5:
            n += 3.0 if d.weekday() == 2 else 1.0
        d += timedelta(days=1)
    return n


def load():
    files = [Path(r["dir"]) / "entry_walk" / "engines.json" for r in FZ["train_runs"]]
    forward = sp.forward_candles(files, "XAUUSD", sp.train_cutoff(date.fromisoformat(FZ["holdout_window"]["start"])))
    out = {}
    for tf in TFS:
        fwd = [Candle(timestamp=utc(c.timestamp), open=float(c.open), high=float(c.high), low=float(c.low),
                      close=float(c.close), volume=float(c.volume), index=i) for i, c in enumerate(forward[tf])]
        pos = {ts_key(c.timestamp): i for i, c in enumerate(fwd)}
        windows = []
        for f, run in zip(files, FZ["train_runs"]):
            e = json.loads(f.read_text(encoding="utf-8"))[tf]
            bars = bars_from_candles(bt.CandleLoader(e["bars_path"], "XAUUSD", timeframe=tf).stream())
            units, _ = extract_units(load_events(Path(e["events_path"])), bars)
            windows.append((run, bars, units))
        out[tf] = (fwd, pos, windows)
    return out


def price(engine, fwd, pos_map, bars, unit, anchor):
    """One unit through engine_exit. Returns (result or None, drop reason, atr)."""
    atr = unit.engine_atr or atr_at(bars, unit.entry_row)
    if not atr > 0:
        return None, "no_atr", atr
    sl = stop_for(unit, bars, atr, engine.config.sl_atr_buffer, anchor)
    if sl is None:
        return None, "stop_not_on_losing_side", atr
    key = ts_key(bars[unit.entry_row].timestamp)
    if key not in pos_map:
        return None, "entry_bar_not_in_train_bars", atr
    p = pos_map[key]
    if p + 1 >= len(fwd):
        return None, "no_forward_bar", atr
    if abs(fwd[p].close - bars[unit.entry_row].close) > 1e-9:
        raise ValueError(f"window and train bars disagree at {key}")
    origin = None if unit.displacement_row is None else bars[unit.displacement_row].open
    res = walk_engine_exit(engine, fwd, p, direction=unit.direction, entry=unit.entry_price, sl=sl,
                           entry_atr=atr, displacement_origin=origin)
    return res, None, atr


def parity(data, engine):
    """The booked engine trades re-priced through engine_exit, plus the anchor formula on approval bars."""
    ledger = pd.read_csv(OUT / "ledger_trades.csv")
    fwd, pos_map, windows = data["M15"]
    rows, anchor_rows = [], []
    for run, bars, units in windows:
        for u in units:
            if u.entry_kind == EXECUTION_AT_APPROVAL:
                atr = u.engine_atr or atr_at(bars, u.entry_row)
                row = u.sweep_row
                sign = 1.0 if u.direction == "long" else -1.0
                wick = bars[row].low if sign > 0 else bars[row].high
                anchor_rows.append(abs((wick - sign * engine.config.sl_atr_buffer * atr) - u.engine_levels[0]))
    for _, t in ledger.iterrows():
        opened = ts_key(str(t.opened_at))
        found = [(run, bars, u) for run, bars, units in windows for u in units
                 if u.entry_kind == EXECUTION_AT_APPROVAL and ts_key(bars[u.entry_row].timestamp) == opened]
        if not found:
            rows.append({"opened_at": opened, "match": False, "why": "no approval unit"})
            continue
        _, bars, u = found[0]
        res, why, _ = price(engine, fwd, pos_map, bars, u, engine.executor.sl_anchor)
        if res is None:
            rows.append({"opened_at": opened, "match": False, "why": why})
            continue
        sign = 1.0 if u.direction == "long" else -1.0
        order = ORDER.get(res["exit_reason"], "market")
        ledger_raw_exit = t.exit_fill + sign * CM.exit_leg_price(t.exit_order)
        checks = {
            "reason": res["exit_reason"] == t.exit_reason,
            "closed_at": ts_key(fwd[res["exit_pos"]].timestamp) == ts_key(str(t.closed_at)),
            "entry": abs(u.entry_price - t.entry_raw) < 0.006,
            "sl": abs(res["sl"] - t.sl) < 0.006,
            "tp2": abs(res["tp2"] - t.tp2) < 0.02,
            "exit_price": abs(res["exit_price"] - ledger_raw_exit) < 0.006,
            "gross_r": abs(res["gross_r"] - t.pnl_r_gross) < 0.003,
            "exit_order": order == t.exit_order,
        }
        rows.append({"opened_at": opened, "match": all(checks.values()), "reason": res["exit_reason"],
                     "ledger_reason": t.exit_reason, "gross_r": round(res["gross_r"], 4),
                     "ledger_gross_r": t.pnl_r_gross, "failed": ",".join(k for k, v in checks.items() if not v)})
    table = pd.DataFrame(rows)
    print(table.to_string(index=False))
    summary = {"ledger_trades": len(ledger), "matched": int(table.match.sum()),
               "approval_units": len(anchor_rows),
               "anchor_formula_max_abs_diff": float(max(anchor_rows)),
               "passed": bool(table.match.all()) and len(table) == len(ledger)}
    print(json.dumps(summary, indent=2))
    (OUT / "engine_exit_parity.json").write_text(json.dumps({**summary, "rows": rows}, indent=2, default=str),
                                                 encoding="utf-8")
    return summary


def pool_rows(data, tf, engine):
    """The audit pool (one row per window+timeframe+bar+direction, first kind kept), EXECUTION_LEGACY removed."""
    fwd, pos_map, windows = data[tf]
    day_h = {"M15": 96, "H1": 24}[tf]
    assert day_h in horizons_for(tf)
    rows, drops = [], {}
    for wi, (run, bars, units) in enumerate(windows):
        d0, d1 = date.fromisoformat(run["start"]), date.fromisoformat(run["end"])
        seen = set()
        for u in units:
            ts = utc(bars[u.entry_row].timestamp)
            if u.entry_kind == EXECUTION_LEGACY or not d0 <= ts.date() <= d1:
                continue
            key = (ts, u.direction)
            if key in seen:
                continue
            seen.add(key)
            for stop_name, anchor in (("engine", engine.executor.sl_anchor), ("research", "displacement")):
                use = anchor
                if stop_name == "research" and u.displacement_row is None:
                    use = "sweep_extreme"                       # the research rule for rows without displacement
                res, why, _ = price(engine, fwd, pos_map, bars, u, use)
                if res is None:
                    drops[f"{stop_name}:{why}"] = drops.get(f"{stop_name}:{why}", 0) + 1
                    continue
                close_ts = utc(fwd[res["exit_pos"]].timestamp)
                n = nights(ts, close_ts)
                cost = (CM.entry_leg_price() + CM.exit_leg_price(ORDER.get(res["exit_reason"], "market")))
                rows.append({
                    "tf": tf, "stop": stop_name, "window": wi, "day": str(ts.date()), "entry_ts": ts,
                    "exit_ts": close_ts, "kind": u.entry_kind, "direction": u.direction,
                    "reason": res["exit_reason"], "gapped": res["gapped"], "refloored": res["refloored"],
                    "bars_held": res["bars_held"], "risk": res["risk"], "gross": res["gross_r"],
                    "cost_r": cost / res["risk"], "swap_r": n * SWAP[u.direction] / res["risk"]})
    frame = pd.DataFrame(rows)
    frame["net"] = frame.gross - frame.cost_r - frame.swap_r
    return frame, drops


def interval(frame, level, seed=20261125, runs=10000):
    g = frame.groupby(["window", "day"]).net.agg(["sum", "count"]).to_numpy(float)
    if len(g) < 2:
        return float("nan"), float("nan"), len(g)
    idx = np.random.default_rng(seed).integers(0, len(g), (runs, len(g)))
    means = g[idx, 0].sum(1) / g[idx, 1].sum(1)
    tail = (1.0 - level) / 2.0
    lo, hi = np.quantile(means, [tail, 1.0 - tail])
    return float(lo), float(hi), len(g)


def describe(frame):
    x = frame.net.to_numpy(float)
    wins, losses = x[x > 0], x[x <= 0]
    lo95, hi95, days = interval(frame, 0.95)
    lo975, hi975, _ = interval(frame, 0.975)
    by_window = frame.groupby("window").net.mean()
    return {"n": len(x), "days": days, "win": round(len(wins) / len(x), 4),
            "avg_win": round(float(wins.mean()), 4) if len(wins) else 0.0,
            "avg_loss": round(float(-losses.mean()), 4) if len(losses) else 0.0,
            "gross": round(float(frame.gross.mean()), 4), "cost": round(float(frame.cost_r.mean()), 4),
            "swap": round(float(frame.swap_r.mean()), 4), "net": round(float(x.mean()), 4),
            "ci95": [round(lo95, 4), round(hi95, 4)], "ci975": [round(lo975, 4), round(hi975, 4)],
            "windows_positive": f"{int((by_window > 0).sum())}/{len(by_window)}",
            "worst": round(float(x.min()), 2)}


def one_at_a_time(frame):
    keep, free = [], None
    for i, o, c in zip(frame.index, frame.entry_ts, frame.exit_ts):
        if free is None or o > free:
            keep.append(i)
            free = c
    return frame.loc[keep]


def pools(data, engines):
    state = json.loads((OUT / "engine_exit_parity.json").read_text(encoding="utf-8"))
    if not state["passed"]:
        raise SystemExit("parity has not passed; no pool number is read")
    report, frames = {}, []
    for tf in TFS:
        frame, drops = pool_rows(data, tf, engines[tf])
        frames.append(frame)
        report[tf] = {"drops": drops}
        for stop_name in ("engine", "research"):
            d = frame[frame.stop == stop_name].sort_values("entry_ts")
            block = {"all": describe(d), "one_at_a_time": describe(one_at_a_time(d)),
                     "exit_reasons": d.reason.value_counts().to_dict(),
                     "gapped_stops": int(d.gapped.sum()), "refloored": int(d.refloored.sum()),
                     "by_kind": {k: describe(v) for k, v in d.groupby("kind")},
                     "by_reason_mean_net": d.groupby("reason").net.mean().round(4).to_dict(),
                     "median_bars_held": float(d.bars_held.median()),
                     "held_longer_than_1_day": round(float((d.bars_held > 1440 / TF_MIN[tf]).mean()), 4)}
            report[tf][stop_name] = block
        report[tf]["PASS"] = bool(report[tf]["engine"]["all"]["ci975"][0] > 0)
    pd.concat(frames).to_csv(OUT / "engine_exit_pool.csv", index=False)
    (OUT / "engine_exit_pools.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    mode = sys.argv[1]
    data = load()
    scratch = (OUT / "_engine_trace_unused").resolve()
    engines = {}
    for tf in TFS:
        engines[tf], version = engine_for(tf, scratch)
        e = engines[tf]
        print(tf, version, "anchor", e.executor.sl_anchor, "tp1_partial", e.executor.tp1_partial,
              "intrabar", e.intrabar_exits, "ttl", e.trade_ttl_candles, "entry", e.entry_semantics,
              "kill", e.config.displacement_origin_kill_enabled)
        assert version == FZ["active_version"], "stack runs used a different version"
    if mode == "parity":
        parity(data, engines["M15"])
    else:
        pools(data, engines)
