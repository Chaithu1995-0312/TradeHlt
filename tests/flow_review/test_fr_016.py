"""FR-016: direct execution contract; caller staging is measured separately below."""
from copy import deepcopy
import pytest
from additional_probe import bar, review_engine


def test_open_trade_gap_through_tp2_closes_both_halves():
    from config_layer.crt_engine_v2 import Trade, Direction
    engine = review_engine(displacement_origin_kill_enabled=False)
    # FR-016 is a TP1-partial scenario; the active config turned the partial off 2026-10-29.
    engine.executor.tp1_partial = True
    trade = Trade("FR-016", Direction.LONG, 100.0, 90.0, 110.0, 120.0, status="OPEN")
    # Reachability: the actual intrabar adapter stages OPEN at TP1 even on a gap.
    gap = bar(1, close=120.0, open=119.0, low=118.0, high=121.0)
    staged_price = engine._intrabar_trigger_price(trade, gap)
    assert staged_price == 110.0
    staged = deepcopy(trade)
    assert engine.executor.update_trade(staged, staged_price) == "TP1"
    assert engine._intrabar_trigger_price(staged, gap) == 120.0
    # Exercise both actual caller branches, not just the adapter's scalar helper.
    engine.trade_ttl_candles = None
    engine.state.active_trade = deepcopy(trade)
    assert engine.advance_position(gap)[0] == "TP1"
    engine._intrabar_exits = False
    engine.state.active_trade = deepcopy(trade)
    close_only_result = engine.advance_position(gap)[0]
    print("FR-016: intrabar OPEN stages at TP1; close-only advance_position feeds "
          f"candle.close=120 and returns {close_only_result}")
    result = engine.executor.update_trade(trade, 120.0)
    assert (result, trade.pnl) == ("TP2", 15.0), (
        f"result={result}, status={trade.status}, pnl={trade.pnl}, sl={trade.sl_price}")
