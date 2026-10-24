"""FR-121: post-process submission errors must not strand the consumer."""
import asyncio
import pytest
from test_fr_103 import sandbox
from test_fr_112 import rail_case
from test_fr_115 import closed_bar
from test_fr_118 import bounded_drain


@pytest.mark.xfail(strict=True, reason="FR-121")
@pytest.mark.parametrize("stage", ["as_trade_data", "preflight", "submit", "to_position", "register_fill"])
def test_unhandled_stage_does_not_strand_bar_queue(tmp_path, monkeypatch, stage):
    from types import SimpleNamespace as NS
    sandbox(tmp_path, monkeypatch)
    rail, ctx = rail_case(tmp_path, monkeypatch, {"ultron": {"decision": "approve"}, "trade_plan": {}})
    def fail(*a, **kw):
        raise RuntimeError("synthetic " + stage + " failure")
    ctx.orders.submit.return_value = NS(status="FILLED")
    ctx.orders.to_position = lambda *a: NS()
    ctx.risk.register_fill = lambda *a: None
    owner = ctx.feeder if stage == "as_trade_data" else ctx.risk if stage in ("preflight", "register_fill") else ctx.orders
    monkeypatch.setattr(owner, stage, fail)
    async def inline(fn, *args):
        return fn(*args)
    monkeypatch.setattr(asyncio, "to_thread", inline)
    async def run():
        await rail.ingest_closed_bar(closed_bar(0))
        await rail.ingest_closed_bar(closed_bar(1))
        await bounded_drain(rail, rail.run_until_bar_queue_empty)
    asyncio.run(run())
