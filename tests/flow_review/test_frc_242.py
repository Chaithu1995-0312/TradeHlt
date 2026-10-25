"""FRC-242: training-calibration requires calibration evidence before model promotion."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox


@pytest.mark.xfail(strict=True, reason="FRC-242", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    import torch
    from training import trainer as t
    from core import model_registry as r
    monkeypatch.setattr(t, "MODELS_DIR", sandbox)
    calls = []
    monkeypatch.setattr(r, "register_tradenet", lambda *a, **kw: {})
    monkeypatch.setattr(r, "get_active_tradenet", lambda *a, **kw: None)
    monkeypatch.setattr(r, "promote_tradenet", lambda *a, **kw: (calls.append((a, kw)) or (True, "promoted")))
    t.save_model(torch.nn.Linear(1, 1), "probe.pth", metrics={"accuracy": 1.}, version="probe")
    assert not calls, calls

