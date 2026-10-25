"""FRC-250: training_trigger sample-gate doc: any disk error closes gate."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, trigger, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-250", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    t = trigger(sandbox)
    t.cfg.marker_path.write_text("{broken")
    write_jsonl(sandbox / "logs/a/opportunities.jsonl", [{}, {}, {}])
    assert t._has_enough_samples(2)[0] is False

