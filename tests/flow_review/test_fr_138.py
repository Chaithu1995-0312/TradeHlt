"""FR-138: collector's exception reporting raises again on the raw numpy payload."""
import json
import logging
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FR-138")
def test_collector_error_handler_does_not_raise_on_raw_numpy_payload(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from core import collector
    import numpy as np

    lines = []
    monkeypatch.setattr(collector, "_log", SimpleNamespace(info=lines.append))
    monkeypatch.setenv("COLLECTOR_ZONEGATE_SCORE_KEY", "zone")
    collector.Collector().log({"features": {"id": "tiny"},
                               "engines": {"crt": {"valid": np.bool_(True)}}})
    assert len(lines) == 1
    assert json.loads(lines[0])["error"]
