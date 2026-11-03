"""
backtest_lab_api.py
===================
Read API + launch preparation behind the dashboard's Backtest Lab page
(``ui_kits/crt_dashboard/page5_backtests.jsx``).

Every number is computed from ONE backtest run's own artifacts
(``<INSTR>_trades.csv`` + ``<INSTR>_summary.json`` + the run's config dump),
optionally filtered to a date period. Nothing is synthesized: a value the run
did not record is returned as ``None`` and labelled, never defaulted.

Launch: ``prepare_launch`` cuts a dated window of the instrument's canonical
M15 corpus (start pulled back by the warmup and aligned down to the HTF count
grid) and writes it with a ``.parent.json`` lineage sidecar, so the window
inherits the parent's declared clock (clock_registry._inherit_from_parent).
The caller starts ``backtest.v2`` on it through the existing JobManager.

Display/report constants below are UI-tooling limits (how many Monte Carlo
paths to draw, when to call a sample small), not trading behaviour.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from src.control_plane.dashboard_api import (
    ACTIVE_VERSION_FILE,
    LOGS_DIR,
    PROD_CONFIG_DIR,
    REPO_ROOT,
    _iter_run_dirs,
    _read_json,
    _resolve_run,
    _safe_float,
    _session_bucket_ui,
    _volatility_regime_label,
)

MC_PATHS = 1000            # bootstrap paths drawn per request
MC_SEED = 20261029         # fixed seed -> the same run always gives the same percentiles
MIN_SAMPLE = 30            # below this many trades the MC / per-window stats are flagged
LONG_PERIOD_WARN_DAYS = 183  # launches longer than ~6 months write hundreds of MB of logs
MODEL_SETS = ("calibrated", "static")   # backtest_v2 --scorer choices (backtest_v2.py:5193)
SLICES_DIR = REPO_ROOT / "data" / "slices"
CONFIG_DUMPS_DIR = LOGS_DIR / "config_dumps"

_RANGE_RE = re.compile(r"__(\d{8})\.\.(\d{8})")
_STOP_EXITS = ("STOPPED", "TP1_BE_STOP")


# ── small helpers ─────────────────────────────────────────────────────────────

def active_version() -> str | None:
    try:
        return ACTIVE_VERSION_FILE.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def corpus_path(instrument: str) -> Path | None:
    """The instrument's canonical M15 corpus file (first that exists)."""
    for p in (REPO_ROOT / "data" / "mt5" / f"{instrument}_M15.csv",
              REPO_ROOT / "data" / f"{instrument}_M15.csv"):
        if p.exists():
            return p
    return None


def _parse_day(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d")
    except ValueError:
        return None


def _edge_timestamps(path: Path) -> tuple[str, str] | None:
    """First/last ``timestamp`` in a run's events.jsonl (reads only the file's two ends)."""
    try:
        with open(path, "rb") as f:
            head = f.readline()
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 4096))
            tail = [ln for ln in f.read().splitlines() if ln.strip()][-1]
        a, b = json.loads(head).get("timestamp"), json.loads(tail).get("timestamp")
        return (a[:10], b[:10]) if a and b else None
    except (OSError, ValueError, IndexError, AttributeError):
        return None


def _walked_range(run) -> tuple[tuple[str, str], str] | tuple[None, None]:
    """(first_day, last_day) the run walked, and where that came from."""
    m = _RANGE_RE.search(run.run_dir.name)
    if m:
        a, b = m.group(1), m.group(2)
        return (f"{a[:4]}-{a[4:6]}-{a[6:]}", f"{b[:4]}-{b[4:6]}-{b[6:]}"), "run folder name"
    if run.events_path.exists():
        edges = _edge_timestamps(run.events_path)
        if edges:
            return edges, "first/last event in events.jsonl"
    return None, None


def _config_dump(instrument: str, summary: dict) -> tuple[dict | None, str | None]:
    """The run's own config dump (logs/config_dumps/<INSTR>_<summary.run_id>_config.json)."""
    rid = summary.get("run_id")
    if not rid:
        return None, None
    p = CONFIG_DUMPS_DIR / f"{instrument}_{rid}_config.json"
    data = _read_json(p) if p.exists() else None
    return (data if isinstance(data, dict) else None), (str(p.relative_to(REPO_ROOT)) if data else None)


def _load_trades(path: Path) -> list[dict]:
    rows: list[dict] = []
    if not path.exists():
        return rows
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "trade_id":    r.get("trade_id", ""),
                "opened_at":   r.get("opened_at", ""),
                "closed_at":   r.get("closed_at", ""),
                "direction":   (r.get("direction") or "").upper(),
                "entry_fill":  _safe_float(r.get("entry_fill")),
                "exit_fill":   _safe_float(r.get("exit_fill")),
                "sl":          _safe_float(r.get("sl")),
                "tp1":         _safe_float(r.get("tp1")),
                "tp2":         _safe_float(r.get("tp2")),
                "r":           _safe_float(r.get("pnl_rr_net"), 0.0) or 0.0,
                "r_raw":       _safe_float(r.get("pnl_rr_raw")),
                "exit_reason": r.get("exit_reason", ""),
                "session":     _session_bucket_ui(r.get("session")) or "other",
                "regime":      _volatility_regime_label(r.get("volatility_regime")) or "UNKNOWN",
                "duration":    _safe_float(r.get("duration_candles")),
                "capital_before": _safe_float(r.get("capital_before")),
                "capital_after":  _safe_float(r.get("capital_after")),
            })
    rows.sort(key=lambda t: t["opened_at"])
    return rows


def _group_stats(trades: list[dict]) -> dict[str, Any]:
    rs = [t["r"] for t in trades]
    n = len(rs)
    gw = sum(r for r in rs if r > 0)
    gl = abs(sum(r for r in rs if r < 0))
    wins = sum(1 for r in rs if r > 0)
    return {
        "trades": n,
        "wins": wins,
        "win_rate_pct": round(wins / n * 100, 2) if n else None,
        "profit_factor": round(gw / gl, 4) if gl > 0 else None,
        "sum_r": round(sum(rs), 4),
        "avg_r": round(sum(rs) / n, 4) if n else None,
    }


def _breakdown(trades: list[dict], key: str) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for t in trades:
        groups.setdefault(t[key] or "—", []).append(t)
    return [{"key": k, **_group_stats(v)} for k, v in sorted(groups.items())]


def _equity_and_dd(rs: list[float]) -> tuple[list[float], list[float], float]:
    cum, peak, eq, dd, max_dd = 0.0, 0.0, [], [], 0.0
    for r in rs:
        cum += r
        peak = max(peak, cum)
        eq.append(round(cum, 4))
        dd.append(round(cum - peak, 4))
        max_dd = max(max_dd, peak - cum)
    return eq, dd, round(max_dd, 4)


def _windows(trades: list[dict], start: datetime, end: datetime) -> tuple[str, list[dict]]:
    """Calendar windows over the period: years if ~2y+, quarters if >= 6 months, else months."""
    span = (end - start).days
    if span >= 700:   # a "2-year" run walks 729-730 days; don't fall back to quarters for it
        unit, keyf = "year", (lambda d: d[:4])
    elif span >= 183:
        unit, keyf = "quarter", (lambda d: f"{d[:4]}-Q{(int(d[5:7]) - 1) // 3 + 1}")
    else:
        unit, keyf = "month", (lambda d: d[:7])
    keys: list[str] = []
    cur = datetime(start.year, start.month, 1)
    while cur <= end:
        k = keyf(cur.strftime("%Y-%m-%d"))
        if k not in keys:
            keys.append(k)
        cur = (cur.replace(day=28) + timedelta(days=4)).replace(day=1)
    groups: dict[str, list[dict]] = {k: [] for k in keys}
    for t in trades:
        k = keyf(t["opened_at"][:10])
        groups.setdefault(k, []).append(t)
    rows, cum = [], 0.0
    for k in sorted(groups):
        s = _group_stats(groups[k])
        cum += s["sum_r"]
        rows.append({"window": k, **s, "cum_r_end": round(cum, 4)})
    return unit, rows


def _monte_carlo(rs: list[float]) -> dict[str, Any]:
    n = len(rs)
    if n == 0:
        return {"paths": 0, "n_trades": 0, "insufficient": True, "final_r": [], "max_dd_r": []}
    rng = random.Random(MC_SEED)
    finals, dds = [], []
    for _ in range(MC_PATHS):
        draw = [rs[rng.randrange(n)] for _ in range(n)]
        _, _, mdd = _equity_and_dd(draw)
        finals.append(sum(draw))
        dds.append(mdd)
    finals.sort()
    dds.sort()

    def pct(xs: list[float], q: float) -> float:
        return round(xs[min(len(xs) - 1, int(q * len(xs)))], 4)

    qs = (("5th", 0.05), ("25th", 0.25), ("50th", 0.50), ("75th", 0.75), ("95th", 0.95))
    return {
        "paths": MC_PATHS, "seed": MC_SEED, "n_trades": n,
        "insufficient": n < MIN_SAMPLE,
        "final_r": [{"pct": lbl, "value": pct(finals, q)} for lbl, q in qs],
        # Same-tail pairing: the "5th" row is the bad tail for BOTH columns (low final R,
        # large drawdown = the 95th drawdown percentile), so each row reads as one scenario.
        "max_dd_r": [{"pct": lbl, "value": pct(dds, 1 - q)} for lbl, q in qs],
        "p_final_below_zero": round(sum(1 for f in finals if f < 0) / MC_PATHS, 4),
    }


def _monthly_grid(trades: list[dict]) -> list[dict]:
    cells: dict[int, list[float | None]] = {}
    for t in trades:
        d = t["opened_at"]
        if len(d) < 7 or not d[:4].isdigit():  # structural: YYYY-MM parse
            continue
        y, m = int(d[:4]), int(d[5:7])
        row = cells.setdefault(y, [None] * 12)
        row[m - 1] = round((row[m - 1] or 0.0) + t["r"], 4)
    return [{"year": y, "cells": cells[y]} for y in sorted(cells, reverse=True)]


# ── options ───────────────────────────────────────────────────────────────────

_CORPUS_INFO_CACHE: dict[tuple[str, float], dict] = {}


def _corpus_info(instrument: str) -> dict | None:
    """Rows + canonical-UTC first/last bar of the instrument's corpus (cached on mtime)."""
    cp = corpus_path(instrument)
    if cp is None:
        return None
    rel = str(cp.relative_to(REPO_ROOT)).replace("\\", "/")
    key = (str(cp), cp.stat().st_mtime)
    if key in _CORPUS_INFO_CACHE:
        return _CORPUS_INFO_CACHE[key]
    try:
        from data_ingestion.corpus_store import load as _corpus_load
        df = _corpus_load(cp, instrument, sequence_check=False).frame()
        info = {"path": rel, "rows": int(len(df)),
                "first_utc": str(df["timestamp"].iloc[0]), "last_utc": str(df["timestamp"].iloc[-1])}
    except Exception as exc:  # surfaced, not swallowed: the launch form shows it
        info = {"path": rel, "error": str(exc)}
    _CORPUS_INFO_CACHE[key] = info
    return info


def options_payload(instrument: str) -> dict[str, Any]:
    act = active_version()
    by_cfg: dict[str, int] = {}
    for r in _iter_run_dirs(instrument):
        s = _read_json(r.summary_path) if r.summary_path.exists() else None
        cv = (s or {}).get("config_version") if isinstance(s, dict) else None
        by_cfg[cv or "unrecorded"] = by_cfg.get(cv or "unrecorded", 0) + 1
    if act and act not in by_cfg:
        by_cfg[act] = 0
    strategies = [{"config_version": k, "n_runs": v, "launchable": k == act}
                  for k, v in sorted(by_cfg.items(), key=lambda kv: (kv[0] != act, kv[0]))]
    return {"instrument": instrument, "active_version": act, "strategies": strategies,
            "model_sets": list(MODEL_SETS), "corpus": _corpus_info(instrument),
            "long_period_warn_days": LONG_PERIOD_WARN_DAYS}


# ── run payload ───────────────────────────────────────────────────────────────

def lab_payload(instrument: str, run_id: str | None, start: str | None = None,
                end: str | None = None) -> dict[str, Any]:
    run = _resolve_run(instrument, run_id)
    if run is None:
        return {"ok": False, "instrument": instrument, "run_id": run_id,
                "error": "no backtest run found for this instrument/run_id"}
    summary = _read_json(run.summary_path) if run.summary_path.exists() else None
    summary = summary if isinstance(summary, dict) else {}
    all_trades = _load_trades(run.trades_path)
    from charts.recorded_run_evidence import recorded_clock, rejection_evidence
    clock = recorded_clock(run, summary)
    if clock.status == "RESOLVED":
        for trade in all_trades:
            for field in ("opened_at", "closed_at"):
                trade["source_" + field] = trade[field]
                trade[field] = clock.convert(trade[field])
    rejected_setups = rejection_evidence(run, clock)
    dump, dump_path = _config_dump(instrument, summary)
    bt_params = (dump or {}).get("backtest_params") or {}

    walked, walked_source = _walked_range(run)
    if walked is None and all_trades:
        walked = (all_trades[0]["opened_at"][:10], (all_trades[-1]["closed_at"] or all_trades[-1]["opened_at"])[:10])
        walked_source = "first/last trade (run recorded no bar range)"
    run_start = _parse_day(walked[0]) if walked else None
    run_end = _parse_day(walked[1]) if walked else None

    p_start = _parse_day(start) or run_start
    p_end = _parse_day(end) or run_end
    if p_start and p_end and p_start > p_end:
        return {"ok": False, "instrument": instrument, "run_id": run.run_id,
                "error": f"period start {start} is after end {end}"}
    filtered = bool(start or end)
    trades = [t for t in all_trades
              if (p_start is None or t["opened_at"][:10] >= p_start.strftime("%Y-%m-%d"))
              and (p_end is None or t["opened_at"][:10] <= p_end.strftime("%Y-%m-%d"))]

    rs = [t["r"] for t in trades]
    n = len(rs)
    eq, dd, max_dd = _equity_and_dd(rs)
    stats = _group_stats(trades)
    wins = [r for r in rs if r > 0]
    losses = [r for r in rs if r <= 0]
    streak_w = streak_l = cur_w = cur_l = 0
    for r in rs:
        if r > 0:
            cur_w, cur_l = cur_w + 1, 0
        else:
            cur_l, cur_w = cur_l + 1, 0
        streak_w, streak_l = max(streak_w, cur_w), max(streak_l, cur_l)
    mean = sum(rs) / n if n else None
    sd = math.sqrt(sum((r - mean) ** 2 for r in rs) / (n - 1)) if n >= 2 else None

    # CAGR from the account capital over the period's calendar span.
    cagr = None
    if trades and trades[0]["capital_before"] and trades[-1]["capital_after"] and p_start and p_end:
        days = max((p_end - p_start).days, 1)
        ratio = trades[-1]["capital_after"] / trades[0]["capital_before"]
        if ratio > 0:
            cagr = round((ratio ** (365.25 / days) - 1) * 100, 4)

    kpis = {
        "total_r": round(sum(rs), 4),
        "win_rate_pct": stats["win_rate_pct"],
        "profit_factor": stats["profit_factor"],
        "max_dd_r": max_dd,
        "cagr_pct": cagr,
        "sharpe_per_trade": round(mean / sd, 4) if (sd and mean is not None) else None,
        "expectancy_r": round(mean, 4) if mean is not None else None,
        "n_trades": n,
    }
    summary_kpis = None if filtered else {
        "total_r": summary.get("total_pnl_rr_net"),
        "win_rate_pct": round(summary["win_rate"] * 100, 2) if isinstance(summary.get("win_rate"), (int, float)) else None,
        "profit_factor": summary.get("profit_factor"),
        "max_dd_r": summary.get("max_drawdown_rr"),
        "annualized_return_pct": round(summary["annualized_return_pct"] * 100, 4)
            if isinstance(summary.get("annualized_return_pct"), (int, float)) else None,
        "n_trades": summary.get("approved_trades"),
    }

    wf_unit, wf_rows = (_windows(trades, p_start, p_end) if (p_start and p_end) else ("window", []))

    params_source = "run_config_dump" if dump else None
    params: dict[str, Any] = {}
    if dump:
        params = {"backtest": bt_params, "overrides": dump.get("overrides") or {},
                  "crt_engine": dump.get("crt_engine") or {}}
    else:
        cv = summary.get("config_version")
        cfg = _read_json(PROD_CONFIG_DIR / f"{cv}.json") if cv else None
        if isinstance(cfg, dict):
            params_source = f"configs/production/{cv}.json (run recorded no config dump)"
            params = {"backtest": cfg.get("backtest") or {}, "overrides": {}, "crt_engine": cfg.get("crt_engine") or {}}

    return {
        "ok": True,
        "instrument": instrument,
        "run_id": run.run_id,
        "run": {
            "config_version": summary.get("config_version"),
            "model_set": bt_params.get("scorer_mode"),
            "walked_range": list(walked) if walked else None,
            "walked_range_source": walked_source,
            "total_candles": summary.get("total_candles"),
            "total_setups": summary.get("total_setups"),
            "approved_trades": summary.get("approved_trades"),
            "rejected_trades": summary.get("rejected_trades"),
            "config_dump": dump_path,
            "launchable": summary.get("config_version") == active_version(),
        },
        "period": {"start": p_start.strftime("%Y-%m-%d") if p_start else None,
                   "end": p_end.strftime("%Y-%m-%d") if p_end else None,
                   "filtered": filtered, "trades_in_run": len(all_trades)},
        "kpis": kpis,
        "summary_kpis": summary_kpis,
        "recorded_clock": clock.describe(),
        "rejected_setups": rejected_setups,
        "small_sample": n < MIN_SAMPLE,
        "equity": [{"ts": t["opened_at"], "cum_r": e, "dd_r": d} for t, e, d in zip(trades, eq, dd)],
        "monthly": _monthly_grid(trades),
        "trades": [{k: v for k, v in t.items() if k not in ("capital_before",)} for t in trades],
        "stats": {
            "avg_win_r": round(sum(wins) / len(wins), 4) if wins else None,
            "avg_loss_r": round(sum(losses) / len(losses), 4) if losses else None,
            "max_win_streak": streak_w,
            "max_loss_streak": streak_l,
            "stop_exits": sum(1 for t in trades if t["exit_reason"] in _STOP_EXITS),
            "avg_duration_bars": round(sum(t["duration"] or 0 for t in trades) / n, 2) if n else None,
        },
        "breakdowns": {
            "session": _breakdown(trades, "session"),
            "direction": _breakdown(trades, "direction"),
            "exit_reason": _breakdown(trades, "exit_reason"),
            "regime": _breakdown(trades, "regime"),
        },
        "walk_forward": {"unit": wf_unit, "rows": wf_rows,
                         "note": "calendar windows of this one run's trades - not a re-fitted walk-forward"},
        "monte_carlo": _monte_carlo(rs),
        "funnel": {"state_distribution": summary.get("state_distribution") or {},
                   "rejection_reasons": rejected_setups["reason_counts"] if rejected_setups["status"] != "missing" else summary.get("rejection_reasons") or {},
                   "rejection_source": "events.jsonl" if rejected_setups["status"] != "missing" else "summary only; events unavailable",
                   "scope": "whole run (not period-filtered)"},
        "parameters": {"source": params_source, **params},
    }


# ── launch ────────────────────────────────────────────────────────────────────

class LaunchError(ValueError):
    """Launch request refused (bad period, non-launchable strategy, no corpus)."""


def prepare_launch(instrument: str, start: str, end: str, model_set: str,
                   strategy: str | None = None, out_dir: Path | None = None) -> dict[str, Any]:
    """Validate a launch request and write the dated corpus window it will run on.

    Returns the ``backtest.v2`` job args plus what was cut. Raises LaunchError on refusal.
    """
    act = active_version()
    if strategy and strategy != act:
        raise LaunchError(f"only the active config ({act}) can be backtested; backtest_v2 "
                          f"ignores --config, so {strategy} would silently run as {act}")
    if model_set not in MODEL_SETS:
        raise LaunchError(f"model set must be one of {MODEL_SETS}")
    d0, d1 = _parse_day(start), _parse_day(end)
    if d0 is None or d1 is None:
        raise LaunchError("period needs start and end dates (YYYY-MM-DD)")
    if d0 > d1:
        raise LaunchError("period start is after end")
    cp = corpus_path(instrument)
    if cp is None:
        raise LaunchError(f"no M15 corpus for {instrument} under data/mt5/ or data/")

    from config_layer.production_config import get_prod_section
    from config_layer.strict_config import require_all
    from data_ingestion.corpus_store import load as _corpus_load

    bt = require_all(get_prod_section("backtest"),
                     ("warmup_candles", "htf_candles_per_range", "htf_clock_basis"),
                     section_name="backtest", consumer="backtest_lab")
    warmup, htf = int(bt["warmup_candles"]), int(bt["htf_candles_per_range"])

    parent = _corpus_load(cp, instrument, sequence_check=False)
    df = parent.frame()
    day = df["timestamp"].astype(str).str.slice(0, 10)
    inside = ((day >= d0.strftime("%Y-%m-%d")) & (day <= d1.strftime("%Y-%m-%d"))).to_numpy().nonzero()[0]
    if len(inside) == 0:
        raise LaunchError(f"no {instrument} bars between {start} and {end} "
                          f"(corpus {df['timestamp'].iloc[0]} .. {df['timestamp'].iloc[-1]})")
    first, last = int(inside[0]), int(inside[-1])
    row0 = max(0, first - warmup)
    if str(bt["htf_clock_basis"]) == "count":
        # HTF periods count bars from the file's first row: start on the parent's grid
        # (select_window.py: an unaligned slice re-tiled every period, 0 of 2 trades).
        row0 = (row0 // htf) * htf
    kept = df.iloc[row0: last + 1].copy()
    out_rows = parent.to_source_rows(kept).reset_index(drop=True)

    out = Path(out_dir) if out_dir else SLICES_DIR
    out.mkdir(parents=True, exist_ok=True)
    # <SYM>_W<from>-to-<to>.csv: never matches the corpus gate's legacy <SYM>_M15* rewrite.
    path = out / f"{instrument}_W{d0:%Y-%m-%d}-to-{d1:%Y-%m-%d}-r{row0}.csv"
    out_rows.to_csv(path, index=False)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_suffix(".parent.json").write_text(json.dumps({
        "derived_from": parent.provenance(),
        "parent_dataset_id": parent.dataset_id,
        "derived_corpus_sha256": sha,
        "window_start_utc": str(kept["timestamp"].iloc[0]),
        "window_end_utc": str(kept["timestamp"].iloc[-1]),
        "selection_rule": (f"dashboard Backtest Lab period {start}..{end}; start pulled back "
                           f"{warmup} warmup bars and aligned down to the {htf}-bar HTF grid"),
        "clock_inherited_from": parent.sha256,
        "rows": int(len(out_rows)),
    }, indent=2, default=str), encoding="utf-8")

    days = (d1 - d0).days + 1
    warnings = []
    if days > LONG_PERIOD_WARN_DAYS:
        warnings.append(f"{days}-day period: full-length runs write hundreds of MB of logs")
    rel = str(path.relative_to(REPO_ROOT)).replace("\\", "/") if path.is_relative_to(REPO_ROOT) else str(path)
    return {
        # sweep_age/decay/threshold carry non-None registry defaults that would override the
        # config (backtest_v2.py:5222-5233); None keeps the run identical to a plain CLI run.
        "job_args": {"csv": rel, "instrument": instrument, "scorer": model_set,
                     "sweep_age": None, "decay": None, "threshold": None},
        "slice": {"path": rel, "rows": int(len(out_rows)), "sha256": sha,
                  "first_utc": str(kept["timestamp"].iloc[0]), "last_utc": str(kept["timestamp"].iloc[-1]),
                  "warmup_bars": first - row0, "period_days": days},
        "strategy": act,
        "warnings": warnings,
        "requested_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
