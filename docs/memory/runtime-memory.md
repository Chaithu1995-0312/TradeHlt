# Runtime Memory (navigation)

> **Last generation:** 2026-09-05  
> **Code-first:** `src/runtime/**` is authoritative on conflict.

## Purpose

Index historical replay and live hook harnesses that exercise (or wrap) the decision spine over candles.

## Responsibilities

- Stream M15 OHLCV with integrity (L1/L2 always; L3 preflight on backtest paths).  
- Build features and drive CRT / optional EngineRunner gate.  
- Simulate capital, slippage, spread; emit trades/metrics/reports.  
- Live path: candle → spine → planner → Ultron → bridges (when called).  
- Capture baselines / unified replay for determinism work.  
- Optionally emit observation-only per-bar traces (`BarStructureSnapshot`, `CRTConstructionTrace`) after `process_candle` returns. Default-off. Not on the decision path.

## Runtime role

**Execution harness** for backtest (primary exercised path) and live (code present; production loop often uncalled — see entry-exit map / F-010/F-013).

## Entry points

| Entry | Symbol / path |
|---|---|
| Backtest CLI / runner | `src/runtime/backtest_v2.py` · `main`, `BacktestRunner`, `MultiInstrumentRunner`, `CandleLoader` |
| Live hook | `src/runtime/live_engine_hook.py` · `HookedLiveEngine.process` |
| Baseline | `src/runtime/baseline_capture.py` |
| Replay harness | `src/runtime/unified_replay_harness.py` |
| Control-plane cmd | `backtest.v2` in `src/control_plane/registry.py` |
| Agent tool | `backtest.run_v2`, `live_hook.dry_run` (pipeline mode) |
| CRT construction trace | `src/runtime/crt_construction_trace.py` · `ConstructionTraceEmitter` (schema v2.0.0; `CRTStateResolver.resolve_metadata()` is the resolver half) |
| Bar-structure snapshot | `src/runtime/bar_structure_snapshot.py` · `BarStructureSnapshot` |

## Exit points

| Exit | Artifact |
|---|---|
| Backtest reports | `results/.../{instrument}_trades.csv`, `_summary.json`, `_events.jsonl` |
| Live | MT5 / Telegram / journals (when bridges invoked) |
| Baseline manifests | under `results/baseline/` (via baseline_capture) |
| Logs | fusion/collector/trade streams depending on path |
| Construction trace JSONL | `crt_construction_trace.output_dir` (v4 research config); v2 envelope shape in `docs/reference/schemas.md` §9.17 |
| Bar-structure snapshot JSONL | `bar_structure_snapshot.output_dir` (v3+ research configs) |

## Important contracts

1. **No lookahead** in stream consumers — generator + integrity conjunction.  
2. **L3** `dataset_integrity` is **not** universal (F-039): many research paths are L1/L2 only.  
3. **`backtest.engine_gate_enabled`** controls whether EngineRunner fusion gate runs in backtest.  
4. Live capital path: EngineRunner → ExecutionPlanner → **UltronRiskGate** (not RegimeGovernor).  
5. Config: `backtest` section + ACTIVE production version; programmatic `BacktestRunner` without CRTConfig can hit ConfigBuilder split-brain (F-057 — see findings).
6. **`crt_construction_trace` is OBSERVATION ONLY** (CH-resolver-engine-envelope). Section absent on ACTIVE_VERSION `v2_htfcrt_2026_08`; present and default-off on non-active `v4_dual_construction_2026_09`. Emit runs AFTER `process_candle`. Schema v2.0.0 joins engine `S_t` (state + this-bar `transition_log` slice + `get_live_metrics()`) beside resolver `F_t | S_t` (`resolve_metadata()` — no rival state label). Injection stays `"none"` (F-069). Decision-neutrality of the v2 envelope: 3-arm A/B/C at `logs/dual_construction_v2/XAUUSD_dual_construction_run_summary.json`. Grants no G001.

## Reading order

1. This file.  
2. `docs/architecture/signal-flow.md` §1 (spine steps).  
3. `src/runtime/backtest_v2.py` — `CandleLoader`, `BacktestRunner.run`.  
4. If live: `live_engine_hook.py` + `docs/topics/live-execution.md`.  
5. Gate/engine path: [`engine-memory.md`](engine-memory.md) + `src/core/engine_runner.py`.

## Related documents

| Doc | Role |
|---|---|
| [`../architecture/signal-flow.md`](../architecture/signal-flow.md) | Candle→order |
| [`../architecture/entry-exit-map.md`](../architecture/entry-exit-map.md) | Live NO-CALLER note |
| [`../topics/live-execution.md`](../topics/live-execution.md) | Live topic |
| [`engine-memory.md`](engine-memory.md) | Scoring engines |
| [`feature-memory.md`](feature-memory.md) | Feature build |
| [`architecture-memory.md`](architecture-memory.md) | Layers |

## Known coverage

| Scope | Status |
|---|---|
| `src/runtime/` (~10 files) | High name visibility in deep map |
| Full backtest internals | Code authority — large module |
| Live production loop | Documented as largely uncalled |
| All scripts wrapping backtest | Not listed here — `cli-matrix` / script registry |

## Last generation timestamp

2026-09-05

## Reviewed lifecycle replay (2026-10-13)
BacktestRunner can drive setup.entry_semantics=reviewed_next_quote with an explicit setup.reviewed_execution profile. It preserves existing setup/scoring/downstream admission, queues ORDER_READY and fills before pushing the next candle into HTF/parent consumers. The policy checks validity/expiry before retest, then rechecks prior closed context and next-quote geometry/economics. Engine exit and journal share the filled stop. Component cost authority is core.execution_costs; research.costs reexports it unchanged. The active config remains legacy. Evidence/configuration: [reviewed lifecycle replay](../analysis/reviewed-lifecycle-replay-2026-10-13.md).


## Frozen SBR research adapter (2026-10-13)
research.short_break_retest.ShortBreakRetest provides separate opening-quote and closed-candle events for SEM-040/DEX-10. research.short_break_retest_development is a corpus/date-pinned development CLI, not the native CRT BacktestRunner and not a forward measurement seal. It reuses canonical data admission, parent aggregation, simple ATR14, sizing, component costs, generic carry and INR cashflow. Exact frozen rules, bindings, zero-fill development evidence and pending E-MT gates: docs/analysis/short-break-retest-development-2026-10-13.md.
