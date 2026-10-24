"""FR-136: Collector.log drops supplied context despite collect supporting it."""
import json
import logging
from types import SimpleNamespace

import pytest


@pytest.mark.xfail(strict=True, reason="FR-136")
def test_collector_log_preserves_supplied_prediction_and_strategy_context(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from core import collector

    lines = []
    monkeypatch.setattr(collector, "_log", SimpleNamespace(info=lines.append))
    monkeypatch.setenv("COLLECTOR_ZONEGATE_SCORE_KEY", "zone")
    context = {"p_win": 0.8, "strategy": {"winning_id": "S1", "crt_path": ["S", "D"],
                "pattern_hash": "tiny-pattern", "hypotheses": []}}
    # Establish that the real serializer supports these fields before testing the wrapper.
    collector.collect("tiny", {}, {}, {}, context=context)
    collector.Collector().log({"features": {"id": "tiny"}, "context": context})
    direct, wrapped = map(json.loads, lines)
    assert direct["context"]["p_win"] == 0.8
    assert direct["strategy"]["winning_id"] == "S1"
    assert wrapped["context"] == direct["context"], "Collector.log discarded p_win context"
    assert wrapped["strategy"] == direct["strategy"]
