"""Group 7a regression evidence; all runtime writes are redirected to pytest temp paths."""
import logging
from types import SimpleNamespace

import pytest


def _runtime(monkeypatch):
    # backtest_v2 installs a FileHandler during import; never open its real log.
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from pathlib import Path
    mkdir = Path.mkdir
    def safe_mkdir(path, *args, **kwargs):
        if path.name == "logs":
            return None
        return mkdir(path, *args, **kwargs)
    monkeypatch.setattr(Path, "mkdir", safe_mkdir)
    from runtime import backtest_v2
    return backtest_v2


@pytest.mark.xfail(strict=True, reason="FR-125")
def test_missing_decision_log_is_not_diagnosed_as_missing_model(monkeypatch, tmp_path):
    _runtime(monkeypatch)
    from runtime import unified_replay_harness as replay
    monkeypatch.setattr(replay, "_build_backtest_v2_config", lambda *a: object())
    monkeypatch.setattr(replay, "CandleLoader", lambda *a: SimpleNamespace(
        stream=lambda: iter(()), count=lambda: 0))
    monkeypatch.setattr(replay, "BacktestRunner", lambda *a, **kw: SimpleNamespace(
        run=lambda *a, **kw: SimpleNamespace(to_dict=lambda: {})))
    def missing_log(*a, **kw):
        raise FileNotFoundError(2, "No such file or directory", str(tmp_path / "logs" / "decision.jsonl"))
    monkeypatch.setattr(replay, "run_backtest_bitnet", missing_log)
    with pytest.raises(FileNotFoundError) as raised:
        replay.run_unified_replay({}, str(tmp_path / "EURUSD_M15.csv"), str(tmp_path / "out"))
    assert isinstance(raised.value.__cause__, FileNotFoundError)
    assert raised.value.__cause__.filename.endswith("decision.jsonl")
    assert "requires a BitNet model but none was found" not in str(raised.value), str(raised.value)

