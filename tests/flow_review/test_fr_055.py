"""FR-055: H4 run duration must drive annualization and trade frequency."""
from math import log1p
from types import SimpleNamespace

import pytest
from runtime.backtest_v2 import BacktestMetrics, MetricsEngine


def test_h4_roi_uses_four_hour_bar_duration(monkeypatch):
    # The original test never handed the engine the timeframe; the runner now passes the
    # run's bar length (dataset_integrity._TF_MINUTES[cfg.timeframe]) as bar_minutes.
    from data_ingestion.dataset_integrity import _TF_MINUTES
    run = SimpleNamespace(cfg=SimpleNamespace(timeframe="H4"), total_candles=2190)
    cap = SimpleNamespace(total_return_pct=0.1, max_drawdown_pct=0.02)
    metrics = BacktestMetrics(instrument="TEST")
    metrics.approved_trades = 10
    engine = MetricsEngine("TEST", bar_minutes=_TF_MINUTES[run.cfg.timeframe])
    monkeypatch.setattr(engine, "_attach_goal_report", lambda m: None)
    engine._roi_block(metrics, [], cap, run.total_candles)
    observed_years = log1p(cap.total_return_pct) / log1p(metrics.annualized_return_pct)
    assert observed_years == pytest.approx(run.total_candles * 240 / (365 * 24 * 60))
    assert metrics.trades_per_week == pytest.approx(10 / (run.total_candles * 240 / (7 * 24 * 60)), abs=1e-6)
