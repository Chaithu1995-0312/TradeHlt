"""FRC-265: layers weights-path comment and inference schema declare binary weights in {0,1}."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected


@pytest.mark.xfail(strict=True, reason="FRC-265", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.layers import parse_bitlinear_layer
    rejected(lambda: parse_bitlinear_layer({"weights": [[.5]], "scale": [1.]}))

