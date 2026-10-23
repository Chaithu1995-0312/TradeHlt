"""FR-053: journal spread must be adverse on both sides of a trade."""
from datetime import datetime

import pytest
from config_layer.crt_engine_v2 import Candle, Direction, Trade
from features.feature_schema import CANONICAL_FEATURES
from runtime.backtest_v2 import CapitalCurve, SlippageModel, TradeJournal


@pytest.mark.xfail(strict=True, reason='FR-053')
def test_journal_spread_is_adverse_for_long_and_short():
    observed = {}
    for direction, stop, exit_raw in ((Direction.LONG, 98.0, 102.0),
                                      (Direction.SHORT, 102.0, 98.0)):
        journal = TradeJournal("TEST", 0.01, SlippageModel(0.0),
                               CapitalCurve(10000.0, 0.01, False), sl_atr_buffer=0.0)
        trade = Trade("spread-probe", direction, 100.0, stop, exit_raw, exit_raw)
        candle = Candle(datetime(2026, 1, 5), 100.0, 103.0, 97.0, 100.0)
        journal.on_trade_opened(trade, candle, 1, 0.8, [], "probe", "LONDON",
                                1.0, 0.5, [0.0] * len(CANONICAL_FEATURES))
        rec = journal.on_trade_closed(trade, exit_raw, "TP2", candle, 2, 1.0, 0.5)
        assert rec is not None
        observed[direction.value] = (rec.entry_price_fill, rec.exit_price_fill, rec.pnl_rr_net)
    assert observed["LONG"] == pytest.approx((100.5, 101.5, 0.4))
    assert observed["SHORT"] == pytest.approx((99.5, 98.5, 0.4)), observed
