"""Paper integration with controlled signals/outcomes, not market-performance evidence.

The existing feeder/hook DI seams supply one approved or rejected signal. Actual
OrderManager, PaperVenueExecutor, portfolio adapter, audit and report code run.
"""
from __future__ import annotations

import asyncio
from dataclasses import replace
import json
from unittest.mock import MagicMock

import pytest

from runtime.live_rail_orchestrator import LiveRailOrchestrator, PaperSettlement
from tests.test_live_rail_orchestrator import StubHook, _cfg, _closed_bar, _ctx


def _rail(tmp_path, *, approve=True, start=True):
    ctx = _ctx(_cfg(tmp_path / "unused.jsonl"), StubHook(approve=approve), tmp_path)
    ctx.feeder.push = lambda bar: None
    ctx.feeder.ready = lambda: True
    ctx.feeder.as_trade_data = lambda bar, state: {"symbol": bar.symbol}
    ctx.orders._ex.close = MagicMock(wraps=ctx.orders._ex.close)
    rail = LiveRailOrchestrator(ctx, report_path=tmp_path / "audit.jsonl")
    if start:
        asyncio.run(rail.run_bars([_closed_bar(0)]))
    return rail, ctx


def _outcome(**changes):
    receipt = PaperSettlement(
        execution_id="e1", symbol="XAUUSD", realized_pnl_inr=125.0,
        daily_loss_pct=0.0, source_ref="synthetic:test-outcome-1",
    )
    return replace(receipt, **changes)


def test_fill_close_report_and_next_trade(tmp_path):
    # A session, including repeated queue drains, belongs to one event loop.
    with asyncio.Runner() as runner:
        _fill_close_report_and_next_trade(tmp_path, runner)


def _fill_close_report_and_next_trade(tmp_path, runner):
    rail, ctx = _rail(tmp_path, start=False)
    runner.run(rail.run_bars([_closed_bar(0)]))
    initial = ctx.risk.state().account_balance
    assert ctx.risk.state().open_positions == 1
    assert ctx.risk.state().total_open_risk_pct == 0.5
    result = runner.run(rail.settle_paper_trade(_outcome()))
    assert result["execution_id"] == "e1"
    assert result["source_ref"] == "synthetic:test-outcome-1"
    report = rail.paper_report()
    assert report["audit_counts"] == {"FILL": 1, "TRADE_CLOSED": 1}
    assert report["account_balance_inr"] == initial + 125.0
    assert report["realized_pnl_inr"] == 125.0
    assert report["open_positions"] == 0
    assert report["total_open_risk_pct"] == 0
    assert report["pending_settlement_audits"] == []
    assert report["economic_claims_allowed"] is False
    ctx.orders._ex.close.assert_called_once_with(-1, "XAUUSD", 0.1)
    assert ctx.risk.preflight("XAUUSD")["decision"] == "pass"
    # A different identified signal can enter after the previous risk is released.
    original = ctx.hook.process
    def next_signal(*args, **kwargs):
        result = original(*args, **kwargs)
        result["trade_plan"]["execution_id"] = "e2"
        return result
    ctx.hook.process = next_signal
    runner.run(rail.run_bars([_closed_bar(1)]))
    assert ctx.risk.state().positions["XAUUSD"].execution_id == "e2"


def test_identical_concurrent_retry_and_conflicting_outcome(tmp_path):
    rail, ctx = _rail(tmp_path)
    async def settle_twice():
        return await asyncio.gather(rail.settle_paper_trade(_outcome()), rail.settle_paper_trade(_outcome()))
    first, second = asyncio.run(settle_twice())
    assert first == second
    assert rail.paper_report()["audit_counts"]["TRADE_CLOSED"] == 1
    assert ctx.risk.state().realized_pnl == 125.0
    ctx.orders._ex.close.assert_called_once()
    with pytest.raises(ValueError, match="conflicting"):
        asyncio.run(rail.settle_paper_trade(_outcome(realized_pnl_inr=200.0)))


@pytest.mark.parametrize("changes", [
    {"execution_id": "missing"}, {"symbol": "EURUSD"}, {"source_ref": " "},
    {"realized_pnl_inr": float("nan")}, {"realized_pnl_inr": float("inf")},
    {"daily_loss_pct": -1.0}, {"daily_loss_pct": float("nan")},
])
def test_invalid_receipt_has_no_close_or_accounting_side_effect(tmp_path, changes):
    rail, ctx = _rail(tmp_path)
    balance = ctx.risk.state().account_balance
    with pytest.raises(ValueError):
        asyncio.run(rail.settle_paper_trade(_outcome(**changes)))
    ctx.orders._ex.close.assert_not_called()
    assert ctx.risk.state().account_balance == balance
    assert ctx.risk.state().open_positions == 1


def test_refused_close_retains_risk_and_can_retry(tmp_path):
    rail, ctx = _rail(tmp_path)
    ctx.orders._ex.close.side_effect = [False, True]
    with pytest.raises(RuntimeError, match="refused close"):
        asyncio.run(rail.settle_paper_trade(_outcome()))
    assert ctx.risk.state().open_positions == 1
    assert ctx.orders.working_fill("e1").status == "FILLED"
    assert ctx.risk.state().realized_pnl == 0
    asyncio.run(rail.settle_paper_trade(_outcome()))
    assert rail.paper_report()["audit_counts"] == {"FILL": 1, "CLOSE_REJECT": 1, "TRADE_CLOSED": 1}


def test_audit_failure_retry_does_not_close_or_book_twice(tmp_path, monkeypatch):
    rail, ctx = _rail(tmp_path)
    audit = rail._audit
    def failed_write(record):
        raise OSError("synthetic disk failure")
    monkeypatch.setattr(rail, "_audit", failed_write)
    with pytest.raises(OSError):
        asyncio.run(rail.settle_paper_trade(_outcome()))
    assert rail.paper_report()["pending_settlement_audits"] == ["e1"]
    assert ctx.risk.state().realized_pnl == 125.0
    asyncio.run(rail._on_closed_bar(_closed_bar(1)))
    assert rail.process_attempts == 1, "pending outcome audit must block new entries"
    monkeypatch.setattr(rail, "_audit", audit)
    asyncio.run(rail.settle_paper_trade(_outcome()))
    ctx.orders._ex.close.assert_called_once()
    assert ctx.risk.state().realized_pnl == 125.0
    assert rail.paper_report()["pending_settlement_audits"] == []
    records = [json.loads(line) for line in (tmp_path / "audit.jsonl").read_text().splitlines()]
    assert [r["kind"] for r in records] == ["FILL", "TRADE_CLOSED"]


def test_loss_blocks_next_entry_and_daily_loss_cannot_decrease(tmp_path):
    rail, ctx = _rail(tmp_path)
    ctx.risk.state().daily_loss_pct = 4.0
    asyncio.run(rail.settle_paper_trade(_outcome(realized_pnl_inr=-100.0, daily_loss_pct=3.0)))
    assert ctx.risk.state().daily_loss_pct == 4.0
    assert ctx.risk.preflight("XAUUSD")["risk_reason"] == "daily_loss_limit"
    assert ctx.risk.state().total_open_risk_pct == 0


def test_rejected_signal_never_settles(tmp_path):
    rail, ctx = _rail(tmp_path, approve=False)
    assert rail.paper_report()["audit_counts"] == {"NO_ORDER": 1}
    with pytest.raises(ValueError, match="execution_not_open"):
        asyncio.run(rail.settle_paper_trade(_outcome()))
    ctx.orders._ex.close.assert_not_called()


def test_non_dry_run_refuses_settlement(tmp_path, monkeypatch):
    rail, ctx = _rail(tmp_path)
    ctx.cfg = replace(ctx.cfg, dry_run=False)
    with pytest.raises(RuntimeError, match="paper dry_run"):
        asyncio.run(rail.settle_paper_trade(_outcome()))
    ctx.orders._ex.close.assert_not_called()


def test_execution_identity_cannot_be_filled_again_after_close(tmp_path):
    rail, ctx = _rail(tmp_path)
    asyncio.run(rail.settle_paper_trade(_outcome()))
    signal = ctx.hook.process({"symbol": "XAUUSD"})
    fill = ctx.orders.submit(signal["trade_plan"], signal["ultron"])
    assert fill.status == "REJECTED"
    assert fill.reason == "execution_id_already_filled"
