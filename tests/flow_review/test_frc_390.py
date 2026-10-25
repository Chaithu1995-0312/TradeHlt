"""FRC-390: ensure_domains should retain the requested class when k permits it."""
import pytest
from _t042_support import sandbox, retriever, hit


@pytest.mark.xfail(strict=True, reason="FRC-390", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    r, calls = retriever(sandbox, monkeypatch, [hit("a", score=10), hit("b", score=9)],
                         [hit("c", "INTENDED", score=1)])
    result = r.retrieve("probe", top_k=2, ensure_domains=["INTENDED"])
    assert len(calls) == 2
    assert "INTENDED" in result.domains_covered, result.chunks
