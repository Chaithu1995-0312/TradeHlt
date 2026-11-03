"""FR-137: no established alternate identity contract; characterize the documented adapter.

No xfail: tests/test_collector_fusion_persistence.py supplies identity in features.id.
"""
import json
import logging
from types import SimpleNamespace


def test_collector_uses_feature_identity_or_explicit_unknown(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from core import collector

    lines = []
    monkeypatch.setattr(collector, "_log", SimpleNamespace(info=lines.append))
    monkeypatch.setenv("COLLECTOR_ZONEGATE_SCORE_KEY", "zone")
    collector.Collector().log({"id": "top-level", "features": {"id": "feature-id"}})
    collector.Collector().log({"id": "top-level", "features": {}})
    assert [json.loads(line)["id"] for line in lines] == ["feature-id", "unknown"]
