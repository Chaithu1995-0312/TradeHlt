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


def test_rewritten_basename_can_diverge_from_request_symbol(monkeypatch, tmp_path):
    """INSUFFICIENT EVIDENCE: a cross-symbol basename rewrite is not established as admissible."""
    import pandas as pd
    bt = _runtime(monkeypatch)
    from data_ingestion import corpus_store
    frame = pd.DataFrame([{**{k: 0.1 for k in bt.CANONICAL_FEATURES}, "volume": 1.0}])
    monkeypatch.setattr(corpus_store, "load", lambda *a, **kw: SimpleNamespace(
        path=str(tmp_path / "OTHER_M15.csv"), instrument="EURUSD", frame=lambda: frame))
    monkeypatch.setattr(bt, "FeaturePipeline", lambda *a: SimpleNamespace(
        run=lambda: (frame, [[0.1] * len(bt.CANONICAL_FEATURES)])))
    monkeypatch.setattr(bt, "BitNetModel", lambda *a: SimpleNamespace(predict=lambda *a: 0.7))
    captured = {}
    def engine(config):
        captured["instrument"] = config["instrument"]
        def run(features, context):
            captured["symbol"] = context["symbol"]
            return {"decision": "REJECT"}
        return SimpleNamespace(run=run)
    monkeypatch.setattr(bt, "EngineRunner", engine)
    assert len(bt.run_backtest({"model_path": "fake"}, str(tmp_path / "EURUSD_M15.csv"))) == 1
    assert captured == {"instrument": "EURUSD", "symbol": "OTHER"}

