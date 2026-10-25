"""FRC-309: validate_model_bundle promises layout and sha256 validation of the complete bundle."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected, envelope, bundle


@pytest.mark.xfail(strict=True, reason="FRC-309", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.model_bundle import validate_model_bundle
    root = bundle(sandbox)
    (root / "sha256.txt").write_text("")
    obj = json.loads((root / "envelope.json").read_text())
    obj["heads"]["confidence"]["bias"] = [999.]
    (root / "envelope.json").write_text(json.dumps(obj))
    rejected(lambda: validate_model_bundle(root))

