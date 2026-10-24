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


@pytest.mark.xfail(strict=True, reason="FR-088")
def test_batch_enforces_same_htf_guard_as_single_file(monkeypatch, tmp_path):
    from config_layer import production_config as pc
    bt = _runtime(monkeypatch)
    cfg = SimpleNamespace(instrument="EURUSD", pip_size=0.0001, htf_candles_per_range=4)
    monkeypatch.setattr(pc, "get_prod_section", lambda section: {"enabled": True, "timeframe": "H4"})
    monkeypatch.setattr(bt, "admit_corpus", lambda *a, **kw: SimpleNamespace(
        report={"modal_delta_minutes": 15}))
    # Control proves this exact config/feed violates the real G1 guard.
    with pytest.raises(ValueError, match="G1 HTF-clock mismatch"):
        bt._validate_htf_clock(cfg, "synthetic.csv", bt.bt_log)
    (tmp_path / "EURUSD_M15.csv").write_text("synthetic")
    monkeypatch.setattr(bt, "validate_universe", lambda *a: {"decisions": {}})
    monkeypatch.setattr(bt.BacktestConfig, "from_prod_config", lambda **kw: cfg)
    monkeypatch.setattr(bt, "CandleLoader", lambda *a: SimpleNamespace(
        filepath="synthetic.csv", stream=lambda: iter(()), count=lambda: 0))
    walked = []
    def run(*a):
        walked.append(True)
        return bt.BacktestMetrics(instrument="EURUSD")
    monkeypatch.setattr(bt, "BacktestRunner", lambda *a, **kw: SimpleNamespace(run=run))
    bt.MultiInstrumentRunner(str(tmp_path), str(tmp_path / "out")).run_all()
    assert not walked, "batch walked a config/feed rejected by the real G1 HTF-clock guard"

