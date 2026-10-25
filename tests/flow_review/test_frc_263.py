"""FRC-263: BitLinear residual family requires both residual stages to be H by H."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected, envelope, backbone


@pytest.mark.xfail(strict=True, reason="FRC-263", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    obj = envelope()
    stages = obj["backbone"]["stages"]
    stages[1] = {"W_ternary": [[1., 0.]], "scale": [1.]}
    rejected(lambda: backbone(stages))

