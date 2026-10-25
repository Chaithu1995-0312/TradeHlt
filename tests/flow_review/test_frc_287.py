"""FRC-287: BitNetRunner module fail-closed contract: dimension mismatches emit and RAISE RuntimeError."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, features


@pytest.mark.xfail(strict=True, reason="FRC-287", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet import bitnet_runner as r
    m = r.BitNetRunner.__new__(r.BitNetRunner)
    m._legacy_feature_subset = []
    m.expected_input_dim = len(features()) + 1
    m.model = SimpleNamespace(schema_version="bitnet_v3", feature_order_hash="probe")
    m._debug = False
    events = []
    monkeypatch.setattr(r, "emit_integrity_event", lambda *a, **kw: events.append(a))
    try:
        result = m.predict(features())
    except RuntimeError:
        assert events
        return
    raise AssertionError(f"Mismatch swallowed as prediction: {result}")

