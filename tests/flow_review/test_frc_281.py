"""FRC-281: BitNetRegistry.load explicitly enforces at most one active record."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected


@pytest.mark.xfail(strict=True, reason="FRC-281", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.bitnet_registry import BitNetRegistry
    p = sandbox / "registry.json"
    p.write_text(json.dumps({"a": {"version": "same", "model_file": "a.json", "active": True},
                             "b": {"version": "same", "model_file": "b.json", "active": True}}))
    rejected(lambda: BitNetRegistry(p).load())

