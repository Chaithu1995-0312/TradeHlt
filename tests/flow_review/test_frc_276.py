"""FRC-276: BitNetModel canonical loader promises runtime feature-order verification."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected, canonical_model, write_model


@pytest.mark.xfail(strict=True, reason="FRC-276", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet import bitnet_inference as m
    obj = canonical_model()
    obj["feature_order_hash"] = "definitely-incompatible"
    monkeypatch.setattr(m, "_CANONICAL_FOH", "")
    rejected(lambda: m.BitNetModel(write_model(sandbox, obj)))

