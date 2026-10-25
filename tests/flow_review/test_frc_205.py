"""FRC-205: stage1 locked design decision 3: never silently zero-fill canonical features."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, features, stage_record


@pytest.mark.xfail(strict=True, reason="FRC-205", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from training.stage1_dataset_builder import validate_record_shape
    raw = stage_record()
    raw["features"]["atr"] = None
    ok, reason, norm = validate_record_shape(raw, "STRICT")
    assert not ok, norm

