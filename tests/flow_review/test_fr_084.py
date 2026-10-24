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


@pytest.mark.xfail(strict=True, reason="FR-084")
def test_same_symbol_attribution_preserves_all_trades(monkeypatch, tmp_path):
    import json
    bt = _runtime(monkeypatch)
    rows = [bt.BacktestMetrics(instrument="XAUUSD", approved_trades=n) for n in (2, 3)]
    runner = bt.MultiInstrumentRunner(str(tmp_path), str(tmp_path / "out"))
    runner._write_aggregate(rows)
    result = json.loads((tmp_path / "out" / "aggregate_summary.json").read_text())
    assert result["total_trades"] == 5
    assert sum(result["trades_per_symbol"].values()) == result["total_trades"], result
    assert result["symbol_attribution"]["XAUUSD"]["trades"] == 5

