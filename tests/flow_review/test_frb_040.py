"""FRB-040: querying one transition bar must preserve complete run-series evidence."""
import pytest

from identity.hashes import sha256_bytes
from identity.query import IdentityQuery
from identity.store import IdentityStore


@pytest.mark.xfail(strict=True, reason="FRB-040")
def test_bar_query_uses_complete_event_series(tmp_path):
    corpus = b"synthetic two-bar corpus"
    topology = b'{"RANGE":["SWEEP"]}'
    base = dict(instrument="XAUUSD", timeframe="M15", corpus_sha256=sha256_bytes(corpus),
                open=100, high=101, low=99, close=100, volume=1)
    first = dict(base, bar_open_ts="2024-06-05T10:00:00")
    second = dict(base, bar_open_ts="2024-06-05T10:15:00")
    store = IdentityStore(tmp_path / "identity")
    for bar in (first, second):
        assert store.write("L0", bar, {"corpus": corpus}).preserved
    common = dict(producer_id="engine", topology_id=sha256_bytes(topology), track_id="execution_tf")
    reset = dict(first, **common, state_from="RANGE", state_to="RANGE", event_kind="RESET")
    transition = dict(second, **common, state_from="RANGE", state_to="SWEEP", event_kind="STATE_TRANSITION")
    for event in (reset, transition):
        assert store.write("L3_EVENT", event, {"topology": topology}).preserved
    store.close()
    store = IdentityStore(tmp_path / "identity")
    query = IdentityQuery(store)
    events = query.preserved("L3_EVENT")
    assert len(events) == 2
    assert store.read_event_series(events).preserved
    replay = query.at_l0(second)
    assert replay.recovered
    assert len(replay.l3_events) == 1
    assert replay.l3_event_series is not None
    assert replay.l3_event_series.status == "PRESERVED", "one-bar slice must not declare the stored series incomplete"
