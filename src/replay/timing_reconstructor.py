"""
timing_reconstructor.py
=======================
Deterministic forward-walk that augments the opportunity/trade outcome
simulation with first-crossing TIMING for favorable R-levels.

This is the core for the Pattern Timing Library (measure-first, no new model):
offline backfill of existing logs/**/opportunities.jsonl (no re-scan needed), used by
scripts/analysis/build_pattern_library.py and the two early_invalidation_* scripts.
CORRECTED 2026-11-18: this docstring said opportunity_scanner.py also called this core;
it never did (it had its own _simulate). Both now walk through the one walk authority,
research.measurement.forward_walk (walk_prices + level_touches), so they cannot drift.

Design contract (matches CLAUDE.md invariants):
  - No lookahead: we only ever read candles AT or AFTER entry; the favorable
    crossing for a level is the FIRST forward bar whose favorable excursion
    reaches that level, observed only up to the trade's own exit bar.
  - Conservative same-bar tie-break: a bar that triggers a pure stop-loss does
    NOT also get credited a favorable crossing (SL wins ties) — identical to
    the existing scanner convention (opportunity_scanner._simulate :68,106).
  - Outcome / rr_achieved / duration_candles / mfe / mae are computed
    byte-identically to the legacy _simulate so existing pipelines are
    unaffected; time_to_* are purely ADDITIVE keys (telemetry-additive).
  - Pure / deterministic: no RNG, no I/O in the core; same inputs -> same dict.

time_to_* are 1-indexed candle counts from entry (entry bar = idx; first
forward bar = step 1). ×15min gives minutes on M15. None == not reached
within the trade's life inside the forward horizon.
"""
from __future__ import annotations

import csv as _csv
import json
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

# Strict OHLCV schema gate (pure-stdlib; no pandas pulled in).
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from data_ingestion.ohlcv_schema import (
    require_ohlcv_columns, require_reviewed_clock, resolve_ohlcv_headers,
)
from utils.parquet_store import iter_records
from research.measurement.forward_walk import level_touches, walk_prices

# Favorable R-levels we time (matches the falsification-gate experiment).
R_LEVELS: Tuple[float, ...] = (0.25, 0.5, 1.0)

# A forward bar is (high, low, close).
Bar = Tuple[float, float, float]


class _IndexedBar:
    """(high, low, close) with the 1-based step as `.index`, the shape the walk reads."""

    __slots__ = ("high", "low", "close", "index")

    def __init__(self, high: float, low: float, close: float, index: int) -> None:
        self.high, self.low, self.close, self.index = high, low, close, index


def _result(outcome: str, rr: float, duration: int, mfe: float, mae: float,
            time_to: Dict[float, Optional[int]],
            r_levels: Sequence[float]) -> dict:
    out = {
        "outcome": outcome,
        "rr_achieved": float(round(rr, 4)),
        "duration_candles": duration,
        "mfe": float(round(mfe, 6)),
        "mae": float(round(mae, 6)),
        # ── ADDITIVE timing fields ───────────────────────────────────────
        "time_to_025R": time_to.get(0.25),  # structural: R-multiple level label
        "time_to_05R":  time_to.get(0.5),  # structural: R-multiple level label
        "time_to_1R":   time_to.get(1.0),
        # time_to_tp / time_to_sl: the exit candle when that exit fired, else None
        "time_to_tp": duration if outcome == "TP_HIT" else None,
        "time_to_sl": duration if outcome == "SL_HIT" else None,
    }
    return out


def simulate_with_timing(direction: str, entry: float, sl: float, tp: float,
                         bars: Sequence[Bar], risk_distance: float,
                         trail_mult: float = 0.5,
                         r_levels: Sequence[float] = R_LEVELS) -> dict:
    """Forward-walk a single trade with a trailing stop, returning the legacy
    outcome dict PLUS first-crossing timing for each favorable R-level.

    The legacy keys are forward_walk's trailing walk (walk_prices); time_to_* come from
    level_touches. risk_distance must be > 0 (ValueError otherwise; every caller
    already skips risk_distance <= 0).

    Parameters
    ----------
    direction : "long" | "short"
    entry, sl, tp : float          entry / stop / take-profit prices
    bars : sequence of (high, low, close) for forward candles (entry+1, ...)
    risk_distance : float          |entry - sl| in price units (the 1R unit)
    trail_mult : float             trailing distance as a multiple of risk_distance
    """
    # The walk is the one walk authority (forward_walk.walk_prices, trailing); this module
    # no longer carries its own bar loop. Original:
    # archive/retired_walk_copies_2026-11-18/src/replay/timing_reconstructor.py.
    walk_bars = [_IndexedBar(float(b[0]), float(b[1]), float(b[2]), k + 1)
                 for k, b in enumerate(bars)]
    walked = walk_prices(direction, entry, sl, tp, walk_bars, entry_index=0,
                         risk_distance=risk_distance, max_forward=len(walk_bars),
                         trail_mult=trail_mult, exit_model="trailing")
    oc = walked.outcome
    duration = oc.duration_candles

    # time_to_* = first bar (up to the exit bar) whose favourable excursion reaches the
    # level: level_touches over the bars the trade lived. Conservative same-bar rule for
    # TIMING credit: when the exit bar is a stop still at a LOSS/breakeven (trail not in
    # profit), the intra-bar order is ambiguous, so "stop first" wins and a level first
    # reached on that bar is not credited. A trail in profit proves the run happened.
    losing_stop_exit = oc.outcome == "SL_HIT" and (
        (direction == "long" and walked.stop_level <= entry) or
        (direction == "short" and walked.stop_level >= entry)
    )
    time_to: Dict[float, Optional[int]] = {lvl: None for lvl in r_levels}
    if duration > 0:
        touched = level_touches(direction, entry, risk_distance, walk_bars[:duration],
                                tuple(r_levels), entry_index=0, max_forward=duration,
                                stop_r=None, caller="simulate_with_timing",
                                compare="excursion")  # legacy labels: parity-proven form
        for lt in touched.levels:
            if lt.bar is not None and not (losing_stop_exit and lt.bar == duration):
                time_to[lt.level_r] = lt.bar
    return _result(oc.outcome, oc.rr_achieved, duration, oc.mfe, oc.mae, time_to, r_levels)


# ─────────────────────────────────────────────────────────────────────────
# Offline backfill helpers — recompute timing for EXISTING opportunity records
# without re-running the scanner. Reads the same M15 CSV the scan used.
# ─────────────────────────────────────────────────────────────────────────

def load_candles(csv_path: "str | Path") -> Tuple[List[str], List[float],
                                                   List[float], List[float]]:
    """Load an M15 OHLCV CSV the same way the scanner does (lowercased headers,
    timestamp derived from date[/time] if absent). Returns
    (timestamps, highs, lows, closes) as parallel lists, in file order.
    Pure stdlib — no pandas dependency in src/."""
    p = Path(csv_path)
    ts: List[str] = []
    highs: List[float] = []
    lows: List[float] = []
    closes: List[float] = []
    require_reviewed_clock(p)   # Phase 3: declared + reviewed clock (ohlcv_schema)
    with p.open(newline="", encoding="utf-8") as f:
        reader = _csv.reader(f)
        header = [h.strip().lower() for h in next(reader)]
        col = {name: i for i, name in enumerate(header)}
        # Enforce the full six-column dataset contract (this reader consumes only
        # timestamp + high/low/close, but the source must be a complete dataset).
        resolved = resolve_ohlcv_headers(header)
        require_ohlcv_columns(resolved.keys(), source=f"Historical dataset {p}")
        # Prefer an explicit split date+time pair; else the resolved single
        # timestamp column. Never derived from the row index.
        split_dt = "date" in col and "time" in col
        ts_idx = col[resolved["timestamp"]]
        for row in reader:
            if not row:
                continue
            if split_dt:
                t = f"{row[col['date']]} {row[col['time']]}"
            else:
                t = row[ts_idx]
            ts.append(str(t))
            highs.append(float(row[col["high"]]))
            lows.append(float(row[col["low"]]))
            closes.append(float(row[col["close"]]))
    return ts, highs, lows, closes


def reconstruct_record(record: dict,
                       highs: Sequence[float], lows: Sequence[float],
                       closes: Sequence[float], ts_index: Dict[str, int],
                       *, max_forward_candles: int = 40,
                       trail_mult: float = 0.5,
                       r_levels: Sequence[float] = R_LEVELS) -> Optional[dict]:
    """Recompute the outcome+timing dict for one stored opportunity record by
    re-walking the candle arrays forward from its entry timestamp.

    Returns the simulate_with_timing dict, or None if the record's timestamp
    is not found in the candle series (skip). risk_distance is derived from the
    record exactly as the scanner sized it: |entry - sl|.
    """
    t = str(record.get("timestamp", ""))
    i = ts_index.get(t)
    if i is None:
        return None
    entry = float(record["entry"])
    sl = float(record["sl"])
    tp = float(record["tp"])
    direction = record["direction"]
    risk_distance = abs(entry - sl)
    if risk_distance <= 0:
        return None
    end = min(i + 1 + int(max_forward_candles), len(highs))
    bars: List[Bar] = [(highs[k], lows[k], closes[k]) for k in range(i + 1, end)]
    return simulate_with_timing(direction, entry, sl, tp, bars, risk_distance,
                                trail_mult=trail_mult, r_levels=r_levels)


def iter_jsonl(path: "str | Path"):
    """Yield parsed records from an opportunities.jsonl, skipping the
    run_header line. Fail-soft on malformed lines (skipped).

    Reads through a Parquet projection when a fresh one exists, else straight from the
    JSONL source. The name is kept for its callers; the records are identical either way.
    """
    for rec in iter_records(path):
        if rec.get("type") == "run_header":
            continue
        yield rec
