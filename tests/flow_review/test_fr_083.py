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


def test_failed_instrument_is_explicitly_skipped(monkeypatch, tmp_path, caplog):
    """INSUFFICIENT EVIDENCE: run_all documents per-file skip/continue semantics."""
    import json
    bt = _runtime(monkeypatch)
    (tmp_path / "EURUSD_M15.csv").write_text("synthetic")
    monkeypatch.setattr(bt, "validate_universe", lambda *a: {"decisions": {}})
    monkeypatch.setattr(bt.BacktestConfig, "from_prod_config", lambda **kw: SimpleNamespace())
    monkeypatch.setattr(bt, "CandleLoader", lambda *a: SimpleNamespace(
        stream=lambda: iter(()), count=lambda: 0))
    def crash(*a, **kw):
        raise RuntimeError("synthetic instrument failure")
    monkeypatch.setattr(bt, "BacktestRunner", crash)
    batch = bt.MultiInstrumentRunner(str(tmp_path), str(tmp_path / "out"))
    with caplog.at_level(logging.ERROR):
        result = batch.run_all()
    assert result == []
    assert "synthetic instrument failure" in caplog.text
    aggregate = json.loads((tmp_path / "out" / "aggregate_summary.json").read_text())
    assert aggregate["instruments"] == 0

