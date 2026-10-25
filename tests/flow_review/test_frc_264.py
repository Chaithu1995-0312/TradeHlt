"""FRC-264: parse_bitlinear_layer documents W(out,in); every row must have declared in width."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected


@pytest.mark.xfail(strict=True, reason="FRC-264", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.layers import parse_bitlinear_layer
    rejected(lambda: parse_bitlinear_layer({"in": 2, "out": 2, "W_ternary": [[1., 0.], []], "scale": [1., 1.]}))

