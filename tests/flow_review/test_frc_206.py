"""FRC-206: feature_schema session domain follows SessionOrdinal.CLOSED=4."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, features, stage_record


@pytest.mark.xfail(strict=True, reason="FRC-206", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from training.stage1_dataset_builder import validate_record_shape
    from features.session_classifier import SessionOrdinal
    raw = stage_record()
    raw["features"]["session"] = float(SessionOrdinal.CLOSED)
    ok, reason, norm = validate_record_shape(raw, "STRICT")
    assert ok, reason

