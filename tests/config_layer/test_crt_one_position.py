"""One position at a time: a RETEST confirmed while an earlier trade is still live opens nothing.

After TP1 the engine resets the state to RANGE while the second half (status TP1) keeps running,
so construction can confirm a new RETEST during that runner. Before this guard,
``_begin_confirmation`` opened the confirmation window (or, under ``resting_order``, a new order)
and ``state.active_trade`` was overwritten: the live runner was never managed again.
"""
import pytest

from config_layer.crt_engine_v2 import CRTState, Direction, Trade
from tests.test_crt_constructor import _candle, _engine, _in_expansion


def _retest_confirmed(*, resting=False):
    """An engine whose constructor has just confirmed a LONG RETEST on bar 11."""
    engine = _engine()
    _in_expansion(engine)
    st = engine.state
    st.current_state = CRTState.RETEST
    bar = _candle(11, 100.0, 101.0, 99.0, 100.5)
    bar.index = 11
    st.current_candle_index = 11
    st.retest_candle = bar
    if resting:
        engine.entry_semantics = "resting_order"
    return engine, bar


def _live(status: str) -> Trade:
    return Trade(id="CRT-LIVE", direction=Direction.LONG, entry_price=95.0, sl_price=50.0,
                 tp1_price=150.0, tp2_price=200.0, status=status)


@pytest.mark.parametrize("resting", [False, True])
@pytest.mark.parametrize("status", ["OPEN", "TP1"])
def test_confirmed_retest_with_live_position_opens_nothing(resting, status):
    engine, bar = _retest_confirmed(resting=resting)
    live = _live(status)
    engine.state.active_trade = live
    engine.executor.build_trade = lambda *args: pytest.fail("second trade reached build")
    action = {"action": "NONE"}
    engine._begin_confirmation(bar, action)
    st = engine.state
    assert action["action"] == "CONFIRMATION_FAILED"
    assert st.active_trade is live and live.status == status
    assert not st.evaluating_soft_conf
    assert st.current_state == CRTState.RANGE
    assert not any(e.event in {"BEGIN_SOFT_CONF", "TRADE_OPENED", "TRADE_UNCONFIRMED"}
                   for e in st.event_log)
    assert any(e.event == "CONFIRMATION_FAILED" and e.reason == "position_already_live"
               for e in st.event_log)


@pytest.mark.parametrize("status", ["STOPPED", "TP2"])
def test_closed_position_does_not_block_confirmation(status):
    engine, bar = _retest_confirmed()
    engine.state.active_trade = _live(status)
    action = {"action": "NONE"}
    engine._begin_confirmation(bar, action)
    assert engine.state.evaluating_soft_conf
    assert any(e.event == "BEGIN_SOFT_CONF" for e in engine.state.event_log)
