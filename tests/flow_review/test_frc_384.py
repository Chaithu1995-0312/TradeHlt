"""FRC-384: Monitor tracks relevance accuracy in its current metrics snapshot."""
from types import SimpleNamespace
import pytest
from _t042_support import sandbox, retrieval_config


@pytest.mark.xfail(strict=True, reason="FRC-384", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval import monitor as m
    monkeypatch.setattr(m.Monitor, "_get_current_commit", lambda self: "synthetic")
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0, stdout="0"))
    monitor = m.Monitor(retrieval_config(sandbox))
    result = monitor.record_relevance("probe", ["b", "a"], ["a", "c"])
    assert result == {"recall_at_k": .5, "mrr": .5}
    snapshot = monitor.snapshot()
    assert (snapshot.recall_at_k, snapshot.mrr) == (.5, .5), snapshot
