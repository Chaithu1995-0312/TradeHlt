"""Strict CRT input inspection (B4a); no formula evaluation or state mutation.

ATR provenance must be supplied by the producer adapter. Matching a declaration
checks its consistency, not proof of its origin. Runtime profile activation and
per-rule setup-reference admission are intentionally separate from this boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import isfinite
from numbers import Integral, Real
from typing import Any, Mapping, Optional

from config_layer.state_identity import Direction


@dataclass(frozen=True)
class ATRObservation:
    value: Any
    producer_id: str
    period: int
    smoothing: str
    warmup: str
    alignment: str
    availability: str
    units: str
    bar_index: int
    bar_timestamp: datetime


@dataclass(frozen=True)
class ConstructionInputs:
    state_name: str
    direction: Any
    candle_open: Any
    candle_high: Any
    candle_low: Any
    candle_close: Any
    candle_index: Any
    engine_index: Any
    candle_timestamp: Any
    engine_atr_abs: Any
    atr: Optional[ATRObservation]


@dataclass(frozen=True)
class InputIssue:
    code: str
    field: str
    detail: str


@dataclass(frozen=True)
class InputAdmission:
    inputs: ConstructionInputs
    issues: tuple[InputIssue, ...]

    @property
    def accepted(self) -> bool:
        return not self.issues


@dataclass(frozen=True)
class RuleInputRejection:
    rule_id: str
    issues: tuple[InputIssue, ...]


def _finite(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, Real):
        return False
    try:
        return isfinite(value)
    except (OverflowError, TypeError, ValueError):
        return False


def _index(value: Any) -> bool:
    return isinstance(value, Integral) and not isinstance(value, bool) and value >= 0


def _utc(value: Any) -> bool:
    try:
        return isinstance(value, datetime) and value.utcoffset() == timedelta(0)
    except (TypeError, ValueError, OverflowError):
        return False


def inspect_candle_inputs(inputs: ConstructionInputs) -> tuple[InputIssue, ...]:
    """The shared OHLC/index/UTC checks, without ATR or setup admission."""
    issues: list[InputIssue] = []

    def reject(code: str, field: str, detail: str) -> None:
        issues.append(InputIssue(code, field, detail))

    prices = {name: getattr(inputs, f"candle_{name}") for name in ("open", "high", "low", "close")}
    for name, value in prices.items():
        if not _finite(value):
            reject("INVALID_CANDLE_VALUE", f"candle.{name}", "must be a finite real number")
    if all(_finite(value) for value in prices.values()):
        if (prices["high"] < max(prices["open"], prices["close"]) or
                prices["low"] > min(prices["open"], prices["close"]) or
                prices["high"] < prices["low"]):
            reject("INVALID_CANDLE_BOUNDS", "candle.ohlc", "high/low must contain open and close")
    for field in ("candle_index", "engine_index"):
        if not _index(getattr(inputs, field)):
            reject("INVALID_BAR_INDEX", field, "must be a nonnegative integer")
    if (_index(inputs.candle_index) and _index(inputs.engine_index) and
            inputs.candle_index != inputs.engine_index):
        reject("BAR_INDEX_MISMATCH", "candle.index", "must equal the engine decision index")
    if not _utc(inputs.candle_timestamp):
        reject("INVALID_BAR_TIMESTAMP", "candle.timestamp", "must be an aware UTC datetime")
    return tuple(issues)


def inspect_construction_inputs(
    inputs: ConstructionInputs, *, atr_contract: Mapping[str, Any], atr_period: int,
    phase: str = "construction",
) -> InputAdmission:
    """Check the common strict boundary without coercion, fallback or side effects.

    Timestamp equality binds a bar label, not a computed wall-clock close time.
    Availability is the declared producer stage; this function cannot certify that
    the caller actually waited for bar close. No partial-window values are invented.
    """
    issues = list(inspect_candle_inputs(inputs))

    def reject(code: str, field: str, detail: str) -> None:
        issues.append(InputIssue(code, field, detail))

    directional = {"SHADOW_PENDING", "SWEEP", "DISPLACEMENT", "EXPANSION"}
    allowed_states = directional | {"RANGE", "EXPIRED"}
    if phase == "confirmation":
        directional = {"RETEST"}
        allowed_states = directional
    elif phase != "construction":
        reject("INVALID_INPUT_PHASE", "phase", "unknown inspection phase")
    if inputs.state_name not in allowed_states:
        reject("UNSUPPORTED_INPUT_STATE", "state", "state does not belong to the requested inspection phase")
    allowed = (Direction.LONG, Direction.SHORT) if inputs.state_name in directional else tuple(Direction)
    if not isinstance(inputs.direction, Direction) or inputs.direction not in allowed:
        reject("INVALID_SETUP_DIRECTION", "setup.direction", "a directional setup requires LONG or SHORT")

    if not _finite(inputs.engine_atr_abs) or inputs.engine_atr_abs <= 0:
        reject("INVALID_ATR_VALUE", "engine.atr_abs", "strict admission requires finite positive ATR")
    atr = inputs.atr
    if not isinstance(atr, ATRObservation):
        reject("MISSING_ATR_PROVENANCE", "atr", "a producer observation is required")
        return InputAdmission(inputs, tuple(issues))
    if not _finite(atr.value) or atr.value <= 0:
        reject("INVALID_ATR_VALUE", "atr.value", "must be finite and positive")
    elif _finite(inputs.engine_atr_abs) and atr.value != inputs.engine_atr_abs:
        reject("ATR_VALUE_MISMATCH", "atr.value", "must equal the value consumed by the engine")
    if atr.units != "price":
        reject("ATR_UNITS_MISMATCH", "atr.units", "requires absolute price units; no conversion is inferred")
    if (not _index(atr_period) or atr_period == 0 or
            not _index(atr.period) or atr.period == 0 or atr.period != atr_period):
        reject("ATR_PERIOD_MISMATCH", "atr.period", "must equal the positive configured ATR period")
    for field, key in (("producer_id", "id"), ("smoothing", "smoothing"),
                       ("warmup", "warmup"), ("alignment", "alignment"),
                       ("availability", "availability")):
        expected = atr_contract.get(key)
        if not isinstance(expected, str) or not expected or getattr(atr, field) != expected:
            reject("ATR_PRODUCER_MISMATCH", f"atr.{field}", f"must match declared producer field {key}")
    if not _index(atr.bar_index) or atr.bar_index != inputs.candle_index:
        reject("ATR_BAR_MISMATCH", "atr.bar_index", "must identify the decision candle")
    if not _utc(atr.bar_timestamp) or atr.bar_timestamp != inputs.candle_timestamp:
        reject("ATR_BAR_MISMATCH", "atr.bar_timestamp", "must identify the same UTC bar label")
    return InputAdmission(inputs, tuple(issues))


def inspect_founding_inputs(
    admission: InputAdmission, *, required_inputs: list[str], setup: Any, handler: str,
) -> tuple[InputIssue, ...]:
    """Check only a founding rule's bound inputs; never perform lifecycle cleanup.

    RANGE has no prior sweep requirement. Inactive shadow memory is a valid empty
    bundle there; shadow resume requires an active, valid pending displacement.
    """
    required = set(required_inputs)
    codes = {
        "INVALID_CANDLE_VALUE": "candle.ohlc", "INVALID_CANDLE_BOUNDS": "candle.ohlc",
        "INVALID_BAR_INDEX": "candle.index", "BAR_INDEX_MISMATCH": "candle.index",
        "INVALID_BAR_TIMESTAMP": "candle.timestamp", "INVALID_SETUP_DIRECTION": "setup.direction",
    }
    issues = [i for i in admission.issues if codes.get(i.code, "atr_abs") in required]
    current = admission.inputs

    def reject(field: str, detail: str, code: str = "INVALID_SETUP_INPUT") -> None:
        issues.append(InputIssue(code, field, detail))

    def candle_reference(bar: Any, field: str) -> None:
        if bar is None:
            reject(field, "a stored candle is required", "MISSING_SETUP_INPUT")
            return
        values = [getattr(bar, k, None) for k in ("open", "high", "low", "close")]
        if not all(_finite(v) for v in values):
            reject(field, "stored OHLC must be finite")
        elif values[1] < max(values[0], values[3]) or values[2] > min(values[0], values[3]):
            reject(field, "stored OHLC bounds are inconsistent")
        index, stamp = getattr(bar, "index", None), getattr(bar, "timestamp", None)
        if not _index(index) or not _utc(stamp):
            reject(field, "stored candle needs an index and UTC bar label")
        elif ((_index(current.candle_index) and index > current.candle_index) or
              (_utc(current.candle_timestamp) and stamp > current.candle_timestamp)):
            reject(field, "stored candle cannot be from a future bar", "FUTURE_SETUP_INPUT")

    if "setup.active_range" in required:
        rng = setup.active_range
        if rng is None:
            reject("setup.active_range", "an active range is required", "MISSING_SETUP_INPUT")
        else:
            high, low = getattr(rng, "h_ref", None), getattr(rng, "l_ref", None)
            if not _finite(high) or not _finite(low) or high <= low:
                reject("setup.active_range", "range boundaries must be finite and ordered")
            formed = getattr(rng, "formed_at", None)
            if not _utc(formed):
                reject("setup.active_range", "range needs a UTC formation label")
            elif _utc(current.candle_timestamp) and formed > current.candle_timestamp:
                reject("setup.active_range", "range cannot be formed in the future", "FUTURE_SETUP_INPUT")
    if "setup.displacement_candle" in required:
        candle_reference(setup.displacement_candle, "setup.displacement_candle")
    if "setup.sweep_event" in required:
        sweep = setup.sweep_event
        if sweep is None:
            reject("setup.sweep_event", "a sweep is required", "MISSING_SETUP_INPUT")
        else:
            if (not isinstance(getattr(sweep, "direction", None), Direction) or
                    sweep.direction not in (Direction.LONG, Direction.SHORT) or
                    not _finite(getattr(sweep, "price", None)) or
                    not _index(getattr(sweep, "candle_index", None))):
                reject("setup.sweep_event", "sweep needs direction, finite price and index")
            elif _index(current.candle_index) and sweep.candle_index > current.candle_index:
                reject("setup.sweep_event", "sweep cannot be from a future bar", "FUTURE_SETUP_INPUT")
            candle_reference(getattr(sweep, "candle", None), "setup.sweep_event.candle")
            if getattr(sweep, "candle_index", None) != getattr(getattr(sweep, "candle", None), "index", None):
                reject("setup.sweep_event", "sweep and stored candle indices must agree")
            if getattr(sweep, "direction", None) != current.direction:
                reject("setup.sweep_event", "sweep and setup direction must agree")
    if "setup.shadow_memory" in required:
        ttl = setup.pending_displacement_ttl
        if not _index(ttl):
            reject("setup.shadow_memory", "shadow TTL must be a nonnegative integer")
        elif ttl > 0 or handler == "shadow_resume":
            candle_reference(setup.pending_displacement_candle, "setup.shadow_memory.candle")
            if (ttl == 0 or not isinstance(setup.pending_displacement_dir, Direction) or
                    setup.pending_displacement_dir not in (Direction.LONG, Direction.SHORT)):
                reject("setup.shadow_memory", "active shadow memory needs positive TTL and direction")
    return tuple(issues)
