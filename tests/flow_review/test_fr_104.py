"""FR-104: direct historical-hook emission bypasses the naked-order guard."""
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from test_fr_103 import sandbox, emit


# Fixed in source (live hook refuses an order without a valid take_profit_2); xfail marker removed 2026-11-18.
def test_missing_stops_are_not_submitted(tmp_path, monkeypatch):
    hook = sandbox(tmp_path, monkeypatch)
    send = Mock(return_value=42)
    monkeypatch.setattr(hook, "_get_telegram", lambda: None)
    monkeypatch.setattr(hook, "_get_mt5", lambda: SimpleNamespace(send_order=send))
    emit(hook, {"direction": 1, "trade_intent": "BUY"})
    assert not send.called, "missing SL/TP submitted as zero-price protection"
