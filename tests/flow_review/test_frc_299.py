"""FRC-299: encoders _require_finite rejects non-finite tensors; normalization must preserve that invariant."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-299", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    import math
    from bitnet.encoders import Canonical38Encoder
    try:
        enc = Canonical38Encoder(["a"], mean=[0.], std=[float("nan")])
        result = enc.encode({"a": 1.})
    except ValueError:
        return
    assert all(math.isfinite(v) for v in result.data), result

