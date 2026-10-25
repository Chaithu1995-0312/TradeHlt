"""FRC-232: rr_to_class defines big win only for rr >= 2; NaN belongs to no class."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, features


@pytest.mark.xfail(strict=True, reason="FRC-232", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from features.dataset_builder import rr_to_class
    try:
        result = rr_to_class(float("nan"))
    except (ValueError, TypeError):
        return
    assert result not in (0, 1, 2, 3), result

