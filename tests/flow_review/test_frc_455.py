"""FRC-455: an upsert must not destroy an unreadable existing map."""
import pytest
from _t044_support import fr006_temp_patch, sandbox


@pytest.mark.xfail(strict=True, reason="FRC-455", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from utils import run_id_last_ran as m
    monkeypatch.setattr(m, "_INDEX_DIR", sandbox)
    monkeypatch.setattr(m, "_MAP_PATH", sandbox / "map.json")
    monkeypatch.setattr(m, "_HIST_PATH", sandbox / "history.jsonl")
    assert m.record_run_last_ran("existing", when="2026-01-01T00:00:00Z")
    original = m._MAP_PATH.read_bytes() + b"corrupt-tail"
    m._MAP_PATH.write_bytes(original)
    m.record_run_last_ran("new", when="2026-01-02T00:00:00Z")
    assert m._MAP_PATH.read_bytes() == original, "Unreadable map destroyed by an upsert"
