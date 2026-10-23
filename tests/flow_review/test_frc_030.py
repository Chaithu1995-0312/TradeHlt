"""FRC-030: the router must use its injected classifier client."""
from pathlib import Path

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-030", raises=AssertionError)
def test_router_calls_injected_llm(tmp_path, monkeypatch):
    is_file = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else is_file(p))
    from agent.intent_router import IntentRouter
    from config_layer import llm_inference_client as llm

    monkeypatch.setattr(llm, "llm_chat", lambda *a, **k: "")  # forbid network access
    calls = []

    def injected(*a, **kw):
        calls.append(a)
        return '{"intent_key":"tune_only","confidence":0.9}'

    router = IntentRouter(injected, patterns_path=str(tmp_path / "missing.json"))
    router.classify("unclassified request", [])
    assert calls, "injected llm_chat_fn was not called"
