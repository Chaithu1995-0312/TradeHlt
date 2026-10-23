"""FR-054: a rejected broker size cannot become a closed winning trade."""
import pytest
from datetime import datetime

from config_layer.crt_engine_v2 import Candle, Direction, Trade
from core.position_sizing import size_trade_lots
from features.feature_schema import CANONICAL_FEATURES
from runtime.backtest_v2 import CapitalCurve, MetricsEngine, SlippageModel, TradeJournal


@pytest.mark.xfail(strict=True, reason='FR-054')
def test_below_minimum_lot_is_not_counted_as_closed_trade():
    specs = {"TEST": {"contract_size": 100.0, "lot_step": 0.01,
                       "lot_min": 0.01, "lot_max": 10.0}}
    capital = CapitalCurve(100.0, 0.01, False, instrument="TEST",
                           instrument_specs=specs, usd_inr_rate=80.0)
    assert size_trade_lots(1.0, 80.0, 2.0, 100.0, 0.01, 0.01, 10.0) == (None, "size_below_min_lot")
    assert capital.position_size(100.0, 98.0, 0.01) == 0.0
    # The optional net-target policy is off: broker lot rejection still applies.
    journal = TradeJournal("TEST", 0.01, SlippageModel(0.0), capital, sl_atr_buffer=0.0)
    trade = Trade("zero-lot-probe", Direction.LONG, 100.0, 98.0, 102.0, 104.0)
    candle = Candle(datetime(2026, 1, 5), 100.0, 104.0, 98.0, 102.0)
    journal.on_trade_opened(trade, candle, 1, 0.8, [], "probe", "LONDON",
                            1.0, 0.0, [0.0] * len(CANONICAL_FEATURES))
    journal.on_trade_closed(trade, 102.0, "TP1", candle, 2, 1.0, 0.0)
    metrics = MetricsEngine("TEST").compute(journal, capital, 2, {}, 0)
    assert (metrics.approved_trades, metrics.wins, metrics.total_pnl_rr_net) == (0, 0, 0.0)
