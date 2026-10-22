"""
broker_clock.py — converts MT5 broker-server timestamps to true UTC.

LEGACY REFERENCE (CH-corpus-clock-contract-v1, 2026-10-08)
----------------------------------------------------------
The conversion of a corpus to UTC now happens exactly once, at the corpus SSOT, from a CONFIGURED
clock definition (`data_ingestion.clock_contract`, `ohlcv_clock_registry.json` `clocks`). The
`mt5_server_*` functions below are kept as the independent reference implementation the clock
contract is parity-tested against (tests/test_corpus_clock_contract.py::A) and MUST NOT be called
from production code or scripts — a second conversion of an already-canonical timestamp is the
double-normalization defect the contract exists to prevent (enforced by a static scan in
tests/test_corpus_ssot.py). `parse_exchange_session_windows` / `exchange_sessions_at` remain the
session-window helpers and now take canonical UTC.

WHY THIS EXISTS (evidence, not assertion)
------------------------------------------
`inout/mt5_candle_fetcher.py:186` does `datetime.fromtimestamp(r["time"], tz=timezone.utc)` on
MT5's `copy_rates` `time` field. That field is a **server-time** epoch (documented MT5 behavior),
so every MT5-derived corpus (`data/mt5/*.csv`) has its `timestamp` column labeled UTC while
actually holding broker-server local time.

Measured this session, two independent tests, both CONFIRM:
  * Cross-correlating 15-min intraday realized-range profile of XAUUSD (MT5) against BTCUSDT
    (Binance, genuinely UTC-epoch klines): best alignment shift is exactly -3h00m Apr-Sep
    (r=0.675) and exactly -2h00m Nov-Feb (r=0.709) -- on-the-hour, differing by precisely the
    1-hour DST step.
  * NFP release (08:30 America/New_York, first Friday/month) lands on the SAME server clock time
    (15:30) in both seasons -- season-invariance is exactly what an EET/EEST-tracking server
    predicts; true-UTC stamps would alternate 12:30 <-> 13:30.
  * The daily bar boundary (01:00 -> 23:45 server) holds THROUGH the US/EU DST-mismatch windows
    (2025-03-10..27, 2025-10-27..31, 2024-10-28..11-01) -- proving the server follows
    **America/New_York** DST transitions, not Europe/Athens. A fixed EET/EEST (Europe/*) zone
    would be off by 1 hour for ~5 weeks/year; this module deliberately does NOT use zoneinfo's
    Europe/Athens and instead derives the seasonal offset from New York's own transition dates.

Full derivation: docs/research/preregistration-blind-label-descriptive-fidelity.md session log /
the plan record for this investigation. This module implements the CONVERSION only; whether to
route production through it is a separate, config-gated decision
(`feature_pipeline.session_timestamp_basis`, see `feature_pipeline.py:compute_context`).

SCOPE
-----
Applies ONLY to timestamps that came from `mt5_candle_fetcher.py` (i.e. every `data/mt5/*.csv`
corpus: XAUUSD + the FX majors). Binance-sourced corpora (`data/binance/*.csv`) use genuinely
UTC epoch timestamps and must NEVER be passed through this conversion.
"""
from __future__ import annotations

from datetime import datetime, time as dtime, timedelta, timezone
from functools import lru_cache
from typing import Mapping, NamedTuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import numpy as np
import pandas as pd

_NY = ZoneInfo("America/New_York")


@lru_cache(maxsize=4096)  # structural: cache size (performance, not behaviour)
def _ny_is_dst_on_date(d) -> bool:
    """Whether America/New_York observes DST at local noon on calendar date `d`.

    Noon is used (not midnight) so the query always lands well inside the day, never in the
    2 AM local transition-ambiguous hour itself -- this is a date-level lookup, not an
    instant-level one, and the daily-boundary invariant proven above confirms the broker's own
    calendar date is a safe proxy for "which DST regime applies," except within the transition
    weekend itself (already empirically verified to resolve correctly, see module docstring).
    """
    probe = datetime(d.year, d.month, d.day, 12, 0, tzinfo=_NY)  # structural: calendar / clock arithmetic identity
    dst = probe.dst()
    return dst is not None and dst.total_seconds() != 0


def mt5_server_offset_hours(broker_timestamps: pd.Series) -> pd.Series:
    """Per-row hours to SUBTRACT from an MT5 broker-server timestamp to reach true UTC.

    3 when New York observes EDT (summer) -- broker runs EEST (UTC+3).
    2 when New York observes EST (winter) -- broker runs EET  (UTC+2).
    """
    dates = broker_timestamps.dt.date
    unique_dates = pd.Index(dates.unique())
    dst_by_date = {d: _ny_is_dst_on_date(d) for d in unique_dates}
    is_dst = dates.map(dst_by_date)
    return is_dst.map({True: 3, False: 2}).astype(np.int8)  # structural: broker-clock offset hours (clock contract)


def mt5_server_to_utc(broker_timestamps: pd.Series) -> pd.Series:
    """Convert a Series of MT5 broker-server-time timestamps (tz-naive) to true UTC
    (tz-naive, UTC wall-clock values -- callers that need it explicit can localize after).

    Does NOT mutate its input. Callers must keep the raw broker `timestamp` column around
    separately for OHLCV identity/hash purposes -- this function is for deriving session/
    hour-of-day semantics only, never for re-labeling the corpus's own timestamp column.
    """
    offsets_h = mt5_server_offset_hours(broker_timestamps)
    return broker_timestamps - pd.to_timedelta(offsets_h, unit="h")


def mt5_server_to_utc_scalar(ts: datetime) -> datetime:
    """Scalar counterpart to mt5_server_to_utc — one candle at a time (CRT engine's per-bar
    session filter, which cannot use the vectorized Series path). Reuses `_ny_is_dst_on_date`
    (already `lru_cache`d) so the DST rule has one source, not two.

    Same MT5-only scope caveat as the vectorized function: never call this on a genuinely-UTC
    (Binance) timestamp — see the module docstring's SCOPE section.
    """
    offset_h = 3 if _ny_is_dst_on_date(ts.date()) else 2  # structural: broker-clock offset hours (clock contract)
    return ts - timedelta(hours=offset_h)


# --------------------------------------------------------------------------- #
# K23 F2 — exact per-date exchange-session windows
# --------------------------------------------------------------------------- #
class ExchangeWindow(NamedTuple):
    """One session defined in its OWN exchange time zone, half-open [open, close)."""

    tz: ZoneInfo
    open: dtime
    close: dtime


def _parse_hhmm(name: str, key: str, raw) -> dtime:
    try:
        h, m = str(raw).split(":")
        return dtime(int(h), int(m))
    except (ValueError, TypeError) as exc:
        raise ValueError(
            f"exchange_session_windows[{name!r}].{key}={raw!r} must be 'HH:MM'."
        ) from exc


def parse_exchange_session_windows(raw: Mapping[str, Mapping[str, str]]) -> dict[str, ExchangeWindow]:
    """Validate + parse `backtest.exchange_session_windows`. Fail-closed: never guesses.

    Shape: ``{"LONDON": {"tz": "Europe/London", "open": "08:00", "close": "17:00"}, ...}``.
    Raises ValueError on an empty mapping, a missing key, an unknown tz, a bad HH:MM, or a
    window that wraps midnight in its own zone (open >= close).
    """
    if not isinstance(raw, Mapping) or not raw:
        raise ValueError("exchange_session_windows must be a non-empty mapping.")
    out: dict[str, ExchangeWindow] = {}
    for name, spec in raw.items():
        if not isinstance(spec, Mapping) or not {"tz", "open", "close"} <= set(spec):
            raise ValueError(
                f"exchange_session_windows[{name!r}] needs keys tz/open/close, got {spec!r}.")
        try:
            tz = ZoneInfo(str(spec["tz"]))
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(
                f"exchange_session_windows[{name!r}].tz={spec['tz']!r} is not a known time zone."
            ) from exc
        o, c = _parse_hhmm(name, "open", spec["open"]), _parse_hhmm(name, "close", spec["close"])
        if not o < c:
            raise ValueError(
                f"exchange_session_windows[{name!r}]: open {o} must be < close {c} "
                "(local-day windows only).")
        out[str(name)] = ExchangeWindow(tz, o, c)
    return out


def exchange_sessions_at(
    utc_ts: datetime, windows: Mapping[str, ExchangeWindow]
) -> tuple[str, ...]:
    """Names of every session whose EXCHANGE-local window contains this bar, in declared order.

    CH-corpus-clock-contract-v1: `utc_ts` is the bar's CANONICAL UTC timestamp (the corpus SSOT
    already normalized the source clock, once). It is mapped to each session's own IANA zone, so
    the London/EU-DST and NY/US-DST shifts (and the US/EU mismatch weeks) are exact per instant.
    Half-open ``open <= t < close`` because MT5 stamps are bar OPEN (F-098): the bar opening at
    the close time belongs to the next period. No broker conversion happens here any more.
    """
    utc = utc_ts
    if utc.tzinfo is None:
        utc = utc.replace(tzinfo=timezone.utc)
    hits = []
    for name, w in windows.items():
        local_t = utc.astimezone(w.tz).time()
        if w.open <= local_t < w.close:
            hits.append(name)
    return tuple(hits)
