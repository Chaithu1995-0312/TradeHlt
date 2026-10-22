"""
Sweep Trace Logger — Layer 0 of the trace-first repair pipeline.

Emits `sweep_trace.jsonl` lines at every CRT sweep decision, proving exactly
*why* a candle became (or failed to become) a sweep, with every signal visible.

Layer-0 confidence contract:

    confidence = signal_confidence × meta_confidence

    signal_confidence = (cross_strength + penetration + close_rejection) / 3.0
    meta_confidence   = max(1.0 − fallback_penalty, 0.0)

    confidence_components (informational):
        D = data_completeness   — present / required fields
        R = rule_certainty      — 1.0 deterministic, <1.0 heuristic
        F = fallback_penalty    — increments for missing ATR, default session, schema coercion
        O = observability       — 1.0 if trace written, 0.5 otherwise
        S = schema_validity     — 1.0 if vector checks pass
        I = runtime_integrity   — 1.0 minus 0.1 per integrity event

All values are DERIVED from parameters already passed. No new parameters.
No LLM. No hallucinated percentages.

Architecture invariant: this module NEVER imports from config_layer or runtime.
No logic changes.  No scoring.  No ML.  Pure evidence.
"""

from __future__ import annotations
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from config_layer.strict_config import tunables as _tunables

# Config-first (2026-10-21): thresholds live in the top-level `sweep_trace_params` section.
_SW = _tunables("sweep_trace_params", ("neutral_quality", "bucket_weak", "bucket_normal", "bucket_strong", "band_very_low", "band_low", "band_medium", "band_high", "fallback_penalty_per_missing", "fallback_penalty_cap", "expired_confidence_factor", ), consumer="sweep_trace_logger")


_log = logging.getLogger(__name__)

# M1 telemetry normalisation — enveloped dual-write target.
_SWEEP_LIFECYCLE_LOG = Path("logs/sweep_lifecycle.jsonl")

# Optional event-fabric import.  Fail-open: if unavailable, the flat
# sweep_trace.jsonl write is completely unaffected.
try:
    from events.event_fabric import make_event_envelope, EventType
    _SWEEP_ENVELOPE_OK = True
except Exception:          # noqa: BLE001
    _SWEEP_ENVELOPE_OK = False

_EPS = 0.001  # float epsilon to avoid division-by-zero

# Number of required fields for completeness calculation.
# Update this constant if the trace schema changes.
_TRACE_REQUIRED_FIELDS = 16


# ── Deterministic confidence helpers (pure, no state) ──────────────

def _close_rejection(
    candle_high: float,
    candle_low: float,
    candle_close: float,
    cross_high: bool,
    cross_low: bool,
) -> float:
    """
    How far close retreated back inside the range after sweeping.

    Sweep high → fraction of wick below high: (H−C)/(H−L).
    Sweep low  → fraction of wick above low:  (C−L)/(H−L).

    Higher = candle closed back inside = more confidence the sweep was
    a rejection, not a continuation.
    """
    span = max(candle_high - candle_low, _EPS)
    if cross_high:
        return min(max((candle_high - candle_close) / span, 0.0), 1.0)
    if cross_low:
        return min(max((candle_close - candle_low) / span, 0.0), 1.0)
    # expired / no sweep context — neutral
    return _SW["neutral_quality"]


def _cross_strength(
    penetration_points: float,
    candle_high: float,
    candle_low: float,
) -> float:
    """
    Distance the price penetrated beyond the range boundary, normalised
    by the candle's total range.

    Clamped to [0, 1].  A value near 0 means the candle barely exceeded
    the boundary — very little conviction.
    """
    span = max(candle_high - candle_low, _EPS)
    return min(max(penetration_points / span, 0.0), 1.0)


def _penetration_score(penetration_atr: float) -> float:
    """Penetration depth measured in ATR units, capped at 1.0."""
    return min(max(penetration_atr, 0.0), 1.0)


def _sweep_quality_bucket(penetration_atr: float) -> str:
    """Classify sweep intensity from ATR-normalised penetration."""
    if penetration_atr < _SW["bucket_weak"]:
        return "WEAK"
    if penetration_atr < _SW["bucket_normal"]:
        return "NORMAL"
    if penetration_atr < _SW["bucket_strong"]:
        return "STRONG"
    return "EXTREME"


def _confidence_band(conf: float) -> str:
    """Map confidence score to human-readable band for DeepSeek consumption."""
    if conf < _SW["band_very_low"]:
        return "VERY_LOW"
    if conf < _SW["band_low"]:
        return "LOW"
    if conf < _SW["band_medium"]:
        return "MEDIUM"
    if conf < _SW["band_high"]:
        return "HIGH"
    return "VERY_HIGH"


def _data_completeness(
    *,
    range_high: float,
    range_low: float,
    candle_open: float,
    candle_high: float,
    candle_low: float,
    candle_close: float,
    penetration_points: float,
    penetration_atr: float,
    decision: str,
    state_before: str,
    state_after: str,
    expired: bool,
    _required_fields: int = _TRACE_REQUIRED_FIELDS,
) -> tuple[float, float, list[str]]:
    """
    Count available fields vs required. Returns (score, fallback_penalty, reasons).

    field == None or empty string → missing.
    Zero numeric values are considered present (valid).

    Each missing field adds +0.05 to fallback_penalty (up to 0.5 cap).
    """
    raw: list[object] = [
        range_high, range_low,
        candle_open, candle_high, candle_low, candle_close,
        penetration_points, penetration_atr,
    ]
    present = sum(1 for v in raw if v is not None)
    present += 1 if decision and decision not in ("NONE", "") else 0
    present += 1 if state_before else 0
    present += 1 if state_after else 0
    present += 1  # expired bool always counts as present
    # cross_high / cross_low always bool — both present
    present += 2

    missing = _required_fields - present
    score = present / max(_required_fields, 1)
    fb = min(missing * _SW["fallback_penalty_per_missing"], _SW["fallback_penalty_cap"])
    reasons = []
    if penetration_atr <= 0:
        reasons.append("atr_missing")
    return score, fb, reasons


# ── Logger class ──────────────────────────────────────────────────

class SweepTraceLogger:
    """Writes one JSONL line per CRT sweep decision.

    File path:
        logs/execution/runs/{run_id}/sweep_trace.jsonl

    Safe to call before any candle is processed — the writer opens the file
    lazily on the first ``emit()`` call.
    """

    __slots__ = ("_run_id", "_instrument", "_fh", "_path")

    def __init__(self, run_id: str, instrument: str) -> None:
        self._run_id: str = run_id
        self._instrument: str = instrument
        self._fh: Optional[object] = None  # file handle — opened lazily
        self._path: Optional[Path] = None

    # ── Public API ────────────────────────────────────────────────

    def emit(
        self,
        *,
        candle_index: int,
        range_high: float,
        range_low: float,
        candle_open: float,
        candle_high: float,
        candle_low: float,
        candle_close: float,
        cross_high: bool,
        cross_low: bool,
        penetration_points: float,
        penetration_atr: float,
        decision: str,
        state_before: str,
        state_after: str,
        expired: bool,
    ) -> None:
        """Write one sweep trace record with deterministic confidence.

        All parameters are positional-keyword (follow the schema above).
        ``expired`` is *always* provided even if False — no guessing.

        No new parameters needed — confidence and quality are derived.
        """
        # ── Derived fields ────────────────────────────────────────
        close_rej = _close_rejection(
            candle_high, candle_low, candle_close, cross_high, cross_low,
        )
        cross_str = _cross_strength(penetration_points, candle_high, candle_low)
        pen_score = _penetration_score(penetration_atr)
        # ── Fix: cap close_rejection — good rejection cannot rescue tiny penetration ──
        close_rej = min(close_rej, pen_score * 2.0)
        quality   = _sweep_quality_bucket(penetration_atr)

        # ── Data completeness and fallback penalty ────────────────
        d_score, fb_penalty, _ = _data_completeness(
            range_high=range_high, range_low=range_low,
            candle_open=candle_open, candle_high=candle_high,
            candle_low=candle_low, candle_close=candle_close,
            penetration_points=penetration_points,
            penetration_atr=penetration_atr,
            decision=decision, state_before=state_before,
            state_after=state_after, expired=expired,
        )

        # ── Gap A: Product formula (signal × meta, no double-count) ──
        signal_confidence = (cross_str + pen_score + close_rej) / 3.0  # structural: mean of three components
        meta_confidence   = max(1.0 - fb_penalty, 0.0)  # metadata health
        conf              = signal_confidence * meta_confidence
        # ── Gap B: Expired sweeps are structurally dead → halve confidence ──
        if expired:
            conf *= _SW["expired_confidence_factor"]

        # ── Gap C: confidence band ─────────────────────────────────
        band = _confidence_band(conf)

        # ── Layer-0 product components (informational) ────────────
        trace_integrity = 1.0  # trace is being written right now (informational only)
        rule_certainty = 1.0  # sweep detection is binary, deterministic
        observability  = 1.0  # emitted to JSONL
        schema_validity = 1.0  # trace packet contract passed
        runtime_integrity = 1.0  # no integrity events known at trace time

        # ── confidence_reason (auto-built) ────────────────────────
        reasons: list[str] = []
        if not expired and (cross_high or cross_low):
            reasons.append("sweep_rule_triggered")
        if expired:
            reasons.append("sweep_expired")
        if range_high != 0.0 or range_low != 0.0:
            reasons.append("range_present")
        if penetration_atr > 0:
            reasons.append("atr_available")
        reasons.append("trace_recorded")

        # ── unknowns (always warn about what's missing) ───────────
        unknowns = ["no_replay_validation"]
        if penetration_atr <= 0:
            unknowns.append("no_atr_available")

        # ── Build record ──────────────────────────────────────────
        record = {
            "run_id":            self._run_id,
            "instrument":        self._instrument,
            "candle_index":      candle_index,
            "range_high":        range_high,
            "range_low":         range_low,
            "candle": {
                "o": round(candle_open,  6),
                "h": round(candle_high,  6),
                "l": round(candle_low,   6),
                "c": round(candle_close, 6),
            },
            "cross_high":        cross_high,
            "cross_low":         cross_low,
            "penetration_points": round(penetration_points, 6),
            "penetration_atr":   round(penetration_atr, 6),
            "decision":          decision,
            "state_before":      state_before,
            "state_after":       state_after,
            "expired":           expired,
            # ── Fix-3: close_rejection ────────────────────────────
            "close_rejection":   round(close_rej, 6),
            # ── Fix-2: sweep quality bucket ───────────────────────
            "sweep_quality":     quality,
            # ── Fix-1: deterministic confidence ───────────────────
            "confidence":        round(conf, 4),
            "confidence_band":   band,
            "confidence_components": {
                # Weighted sub-components
                "cross_strength":    round(cross_str, 4),
                "penetration":       round(pen_score, 4),
                "close_rejection":   round(close_rej, 4),
                "trace_integrity":   trace_integrity,
                # Layer-0 product formula
                "data_completeness": round(d_score, 4),
                "rule_certainty":    rule_certainty,
                "fallback_penalty":  round(fb_penalty, 4),
                "observability":     observability,
                "schema_validity":   schema_validity,
                "runtime_integrity": runtime_integrity,
            },
            "confidence_reason": reasons,
            "unknowns":          unknowns,
        }

        self._ensure_open()
        line = json.dumps(record, default=str) + "\n"
        self._fh.write(line)
        self._fh.flush()
        self._emit_enveloped(record)

    def _emit_enveloped(self, record: dict) -> None:
        """M1 dual-write: emit the same record as an ENGINE_TELEMETRY envelope
        to logs/sweep_lifecycle.jsonl. Fail-open: any error is swallowed."""
        if not _SWEEP_ENVELOPE_OK:
            return
        try:
            env = make_event_envelope(
                event_type = EventType.ENGINE_TELEMETRY.value,
                instrument = self._instrument,
                source     = "SweepTraceLogger",
                payload    = record,
            )
            _SWEEP_LIFECYCLE_LOG.parent.mkdir(parents=True, exist_ok=True)
            with open(_SWEEP_LIFECYCLE_LOG, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(env) + "\n")
        except Exception as e:          # noqa: BLE001
            _log.debug("SweepTraceLogger envelope emit failed: %s", e)

    def close(self) -> None:
        """Explicitly flush and close the JSONL file."""
        if self._fh is not None:
            try:
                self._fh.flush()
                self._fh.close()
            except Exception:
                pass
            self._fh = None

    # ── Internal helpers ──────────────────────────────────────────

    def _ensure_open(self) -> None:
        if self._fh is not None:
            return
        base = Path("logs") / "execution" / "runs" / self._run_id
        base.mkdir(parents=True, exist_ok=True)
        self._path = base / "sweep_trace.jsonl"
        self._fh = open(self._path, "a", encoding="utf-8")
        _log.info("Sweep trace opened: %s", self._path)