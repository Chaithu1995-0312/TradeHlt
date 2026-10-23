I'll read the handoff and follow it exactly, without editing any file.The batch has six packets. I'll read the functions around the unresolved calls so the review stays on the code, not guesses.## PACKET A-0293

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_rail_feeder.py:156-160` (packet paste same lines) | The fail-closed guard accepts any bar whose `candle.timestamp` equals the last pushed bar. Open, high, low, close, and volume are then taken from the argument while features stay on the last pushed bar. | A bar that is a different close is refused, matching the error text in that same guard. | Push a bar at timestamp T with close 100. Call `as_trade_data` with another bar at T whose close is 105. The returned dict has close 105 and features built from close 100. | Low | 86 | Compare the candle identity that the features were built from (timestamp plus OHLC), and raise the existing `ValueError` when any of those differ. |

Need to see: none. `ExecutionEngine.stop_price` returns `None` when the displacement candle or the direction is missing, and otherwise a price from `state.atr_abs` (`src/config_layer/crt_engine_v2.py:2575-2598`). `atr_abs` is a float defaulting to 0.0. `_live_sl_anchor_stop` reads the shadow dict with the int keys `1` and `-1` (`src/runtime/live_engine_hook.py:243-244`), which is what `as_trade_data` writes. On disk, `OrderManager.to_position` also stores `execution_id=fill.execution_id` (`src/live/order_manager.py:145`). The packet paste stops before that argument.

No High issues.

## PACKET A-0294

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_rail_orchestrator.py:248-257` (packet paste `:221-230`) | `run_until_bar_queue_empty` waits on `_bar_q.join()` and only treats `CancelledError` from the consumer task as a finished drain. `_consume_bars` (`:351-360`) lets every other exception end the task. `join()` then waits until every queued bar has been `task_done`. | A consumer that has exited finishes the drain: the exception is surfaced, or the remaining bars are marked done and the helper returns. | Two closed bars are queued. The first bar makes `_on_closed_bar` raise before its per-bar `except` (see A-0297). The first bar is marked done in `finally`. The second bar stays in the queue. `join()` waits with no consumer left. | High | 90 | After the consumer task ends, leave `join()` immediately. Await the task and propagate its exception, or cancel and drain the unfinished count before waiting. |

Need to see: none. `summarize_audit` on disk (`:433-445`) matches the packet: a missing file returns an empty tally, and a bad JSON line raises.

```python
def test_bar_queue_drain_finishes_when_consumer_raises(tmp_path):
    # Two bars queued before the helper starts, so the second is still queued
    # when the first kills _consume_bars. Current code blocks in Queue.join.
    orch = _orch_with_raising_as_trade_data(tmp_path)  # as_trade_data raises KeyError
    async def _run():
        await orch.ingest_closed_bar(_closed_bar(0))
        await orch.ingest_closed_bar(_closed_bar(1))
        await orch.run_until_bar_queue_empty()
    with pytest.raises(KeyError):
        asyncio.run(asyncio.wait_for(_run(), timeout=2))
```

## PACKET A-0295

no findings

Need to see: none. `HookedLiveEngine.process` still runs the FeatureStore block after `LiveEngine.process` returns (`src/runtime/live_engine_hook.py:971-1017`). `LiveEngineConfig(enabled=False)` is the documented inert alert engine for this factory (`src/engines/live_engine.py:476-482`). `assert_safe_to_start` refuses a LongPort venue before `build_port` (`src/inout/live_rail/config.py:218-220`). `build_port` returns `None` for `MT5_CANDLES`, and `run_bars` is the path that has no tick port. On disk, `from_config` also passes `net_target_policy` and `account_rules` into `UltronRiskGate` (`src/runtime/live_rail_orchestrator.py:155-162`). The packet paste ends at `usd_inr_rate`.

No High issues.

## PACKET A-0296

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_rail_orchestrator.py:204-220` and `:336-349` (packet paste `:177-196` and `:239-252`) | `on_tick` raises `RuntimeError` on a time-reversed tick (`bar_builder.py:73-74`). `_pump_bars` catches only `CancelledError`, so that `RuntimeError` ends the task after `task_done` on the bad tick. `run_until_exhausted` then waits on `_tick_q.join()` while later ticks are still in the queue. | A failed tick ends the run by raising, or the remaining ticks are dropped and the port is stopped. | Three ticks for the configured symbol: 01:15, then 01:00, then 01:30. The 01:00 tick raises. The 01:30 tick is still queued. `_tick_q.join()` waits and `port.stop()` stays in the `finally` behind that wait. | High | 92 | Catch the bar-pump failure in `run_until_exhausted`, cancel the tick pump, drain or mark the tick queue done, then re-raise. Keep the `port.stop()` `finally` reachable. |
| 2 | `src/core/ultron_live_adapter.py:113-122` (packet paste `:105-114`) | `sl_dist` is computed and the function returns immediately when it is `<= 0`. Otherwise `unrealized_pct = 100 * (last - entry) * direction / account_balance`, while `equity = account_balance + (last - entry) * direction * qty`. The percent omits `qty`. The equity update multiplies by `qty`. A zero stop distance skips both updates. `account_balance` of 0 raises `ZeroDivisionError` inside `_pump_bars`, which is the same stuck-join path as row 1. | One mark formula updates both fields, including a zero stop distance. A zero balance is a refused mark with the position left unchanged and the pump still alive. | Balance 10000, entry 2000, stop 1990, last 2010, direction 1, qty 2. `unrealized_pct` becomes 0.1. Equity becomes 10020, which is 0.2% of the balance. The same position with stop 2000 leaves both fields untouched. | Med | 84 | Use one signed money figure for both fields. Skip the percent only when the balance is 0, and record that skip without raising into the tick pump. |

Need to see: none. `NormalizedTick.validate` rejects a naive timestamp and a non-positive price (`src/inout/live_rail/types.py:67-76`). `volume_mode` is restricted at config load (`src/inout/live_rail/config.py:93-95`). `drop_in_progress` on cancel matches the "emit incomplete is forbidden" contract and the existing drain test (3 ticks, 2 closed bars).

```python
def test_time_reversed_tick_does_not_stall_the_drain(tmp_path):
    # 01:15 sets the bucket, 01:00 raises, 01:30 is still in the tick queue.
    # Current code blocks in _tick_q.join() and never reaches port.stop().
    ticks = [_tick(15), _tick(0), _tick(30)]
    orch = _orch_with_port(tmp_path, _ListPort(ticks))
    with pytest.raises(RuntimeError, match="time-reversed"):
        asyncio.run(asyncio.wait_for(orch.run_until_exhausted(), timeout=2))
```

## PACKET A-0297

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_rail_orchestrator.py:385-418` (packet paste `:283-316`) | `ready()` is inside a `try` so a feature failure is audited and the consumer stays alive (`:369-376`). `as_trade_data`, `preflight`, `orders.submit`, `to_position`, and `register_fill` sit outside that `try`. Any exception there ends `_consume_bars`. `run_bars` (`:229-246`) and `run_until_bar_queue_empty` then block in `_bar_q.join()` while later bars are still queued. | A per-bar failure is audited under a named kind and the consumer continues, the same way `ready()` already behaves. The queue drain returns. | `as_trade_data` raises `KeyError` on bar 0. Bar 1 is already in `_bar_q`. Bar 0 is `task_done` in `finally`. The consumer task is dead. `join()` waits on bar 1. | High | 93 | Wrap the stretch from `as_trade_data` through `register_fill` in the same audit-and-return handler. Keep `task_done` in the consumer `finally`. |
| 2 | `src/runtime/live_rail_orchestrator.py:416` (packet paste `:314`) | A FILLED order with no `allowed_risk_pct` is booked at `0.0`. `register_fill` adds that 0 into `total_open_risk_pct`. | A missing risk field on an approve payload refuses the position and writes an audit row naming the missing key. | `hook.process` returns `ultron = {"decision": "approve", "final_position_size": 0.1}` and a plan `submit` can fill. The position is stored and open risk stays 0. | Low | 76 | Require `allowed_risk_pct` the same way `OrderManager.submit` requires `final_position_size`. Audit and skip `register_fill` when it is absent. |

Need to see: none. On disk, `preflight` also rejects `daily_loss_limit` (`src/core/ultron_live_adapter.py:93-98`). The packet paste of `preflight` omits that branch. `_roll_day` uses `datetime.now(timezone.utc)`, which is the live clock. `UltronRiskGate` does emit `allowed_risk_pct` on its own approve result (`src/core/ultron_risk_gate.py:544`).

```python
def test_as_trade_data_raise_lets_the_bar_drain_finish(tmp_path):
    # ready() is stubbed warm. as_trade_data raises. Two bars are queued
    # before run_bars starts. Current code blocks in _bar_q.join().
    orch = _orch_with_raising_as_trade_data(tmp_path)
    async def _run():
        return await orch.run_bars([_closed_bar(0), _closed_bar(1)])
    with pytest.raises(KeyError):
        asyncio.run(asyncio.wait_for(_run(), timeout=2))
```

## PACKET A-0298

no findings

Need to see: none. `Objective.__init__` takes `status` and `direction` (`src/config_layer/htf_state.py:81-85`). `ParentCRTTrack.__init__` starts at `CRTState.RANGE_C1` with no range and no sweep (`src/config_layer/parent_crt.py:84-87`). `ParentCandleBuilder` stores `keep` as a history maxlen, and this constructor passes `keep=3` (`src/features/parent_candle.py:70-80`). `calendar=None` is the constructor's documented UTC grid for constructed data. This `__init__` does no config read.

No High issues.

STATUS: DONE
checked: 2026-10-24
