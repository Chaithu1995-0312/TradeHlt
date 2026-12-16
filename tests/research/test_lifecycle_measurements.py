from dataclasses import replace
from datetime import datetime, timezone
from math import isnan

import pytest

from features.lifecycle_math import LifecycleObservation, LifecycleReference, LifecycleBindingError
from research.study.lifecycle_profiles import round1_lifecycle_measurements
from research.study.input_selection import candidate_inputs


def fixtures():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    o=LifecycleObservation("XAUUSD","M15","train:M15","s1",20,now,110,5,"MT5-BID","TR14-price-complete")
    r=LifecycleReference("XAUUSD","M15","train:M15","s1","e1","SWEEP",16,now,1,"MT5-BID","p1",100,"i1")
    p=LifecycleReference("XAUUSD","H1","train:H1","p1","ep","EXPANSION",1000,now,-1,"MT5-BID")
    return o,r,p


def test_packet_retains_identity_and_definition_hashes():
    o,r,p=fixtures()
    packet=round1_lifecycle_measurements(o,r,p)
    assert {k:v["value"] for k,v in packet["measurements"].items()} == {"FM-337":4,"FM-338":2,"FM-339":-1}
    assert packet["reference"]["invalidation_reference_id"] == "i1"
    assert packet["parent"]["setup_id"] == "p1"
    assert packet["engine_inputs_changed"] is False
    assert all(len(v["definition_sha256"]) == 64 for v in packet["measurements"].values())
    import json
    json.dumps(packet,allow_nan=False)
    assert (o,r,p) == fixtures()


def test_missing_parent_explicitly_unavailable():
    o,r,_=fixtures()
    v=round1_lifecycle_measurements(o,r)["measurements"]["FM-339"]
    assert not v["available"] and v["value"] is None
    assert v["reason"] == "PARENT_REFERENCE_UNAVAILABLE"


def test_wrong_binding_rejects_packet():
    o,r,p=fixtures()
    with pytest.raises(LifecycleBindingError):
        round1_lifecycle_measurements(o,replace(r,setup_id="wrong"),p)


def test_event_bound_metrics_never_become_unbound_candle_inputs():
    candidates, excluded=candidate_inputs()
    ids={"FM-337","FM-338","FM-339"}
    assert not ids.intersection(c.fm_id for c in candidates)
    assert set(excluded["requires_event_binding"]) == ids
