"""FR-008 / F-102: an exception in the post-commit EngineRunner gate must veto the trade (fail closed).

Real BacktestRunner on the bounded XAUUSD slice that opens exactly one trade at baseline;
EngineRunner.run is forced to raise. Slow (runs a real replay slice).
"""
import dataclasses
import sys
from itertools import islice
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.slow
def test_engine_gate_exception_vetoes_trade(tmp_path, monkeypatch):
    sys.path[:0] = [str(ROOT / "src")]
    from core.engine_runner import EngineRunner
    from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader

    calls = []

    def boom(self, *args, **kwargs):
        calls.append(1)
        raise RuntimeError("FR-008 injected gate failure")

    monkeypatch.setattr(EngineRunner, "run", boom)
    monkeypatch.setenv("BACKTEST_ENGINE_GATE", "1")
    cfg = BacktestConfig.from_prod_config(
        "XAUUSD", 0.01, scorer_mode="static", allow_router_crt_config=False, strategy_id="FR-008")
    cfg = dataclasses.replace(cfg, construction_route="legacy")
    csv = "data/mt5/XAUUSD_M15.csv"
    runner = BacktestRunner(cfg, csv_path=csv)
    metrics = runner.run(islice(CandleLoader(csv, "XAUUSD").stream(), 13400, 17400), 4000,
                         output_dir=str(tmp_path))
    assert calls, "gate never ran: slice no longer reaches the post-commit gate"
    assert metrics.approved_trades == 0, (
        f"{len(calls)} gate exceptions but {metrics.approved_trades} trade(s) still approved")
