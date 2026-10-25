"""FRC-358: Monitor.total_queries counts query events, not a query plus its latency event."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config


@pytest.mark.xfail(strict=True, reason="FRC-358", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval import monitor as m
    monkeypatch.setattr(m.Monitor, "_get_current_commit", lambda self: "probe")
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=0, stdout="0"))
    obj = m.Monitor(retrieval_config(sandbox))
    obj.record_query("probe", 1)
    obj.record_query_latency("probe", .01)
    assert obj.snapshot().total_queries == 1

