> **SUPERSEDED BY** [../../../multi_llm/design_cards/draft/DC-FM-GPU-02.md](../../../multi_llm/design_cards/draft/DC-FM-GPU-02.md) (GPU plan v2, 25–26 Nov 2026). This 3 Nov 2026 document is retained for history.
# GPU final phase and threshold-FM reuse review

In the v3 selected state-score equation profile, FM-196 overlap cardinality is fixed by the admitted calendar identity. Its presence among the broader 34 pending review candidates does not make it searchable in that profile. No threshold is search-enabled. See [equation workbook](fm_equation_finalization_workbook.md).

User direction, 03 Nov 2026: **design documentation only; GPU is the final phase; profitable zone ratio stays pending for discussion after the remaining work.** No GPU run, parameter sweep, training, production config or FM identity is changed.

## Field labels

The numeric seeds below are illustrative. A GPU-labelled field is a planned final-phase search/calculation field, not an already computed profitable value. Measurement parameters select a parameterized FM equation; strategy/model thresholds select a policy. Raw source fields stay terminal observations. Market measurement IDs do not become GPU-specific identities merely because a GPU evaluates them.

| Field | Related FMs | Illustrative seed | GPU role |
| --- | --- | --- | --- |
| parameters.values.ema_fast_span | FM-043 \| FM-030 | 9 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.ema_slow_span | FM-044 \| FM-030 | 21 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.atr_period | FM-041 \| FM-074 \| FM-030 \| FM-031 | 14 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.volume_ma_window | FM-062 | 20 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.minimum_ema_spread_atr | FM-030 | 0.1 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.minimum_recovery_momentum_atr | FM-031 | 0.05 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.minimum_body_ratio | FM-010 | 0.5 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.minimum_volume_ratio | FM-062 | 1.2 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.stop_atr_multiple | FM-074 \| FM-129 | 1.5 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.target_reward_risk | FM-129 | 2.0 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.max_holding_completed_bars | trade execution policy | 16 | GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING |
| parameters.values.max_entry_delay_bars | trade execution policy | 1 | FIXED_EXECUTION_CONTRACT |
| model.proposal.selection_threshold | FM-030 \| FM-031 \| FM-010 \| FM-062 \| FM-041 | 0.55 | GPU_FINAL_PHASE_MODEL_SELECTION_THRESHOLD_PENDING |

Search bounds, grids/samplers, budgets and objectives remain unassigned. Entry timing, account restrictions, source/clock admission and safety constraints are frozen prerequisites. Changes in EMA/ATR/volume windows require recomputation under the chosen parameterization, correct warmup and common evaluation coverage; they do not justify a duplicate raw FM ID. Never compare candidates using different accidental warmup windows or silently compress the timeline.

## Pending metric and final-phase sequence

**PENDING: profitable zone ratio equation, unit, denominator, zone definition and selection criterion.** The user deferred that discussion. No win-rate/profit-factor/expectancy definition is silently chosen. Existing cost, account and untouched-holdout requirements remain; speed and exhaustive numbering cannot establish an edge.

Finish the remaining scoped equation, dependency, threshold, consumer, source and label reviews first. Then discuss/freeze this metric, search domains, trial budget and holdout chronology. Only then execute the final GPU phase: batched admitted FM calculations → declared candidate evaluation → exact sequential execution/cost accounting → candidate selection on development data → independent held-out validation and evidence publication. Holdout observations must never generate or rank the massive development search.

The existing GPU exit prototype is not a general profitability engine. `src/research/gpu/exit_parity.py` handles a named confirmed-position CRT gross exit object; `cpu_reference.py` books money on CPU. Its current float64 touch tests and backend device reporting are useful boundaries, not proof that it implements this strategy's next-quote entry or net labels. A future GPU path must implement independently specified registered equations and decision boundaries; historical output/hash parity is not the acceptance criterion. Record actual hardware, dtype, kernels and candidate counts; no CPU execution labelled GPU.

## All 52 threshold-specific FMs: where they belong

| IDs | Count | Existing role | Proposed treatment |
| --- | --- | --- | --- |
| FM-184..196 | 13 | Engine scores and intent classification | Final-phase review candidates; preserve owning score/intent equation |
| FM-197..200 | 4 | Account sizing/default/linear risk branches | Fixed account-risk review; do not optimize missing-score/default risk |
| FM-201..216 | 16 | Gate intent/liquidity/structure/volatility scores | Final-phase review candidates; coupled weight/scale constraints |
| FM-217..218 | 2 | Signed legacy signal route | Compatibility/binding review; not new-model probability thresholds |
| FM-219..223 | 5 | Planner entry and intent policy | Final-phase review candidates only for the matching execution/reference object |
| FM-224..233 | 10 | Telemetry, including retired FM-227 | Diagnostics only; retired role excluded |
| FM-234 | 1 | Minimum stop versus spread safety | Fixed safety constraint |
| FM-235 | 1 | Bar-interval data admission | Fixed data-integrity constraint |

There are 34 **review candidates**, not 34 authorized tuning axes; six fixed risk/data roles, two legacy roles, nine diagnostic roles and one retired role. Every existing ontology search_range is null. An identity or finite domain is not a grid, calibration result or search permit. Any eventual parameter override must reach the actual owning calculation through canonical configuration/parameter injection; a GPU candidate that never changes the consuming rule is not a real trial.

| Important distinction | Correct reuse boundary |
|---|---|
| FM-190 / FM-220 versus new body minimum | Both existing IDs classify breakout intent in specific engine/planner rules. The new EMA recovery body filter consumes FM-010; it must have its own matching policy role. Equal units or a candidate numeric .5/.6 do not make these threshold identities interchangeable. |
| FM-210 versus FM-062 minimum | FM-210 saturates a liquidity score at a volume ratio; the new candidate's V>=v_min is a filter. Reuse FM-062 as measurement; do not rename the saturation parameter into a filter. |
| FM-191/193 versus FM-221/223 | Engine thresholds use displacement_retrace fraction; planner thresholds use absolute-ATR EMA distance. Same .3/.7 numbers do not mean the same quantity. |
| FM-232 versus model .55 | FM-232 labels counterfactual would_expand telemetry. The model cutoff acts on a different target/score. No reuse based on numeric equality. |
| FM-217/218 versus model probability | Signed legacy signal cutoffs are not a [0,1] positive-net probability rule. Current code uses +/- toy_signal_threshold while the threshold contract config_binding is null; document reconciliation before reuse. |
| FM-197..200 defaults/fallbacks | Current default and no-score/linear risk branches are account-governance review items. Do not tune them into apparent profitability, use them to fill missing model scores or quietly fix production during design review. |
| FM-227 | Retired diagnostic divisor; no reactivation or search. |

Thresholds and observed FMs have different jobs. Reuse a threshold ID only when owner/role, equation, input identity, units, reference/timing, boundary and constraints match. The new strategy may need newly registered **policy roles** if no matching role exists; this is different from adding duplicate market-measurement IDs. Registration remains a later authorized implementation task.

## Per-ID source-bound review

Declared values and active-file values below are source/config observations, not a claim of actual loaded activation or optimal parameters. The CSV records domains, exact source expressions, current source hashes, coupled constraints and pending reuse issues.

| FM | Parameter role | Declared value | Named static value | Owner | Existing consumer | Planned treatment |
| --- | --- | --- | --- | --- | --- | --- |
| FM-184 | engine.approval.double_sweep_bonus | 0.1 | 0.1 | FM-167 | src/config_layer/crt_engine_v2.py::UltronRiskEngine.approve | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-185 | engine.approval.off_session_penalty | 0.1 | 0.1 | FM-167 | src/config_layer/crt_engine_v2.py::UltronRiskEngine.approve | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-186 | engine.breakout.atr_saturation | 3 | 3 | FM-168 | src/config_layer/crt_engine_v2.py::UltronRiskEngine.score_breakout | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-187 | engine.breakout.atr_weight | 0.5 | 0.5 | FM-168 | src/config_layer/crt_engine_v2.py::UltronRiskEngine.score_breakout | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-188 | engine.breakout.body_weight | 0.5 | 0.5 | FM-168 | src/config_layer/crt_engine_v2.py::UltronRiskEngine.score_breakout | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-189 | engine.confirmation.displacement_scale | 1.5 | 1.5 | FM-156 | src/config_layer/crt_engine_v2.py::UltronRiskEngine.compute_soft_confirmation | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-190 | engine.intent.breakout.body_min | 0.6 | 0.6 | SP-014 | src/config_layer/crt_engine_v2.py::ExecutionEngine._derive_trade_intent | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-191 | engine.intent.pullback.lower | 0.3 | 0.3 | SP-014 | src/config_layer/crt_engine_v2.py::ExecutionEngine._derive_trade_intent | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-192 | engine.intent.pullback.recency | 5 | 5 | SP-014 | src/config_layer/crt_engine_v2.py::ExecutionEngine._derive_trade_intent | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-193 | engine.intent.pullback.upper | 0.7 | 0.7 | SP-014 | src/config_layer/crt_engine_v2.py::ExecutionEngine._derive_trade_intent | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-194 | engine.sweep.base_score | 0.6 | 0.6 | FM-169 | src/config_layer/crt_engine_v2.py::UltronRiskEngine.score_sweep | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-195 | engine.sweep.proximity_penalty_cap | 0.2 | 0.2 | FM-169 | src/config_layer/crt_engine_v2.py::UltronRiskEngine.score_sweep | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-196 | engine.time_score.overlap_count | 2 | 2 | FM-170 | src/config_layer/crt_engine_v2.py::UltronRiskEngine.score_time | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-197 | engine.trade.default_risk | 0.01 | 0.01 | FM-165 | src/config_layer/crt_engine_v2.py::Trade | CONSTRAINT_FIXED_NOT_GPU_PROFIT_SEARCH |
| FM-198 | engine.trade.risk_cap | 0.015 | 0.015 | FM-164 | src/config_layer/crt_engine_v2.py::ExecutionEngine.build_trade | CONSTRAINT_FIXED_NOT_GPU_PROFIT_SEARCH |
| FM-199 | engine.trade.risk_floor | 0.005 | 0.005 | FM-164 | src/config_layer/crt_engine_v2.py::ExecutionEngine.build_trade | CONSTRAINT_FIXED_NOT_GPU_PROFIT_SEARCH |
| FM-200 | engine.trade.risk_gain | 0.015 | 0.015 | FM-164 | src/config_layer/crt_engine_v2.py::ExecutionEngine.build_trade | CONSTRAINT_FIXED_NOT_GPU_PROFIT_SEARCH |
| FM-201 | gate.intent.breakout.body_weight | 0.5 | 0.5 | FM-171 | src/core/gate_intelligence.py::GateIntelligence._intent_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-202 | gate.intent.breakout.displacement_scale | 3 | 3.0 | FM-171 | src/core/gate_intelligence.py::GateIntelligence._intent_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-203 | gate.intent.breakout.displacement_weight | 0.5 | 0.5 | FM-171 | src/core/gate_intelligence.py::GateIntelligence._intent_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-204 | gate.intent.pullback.depth_weight | 0.6 | 0.6 | FM-171 | src/core/gate_intelligence.py::GateIntelligence._intent_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-205 | gate.intent.pullback.recency_scale | 10 | 10.0 | FM-171 | src/core/gate_intelligence.py::GateIntelligence._intent_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-206 | gate.intent.pullback.recency_weight | 0.4 | 0.4 | FM-171 | src/core/gate_intelligence.py::GateIntelligence._intent_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-207 | gate.intent.sweep.double_weight | 0.5 | 0.5 | FM-171 | src/core/gate_intelligence.py::GateIntelligence._intent_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-208 | gate.intent.sweep.single_weight | 0.5 | 0.5 | FM-171 | src/core/gate_intelligence.py::GateIntelligence._intent_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-209 | gate.liquidity.sweep_weight | 0.5 | 0.5 | FM-172 | src/core/gate_intelligence.py::GateIntelligence._liquidity_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-210 | gate.liquidity.volume_saturation | 2 | 2.0 | FM-172 | src/core/gate_intelligence.py::GateIntelligence._liquidity_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-211 | gate.liquidity.volume_weight | 0.5 | 0.5 | FM-172 | src/core/gate_intelligence.py::GateIntelligence._liquidity_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-212 | gate.structure.alignment_weight | 0.6 | 0.6 | FM-173 | src/core/gate_intelligence.py::GateIntelligence._structure_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-213 | gate.structure.displacement_scale | 3 | 3.0 | FM-173 | src/core/gate_intelligence.py::GateIntelligence._structure_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-214 | gate.structure.displacement_weight | 0.4 | 0.4 | FM-173 | src/core/gate_intelligence.py::GateIntelligence._structure_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-215 | gate.volatility.decay_width | 2 | 2.0 | FM-174 | src/core/gate_intelligence.py::GateIntelligence._vol_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-216 | gate.volatility.peak | 1 | 1.0 | FM-174 | src/core/gate_intelligence.py::GateIntelligence._vol_score | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-217 | legacy_backtest.signal.long_cutoff | 0.5 | 0.5 | FM-175 | src/runtime/backtest_v2.py::run_backtest | LEGACY_COMPATIBILITY_REVIEW_NOT_NEW_MODEL_THRESHOLD |
| FM-218 | legacy_backtest.signal.short_cutoff | -0.5 | -0.5 | FM-175 | src/runtime/backtest_v2.py::run_backtest | LEGACY_COMPATIBILITY_REVIEW_NOT_NEW_MODEL_THRESHOLD |
| FM-219 | planner.entry.sweep_offset | 0.1 | 0.1 | FM-176 | src/config_layer/execution_planner.py::ExecutionPlannerV1_2._compute_entry | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-220 | planner.intent.breakout.body_min | 0.6 | 0.6 | FM-177 | src/config_layer/execution_planner.py::ExecutionPlannerV1_2._derive_intent | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-221 | planner.intent.pullback.lower | 0.3 | 0.3 | FM-177 | src/config_layer/execution_planner.py::ExecutionPlannerV1_2._derive_intent | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-222 | planner.intent.pullback.recency | 5 | 5 | FM-177 | src/config_layer/execution_planner.py::ExecutionPlannerV1_2._derive_intent | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-223 | planner.intent.pullback.upper | 0.7 | 0.7 | FM-177 | src/config_layer/execution_planner.py::ExecutionPlannerV1_2._derive_intent | GPU_FINAL_PHASE_REVIEW_CANDIDATE_ONLY |
| FM-224 | telemetry.age_drift.notice | 0.1 | 0.1 | FM-178 | src/config_layer/crt_engine_v2.py::TelemetryCollector.on_expansion_ended | DIAGNOSTIC_NOT_GPU_PROFIT_TARGET |
| FM-225 | telemetry.age_drift.warning | 0.25 | 0.25 | FM-178 | src/config_layer/crt_engine_v2.py::TelemetryCollector.on_expansion_ended | DIAGNOSTIC_NOT_GPU_PROFIT_TARGET |
| FM-226 | telemetry.dwell.minimum_sample | 10 | 10 | FM-179 | src/config_layer/crt_engine_v2.py::TelemetryCollector.flush | DIAGNOSTIC_NOT_GPU_PROFIT_TARGET |
| FM-227 | telemetry.feature_zero.warning_divisor | 2 | None | FM-180 | src/runtime/backtest_v2.py::TradeJournal.to_csv_rows | RETIRED_EXCLUDED |
| FM-228 | telemetry.unbounded.median_multiplier | 25 | 25 | FM-179 | src/config_layer/crt_engine_v2.py::TelemetryCollector.flush | DIAGNOSTIC_NOT_GPU_PROFIT_TARGET |
| FM-229 | telemetry.unbounded.p95_multiplier | 3 | 3 | FM-179 | src/config_layer/crt_engine_v2.py::TelemetryCollector.flush | DIAGNOSTIC_NOT_GPU_PROFIT_TARGET |
| FM-230 | telemetry.would_expand.age_scale | 3 | 3 | FM-181 | src/config_layer/crt_engine_v2.py::TelemetryCollector.on_reset | DIAGNOSTIC_NOT_GPU_PROFIT_TARGET |
| FM-231 | telemetry.would_expand.age_weight | 0.3 | 0.3 | FM-181 | src/config_layer/crt_engine_v2.py::TelemetryCollector.on_reset | DIAGNOSTIC_NOT_GPU_PROFIT_TARGET |
| FM-232 | telemetry.would_expand.cutoff | 0.55 | 0.55 | FM-181 | src/config_layer/crt_engine_v2.py::TelemetryCollector.on_reset | DIAGNOSTIC_NOT_GPU_PROFIT_TARGET |
| FM-233 | telemetry.would_expand.remaining_weight | 0.15 | 0.15 | FM-181 | src/config_layer/crt_engine_v2.py::TelemetryCollector.on_reset | DIAGNOSTIC_NOT_GPU_PROFIT_TARGET |
| FM-234 | ultron.stop.spread_multiplier | 2 | 2 | FM-182 | src/core/ultron_risk_gate.py::UltronRiskGate.evaluate | CONSTRAINT_FIXED_NOT_GPU_PROFIT_SEARCH |
| FM-235 | validation.bar_interval.minimum_share | 0.5 | 0.5 | FM-183 | src/runtime/backtest_v2.py::_validate_gap_reset_vs_bar_size | CONSTRAINT_FIXED_NOT_GPU_PROFIT_SEARCH |

[52-row reuse matrix](fm_threshold_reuse_review.csv) · [Current source inspection](fm_threshold_source_inspection.json) · [GPU field ownership](fm_gpu_field_ownership.csv) · [Final-phase pending contract](fm_gpu_final_phase.json)

Ordered bounds must remain ordered; normalized score-weight groups must sum to one; counts must be integral and all values finite/in-domain. Do not sweep the 52 independently without these coupled constraints. Raw terminal inputs, observed feature values, measurement parameters, decision thresholds, cost terms and risk/data guards remain separate. No semantic certification or profitability conclusion follows from this review.
