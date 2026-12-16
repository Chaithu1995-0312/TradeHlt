"""Causal, setup-bound lifecycle observations (FM-337..339).

These observations do not authorize entries, choose stops or change engine state.
Indices count completed observations in one explicitly named clock stream.
"""
from dataclasses import dataclass
from datetime import datetime
from math import isfinite, nan
from numbers import Integral, Real


class LifecycleBindingError(ValueError):
    """A measurement cannot establish its causal reference identity."""


@dataclass(frozen=True)
class LifecycleObservation:
    instrument: str
    timeframe: str
    clock_id: str
    setup_id: str
    index: int
    decision_at: datetime
    close: float
    atr_absolute: float
    price_basis_id: str
    atr_definition_id: str


@dataclass(frozen=True)
class LifecycleReference:
    instrument: str
    timeframe: str
    clock_id: str
    setup_id: str
    event_id: str
    event_kind: str
    index: int
    available_at: datetime
    direction: int | None
    price_basis_id: str
    parent_setup_id: str | None = None
    invalidation_level: float | None = None
    invalidation_reference_id: str | None = None


def _finite(value):
    return isinstance(value, Real) and not isinstance(value, bool) and isfinite(value)


def _index(value):
    return isinstance(value, Integral) and not isinstance(value, bool) and value >= 0


def _direction(value):
    return _finite(value) and value in (-1, 0, 1)


def _published(reference, observation, *, parent=False):
    if not isinstance(reference, LifecycleReference) or not isinstance(observation, LifecycleObservation):
        raise LifecycleBindingError("typed observation and reference required")
    for value in (reference.instrument, reference.timeframe, reference.clock_id,
                  reference.setup_id, reference.event_id, reference.event_kind,
                  observation.instrument, observation.timeframe, observation.clock_id,
                  observation.setup_id, observation.price_basis_id, observation.atr_definition_id,
                  reference.price_basis_id):
        if not isinstance(value, str) or not value.strip():
            raise LifecycleBindingError("missing identity")
    if not _index(reference.index) or not _index(observation.index):
        raise LifecycleBindingError("invalid completed-bar index")
    for stamp in (reference.available_at, observation.decision_at):
        if not isinstance(stamp, datetime) or stamp.tzinfo is None or stamp.utcoffset() is None:
            raise LifecycleBindingError("availability requires timezone-aware timestamps")
    if reference.available_at > observation.decision_at:
        raise LifecycleBindingError("reference is not yet published")
    if reference.instrument != observation.instrument:
        raise LifecycleBindingError("instrument mismatch")
    if reference.price_basis_id != observation.price_basis_id:
        raise LifecycleBindingError("price basis mismatch")
    if not parent:
        if (reference.timeframe, reference.clock_id, reference.setup_id) != (
                observation.timeframe, observation.clock_id, observation.setup_id):
            raise LifecycleBindingError("setup/timeframe/clock mismatch")
        if reference.index > observation.index:
            raise LifecycleBindingError("future event index")


def lifecycle_event_age_bars(observation, reference):
    """FM-337: completed bars since this setup's explicitly selected event."""
    _published(reference, observation)
    return observation.index - reference.index


def lifecycle_invalidation_distance_atr(observation, reference):
    """FM-338: signed distance to the declared setup invalidation, in price ATR."""
    _published(reference, observation)
    if not isinstance(reference.invalidation_reference_id, str) or not reference.invalidation_reference_id.strip():
        raise LifecycleBindingError("missing declared invalidation reference")
    if (not _direction(reference.direction) or reference.direction == 0
            or not all(_finite(v) for v in (observation.close, reference.invalidation_level,
                                            observation.atr_absolute))
            or observation.atr_absolute <= 0):
        return nan
    value = reference.direction * (observation.close - reference.invalidation_level) / observation.atr_absolute
    return value if isfinite(value) else nan


def parent_child_direction_agreement(observation, reference, parent):
    """FM-339: +1 agreement, -1 opposition, 0 known neutral; unknown is NaN."""
    _published(reference, observation)
    _published(parent, observation, parent=True)
    order = {"W1": 0, "D1": 1, "H4": 2, "H1": 3, "M15": 4}
    if (reference.parent_setup_id != parent.setup_id
            or reference.timeframe not in order or parent.timeframe not in order
            or order[parent.timeframe] >= order[reference.timeframe]):
        raise LifecycleBindingError("invalid parent-child binding")
    if not _direction(parent.direction) or not _direction(reference.direction):
        return nan
    return parent.direction * reference.direction
