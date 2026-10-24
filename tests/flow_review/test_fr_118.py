"""FR-118: consumer failure must terminate a queue drain promptly."""
import asyncio
from unittest.mock import patch
import pytest
from test_fr_103 import sandbox
from test_fr_112 import rail_case
from test_fr_115 import closed_bar


async def bounded_drain(rail, trigger, *, queue_kind="bar", error="synthetic"):
    """Retrieve every child exception and cancel all pending tasks on every path."""
    children = []
    create_task = asyncio.create_task
    def tracked(coro, *args, **kwargs):
        task = create_task(coro, *args, **kwargs)
        children.append(task)
        return task
    timed_out = False
    with patch.object(asyncio, "create_task", tracked):
        try:
            try:
                await asyncio.wait_for(trigger(), timeout=0.15)
            except TimeoutError:
                timed_out = True
            except RuntimeError as exc:
                assert error in str(exc)
        finally:
            for task in children:
                if not task.done():
                    task.cancel()
            results = await asyncio.gather(*children, return_exceptions=True)
    if timed_out:
        assert any(isinstance(exc, RuntimeError) and error in str(exc) for exc in results), results
        queue = rail._bar_q if queue_kind == "bar" else rail._tick_q
        assert queue.qsize() > 0, "timeout must leave a queued item after the worker exception"
        pytest.fail(f"{queue_kind} queue drain timed out after {error} failure; queued item stranded")


@pytest.mark.xfail(strict=True, reason="FR-118")
def test_push_failure_does_not_strand_bar_queue(tmp_path, monkeypatch):
    sandbox(tmp_path, monkeypatch)
    rail, ctx = rail_case(tmp_path, monkeypatch)
    def fail(bar):
        raise RuntimeError("synthetic feeder.push failure")
    ctx.feeder.push = fail
    async def run():
        await rail.ingest_closed_bar(closed_bar(0))
        await rail.ingest_closed_bar(closed_bar(1))
        await bounded_drain(rail, rail.run_until_bar_queue_empty)
    asyncio.run(run())
