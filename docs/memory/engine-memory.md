# Engine Memory (navigation)

> 2026-10-27 consensus boundary: live/replay use `OrchestratorResult.to_fusion_context()`
> for actionable score and consensus direction. `FusionEngine.compute` resolves explicit
> weights, then matched regime, then scalars; base consensus 0.0 does not disable regime
> overrides. `weight_audit` explains pre-convergence arithmetic; `final_score_path` marks
> compute versus optional evaluate replacement. Missing consensus keeps a zero score and
> its denominator weight. See [design and attribution limits](../implementation_plan/strategy-feature-model-design-2026-10-27.md).

> **Last generation:** 2026-08-07  
> **Code-first:** `src/engines/**` + `src/core/engine_runner.py` + `src/config_layer/crt_engine_v2.py` on conflict.

## Purpose

Index independent scoring engines and their orchestration into fused scores for the decision spine.

## Responsibilities

- Hard adapter pre-gate (`TrapValidatorEngine`).  
- Produce per-engine scores: CRT, Gaussian, Zone Gate, RR (mandatory set).  
- Optional channels: ML Gaussian, LLM engine, TradeNet meta, BitNet zone (often inert when disabled).  
- Orchestrate completeness + fusion handoff via `EngineRunner`.  
- CRT **state machine** lives primarily in `config_layer/crt_engine_v2.py` (not only `engines/crt_engine.py` score wrapper).

## Runtime role

**Inference / scoring** on each bar (or setup evaluation). Upstream of DecisionEngine; downstream of features.

## Entry points

| Entry | Symbol / path |
|---|---|
| Orchestrator | `src/core/engine_runner.py` · `EngineRunner.run`, `EXPECTED_ENGINES` |
| CRT score wrapper | `src/engines/crt_engine.py` |
| CRT state machine | `src/config_layer/crt_engine_v2.py` (`process_candle`: resets, trade management, confirmation) |
| CRT structural dispatch | `src/config_layer/crt_constructor.py` · `CRTConstructor.step` (RANGE..EXPIRED, 2026-10-16) on the one `SetupContext` (`crt_setup_context.py`, `EngineState.setup`); B3 follows validated `construction_policy` priority through closed handlers |
| CRT composed constructor ledger | `configs/formulas/crt_state_identity.yaml:identity.constructors.composed` (declaration revision 2) + `crt_identity_schema.py` (B6a): closed native/replay routes, state/service ownership, dependency DAG and declaration ID. Composition-only capability claims; four remaining named gaps keep eligibility false after B6d conditional DEX-05 mapping closure. Legacy revision-1 documents and engine/resolver IDs are preserved; no runtime selection or complete run identity is granted. |
| CRT construction policy | `configs/formulas/market_crt_states.yaml:construction_policy` · `crt_construction_schema.py` (closed validator, current schema v1.1; v1.0 remains readable; registered as `CRT_CONSTRUCTION_POLICY`) |
| CRT strict input inspection | `crt_construction_inputs.py` · frozen candle/ATR records, explicit admission issues; `CRTConstructor.inspect_inputs` is read-only and not enforced by legacy `step` (B4a) |
| CRT ATR provenance | `RangeDetector.compute_atr_with_provenance` wraps the unchanged `compute_atr` once; seed/live paths retain the resulting `EngineState.atr_observation` for inspection (B4b) |
| CRT opt-in founding admission | `CRTConstructor(profile="strict_founding_v1")` · rejects invalid declared founding inputs, retains lifecycle checks and `last_step` diagnostics; engine decider only, no runtime eligibility grant (B4c) |
| CRT strict execution handover | `crt_setup_handover.py` · immutable, versioned RETEST snapshot; engine validates locked setup/cache/config and current confirmation inputs before approval; existing trade events retain identity (B4d) |
| CRT pending-confirmation preflight | `inspect_pending_bar` + `validate_handover_lock` before feed/reset/fill services (B4e); invalid raw bars raise without ingestion/close, valid bars with setup drift use the existing construction-rejection path |
| CRT shared resolver entry | `CRTEngine.enable_shared_construction_resolver()` selects `features.crt_construction_resolver.SharedCRTStateResolver` over the same constructor/context (B5a); historical feature-only resolver and mode-C callers are not migrated yet |
| CRT typed replay admission | `CRTEngine.inspect_recorded_founding` → `crt_replay_admission.py` validates an explicit strict source packet against the idle mode-C receiver's current config/feed/indices/ATR without mutation (B5e). Source policy identity remains engine-bound; immutable result is inspection evidence, not a replay commit token. Explicit commit and B5g runner selection are indexed below. |
| CRT explicit typed replay commit | `CRTEngine.commit_recorded_founding` repeats admission and stages canonical RETEST/cache preparation before installing in the same live context and entering existing confirmation (B5f). Pending policy binding is validated and reset-cleared; successful bars cannot replay twice. Runtime memory/events/telemetry roll back on service failure; external observers do not. Runner selection is indexed below. |
| CRT typed run schedule | `CRTEngine.set_typed_founding_map` → `crt_replay_schedule.py` selects detached immutable input. The engine handles due packets once after feed/reset/trade preparation, records busy candidates before early returns, and rejects invalid packets without legacy fallback (B5g). Selection survives reset; native/legacy defaults are unchanged. |
| CRT shared transition rules | `src/config_layer/crt_transition_ops.py` (`OPS` registry) + `retest_geometry` / `expansion_geometry` / `reset_geometry` |
| Gaussian | `src/engines/heuristic_gaussian_engine.py` / `ml_gaussian_engine.py` |
| Zone | `src/engines/zone_gate_engine.py`, `zone_cluster_score.py`, `live_engine.get_zone_gate` |
| RR | `src/engines/rr_engine.py`; optional `config_layer/rr/rr_fusion.py` |
| Trap | `src/engines/trap_validator_engine.py` |
| Fusion | `src/core/fusion_engine.py` |

## Exit points

| Exit | Consumer |
|---|---|
| Score map `{crt, gaussian, zone_gate, rr, …}` | FusionEngine → DecisionEngine |
| REJECT (incomplete/adapter/zone) | Collector / harness (no planner) |
| Telemetry | `logs/engine_telemetry.jsonl`, feature snapshots (fail-open) |
| Model files read | `models/zone_registry.json`, `rr_model*.json`, gaussian registries, etc. |

## Important contracts

1. **`EXPECTED_ENGINES = {crt, gaussian, zone_gate, rr}`** — missing any → hard reject before ACCEPT.  
2. **Fusion weights** from production `fusion_engine` / `engine_runner` — strict config read.  
3. **`rr_fusion.enabled`** often false on active lineage (F-038) — base RREngine path.  
4. **`use_bitnet`** false on active patch → BitNet gate inert (F-004).  
5. **TradeNet** fusion neural slot built but largely unwired (F-005).  
6. Gaussian live channel may be information-inert under default params (F-060) — descriptive, not a license to “fix” without authority.

## Reading order

1. This file.  
2. `src/core/engine_runner.py` (pipeline order + completeness).  
3. Engine modules for the task (one engine at a time).  
4. CRT machine: `crt_engine_v2.py` + `state_identity` / `state_topology`.  
5. Topics: `docs/topics/scoring-engines.md`, `crt-spine.md`, `fusion-decision.md`.  
6. Intent authority: `docs/governance/MODEL_INTENT_AUTHORITY_REGISTER.md`.

## Related documents

| Doc | Role |
|---|---|
| [`../topics/scoring-engines.md`](../topics/scoring-engines.md) | Engines topic |
| [`../topics/crt-spine.md`](../topics/crt-spine.md) | CRT topic |
| [`../topics/fusion-decision.md`](../topics/fusion-decision.md) | Fusion topic |
| [`../architecture/services/decision-spine.md`](../architecture/services/decision-spine.md) | Spine exemplar |
| [`feature-memory.md`](feature-memory.md) | Inputs |
| [`runtime-memory.md`](runtime-memory.md) | Callers |
| `active_models.yaml` | Model registry layers |

## Known coverage

| Scope | Status |
|---|---|
| `src/engines/` (~13 files) | ~100% name visibility in deep map |
| EngineRunner + fusion | Covered in architecture deep map |
| BitNet package | Separate tree `src/bitnet/` — package-level unless task is BitNet |
| Per-finding economic claims | `docs/current-findings.md` — not repeated here |

## Last generation timestamp

2026-08-07


### Strict confirmed-position admission and governance repair (B6c, 2026-10-17)

`crt_setup_handover.inspect_confirmed_position_inputs` reuses the canonical candle
contract and checks finite position inputs, valid side/opening identity and increasing
UTC bar labels before strict-native/typed-replay engine ingestion, reset or exit pricing.
It reads the actual OPEN/TP1 trade and accepts legitimate trailing stops; it never
reapplies the immutable founding lock to a confirmed position. Legacy direct service
calls remain unchanged. Synthetic atomic rejection and LONG/SHORT partial/final exit
coverage lives in `tests/test_crt_position_admission.py`.

Bridge schema 1.0.0 is registered. Schema declaration tests use isolated fresh imports,
preventing runtime exception-class contamination. Census/adjudication regeneration
includes one independently reviewed canonical body-ratio call moved to the constructor;
historical decisions remain preserved. Full production certification and migration
remain open; see the B6c completion audit for executed gates and shared-tree ownership.

## Canonical EMA consumption (2026-10-21)

CRT soft confirmation consumes each bar's FM-043/FM-044 values through BarFeatureFrame. FeaturePipeline owns calculation and periods (active 9/21); EngineState only copies the current values and clears them when unavailable. Missing/invalid measurements reject confirmation. CRTConfig.ema_fast/ema_slow are retained compatibility fields with no runtime EMA calculation. ATR ownership remains separate.
