# Runtime Memory (navigation)

> 2026-11-04 strategy alignment: `BacktestRunner.run` drains `iter_steps`; the
> supported live factory uses `BacktestOrderSession` to resume the same strategy
> and account walk from closed-prefix features, then passes admitted orders and
> closes to the paper `OrderManager`. Independent hook submission is refused.
> [Boundary map](../architecture/entry-exit-map.md); [scope](../topics/live-execution.md).

> 2026-11-02 FM residual fixes: forced gap/end-of-feed closes pass a remaining-quantity
> price to the journal, which retains the filled TP1 leg and its carry date. Enabled
> BitNet requires artifact semantic compatibility; legacy approval scores fresh inputs.
> [Scope and contracts](../implementation_plan/fm-residual-fixes-2026-11-02.md).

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
| Shared construction observation | Same emitter, optional schema 3 with explicit `comparison_mode`; post-decision engine read consumes `SharedCRTStateResolver.observe`, never a second `resolve`; schema-2 rows remain unchanged (B5b) |
| Shared chart evidence | `src/charts/shared_construction_overlay.py` reads the explicit schema-3 `run_manifest.artifacts.construction_trace` pointer; `chart_api` returns separate states/statuses/handover IDs with causal downsampling. No founding-cache conversion or frontend ribbon (B5c). |
| Recorded typed foundings | `src/charts/recorded_foundings.py` reads existing events through run/corpus SSOT bindings; packet decoder checks integrity, BEGIN_SOFT_CONF defines the edge and later trade copies must match. Chart buckets retain all founding IDs, and legacy missing packets are explicit. Execution/mode-C admission remains separate (B5d). |
| Explicit typed replay source | `BacktestRunner.use_recorded_foundings` → `runtime/crt_replay_source.py` binds a source run/policy and stable artifact hashes to this admitted corpus, then selects the immutable engine schedule (B5g). UTC representation is explicit before driver seeding; ordinary runners still load legacy CSV. Source pointers/fingerprints are audit metadata, not an EFAP status upgrade. |
| Typed replay full-run coverage | `tests/test_crt_replay_runner.py` drives 28 synthetic UTC bars through the real corpus loader, runner constructor, driver initialization, typed commits, journal and report writer (B5h). Covers two episodes/normal exits, a rejected cache followed by a valid episode, and invalid source policy before walking. Synthetic features and controlled source/risk fixtures; no market-quality, feature-pipeline or production-risk claim. |
| Bar-structure snapshot | `src/runtime/bar_structure_snapshot.py` · `BarStructureSnapshot` |

## Exit points

Paper lifecycle handoff (2026-10-20): `LiveRailOrchestrator.settle_paper_trade` accepts
an identified externally priced `PaperSettlement`, confirms the paper close through
`OrderManager.close`, books the supplied INR outcome in `UltronLiveAdapter` and emits
`TRADE_CLOSED`. `paper_report` includes pending audit retries and remaining exposure.
Dry-run paper only; idempotency is in-process, not restart recovery. Controlled-signal
integration is covered by `tests/runtime/test_paper_happy_flow.py`; no real-market acceptance,
economic certification or F-010 closure. See `docs/topics/live-execution.md` for limits.

| Exit | Artifact |
|---|---|
| Backtest reports | `results/.../{instrument}_trades.csv`, `_summary.json`, `_events.jsonl` |
| Live | MT5 / Telegram / journals (when bridges invoked) |
| Baseline manifests | under `results/baseline/` (via baseline_capture) |
| Logs | fusion/collector/trade streams depending on path |
| Construction trace JSONL | `crt_construction_trace.output_dir` (v4 research config); v2 envelope shape in `docs/reference/schemas.md` §9.17 |
| Bar-structure snapshot JSONL | `bar_structure_snapshot.output_dir` (v3+ research configs) |

## Opt-in H4 typed research route (2026-10-19)

Explicit shared-native and recorded typed replay now accept M15 or actual H4 data.
The selected route checks corpus/instrument/timeframe/UTC provenance; H4 cadence is measured.
CandleLoader and BacktestRunner pass the declared timeframe to the corpus authority, whose
cache separates instrument/timeframe views. Manifests and observation envelopes use that
declared timeframe. Immutable packet/config/ATR/feed admission, full admitted feed count,
source hashes and artifact seals remain required; empty or legacy-only sources fail closed.
Ordinary route selection and production configuration are unchanged.

The bounded [BTCUSDT H4 study](../research/mode_c_btcusdt_h4_study.md) records one genuine
strict founding and zero trades: inverted_sl_long prevented target calculation.
Code fingerprints use explicit marshal v2 to avoid reference-sharing drift; source JSON
artifacts use the existing file-hash authority, never OHLCV clock admission.

## Important contracts

L8 ledger-entry trace evidence is emitted only after `TradeJournal.on_trade_opened`
has produced the matching admitted `TradeRecord`. A zero-size or minimum-net refusal
must not emit an L8 PASS. A same-bar journal refusal is handed back to the engine's
guarded `reject_unbooked_trade`: record `TRADE_ADMISSION_REJECTED`, discard the unrealised
intent and reset through the existing state-machine authority, without a fill or PnL.
The user's EQV-01 choice (2026-10-31) applies the same guarded cancellation to actual
EngineRunner fusion vetoes, including fail-closed errors. A configured bypass remains
a pass; drift and phase-5 policies are unchanged by this fusion-only change.
Integration coverage: `tests/runtime/test_backtest_admission_trace.py`, `tests/runtime/test_journal_refusal_lifecycle.py`, `tests/core/test_fusion_veto_lifecycle.py`; runner timeframe propagation
and unknown-timeframe refusal: `tests/flow_review/test_fr_055.py`.

1. **No lookahead** in stream consumers — generator + integrity conjunction.  
2. **L3** `dataset_integrity` is **not** universal (F-039): many research paths are L1/L2 only.  
3. **`backtest.engine_gate_enabled`** controls whether EngineRunner fusion gate runs in backtest.  
4. Live capital path: EngineRunner → ExecutionPlanner → **UltronRiskGate** (not RegimeGovernor).  
5. Config: `backtest` section + ACTIVE production version; programmatic `BacktestRunner` without CRTConfig can hit ConfigBuilder split-brain (F-057 — see findings).
6. **`crt_construction_trace` is OBSERVATION ONLY** (CH-resolver-engine-envelope). Section absent on ACTIVE_VERSION `v2_htfcrt_2026_08`; present and default-off on non-active `v4_dual_construction_2026_09`. Emit runs AFTER `process_candle`. Schema v2.0.0 joins engine `S_t` (state + this-bar `transition_log` slice + `get_live_metrics()`) beside resolver `F_t | S_t` (`resolve_metadata()` — no rival state label). Injection stays `"none"` (F-069). Decision-neutrality of the v2 envelope: 3-arm A/B/C at `logs/dual_construction_v2/XAUUSD_dual_construction_run_summary.json`. Grants no G001.
7. **Engine-state path = `runtime/crt_bar_driver.CRTBarDriver`** (2026-10-15). HTF reset clock, ParentCRT push, warmup/init, [G4] gap reset, spread and `process_candle` live there; `BacktestRunner.run` keeps its journal/observation code around the driver calls (`HTFBuilder`/`GapDetector` re-exported from `backtest_v2`). After a same-bar journal refusal or actual fusion veto, the runner calls the engine-owned `reject_unbooked_trade` handover rather than assigning engine state itself (2026-10-31). The live rail's optional shadow engine (`CRTShadowEngine`, `execution_planner.live_sl_anchor=crt_engine_stop`) uses the same driver.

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


### CRT per-run package binding (B6b, 2026-10-17)

Explicit typed replay and `BacktestRunner.use_shared_construction()` bind through
`runtime.crt_run_binding.CRTRunBinding` and the canonical `governance.run_identity`
authority. Optional CRT binding 1.0 preserves legacy six-field records, inherits EFAP
status, pins actual route/configuration/features/capabilities/code/source and checks
the complete ordered admitted feed before each driver advance. Persistent start/end
drift fails before successful report writes. No production selection or eligibility
is granted. Scope/limits: `docs/architecture/run-identity-governance.md` selected CRT section.


### Shared chart artifact consumer (B6h, 2026-10-18)

Selected runner outputs now carry a separately versioned artifact envelope.
Canonical run_identity owns sealing/checking and exact checked bytes; selected
manifest publication fails closed. Shared chart validates package/content and
trace config/profile, exposes identity_evidence through chart_api, and retains
explicit legacy evidence. UNVERIFIED bound identities cannot join or render a
certified track. No default route switch or production approval; founding/live
consumers and global closure remain separate. See run-identity-governance.md and
tests/charts/test_crt_artifact_binding.py for the bounded contract.

## Confirmation-close research entry (2026-10-19)

The opt-in canonical selector `approval_bar_close` shares confirmation scheduling with
`approval_bar_legacy`, but passes the completed approval candle's close explicitly to
`ExecutionEngine.build_trade`. The zone filter uses the same quote. Stops/targets
still use the existing canonical authorities and current approval ATR; cached RETEST
geometry is not rewritten. No live position exists before approval. Exit checks begin
on subsequent candles, with event timestamps retaining candle-label semantics.

The identity declaration registers a closed additive `composed.entry_variants` record.
`composed_entry_variant` derives the confirmation-close composition identity from the
same service bindings with explicit changed route selectors. The legacy constructor ID
is unchanged; neither composition gains production eligibility. Run bindings pin setup.py
as the selector authority. Typed source and recipient must independently select the same
mode; old packets cannot be relabeled. Resting-order replay remains unsupported.

Research diagnostic:
[confirmation-close H4 report](../../results/research/h4_confirmation_close_20261019/mode_c_trace.html).
With the user-selected stop guard enabled, this window has no source foundings and
replay is refused. Accepted timing is verified on bounded LONG/SHORT engine and M15/H4
typed replay fixtures. This does not establish market performance or full walk parity.

## Confirmed-position exit alignment (2026-10-19)

`CRTEngine.advance_position(candle)` is the single position decision step used by
runtime and the opt-in `multi_tp_walk(..., crt_policy=CRTExitPolicy(...))` branch.
The runtime still owns event/reset dispatch; the existing `_resolve_exit` and
`TradeJournal` own gross ledger pricing, normalization and path statistics.
The CPU copy advances no original engine/setup/feed and reads only later candles.

`CRTExitPolicy` is in `src/execution/primitives/crt_exit_walk.py`. It requires an explicit
engine template, entry candle/ATR, recorded displacement origin when the rule is
enabled, ledger partial settings, and an actual-feed-end declaration. The result
is `CRTExitWalkResult` (status, optional OracleOutcome, step trace, control snapshot,
ledger initial SL, null cost/net fields), distinct from the default barrier result.
A limit yields OPEN_AT_LIMIT; a declared feed end within that limit yields the
existing BACKTEST_END close. TTL remains the engine's index-age rule and may defer
on TP1. Existing journal SL-floor normalization is preserved and disclosed.

`walk_opened` accepts an explicit `crt_engine`, `partial_tp_enabled` and
`end_of_feed` for this mode. It requires a recorded locked founding, matching
execution config/selectors and recorded entry ATR; it retains original corpus-index
mapping. Compare the returned outcomes against the sealed ledger before claiming
historical parity. The default adapter/report is still barrier-only.

Confirmation-close/legacy-confirmed entries have no live unconfirmed phase.
The native resting-order route still has such services, and this policy refuses it.
[Exit alignment report](../../results/research/crt_exit_alignment_20261019_v2/report.html)
contains bounded conformance and before/after byte-parity evidence. It is not an
accepted-market-trade sample or a GPU/economic certification.

Array parity for that frozen contract is `src/research/gpu/exit_parity.py`
(2026-10-19). It batches the position step on torch float64, CUDA when torch
reports it and CPU otherwise, with the same step on numpy and an optional cupy
import. Ledger prices and the journal stop floor stay in Python. The parity test
reads the 30-vector fixture and does not rewrite it. A CPU-torch run on this
workspace matched every vector with maximum absolute difference 0.
`economic_claims_allowed` stays false. The design picture is
`HtmlArtifacts/gpu_exit_parity_design.html`. CUDA execution of these vectors
is still unmeasured.

## Required combined-route configuration (2026-10-20)

`setup.construction_route` is now a required production setting. The active profile selects `shared_native`; production factories and the shared driver install the strict constructor/resolver automatically. Missing/invalid settings, conflicting replay selection and runtime binding loss fail closed. Historical profiles explicitly retain `legacy`. Source authority: `config_layer.setup.validate_construction_route`, `CRTEngine.configure_construction_route`, `CRTBarDriver.build_engine`, `BacktestRunner`; tests: `tests/config_layer/test_crt_route_constraint.py` and the configured full-run case in `tests/test_crt_replay_runner.py`. Route validation is separate from profitable/live execution certification.
