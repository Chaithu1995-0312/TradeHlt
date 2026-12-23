"""Preregistered forward test of ASIAN-CONT-XAUUSD-M30-V1: what counts, when it is judged, and the verdict.

Terms: docs/research/asian-continuation-xauusd-v1-forward/PREREGISTRATION.md. The verdict is computed
only from the paper run's events, only at the fixed numbers of trades, and only by the lower
confidence bound of the mean judged R. No account-challenge pass chance is used or reported.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

from config_layer.crt_engine_v2 import Candle
from research.asian_continuation import AsianContinuation

PACKAGE = "docs/research/asian-continuation-xauusd-v1-forward"

RUNNING, SUPPORTED, FUTILE = "RUNNING", "SUPPORTED", "STOPPED_FUTILE"
NOT_SUPPORTED, INSUFFICIENT = "NOT_SUPPORTED", "INSUFFICIENT"


def file_hash(path: Path) -> str:
    """SHA-256 with line endings normalised, so a Windows checkout gives the same hash."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def behaviour_hash(spec: dict) -> str:
    """Hash of the trades the rule takes on a fixed made-up series: catches a change in shared code."""
    rng, strategy = random.Random(20261222), AsianContinuation(spec)
    at, price, drift = datetime(2024, 1, 1), 2000.0, 0.0
    for _ in range(96 * 90):
        if at.weekday() < 5:
            if rng.random() < 0.05:
                drift = (-0.6, 0.0, 0.6)[int(rng.random() * 3)]
            close = round(price + drift + 3 * (rng.random() - 0.5), 2)
            strategy.on_candle(Candle(timestamp=at, open=price, high=round(max(price, close) + rng.random(), 2),
                                      low=round(min(price, close) - rng.random(), 2), close=close, volume=1.0, index=0))
            price = close
        at += timedelta(minutes=15)
    rows = [(t.signal_at.isoformat(), t.direction, t.exit_at.isoformat(), t.exit_kind, f"{t.net_r:.6f}")
            for t in strategy.trades]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def load_registration(root: Path, spec: dict) -> tuple[dict, dict]:
    """(terms, identity) after checking the lock. Any change to the rule, code, costs or terms raises."""
    freeze_path = Path(root) / PACKAGE / "freeze.json"
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    changed = [name for name, want in freeze["locked_files"].items() if file_hash(Path(root) / name) != want]
    if changed:
        raise ValueError(f"preregistered files changed: {changed}. A changed rule or test needs a new test id")
    if behaviour_hash(spec) != freeze["behaviour_sha256"]:
        raise ValueError("the rule no longer takes its preregistered trades: shared code changed its behaviour")
    terms = json.loads((Path(root) / PACKAGE / "test.json").read_text(encoding="utf-8"))
    return terms, {"test_id": terms["test_id"], "registration_sha256": file_hash(freeze_path)}


def judged_r(opened: dict, closed: dict, spec: dict, terms: dict) -> float:
    """Net R at the broker's recorded price plus the preregistered costs. An unknown result is a full stop-out."""
    c, sign = terms["judged_r_costs"], 1.0 if opened["side"] == "BUY" else -1.0
    known = closed["kind"] == "CLOSE"
    exit_price = closed["exit_price"] if known else opened["stop"]
    quoted = opened["bid"] is not None
    spread = max(opened["ask"] - opened["bid"], c["minimum_spread"]) if quoted else c["minimum_spread"]
    if sign > 0:                                  # a buy pays the spread at entry, a sell at exit
        fill, exit_spread = opened["ask"] if quoted else opened["entry"] + spread, 0.0
    else:
        fill, exit_spread = opened["bid"] if quoted else opened["entry"], spread
    cost = 2 * c["commission_per_leg"] + c["entry_slippage"] + exit_spread
    if not known or closed["exit_by"] != "TP_HIT":
        cost += c["stop_or_time_exit_slippage"]
    swap = spec["round_trip_cost"]["swap_long_per_night" if sign > 0 else "swap_short_per_night"]
    nights = closed["nights"] if known else 0.0
    return (sign * (exit_price - fill) - cost + swap * nights) / abs(opened["entry"] - opened["stop"])


def verdict(opened: dict, closed: dict, spec: dict, terms: dict, now: datetime) -> dict:
    """``opened`` / ``closed``: event rows by signal time. ``now``: naive UTC. The first final result stands."""
    window = sorted(k for k in opened if terms["start_signal_utc"] <= k < terms["end_signal_utc"])
    results, everything = [], []                  # everything also holds late entries
    for key in window:
        if key not in closed:
            break                                 # only the newest trade can still be open
        r = judged_r(opened[key], closed[key], spec, terms)
        everything.append(r)
        if opened[key]["phase"] == "live":
            results.append((r, len(everything)))
    status, looks = RUNNING, []
    for i, look in enumerate(terms["looks"]):
        n = look["trades"]
        if status != RUNNING or len(results) < n:
            break
        values = [r for r, _ in results[:n]]
        mean = sum(values) / n
        error = math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1) / n)
        lower = mean - look["z"] * error
        with_late = everything[:results[n - 1][1]]
        mean_with_late = sum(with_late) / len(with_late)
        if lower > 0 and mean_with_late > 0:
            status = SUPPORTED
        elif i == len(terms["looks"]) - 1:
            status = NOT_SUPPORTED
        elif mean <= look["futility_mean_r"]:
            status = FUTILE
        looks.append({"trades": n, "mean_r": round(mean, 4), "lower_bound_r": round(lower, 4),
                      "mean_r_with_late_entries": round(mean_with_late, 4), "result": status})
    if status == RUNNING and now.isoformat() >= terms["end_signal_utc"]:
        status = INSUFFICIENT
    rows = [opened[k] for k in window]
    live = [r for r in rows if r["phase"] == "live"]
    following = next((x["trades"] for x in terms["looks"] if x["trades"] > len(results)), None)
    return {
        "status": status, "counted_trades": len(results),
        "next_look_at_trades": following if status == RUNNING else None, "looks": looks,
        "late_entries_not_counted": len(rows) - len(live),
        "counted_without_a_size": sum(r["lots"] is None for r in live),
        "counted_as_full_loss_result_unknown": sum(closed.get(r["signal_at"], {}).get("kind") == "UNRESOLVED" for r in live),
        "counted_without_a_broker_quote": sum(r["bid"] is None for r in live),
    }
