"""FR-055: H4 run duration must drive annualization and trade frequency."""
from math import log1p
from types import SimpleNamespace

import pytest
from runtime.backtest_v2 import BacktestMetrics, BacktestRunner, MetricsEngine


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


@pytest.mark.parametrize("timeframe, expected_minutes", [("H4", 240), ("m15", 15), ("H7", None)])
def test_runner_passes_timeframe_to_metrics_or_refuses_unknown(monkeypatch, tmp_path, timeframe, expected_minutes):
    """Run the actual setup path, stopping at metrics construction before output writers."""
    from unittest.mock import Mock
    import runtime.backtest_v2 as backtest

    runner = BacktestRunner.__new__(BacktestRunner)
    runner.cfg = SimpleNamespace(
        construction_route="legacy", decider="engine", entry_semantics="approval_bar_legacy",
        instrument="XAUUSD", timeframe=timeframe, slippage_enabled=False, slippage_seed=1,
        initial_capital=100000.0, risk_pct_per_trade=0.03, use_compounding=False,
        tp1_partial=False, cost_basis="simulated", pip_size=0.01,
        cost_model_id="synthetic", cost_model_params_hash="synthetic")
    runner.crt_cfg = SimpleNamespace(sl_atr_buffer=0.0)
    runner.calendar, runner._sweep_tracer = None, None
    runner._shared_construction_selected = False
    runner._configure_founding_source = lambda engine: None
    runner.log = Mock()
    engine = SimpleNamespace(intrabar_exits=False, executor=SimpleNamespace(sl_anchor="displacement"),
                             reviewed_execution=None)  # SEM-042: iter_steps reads the engine's instance
    monkeypatch.setattr(backtest.CRTBarDriver, "build", classmethod(
        lambda cls, *args, **kwargs: SimpleNamespace(engine=engine, htf=None, parent_feed=None)))
    observed = []

    class ReachedMetrics(Exception):
        pass

    def metrics(instrument, *, bar_minutes=None):
        observed.append((instrument, bar_minutes))
        raise ReachedMetrics

    monkeypatch.setattr(backtest, "MetricsEngine", metrics)
    if expected_minutes is None:
        with pytest.raises(ValueError, match="no bar length"):
            runner.run(iter(()), 0, output_dir=str(tmp_path))
        assert observed == []
    else:
        with pytest.raises(ReachedMetrics):
            runner.run(iter(()), 0, output_dir=str(tmp_path))
        assert observed == [("XAUUSD", expected_minutes)]
