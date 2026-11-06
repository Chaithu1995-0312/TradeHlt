"""Matched controls for one research-route study (EPIC-87 / STORY-87.11, pre-registration blocker B1).

A strategy cell's result is read next to two controls, both defined by Program 12 (`timeframe_ladder.controls`)
and reused here rather than re-implemented:

- random-entry: 100 seeds (20261005 + i). Each seed gives every trade of the cell a random start bar inside the
  evaluated window and marks it to the close after the same holding length, with the same R unit and direction.
  The cell's mean net R is placed in that distribution (percent of seeds strictly below it);
- every-bar same-side: the same side entered on every evaluated bar with the cell's median holding length and its
  median stop distance as a share of price; the figure is the mean R over those entries.

Both are the Program 12 passive-drift definition: close-to-close, no stop, no target, no cost. The cell's own figure
is NET R with stops and costs, so the comparison is conservative against the strategy. This is the gold-drift guard:
earlier gold rules beat nothing once the passive side was subtracted.

Information only. The controls do not change the route's holdout rule and grant no authority (CLAUDE.md 6.5).
A cell with no trades, or a window too short for the holding length, is reported UNAVAILABLE/NO_TRADES with the
reason; it is never reported as a zero.
"""
from __future__ import annotations

import math
import statistics

from research.timeframe_ladder.controls import (
    N_RANDOM_SEEDS, RANDOM_SEED0, passive_drift_r, percentile_rank, random_entry_means, random_seeds,
)

SCHEMA = "route_controls_v1"
BASIS = ("Program 12 passive drift: close-to-close in R units, no stop, no target, no cost. The cell's figure is "
         "net R with stops and costs, so the comparison is conservative against the strategy.")
AUTHORITY = "information only; does not change the holdout rule and earns no authority"


def _side(direction: str) -> str:
    if direction not in ("LONG", "SHORT"):
        raise ValueError(f"direction must be LONG or SHORT, got {direction!r}")
    return direction.lower()


def _unavailable(status: str, reason: str, *, trades: int) -> dict:
    return {"schema": SCHEMA, "status": status, "reason": reason, "strategy": {"trades": trades},
            "random_entry": None, "every_bar_same_side": None, "basis": BASIS, "authority": AUTHORITY}


def compute(trades: list, closes: list, *, direction: str, first_position: int | None) -> dict:
    """Controls for one cell.

    `trades` are the report's booked trades (they carry the decision/exit positions, the raw entry and the booked
    stop); `closes` is the close of every bar the positions index; `first_position` is the first evaluated bar, so
    nothing before the evaluated window is ever drawn.
    """
    side = _side(direction)
    if not trades:
        return _unavailable("NO_TRADES", "the cell booked no trades, so there is nothing to match", trades=0)
    if first_position is None:
        return _unavailable("UNAVAILABLE", "no bar was evaluated", trades=len(trades))
    rows = []
    for trade in trades:
        entry, stop = float(trade["entry_price_raw"]), float(trade["effective_stop_price"])
        opened, closed = int(trade["candle_open"]), int(trade["candle_close"])
        risk = abs(entry - stop)
        if not (risk > 0 and math.isfinite(risk)) or closed < opened or closed >= len(closes):
            return _unavailable("UNAVAILABLE", f"trade {trade.get('trade_id')} has no usable entry/stop/exit bars",
                                trades=len(trades))
        rows.append({"entry": entry, "risk": risk, "holding": closed - opened, "net_r": float(trade["pnl_rr_net"]),
                     "passive_r": passive_drift_r(entry, float(closes[closed]), risk, side)})
    window = [float(c) for c in closes[first_position:]]
    mean_net = math.fsum(r["net_r"] for r in rows) / len(rows)
    strategy = {"trades": len(rows), "mean_net_r": mean_net,
                "mean_passive_r_same_entries": math.fsum(r["passive_r"] for r in rows) / len(rows),
                "mean_net_minus_passive_r": math.fsum(r["net_r"] - r["passive_r"] for r in rows) / len(rows)}
    templates = [{"direction": side, "holding": r["holding"], "risk": r["risk"]} for r in rows]
    try:
        means = sorted(random_entry_means(window, templates, random_seeds()))
    except ValueError as exc:
        return {**_unavailable("UNAVAILABLE", f"random-entry control: {exc}", trades=len(rows)), "strategy": strategy}
    random_entry = {"n_seeds": N_RANDOM_SEEDS, "seed_first": RANDOM_SEED0, "seed_last": RANDOM_SEED0 + N_RANDOM_SEEDS - 1,
                    "mean": math.fsum(means) / len(means), "p05": means[int(0.05 * (len(means) - 1))],
                    "p95": means[int(0.95 * (len(means) - 1))],
                    "strategy_percentile": percentile_rank(mean_net, means)}
    holding = int(statistics.median(r["holding"] for r in rows))
    risk_fraction = statistics.median(r["risk"] / r["entry"] for r in rows)
    starts = range(0, len(window) - holding)
    if not len(starts):
        return {**_unavailable("UNAVAILABLE", "every-bar control: the window is shorter than the holding length",
                               trades=len(rows)), "strategy": strategy, "random_entry": random_entry}
    drift = [passive_drift_r(window[s], window[s + holding], risk_fraction * window[s], side) for s in starts]
    every_bar = {"holding_bars": holding, "risk_fraction_of_price": risk_fraction, "n_entries": len(drift),
                 "mean_r": math.fsum(drift) / len(drift)}
    return {"schema": SCHEMA, "status": "COMPLETED", "reason": None, "strategy": strategy, "random_entry": random_entry,
            "every_bar_same_side": every_bar, "basis": BASIS, "authority": AUTHORITY}
