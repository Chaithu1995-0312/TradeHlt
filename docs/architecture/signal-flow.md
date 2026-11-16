# SIGNAL_FLOW.md — Candle → Order, end to end

**Strategy alignment (2026-11-04):** the supported `LiveRailOrchestrator.from_config`
path now runs `LiveRailFeeder` → `BacktestOrderSession` →
`BacktestRunner.iter_steps` → `OrderManager`. Offline `BacktestRunner.run` drains
the same walk. Construction, entry/SL/TP, post-construction gates, account admission,
sizing and exit dispatch therefore have one implementation. The former
HookedLiveEngine planner path remains diagnostic; submitting from its `process`
method is refused. The live factory still refuses funded venues. See the
[boundary map](entry-exit-map.md) for ownership, acknowledgement and evidence limits.

> **Read this when you need to know:** what happens to an M15 candle from the
> moment it is ingested until it becomes (or fails to become) an order, and which
> async subsystem owns each input the per-candle path consumes.

This doc is a *map*, not a spec. It does not redefine APIs, schemas, or config
keys — it links to the docs that already do.

**Operator entry safety (2026-11-01):** `uat.safety_state` owns the shared,
versioned operator and automatic-loss latches. `OrderManager.submit` and
`MT5Bridge.send_order` serialize their final entry send with this authority;
missing/invalid safety state blocks those entry boundaries. Protective closes
do not use the entry guard. Risk and UAT loss gates merge their own latch rather
than overwrite other reasons. The dashboard reports durability separately from
worker acknowledgements. Forward research-paper sessions use the same entry
guard and the canonical account journal, with isolated registered strategies;
they do not route through a funded venue or claim full Fusion-stack execution.
See [dashboard operations](../../ui_kits/crt_dashboard/README.md).

**Backtest account-refusal handover (2026-10-31):** engine `TRADE_OPENED` is a
candidate entry until `TradeJournal.on_trade_opened` admits its position. If that
call records a refusal and produces no row, the runner invokes the engine-owned
`reject_unbooked_trade` for that same-bar intent. The engine records
`TRADE_ADMISSION_REJECTED`, releases the active slot and resets to RANGE without
an exit fill or PnL. L8 PASS requires an admitted matching row. The user's EQV-01
decision also sends actual EngineRunner fusion vetoes through this same guarded
cancellation, freeing the engine before the next bar. Admitted positions and the
existing explicit bypass remain unchanged; see the [event contract](event-taxonomy.md).

---

## 0. Reading order

1. [`CLAUDE.md`](../CLAUDE.md) — operating manual + response ritual.
2. **This file** — the per-candle linear walk and the async feeders.
3. [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) §3 — deeper structural context for the
   subsections referenced here.
4. Module-specific reference: [`SCHEMAS.md`](SCHEMAS.md), [`CONFIG_REFERENCE.md`](CONFIG_REFERENCE.md),
   [`GOVERNANCE.md`](GOVERNANCE.md), [`AGENT_REFERENCE.md`](AGENT_REFERENCE.md), [`TESTING.md`](TESTING.md).

---

## 1. The CRT Spine (per-candle, synchronous)

**Explicit H4 research route (2026-10-19):** BacktestRunner.use_shared_construction
and use_recorded_foundings admit M15 or actual H4 under the corpus UTC contract.
The former uses SharedCRTStateResolver and the engine-owned strict constructor;
the latter re-admits that source's immutable packets into the same execution services.
Full feed identity, source hashes, ATR/config/candle equality and artifact seals remain
checked. Numeric features drive the decisions; ontology display labels are observations.
The [bounded BTCUSDT study](../research/mode_c_btcusdt_h4_study.md) supplies the actual
state-to-entry/SL trace. This opt-in extension does not change production selection.



The spine below is the **intended full walk**. Each step discloses its module, entry point,
config dependency, emitted object, failure mode (per [`CONVENTIONS.md`](CONVENTIONS.md) §3),
and cross-references.

**Experimental CRT confirmation boundary (B4e, 2026-10-17):** in the backtest-native
`CRTEngine.process_candle`, a pending `strict_founding_v1` setup first checks incoming
OHLC/UTC and its locked handover before ATR, reset or resting-fill services run.
An unusable bar raises without ingestion or pricing an order. An admissible bar
with setup drift uses the existing construction-failure close/reset services after
index assignment, skipping ATR-buffer ingestion for that rejected setup bar.
Valid setups retain reset/fill/approval order. This does not activate the profile
in production or change the rail split; see [CRT spine](../topics/crt-spine.md).

**Optional shared resolver entry (B5a, 2026-10-17):** explicitly calling
`CRTEngine.enable_shared_construction_resolver()` routes only its structural
dispatch through `SharedCRTStateResolver` and the same `CRTConstructor`/setup.
Bar preparation and confirmation/position services stay with the engine. This
does not select the historical feature-only resolver or replace mode-C handover.

**Explicit typed replay commit (B5f, 2026-10-17):** a mode-C receiver can call
`CRTEngine.commit_recorded_founding` at its assigned feed bar. Fresh admission and
staged canonical RETEST/cache preparation precede any live setup change. Commit
retains the one live context, uses the existing reset/transition/confirmation
services and binds subsequent pending-bar checks to the strict source policy.
Historical CSV dispatch remains the default mode-C input. No source/recipient
parity is implied. B5g adds explicit `BacktestRunner.use_recorded_foundings`:
source run/policy/corpus binding and stable artifact hashes select an immutable
engine schedule before walking. Only this selection enables explicit UTC
representation before driver warmup/init. Due packet commits stay inside the
engine's feed/reset/trade order; busy inputs are recorded even on early trade
exits, and invalid input has no CSV fallback. Source audit pointers/fingerprints
do not change canonical run identity status or production eligibility.

> **Rail split (F-103, F-073 — CORRECTED 2026-09-18, closes §6.2 TruthConflict P-FLOW-14):**
> Steps 1–4 run on both rails. Steps 5–7 (ExecutionPlanner → UltronRiskGate → Execution) run
> **only on the live/research rail** (`runtime/live_engine_hook.py`,
> `runtime/live_rail_orchestrator.py`) — an AST import-graph assertion confirms
> `src/runtime/backtest_v2.py` never imports `config_layer.execution_planner` or
> `core.ultron_risk_gate`. The backtest rail terminates at Step 4's `DecisionResult` and
> produces its own SL/TP geometry (`sl_atr_buffer` / `tp1_price` / `tp2_price`) directly,
> **not** an `ExecutionPlan`. Every backtest-geometry finding (F-019…F-097) was measured on
> that backtest-native geometry, not planner geometry. See the rail-boundary note after Step 4.

### Step 1 — DATA INGEST

- **Module:**      `src/runtime/backtest_v2.py` (backtest) / `src/inout/scanner.py` (live)
- **Entry point:** `CandleLoader.stream()` (the CSV reader lives in `backtest_v2.py`, not the
                   data layer) / live feed loop
- **Reads from:**  raw OHLCV M15 CSV in `data/<INSTRUMENT>.csv`, or live tick adapter
- **Emits:**       `Candle` dataclass (see `SCHEMAS.md §2`)
- **Validates:**   two-tier — (a) always-on inline backstop in `stream()`: L1 duplicate-header
                   reject + L2 duplicate/out-of-order timestamp + Phase-1 column / Phase-2 value
                   checks (all raise, no silent skip), delegating per-field helpers to
                   `data_ingestion/ohlcv_schema.py`; (b) optional pre-flight gate
                   `dataset_integrity.validate_dataset()` → `APPROVE/WARN/REJECT`, run by
                   `MultiInstrumentRunner` (a standalone `BacktestRunner` relies on the backstop).
- **Failure mode:** fail-fast on missing/empty CSV, malformed timestamps, lookahead
- **Cross-ref:**   `SCHEMAS.md §2` (`Candle`), `CONFIG_REFERENCE.md` → `backtest`,
                   [`topics/feature-schema.md`](../topics/feature-schema.md) ("Why `stream()` is
                   more than CSV parsing"), `current-findings.md` F-039

**Integrity layers & which paths run them** (no-lookahead is the *conjunction* of all of these,
not any single gate — F-039):

| Layer | What it enforces | Where | Coverage |
|---|---|---|---|
| **L1 schema** | unique headers, six required columns, parseable timestamps | inline in `CandleLoader.stream()` | **every** stream consumer |
| **L2 temporal** | strictly-increasing timestamps (no dup / no out-of-order), per-row value sanity (high≥low, vol≥0, no NaN) | inline in `CandleLoader.stream()` | **every** stream consumer |
| **L3 dataset** | gap analysis, session-calendar expectations, cross-file (`validate_dataset`/`validate_universe`) | pre-flight, separate pass | **`backtest_v2` only** |
| **RT generator** | causal ordering — engine can't touch candle N+1 until N is consumed | `stream()` is a generator | **every** stream consumer |

The `src/research/` qualification pipeline, `analytics/sl_tp_comparator`,
`governance/portfolio_validation`, `runtime/exit_model_band`, `runtime/unified_replay_harness`,
and `config_layer/config_validator` run **L1/L2 + RT only** — the inline backstop is their sole
integrity net (F-039). Making `stream()` permissive removes that net on those paths.

### Step 2 — FEATURE PIPELINE

- **Module:**      `src/features/feature_pipeline.py`
- **Entry point:** `FeaturePipeline.run()` → `(enriched_df, vectors)` (batch enrich over the
                   whole frame up-front; `finalize()` drops NaN warmup rows). The per-bar unit
                   of the spine is the *candle stream* (`CandleLoader.stream()`), not a
                   per-candle feature call.
- **Reads from:**  `CANONICAL_FEATURES` (38-dim) + `FEATURE_SCHEMA` hash baseline
                   from `results/baseline/`
- **Emits:**       38-dim feature vectors (indices 0–4 = raw OHLCV) consumed candle-by-candle
                   by the engine loop
- **Failure mode:** fail-fast on schema-hash mismatch (see `runtime/baseline_capture.py`)
- **Cross-ref:**   `SCHEMAS.md §3` (canonical features), `ARCHITECTURE.md §3.1`

### Step 3 — SCORING ENGINES

- **Module:**      `src/core/engine_runner.py`
- **Entry point:** `EngineRunner.run(...)` → invokes each engine in
                   `EXPECTED_ENGINES = {"crt", "gaussian", "zone_gate", "rr"}`
- **Reads from:**  `engine_runner` config section + per-engine sections
                   (`crt_engine`, `gaussian_scorer`, `rr_model`); model artifacts
                   loaded from `models/` (BitNet zone, Gaussian log-likelihood, RR)
- **Emits:**       per-engine `score ∈ [0,1]` map → fed to Step 4
- **Failure mode:** optional-import for BitNet/llama (graceful degradation);
                    fail-fast if any of the four expected engines is missing
                    (`missing_engines = EXPECTED_ENGINES - engine_results.keys()`)
- **Cross-ref:**   `CONFIG_REFERENCE.md` → `engine_runner` / `crt_engine` /
                   `gaussian_scorer` / `rr_model`; `TESTING.md` → engines domain

### Step 4 — FUSION & DECISION

- **Module:**      `src/core/fusion_engine.py` + `src/core/decision_engine.py`
- **Entry point:** `FusionEngine.evaluate(scores)` → `DecisionEngine.decide(...)`
- **Reads from:**  `fusion_engine` (weights, normalizer, conflict resolution),
                   `decision_engine` (threshold), `engine_runner.fusion_use_evaluate`
                   feature flag
- **Emits:**       `DecisionResult` ∈ {GO / PASS / REJECT} with `RejectReason` enum
- **Failure mode:** fail-fast on weight-sum drift; fail-open on `llm_inference_client`
                    timeout (returns neutral 1.0 after `fail_count_disable`)
- **Tap point:**   the AI Agent (Copilot mode) reads `DecisionResult` *read-only*
                   for narrative insight — it does not mutate the result
- **Cross-ref:**   `SCHEMAS.md §5` (`DecisionResult`, `RejectReason`),
                   `CONFIG_REFERENCE.md` → `fusion_engine` / `decision_engine` / `llama_gate`

> **Rail boundary (F-103 · F-073).** `backtest_v2.py` consumes `DecisionResult` here and stops
> — it never imports `execution_planner` or `ultron_risk_gate` (AST import-graph assertion,
> 2026-09-15). On `TRADE_OPENED` it computes its own SL/TP directly (`sl_atr_buffer`,
> `tp1_price`, `tp2_price`), bypassing Steps 5–6 entirely; that backtest-native geometry, not an
> `ExecutionPlan`, is what the F-019…F-097 research corpus was measured against. Steps 5–7 below
> describe the live/research rail (`live_engine_hook.py`, `live_rail_orchestrator.py`), which
> has no CRT state machine / ParentCRT / HTFState anywhere in its own call graph (F-103) — the
> two rails share Steps 1–4 only, then diverge in both directions.

### Step 5 — EXECUTION PLANNER *(live/research rail only — not reachable from `backtest_v2`)*

- **Module:**      `src/config_layer/execution_planner.py`
- **Entry point:** `ExecutionPlannerV1_2.plan(decision)` (only when Step 4 = GO)
- **Reads from:**  `execution_planner` section — `min_rr_ratio`,
                   `atr_mult_{breakout,pullback,reversal,sweep}_tp`,
                   `ttl_*_sec`, `default_sl_atr_mult`, `risk_percent`
- **Emits:**       `ExecutionPlan` (entry / SL / TP / RR / TTL) keyed by CRT intent
- **Failure mode:** fail-fast on `reject_unknown_intent: true`; fail-fast on
                    invalid SL geometry (TP below entry on long, etc.)
- **Cross-ref:**   `SCHEMAS.md §6` (`ExecutionPlan`), `CONFIG_REFERENCE.md` → `execution_planner`

### Step 6 — ULTRON RISK GATE *(live/research rail only — not reachable from `backtest_v2`)*

- **Module:**      `src/core/ultron_risk_gate.py`
- **Entry point:** `UltronRiskGate.evaluate(plan, portfolio_state)`
- **Reads from:**  `ultron_risk_gate` section — `max_risk_per_trade_pct`,
                   drawdown caps, daily-trade limit, correlation thresholds
- **Emits:**       `GateResult` (APPROVE / REJECT) with structured reason
- **Failure mode:** fail-fast — this is the last deterministic capital check;
                    no fallback path is permitted
- **Shared with INOUT:** this is the *only* spine module the INOUT strategy also uses
- **Cross-ref:**   `SCHEMAS.md §5` (`GateResult`), `CONFIG_REFERENCE.md` → `ultron_risk_gate`,
                   `GOVERNANCE.md` → write-authority matrix

### Step 7 — EXECUTION

- **Module:**      `src/execution/` (broker stub) / live order loop in `src/inout/executor.py`
- **Entry point:** order dispatcher (broker-stub or live)
- **Reads from:**  approved `GateResult` + `ExecutionPlan` *(live/research rail path)*
- **Emits:**       `TRADE_OPENED` JSONL line (consumed by `FeatureMonitor` for drift). On the
                   **backtest rail** this same JSONL line is emitted directly from
                   `backtest_v2.py` off its own Step-4 `DecisionResult` + backtest-native
                   geometry — reachable, but via the separate producer noted above, not via
                   Steps 5–6.
- **Failure mode:** fail-fast on broker-API error; the dispatched order is the
                    sole side-effect of the spine
- **Cross-ref:**   `SCHEMAS.md §9` (JSONL line schemas)

---

## 2. Kitchen Feeders (asynchronous, off-spine)

Each feeder is a *chain* that produces an artifact the spine consumes. The
spine never calls into a feeder; feeders never call into the spine — they
communicate exclusively through files (config JSON, model artifacts) or
read-only taps.

### 2.1 Governance Kitchen — feeds Steps 3, 4, 5, 6

```
AutoTuner (scripts/training/auto_tuner_multi.py)
  → ConfigValidator.validate()  (src/config_layer/config_validator.py)
  → PromotionManager.promote_from_tuner_checkpoint()  (src/governance/promotion_manager.py)
  → configs/production/v1_multi_2026_03.json  +  configs/promotion_log.jsonl
```

The promoted config is the single source of truth for every tunable read in
Steps 3, 4, 5, 6. Any change requires SHA-256 rehash and an APPROVE'd
`ValidationReport`. Reference: `GOVERNANCE.md`.

> Note: `AutoTuner` is a script-level orchestrator (CLI wrapper under
> `scripts/training/`), not a `src/` module — per `CONVENTIONS.md §2`.

### 2.2 Training Kitchen — feeds Step 3 only

```
Raw trades  (logs/trades_*.jsonl)
  → DatasetValidator  (src/features/dataset_validator.py)
  → Trainer  (src/training/trainer.py)  — BitNet zone / Gaussian
  → ModelRegistry  (src/core/model_registry.py)  — atomic promotion + 2% margin gate
  → models/{zone_registry.json, rr_model.json, ...}
```

Step 3 reads the registered artifacts; it does not retrain. Registration
enforces the GOV-3 `PROMOTION_MARGIN=2%` gate (see `governance/orchestrator.py`).

### 2.3 AI Agent — triggers (Pipeline) or taps (Copilot)

```
NL command
  → IntentRouter (src/agent/intent_router.py)  — regex first, LLM fallback
  → PlanCompiler (src/agent/plan_compiler.py)  — deterministic PLAN_REGISTRY
  → Executor    (src/agent/executor.py)        — confirm-gate + path-guard
```

Two interaction modes:
- **Pipeline mode** (`src/agent/modes/pipeline_mode.py`) — *triggers* the spine
  (Steps 1→7) inside a backtest loop.
- **Copilot mode** (`src/agent/modes/copilot_mode.py`) — *taps* Step 4's output
  read-only to produce narrative insight. Cannot mutate decisions.

Reference: `AGENT_REFERENCE.md`.

### 2.4 INOUT — parallel rail, joins only at Step 6

INOUT is a separate strategy that runs alongside the CRT spine. It does **not**
flow through `EngineRunner`, `FusionEngine`, `DecisionEngine`, or
`ExecutionPlannerV1_2`. Its chain:

```
src/inout/scanner.py        — breakout detection on M15 stream
  → src/inout/state_machine.py  (INOUTStateMachine, ActionInstruction)
  → src/inout/controller.py
  → UltronRiskGate.evaluate()  ← shared join point with CRT (Step 6)
  → src/inout/executor.py     — order dispatch
```

INOUT is governed by the `inout` section of the production config. Adding it to
`EXPECTED_ENGINES` is a convention break — INOUT is not a scoring engine.

---

## 3. Cross-reference matrix

**Rail column (F-103):** `both` = shared by backtest and live/research; `live/research` = not
reachable from `backtest_v2.py` (no import of that step's module — AST-verified 2026-09-15).

| Step | Module                                  | Config section in `v1_multi_2026_03.json` | `SCHEMAS.md` anchor    | `TESTING.md` domain | Write authority             | Rail          |
| ---- | --------------------------------------- | ----------------------------------------- | ---------------------- | ------------------- | --------------------------- | ------------- |
| 1    | `src/runtime/backtest_v2.py`            | `backtest`, `feature_monitor`             | `Candle`               | runtime             | dev (no governance)         | both          |
| 2    | `src/features/feature_pipeline.py`      | (schema-driven; no config keys)           | `CANONICAL_FEATURES`   | features            | dev + baseline rehash       | both          |
| 3    | `src/core/engine_runner.py`             | `engine_runner`, `crt_engine`, `gaussian_scorer`, `rr_model` | `CRTState`, `Direction` | engines | governance only (config) | both          |
| 4    | `src/core/fusion_engine.py`, `src/core/decision_engine.py` | `fusion_engine`, `decision_engine`, `llama_gate` | `DecisionResult`, `RejectReason` | core | governance only (config) | both          |
| 5    | `src/config_layer/execution_planner.py` | `execution_planner`                       | `ExecutionPlan`        | execution_planner   | governance only             | live/research |
| 6    | `src/core/ultron_risk_gate.py`          | `ultron_risk_gate`, `portfolio`           | `GateResult`           | risk_gate           | governance only             | live/research |
| 7    | `src/execution/`, `src/inout/executor.py` | (broker adapter; no config keys here)   | JSONL `TRADE_OPENED`   | execution           | dev                         | both (separate producer on backtest — see Step 7) |

---

## 4. Swim-lane diagram

```mermaid
flowchart LR
    subgraph SPINE["CRT Spine (per-candle, synchronous) — Steps 1-4 shared by both rails (F-103)"]
        direction LR
        S1[1. Ingest] --> S2[2. FeaturePipeline]
        S2 --> S3[3. EngineRunner<br/>crt · gaussian · zone_gate · rr]
        S3 --> S4[4. FusionEngine →<br/>DecisionEngine]
        S4 -->|GO, live/research rail| S5[5. ExecutionPlannerV1_2]
        S4 -->|GO, backtest rail| S7B[7. Execution<br/>backtest-native SL/TP geometry]
        S4 -->|PASS / REJECT| STOP([no order])
        S5 --> S6[6. UltronRiskGate]
        S6 -->|APPROVE| S7[7. Execution]
        S6 -->|REJECT| STOP
    end

    subgraph GOV["Governance Kitchen"]
        direction TB
        G1[AutoTuner] --> G2[ConfigValidator]
        G2 --> G3[PromotionManager]
        G3 --> G4[(production_config.json)]
    end

    subgraph TRAIN["Training Kitchen"]
        direction TB
        T1[Trades JSONL] --> T2[DatasetValidator]
        T2 --> T3[Trainer]
        T3 --> T4[ModelRegistry]
        T4 --> T5[(models/)]
    end

    subgraph AGT["AI Agent"]
        direction TB
        A1[NL command] --> A2[IntentRouter]
        A2 --> A3[PlanCompiler]
        A3 --> A4[Executor]
    end

    subgraph IO["INOUT (parallel strategy)"]
        direction LR
        I1[scanner] --> I2[state_machine]
        I2 --> I3[controller]
    end

    G4 -.config.-> S3
    G4 -.config.-> S4
    G4 -.config.-> S5
    G4 -.config.-> S6
    T5 -.artifact.-> S3
    A4 ==pipeline mode==> S1
    A4 -.copilot tap.-> S4
    I3 --> S6
```

The dotted arrows are async (config / artifact / read-only tap). The double
arrow is the agent triggering a backtest spine in Pipeline mode. INOUT joins
the spine only at Step 6.

---

## 5. What this doc is NOT

- **Not an API spec.** Use [`SCHEMAS.md`](SCHEMAS.md) for dataclass field lists.
- **Not a config reference.** Use [`CONFIG_REFERENCE.md`](CONFIG_REFERENCE.md) for keys and editing rules.
- **Not a governance procedure.** Use [`GOVERNANCE.md`](GOVERNANCE.md) for promotion / rollback.
- **Not an agent intent map.** Use [`AGENT_REFERENCE.md`](AGENT_REFERENCE.md) for intents / tools / `PLAN_REGISTRY`.
- **Not a test guide.** Use [`TESTING.md`](TESTING.md) for pytest layout and how to run.
- **Not a service template.** Copy [`EXAMPLE_SERVICE.py`](EXAMPLE_SERVICE.py) when adding a new engine / gate / validator.

If a future change makes this doc disagree with any of those six, the other doc
wins — fix this file, never the other way around.

## Configuration-required combined construction (2026-10-20)

Before candle processing, `setup.construction_route` selects the construction path. `shared_native` installs `CRTConstructor(strict_founding_v1)` plus `SharedCRTStateResolver` on one engine/context through both production factories and `CRTBarDriver`. It is automatic in `BacktestRunner`, with the existing full-feed run binding, and refuses incompatible mode/entry settings or a missing required adapter. The active profile uses approval-bar-close entry with its retest stop guard; risk and execution gates remain downstream. The separate historical `legacy` route must be explicitly declared.

## CRT confirmation EMA ownership (2026-10-21)

FeaturePipeline.compute_canonical_ema_features -> BarFeatureFrame -> CRTEngine.process_candle -> EngineState.bind_canonical_emas -> UltronRiskEngine.compute_soft_confirmation. CRT consumes the current canonical FM-043/FM-044 pair, including its source history and pipeline-configured spans (active 9/21); it performs no EMA update. Missing/non-finite values clear the previous pair and cannot approve confirmation. The CRT EMA config fields remain compatibility-only. This is a user-authorized behavior change; historical confirmation outcomes require remeasurement before reuse.
