"""FRC-308: Spec IHeads.load_weights(envelope.heads); missing learned weights cannot be a random substitute."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, rejected, envelope


@pytest.mark.xfail(strict=True, reason="FRC-308", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.composition import load_bitlinear_composition
    rejected(lambda: load_bitlinear_composition(envelope(heads={})))

