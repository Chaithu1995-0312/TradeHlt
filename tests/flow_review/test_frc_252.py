"""FRC-252: training_trigger sample-gate doc: any disk error closes gate, never partial totals."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from _t041_support import sandbox, trigger, write_jsonl


@pytest.mark.xfail(strict=True, reason="FRC-252", raises=AssertionError)
def test_contract(sandbox, monkeypatch):
    from pathlib import Path
    t = trigger(sandbox)
    good = write_jsonl(sandbox / "logs/a/opportunities.jsonl", [{}, {}, {}])
    bad = write_jsonl(sandbox / "logs/b/opportunities.jsonl", [{}])
    original = Path.open
    def open_checked(path, *a, **kw):
        if path == bad:
            raise OSError("probe unreadable")
        return original(path, *a, **kw)
    monkeypatch.setattr(Path, "open", open_checked)
    assert t._has_enough_samples(2)[0] is False

