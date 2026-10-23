I'll read the handoff and follow it exactly, without editing any file.The handoff is a read-only review of every packet in `A_batch10.md`. I'll open that file and review each packet in order.The packet file has seven reviews. I'll check the source behind the suspicious spots and an existing reply so the format matches.The packet text matches the live hook, with a few line offsets. I'll read the callees that decide whether those spots are real logic bugs.## PACKET A-0286

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_engine_hook.py:751-760` | `_last_reset_date` starts as `None`. The first `apply_reset_if_new_day` sees `None != today` and writes `trades_today=0` and `daily_loss_pct=0.0` into the dict it was given. The class docstring says this happens on a UTC day rollover. `UltronLiveAdapter._roll_day` (`src/core/ultron_live_adapter.py:71-74`) latches the first day and leaves the counters alone. | The first latch of a UTC day records the day. Counters already belonging to that day stay as passed. Zero them only when the latched day changes. | A fresh tracker receives `{"trades_today": 4, "daily_loss_pct": 3.0}` on the current UTC date. The dict comes back as `trades_today=0`, `daily_loss_pct=0.0`. Ultron Check 3 and Check 4 then see an empty day. | Med | 86 | On `_last_reset_date is None`, set it to `today` and return `False`. Zero the two fields only when `_last_reset_date` is a real date and differs from `today`. |

Need to see: none. `_get_live_cfg` (`src/runtime/live_engine_hook.py:804-808` on the current file; the packet's line numbers are a few lines low) is not called by the tracker. The inferred edge is unused. The tracker mutates only the dict it is given. The paper rail's ledger is `UltronLiveAdapter`, which rolls the day in `preflight` before `process`.

No High issues.

## PACKET A-0287

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/live/mt5_bridge.py:198-199` | Any `action` other than `"BUY"` (case-insensitive) is sent as `ORDER_TYPE_SELL`. `_emit_live_io` passes `trade_plan["trade_intent"]` (`src/runtime/live_engine_hook.py:945-950`). `_derive_intent` returns `BREAKOUT`, `PULLBACK`, `LIQ_SWEEP`, `REVERSAL`, `CONTINUATION`, or `UNKNOWN`. | The order side is BUY for direction `1` and SELL for direction `-1`. Any other token is refused and no order is sent. | `send_order("XAUUSD", "BREAKOUT", 0.1, 2300.0, 2400.0)` with `dry_run=False` builds a request whose `type` is `_ORDER_SELL` (`1`). A long breakout is sold. | High | 95 | Accept only `BUY` and `SELL`. Have the caller pass the side from `trade_plan["direction"]`. Return `None` for any other action. |
| 2 | `src/live/mt5_bridge.py:198` | `lot_size` is rounded to 2 decimals and then raised to `_lot_min` when the result is smaller. A zero or dust size becomes a real minimum-lot order. | A size below `lot_min`, or a non-finite size, is not sent. The order returns `None`. | `lot_min=0.01`, `lot_size=0.0`. The live branch sends `volume=0.01`. | Med | 92 | If the rounded size is `< lot_min` or non-finite, log and return `None` before `order_send`. |
| 3 | `src/config_layer/execution_planner.py:351-362` | `close` and `atr` are rejected when missing, non-finite, or `<= 0`. `high` and `low` are only compared with `<=`. `float("nan") <= x` is false, so a NaN high passes. `None` raises `TypeError` out of `plan()` instead of `reject_invalid`. On disk these four keys are strict reads; the packet's `.get(..., 0)` paste is stale. | A non-finite or non-numeric high or low returns an error string, the same way `close` and `atr` do. | `close=1900`, `atr=0.001`, `high=float("nan")`, `low=1890`. `_validate_prices` returns `None`. A short stop is then `nan`. | Med | 90 | Require `high` and `low` to be finite and `high > low > 0` before returning `None`. |
| 4 | `src/regime/config_router.py:154-162` | A regime absent from `self._map["fusion_weights"]` returns the hardcoded `DEFAULT_FUSION_WEIGHTS` (`crt` / `ema_momentum_kernel` / `feature_cluster_similarity` / `candle_commitment`). The map in `configs/production/regime_map.json` stores `crt` / `gaussian` / `zone` / `rr`. | A missing regime weight row fails closed. The returned keys are the fusion schema the consumer adds. | `get_fusion_weights("VOLATILE")` returns the hardcoded dict. `get_fusion_weights("TRENDING")` returns the `gaussian`/`zone`/`rr` dict. | Low | 78 | Raise `ConfigKeyMissingError` when the regime is absent. Store one key schema. |

Need to see: none. Disk `_derive_intent` (`src/config_layer/execution_planner.py:427-436`) reads `pullback_retest_depth_min`, `pullback_retest_depth_max`, `pullback_max_candles_since_sweep`, and `breakout_body_ratio_min` from config. The packet's `0.3` / `0.7` / `5` / `0.6` literals are not the function on disk. `_TTL_MAP` includes `CONTINUATION`. `EngineRunner.run` does not read `context["fusion_weights"]` (finding 4 is inert on the live hook). `MT5Bridge.connect` catches its own errors and returns `False`; it does not leave `_get_mt5`'s `except` as the sticky path.

```python
def test_send_order_refuses_an_intent_name(monkeypatch):
    import live.mt5_bridge as mb
    bridge = mb.MT5Bridge(enabled=True, dry_run=False, magic=1, deviation=10, slippage=3, lot_min=0.01, lot_max=5.0)
    sent = {}

    class _Tick:
        ask, bid = 2400.0, 2399.0

    class _Result:
        retcode = 10009
        order = 7

    fake = type("M", (), {})()
    fake.symbol_info_tick = lambda symbol: _Tick()
    fake.order_send = lambda req: sent.setdefault("req", req) or _Result()
    fake.TRADE_ACTION_DEAL = 1
    fake.ORDER_TIME_GTC = 0
    fake.ORDER_FILLING_IOC = 1
    fake.TRADE_RETCODE_DONE = 10009
    monkeypatch.setattr(mb, "_MT5_AVAILABLE", True)
    monkeypatch.setattr(mb, "_mt5", fake)
    bridge.send_order("XAUUSD", "BREAKOUT", 0.10, 2390.0, 2420.0)
    assert "req" not in sent  # current code sends type == _ORDER_SELL
```

## PACKET A-0288

no findings

Need to see: none. `KillSwitch.register_trade` (`src/uat/kill_switch.py:133-137`) accumulates only `pnl_inr < 0`, which matches this function's docstring. A Telegram exception is logged and the trip result is still returned. `send_kill_switch`'s default `pair=""` renders as `ALL`, and this kill switch is one global accumulator. The only callers are tests in `tests/test_live_integration.py`.

No High issues.

## PACKET A-0289

no findings

Need to see: none. `from_prod_config` calls `from_config`, which calls `assert_safe_to_start` (`src/runtime/live_rail_orchestrator.py:132`). `volume_mode` is restricted to `sum_size` and `tick_count` before `BarBuilder` is constructed (`src/inout/live_rail/config.py:20`, `:93-96`). `required_warmup_rows()` with no argument reads the active `feature_pipeline` section. The FeatureStore boundary runs in `HookedLiveEngine.process`, which is outside this constructor chain (F-085, already recorded).

No High issues.

## PACKET A-0290#1/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_engine_hook.py:1051-1058` | The comment says the classifier label and `ConfigRouter.get_fusion_weights` are injected so `EngineRunner` can select regime weights. `EngineRunner.run` never reads `context["regime"]` or `context["fusion_weights"]`. Fusion uses `detect_regime` (`src/core/engine_runner.py:870-884`), which returns `trend` / `range` / `neutral`. | Either pass that regime and those weights into `FusionEngine.compute`, or stop writing them. The comment should name the regime function that actually runs. | Classifier returns `HIGH_VOLATILITY` and the router returns the `gaussian`/`zone`/`rr` weight row. Fusion still runs on `detect_regime`'s label and `fusion_engine.regime_fusion_weights`. | Low | 90 | Delete the unused context write, or pass `weights=` / `regime=` through `EngineRunner` into `FusionEngine.compute`. |

Need to see: none for the names this window uses. Disk `gaussian_p_win` is `max(probabilities)` or `neutral_score()` (`src/runtime/live_engine_hook.py:1036-1038`). `LiveEngine.process` documents that max as the definition (`src/engines/live_engine.py:991-996`). `_load_engine_config` returns a deepcopy, so `engine_config["instrument"] = _orch_pair` does not stick in the cache. Hard drift is log-only (F-008, already recorded). The packet's `probabilities or [0.5]` paste is not the line on disk.

No High issues.

## PACKET A-0290#2/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_engine_hook.py:1425-1441` | On a tripped kill switch the function sets `ks_blocked` and returns before `_emit_live_io`. `result["ultron"]` is already the Ultron decision, including `approve`. `LiveRailOrchestrator._on_closed_bar` submits when `ultron.decision == "approve"` and never reads `ks_blocked` (`src/runtime/live_rail_orchestrator.py:399-411`). | A tripped kill switch is the decision the paper rail executes. The returned Ultron decision is a reject, and the order manager does not submit. | Ultron returns `decision=approve`. `KillSwitch.is_tripped()` is true. `process` returns `ks_blocked=True` with `ultron.decision` still `approve`. The paper rail calls `orders.submit`. | High | 88 | Before the early return, set `result["ultron"]["decision"]` to `reject` and `risk_reason` to the trip reason. Have `_on_closed_bar` require `not result.get("ks_blocked")`. |
| 2 | `src/runtime/live_engine_hook.py:1363` | The call uses finding A-0286. The first latch zeros `trades_today` and `daily_loss_pct` on the local snapshot Ultron reads. The adapter ledger is not updated from `ultron_result["portfolio_state"]`. | Ultron reads the same counters `preflight` just checked. A same-day snapshot is not zeroed. | Adapter state is `trades_today=4`, `daily_loss_pct=3.0`, and the module tracker has never latched. The dict passed to `wrapper.evaluate` has both counters at `0`. | Med | 84 | Use the A-0286 latch. Keep the adapter as the only ledger and pass its dict through unchanged on the same UTC day. |
| 3 | `src/runtime/live_engine_hook.py:1403-1418` | Every bar is collected with `outcome["win"]=False` and `outcome["rr"]` set to the planned `rr_ratio`. `collector.collect` stores that pair under `outcome.actual` (`src/core/collector.py:174-176`) at entry, before any close. | `actual` is written when a position closes. An entry record leaves win and realized R empty. | A planned `rr_ratio` of `1.5` is logged as `actual.win=false`, `actual.rr=1.5` on the signal bar. | Med | 85 | Pass win and realized R only from `register_close`. On the entry record, omit `actual` or set it to null. |

Need to see: none. The packet's `_risk_capital_inr = balance * risk_percent / 100` paste is not on disk. Disk uses `AccountRules.max_sl_inr` (`src/runtime/live_engine_hook.py:1275-1291`). `compute_crt_levels` raises on `atr <= 0` and on a bad direction (`src/core/gate_intelligence.py:69-74`); it does not return the `0.0` stops the naked-guard comment describes. `regime_factors` on the active config uses `trend` / `range` / `neutral`, which matches `detect_regime`.

```python
def test_tripped_kill_switch_is_not_an_approve(monkeypatch):
    # Build the same return the early-return path builds: ultron approve, then the
    # kill-switch branch. Current code leaves decision == "approve".
    ultron = {"decision": "approve", "final_position_size": 0.1, "risk_reason": "ok"}
    result = {"ultron": ultron, "trade_plan": {"decision": "execute"}}
    # mirror live_engine_hook.py:1428-1441
    ks_tripped = True
    if ks_tripped:
        result["ks_blocked"] = True
        result["ks_reason"] = "daily"
        # function returns here
    assert result["ks_blocked"] is True
    assert str(result["ultron"]["decision"]).lower() != "approve"
```

## PACKET A-0292

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/live_rail_feeder.py:120-126` | `push` checks the symbol and appends. `ClosedBar.validate` checks OHLC and a non-empty period. A bar whose timestamp is older than the previous bar is appended, and the pipeline runs in append order. The last row's features are computed on a frame that already contains the later bar. | A bar timestamp `<=` the previous bar's timestamp raises. The frame stays in time order, so a feature row does not see a later bar. | Push a 12:15 bar, then a 12:00 bar. `as_trade_data` serves the 12:00 bar's row, built from `[12:15, 12:00]`. | Med | 84 | Compare `bar.candle.timestamp` with `self._bars[-1].candle.timestamp` and raise `ValueError` before `append`. |
| 2 | `src/runtime/live_rail_feeder.py:199-218` and `:138-140` | `_features_for_n` is set to `len(self._bars)` before `pipeline.run()` / `build_features`. On an exception, the next `ready()` sees the cache hit, skips the rebuild, and returns `False` because `_last_features` is still `None`. | A failed build stays uncached, so the next `ready()` raises the same feature error. `False` means warmup only. | Bar `warmup+1` makes `build_features` raise `ValueError` (NaN). The first `ready()` raises. The second `ready()` on the same bars returns `False`. | Med | 86 | Set `_features_for_n` only after `self._last_features` is assigned. On exception, set it back to `-1`. |

Need to see: none. Disk `_bars_to_frame` also strips timezone to naive UTC (`src/runtime/live_rail_feeder.py:241-243`); the packet ends at the `DataFrame` constructor. `_HOOK_MACD_ALIAS = "macd_hist"` is the hook's declared input for `macd_hist_z` (`src/runtime/live_engine_hook.py:702-705`). `build_features` iterates `CANONICAL_FEATURES`. Its docstring still says 48 names and schema v6.0; `SCHEMA_VERSION` is `9.0` and the vector length is 79 (`src/features/feature_schema.py:335-340`). The function body follows the tuple. `BarBuilder.on_tick` already rejects a time-reversed tick before a normal rail `push`.

No High issues.

STATUS: DONE
checked: 2026-10-24
