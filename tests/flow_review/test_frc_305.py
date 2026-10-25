"""FRC-305: MultiHead optional heads consume the same declared latent width (spec 4.1)."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected


@pytest.mark.xfail(strict=True, reason="FRC-305", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.heads import MultiHead
    heads = {"confidence": {"weight": [[1., 1.]], "bias": [0.]},
             "win_probability": {"weight": [[1.]], "bias": [0.]}}
    rejected(lambda: MultiHead.from_envelope(heads, latent_dim=2))

