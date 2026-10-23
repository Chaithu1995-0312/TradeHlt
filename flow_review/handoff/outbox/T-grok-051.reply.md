I'll read the handoff and follow it exactly, without editing any file.The handoff is a read-only semantic review of every packet in `A_batch8.md`. I'll open that file and review each packet in order.The packet file continues past the first thousand lines. I'll read the rest before reviewing.Several spots look like real logic bugs, but a few depend on code the packet only stubs. I'll check those in the repo before I report them.## PACKET A-0274

no findings

Need to see: none. `UltronRiskEngine.set_spread` (`src/config_layer/crt_engine_v2.py:2180`) turns the half-spread bid/ask back into the same fraction. `FeatureMonitor._compute_stats` (`src/features/feature_monitor.py:141`) replaces a zero standard deviation with 1.0. The pasted `detect_drift_severity` body (`.get(..., 0.0)` and `range(3)`) is not the function on disk; disk uses `_values()` and returns `"none"` when a monitored key is missing (`src/features/feature_monitor.py:91-95`, `215-229`).

No High issues.

## PACKET A-0275#1/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_engine_v2.py:3891-3899` | When baseline trace is enabled, any exception from `reset_bar` / `snapshot_engine_state` is swallowed and the bar continues. `trace_hooks` stays unset and nothing is logged. | A trace that is enabled either records the bar or leaves a visible failure. Trading may continue; the failure must not disappear. | `baseline_trace.enabled` is true and `snapshot_engine_state` raises. The bar still returns a normal action and the trace row for that bar is missing. | Low | 86 | Log the exception and append it to `hooks.exceptions` before continuing. Leave `trace_hooks` unset only after that record exists. |
| 2 | `src/config_layer/crt_engine_v2.py:4049` and `:4082` | Every shadow soft-confirmation writes `shadow_displacement_br = 0.0`. The displacement candle is already cleared. `on_candidate_accepted` stores that 0.0 on the lifecycle row (`:756`, `:783`). | The stored value is the pending displacement candle's body ratio, or an explicit "not available" when that candle is gone. | A shadow candidate whose displacement candle had `body_ratio` 0.62 is accepted. The lifecycle field is 0.0, the same value as a doji and the same placeholder used before acceptance (`:713`). | Low | 90 | Capture body ratio when the displacement candle is still in hand, and store `None` when it was not captured. |

Need to see: none. `evaluate_setup_reset` returns no reset while a trade is `OPEN` or `TP1` (`src/config_layer/crt_transition_ops.py:135-136`), so the reset-path `STOPPED` write does not run against a live trade.

No High issues.

## PACKET A-0275#2/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/crt_engine_v2.py:4221-4222` and `:4317-4319` | `SHADOW_ADVISORY_BLOCK` returns with no `action["reason"]` and no `action["state_after"]`. `CONFIRMATION_FAILED` sets `action["reason"]` only when the resting order was flattened. The session-reject branch sets both fields before it returns (`:4199-4201`). | Every terminal soft-confirmation result carries `reason` and `state_after`, matching the session-reject branch. | `shadow_advisory_only` is true, the candidate is not a resting order, and soft confirmation approves. The returned action is `SHADOW_ADVISORY_BLOCK` with neither `reason` nor `state_after`. A legacy confirmation timeout returns `CONFIRMATION_FAILED` with no `reason`. | Low | 84 | Set `reason` and `state_after` on both returns, using the same strings already passed to `reset_to_range`. |

Need to see: none.

No High issues.

## PACKET A-0276

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/crt_bar_driver.py:445` | An instrument missing from `MultiInstrumentRunner.INSTRUMENT_PIP` is built with `_BTT["default_pip_size"]`. The map contains EURUSD, GBPUSD, USDJPY, AUDUSD, NZDUSD, USDCHF, BTCUSDT, ETHUSDT, XAUUSD, US30, NAS100, SP500 (`src/runtime/backtest_v2.py:4948-4953`). | An unknown instrument fails fast. A pip size is a behavioural quantity and has no silent default. | `CRTShadowEngine.from_prod_config("SOLUSDT")` constructs a `BacktestConfig` with the default pip instead of raising. | Low | 80 | Raise `ValueError` when `instrument` is not in `INSTRUMENT_PIP`. |

Need to see: none. `CRTEngine.__init__` still reads `parent_crt` through `get_prod_section`, which uses `PROD_VERSION` (`src/config_layer/production_config.py:83`, `:515`). That is the active-version read this factory already uses for `CRTConfig`.

No High issues.

## PACKET A-0277

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/crt_baseline_trace.py:424-432` | `run()` returns `"UNKNOWN"` when git fails. `"UNKNOWN"` is truthy, so `dirty_worktree_status` becomes `"DIRTY"`. `dirty_worktree_detail_lines` is forced to 0 for that same sentinel. | A failed git probe is recorded as unknown. A dirty tree is recorded only when `git status --porcelain` returns output. | `git_meta(Path("/not/a/repo"))` with git missing or the path not a repository. Result: `repository_commit="UNKNOWN"`, `dirty_worktree_status="DIRTY"`, `dirty_worktree_detail_lines=0`. | Med | 90 | If either probe returns `"UNKNOWN"`, set status to `"UNKNOWN"` and leave the line count unset. Set `"DIRTY"` only when porcelain output is non-empty. |

Need to see: none. `build_bar_record` on disk compares `feature_count` to `len(CANONICAL_FEATURES)` (`src/runtime/crt_baseline_trace.py:307`). The pasted `== 38` check is not the function on disk. Spec for this module is UNKNOWN; `guards_complete: True` is labeled in code as "all observed points were recorded."

No High issues.

## PACKET A-0278

no findings

Need to see: none. `get_prod_section` raises `RuntimeError` when the section is absent (`src/config_layer/production_config.py:520-525`), and `from_prod_config` turns that into `None`, which matches its docstring. Present sections still go through `_require`.

No High issues.

## PACKET A-0279

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/runtime/layer_trace.py:162` | `mint_run_id` formats UTC time as `%Y%m%d_%H%M%S`. Two runs of the same instrument started in the same second receive the same id. | One run has one id that does not collide with another run. | Two XAUUSD backtests whose `datetime.now(timezone.utc)` is `2026-10-24 12:00:00` both get `lt_20261024_120000_XAUUSD`. | Low | 84 | Include microseconds, or append a counter / random suffix when the id is already used. |
| 2 | `src/runtime/backtest_v2.py:2892` via `_bar_structure_config_hash` at `:2856-2858` | A failed config-hash read returns `""`, and the layer-trace identity stores that empty string. The code-sha probe in the same builder stores `"UNKNOWN"` on failure (`:2940-2942`). | A hash that was not computed is `"UNKNOWN"`, same as the code sha. | `get_full_config_dict()` raises. The emitter still starts and stamps `config_hash=""`. | Low | 82 | Return `"UNKNOWN"` from `_bar_structure_config_hash` on failure. |

Need to see: none. Disk passes `timeframe=self.cfg.timeframe` (`:2890`, `:3052`). The pasted `"M15"` literal is not the caller on disk. `corpus` is loaded in `BacktestRunner.__init__` before `run()` builds this emitter, so `_layer_trace_corpus_rows` returns `-1` only when the file or corpus is actually absent.

No High issues.

STATUS: DONE
checked: 2026-10-24
