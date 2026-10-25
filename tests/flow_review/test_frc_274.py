"""FRC-274: normalize_loaded promises inferred dimensions, never silent reinterpretation."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, legacy_model


@pytest.mark.xfail(strict=True, reason="FRC-274", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.model_contract import normalize_loaded
    obj = legacy_model()
    obj["layer1_w"] = [[1.] * 3]
    try:
        meta = normalize_loaded(obj)
    except (ValueError, RuntimeError):
        return
    assert meta["feature_dim"] == 3, meta

