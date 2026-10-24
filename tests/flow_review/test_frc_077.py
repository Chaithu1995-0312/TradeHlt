"""FRC-077: ops.incident_pack's tool contract confines output to results/incidents/."""
from pathlib import Path
import pytest
from _t037_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-077", raises=AssertionError)
def test_incident_paths_stay_under_incidents(sandbox, monkeypatch):
    from agent.modes import ops_mode as o
    monkeypatch.setattr(o, "_REPO", sandbox)
    attempted = []
    monkeypatch.setattr(Path, "write_text", lambda p, text, **kw: attempted.append(p.resolve()) or len(text))
    o._incident_pack("results/../../ESCAPE")
    assert attempted
    assert all(p.is_relative_to(sandbox / "results" / "incidents") for p in attempted), attempted
