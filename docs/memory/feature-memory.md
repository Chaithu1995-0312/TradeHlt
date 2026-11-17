# Feature Memory (navigation)

> 2026-11-17 schema 13.0 (F-135): slot `atr` is `atr_relative` (FM-041, ATR/close, value unchanged);
> the bare word `atr` means price-unit ATR (FM-074) and is not an alias of FM-041. Old name decodes via
> `SCHEMA_V12_ALIASES`. `tests/test_atr_name_guard.py` pins the files that may still use the literal key.

> 2026-11-17 schema 12.0 (F-134, user: a name must carry the common meaning of what it holds):
> `trend_strength_z` is `ma_slope_z` (FM-064, signed MA-slope z-score), `liquidity_pressure_score` is
> `liquidity_proximity_score` (FM-026), both values unchanged and decoded from the old names through
> `SCHEMA_V11_ALIASES`; `sideways` is FM-314 range-bound (FM-123 also counted an expanding range).
> Slot `atr` (FM-041) is still ATR/close under an ATR name; deferred, see F-134.

> 2026-11-17 schema 11.0 (F-133, user: common meaning is a hard constraint on a slot's name):
> `higher_high` / `lower_low` are FM-304 / FM-305 (swing-sequence states), `break_of_structure`
> is FM-308 and `change_of_character` is FM-309 (one structure break, FM-306, classified against
> `structure_bias` FM-307), `retest_depth` is FM-311 (gate FM-310), `mitigation_block_*` is
> FM-312 / FM-313 (failure-swing order block). Same 79 names and order. Retired from the vector,
> definitions kept: FM-055/056/057/083/095/078/100; FM-057 is the non-vector `close_beyond_swing`
> column and the body zone lives in `features.smc.ob_body_zone`. New entries carry
> `semantics.common_meaning`; `tests/test_structure_events.py` pins rules and slot binding.

> 2026-11-02 residual semantic fixes: FM-154/182/167/243 declarations advance to v2;
> no new FM identity or vector slot. Model artifact compatibility stays separate from
> registry selection and source fingerprints. Named rule sessions remain approved;
> encoding belongs to the requested model-vector boundary.
> [Scope and contracts](../implementation_plan/fm-residual-fixes-2026-11-02.md).

> 2026-10-28 S16 integration: `ExactTargetPublisher` joins registered FM-149..152
> prices and FM-142 rejection near edges to stable source IDs and causal UTC times.
> FeaturePipeline emits them as non-vector context; existing live/replay transports
> carry them to S16, which rejects missing/future provenance and selects exact prices.
> FM-129 remains the predicate. Live rail bar-delivery coverage is still separate.
> [Integration scope](../analysis/strategy-fm-policy-boundary-review-2026-10-27.md#11-s16-exact-price-integration).

> 2026-10-27 strategy price registration: FM-147/148 now declare existing non-vector Bollinger
> band prices (sample std, ddof=1). FM-149..152 register optional exact PDH/PDL/EQH/EQL price
> readers in `features.smc.levels`, exposed by the public formula registry. Exact-price caller
> publication and formation/availability envelopes were pending in that batch; the
> 2026-10-28 follow-up above implements them for S16. Model vectors are unchanged.
> See [registration scope and validation](../analysis/strategy-fm-policy-boundary-review-2026-10-27.md#10-first-price-fm-registration-batch).

> **Last generation:** 2026-08-07  
> **Code-first:** `src/features/**` + `configs/formulas/market_ontology.yaml` on conflict (ontology owns meaning; code owns emission).

## Purpose

Index the canonical feature surface: schema identity, pipeline emission, geometric/derived math, formula registry, and drift monitoring.

## Responsibilities

- Define `CANONICAL_FEATURES` order/dimension and schema hashes.  
- Build feature frames/vectors from OHLCV (config-driven periods).  
- Own candle geometry (`candle_math`) and scalar derived metrics (`derived_math`).  
- Registry/ontology-backed formulas (no new local formula math).  
- Optional session clock basis, CRT state resolver, dataset build/validate, feature drift monitor.

## Runtime role

**Feature engineering** — upstream of all scoring engines and the decision spine. Batch or stream depending on harness.

## Entry points

| Entry | Symbol / path |
|---|---|
| Schema identity | `src/features/feature_schema.py` · `CANONICAL_FEATURES` |
| Pipeline | `src/features/feature_pipeline.py` · `FeaturePipeline` |
| Geometry | `src/features/candle_math.py` |
| Derived scalars | `src/features/derived_math.py` |
| Formula facade | `src/features/formula_registry.py` + `src/features/registry/` |
| Ontology (meaning) | `configs/formulas/market_ontology.yaml` |
| Monitor | `src/features/feature_monitor.py` |
| Session clock | `src/features/broker_clock.py` |
| Shared CRT construction adapter | `src/features/crt_construction_resolver.py` · optional engine-prepared structural entry over `CRTConstructor`/`SetupContext`; historical `crt_state_resolver.py` remains separate (B5a) |

## Exit points

| Exit | Consumer |
|---|---|
| Feature vectors / enriched frames | `EngineRunner`, CRT engine, models, BitNet (if enabled) |
| Schema hashes | Baseline capture, training guards |
| Drift stats | Backtest metrics / logs |
| Dataset artifacts | Training / RR builders |

## Important contracts

1. **Schema hash is load-bearing** — name/order/dim changes invalidate baselines/models.  
2. **Ontology first** for feature meaning; implementations must not re-derive unregistered math.  
3. Rolling indicator **periods** are config-driven (`feature_pipeline` section); geometric primitives are structural.  
4. `normalization_basis` is config-gated (default byte-identical legacy). `session_timestamp_basis` is RETIRED (F-120): the corpus SSOT hands the pipeline canonical UTC (`docs/governance/CORPUS_CLOCK_CONTRACT.md`); day/week/HTF grids follow the market calendar (`features/market_calendar.py`).  
5. Pipeline consumers in live vs backtest may differ (e.g. live_engine_hook feature map) — verify the call path.  
6. **Features describe ONE bar of the frame given, and every window is a bar count tuned on M15.** `FeaturePipeline(df, timeframe="M15")` raises if the frame's measured bar size differs from the declared timeframe (`features.calendar_periods.BAR_MINUTES` / `modal_bar_minutes`); a non-M15 timeframe warns. Do not read M15 features at an H4 bar and call them H4 features: compute patterns on the H4 candles. One candle-merging authority: `research.resample` / `ParentCandleBuilder` (`docs/reference/conventions.md` §2.2, ratchet `tests/test_aggregation_authority.py`).
7. **Reviewed names are not identities.** Model-review names for FM ids live in `configs/formulas/fm_review_ledger.yaml` (round, reviewer, verbatim wording, submitted formula, adjudication). Only accepted names become ontology `aliases:` (read-side, never emitted, never a vector slot); unclear names stay UNRESOLVED with a blocker. Validator `features.registry.validate_review_ledger`, floor `tests/governance/test_fm_review_ledger.py`.

## Reading order

1. This file.  
2. `src/features/feature_schema.py` (identity).  
3. `src/features/feature_pipeline.py` (emission).  
4. Ontology + `formula_registry` if math/ownership.  
5. Topic: `docs/topics/feature-schema.md`.  
6. Closure artifacts under `docs/governance/` when certification/lineage matters.

## Related documents

| Doc | Role |
|---|---|
| [`../topics/feature-schema.md`](../topics/feature-schema.md) | Topic index |
| [`../reference/schemas.md`](../reference/schemas.md) | Schema shapes |
| [`../reference/candle_theory/README.md`](../reference/candle_theory/README.md) | User candle-theory cards (01-13) mapped to slots/FM ids; vocabulary for chart review and live-chart reading (descriptive, not evidence) |
| [`../governance/MARKET_ONTOLOGY_EVOLUTION_CONTRACT.md`](../governance/MARKET_ONTOLOGY_EVOLUTION_CONTRACT.md) | Ontology evolution |
| [`engine-memory.md`](engine-memory.md) | Downstream consumers |
| [`architecture-memory.md`](architecture-memory.md) | Layer placement |

## Known coverage

| Scope | Status |
|---|---|
| `src/features/` (~28 files) | ~43% name visibility in deep map (pipeline/schema heavy) |
| Full FM-* DAG certification | Governance artifacts — not duplicated here |
| Registry package internals | Read `src/features/registry/` as needed |

## Last generation timestamp

2026-08-07


## Research numerical foundations (2026-10-15)

SEM-039 causal trailing price-change moments and SEM-041 eventual Brownian barrier null live in
canonical derived_math. Consumers call the public formula_registry.compute_research dispatch;
research/number_validation/producers.py attaches concept, parameterization and availability
identities. The regimes section is ownership-policed; PROPOSED SEM-040 scaling has no producer.
These values are research-only and do not enter CANONICAL_FEATURES or production decisions.


## Encoder supply versus CRT predicate vocabulary (2026-10-18, B6e)

Schema-v9 FM-121/122/123 higher_low/lower_high/sideways are canonical
stateful encoder inputs, but are not declared CRT predicate permissions.
FeatureStateEncoder requires supplied values; CRTStateResolver rejects a when
reference unless feature_states declares it. Tests pin both boundaries in
test_crt_predicate_supply_contract.py and the 16-state encoder set in
test_feature_states.py. No runtime, config, feature identity or formula change.
