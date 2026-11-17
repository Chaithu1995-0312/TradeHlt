"""FRC-028: unrecognized LLM intent uses the unclassified confidence fallback.

Contract: tests/agent/test_agent_intent_router.py describes unclassified as confidence=0.0.
"""
import sys
from types import ModuleType

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-028", raises=AssertionError)
def test_unknown_llm_intent_resets_confidence(tmp_path, monkeypatch):
    from agent.intent_router import IntentRouter

    llm = ModuleType("config_layer.llm_inference_client")
    llm.llm_chat = lambda *a, **k: '{"intent_key":"unknown_frc028","confidence":0.95}'
    monkeypatch.setitem(sys.modules, llm.__name__, llm)
    patterns = tmp_path / "patterns.json"
    patterns.write_text("{}", encoding="utf-8")
    router = IntentRouter(llm.llm_chat, patterns_path=str(patterns))
    result = router.classify("an unclassified request", [])
    assert result["intent_key"] == "ask_user"
    assert result["mode"] is None
    assert result["confidence"] == 0.0, result
