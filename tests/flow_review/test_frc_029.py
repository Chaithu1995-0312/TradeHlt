"""FRC-029: malformed classifier confidence must fall back to ask_user."""
from pathlib import Path

import pytest


@pytest.mark.xfail(strict=True, reason="FRC-029", raises=ValueError)
def test_nonnumeric_llm_confidence_falls_back(tmp_path, monkeypatch):
    is_file = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda p: False if p.name == ".env" else is_file(p))
    from agent.intent_router import IntentRouter
    from config_layer import llm_inference_client as llm

    monkeypatch.setattr(llm, "llm_chat", lambda *a, **k: '{"intent_key":"tune_only","confidence":"high"}')
    router = IntentRouter(lambda *a, **k: "", patterns_path=str(tmp_path / "missing.json"))
    assert router.classify("unclassified request", [])["intent_key"] == "ask_user"
