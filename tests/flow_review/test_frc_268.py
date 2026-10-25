"""FRC-268: BitNetModel.predict API documents signed bullish/bearish scores for its supported models."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, legacy_model, write_model


@pytest.mark.xfail(strict=True, reason="FRC-268", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.bitnet_inference import BitNetModel
    obj = legacy_model()
    obj["out_w"] = [[-10.]]
    m = BitNetModel(write_model(sandbox, obj))
    score = m.predict([1.] * 6)
    assert score < -.5, score

