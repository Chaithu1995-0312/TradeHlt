"""FR-119: a real BarBuilder time reversal must not hang the tick drain."""
import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS
import pytest
from test_fr_103 import sandbox
from test_fr_112 import rail_case
from test_fr_118 import bounded_drain


@pytest.mark.xfail(strict=True, reason="FR-119")
def test_time_reversed_tick_does_not_hang_drain(tmp_path, monkeypatch):
    sandbox(tmp_path, monkeypatch)
    from inout.live_rail.bar_builder import BarBuilder
    from inout.live_rail.types import NormalizedTick, ClockBasis, DataVenue
    rail, ctx = rail_case(tmp_path, monkeypatch)
    cfg = NS(bar_builder=NS(emit_incomplete_on_stop=False, volume_mode="sum_size"),
             timeframe_seconds=900, clock_basis=ClockBasis.UTC, data_venue=DataVenue.TICKDB, symbol="XAUUSD")
    builder = BarBuilder(cfg)
    ctx.bars = builder
    ctx.risk.mark_to_market = lambda *a: None
    ticks = [NormalizedTick(datetime(2026, 10, 24, tzinfo=timezone.utc) + timedelta(minutes=m),
                           "XAUUSD", 99.0, 101.0, 100.0, 1.0, i,
                           ClockBasis.UTC, DataVenue.TICKDB, "synthetic")
             for i, m in enumerate([15, 0, 30])]
    # Establish the producer exception independently before testing the real pump.
    probe = BarBuilder(cfg)
    probe.on_tick(ticks[0])
    with pytest.raises(RuntimeError, match="time-reversed tick"):
        probe.on_tick(ticks[1])
    async def no_op():
        pass
    async def stream():
        for tick in ticks:
            yield tick
    ctx.port = NS(start=no_op, stop=no_op, ticks=stream)
    async def run():
        await bounded_drain(rail, rail.run_until_exhausted,
                            queue_kind="tick", error="time-reversed tick")
    asyncio.run(run())
