"""FRC-267: backbone input-dimension contract must apply to actual encoded buffer."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected, backbone


@pytest.mark.xfail(strict=True, reason="FRC-267", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.runtime_types import EncodedTensor
    m = backbone()
    rejected(lambda: m.forward(EncodedTensor(data=[.2], dim=2)))

