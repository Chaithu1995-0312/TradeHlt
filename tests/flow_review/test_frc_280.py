"""FRC-280: registry resolves repo-relative artifacts; loader must open that same artifact across cwd."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-280", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet import bitnet_registry as r
    monkeypatch.setattr(r, "_REPO_ROOT", sandbox)
    artifact = sandbox / "models/a.json"
    artifact.parent.mkdir()
    artifact.write_text("{}")
    p = sandbox / "registry.json"
    p.write_text(json.dumps({"v1": {"model_file": "models/a.json", "active": True}}))
    registry = r.BitNetRegistry(p).load()
    other = sandbox / "other"
    other.mkdir()
    monkeypatch.chdir(other)
    resolved = Path(registry.resolve_composition_model_path())
    assert resolved.resolve() == artifact.resolve(), str(resolved)

