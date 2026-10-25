"""FRC-246: training_trigger design notes: corrupt marker closes affected gate."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, trigger


@pytest.mark.xfail(strict=True, reason="FRC-246", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    t = trigger(sandbox)
    t.cfg.marker_path.write_text("{broken")
    assert t._cooldown_elapsed(6) is False

