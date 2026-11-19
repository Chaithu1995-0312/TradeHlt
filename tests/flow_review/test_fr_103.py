"""FR-103: the isolated historical MT5 hook must use the plan direction."""
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest


def sandbox(tmp_path, monkeypatch):
    """Import production modules only after logs and MT5 have been isolated."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    monkeypatch.setitem(sys.modules, "MetaTrader5", NS())
    import utils.logging_config as logs
    monkeypatch.setattr(logs, "LOG_DIR", tmp_path / "logs")
    from config_layer import production_config as prod
    root = Path(__file__).resolve().parents[2]
    monkeypatch.setattr(prod, "_get_registry_path", lambda version, *a, **kw:
                        root / "configs" / "production" / (version + ".json"))
    import runtime.live_engine_hook as hook
    return hook


def bridge(tmp_path, monkeypatch):
    sandbox(tmp_path, monkeypatch)
    import live.mt5_bridge as mod
    requests = []
    fake = NS(
        TRADE_ACTION_DEAL=1, ORDER_TIME_GTC=0, ORDER_FILLING_IOC=1,
        TRADE_RETCODE_DONE=10009,
        # send_order fails closed on a tick without a fresh broker clock, so the fake supplies one.
        symbol_info_tick=lambda symbol: NS(ask=101.0, bid=100.0,
                                           time_msc=datetime.now(timezone.utc).timestamp() * 1000),
        order_send=lambda request: requests.append(request) or NS(retcode=10009, order=42),
    )
    monkeypatch.setattr(mod, "_mt5", fake)
    monkeypatch.setattr(mod, "_MT5_AVAILABLE", True)
    # send_order is @guarded_entry: it returns None unless the durable safety state is initialized and
    # untripped. Use an isolated, initialized state so the test never touches logs/kill_switch_state.json.
    from uat import safety_state
    state_path = tmp_path / "kill_switch_state.json"
    monkeypatch.setattr(safety_state, "DEFAULT_PATH", state_path)
    safety_state.command("initialize", "fr103-test-initialize", reviewed=True, expected_revision=0, path=state_path)
    return mod.MT5Bridge(enabled=True, dry_run=False), requests


def emit(hook, plan):
    engine = object.__new__(hook.HookedLiveEngine)
    engine._hook_submit_orders = True
    return engine._emit_live_io(
        ultron_result={"decision": "approve", "final_position_size": 0.1},
        ks_blocked=False, trade_plan=plan, pair="XAUUSD", timeframe="M15",
        close=100.0, confidence=0.9, orch_result=None,
    )


@pytest.mark.xfail(strict=True, reason="FR-103")
def test_long_breakout_submits_buy(tmp_path, monkeypatch):
    mt5, requests = bridge(tmp_path, monkeypatch)
    import runtime.live_engine_hook as hook
    monkeypatch.setattr(hook, "_get_telegram", lambda: None)
    monkeypatch.setattr(hook, "_get_mt5", lambda: mt5)
    ticket = emit(hook, {"direction": 1, "trade_intent": "BREAKOUT",
                         "stop_loss": 90.0, "take_profit_1": 120.0})
    assert ticket == 42
    assert requests[0]["type"] == mt5._ORDER_BUY, "long BREAKOUT was submitted as SELL"
