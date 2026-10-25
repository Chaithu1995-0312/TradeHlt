"""FRC-271: BitNetModel module promises wrong weight dimensions fail immediately."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected, legacy_model, write_model


@pytest.mark.xfail(strict=True, reason="FRC-271", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.bitnet_inference import BitNetModel
    m = BitNetModel(write_model(sandbox, legacy_model()))
    rejected(lambda: m._linear([1., 2.], [[1., 2.], [3., 4.]], [0.]))

