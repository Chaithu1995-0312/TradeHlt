"""PR-4a: XOR-as-code on HookedLiveEngine. No OrderManager count (that is PR-4c)."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from engines.live_engine import LiveEngineConfig
from runtime.live_engine_hook import HookedLiveEngine, _decision_is_approve


def test_decision_is_approve_is_case_insensitive() -> None:
    assert _decision_is_approve({"decision": "approve"}) is True
    assert _decision_is_approve({"decision": "APPROVE"}) is True
    assert _decision_is_approve({"decision": "Approve"}) is True
    assert _decision_is_approve({"decision": "reject"}) is False
    assert _decision_is_approve({}) is False


def test_default_hook_submit_orders_is_false() -> None:
    eng = HookedLiveEngine(LiveEngineConfig(enabled=False))
    assert eng._hook_submit_orders is False
    assert eng._may_submit({"decision": "approve"}, ks_blocked=False) is False
    assert eng._may_submit({"decision": "APPROVE"}, ks_blocked=False) is False


def test_xor_on_submits_when_approve_any_case() -> None:
    eng = HookedLiveEngine(LiveEngineConfig(enabled=False), hook_submit_orders=True)
    assert eng._may_submit({"decision": "approve"}, ks_blocked=False) is True
    assert eng._may_submit({"decision": "APPROVE"}, ks_blocked=False) is True
    assert eng._may_submit({"decision": "reject"}, ks_blocked=False) is False
    assert eng._may_submit({"decision": "approve"}, ks_blocked=True) is False


def test_emit_live_io_xor_off_sends_nothing() -> None:
    eng = HookedLiveEngine(LiveEngineConfig(enabled=False), hook_submit_orders=False)
    mt5 = MagicMock()
    tg = MagicMock()
    with patch("runtime.live_engine_hook._get_mt5", return_value=mt5), patch(
        "runtime.live_engine_hook._get_telegram", return_value=tg
    ):
        ticket = eng._emit_live_io(
            ultron_result={"decision": "approve", "final_position_size": 0.1},
            ks_blocked=False,
            trade_plan={
                "trade_intent": "BREAKOUT",
                "stop_loss": 1999.0,
                "take_profit_1": 2002.0,
                "take_profit_2": 2004.0,
                "rr_ratio": 2.0,
            },
            pair="XAUUSD",
            timeframe="M15",
            close=2000.0,
            confidence=0.7,
            orch_result=None,
        )
    assert ticket is None
    assert mt5.send_order.call_count == 0
    assert tg.send_signal_alert.call_count == 0


def test_emit_live_io_xor_on_sends_once_even_after_approve_lowercased() -> None:
    eng = HookedLiveEngine(LiveEngineConfig(enabled=False), hook_submit_orders=True)
    mt5 = MagicMock()
    mt5.send_order.return_value = 42
    tg = MagicMock()
    with patch("runtime.live_engine_hook._get_mt5", return_value=mt5), patch(
        "runtime.live_engine_hook._get_telegram", return_value=tg
    ):
        ticket = eng._emit_live_io(
            ultron_result={"decision": "approve", "final_position_size": 0.1},
            ks_blocked=False,
            trade_plan={
                "trade_intent": "BREAKOUT",
                "stop_loss": 1999.0,
                "take_profit_1": 2002.0,
                "take_profit_2": 2004.0,
                "rr_ratio": 2.0,
            },
            pair="XAUUSD",
            timeframe="M15",
            close=2000.0,
            confidence=0.7,
            orch_result=None,
        )
    assert ticket == 42
    assert mt5.send_order.call_count == 1
    assert mt5.send_order.call_args.kwargs["tp_price"] == 2004.0
    assert mt5.send_order.call_args.kwargs["sl_price"] == 1999.0
    assert mt5.send_order.call_args.kwargs["lot_size"] == 0.1
    assert tg.send_signal_alert.call_count == 1


@pytest.mark.parametrize("action,tp1,tp2,stop", [
    ("BUY", 2002.0, 2004.0, 1999.0),
    ("SELL", 1998.0, 1996.0, 2001.0),
])
def test_direct_mt5_submits_tp2_for_either_direction(action, tp1, tp2, stop):
    eng = HookedLiveEngine(LiveEngineConfig(enabled=False), hook_submit_orders=True)
    mt5 = MagicMock()
    mt5.send_order.return_value = 42
    with patch("runtime.live_engine_hook._get_mt5", return_value=mt5), patch(
        "runtime.live_engine_hook._get_telegram", return_value=None
    ):
        ticket = eng._emit_live_io(
            ultron_result={"decision": "approve", "final_position_size": 0.1},
            ks_blocked=False,
            trade_plan={"trade_intent": action, "stop_loss": stop,
                        "take_profit_1": tp1, "take_profit_2": tp2, "tp_price": 9999.0},
            pair="XAUUSD", timeframe="M15", close=2000.0,
            confidence=0.7, orch_result=None,
        )
    assert ticket == 42
    mt5.send_order.assert_called_once_with(
        symbol="XAUUSD", action=action, lot_size=0.1, sl_price=stop,
        tp_price=tp2, comment="tradelatest_XAUUSD_M15",
    )


@pytest.mark.parametrize("target_fields", [
    {}, {"take_profit_2": None}, {"take_profit_2": "invalid"},
    {"take_profit_2": 0.0}, {"take_profit_2": -1.0},
    {"take_profit_2": float("nan")}, {"take_profit_2": float("inf")},
])
def test_direct_mt5_refuses_missing_or_invalid_tp2_without_fallback(target_fields):
    eng = HookedLiveEngine(LiveEngineConfig(enabled=False), hook_submit_orders=True)
    mt5 = MagicMock()
    with patch("runtime.live_engine_hook._get_mt5", return_value=mt5), patch(
        "runtime.live_engine_hook._get_telegram", return_value=None
    ):
        ticket = eng._emit_live_io(
            ultron_result={"decision": "approve", "final_position_size": 0.1},
            ks_blocked=False,
            trade_plan={"trade_intent": "BUY", "stop_loss": 1999.0,
                        "take_profit_1": 2002.0, "tp_price": 2003.0, **target_fields},
            pair="XAUUSD", timeframe="M15", close=2000.0,
            confidence=0.7, orch_result=None,
        )
    assert ticket is None
    mt5.send_order.assert_not_called()
