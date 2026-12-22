"""crt_transition_ops.py — the CRT structural transition checks, one copy (CH-crt-combined-constructor B1).

Extracted from ``crt_engine_v2`` so the engine, the CRTStateResolver and the combined constructor
call the same rules instead of each holding a copy (pattern of ``retest_geometry``,
``expansion_geometry`` and ``reset_geometry``). Every function is pure: no state, no I/O, no
tracing. Callers own tracing, event logging, commits and telemetry. Failure reasons are the
engine's existing trace ``failure_reason`` strings, unchanged.

Directions are ints, as in the other geometry modules: +1 LONG, -1 SHORT, 0 NONE.

``OPS`` is the closed operation registry the construction policy may reference (B3). An id that
is not in it cannot be named by a policy; nothing is looked up by string anywhere else.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Callable, Mapping, Optional

from config_layer.expansion_geometry import evaluate_displacement_to_expansion
from config_layer.reset_geometry import evaluate_retrace_extension
from config_layer.retest_geometry import evaluate_retest_geometry
from features.candle_math import body_size
from structure.predicates import directional_impulse

# ── SWEEP -> DISPLACEMENT (StateMachine.try_sweep_to_displacement) ─────────────────────────
FAIL_DIRECTION_NONE = "direction_none"
FAIL_LONG_NOT_BULLISH = "long_displacement_not_bullish"
FAIL_SHORT_NOT_BEARISH = "short_displacement_not_bearish"
FAIL_LONG_NOT_ABOVE_SWEEP = "long_close_not_above_sweep"
FAIL_SHORT_NOT_BELOW_SWEEP = "short_close_not_below_sweep"
FAIL_MOVE_BELOW_ATR_MIN = "move_below_atr_min_displacement"
FAIL_SWEEP_EXPIRED = "sweep_expired"
FAIL_BODY_RATIO_BELOW_MIN = "body_ratio_below_min"
FAIL_WICK_BELOW_ATR_MULT = "wick_below_atr_multiplier"


@dataclass(frozen=True)
class DisplacementCheck:
    failure_reason: Optional[str]     # None = passed
    move: float                       # FM-001 body size |close - open|
    min_move: float                   # atr_min_displacement * atr_abs
    sweep_age: Optional[int] = None   # set when the age check ran

    @property
    def passed(self) -> bool:
        return self.failure_reason is None


def sweep_age_exceeded(current_index: int, sweep_index: int, max_sweep_age_candles: int) -> bool:
    """Engine [PATCH 2]: a sweep older than ``max_sweep_age_candles`` bars is stale (strict >)."""
    return (current_index - sweep_index) > max_sweep_age_candles


def sweep_closed_through(direction: int, close: float, sweep_price: Optional[float]) -> bool:
    """Optional sweep invalidation (backtest.sweep_close_through_reset, 2026-12-21): a bar that
    CLOSES beyond the swept wick extreme turned the sweep into a breakout. SHORT (high swept,
    ``direction`` -1): ``close > sweep_price``; LONG (low swept, +1): ``close < sweep_price``. Strict,
    so a close exactly at the wick keeps the sweep. Direction NONE or no sweep price -> False."""
    if sweep_price is None:
        return False
    if direction > 0:
        return close < sweep_price
    if direction < 0:
        return close > sweep_price
    return False


def evaluate_sweep_to_displacement(
    *,
    direction: int,
    open_: float,
    close: float,
    body_ratio: float,
    candle_range: float,
    sweep_price: Optional[float],
    current_index: int,
    sweep_index: Optional[int],
    atr_abs: float,
    atr_min_displacement: float,
    max_sweep_age_candles: int,
    body_ratio_min: float,
    atr_multiplier_min: float,
) -> DisplacementCheck:
    """The SWEEP->DISPLACEMENT test, in the engine's order (first failure wins).

    ``sweep_price`` / ``sweep_index`` None = no sweep event (the engine then skips the
    away-from-sweep and age checks). ``body_ratio`` and ``candle_range`` are the bar's FM-010 /
    FM-002 values (the engine's ``Candle.body_ratio`` / ``Candle.wick_size``).
    """
    move = body_size(open_, close)
    min_move = atr_min_displacement * atr_abs
    if direction == 0:
        return DisplacementCheck(FAIL_DIRECTION_NONE, move, min_move)
    is_long = direction > 0
    # Body direction alone is SP-002 with an unreachable sweep level (F-074 authority, not a copy).
    if not directional_impulse(open_, close, float("-inf") if is_long else float("inf"),
                               is_long=is_long):
        return DisplacementCheck(FAIL_LONG_NOT_BULLISH if is_long else FAIL_SHORT_NOT_BEARISH,
                                 move, min_move)
    if sweep_price is not None and not directional_impulse(open_, close, sweep_price,
                                                           is_long=is_long):
        return DisplacementCheck(
            FAIL_LONG_NOT_ABOVE_SWEEP if is_long else FAIL_SHORT_NOT_BELOW_SWEEP, move, min_move)
    if move < min_move:
        return DisplacementCheck(FAIL_MOVE_BELOW_ATR_MIN, move, min_move)
    age = None
    if sweep_index is not None:
        age = current_index - sweep_index
        if sweep_age_exceeded(current_index, sweep_index, max_sweep_age_candles):
            return DisplacementCheck(FAIL_SWEEP_EXPIRED, move, min_move, age)
    if body_ratio < body_ratio_min:
        return DisplacementCheck(FAIL_BODY_RATIO_BELOW_MIN, move, min_move, age)
    if atr_abs > 0 and candle_range < atr_multiplier_min * atr_abs:
        return DisplacementCheck(FAIL_WICK_BELOW_ATR_MULT, move, min_move, age)
    return DisplacementCheck(None, move, min_move, age)


# ── Setup resets (ResetLogic.should_reset) ──────────────────────────────────────────────────
#: States whose setup survives an HTF clock flip (user decision 2026-10-01, "protect from all").
HTF_PROTECTED_STATES = frozenset({"EXPANSION", "RETEST"})


def evaluate_setup_reset(
    *,
    has_active_range: bool,
    trade_live: bool,
    state_name: str,
    current_clock_id: str,
    range_clock_id: str,
    htf_reset_exempt_sweep: bool,
    htf_reset_exempt_displacement: bool,
    direction: int,
    close: float,
    disp_open: Optional[float],
    disp_close: Optional[float],
    sweep_price: Optional[float],
    retrace_reset_pct: float,
    extension_reset_fib: float,
) -> tuple[bool, str]:
    """``ResetLogic.should_reset`` as a pure rule. Returns ``(reset, reason)``.

    Order: no range -> no reset; a live trade (OPEN/TP1) -> no reset; HTF clock flipped ->
    EXPANSION/RETEST protected from EVERY reset (including the two below), SWEEP protected when
    ``htf_reset_exempt_sweep``, otherwise reset; DISPLACEMENT is not reset by the flip when
    ``htf_reset_exempt_displacement`` and falls through to the retrace/extension rules;
    same clock -> retrace then 1.618 extension (``reset_geometry``).
    """
    if not has_active_range:
        return False, ""
    if trade_live:
        return False, ""
    if current_clock_id != range_clock_id:
        if state_name in HTF_PROTECTED_STATES:
            return False, ""
        if htf_reset_exempt_sweep and state_name == "SWEEP":
            return False, ""
        if not (htf_reset_exempt_displacement and state_name == "DISPLACEMENT"):
            return True, f"HTF changed: {range_clock_id} → {current_clock_id}"
    return evaluate_retrace_extension(
        direction=direction, close=close, disp_open=disp_open, disp_close=disp_close,
        sweep_price=sweep_price, retrace_reset_pct=retrace_reset_pct,
        extension_reset_fib=extension_reset_fib,
    )


# ── Shadow memory (process_candle RANGE / SHADOW_PENDING branches) ──────────────────────────

def shadow_ttl_tick(ttl: int, candle_index: int, created_index: int) -> tuple[int, bool]:
    """One RANGE-bar tick of the pending-displacement TTL. Returns ``(new_ttl, expired_now)``.

    The creating bar does not tick (F-068: the [DEADLOCK FIX] fall-through reaches RANGE on the
    same candle). A TTL of 0 never ticks and never expires again.
    """
    if ttl > 0 and candle_index != created_index:
        ttl -= 1
        return ttl, ttl == 0
    return ttl, False


def shadow_direction_matches(has_pending: bool, pending_direction: int, sweep_direction: int) -> bool:
    """A sweep resumes the shadow (RANGE -> SHADOW_PENDING) only in the pending direction. The
    same test is the SHADOW_PENDING integrity check (else SHADOW_LEAK)."""
    return has_pending and sweep_direction == pending_direction


# ── EXPANSION TTL (process_candle EXPANSION branch, Phase 3b) ──────────────────────────────
EXPIRY_GT_ENGINE = "gt_engine"
EXPIRY_GE_LEGACY_RESEARCH = "ge_legacy_research"
EXPIRY_BOUNDARIES = frozenset({EXPIRY_GT_ENGINE, EXPIRY_GE_LEGACY_RESEARCH})


def expansion_ttl_exceeded(
    *,
    age_candles: int,
    age_hours: Optional[float],
    max_candles: int,
    max_hours: float,
    boundary: str = EXPIRY_GT_ENGINE,
) -> bool:
    """Has the EXPANSION outlived its TTL? A limit <= 0 is off; ``age_hours`` None skips hours.

    ``gt_engine`` (engine, and the combined profile): age > limit.
    ``ge_legacy_research`` (standalone resolver only): age >= limit.
    """
    if boundary not in EXPIRY_BOUNDARIES:
        raise ValueError(f"expansion expiry boundary {boundary!r} not in {sorted(EXPIRY_BOUNDARIES)}")
    if boundary == EXPIRY_GT_ENGINE:
        over = lambda age, limit: age > limit  # noqa: E731
    else:
        over = lambda age, limit: age >= limit  # noqa: E731
    if max_candles > 0 and over(age_candles, max_candles):
        return True
    return max_hours > 0 and age_hours is not None and over(age_hours, max_hours)


# ── Closed registry ─────────────────────────────────────────────────────────────────────────
OPS: Mapping[str, Callable[..., object]] = MappingProxyType({
    "op.sweep.age_exceeded": sweep_age_exceeded,
    "op.sweep.closed_through": sweep_closed_through,
    "op.displacement.from_sweep": evaluate_sweep_to_displacement,
    "op.expansion.from_displacement": evaluate_displacement_to_expansion,
    "op.retest.from_expansion": evaluate_retest_geometry,
    "op.reset.setup": evaluate_setup_reset,
    "op.reset.retrace_extension": evaluate_retrace_extension,
    "op.shadow.ttl_tick": shadow_ttl_tick,
    "op.shadow.direction_matches": shadow_direction_matches,
    "op.expansion.ttl_exceeded": expansion_ttl_exceeded,
})
