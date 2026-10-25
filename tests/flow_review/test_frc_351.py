"""FRC-351: get_context ensure_domains must reach Retriever.retrieve ensure_domains contract."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-351", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval import claude_integration as ci
    seen = {}
    class Pipe:
        config = SimpleNamespace(top_k_default=10)
        def retrieve_assembly(self, **kw):
            seen.update(kw)
            return "context"
    monkeypatch.setattr(ci, "_get_pipeline", lambda: Pipe())
    ci.get_context("probe", ensure_domains=["CURRENT"])
    assert seen.get("ensure_domains") == ["CURRENT"], seen

