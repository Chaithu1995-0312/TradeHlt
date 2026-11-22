"""research.study.engine_artifacts: strict selection of a run folder's events / trades files (synthetic only)."""
from __future__ import annotations

import json

import pytest

from research.study import engine_artifacts as ea


def _events(path, evs):
    path.write_text("\n".join(json.dumps(e) for e in evs), encoding="utf-8")


EVS = [{"event": "STATE_TRANSITION", "state_to": "SWEEP"}, {"event": "STATE_TRANSITION", "state_to": "DISPLACEMENT"},
       {"event": "TRADE_OPENED"}]


def test_one_events_file_is_read_and_counted(tmp_path):
    _events(tmp_path / "XAUUSD_events.jsonl", EVS)
    (tmp_path / "XAUUSD_trades.csv").write_text("id,r\n1,2.0\n", encoding="utf-8")
    events, trades = ea.read_engine_artifacts(tmp_path)
    assert ea.funnel_counts(events, len(trades)) == {"SWEEP": 1, "DISPLACEMENT": 1, "EXPANSION": 0, "RETEST": 0,
                                                     "TRADE_OPENED": 1, "journal_trades": 1}


def test_two_events_files_are_refused_not_picked_by_time(tmp_path):
    _events(tmp_path / "XAUUSD_events.jsonl", EVS)
    (tmp_path / "layer_trace").mkdir()
    _events(tmp_path / "layer_trace" / "other_events.jsonl", EVS)
    with pytest.raises(ea.EngineArtifactError, match="exactly one"):
        ea.read_engine_artifacts(tmp_path)


def test_no_events_file_is_refused(tmp_path):
    with pytest.raises(ea.EngineArtifactError, match="found 0"):
        ea.find_events_file(tmp_path)


def test_no_trades_file_means_no_trades(tmp_path):
    _events(tmp_path / "XAUUSD_events.jsonl", EVS)
    assert ea.read_engine_artifacts(tmp_path)[1] == []


def test_the_retired_ladder_uses_the_same_owner():
    from research.timeframe_ladder import run
    assert run.funnel_counts is ea.funnel_counts and run._read_artifacts is ea.read_engine_artifacts
