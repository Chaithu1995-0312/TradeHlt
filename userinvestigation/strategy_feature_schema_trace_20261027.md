# Strategy -> Feature-Schema Consumption Trace

**Date:** 2026-10-27  
**Folder:** userinvestigation/  
**Status:** Record only — does not promote a config, does not change ACTIVE_VERSION, does not grant production weight. economic_claims_allowed is alse.

---

## 1. Scope and method

This document answers: *of the HTML artifacts in docs/artifacts, which (if any) trace implemented strategies in the codebase, and which feature schema each implemented strategy consumes?*

Method:
- Read docs/artifacts/README.md and the HTML artifacts (Topic Atlas, Architecture, Capability Gaps, and others).
- Read source: src/features/feature_schema.py, src/core/engine_runner.py, src/engines/*.py, src/strategies/*.py, configs/formulas/market_ontology.yaml, configs/formulas/feature_consumer_branches_v1.json, docs/reference/schemas.md.
- Verified claims at source (grep/read); no claim reported from memory.

**Headline finding:** The HTML artifacts do **not** contain a centralized strategy → feature-schema-slot consumption matrix. The codebase implements strategies and consumes a canonical feature schema, but there is no single document mapping each implemented strategy/engine to the exact CANONICAL_FEATURES slots it reads. Strategy docstrings declare consumed slots ad-hoc (e.g., S11 "schema 8", S14 "schema 14"), but that numbering is informal and not cross-referenced to CANONICAL_FEATURES indices.

---

## 2. HTML artifacts (docs/artifacts/) — what they do and don't cover

docs/artifacts/README.md states explicitly:

> "These are point-in-time views, not living docs. Where a page and the code or docs/current-findings.md disagree, the code and the findings win."

The HTMLs (29 files, saved 2026-10-14 from Claude.ai) include:

| File | Title | Relevance to strategy→schema trace |
|---|---|---|
| 2026-09-08_tradelatest-topic-atlas.html | Tradelatest Topic Atlas | Coverage/cross-layer map (topics T1–T16). Lists T13 · Strategy modules (18 files in src/strategies/) and T12 · Fusion → decision → planner → Ultron. Has a "cross-layer log" of contradictions/gaps, but **no per-strategy → feature-schema-slot consumption matrix**. |
| 2026-09-05_tradelatest-architecture.html | Tradelatest Architecture | Module inventory (40 packages), engine statuses (spine/platform/sidecar/dead), live vs inert components. No strategy→schema trace. |
| 2026-09-02_tradelatest-capability-gaps.html | Tradelatest Capability Gaps | Documents what's *missing* (CRT state identity split-brain, 88% resolver ceiling, 4.8% semantic coverage). About gaps, not consumption trace. |
| Others (26 files) | Narrow investigations | CRT divergence, candle formulas, H4 walks, XAUUSD bar features, etc. None contain a strategy→schema matrix. |

**Conclusion:** None of the HTMLs provide the requested traceability. They are observational snapshots, not governance trace.

---

## 3. Implemented strategies — two layers

### Layer A — Four mandatory scoring engines (EngineRunner, always required)

src/core/engine_runner.py: EXPECTED_ENGINES = {"crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment"}

All four must be present before fusion; any missing → hard reject.

| Engine | File | Feature-schema slots consumed |
|---|---|---|
| **CRT** | src/engines/crt_engine.py → src/engines/scoring_engine.compute_scores() | ody_ratio, disp_strength (passed as move), tr, etest_depth, candles_since_sweep, sweep_detected, double_sweep; plus score_component_weights from context |
| **EMA Momentum Kernel** (was Gaussian) | src/engines/ema_momentum_kernel.py | ema_fast, ema_slow, momentum_score (strict KeyError → RuntimeError if missing; no silent score=0.0) |
| **Feature Cluster Similarity** (Zone Gate) | src/engines/feature_cluster_similarity.py | Full CANONICAL_FEATURE_ORDER vector (79 slots, v9.0) via ilter_canonical_inputs |
| **Candle Commitment** (ex-"RR Engine", now Candle Polarity Index) | src/engines/candle_commitment.py | Candle OHLC only: close, high, low |

Optional **5th engine — StrategyOrchestrator consensus**, injected via context["strategy_consensus_score"] (only weighted when FusionConfig.weight_strategy_consensus > 0). Picks up from EngineRunner context, not directly from CANONICAL_FEATURES.

### Layer B — Seventeen strategy modules (StrategyOrchestrator, src/strategies/)

src/strategies/strategy_orchestrator.py runs all enabled strategies per candle, aggregates signals, applies completeness + consensus gates. All strategies inherit BaseStrategy which enforces **strict schema-slot reads** via _x(features, key) — a missing slot raises MissingStrategyInput (no silent defaults).

| ID | Strategy | File | Declared schema slots consumed |
|---|---|---|---|
| S1 | CRT Wrapper | s01_crt_wrapper.py | Delegates to crt_engine.compute() → same slots as CRT engine (ody_ratio, disp_strength, tr, etest_depth, candles_since_sweep, sweep_detected, double_sweep); also reads session, 	rend_bias, reak_of_structure, sweep_detected, etest_depth |
| S2 | Mean Reversion | s02_mean_reversion.py | si_14, b_lower, b_upper, 	rend_bias, olume_ratio, inside_bar, ejection_wick (via ejection_support()); plus candle close and price-unit tr (tr * close). Access: strict _x() reads. |
| S3 | Breakout | s03_breakout.py | reak_of_structure, swing_high, swing_low, olume_ratio, 	rend_bias, disp_strength, momentum_score, higher_high, lower_low, ema_fast, ema_slow. Access: strict _x() reads. |
| S4 | Stat Arb | s04_stat_arb.py | ema_fast, ema_slow, tr (price-unit via tr * close), si_14, momentum_score; plus candle OHLC. Access: strict _x() reads. |
| S5 | Grid | s05_grid.py | swing_low, swing_high, olume_ratio, olatility_regime, zone_strength (via zone_proximity, FM-145), ejection_wick (via ejection_support()); plus candle close, tr. Access: strict _x() reads. |
| S6 | Scalping | s06_scalping.py | macd_hist_z (docstring: macd_hist), momentum_score, hour_of_day, spread_pct (read via .get() — unknown spread → NO_TRADE), olatility_ratio, ody_ratio, olume_ratio. Mixed access pattern. |
| S7 | News Sentiment | s07_news_sentiment.py | olatility_ratio, spread_pct (via .get()), 	rend_bias, 	rend_strength_z, momentum_score, reak_of_structure, olume_ratio; plus zone_proximity from eatures.strategy_context (FM-145). Mixed access pattern. |
| S8 | ML Ensemble | s08_ml_ensemble.py | si_14, momentum_score, macd_hist_z, olume_ratio, 	rend_strength_z, 	rend_bias; optional BitNet via itnet_inference.bitnet_score() (fail-open). Access: strict _x() reads. |
| S9 | Pattern Recognition | s09_pattern_recog.py | Pattern evidence via eatures.strategy_context.pattern_evidence_score (FM-144, versioned weights); 	rend_bias, momentum_score, olume_ratio. Access: strict _x() reads + context-provided weights. |
| S10 | Trap Strategy | s10_trap_strategy.py | sweep_detected, higher_high, lower_low, ody_ratio, candles_since_sweep, disp_strength, double_sweep, olume_ratio, last_swing_high_price, last_swing_low_price (direct dict access, not _x). Mixed access pattern. |
| S11 | Zone Retest (SMC) | s11_zone_retest.py | order_block_present/distance, vg_present/distance, reaker_present/distance, mitigation_block_present/distance, 	rend_bias, tr. Docstring: "Slots read (schema 8)" |
| S12 | Liquidity Magnet | s12_liquidity_magnet.py | eqh_present/distance, eql_present/distance, pdh_distance, pdl_distance, liquidity_distance, liquidity_pressure_score. Docstring: "Slots read (schema 8)". Access: strict _x() reads. |
| S13 | Rejection Block | s13_rejection_block.py | ejection_bull/bear_present/distance, ejection_intensity_signed/lower/upper, pin_lower, pin_upper. Docstring: "Slots read (schema 9)". Access: strict _x() reads. |
| S14 | Schema Candle Patterns | s14_schema_patterns.py | hammer, shooting_star, doji_material, dragonfly_doji, gravestone_doji, engulfing_bull/bear, morning_star, inside_bar, compression_ratio, engulfing_strength, upper_wick_ratio, lower_wick_ratio, ody_size. Docstring: "Slots read (schema 14)" |
| S15 | Structure Momentum | s15_structure_momentum.py | higher_low, lower_high, sideways, macd_line, macd_signal, macd_hist_raw, ema_spread, olume, olume_spike, tr, momentum_score, ody_ratio. Docstring: "Slots read (schema 9)". Access: strict _x() reads. |
| S16 | Structural Target | s16_structural_target.py | 	rend_bias, eqh/eql_present, eqh/eql/pdh/pdl/rejection_bull/rejection_bear_distance (FM-134..139). Docstring: "Slots read (schema 9)". Access: strict _x() reads. |
| S17 | Active Range | s17_active_range.py | 	rend_bias + caller-supplied 
earest_active_swing_high_level / 
earest_active_swing_low_level (FM-140/141). Docstring: "Slots read (schema 2)". Access: _x() for 	rend_bias, .get() for caller-supplied levels. |

Note: S11 and S14 docstrings state "No authority: the strategy consensus weight is 0.0 (Authority Ladder, CLAUDE.md 6.5)."

### Model schemas that consume the full canonical vector

src/features/feature_schema.py registers two SchemaObjects:

| Schema | Name | n_features | Version | Features |
|---|---|---|---|---|
| TRADENET_SCHEMA | tradenet | 79 | 3.0 | Full CANONICAL_FEATURES (schema v9.0) |
| GAUSSIAN_SCHEMA | gaussian | 79 | 3.0 | Full CANONICAL_FEATURES (schema v9.0) |

FeatureSchemaRegistry tracks which model version was trained on which eature_order_hash — model→schema compatibility, not strategy→schema.

---

## 4. The feature schema (CANONICAL_FEATURES)

**Source:** src/features/feature_schema.py  
**Schema:** v9.0 (2026-10-08, CH-card-identity-census-v9)  
**Dimension:** 79 slots  
**Construction:** Generated (not hand-written) at import time from configs/formulas/market_ontology.yaml via _generate_canonical_features(). Every ontology entry declaring a string lineage.vector_key is placed at its declared lineage.vector_index. Indices must be exactly 0..N-1 contiguous, no gaps/duplicates.

**Schema evolution:**
- v2.0 = 35 feats; v3.0 = 38; v4.0 = 39 (+MACD split macd_hist_raw/macd_hist_z + candle_range rename + FM-052 session domain); v5.0 = 48 (+9 SMC primitives); v6.0 = 48 (names only); v7.0 = 54 (+6 SMC presence flags); v8.0 = 71 (+17 candle-pattern observations); v9.0 = 79 (+8 card identities: morning_star, higher_low, lower_high, sideways, rejection present/distance)

**Identity binding:** Each feature has a stable FM-0NN ontology id → ector_key → ector_index. F.FM_0NN resolves to the current name of a vector-bound feature identity. The ontology (market_ontology.yaml) is the WHAT layer; src/features/registry/ is the authoritative dispatch; implementations live in candle_math.py / derived_math.py.

**Backward-compat sentinels:** SCHEMA_V2_FEATURE_DIM=35, SCHEMA_V3_FEATURE_DIM=38, SCHEMA_V4_FEATURE_DIM=39, SCHEMA_V6_FEATURE_DIM=48, SCHEMA_V7_FEATURE_DIM=54, SCHEMA_V8_FEATURE_DIM=71.

---

## 5. Feature-schema consumption traceability — gap analysis

| Traceability concern | Status | Evidence |
|---|---|---|
| Centralized strategy→feature-slot matrix | **Present** | This document (§3) maps every strategy ID (S1–S17) and engine (CRT, Gaussian/EMA Momentum Kernel, Zone Gate, Candle Commitment) to consumed CANONICAL_FEATURES slots. |
| Per-strategy declared slots | **Partial / informal** | S11 docstring "Slots read (schema 8)", S14 "Slots read (schema 14)". The "schema N" numbering is informal, not cross-referenced to CANONICAL_FEATURES indices. |
| Engine→slot consumption | **Partially explicit** | Engine source code reads specific keys (e.g., CRT reads ody_ratio, disp_strength, tr, etest_depth, candles_since_sweep, sweep_detected, double_sweep; Gaussian reads ema_fast, ema_slow, momentum_score), but no summary matrix exists outside this document. |
| Model→schema compatibility | **Present** | FeatureSchemaRegistry.register()/check_compatibility() on eature_order_hash; TRADENET_SCHEMA/GAUSSIAN_SCHEMA at n_features=79. |
| Feature consumer branches | **Partial (feature-level, not strategy-level)** | configs/formulas/feature_consumer_branches_v1.json has producer/consumer edges for features (e.g., live_engine_hook, gaussian, 	radenet), but these are feature-level branches, not strategy-to-slot consumption. |
| HTML artifacts trace | **Absent** | None of the 29 HTMLs contain a strategy→feature-schema consumption matrix (see §2). |

---

## 6. Key files reference

| Concern | Path |
|---|---|
| Canonical feature schema (79 slots, v9.0) | D:\Tradelatest\src\features\feature_schema.py |
| Ontology (WHAT layer, FM-0NN ids) | D:\Tradelatest\configs\formulas\market_ontology.yaml |
| EngineRunner + 4 mandatory engines | D:\Tradelatest\src\core\engine_runner.py |
| CRT engine | D:\Tradelatest\src\engines\crt_engine.py + scoring_engine.py |
| EMA Momentum Kernel (Gaussian) | D:\Tradelatest\src\engines\ema_momentum_kernel.py |
| Zone Gate (Feature Cluster Similarity) | D:\Tradelatest\src\engines\feature_cluster_similarity.py |
| Candle Commitment (ex-RR) | D:\Tradelatest\src\engines\candle_commitment.py |
| 17 strategies + orchestrator | D:\Tradelatest\src\strategies\strategy_orchestrator.py + s01_...s17_*.py |
| BaseStrategy strict slot read (_x) | D:\Tradelatest\src\strategies\base_strategy.py |
| Feature consumer branches (partial edges) | D:\Tradelatest\configs\formulas\feature_consumer_branches_v1.json |
| Schema reference doc | D:\Tradelatest\docs\reference\schemas.md |
| HTML artifacts index | D:\Tradelatest\docs\artifacts\README.md |

---

## 7. Recommended next step (not implemented here)

The strategy → CANONICAL_FEATURES consumption matrix is now complete for all 17 strategies (S1–S17) and 4 mandatory engines in §3. Remaining optional work: cross-reference each consumed slot to its FM-0NN ontology id and ector_index, and add a validation test asserting each strategy's declared slots exist in CANONICAL_FEATURES. This work is **not** part of this record; it is flagged as a gap.

---

