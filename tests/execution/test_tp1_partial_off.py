"""TP1 partial off (user 2026-10-29): TP1 is not an event, the whole position exits at TP2 or SL.

Switch: execution_planner.partial_tp_breakeven_enabled. Pins the engine (update_trade + the
intrabar trigger), the live order manager's single take profit, and the min-net-target
pricing, so the three rails agree on the same trade object.
"""
from __future__ import annotations

import pytest

from config_layer.crt_engine_v2 import Candle, Direction, Trade
from core.position_sizing import completed_trade_target, tp1_fraction_from_execution_planner
from live.order_manager import OrderManager, PaperVenueExecutor
from tests.helpers.crt_config import crt_engine_for_test, execution_engine_for_test


def _trade(status="OPEN") -> Trade:
    return Trade("T", Direction.LONG, 100.0, 90.0, 110.0, 120.0, status=status)


def _bar(low, high, close=None):
    from datetime import datetime
    return Candle(timestamp=datetime(2026, 3, 2, 10, 0), open=100.0, high=high, low=low,
                  close=high if close is None else close, index=1)


def test_tp1_touch_is_not_an_event_without_the_partial():
    ex = execution_engine_for_test(tp1_partial=False)
    t = _trade()
    assert ex.update_trade(t, 111.0) == "UNCHANGED"
    assert (t.status, t.sl_price, t.partial_pnl) == ("OPEN", 90.0, 0.0)


def test_whole_position_books_tp2_without_the_partial():
    ex = execution_engine_for_test(tp1_partial=False)
    t = _trade()
    assert ex.update_trade(t, 120.0) == "TP2"
    assert t.pnl == pytest.approx(20.0)          # full position, not 0.5*10 + 0.5*20


def test_stop_is_the_original_stop_without_the_partial():
    ex = execution_engine_for_test(tp1_partial=False)
    t = _trade()
    ex.update_trade(t, 111.0)
    assert ex.update_trade(t, 90.0) == "STOPPED"
    assert t.pnl == pytest.approx(-10.0)


def test_legacy_partial_is_unchanged():
    ex = execution_engine_for_test(tp1_partial=True)
    t = _trade()
    assert ex.update_trade(t, 111.0) == "TP1"
    assert t.sl_price == pytest.approx(105.0)


def test_intrabar_trigger_targets_tp2_without_the_partial():
    eng = crt_engine_for_test(tp1_partial=False)
    assert eng._intrabar_trigger_price(_trade(), _bar(low=101.0, high=115.0)) == 115.0  # close
    assert eng._intrabar_trigger_price(_trade(), _bar(low=101.0, high=121.0)) == 120.0  # TP2
    assert eng._intrabar_trigger_price(_trade(), _bar(low=89.0, high=121.0)) == 90.0    # SL first
    legacy = crt_engine_for_test(tp1_partial=True)
    assert legacy._intrabar_trigger_price(_trade(), _bar(low=101.0, high=121.0)) == 110.0


def test_engine_rejects_a_non_bool_switch():
    with pytest.raises(ValueError):
        execution_engine_for_test(tp1_partial="no")


class _Recorder(PaperVenueExecutor):
    def __init__(self):
        self.tp = None

    def send(self, **kw):
        self.tp = kw["tp"]
        return -1


_PLAN = {"execution_id": "e1", "symbol": "XAUUSD", "direction": 1, "entry_price": 100.0,
         "stop_loss": 90.0, "take_profit_1": 110.0, "take_profit_2": 120.0}
_OK = {"decision": "approve", "final_position_size": 0.01}


@pytest.mark.parametrize("partial,tp", [(True, 110.0), (False, 120.0)])
def test_order_manager_sends_one_take_profit(partial, tp):
    venue = _Recorder()
    om = OrderManager(venue, dry_run=True, fill_timeout_s=5.0, allow_partial=False,
                      tp1_partial=partial)
    assert om.submit(dict(_PLAN), _OK).status == "FILLED"
    assert venue.tp == tp


def test_order_manager_rejects_a_plan_without_tp2_when_partial_off():
    om = OrderManager(_Recorder(), dry_run=True, fill_timeout_s=5.0, allow_partial=False,
                      tp1_partial=False)
    plan = {k: v for k, v in _PLAN.items() if k != "take_profit_2"}
    r = om.submit(plan, _OK)
    assert r.status == "REJECTED" and "take_profit_2" in r.reason


def test_net_target_prices_the_whole_trade_at_tp2_when_partial_off():
    f = tp1_fraction_from_execution_planner(
        {"partial_tp_breakeven_enabled": False, "partial_tp_fraction": 0.5}, consumer="t")
    assert f == 0.0
    assert completed_trade_target(110.0, 120.0, f) == pytest.approx(120.0)
