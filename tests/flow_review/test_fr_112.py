"""FR-112: kill-switch blocked hook results must prevent paper submission."""
import asyncio
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from test_fr_113 import hook_case


def rail_case(tmp_path, monkeypatch, result=None):
    from runtime.live_rail_orchestrator import LiveRailOrchestrator
    from inout.live_rail.types import OrderVenue
    cfg = NS(queues=NS(tick_maxsize=10, bar_maxsize=10), timeframe="M15",
             order_manager=NS(enabled=True), hook_submit_orders=False,
             order_venue=OrderVenue.PAPER, dry_run=True, auto_execute=False)
    orders = NS(submit=Mock(return_value=NS(status="REJECTED")))
    ctx = NS(cfg=cfg, feeder=NS(push=lambda bar: None, ready=lambda: True,
             as_trade_data=lambda *a: {}), risk=NS(preflight=lambda symbol: {"decision": "pass"},
             state=lambda: {}), hook=NS(process=lambda *a, **kw: result or {}),
             orders=orders, port=None, breaker=NS(is_open=lambda: False))
    rail = LiveRailOrchestrator(ctx, report_path=tmp_path / "audit.jsonl")
    return rail, ctx


@pytest.mark.xfail(strict=True, reason="FR-112")
def test_tripped_hook_result_does_not_submit_paper_order(tmp_path, monkeypatch):
    engine, data, seen, lines = hook_case(tmp_path, monkeypatch)
    result = engine.process(data, None, None)
    assert result["ks_blocked"] is True and result["ultron"]["decision"] == "approve"
    rail, ctx = rail_case(tmp_path, monkeypatch, result)
    bar = NS(symbol="XAUUSD", candle=NS(index=0))
    # Execute to_thread inline; this is an in-memory fake, no worker threads.
    async def inline(fn, *args):
        return fn(*args)
    monkeypatch.setattr(asyncio, "to_thread", inline)
    asyncio.run(rail._on_closed_bar(bar))
    assert not ctx.orders.submit.called, "kill-switch blocked result still submitted"
