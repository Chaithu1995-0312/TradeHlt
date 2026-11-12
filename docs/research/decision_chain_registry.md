# STORY-85.1 / L-A — decision-chain registry

Status: IMPLEMENTED. Required construction completion remains BLOCKED by existing census checks; final immutable-source floor validation is recorded in the completion manifest.
101 new declaration-only identities: 49 quantity/rule records and 52 separate threshold records.
IDs: FM-142 through FM-239 and SP-012 through SP-014. All 178 prior id-bearing records are unchanged.
No frozen runtime entry, production config, feature vector or engine accounting formula is changed.

CORRECTED 2026-11-12 (registry re-port; this document is the 2026-10-18 point-in-time record and its tables below are
kept as written): the ontology migration renumbered the L-A identities. Authoritative now: Confirmation FM-243,
Stop FM-244, Targets FM-245, Trail FM-246, P&L FM-247, RR FM-248, Size FM-249 (formerly FM-145..151; FM-145 today
names `zone_proximity`). Producer hashes, citations and source text were re-snapshotted against current source; six
producers had real changes and were re-read (reset retrace, journal swap weighting, candle polarity output, expansion
telemetry, engine intent policy reads, build_trade risk and TP2). The 12-file source-surface baseline is NOT yet
re-reviewed. Authority: `configs/formulas/market_ontology.yaml` (`decision_chain_*`); line numbers in the tables below
are the 2026-10-18 ones.

## Fifteen decision-chain steps

Each row names one primary producer/output. Displacement lists its already-registered primitive components;
its EQUAL scope is the existing L-B primitive proof, not a complete state-machine transition.
Registering a new identity does not make it EQUAL. Uncharacterized fields stay UNMAPPED.

| Step | Primary id | Unit | Producer | Verdict |
|---|---|---|---|---|
| Range | SEM-011 | price envelope | src/config_layer/m15_structural_range.py::from_child_window | EQUAL |
| Sweep | SP-001 | boolean | src/structure/predicates.py::<module> | EQUAL |
| Displacement | SP-002 | boolean | src/structure/predicates.py::directional_impulse | EQUAL |
| Expansion | SP-013 | boolean and optional price distances | src/config_layer/expansion_geometry.py::evaluate_displacement_to_expansion | UNVERIFIED |
| Retest | SP-003 | boolean and depth prices | src/config_layer/retest_geometry.py::evaluate_retest_geometry | EQUAL |
| Reset | SP-012 | boolean and reason | src/config_layer/reset_geometry.py::evaluate_retrace_extension | UNVERIFIED |
| Confirmation | FM-145 | boolean, reason, dimensionless score | src/config_layer/crt_engine_v2.py::UltronRiskEngine.approve_with_soft_conf | UNVERIFIED |
| Intent | SP-014 | categorical intent | src/config_layer/crt_engine_v2.py::ExecutionEngine._derive_trade_intent | UNVERIFIED |
| Stop | FM-146 | price or absence | src/config_layer/crt_engine_v2.py::ExecutionEngine.stop_price | UNVERIFIED |
| Targets | FM-147 | price pair | src/config_layer/crt_engine_v2.py::ExecutionEngine.build_trade | UNVERIFIED |
| Trail | FM-148 | price | src/config_layer/crt_engine_v2.py::ExecutionEngine.update_trade | UNVERIFIED |
| RR | FM-150 | dimensionless reward/risk | src/config_layer/crt_engine_v2.py::Trade.risk_reward_tp1 | UNVERIFIED |
| Size | FM-151 | broker lots or absence | src/core/position_sizing.py::size_trade_lots | UNVERIFIED |
| Cost | SEM-015 | round-trip price per unit | src/research/costs.py::ComponentCostModel.cost_price | UNVERIFIED |
| P&L | FM-149 | price per unit | src/config_layer/crt_engine_v2.py::ExecutionEngine.update_trade | UNVERIFIED |

The four EQUAL scopes are inherited unchanged from L-B: supplied-window range arithmetic,
strict supplied-reference sweep primitives, displacement primitives and supplied retest geometry.
The Cost row remains UNVERIFIED under SEM-015. Its existing per-side annotation versus round-trip
producer remains a recorded basis issue; it is not solved by renaming or another cost ID.

P&L here registers the engine price-unit output, preserving its current post-TP1 accounting.
Cash conversion, capital updates and net-R ledger output have separate identities. An after-tax
producer is not established by this BASE; no after-tax cash or economic-equality claim is made.

## New quantity/rule declarations

| Id | Name | Unit | Source | Distinction |
|---|---|---|---|---|
| FM-142 | expansion_distance | price | src/config_layer/expansion_geometry.py:43 | UNVERIFIED; source registration only |
| FM-143 | reset_extension_level | price | src/config_layer/reset_geometry.py:25 | UNVERIFIED; source registration only |
| SP-012 | reset_policy | boolean and reason | src/config_layer/reset_geometry.py:25 | differs from FM-096 in timing, source_inputs, edge_cases |
| SP-013 | expansion_predicate | boolean and optional price distances | src/config_layer/expansion_geometry.py:43 | UNVERIFIED; source registration only |
| FM-144 | soft_confirmation | dimensionless score | src/config_layer/crt_engine_v2.py:2240 | UNVERIFIED; source registration only |
| FM-145 | confirmation_approval | boolean, reason, dimensionless score | src/config_layer/crt_engine_v2.py:2295 | UNVERIFIED; source registration only |
| SP-014 | engine_intent | categorical intent | src/config_layer/crt_engine_v2.py:2588 | UNVERIFIED; source registration only |
| FM-146 | engine_stop | price or absence | src/config_layer/crt_engine_v2.py:2533 | UNVERIFIED; source registration only |
| FM-147 | engine_targets | price pair | src/config_layer/crt_engine_v2.py:2621 | UNVERIFIED; source registration only |
| FM-148 | engine_trail | price | src/config_layer/crt_engine_v2.py:2772 | differs from SEM-017 in formula, encoding |
| FM-149 | engine_price_pnl | price per unit | src/config_layer/crt_engine_v2.py:2772 | differs from SEM-017 in formula, units, normalization |
| FM-150 | economic_reward_risk | dimensionless reward/risk | src/config_layer/crt_engine_v2.py:255 | UNVERIFIED; source registration only |
| FM-151 | broker_lot_size | broker lots or absence | src/core/position_sizing.py:91 | UNVERIFIED; source registration only |
| FM-152 | usd_quote_cash_pnl | INR | src/core/position_sizing.py:203 | UNVERIFIED; source registration only |
| FM-153 | capital_update | curve currency capital | src/runtime/backtest_v2.py:728 | UNVERIFIED; source registration only |
| FM-154 | journal_net_r | dimensionless R | src/runtime/backtest_v2.py:1314 | differs from FM-149 in units, source_inputs, normalization |
| FM-155 | confirmation_body_component | dimensionless score | src/config_layer/crt_engine_v2.py:2240 | UNVERIFIED; source registration only |
| FM-156 | confirmation_displacement_component | dimensionless score | src/config_layer/crt_engine_v2.py:2240 | UNVERIFIED; source registration only |
| FM-157 | confirmation_momentum_component | dimensionless score | src/config_layer/crt_engine_v2.py:2240 | UNVERIFIED; source registration only |
| FM-158 | confirmation_distance_component | dimensionless score | src/config_layer/crt_engine_v2.py:2240 | UNVERIFIED; source registration only |
| FM-159 | volume_range_proxy_ratio | dimensionless | src/features/feature_pipeline.py:536 | UNVERIFIED; source registration only |
| FM-160 | price_position | dimensionless | src/features/feature_pipeline.py:927 | UNVERIFIED; source registration only |
| FM-161 | fraction_above_close | dimensionless | src/engines/candle_commitment.py:43 | differs from FM-011 in formula, source_inputs |
| FM-162 | fraction_below_close | dimensionless | src/engines/candle_commitment.py:43 | differs from FM-012 in formula, source_inputs |
| FM-163 | candle_polarity_score | dimensionless score | src/engines/candle_commitment.py:43 | differs from FM-150 in formula, units, normalization |
| FM-164 | engine_trade_risk_stamp | capital fraction | src/config_layer/crt_engine_v2.py:2621 | UNVERIFIED; source registration only |
| FM-165 | trade_default_risk_stamp | capital fraction | src/config_layer/crt_engine_v2.py:231 | UNVERIFIED; source registration only |
| FM-166 | live_current_candle_levels | price levels and dimensionless reward/risk | src/core/gate_intelligence.py:24 | differs from FM-146 in source_inputs, timing |
| FM-167 | legacy_engine_approval | boolean and reject reason | src/config_layer/crt_engine_v2.py:2385 | UNVERIFIED; source registration only |
| FM-168 | breakout_quality_score | dimensionless score | src/config_layer/crt_engine_v2.py:2152 | UNVERIFIED; source registration only |
| FM-169 | sweep_quality_score | dimensionless score | src/config_layer/crt_engine_v2.py:2144 | UNVERIFIED; source registration only |
| FM-170 | session_time_score | dimensionless score | src/config_layer/crt_engine_v2.py:2175 | UNVERIFIED; source registration only |
| FM-171 | gate_intent_quality | dimensionless score | src/core/gate_intelligence.py:224 | UNVERIFIED; source registration only |
| FM-172 | gate_liquidity_quality | dimensionless score | src/core/gate_intelligence.py:287 | UNVERIFIED; source registration only |
| FM-173 | gate_structure_quality | dimensionless score | src/core/gate_intelligence.py:321 | UNVERIFIED; source registration only |
| FM-174 | gate_volatility_quality | dimensionless score | src/core/gate_intelligence.py:262 | UNVERIFIED; source registration only |
| FM-175 | legacy_backtest_signal_classifier | trade-action records | src/runtime/backtest_v2.py:4930 | UNVERIFIED; source registration only |
| FM-176 | planner_entry_price | price | src/config_layer/execution_planner.py:446 | UNVERIFIED; source registration only |
| FM-177 | planner_intent_classifier | categorical intent and reason | src/config_layer/execution_planner.py:364 | UNVERIFIED; source registration only |
| FM-178 | diagnostic_age_drift | diagnostic flags and counts | src/config_layer/crt_engine_v2.py:485 | UNVERIFIED; source registration only |
| FM-179 | diagnostic_dwell_summary | diagnostic counts and ratios | src/config_layer/crt_engine_v2.py:847 | UNVERIFIED; source registration only |
| FM-180 | journal_feature_zero_warning | diagnostic flags | src/runtime/backtest_v2.py:1394 | UNVERIFIED; source registration only |
| FM-181 | diagnostic_counterfactual_expansion | dimensionless diagnostic score and classification | src/config_layer/crt_engine_v2.py:588 | UNVERIFIED; source registration only |
| FM-182 | economic_position_admission | admission verdict and sizing | src/core/ultron_risk_gate.py:217 | UNVERIFIED; source registration only |
| FM-183 | bar_interval_admission | validation verdict | src/runtime/backtest_v2.py:4603 | UNVERIFIED; source registration only |
| FM-236 | base_risk_score | dimensionless score | src/config_layer/crt_engine_v2.py:217 | UNVERIFIED; source registration only |
| FM-237 | risk_score_components | component score record | src/config_layer/crt_engine_v2.py:2204 | UNVERIFIED; source registration only |
| FM-238 | retest_clock_score_decay | dimensionless factor | src/config_layer/crt_engine_v2.py:2188 | UNVERIFIED; source registration only |
| FM-239 | retest_quality_score | dimensionless score | src/config_layer/crt_engine_v2.py:2158 | UNVERIFIED; source registration only |

These declarations point to the original producer. No duplicate scalar, predicate or policy
implementation is introduced. Scoped outputs within one function retain different ids where their
meanings differ. Source fingerprints and the twelve-module decision surface are ratcheted by
validate_decision_chain_registry(), joined to the existing formula-registry CI test.

## REAL_KNOB identities

59 reviewed literal sites map to 52 groups; mirrored roles share one id.
Each threshold names its owning formula, current literal, unit and source fingerprint.
All search ranges remain null / UNDECLARED. Diagnostic, validation, legacy-helper and metadata
roles retain their L-G effect_scope; registration does not make them trading-search candidates.

| Knob group | Threshold id | Owning formula | Unit | Current value |
|---|---|---|---|---|
| engine.approval.double_sweep_bonus | FM-184 | FM-167 | score | 0.1 |
| engine.approval.off_session_penalty | FM-185 | FM-167 | score | 0.1 |
| engine.breakout.atr_saturation | FM-186 | FM-168 | ATR multiples | 3 |
| engine.breakout.atr_weight | FM-187 | FM-168 | weight | 0.5 |
| engine.breakout.body_weight | FM-188 | FM-168 | weight | 0.5 |
| engine.confirmation.displacement_scale | FM-189 | FM-156 | ATR multiples | 1.5 |
| engine.intent.breakout.body_min | FM-190 | SP-014 | body/range fraction | 0.6 |
| engine.intent.pullback.lower | FM-191 | SP-014 | fraction | 0.3 |
| engine.intent.pullback.recency | FM-192 | SP-014 | bars | 5 |
| engine.intent.pullback.upper | FM-193 | SP-014 | fraction | 0.7 |
| engine.sweep.base_score | FM-194 | FM-169 | score | 0.6 |
| engine.sweep.proximity_penalty_cap | FM-195 | FM-169 | score | 0.2 |
| engine.time_score.overlap_count | FM-196 | FM-170 | sessions | 2 |
| engine.trade.default_risk | FM-197 | FM-165 | capital fraction | 0.01 |
| engine.trade.risk_cap | FM-198 | FM-164 | capital fraction | 0.015 |
| engine.trade.risk_floor | FM-199 | FM-164 | capital fraction | 0.005 |
| engine.trade.risk_gain | FM-200 | FM-164 | capital fraction per score | 0.015 |
| gate.intent.breakout.body_weight | FM-201 | FM-171 | weight | 0.5 |
| gate.intent.breakout.displacement_scale | FM-202 | FM-171 | displacement/ATR ratio | 3 |
| gate.intent.breakout.displacement_weight | FM-203 | FM-171 | weight | 0.5 |
| gate.intent.pullback.depth_weight | FM-204 | FM-171 | weight | 0.6 |
| gate.intent.pullback.recency_scale | FM-205 | FM-171 | bars | 10 |
| gate.intent.pullback.recency_weight | FM-206 | FM-171 | weight | 0.4 |
| gate.intent.sweep.double_weight | FM-207 | FM-171 | weight | 0.5 |
| gate.intent.sweep.single_weight | FM-208 | FM-171 | weight | 0.5 |
| gate.liquidity.sweep_weight | FM-209 | FM-172 | weight | 0.5 |
| gate.liquidity.volume_saturation | FM-210 | FM-172 | volume/mean-volume ratio | 2 |
| gate.liquidity.volume_weight | FM-211 | FM-172 | weight | 0.5 |
| gate.structure.alignment_weight | FM-212 | FM-173 | weight | 0.6 |
| gate.structure.displacement_scale | FM-213 | FM-173 | displacement/ATR ratio | 3 |
| gate.structure.displacement_weight | FM-214 | FM-173 | weight | 0.4 |
| gate.volatility.decay_width | FM-215 | FM-174 | bar-range/ATR ratio | 2 |
| gate.volatility.peak | FM-216 | FM-174 | bar-range/ATR ratio | 1 |
| legacy_backtest.signal.long_cutoff | FM-217 | FM-175 | model score | 0.5 |
| legacy_backtest.signal.short_cutoff | FM-218 | FM-175 | model score | -0.5 |
| planner.entry.sweep_offset | FM-219 | FM-176 | ATR multiples | 0.1 |
| planner.intent.breakout.body_min | FM-220 | FM-177 | body/range fraction | 0.6 |
| planner.intent.pullback.lower | FM-221 | FM-177 | fraction | 0.3 |
| planner.intent.pullback.recency | FM-222 | FM-177 | bars | 5 |
| planner.intent.pullback.upper | FM-223 | FM-177 | fraction | 0.7 |
| telemetry.age_drift.notice | FM-224 | FM-178 | relative age difference | 0.1 |
| telemetry.age_drift.warning | FM-225 | FM-178 | relative age difference | 0.25 |
| telemetry.dwell.minimum_sample | FM-226 | FM-179 | episodes | 10 |
| telemetry.feature_zero.warning_divisor | FM-227 | FM-180 | divisor | 2 |
| telemetry.unbounded.median_multiplier | FM-228 | FM-179 | multiplier | 25 |
| telemetry.unbounded.p95_multiplier | FM-229 | FM-179 | multiplier | 3 |
| telemetry.would_expand.age_scale | FM-230 | FM-181 | bars | 3 |
| telemetry.would_expand.age_weight | FM-231 | FM-181 | weight | 0.3 |
| telemetry.would_expand.cutoff | FM-232 | FM-181 | score | 0.55 |
| telemetry.would_expand.remaining_weight | FM-233 | FM-181 | weight | 0.15 |
| ultron.stop.spread_multiplier | FM-234 | FM-182 | spread multiples | 2 |
| validation.bar_interval.minimum_share | FM-235 | FM-183 | interval fraction | 0.5 |

## Equality contract

build_decision_chain_contract() extends the existing module without altering vector MATCH/model-admission semantics.
check_decision_equivalence() requires all eleven behavior fields, current source-kind evidence,
and definition/producer-bound numeric evidence on the fixed synthetic fixture and the declared
XAUUSD slice. Source MATCH alone, numeric proof alone, missing characterization, stale hashes,
wrong fixtures/corpus/slice, nonfinite measurements and undeclared tolerance cannot yield EQUAL.
An actual numeric disagreement is DRIFT. Evidence envelopes are caller attestations; the gate
does not infer mathematical truth merely from a hash or registry membership.

## RR naming and handoff correction

The L-A prompt called min_rr_ratio another non-economic RR object. Source contradicts that:
src/core/ultron_risk_gate.py:306-323 already checks economic rr_ratio after spread/slippage tax.
That production key and calculation remain unchanged. The actual polarity collision was the
CandleCommitment rr_ratio output and runner self.rr / rr_result references; these now use
candle_polarity / candle_commitment names. The score calculation is unchanged. Optional cognitive snapshots and meta-engine input keywords now use candle_polarity_result as well; repository callers and tests are updated.
The trained rr_fusion configuration/module identifier remains a legacy model identifier,
explicitly separate from economic reward:risk; this task does not migrate its production configuration.

## Input-audit synchronization

L-B: reviewed additive ontology fingerprint; all original source proofs, scopes and measurements retained.
L-G: all 59 REAL_KNOB sites/52 groups and their source values remain unchanged.
L-E: its six NEEDS_ID outputs now have registered candidate ids and remain UNVERIFIED for equality.
Its authoritative census is not refreshed here; 85.5 remains open. Source projections are refreshed
for the legitimate naming/registration edits rather than weakening snapshot tests.

## Blocking replay parity

Input: D:/Tradelatest/data/mt5/XAUUSD_M15.csv, SHA-256
4d73f5cebe33ec91c5312340337eb62c2cf1f49060c91c42761bf631b26aba56.
4,013 rows, start bar 8624, end exclusive 2024-12-01. Both runs use the existing fresh-process
complete-engine worker with fixed incidental clock/UUID stamps; no event or ledger field is
removed, filtered or normalized. Both original artifact byte comparisons passed. BTCUSD DEFERRED.

| Artifact | Before SHA-256 | After SHA-256 |
|---|---|---|
| events | 2bdc3e8fc5db381ad18aae563aecb354f9748bd5fc009d18161d38c2e6ff015f | 2bdc3e8fc5db381ad18aae563aecb354f9748bd5fc009d18161d38c2e6ff015f |
| trades_csv | 11a9949838dd2f048dd377418f17ce38f2f955f64fa5a50daf108d6c777aa53d | 11a9949838dd2f048dd377418f17ce38f2f955f64fa5a50daf108d6c777aa53d |

## Validation and handoff

Baseline: 16 failed / 889 passed / 4 skipped in the actual L-A environment, not the handoff count of 17.
The exact failing test set is preserved in the temporary baseline log and compared in the completion manifest.
Final focused suite: **194 passed** (219.41s), including source/alias/proof gates, all new-id grounding,
the L-B real/synthetic proof replay, L-G coverage, existing feature semantics and context/lineage.
The final optional cognitive/meta path passed **26 tests** (6.62s), including the engine-to-snapshot
regression; a separate dual-gate check passed 4. The final L-E refresh passed all **7 checks** (71.68s).
The final full floor reported **16 failed / 890 passed / 4 skipped** (711.28s), exactly the baseline
failing test set: no new or resolved failures. All 22 declared code/config/test source hashes stayed unchanged
throughout the run. Construction validation executed its required tests: **152 passed, 2 failed**
(306.27s). Both failures are the pre-existing geometry-census freshness/adjudication checks;
there are no undeclared governed surfaces. The completion manifest records the exact failure sets
and source hashes. These final report/manifest updates only record the completed evidence.
No mechanical COMPLETE claim is made while required census checks remain red.

CURRENT_TASK: STORY-85.1 / L-A, implemented by Codex at user request.
FILES_CHANGED: ontology declarations; equality/ratchet extension; polarity references and tests;
compiler and generated context; affected input audits/topics; registration tests/report and manifests.
COMMANDS_RUN+OUTPUT / TESTS+OUTPUT: completion manifest and validation section.
DECLARATIONS / NEEDS_ID: every L-B follow-up, all 52 L-G groups and six L-E scalar outputs are registered.
PARITY: original XAUUSD events and trades.csv are BYTE_IDENTICAL; SHA-256 values above.
UNVERIFIED: all new declaration equality, cost basis, remaining occurrence proofs and after-tax production.
BLOCKED: pre-existing construction/census failures; canonical census refresh remains 85.5.
NEXT: review/integrate L-A; keep 85.8 held until registration integration is accepted.

---
📝 SESSION LOG ENTRY
Date: 2026-10-18
Topic: STORY-85.1 registration authority
Decision/Output: Registered decision quantities and 52 knob groups; added dual-proof gate and polarity naming repair; replay bytes unchanged.
Belief Update / ROI / Goal: Goal: one registered meaning per producer. Belief: registration is not equality. Knowledge ROI: explicit identities and guarded proofs. Action: preserve UNVERIFIED and compare the floor.
Open Questions: Existing floor failures, census proofs and cost basis.
Next Step: Integrate L-A after validation; then separately authorize the held 85.8 behavior fix.
---

Lane-specific ownership rules keep the session entry in this report; the unrelated D:/ working tree and queue are untouched.

The final replay after all optional consumer updates also matched the original artifact bytes. Its run record and original/after hashes are in the completion manifest.
