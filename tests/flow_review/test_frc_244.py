"""FRC-244: save_model registers by instrument; registry active lookups are per instrument."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-244", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    import torch
    from training import trainer as t
    from core import model_registry as r
    monkeypatch.setattr(t, "MODELS_DIR", sandbox)
    calls = []
    monkeypatch.setattr(r, "register_tradenet", lambda *a, **kw: {})
    def active(*a, **kw):
        calls.append((a, kw))
        return "existing"
    monkeypatch.setattr(r, "get_active_tradenet", active)
    t.save_model(torch.nn.Linear(1, 1), "probe.pth", version="probe", instrument="EURUSD")
    assert calls and (calls[0][0] == ("EURUSD",) or calls[0][1].get("instrument") == "EURUSD"), calls

