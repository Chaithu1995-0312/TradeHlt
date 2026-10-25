"""FRC-227: save_gaussian_model docstring: NEVER overwrites."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-227", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from training import trainer as t
    monkeypatch.setattr(t, "MODELS_DIR", sandbox)
    target = sandbox / "same.json"
    target.write_text("original artifact", encoding="utf-8")
    obj = SimpleNamespace(to_dict=lambda: {})
    try:
        t.save_gaussian_model(obj, obj, {}, name="same.json")
    except (FileExistsError, ValueError):
        return
    assert target.read_text() == "original artifact"

