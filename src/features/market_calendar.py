"""
market_calendar.py — the MARKET calendar contract (CH-corpus-clock-contract-v1, 2026-10-08).

Canonical timestamps are UTC. Day/week/higher-timeframe boundaries, day-of-week, PDH/PDL and the
weekly range are CALENDAR concepts: they depend on where the market's trading day starts, not on
which broker produced a corpus. A calendar is declared once per asset class in
`configs/data_provenance/market_calendar.json` as an IANA `timezone` + `day_start` ("the market day
starts at this local time"), and maps UTC to the *calendar wall time* whose 00:00 starts the day:

    wall = local(timezone) + ((24h - day_start) mod 24h)

For `fx_metals` (day closes 17:00 America/New_York) that wall time is the grid the MT5 servers'
own stamps already used, so H4/D1/W1 buckets, PDH/PDL and ISO weeks are unchanged by the move of
`Candle.timestamp` to UTC. DST comes from the IANA zone only; no stored offset exists.

Broker timestamp timezone and trading-session/calendar timezone are SEPARATE concepts: nothing here
reads a clock id or a broker. The calendar for a corpus is selected by its INSTRUMENT.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Optional

from data_ingestion.clock_contract import (
    ClockDef, from_utc_scalar, from_utc_series, to_utc_scalar, to_utc_series,
)

CALENDAR_RELPATH = "configs/data_provenance/market_calendar.json"
_REPO_ROOT = Path(__file__).resolve().parents[2]


_WEEKDAYS = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5, "Sun": 6}


@dataclass(frozen=True)
class Closures:
    """Declared market closures, in CALENDAR-WALL time (the wall whose 00:00 starts the market day).

    A bar whose open falls inside a closure is not expected to exist, so a gap that is exactly a
    declared closure is not a data gap (SB-03). No holiday list is kept: a holiday early close or a
    missing mid-session bar is a gap.
    """
    daily_start: "time | None" = None
    daily_end: "time | None" = None
    closed_weekdays: tuple = ()          # wall weekdays, Mon=0 .. Sun=6

    @property
    def any(self) -> bool:
        return self.daily_start is not None or bool(self.closed_weekdays)

    @classmethod
    def from_spec(cls, calendar: str, raw) -> "Closures":
        """Strict: both keys are required (24x7 calendars declare `null` / `[]`), nothing defaults."""
        if not isinstance(raw, dict) or "daily" not in raw or "closed_weekdays" not in raw:
            raise ValueError(f"{CALENDAR_RELPATH}: calendar {calendar!r} must declare closures "
                             "{'daily': {...}|null, 'closed_weekdays': [...]}")
        days = raw["closed_weekdays"]
        bad = [d for d in days if d not in _WEEKDAYS]
        if not isinstance(days, list) or bad or len(set(days)) != len(days):
            raise ValueError(f"{CALENDAR_RELPATH}: calendar {calendar!r} closed_weekdays {days!r} "
                             f"must be distinct names from {sorted(_WEEKDAYS)}")
        daily = raw["daily"]
        if daily is None:
            return cls(None, None, tuple(sorted(_WEEKDAYS[d] for d in days)))
        try:
            start = time.fromisoformat(str(daily["start"]))
            end = time.fromisoformat(str(daily["end"]))
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError(f"{CALENDAR_RELPATH}: calendar {calendar!r} daily closure needs "
                             f"'start' and 'end' as HH:MM: {exc}") from exc
        if not start < end:
            raise ValueError(f"{CALENDAR_RELPATH}: calendar {calendar!r} daily closure start {start} "
                             f"must be before end {end} (it may not cross wall midnight)")
        return cls(start, end, tuple(sorted(_WEEKDAYS[d] for d in days)))


@dataclass(frozen=True)
class CalendarSpec:
    name: str
    timezone: str
    day_start: str                       # 'HH:MM' local time at which the market day starts
    closures: Closures = Closures()      # declared closures; none = a 24x7 calendar

    @property
    def _def(self) -> ClockDef:
        # A calendar is "the wall clock of a server whose midnight is `day_start` in `timezone`".
        return ClockDef(clock_id=f"calendar:{self.name}", provider="calendar", broker="-",
                        timezone=self.timezone, server_midnight_local=self.day_start)

    @property
    def is_identity(self) -> bool:
        return self._def.is_identity

    def wall(self, utc: datetime) -> datetime:
        """Naive UTC -> naive calendar wall time (day starts at wall 00:00)."""
        return from_utc_scalar(utc, self._def)

    def wall_series(self, utc):
        return from_utc_series(utc, self._def)

    def to_utc(self, wall: datetime) -> datetime:
        """Inverse of `wall` (e.g. a bucket-start label back to UTC). Ambiguous/nonexistent raise."""
        return to_utc_scalar(wall, self._def)

    def to_utc_series(self, wall):
        return to_utc_series(wall, self._def)

    def _fully_closed(self, wall_start: datetime, bar_minutes: int) -> bool:
        """True when the whole wall interval [wall_start, wall_start + bar) lies inside declared
        closures, i.e. a bar opening there holds no trading time and is not expected to exist."""
        c, t = self.closures, wall_start
        end = wall_start + timedelta(minutes=bar_minutes)
        while t < end:
            if t.weekday() in c.closed_weekdays:
                t = datetime.combine(t.date() + timedelta(days=1), time(0, 0))
            elif c.daily_start is not None and c.daily_start <= t.time() < c.daily_end:
                t = datetime.combine(t.date(), c.daily_end)
            else:
                return False
        return True

    def next_expected_bar(self, prev_utc: datetime, bar_minutes: int) -> datetime:
        """Naive-UTC open of the bar expected after the bar that opened at ``prev_utc``: the next
        bar on the wall grid whose interval holds any trading time. A bar is skipped only when ALL
        of it is closed — an H4/D1 bar that OPENS inside the daily break (wall 00:00) but trades
        after it (01:00 on) still exists (2026-10-28: the open-instant rule rejected every such
        bar, so S15's rolling window could not fill on H4/D1). For M15 the closures end on the
        15-minute grid, so the result equals the previous closure-end rule."""
        if not self.closures.any:
            return prev_utc + timedelta(minutes=bar_minutes)
        step = timedelta(minutes=bar_minutes)
        wall = self.wall(prev_utc) + step
        while self._fully_closed(wall, bar_minutes):
            wall += step
        return self.to_utc(wall)

    def is_consecutive(self, prev_utc: datetime, ts_utc: datetime, bar_minutes: int) -> bool:
        """True when ``ts_utc`` is the very next TRADING bar after ``prev_utc`` (closures skipped)."""
        return ts_utc == self.next_expected_bar(prev_utc, bar_minutes)


#: identity calendar — the UTC day. Used by constructed data and by callers that bucket UTC as-is.
UTC_CALENDAR = CalendarSpec("utc", "UTC", "00:00")


def _calendar_path() -> Path:
    return _REPO_ROOT / CALENDAR_RELPATH


@lru_cache(maxsize=1)
def load_calendars(path: Optional[str] = None) -> dict:
    p = Path(path) if path else _calendar_path()
    raw = json.loads(p.read_text(encoding="utf-8"))
    out = {}
    for name, spec in raw["calendars"].items():
        missing = [k for k in ("timezone", "day_start") if not spec.get(k)]
        if missing:
            raise ValueError(f"{CALENDAR_RELPATH}: calendar {name!r} missing {missing}")
        cs = CalendarSpec(str(name), str(spec["timezone"]), str(spec["day_start"]),
                          Closures.from_spec(str(name), spec.get("closures")))
        cs._def  # validates the IANA zone and HH:MM eagerly
        out[str(name)] = cs
    return out


def get_calendar(name: str) -> CalendarSpec:
    cals = load_calendars()
    if name not in cals:
        raise KeyError(f"market calendar {name!r} is not declared in {CALENDAR_RELPATH} "
                       f"(declared: {sorted(cals)})")
    return cals[name]


def calendar_name_for_instrument(symbol: Optional[str]) -> str:
    """Asset class -> calendar name, via the EXISTING classifier (no second suffix list)."""
    from config_layer.production_config import get_prod_section
    from data_ingestion.dataset_integrity import MarketType, classify_market

    market = classify_market(symbol, get_prod_section("dataset_integrity"))
    return "crypto" if market is MarketType.CRYPTO else "fx_metals"


def calendar_for_instrument(symbol: Optional[str]) -> CalendarSpec:
    return get_calendar(calendar_name_for_instrument(symbol))


def rollover_weekdays(calendar: CalendarSpec, opened_at: datetime, closed_at: datetime) -> list:
    """Weekday (0 = Monday) of the wall day that each market-day rollover crossed while a position was
    open closes. A rollover is the close of a TRADING day (fx_metals: 17:00 New York = the start of the
    next wall day); the start of wall day d is a rollover only when day d-1 was open, so closed weekdays
    add none (a Friday-to-Monday hold crosses ONE). The one rule for the backtest ledger
    (``TradeJournal._rollover_weekdays``) and research walks; a swap charge weights each by the cost
    model's ``swap_night_weight`` (broker triple-swap day)."""
    d0 = calendar.wall(opened_at).date()
    d1 = calendar.wall(closed_at).date()
    closed = set(getattr(calendar.closures, "closed_weekdays", ()) or ())
    days, d = [], d0
    while d < d1:
        if d.weekday() not in closed:   # day d closes (rolls over) at the start of d+1
            days.append(d.weekday())
        d += timedelta(days=1)
    return days
