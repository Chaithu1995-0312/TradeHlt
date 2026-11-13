from datetime import datetime, timezone

import pytest

from config_layer.crt_engine_v2 import Candle, Direction, Trade
from features.feature_schema import CANONICAL_FEATURES
from runtime.backtest_v2 import (
    BacktestMetrics,
    CapitalCurve,
    MetricsEngine,
    SlippageModel,
    TradeJournal,
    _planned_rr_tp2,
)


@pytest.mark.parametrize("direction,sign", [(Direction.LONG, 1), (Direction.SHORT, -1)])
def test_gross_r_and_planned_tp2_use_original_risk_after_journal_stop_adjustment(direction, sign):
    timestamp = datetime(2026, 9, 18, 13, 45, tzinfo=timezone.utc)
    bar = Candle(timestamp, 100.0, 102.0, 98.0, 100.0)
    trade = Trade(id="T", direction=direction, entry_price=100.0,
                  sl_price=100.0 - sign, tp1_price=100.0 + sign,
                  tp2_price=100.0 + 2 * sign)
    capital = CapitalCurve(10000.0, 0.01, False)
    journal = TradeJournal("XAUUSD", 0.01, SlippageModel(0.0, 42), capital,
                           sl_atr_buffer=0.2, tp1_fraction=0.0)
    journal.on_trade_opened(trade, bar, 1, 0.5, ["RETEST"], "H4", "LONDON",
                            10.0, 0.0, [0.0] * len(CANONICAL_FEATURES))
    row = journal.on_trade_closed(trade, trade.tp2_price, "TP2", bar, 2, 10.0, 0.0)
    assert row.sl_refloored
    assert row.plan_initial_risk == pytest.approx(1.0)
    assert row.pnl_r_gross == pytest.approx(2.0)
    assert row.pnl_rr_raw == pytest.approx(1.0)
    assert _planned_rr_tp2(row) == pytest.approx(2.0)

    metrics = BacktestMetrics(instrument="XAUUSD")
    metrics.approved_trades = metrics.wins = 1
    metrics.total_pnl_rr_net = row.pnl_rr_net
    MetricsEngine("XAUUSD")._roi_block(metrics, [row], capital, 6072)
    checks = {check["name"]: check for check in metrics.distribution["goal_report"]["criteria"]}
    assert checks["avg_rr_min"]["actual"] == pytest.approx(2.0)
    assert checks["avg_rr_min"]["status"] == "PASS"
    assert checks["expectancy_r_min"]["actual"] == pytest.approx(row.pnl_rr_net)
