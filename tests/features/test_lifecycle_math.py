"""Definition examples and adversarial reference tests for FM-337..339."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from math import isnan

import pytest

from features.lifecycle_math import (
    LifecycleBindingError, LifecycleObservation, LifecycleReference,
    lifecycle_event_age_bars, lifecycle_invalidation_distance_atr,
    parent_child_direction_agreement,
)
from features.formula_registry import compute_derived

NOW = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
OBS = LifecycleObservation("XAUUSD", "M15", "corpus-A:M15", "child-1", 100, NOW, 110., 5., "MT5-BID", "TR14-price-complete")
REF = LifecycleReference("XAUUSD", "M15", "corpus-A:M15", "child-1", "event-1",
                         "SWEEP", 96, NOW-timedelta(hours=1), 1, "MT5-BID", "parent-1", 100., "stop-ref-v1")
PARENT = LifecycleReference("XAUUSD", "H1", "corpus-A:H1", "parent-1", "event-p",
                            "DISPLACEMENT", 10000, NOW-timedelta(hours=2), 1, "MT5-BID")


def test_worked_examples_through_registry():
    assert compute_derived("lifecycle_event_age_bars", observation=OBS, reference=REF) == 4
    assert compute_derived("lifecycle_invalidation_distance_atr", observation=OBS, reference=REF) == 2
    assert compute_derived("parent_child_direction_agreement", observation=OBS, reference=REF, parent=PARENT) == 1


@pytest.mark.parametrize("changes", [
    {"instrument": "EURUSD"}, {"setup_id": "other"}, {"timeframe": "H4"},
    {"clock_id": "corpus-B:M15"}, {"price_basis_id": "MT5-ASK"}, {"index": 101}, {"index": -1}, {"index": 96.5},
    {"index": True}, {"event_id": ""}, {"event_kind": ""},
    {"available_at": NOW+timedelta(microseconds=1)}, {"available_at": NOW.replace(tzinfo=None)},
])
@pytest.mark.parametrize("fn", [lifecycle_event_age_bars, lifecycle_invalidation_distance_atr])
def test_refuse_wrong_or_future_child_reference(changes, fn):
    with pytest.raises(LifecycleBindingError):
        fn(OBS, replace(REF, **changes))


@pytest.mark.parametrize("direction,close,expected", [(1,110,2),(-1,110,-2),(1,100,0),(-1,90,2),(1,90,-2)])
def test_signed_unclipped_invalidation(direction, close, expected):
    assert lifecycle_invalidation_distance_atr(replace(OBS,close=close),replace(REF,direction=direction)) == expected


@pytest.mark.parametrize("atr", [0,-1,float("nan"),float("inf"),None,True])
def test_bad_atr_unavailable(atr):
    assert isnan(lifecycle_invalidation_distance_atr(replace(OBS,atr_absolute=atr),REF))


@pytest.mark.parametrize("parent,child,expected", [(1,1,1),(1,-1,-1),(-1,-1,1),(-1,1,-1),(0,1,0),(1,0,0)])
def test_direction_table(parent,child,expected):
    assert parent_child_direction_agreement(OBS,replace(REF,direction=child),replace(PARENT,direction=parent)) == expected


@pytest.mark.parametrize("direction", [None, float("nan"), 2, True])
def test_unknown_direction_is_not_neutral(direction):
    assert isnan(parent_child_direction_agreement(OBS,REF,replace(PARENT,direction=direction)))
    assert isnan(parent_child_direction_agreement(OBS,replace(REF,direction=direction),PARENT))


@pytest.mark.parametrize("changes", [{"setup_id":"wrong"},{"instrument":"EURUSD"},
    {"timeframe":"M15"},{"timeframe":"M5"},{"available_at":NOW+timedelta(seconds=1)}])
def test_parent_binding_and_publication(changes):
    with pytest.raises(LifecycleBindingError):
        parent_child_direction_agreement(OBS,REF,replace(PARENT,**changes))


def test_boundary_and_reference_requirement():
    assert lifecycle_event_age_bars(OBS,replace(REF,index=100,available_at=NOW)) == 0
    with pytest.raises(LifecycleBindingError):
        lifecycle_invalidation_distance_atr(OBS,replace(REF,invalidation_reference_id=None))
    with pytest.raises(LifecycleBindingError):
        lifecycle_event_age_bars(OBS,None)


def test_scale_and_direction_symmetry():
    for scale in (.01,1,100):
        o=replace(OBS,close=OBS.close*scale,atr_absolute=OBS.atr_absolute*scale)
        r=replace(REF,invalidation_level=REF.invalidation_level*scale)
        assert lifecycle_invalidation_distance_atr(o,r) == pytest.approx(2)
        assert lifecycle_invalidation_distance_atr(o,replace(r,direction=-1)) == pytest.approx(-2)
