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


@pytest.mark.xfail(strict=True, reason="FR-126")
def test_failed_audit_write_does_not_duplicate_accepted_row(monkeypatch, tmp_path, caplog):
    import io
    import pandas as pd
    bt = _runtime(monkeypatch)
    from runtime import backtest_bitnet as bitnet
    from data_ingestion import corpus_store
    frame = pd.DataFrame([{k: 0.1 for k in bt.CANONICAL_FEATURES}])
    monkeypatch.setattr(corpus_store, "load", lambda *a, **kw: SimpleNamespace(
        path="synthetic.csv", dataset_id="synthetic", sha256="a" * 64,
        n_rows=len(frame), frame=lambda: frame))
    monkeypatch.setattr(bitnet, "FeaturePipeline", lambda *a: SimpleNamespace(run=lambda: (frame, [])))
    monkeypatch.setattr(bitnet, "BitNetRunner", lambda *a: SimpleNamespace(
        predict=lambda *a: {"score": 0.9, "decision": "ACCEPT"}))
    audit = []
    monkeypatch.setattr(bitnet, "EngineRunner", lambda *a: SimpleNamespace(
        collector=SimpleNamespace(log=audit.append),
        run=lambda *a, **kw: {"decision": "EXECUTE"}))
    class FailedFirstWrite(io.StringIO):
        attempts = 0
        def write(self, text):
            self.attempts += 1
            if self.attempts == 1:
                raise OSError("synthetic decision-log write failure")
            return super().write(text)
    monkeypatch.setattr(bitnet, "open", lambda *a, **kw: FailedFirstWrite(), raising=False)
    monkeypatch.setattr(bitnet, "safe_print", lambda *a: None)
    config = {key: {} for key in ("engine_runner", "decision_engine", "fusion_engine",
                                  "execution_planner", "ultron_risk_gate")}
    config["engine_runner"]["model_path"] = "fake-model"
    with caplog.at_level(logging.INFO, logger=bitnet.__name__):
        rows = bitnet.run_backtest(config, str(tmp_path / "EURUSD_M15.csv"))
    assert [r["decision"] for r in rows] == ["EXECUTE", "ERROR"]
    assert rows[1]["reason"] == "synthetic decision-log write failure"
    assert len(audit) == 1
    assert "ACCEPT=1 REJECT=1" in caplog.text
    assert len(rows) == len(frame), "one accepted input row produced both EXECUTE and ERROR audit rows"

