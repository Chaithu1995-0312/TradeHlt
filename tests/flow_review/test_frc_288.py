"""FRC-288: BitNetRunner module: threshold file absence must emit CRITICAL, never silent."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-288", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet import bitnet_runner as r
    m = r.BitNetRunner.__new__(r.BitNetRunner)
    m._config = {"bitnet_thresholds_path": str(sandbox / "absent.json")}
    events = []
    monkeypatch.setattr(r, "emit_integrity_event", lambda *a, **kw: events.append(a))
    m._load_thresholds()
    assert any("CRITICAL" in e for e in events), events

