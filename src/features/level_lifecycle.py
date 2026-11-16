"""MKT-L01 level lifecycle: the single implementation of ACTIVE -> SWEPT / BROKEN.

Contract (configs/formulas/concept_contracts.yaml MKT-L01 lifecycle, MKT-E01 rule):
  * a level is tested from its `available_at` bar on (inclusive);
  * only ACTIVE levels are tested;
  * GP-04 pierce-and-reject (SP-001 `swept_high` / `swept_low`, strict) ends it SWEPT and is one
    MKT-E01 event; a bar that sweeps two levels is two events;
  * otherwise GP-02 (close strictly beyond the level) ends it BROKEN;
  * the contract has no EXPIRED rule, so a level never expires here.

Used by the feature pipeline (batch), the live FeatureStore (one `step` per bar, state carried
across bars) and `semantics.market.events.level_lifecycle` (which wraps it). Pure: no config, no I/O.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

import numpy as np

from structure.predicates import swept_high, swept_low

UPPER = "UPPER"
LOWER = "LOWER"


@dataclass(frozen=True)
class BookLevel:
    key: int
    price: float
    side: str            # UPPER | LOWER
    formed_at: int
    available_at: int


@dataclass(frozen=True)
class StepResult:
    swept: tuple = ()    # keys of levels swept on this bar (one MKT-E01 event each), activation order
    broken: tuple = ()   # keys of levels broken on this bar

    def sides(self, book: "LevelBook") -> set:
        return {book.levels[k].side for k in self.swept}


@dataclass
class LevelBook:
    """Levels in their lifecycle. `add` a level when (or before) it is known; `step` once per bar,
    in bar order. Levels are activated in (available_at, insertion) order."""

    levels: list = field(default_factory=list)       # key -> BookLevel
    _pending: list = field(default_factory=list)     # keys not yet available
    _active: list = field(default_factory=list)      # keys ACTIVE, activation order
    ended: dict = field(default_factory=dict)        # key -> ("SWEPT" | "BROKEN", bar)

    def add(self, price: float, side: str, *, formed_at: int, available_at: int) -> int:
        if side not in (UPPER, LOWER):
            raise ValueError(f"LevelBook: side {side!r}")
        key = len(self.levels)
        self.levels.append(BookLevel(key, float(price), side, int(formed_at), int(available_at)))
        self._pending.append(key)
        self._pending.sort(key=lambda j: (self.levels[j].available_at, j))
        return key

    def step(self, i: int, high: float, low: float, close: float) -> StepResult:
        while self._pending and self.levels[self._pending[0]].available_at <= i:
            self._active.append(self._pending.pop(0))
        swept, broken, keep = [], [], []
        for j in self._active:
            lvl = self.levels[j]
            if lvl.side == UPPER:
                is_swept, is_broken = swept_high(high, close, lvl.price), close > lvl.price
            else:
                is_swept, is_broken = swept_low(low, close, lvl.price), close < lvl.price
            if is_swept:
                swept.append(j)
                self.ended[j] = ("SWEPT", i)
            elif is_broken:
                broken.append(j)
                self.ended[j] = ("BROKEN", i)
            else:
                keep.append(j)
        self._active = keep
        return StepResult(tuple(swept), tuple(broken))

    def active_prices(self, side: str) -> list:
        """Prices of the levels on `side` that are ACTIVE after the last `step`."""
        return [self.levels[j].price for j in self._active if self.levels[j].side == side]


@dataclass
class LiveSweepState:
    """Per-bar FM-090..093 for a caller that sees one bar at a time (the live FeatureStore). Carries
    the LevelBook, the per-side event window (W = feature_pipeline.double_sweep_window) and the
    last-event bar, so a truncated OHLC buffer never resets consumption. Same lifecycle as
    `swing_level_sweeps` (parity: tests/test_e01_sweep_semantics.py)."""

    k: int
    window: int
    book: LevelBook = field(default_factory=LevelBook)
    bar: int = -1
    last_event: int | None = None
    _up: list = field(default_factory=list)
    _down: list = field(default_factory=list)
    _nearest: tuple = (float("nan"), float("nan"))

    def nearest_active(self) -> tuple:
        """FM-140 / FM-141 (upper, lower) after the last `step`; NaN for a side with no ACTIVE level.
        Read BEFORE stepping a bar to get the levels known when that bar opened (the shift(1) the
        batch FM-025 distance uses). Carried state, so it never forgets a level the OHLC buffer
        has dropped (F-131)."""
        return self._nearest

    def step(self, highs: Sequence[float], lows: Sequence[float], close: float,
             swing_high: bool, swing_low: bool) -> dict:
        """`highs`/`lows` = the OHLC history ending at this bar (only the last k+1 are read);
        `swing_high`/`swing_low` = this bar's FC1-A causal publication flags."""
        self.bar += 1
        i, k = self.bar, self.k
        if len(highs) > k:
            if swing_high:
                self.book.add(highs[-1 - k], UPPER, formed_at=i - k, available_at=i)
            if swing_low:
                self.book.add(lows[-1 - k], LOWER, formed_at=i - k, available_at=i)
        sides = self.book.step(i, highs[-1], lows[-1], close).sides(self.book)
        up, down = UPPER in sides, LOWER in sides
        self._up = (self._up + [up])[-self.window:]
        self._down = (self._down + [down])[-self.window:]
        if up or down:
            self.last_event = i
        self._nearest = _nearest_of(self.book)
        return {
            "liquidity_sweep": 1.0 if up else (-1.0 if down else 0.0),           # FM-090
            "sweep_detected": 1.0 if (up or down) else 0.0,                       # FM-091
            "double_sweep": 1.0 if (any(self._up) and any(self._down)) else 0.0,  # FM-092
            "candles_since_sweep": 0.0 if self.last_event is None else float(i - self.last_event),  # FM-093
        }


def swing_level_sweeps(high: Sequence[float], low: Sequence[float], close: Sequence[float],
                       swing_high: Sequence[float], swing_low: Sequence[float], *, k: int,
                       return_observations: bool = False):
    """Per-bar MKT-E01 events on swing_pivot(k) levels, by side.

    `swing_high[i] == 1` means a pivot high formed at i-k is published at bar i (FC1-A causal), so
    the level is `high[i-k]` with available_at = i; the same for lows. Returns int8 arrays
    (up, down): 1 where at least one UPPER / LOWER level was swept on that bar.
    """
    h = np.asarray(high, dtype=float)
    lo = np.asarray(low, dtype=float)
    c = np.asarray(close, dtype=float)
    sh = np.asarray(swing_high)
    sl = np.asarray(swing_low)
    n = len(c)
    book = LevelBook()
    up = np.zeros(n, dtype=np.int8)
    down = np.zeros(n, dtype=np.int8)
    upper_overshoot = np.zeros(n, dtype=float)
    lower_overshoot = np.zeros(n, dtype=float)
    events = [[] for _ in range(n)]
    for i in range(n):
        _publish_swings(book, i, h, lo, sh, sl, k)
        result = book.step(i, h[i], lo[i], c[i])
        sides = result.sides(book)
        for key in result.swept:
            level = book.levels[key]
            amount = h[i] - level.price if level.side == UPPER else level.price - lo[i]
            target = upper_overshoot if level.side == UPPER else lower_overshoot
            target[i] = max(target[i], amount)
            events[i].append({"level_id": key, "side": level.side, "reference_price": level.price,
                              "overshoot_price": amount, "formed_at": level.formed_at,
                              "available_at": level.available_at, "consumed_at": i})
        up[i] = UPPER in sides
        down[i] = LOWER in sides
    if return_observations:
        return up, down, upper_overshoot, lower_overshoot, events
    return up, down


def _nearest_of(book: LevelBook) -> tuple:
    """Nearest ACTIVE level on each side: lowest upper price, highest lower price (NaN if none)."""
    ups, downs = book.active_prices(UPPER), book.active_prices(LOWER)
    return (min(ups) if ups else float("nan"), max(downs) if downs else float("nan"))


def _publish_swings(book: LevelBook, i: int, h, lo, sh, sl, k: int) -> None:
    """Add the swing_pivot(k) levels published at bar i (FC1-A: pivot at i-k, available at i)."""
    if sh[i] == 1 and i - k >= 0:
        book.add(h[i - k], UPPER, formed_at=i - k, available_at=i)
    if sl[i] == 1 and i - k >= 0:
        book.add(lo[i - k], LOWER, formed_at=i - k, available_at=i)


def nearest_active_levels(high: Sequence[float], low: Sequence[float], close: Sequence[float],
                          swing_high: Sequence[float], swing_low: Sequence[float], *, k: int):
    """FM-140 / FM-141: price of the nearest still-ACTIVE swing level on each side, per bar.

    Same book as `swing_level_sweeps` (swing_pivot(k) levels, MKT-L01 lifecycle), read after bar i
    is stepped, so a level swept or broken on bar i is already gone. An ACTIVE upper level is never
    below the close (a close above it breaks it), so the nearest upper level is the lowest active
    upper price; the nearest lower level is the highest active lower price. NaN when a side has no
    active level. Returns float64 arrays (upper, lower).
    """
    h = np.asarray(high, dtype=float)
    lo = np.asarray(low, dtype=float)
    c = np.asarray(close, dtype=float)
    sh = np.asarray(swing_high)
    sl = np.asarray(swing_low)
    n = len(c)
    book = LevelBook()
    upper = np.full(n, np.nan)
    lower = np.full(n, np.nan)
    for i in range(n):
        _publish_swings(book, i, h, lo, sh, sl, k)
        book.step(i, h[i], lo[i], c[i])
        upper[i], lower[i] = _nearest_of(book)
    return upper, lower
