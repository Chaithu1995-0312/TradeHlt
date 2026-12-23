"""FM words for the parts of the 30-minute gold equation that had no FM id (owner 2026-12-24).

  FM-340 same_direction_run          candles in a row that closed the same way, with a sign
  FM-341 prior_day_breakout_signal   S: +1 buy, -1 sell, 0 no trade
  FM-342 swap_nights_held            nights charged while a trade is open (the triple day counts three)
  FM-343 booked_trade_cost           k: both legs plus the nights, price units
  FM-344 booked_net_r                R: result of one trade after k, in units of the stop distance

FM-345 to FM-348 (m, P, N, months) are produced by ``research.account_pass_equation``.

The rule itself is locked by its forward test and does not import this file. These words
restate it; tests/research/test_equation_words.py checks that both give the same signals and results.
Research only: nothing here places an order, and a registered word is not evidence of an edge.
"""
from __future__ import annotations

import math
from datetime import datetime
from typing import Mapping, Sequence


def same_direction_run(candles: Sequence) -> int:
    """FM-340: +n when the last n finished candles have close >= open, -n when they have close < open."""
    n = 0
    for c in reversed(candles):
        up = c.close >= c.open
        if n and up != (n > 0):
            break
        n += 1 if up else -1
    return n


def prior_day_breakout_signal(run: int, close: float, pdh: float, pdl: float, utc_hour: int, entry: Mapping) -> int:
    """FM-341: S. ``entry`` is the ``entry`` block of the frozen specification."""
    if not entry["utc_open_hour_from"] <= utc_hour < entry["utc_open_hour_before"]:
        return 0
    need = entry["same_direction_candles"]
    if run >= need and close > pdh:
        return 1
    if run <= -need and close < pdl:
        return -1
    return 0


def swap_nights_held(calendar, cost_model, opened_at: datetime, closed_at: datetime) -> float:
    """FM-342: sum of the broker's night weights over the market-day rollovers crossed."""
    from features.market_calendar import rollover_weekdays

    return float(sum(cost_model.swap_night_weight(d) for d in rollover_weekdays(calendar, opened_at, closed_at)))


def booked_trade_cost(cost_model, side: int, exit_order: str, nights: float) -> float:
    """FM-343: k = entry leg + exit leg - swap x nights. A swap the broker charges is negative, so it adds to k."""
    swap = 0.0
    if nights:
        swap = cost_model.swap_long_per_night if side > 0 else cost_model.swap_short_per_night
        if swap is None:
            raise ValueError("the overnight swap is not measured; a held night cannot be booked as free")
    return cost_model.entry_leg_price() + cost_model.exit_leg_price(exit_order) - swap * nights


def booked_net_r(side: int, entry: float, exit_price: float, stop: float, cost: float) -> float:
    """FM-344: R = (S x (X - Entry) - k) / |Entry - Stop|."""
    risk = abs(entry - stop)
    if side not in (1, -1) or not (math.isfinite(risk) and risk > 0):
        raise ValueError("needs a side of +1 or -1 and a stop away from the entry")
    return (side * (exit_price - entry) - cost) / risk
