reviewer: codex (read-only fallback while Grok balance was exhausted)

Review completed using file reading and search only. No files were changed; no tests or scripts were run. Findings are based on static inspection. Proposed tests are unexecuted, so their runtime results are **UNVERIFIED**.

## PACKET A-0219

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/inout/hummingbot_candle_fetcher.py:314` | Logs each fetch failure and returns only successful paths. If every fetch fails, returns `[]`; the CLI’s all-instruments branch still returns exit code zero (`scripts/data/fetch_candles_hummingbot.py:102–106`). | Preserve batch failure information so callers can distinguish complete success, partial failure, and total failure. | Two configured instruments; both `fetch()` calls raise connection errors. The command reports success without producing files. | Med | 98 | Return explicit successes and failures, or raise an aggregate error after attempting all instruments; make the CLI return nonzero on failure. |

**Need to see:**

- Hummingbot connector implementation or recorded responses to verify ordering, duplicate handling, pagination coverage, and timestamp units. These external integration properties remain **UNVERIFIED**.
- No missing FeatureStore call is reported here: this function fetches historical candles into CSV, rather than processing live bars.

**High-issue pytest tests:** None required.

## PACKET A-0220

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The helper converts seconds into UTC calendar fields in the format documented by `_write_csv`. Omitting an offset does not establish a defect under that explicit CSV format.

**Need to see:** Actual connector output to independently verify the seconds-based input contract; **UNVERIFIED**.

**High-issue pytest tests:** None required.

## PACKET A-0221

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

`start()` checks dependency availability, UTC clock basis, and the explicit XAUUSD venue restriction before enabling iteration. Connection establishment occurs in `_session()`; that separation alone is not a defect.

**Need to see:** None for the reviewed function. Network connection behavior remains **UNVERIFIED**.

**High-issue pytest tests:** None required.

## PACKET A-0222

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/inout/live_rail/binance_ws_adapter.py:79` | Checks the breaker only before entering a session. Stale messages can open it inside `_session()` at line 110; a later fresh tick reaches `record_success()`, which clears the open breaker, and is emitted. | Enforce the documented fail-closed contract: an open breaker must prevent further tick emission. | With `fail_count_disable=2`, three stale quotes open the breaker; a fresh quote on the same connection then resets it and escapes. | High | 100 | Check the breaker inside the session and immediately before resetting success or yielding; terminate with a fail-closed error when open. |
| 2 | `src/inout/live_rail/binance_ws_adapter.py:132` | Stores bid/ask before freshness validation. Trades reuse that cache but are aged using the trade timestamp, so a rejected stale book can supply quotes to a fresh trade. Cached quotes also survive reconnections. | Validate book freshness before caching and ensure reused quotes independently satisfy `max_quote_age_ms`; invalidate expired or disconnected quote state. | A book event from one minute ago is dropped at line 106 but cached. A current trade is emitted with that old bid/ask despite a 2,000 ms quote-age limit. | Med | 99 | Store the accepted book timestamp with its prices; require a fresh book for trade ticks and clear the cache on reconnect. |
| 3 | `src/inout/live_rail/binance_ws_adapter.py:151` | Labels every accepted event with the configured symbol without checking the event symbol or stream instrument. One bid/ask cache is shared across all configured streams. | Reject events whose instrument differs from the configured symbol, or maintain explicitly separated instrument state. | Configure `symbol="ETHUSDT"` while retaining the example’s `btcusdt@bookTicker` and `btcusdt@trade` streams. BTC prices are emitted as ETH ticks. | Med | 100 | Validate stream instruments against `cfg.symbol` before connecting and verify incoming event identity before updating the cache. |

**Need to see:**

- Actual Binance messages for the configured endpoint. Whether its book events supply `E` or `T` is **UNVERIFIED**; events lacking both are dropped before populating the quote cache.
- `NormalizedTick.validate()`, `CircuitBreaker.record_success()`, and the orchestrator caller were read. They do not prevent the breaker reset or instrument relabeling described above.

**Proposed pytest test for High issue 1 — unexecuted:**

```python
def test_binance_does_not_emit_after_breaker_opens(monkeypatch):
    import asyncio
    from types import SimpleNamespace

    import pytest

    from inout.live_rail.binance_ws_adapter import BinanceWsAdapter
    from inout.live_rail.resilience import CircuitBreaker, ReconnectPolicy

    cfg = SimpleNamespace(
        binance=SimpleNamespace(
            max_quote_age_ms=2000,
            heartbeat_s=15.0,
            ws_base="wss://example.invalid",
            streams=["btcusdt@bookTicker", "btcusdt@trade"],
        )
    )
    breaker = CircuitBreaker(fail_count_disable=2)
    adapter = BinanceWsAdapter(
        cfg, breaker, ReconnectPolicy(0.0, 0.0, 3)
    )
    adapter._running = True

    async def session():
        # Model _session recording three stale-quote failures,
        # followed by a fresh, validated tick on the same connection.
        for _ in range(3):
            breaker.record_failure()
        assert breaker.is_open()
        yield fresh_tick

    from datetime import datetime, timezone
    from inout.live_rail.types import ClockBasis, NormalizedTick, VenueName

    fresh_tick = NormalizedTick(
        ts=datetime.now(timezone.utc),
        symbol="BTCUSDT",
        bid=100.0,
        ask=101.0,
        last=100.5,
        size=0.0,
        seq=None,
        clock_basis=ClockBasis.UTC,
        venue=VenueName.BINANCE,
        raw_kind="book",
    )
    monkeypatch.setattr(adapter, "_session", session)

    async def check():
        iterator = adapter.ticks()
        try:
            with pytest.raises(RuntimeError, match="circuit open"):
                await anext(iterator)
        finally:
            await iterator.aclose()

    asyncio.run(check())
```

Static inspection predicts failure because `record_success()` clears the open breaker and the iterator returns `fresh_tick`. Actual execution is **UNVERIFIED**.

## PACKET A-0223

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/inout/live_rail/config.py:157` | Accepts zero or negative queue capacities. The orchestrator passes these directly to `asyncio.Queue`, where nonpositive capacity means unbounded operation, defeating the queue bound used for backpressure. | Require positive integer capacities when constructing configuration for bounded tick/bar queues. | `{"tick_maxsize": 0, "bar_maxsize": -1}` loads successfully and produces unbounded queues. | Med | 99 | Reject nonpositive values before constructing `QueuesCfg`; validate integer types without truncating fractional inputs. |

**Need to see:** None for the source path. Queue behavior was not executed and remains runtime **UNVERIFIED**.

**High-issue pytest tests:** None required.

## PACKET A-0224

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/inout/live_rail/config.py:191` | Uses Python truthiness for configuration booleans, including execution controls. Nonempty strings such as `"false"` become `True`; `null` becomes `False`. The same conversion occurs in nested configuration readers. | Reject malformed boolean values so declared controls retain their intended meaning and invalid configuration fails closed. | An otherwise valid section with `enabled="false"` and `order_manager.enabled="false"` loads with both controls enabled. `assert_safe_to_start()` does not reject these original types because they have already been discarded. | Med | 100 | Require actual JSON booleans for every boolean field before constructing configuration objects. |
| 2 | `src/inout/live_rail/config.py:71` | Applies `list()` to `streams` without verifying its type; a single stream string becomes individual characters. `_url()` joins those characters with `/`. | Reject malformed stream collections at configuration load. | `"streams": "btcusdt@trade"` becomes a list of characters and produces an invalid stream subscription URL. | Med | 100 | Require a nonempty list of nonempty strings and validate each stream’s instrument against the configured symbol. |

**Need to see:** None for these conversions. Actual startup and exchange rejection behavior remain **UNVERIFIED**. No production execution or live-money consequence is claimed.

**High-issue pytest tests:** None required.

STATUS: DONE
checked: 2026-10-26
