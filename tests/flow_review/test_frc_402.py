"""FRC-402: hybrid_search documents domain_filter as restricting all results."""
import pytest
from _t042_support import sandbox, vector, add


@pytest.mark.xfail(strict=True, reason="FRC-402", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    store = vector(sandbox, monkeypatch)
    add(store, sandbox, "allowed", "uniqueword", "CURRENT")
    add(store, sandbox, "excluded", "otherword", "HISTORICAL", heading="uniqueword")
    store.persist()
    results = store.hybrid_search("uniqueword", domain_filter="CURRENT")
    assert any(h.chunk_id == "allowed" for h in results), results
    assert all(h.domain == "CURRENT" for h in results), results
