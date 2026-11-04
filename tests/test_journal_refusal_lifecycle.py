"""Account refusal is not a paper position or a realised exit."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import pytest

from config_layer.crt_engine_v2 import CRTState, Candle, Direction, Trade
from core.position_sizing import NetTargetPolicy
from runtime.backtest_v2 import CapitalCurve, TradeJournal
from runtime.crt_bar_driver import CRTBarDriver
from tests.helpers.crt_config import crt_engine_for_test
from tests.test_crt_replay_runner import full_run, _run, _select


def _new_intent():
    engine = crt_engine_for_test()
    candle = Candle(datetime(2026, 1, 5, 12, tzinfo=timezone.utc), 100, 101, 99, 100.5, index=12)
    trade = Trade("unbooked-1", Direction.LONG, 100, 99, 101, 102,
                  status="OPEN", opened_at=candle.timestamp, open_candle_index=12)
    engine.state.current_candle_index = 12
    engine.state.current_state = CRTState.EXECUTION
    engine.state.active_trade = trade
    return engine, candle, trade


def test_rejection_resets_without_creating_an_exit_or_pnl():
    engine, candle, trade = _new_intent()
    engine.reject_unbooked_trade(trade.id, candle, reason="size_below_min_lot")
    assert engine.state.active_trade is None
    assert engine.state.current_state == CRTState.RANGE
    assert trade.status == "REJECTED"
    assert trade.pnl == trade.partial_pnl == 0
    assert trade.closed_at is None
    rejected = [e for e in engine.state.event_log if e.event == "TRADE_ADMISSION_REJECTED"]
    assert len(rejected) == 1
    assert rejected[0].metadata["id"] == trade.id
    assert rejected[0].metadata["admission_reason"] == "size_below_min_lot"
    assert not any(e.event.startswith("TRADE_STOPPED") or e.event == "TRADE_TP2"
                   for e in engine.state.event_log)


@pytest.mark.parametrize("invalid", ["identity", "old-entry", "timestamp", "partial", "pnl", "reason",
                                    "absent", "closed-time", "partial-pnl", "wrong-state"])
def test_rejection_guard_refuses_without_mutation(invalid):
    engine, candle, trade = _new_intent()
    trade_id, reason = trade.id, "size_below_min_lot"
    if invalid == "identity":
        trade_id = "other-trade"
    elif invalid == "old-entry":
        trade.open_candle_index -= 1
    elif invalid == "timestamp":
        trade.opened_at -= timedelta(minutes=15)
    elif invalid == "partial":
        trade.status = "TP1"
    elif invalid == "pnl":
        trade.pnl = 1.0
    elif invalid == "absent":
        engine.state.active_trade = None
    elif invalid == "closed-time":
        trade.closed_at = candle.timestamp
    elif invalid == "partial-pnl":
        trade.partial_pnl = 1.0
    elif invalid == "wrong-state":
        engine.state.current_state = CRTState.RANGE
    else:
        reason = ""
    active_before = engine.state.active_trade
    before = (trade.status, trade.pnl, engine.state.current_state, len(engine.state.event_log))
    with pytest.raises(ValueError):
        engine.reject_unbooked_trade(trade_id, candle, reason=reason)
    assert engine.state.active_trade is active_before
    assert before == (trade.status, trade.pnl, engine.state.current_state, len(engine.state.event_log))


@pytest.mark.parametrize("refusal", ["size", "net-target"])
@pytest.mark.parametrize("full_run", [
    ("M15", "approval_bar_legacy"), ("H4", "approval_bar_legacy"),
    ("M15", "approval_bar_close"), ("H4", "approval_bar_close"),
], indirect=True)
def test_real_journal_refusal_clears_before_next_bar(full_run, monkeypatch, refusal):
    fixture = full_run
    pending, cleared, journals = [], [], []
    original_open = TradeJournal.on_trade_opened
    original_build = CRTBarDriver.build

    def observe_open(self, *args, **kwargs):
        if refusal == "net-target":
            self.net_target_policy = NetTargetPolicy(0.1, 0.99, 0.312)
            self._tp1_fraction = 0.0
        original_open(self, *args, **kwargs)
        assert self.open_trade is None
        journals.append(self)
        pending.append(kwargs["trade"].id)

    def build(cls, *args, **kwargs):
        driver = original_build(*args, **kwargs)
        original_advance = driver.advance

        def advance(bar):
            if pending:
                assert driver.engine.state.active_trade is None, "Refused entry remained active into the next bar"
                assert driver.engine.state.current_state == CRTState.RANGE
                cleared.extend(pending)
                pending.clear()
            return original_advance(bar)

        monkeypatch.setattr(driver, "advance", advance)
        return driver

    monkeypatch.setattr(CRTBarDriver, "build", classmethod(build))
    monkeypatch.setattr(TradeJournal, "on_trade_opened", observe_open)
    if refusal == "size":
        monkeypatch.setattr(CapitalCurve, "position_size", lambda *args, **kwargs: 0.0)
    _select(fixture)
    metrics = _run(fixture)
    assert len(cleared) == len(journals) == 2
    journal = journals[0]
    assert journal.cap.current_capital == journal.cap.initial_capital
    assert journal.closed == []
    assert metrics.approved_trades == metrics.wins == 0
    expected_reason = "size_below_min_lot" if refusal == "size" else "net_target_below_min"
    assert [r.reason for r in journal.rejections] == [expected_reason, expected_reason]
    # The runner flushes and drains its in-memory event log; verify persisted evidence.
    manifest_path, = (fixture.root / "recipient").glob("*/run_manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    events = [json.loads(line) for line in Path(manifest["artifacts"]["events"]).read_text(
        encoding="utf-8").splitlines() if line.strip()]
    assert sum(e["event"] == "TRADE_ADMISSION_REJECTED" for e in events) == 2
    assert not any(e["event"].startswith("TRADE_STOPPED") or e["event"] == "TRADE_TP2" for e in events)
