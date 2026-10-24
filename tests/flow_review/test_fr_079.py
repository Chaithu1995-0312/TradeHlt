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


@pytest.mark.xfail(strict=True, reason="FR-079")
def test_report_carriers_share_supplied_identity(monkeypatch, tmp_path):
    import csv
    import json
    from pathlib import Path
    bt = _runtime(monkeypatch)
    identity = dict(run_id="identity-run", config_version="test", config_hash="a"*64,
                    dataset_hash="b"*64, artifact_timestamp="2026-10-24T00:00:00Z",
                    identity_status="VERIFIED")
    writer = bt.ReportWriter(str(tmp_path), "XAUUSD", run_id="folder-run")
    paths = writer.write_all(bt.BacktestMetrics(instrument="XAUUSD"),
        SimpleNamespace(to_csv_rows=lambda: [{"trade_id": "tiny-trade"}]),
        [{"event": "test"}], run_id="argument-run", run_identity=identity)
    summary = json.loads(Path(paths["summary"]).read_text())
    with open(paths["trades_csv"], newline="", encoding="utf-8") as f:
        trade = next(csv.DictReader(f))
    event = json.loads(Path(paths["events"]).read_text())
    report = Path(paths["report"]).read_text(encoding="utf-8")
    assert summary["run_id"] == identity["run_id"]
    assert identity["run_id"] in report
    assert {summary["run_id"], trade["run_id"], event["run_id"]} == {identity["run_id"]}

