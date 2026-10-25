"""FRC-401: VectorStore.hybrid_search must accept its declared RetrievalConfig type."""
import pytest
from _t042_support import sandbox, vector, add


@pytest.mark.xfail(strict=True, reason="FRC-401", raises=AttributeError)
def test_contract(sandbox, monkeypatch):
    store = vector(sandbox, monkeypatch, legacy_config=False)
    add(store, sandbox, heading="uniqueword")
    store.persist()
    results = store.hybrid_search("uniqueword")
    assert results
