"""engine.py — turns signals into trades. The only place an entry is filled.

A signal on candle i enters at the OPEN of candle i+1. Exits come from the repository's one candle walker
(`walk_prices`), which returns both outcomes when a candle touches stop and target. One trade is open at
a time.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping, Optional, Sequence

import numpy as np

from execution.primitives.costs import EXIT_ORDER_LIMIT, EXIT_ORDER_MARKET, EXIT_ORDER_STOP
from execution.primitives.forward_walk import AdverseFill, walk_prices
from features.market_calendar import get_calendar, rollover_weekdays

from .contracts import BacktestInput, Trade

_EXIT_ORDER = {"SL_HIT": EXIT_ORDER_STOP, "TP_HIT": EXIT_ORDER_LIMIT, "TIMEOUT": EXIT_ORDER_MARKET}


@dataclass(frozen=True)
class Signals:
    """One rule over all candles. Values at i may use candles 0..i only."""

    side: np.ndarray             # +1 buy, -1 sell, 0 nothing
    stop_distance: np.ndarray    # price units, > 0 wherever side is not 0
    target_r: float | np.ndarray  # target distance / stop distance; one per candle when the target is a price

    def target_at(self) -> np.ndarray:
        """The target of every candle, whichever way it was given."""
        return np.broadcast_to(np.asarray(self.target_r, float), len(self.side))


@dataclass(frozen=True)
class Booked:
    signal_index: int
    exit_index: int
    net_r: float
    trade: Trade                 # fold and rule are filled in by the harness


#: family(candles, names) -> {rule name: Signals}. `names` limits the work to those rules; None = all.
Family = Callable[[Sequence, Optional[Sequence[str]]], Mapping[str, Signals]]


def net_r(trade: Trade, inp: BacktestInput, *, optimistic: bool = False, slippage_bps: Optional[float] = None) -> float:
    cost = inp.costs.at_price(trade.entry, inp.instrument, slippage_bps)
    gross, kind = ((trade.optimistic_gross_r, trade.optimistic_exit_kind) if optimistic
                   else (trade.gross_r, trade.exit_kind))
    swap = inp.costs.swap_long_per_night if trade.direction == "long" else inp.costs.swap_short_per_night
    paid = cost.entry_leg_price() + cost.exit_leg_price(_EXIT_ORDER[kind]) + swap * trade.swap_nights
    return gross - paid / trade.stop_distance


class Engine:
    def __init__(self, candles: Sequence, inp: BacktestInput):
        if any(c.index != i for i, c in enumerate(candles)):
            raise ValueError("candle.index must be the candle's position")
        self.candles, self.inp = candles, inp
        self.allowed = np.array([inp.session.allows(c.timestamp) for c in candles])
        self._calendar = get_calendar(inp.calendar)
        self._walked: dict[tuple, Optional[Booked]] = {}     # rules in a family repeat entries; walk each once

    def check(self, name: str, s: Signals) -> None:
        n = len(self.candles)
        if len(s.side) != n or len(s.stop_distance) != n:
            raise ValueError(f"{name}: signals must have one value per candle")
        on = np.asarray(s.side) != 0
        if not np.isin(s.side, (-1, 0, 1)).all():
            raise ValueError(f"{name}: side must be -1, 0 or +1")
        stops = np.asarray(s.stop_distance, float)[on]
        if np.ndim(s.target_r) and len(s.target_r) != n:
            raise ValueError(f"{name}: signals must have one value per candle")
        targets = s.target_at()[on]
        if not (np.isfinite(stops) & (stops > 0)).all() or not (np.isfinite(targets) & (targets > 0)).all():
            raise ValueError(f"{name}: stop_distance and target_r must be positive where there is a signal")

    def book(self, s: Signals, start: int, stop: int) -> tuple[list["Booked"], int]:
        """Trades whose signal candle is in [start, stop), and how many were still open when the data ended."""
        booked, free_from, target = [], start, s.target_at()
        for i in (np.flatnonzero((np.asarray(s.side[start:stop]) != 0) & self.allowed[start:stop]) + start).tolist():
            if i < free_from:
                continue
            key = (i, int(s.side[i]), float(s.stop_distance[i]), float(target[i]))
            if key not in self._walked:
                self._walked[key] = self._walk(*key)
            trade = self._walked[key]
            if trade is None:
                return booked, 1      # nothing later can start while this one is open
            booked.append(trade)
            free_from = trade.exit_index + 1
        return booked, 0

    def _walk(self, i: int, side: int, stop_distance: float, target_r: float) -> Optional["Booked"]:
        hold = self.inp.session.max_hold_candles
        first = i + self.inp.entry_offset
        ahead = self.candles[first:first + hold]
        if not ahead:
            return None
        entry, direction = ahead[0].open, "long" if side > 0 else "short"
        walk = walk_prices(direction, entry, entry - side * stop_distance, entry + side * stop_distance * target_r,
                           ahead, entry_index=i, risk_distance=stop_distance, max_forward=hold,
                           adverse_fill=AdverseFill(), tie_break="observable_only")
        out = walk.outcome
        if out.outcome == "TIMEOUT" and len(ahead) < hold:
            return None
        last = ahead[out.duration_candles - 1]
        low, high = out.rr_band if out.ambiguous else (out.rr_achieved, out.rr_achieved)
        costs = self.inp.costs.at_price(entry, self.inp.instrument)
        trade = Trade(
            fold=0, rule="", direction=direction, signal_at=self.candles[i].timestamp, entry_at=ahead[0].timestamp,
            exit_at=last.timestamp, entry=entry, stop_distance=stop_distance, exit_kind=out.outcome,
            gross_r=low, optimistic_gross_r=high,
            optimistic_exit_kind="TP_HIT" if out.ambiguous else out.outcome, ambiguous=out.ambiguous,
            swap_nights=sum(costs.swap_night_weight(d)
                            for d in rollover_weekdays(self._calendar, ahead[0].timestamp, last.timestamp)),
            risk_ratio=self.inp.sizing.size_for(stop_distance).risk_ratio)
        return Booked(i, last.index, net_r(trade, self.inp), trade)
