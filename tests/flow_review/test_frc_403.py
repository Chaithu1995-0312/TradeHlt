"""FRC-403: _structural_boost documents exact symbol/heading matches."""
import pytest
from _t042_support import sandbox, vector, add


@pytest.mark.xfail(strict=True, reason="FRC-403", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    store = vector(sandbox, monkeypatch)
    add(store, sandbox, heading="id")
    assert store._structural_boost("id")["old"] > 0
    assert not store._structural_boost("consider"), store._structural_boost("consider")
