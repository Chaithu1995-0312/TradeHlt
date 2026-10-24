I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet is six semantic reviews. I'll read the cited source around each unresolved call so findings stay tied to the code.The review below is from the packet text plus the cited source. Nothing was executed, and no file was written. `strftime` results and the pytest snippets were not run.

## PACKET C-0205

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/utils/llm_logger.py:476-484` (reached from `export_all` at `src/uat/uat_runner.py:429`) | Area 6 summary sets `kill_switch_triggered` to True whenever any kill event exists, and copies loss, threshold, and latency from the last event only. | The summary should follow the scenario that actually halted, and `kill_switch_triggered` should be true only when some event's action is HALT. | `run_area_6` always logs the profitable scenario last, with `cumulative_loss_inr` 0 and action `NO_ACTION`. The export still says the switch triggered, with actual loss 0. | Med | 95 | Set the flag from `any(ev.action == "HALT")` and summarize the HALT event, or emit one summary object per scenario. |
| 2 | `src/utils/llm_logger.py:424-435` | Area 1 `sim_win_rate` is `tp_hits / max(tp_hits + sl_hits, 1)`. Area 1 never writes `outcome`, so both hit counts stay 0 and the rate is 0.0. | An unmeasured outcome rate should stay absent. A measured rate should use records that actually carry `TP_HIT` or `SL_HIT`. | One export of 30 Area 1 signals, all with `outcome=None`. Summary `sim_win_rate` is 0.0. | Med | 92 | Leave `sim_win_rate` out until at least one outcome is set. |
| 3 | `src/utils/llm_logger.py:468-473` | Area 5 summary writes `runs_per_strategy: 1000` as a literal. | The summary should use the simulation count on the result. `MonteCarloEngine.run` sets `n_simulations` to 0 when it returns `INSUFFICIENT_DATA` (`src/uat/monte_carlo.py:165-166`). | Three trades. Status is `INSUFFICIENT_DATA` and `n_simulations` is 0. The export still says 1000 runs. Active `v2_htfcrt_2026_08` `uat.monte_carlo.n_simulations` is 1000, so a full run matches the literal only on that path. | Low | 93 | Store `n_simulations` on `MonteCarloRecord` and copy it into the summary. |
| 4 | `src/utils/llm_logger.py:438-444` | Area 2 summary sets `accuracy_pct` from `SimulationRecord.correct`, and `candles_tested` from the simulation count. | The summary should name this as the pipeline-fidelity flag Area 2 always sets, and count candles separately from actionable simulations. | Area 2 sets `actual = predicted` and `correct = True` on every row (`src/uat/uat_runner.py:217-232`). The export shows 100.0 accuracy. | Low | 90 | Rename the summary fields to fidelity counts, or stop publishing `accuracy_pct` from that flag. |

Need to see: None. `LLMStructuredLogger.export` (`src/utils/llm_logger.py:496-514`) writes the path `export_all` passes. `from_prod_config` does not call `export_all`. Active config `configs/production/v2_htfcrt_2026_08.json` (`ACTIVE_VERSION`) has `uat.output_dir`, so the factory's `require(..., "output_dir")` is satisfied there.

No High issues.

## PACKET C-0206

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/uat/uat_runner.py:440-446` and `:200` | `_get_logger` keeps one logger per area for the life of the runner. Area 1 compares `len(log._signals)` with `min_trades`. `LLMStructuredLogger` describes one instance as one run (`src/utils/llm_logger.py:187-188`). | Each `run_all` / `run_area_1` should score only the signals appended in that call. | Active `uat.signal_accuracy.min_trades` is 20. First `run_all` logs 25 signals. Second `run_all` adds 0 actionable signals. The check sees 25 and raises no anomaly. | Med | 88 | Count signals added during this call, or construct a new logger at the start of each area run. |
| 2 | `src/uat/uat_runner.py:160-164` | `if alert_records` and `if trade_outcomes` skip areas 3, 4, and 5 for both `None` and `[]`. | `None` means "input not supplied." An empty list means "run the area on zero rows" so the zero-trade anomaly in `log_scorecard` can fire. | `run_all([], trade_outcomes=[], alert_records=[])` returns with areas 3–5 never started and no anomaly. | Low | 84 | Test `is not None` instead of truthiness. |
| 3 | `src/uat/uat_runner.py:216-217` | The comment says TP when confidence is greater than 0.65. The code assigns `TP_HIT` when `result.confidence >= 0.65`. | One boundary should own the 0.65 case, and the comment should use that same operator. | `result.confidence == 0.65` becomes `TP_HIT`. The comment describes `SL_HIT`. | Low | 96 | Use `>` or change the comment to `>=`. |
| 4 | `src/uat/uat_runner.py:224` and `:228` | `capital_deployed_inr` and `sl_inr_risk` are both set from `tr.sl_inr`. `StrategyResult` has an INR stop risk and no capital field (`src/strategies/strategy_result.py:51`). | DOCUMENTATION GAP (SPEC UNKNOWN): the capital field should carry capital or notional, and the stop field should keep stop risk. | Stop risk 500 INR on a 100000 INR book. Both fields export as 500. | Low | 72 | Pass capital in from the caller, or stop publishing `capital_deployed_inr` until a producer exists. |

`actual = predicted` and `correct = True` match the comment at `src/uat/uat_runner.py:218`. That path is pipeline fidelity.

Need to see: None. `StrategyResult.is_actionable` exists at `src/strategies/strategy_result.py:211`. `OrchestratorResult.is_actionable` is `signal in ("BUY", "SELL") and confidence > 0` (`src/strategies/strategy_orchestrator.py:195-196`).

No High issues.

## PACKET C-0207

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/uat/monte_carlo.py:160-175` consumed by `src/utils/llm_logger.py:332` | Below `MIN_TRADES` (10), `run` returns `status="INSUFFICIENT_DATA"`, `p_ruin=0.0`, `p_ruin_pass=True`, `n_simulations=0`. `log_monte_carlo` flags only when `p_ruin > 0.05`. | An unrun ruin gate should surface `INSUFFICIENT_DATA` on the anomaly path. `p_ruin_pass` is defined as `p_ruin <= 0.05` (`src/uat/monte_carlo.py:68`), so the boolean matches that sentence and still leaves the gate silent. | Three trades of `-100` INR. Area 5 logs `p_ruin=0.0%` and `status=INSUFFICIENT_DATA` with no anomaly. Export `all_passed` is true because every `p_ruin_pass` is true (`src/utils/llm_logger.py:469`). | Med | 90 | In `log_monte_carlo`, flag when `status == "INSUFFICIENT_DATA"`. |
| 2 | `src/uat/monte_carlo.py:218-241` | Curves stored as `p05` / `p50` / `p95` are the paths whose loop index is `int(n_simulations * 0.05/0.50/0.95)`, appended in that RNG order. Final-equity percentiles are a separate sorted-index calculation at `:229-253`. | `equity_percentiles` paths should be the simulations whose final equity sits at those percentiles. The dataclass text says the keys are sim indexes (`src/uat/monte_carlo.py:76`). | `n_simulations=1000`. The object labeled `p05` is simulation 50 in RNG order. A winning early draw is labeled as the 5th percentile path. | Med | 95 | Rank finished equities, then attach the curves at those ranks. |
| 3 | `src/uat/uat_runner.py:276-278` | `profit_factor` is 0 when `gross_loss == 0`, including a book of only wins. | Profit factor for a positive gross profit and zero gross loss is undefined or infinite. Both-zero can stay 0. The overfit check treats a large profit factor as the danger signal (`src/utils/llm_logger.py:311`, threshold 3.0). | Ten trades of `+100`. `profit_factor` exports as 0.0 and the overfit anomaly does not fire. | Med | 93 | Use `float("inf")` when `gross_profit > 0` and `gross_loss == 0`. |
| 4 | `src/uat/uat_runner.py:248-257` and `src/utils/llm_logger.py:286-293` | Missing `sl_inr` becomes `-1`, and `-1 <= 25000` sets `inr_correct` True. `fields_present` can be false. `log_alert` appends the record and flags only `latency_ms > 2000`. `sla_pass` defaults to True (`src/utils/llm_logger.py:117`). | A missing or non-positive stop should fail the INR check, and a failed completeness or INR check should flag an anomaly. The cap constant `_MAX_SL_INR` is 25000 (`src/utils/llm_logger.py:53`). | `{"payload": {}}`. `fields_present` is false, `inr_correct` is true, `sla_pass` stays true, and no anomaly is recorded. | Med | 94 | Default a missing `sl_inr` to a failing sentinel, and call `flag_anomaly` when `fields_present` or `inr_correct` is false. |
| 5 | `src/uat/uat_runner.py:245-256` | One record with `payload is None`, or a non-numeric `latency_ms` / `sl_inr`, raises `TypeError` or `ValueError`. `run_all` does not catch it, so later areas do not run. | Area 3 should record that row as a failed alert and continue. | `[{"payload": None, "latency_ms": 10}, {"payload": {"signal": "BUY", "pair": "XAUUSD", "sl_inr": 100, "tp_inr": 200, "confidence": 0.7}, "latency_ms": 50}]`. The second alert is never logged. | Med | 96 | Guard the row, log `fields_present=False`, and continue the loop. |
| 6 | `src/uat/uat_runner.py:280-284` | `APPROVED` requires `win_rate >= 0.35` and `n >= 10`. Any other book with `n >= 5` is `WARN`. Net INR and profit factor do not enter the status. | DOCUMENTATION GAP (SPEC UNKNOWN): a status named APPROVED should state whether net expectancy is in the rule. | 4 trades of `+1` and 6 of `-1000`. `n=10`, `win_rate=0.4`, status `APPROVED`, net `-5996`. | Low | 86 | Include net INR or profit factor in the APPROVED predicate, and document the rule. |
| 7 | `src/uat/uat_runner.py:250` | `int(latency_ms)` truncates toward zero before the `> 2000` SLA test. | A latency above 2000 ms should fail the SLA the log message describes (`src/utils/llm_logger.py:290`). | `latency_ms=2000.9` is stored as 2000 and `sla_pass` stays true. | Low | 93 | Compare the raw value to 2000 before converting to `int`. |

Need to see: None for the rows above. `to_llm_logger_dict` keys match `MonteCarloRecord` (`src/utils/llm_logger.py:131-142` and `src/utils/llm_logger.py:340-343`). `p_ruin` on a completed run is a fraction (`src/uat/monte_carlo.py:228`), and the Area 5 log line multiplies by 100 once (`src/uat/uat_runner.py:308-310`). Active `ruin_threshold_pct` is 0.5, matching `initial_capital * (1 - ruin_threshold_pct)`.

No High issues.

## PACKET C-0208

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/uat/kill_switch.py:47` and `:53-54` | `_ISO_WEEK` is `"%Y-W%W"`. `%W` is the Monday week number and uses week 0 before the first Monday. The class text calls this the ISO week (`src/uat/kill_switch.py:74`). `register_trade` rolls `weekly_loss_inr` when this key changes (`:129-131`). `register_trade_outcome` calls it (`src/runtime/live_engine_hook.py:846`). | The week key should be ISO year and ISO week (`%G-W%V`). | 2021-01-01 is a Friday, so it falls in ISO week 2020-W53. `%W` puts the days before Monday 2021-01-04 in week 0 of 2021. A weekly loss accumulated on the prior ISO days resets on 2021-01-01. Exact `strftime` text was not executed in this session. | High | 90 | Format with `date.today().isocalendar()` as `f"{iso.year}-W{iso.week:02d}"`. |
| 2 | `src/uat/kill_switch.py:203-209` | A corrupt or unreadable state file logs "resetting" and loads `_default_state()`, which is `tripped: False` and zero losses. `_save_state` (`:211-217`) uses `write_text` and swallows `OSError` after the in-memory trip. | A torn halt file should keep the gate closed. A failed save should surface as a failed halt, not as a later open gate. The class text says the file exists so the gate survives restarts (`src/uat/kill_switch.py:65`). | State file contents `"{"`. The next `KillSwitch(...)` is untripped with zero losses. A crash during `write_text` is the same loader path. | High | 93 | On decode or write failure, set `tripped` true with reason `state_unreadable`, and write the state via a temp file plus replace. |
| 3 | `src/uat/uat_runner.py:322-339` and `:376-384` | Area 6 says it uses an in-memory switch, then constructs `KillSwitch` on `logs/ks_uat_test_state.json`, `logs/ks_uat_test2_state.json`, and `logs/ks_uat_test3_state.json`. `__init__` loads that file (`src/uat/kill_switch.py:89`). Scenario A treats a False return from `register_trade` as "did not trip." False is also the already-tripped return (`src/uat/kill_switch.py:115-120`). Every event then records `threshold_inr=1000.0`. | Each scenario should use a fresh file, treat "already tripped" as a trip, and record that scenario's limit (daily 1000, weekly 2000, or the profitable pair). | `logs/ks_uat_test_state.json` is on disk now: `tripped` false, `daily_loss_inr` 1200, `current_day` `2026-10-21`, `current_week` `2026-W42`. `reset` keeps accumulators by contract (`tests/test_uat_runner.py:170-171`). If that file is left `tripped: true`, scenario A flags "daily limit breach did not trip" without applying `-1200`. Scenario B's weekly limit is 2000, and the exported event still says threshold 1000. | Med | 94 | Use `tmp` paths, call `is_tripped()` after the probe, and set `threshold_inr` from the scenario limit. |
| 4 | `src/uat/uat_runner.py:402-404` | A `NO_TRADE` case passes when `is_actionable()` is false. That method is false when confidence is 0 even if `signal` is `BUY` or `SELL`. | A `NO_TRADE` case should pass only when the signal is `NO_TRADE` or another explicit non-trade token. | EC-01 returns `signal="BUY"` and `confidence=0`. `passed` is true and `actual` is `BUY`. | Med | 90 | Require `actual == "NO_TRADE"` for the `NO_TRADE` expectation. |
| 5 | `src/uat/uat_runner.py:493-499` and `:404` | EC-07's comment says the lot sizer must cap `sl_inr` at 25k. The expected signal is `ANY`, and `ANY` passes for every `str` signal. | The case should read the resulting `sl_inr` and pass only when it is within the cap. | Orchestrator returns `BUY` with `sl_inr=1_000_000`. `passed` is true. | Med | 94 | Expected check: `top_result.sl_inr <= 25000` when a trade is emitted. |
| 6 | `src/uat/uat_runner.py:348-358` | The weekly scenario's pass condition is `is_tripped()` only. `register_trade` records `daily` and skips `weekly` when both limits are breached (`src/uat/kill_switch.py:141-146`). | The weekly scenario should require `trip_reason() == "weekly"`. | Four losses that cross the daily limit first still make `is_tripped()` true, and the weekly anomaly stays silent. | Low | 88 | Assert `trip_reason() == "weekly"` and flag any other reason. |

Need to see: Whether a live process calls `register_trade_outcome`. The call is at `src/runtime/live_engine_hook.py:846`. No process was run, so reachability is UNVERIFIED.

High tests (not executed; expected to fail on the current source):

```python
def test_week_key_is_iso(monkeypatch):
    import datetime
    from uat import kill_switch

    class _D(datetime.date):
        @classmethod
        def today(cls):
            return cls(2021, 1, 1)

    monkeypatch.setattr(kill_switch, "date", _D)
    assert kill_switch._this_week() == "2020-W53"


def test_torn_state_file_stays_halted(tmp_path):
    from uat.kill_switch import KillSwitch
    path = tmp_path / "ks.json"
    path.write_text("{", encoding="utf-8")
    ks = KillSwitch(1000.0, 25000.0, path)
    assert ks.is_tripped() is True
```

## PACKET C-0084

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/cognitive/cognitive_bus.py:106-126` | `stop` sets `_running` false and enqueues `None`. `start` sees `_running` false, sets it true, and starts another daemon. The previous thread is not joined. `_consume_loop` (`src/cognitive/cognitive_bus.py:184-188`) exits only the thread that reads `None`. | A restart should stop the old consumer, drop any leftover sentinel, and then start one thread. | Call `stop()` while the consumer is inside `_process`, then `start()` before that call returns. Two threads then run `_process`. Interleaved `json.dumps` appends can tear a line in `logs/cognitive_telemetry.jsonl`. | Med | 78 | `join` the old thread after the sentinel, and have `start` refuse to run until that join finishes. |
| 2 | `src/cognitive/cognitive_bus.py:123-126` | If the queue is full, the stop sentinel is discarded. The consumer still exits once it next evaluates `while self._running`, because `get` uses a 1.0s timeout (`src/cognitive/cognitive_bus.py:186`). Items still in the queue are left there. | `stop` should either drain the queue or count the abandoned snapshots. | Fill all 500 slots, call `stop()`, call `emit` one more time. The new snapshot is dropped, the sentinel is dropped, and the 500 queued snapshots are never processed. | Low | 86 | After `_running = False`, drain with `get_nowait` until empty, then enqueue the sentinel. |
| 3 | `src/cognitive/cognitive_bus.py:139-141` | `emit` increments `_total_emitted` and enqueues with no read of `_running`. | After `stop`, an emit should count as dropped and leave the queue alone. | `stop()` then `emit(snapshot)` on an empty queue. The snapshot sits until process exit and `dropped_events` stays 0. | Low | 85 | If `not self._running`, increment `_dropped_events` and return. |

`EngineRunner.__init__` passes the parent config into `CognitiveBus` (`src/core/engine_runner.py:541`), and `__init__` reads `cognitive_layer` from that dict (`src/cognitive/cognitive_bus.py:80-85`). That pairing matches.

Need to see: None.

No High issues.

## PACKET C-0085

F-012 is already recorded. This packet does not restate it.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/events/event_fabric.py:153` and `src/cognitive/cognitive_bus.py:358` | `make_event_envelope` stamps `time.strftime("%Y-%m-%dT%H:%M:%SZ")`. The fallback record in `_process` uses the same call. `time.strftime` formats local wall time. The suffix is `Z`. | Both stamps should be UTC, from `datetime.now(timezone.utc)`. | A host at UTC+5:30 at 18:00 local writes `18:00:00Z`. A candle timestamp in real UTC sorts 5.5 hours away from that row. The `strftime` result was not executed here. | Med | 97 | Replace both sites with `datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")`. |
| 2 | `src/cognitive/cognitive_bus.py:204-207` and `:282-283` | After `_MAX_ENGINE_INIT_FAILURES` (3), `_ensure_engines` returns false and `_process` returns. Nothing increments `_dropped_events`. `health` (`src/cognitive/cognitive_bus.py:171-177`) still reports `drop_rate` 0 and `backpressure` false. | A dead init should be visible on `health` and should count every snapshot discarded afterward. | Three failing inits, then 100 `emit` calls. `health()["dropped_events"]` is 0 and `backpressure` is false while no telemetry is written. | Med | 90 | Add `engine_disabled` and `discarded_events` to `health`, and increment the discard counter on the early return. |
| 3 | `src/replay/replay_memory_engine.py:301-305` | `_load` logs a failure and sets `_loaded = True` with empty records, so later `query` calls do not retry the load. The zone-file reload path is separate. | A failed first load should stay retryable, or `query` should return an explicit load-failed reason on every later call. | `opportunities_dir` is missing on the first snapshot and is created before the second. The second `query` still uses the empty cache. | Low | 86 | Leave `_loaded` false on failure, with a bounded retry. |

`feature_vals = list(snap.features.values())[:35]` matches `SCHEMA_V2_FEATURE_DIM = 35` (`src/features/feature_schema.py:163`). Backtest builds that dict from `CANONICAL_FEATURES` first (`src/runtime/backtest_v2.py:4022-4025`), and later keys sit after the slice. `RegistryWatcher.needs_reload` latches the new mtime itself (`src/utils/registry_refresh.py:60-62`), so the reload branch in `query` does not need another `mark_loaded`.

Need to see:
- Zone-registry centroid length versus that 35-value prefix. Not opened. UNVERIFIED.
- Whether `opportunities` JSONL feature keys are in `CANONICAL_FEATURES` order. Not compared. UNVERIFIED.

No High issues.

STATUS: DONE

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: Semantic review of flow packet batch C_batch31 (T-grok-034)
Decision/Output: Printed reviews for C-0205, C-0206, C-0207, C-0208, C-0084, and C-0085. Two High findings, both in C-0208: weekly key uses %W under an ISO name, and a torn KillSwitch file loads as an open gate. Outbox file not written; this turn forbade edits. No shell or pytest.
Belief Update / ROI / Goal:
  Goal: keep UAT and kill-switch claims aligned with the code that would gate a book.
  Belief: Area 6 and KillSwitch persistence can certify a halt that the next process will not enforce; the cognitive bus timestamps are local time labeled Z.
  Knowledge ROI: high for the halt path, low for style.
  Action: leave fixes for an authorized implementation turn.
Open Questions: live-loop reachability of register_trade_outcome; centroid width versus the 35-slice.
Next Step: user decides whether to apply the two High fixes.
---

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
