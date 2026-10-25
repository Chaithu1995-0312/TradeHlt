"""FRC-261: BitNet specification 4.1 adapter table: identity adapter is pass-through."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-261", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from bitnet.adapters import IdentityAdapter
    from bitnet.runtime_types import HeadOutputs
    heads = HeadOutputs(.7, win_probability=.6, expected_rr=1.2, embedding=[.1, .2])
    p = IdentityAdapter(schema_version="probe", feature_dim=2).adapt(heads)
    assert p.heads.get("win_probability") == .6 and p.heads.get("expected_rr") == 1.2 and p.embedding == [.1, .2], p

