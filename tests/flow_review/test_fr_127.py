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


def test_month_window_silently_excludes_partial_nat(monkeypatch, tmp_path, caplog):
    """INSUFFICIENT EVIDENCE: no explicit partial-NaT reporting contract was found."""
    import pandas as pd
    _runtime(monkeypatch)
    from runtime import unified_replay_harness as replay
    from data_ingestion import corpus_store
    source = pd.DataFrame({"timestamp": ["2026-10-01 00:00:00", "not-a-timestamp"]})
    parsed = replay._resolve_timestamp_series(source)
    assert len(parsed) == len(source)
    assert parsed.isna().tolist() == [False, True]
    assert source.iloc[1]["timestamp"] == "not-a-timestamp"
    parent = SimpleNamespace(frame=lambda: source.copy(), to_source_rows=lambda df: df,
        provenance=lambda: {"n_rows": 2}, dataset_id="synthetic", sha256="a" * 64)
    monkeypatch.setattr(corpus_store, "load", lambda *a, **kw: parent)
    with caplog.at_level(logging.WARNING):
        path = replay._materialize_month_window_csv(
            str(tmp_path / "EURUSD_M15.csv"), 1, str(tmp_path / "out"))
    assert len(pd.read_csv(path)) == 1
    assert not caplog.records

