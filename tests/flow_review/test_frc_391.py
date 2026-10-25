"""FRC-391: include_historical=False applies to the complete retrieval request."""
import pytest
from _t042_support import sandbox, retriever, hit


@pytest.mark.xfail(strict=True, reason="FRC-391", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    r, calls = retriever(sandbox, monkeypatch, [hit("a")], [hit("b", "INTENDED")])
    r.retrieve("probe", top_k=2, ensure_domains=["INTENDED"], include_historical=False)
    assert len(calls) == 2
    assert calls[0]["include_historical"] is False
    assert calls[1]["include_historical"] is False, calls
