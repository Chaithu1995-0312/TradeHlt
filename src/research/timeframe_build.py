"""Higher-timeframe projections of one admitted M15 corpus (EPIC-87 / STORY-87.2).

`docs/governance/CORPUS_AUTHORITY.md` §3: an H1/H4/D1/W1 series is a PROJECTION — a deterministic function of
the admitted M15 artifact — never a second corpus and never a stored file that is loaded as authority (the
dataset registry refuses XAUUSD HTF CSVs as FORENSIC). So the research route projects in memory:

- producer: `features.parent_candle.ParentCandleBuilder` (the canonical producer), every rule DIRECT from M15
  (no cascade), on the instrument's market calendar (`corpus.calendar`; fx_metals day = 17:00 New York);
- the trailing partial bucket is never emitted (the producer only releases closed parents) and the LEADING
  bucket is dropped too: no earlier bar proves it complete (the joined XAUUSD corpus starts on a Wednesday);
- the result is canonical UTC, like every view `corpus_store.load` hands out;
- a projection carries its identity: (corpus identity, rule, parent sha256, producer, derivation).

`native_parity` compares a projection against a native broker file (F-080 method: exact OHLC, daily-open
slot classified, tolerance never widened). It is evidence about the projection, not an admission path.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

RULES = ("H1", "H4", "D1", "W1")
PRODUCER = "features.parent_candle.ParentCandleBuilder"


class TimeframeBuildError(ValueError):
    """A projection that cannot be proven safe."""


def project_candles(candles, rule: str, calendar):
    """Closed `rule` parents of chronological canonical-UTC `candles`, leading bucket dropped."""
    from features.parent_candle import ParentCandleBuilder

    if rule not in RULES:
        raise TimeframeBuildError(f"rule must be one of {RULES}, got {rule!r}")
    builder = ParentCandleBuilder(rule, keep=1, calendar=calendar)
    closed = []
    for candle in candles:
        if builder.push(candle):
            closed.append(builder.parent_candle)
    closed = closed[1:]
    if not closed:
        raise TimeframeBuildError(f"{rule}: the parent holds no complete {rule} bar")
    return closed


FIRST_BAR = "first_bar"
LAST_BAR = "last_bar"


def window_membership(frame, start, end):
    """Boolean mask of the projected bars inside [start, end] (naive canonical UTC).

    A projected bar belongs to a window when ALL of its M15 children do: its first child is at or after `start`
    and its last child is at or before `end`. Membership by label alone would drop the bar whose label precedes
    the first M15 bar of the window (the market day opens before the first bar of a Sunday-night window), which
    for D1 is the whole first trading day. A bar that straddles `start` is excluded: it would mix earlier data
    into the window. A frame without a `first_bar` column (a native or M15 series) falls back to its label."""
    first = frame[FIRST_BAR] if FIRST_BAR in frame else frame["timestamp"]
    if FIRST_BAR in frame and LAST_BAR not in frame:
        raise TimeframeBuildError("projected window membership requires last_bar provenance")
    last = frame[LAST_BAR] if LAST_BAR in frame else frame["timestamp"]
    return (first >= start) & (last <= end)


def project_frame(frame, rule: str, calendar):
    """A canonical-UTC M15 frame (timestamp/open/high/low/close/volume) projected to `rule`.

    Same columns plus `first_bar` and `last_bar`, the first/last M15 child opens (see `window_membership`)."""
    from config_layer.crt_engine_v2 import Candle
    from features.calendar_periods import period_key, period_start
    import pandas as pd

    stamps = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_localize(None)
    candles = [Candle(timestamp=ts.to_pydatetime(), open=float(o), high=float(h), low=float(lo), close=float(c),
                      volume=float(v), index=i)
               for i, (ts, o, h, lo, c, v) in enumerate(zip(stamps, frame["open"], frame["high"], frame["low"],
                                                             frame["close"], frame["volume"]))]
    parents = project_candles(candles, rule, calendar)
    first_child = {}
    last_child = {}
    for candle in candles:    # the same bucket functions the producer uses
        bucket = period_start(period_key(candle.timestamp, rule, calendar), rule, calendar)
        first_child.setdefault(bucket, candle.timestamp)
        last_child[bucket] = candle.timestamp
    missing = [p.timestamp for p in parents if p.timestamp not in first_child]
    if missing:
        raise TimeframeBuildError(f"{rule}: {len(missing)} projected bar(s) have no first child, e.g. {missing[0]}")
    return pd.DataFrame({"timestamp": [p.timestamp for p in parents], "open": [p.open for p in parents],
                         "high": [p.high for p in parents], "low": [p.low for p in parents],
                         "close": [p.close for p in parents], "volume": [p.volume for p in parents],
                         FIRST_BAR: [first_child[p.timestamp] for p in parents],
                         LAST_BAR: [last_child[p.timestamp] for p in parents]})


def projection_identity(corpus, rule: str) -> dict:
    """CORPUS_AUTHORITY §3 identity of `rule` projected from `corpus`."""
    if rule not in RULES:
        raise TimeframeBuildError(f"rule must be one of {RULES}, got {rule!r}")
    return {"role": "projection", "rule": rule, "parent_timeframe": corpus.timeframe,
            "corpus_identity": corpus.identity, "parent_sha256": corpus.sha256, "producer": PRODUCER,
            "derivation": "direct", "calendar": getattr(corpus.calendar, "name", None),
            "partial_buckets": "leading and trailing dropped", "timestamps": "canonical UTC"}


def native_parity(projected_frame, rule: str, native_path, clock) -> dict:
    """F-080 parity of a projected H1/H4 frame against a native broker-clock file of the same instrument."""
    from config_layer.crt_engine_v2 import Candle
    from data_ingestion.clock_contract import from_utc_scalar
    from research.timeframe_ladder.parity import SUPPORTED_RULES, compare_projected_vs_native, load_ohlcv_csv

    if rule not in SUPPORTED_RULES:
        raise TimeframeBuildError(f"native parity is defined for {SUPPORTED_RULES}, not {rule}")
    projected = [Candle(timestamp=from_utc_scalar(row.timestamp.to_pydatetime() if hasattr(row.timestamp, "to_pydatetime")
                                                  else row.timestamp, clock),
                        open=row.open, high=row.high, low=row.low, close=row.close, volume=row.volume, index=i)
                 for i, row in enumerate(projected_frame.itertuples(index=False))]
    report = compare_projected_vs_native(projected, load_ohlcv_csv(native_path), rule=rule)
    report["native_path"] = Path(native_path).as_posix()
    report["native_sha256"] = hashlib.sha256(Path(native_path).read_bytes()).hexdigest()
    return report
