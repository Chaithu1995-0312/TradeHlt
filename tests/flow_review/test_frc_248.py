"""FRC-248: training_trigger design notes: corrupt disk input never raises, affected gate closes."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, trigger


@pytest.mark.xfail(strict=True, reason="FRC-248", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    t = trigger(sandbox)
    t.cfg.integrity_log.write_text("[]\n")
    try:
        opened, count = t._drift_gate_open()
    except AttributeError as exc:
        raise AssertionError(f"Malformed log escaped gate: {exc}") from exc
    assert not opened

