"""FR-132: numpy boolean in an engine payload prevents structured persistence."""
import json
import logging
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FR-132")
def test_collect_serializes_numpy_boolean(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from core import collector
    import numpy as np

    lines = []
    monkeypatch.setattr(collector, "_log", SimpleNamespace(info=lines.append))
    monkeypatch.setenv("COLLECTOR_ZONEGATE_SCORE_KEY", "zone")
    collector.collect("tiny", {}, {"crt": {"score": 0.5, "valid": np.bool_(True)}}, {})
    assert json.loads(lines[0])["engines_raw"]["crt"]["valid"] is True
