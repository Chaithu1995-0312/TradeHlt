"""FRB-033: missing topology must fail closed at real identity entry points."""
import pytest

from identity.check import identity_check, identity_check_event_series
from identity.hashes import sha256_bytes


@pytest.mark.xfail(strict=True, reason="FRB-033")
@pytest.mark.parametrize("entrypoint", ["event", "series"])
def test_missing_topology_is_unidentified(entrypoint):
    topology = b'{"RANGE":["SWEEP"]}'
    common = dict(instrument="XAUUSD", timeframe="M15", bar_open_ts="2024-06-05T10:15:00",
                  corpus_sha256=sha256_bytes(b"synthetic"), producer_id="engine",
                  topology_id=sha256_bytes(topology), track_id="execution_tf")
    event = dict(common, state_from="RANGE", state_to="RANGE", event_kind="RESET")
    assert identity_check("L3_EVENT", event, snapshots={"topology": topology}).preserved
    occupancy = identity_check("L3_OCCUPANCY", dict(common, state="RANGE"), snapshots={})
    assert occupancy.status == "UNIDENTIFIED"
    result = (identity_check("L3_EVENT", event, snapshots={}) if entrypoint == "event"
              else identity_check_event_series([event]))
    assert result.status == occupancy.status, "missing topology must be UNIDENTIFIED for events too"
