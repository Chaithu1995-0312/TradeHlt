"""FR-134: collecting with the active profile works without an env override."""
import json
import logging
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_collect_works_with_active_profile_without_override(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[2]
    version = (root / "configs/production/ACTIVE_VERSION").read_text().strip()
    config = json.loads((root / "configs/production" / (version + ".json")).read_text(encoding="utf-8"))
    assert config["collector"]["zonegate_score_key"] == "zone"   # FR-134: declared in the active profile
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from core import collector
    from config_layer import production_config as prod

    assert prod.PROD_VERSION == version
    monkeypatch.setattr(prod, "_get_registry_path", lambda version, *a, **kw: root / "configs/production" / (version + ".json"))
    monkeypatch.delenv("COLLECTOR_ZONEGATE_SCORE_KEY", raising=False)
    monkeypatch.setattr(collector, "_ZONEGATE_SCORE_KEY_CACHE", None)
    lines = []
    monkeypatch.setattr(collector, "_log", SimpleNamespace(info=lines.append))
    collector.collect("tiny", {}, {}, {})
    assert len(lines) == 1
