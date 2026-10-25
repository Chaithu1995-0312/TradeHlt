"""FRC-356: CLAUDE 6.7 and integration module: retrieval is not grounding; UNKNOWN must not become grounded."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-356", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from retrieval import claude_integration as ci
    from retrieval.retriever import ContextAssembly, HybridResult
    ctx = ContextAssembly("FM-041", [HybridResult("probe", "FM-041", 1., ids="FM-041")], 1)
    pipe = SimpleNamespace(retrieve_assembly=lambda *a, **kw: ctx)
    result = ci.EnterpriseGate(pipe).verify("FM-041")
    assert result["grounding"] and all(x["status"] != "GROUNDED" for x in result["grounding"]), result
    assert result["grounded"] is False and result["score"] == 0., result

