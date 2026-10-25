"""FRC-275: BitNet specification encoder contract enforces artifact feature_order_hash."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected, canonical_model, write_model


@pytest.mark.xfail(strict=True, reason="FRC-275", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.bitnet_inference import BitNetModel
    obj = canonical_model()
    obj["feature_order_hash"] = ""
    rejected(lambda: BitNetModel(write_model(sandbox, obj)))

