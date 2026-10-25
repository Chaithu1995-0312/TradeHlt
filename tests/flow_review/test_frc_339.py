"""FRC-339: Monitor indexes commit_hash per index event and reports indexed_commit_hash."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, retrieval_config


@pytest.mark.xfail(strict=True, reason="FRC-339", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval.monitor import Monitor
    commits = iter(["oldcommit123456", "newcommit123456", "newcommit123456"])
    monkeypatch.setattr(Monitor, "_get_current_commit", lambda self: next(commits))
    m = Monitor(retrieval_config(sandbox))
    m.record_index(1, 2)
    assert m._indexed_commit == "newcommit123456", m._indexed_commit

