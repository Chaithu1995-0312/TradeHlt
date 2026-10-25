"""FRC-392: min_score is the caller's result threshold, including domain backfill."""
import pytest
from _t042_support import sandbox, retriever, hit


@pytest.mark.xfail(strict=True, reason="FRC-392", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    r, calls = retriever(sandbox, monkeypatch, [hit("a", score=2)], [hit("b", "INTENDED", score=.1)])
    result = r.retrieve("probe", top_k=2, ensure_domains=["INTENDED"], min_score=1.)
    assert len(calls) == 2
    assert all(h.score >= 1. for h in result.chunks), result.chunks
