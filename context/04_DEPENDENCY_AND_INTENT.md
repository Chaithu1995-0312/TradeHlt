# 04 · Dependency & Intent

> **GENERATED — do not edit by hand.** Regenerate with `python scripts/context/build_context.py` (the `Compile` trigger).
>
> A *derived view*, not a source of truth (MULTI_LLM_PROTOCOL.md §2: Shared Context is never authoritative on conflict). Edit the source, then re-Compile.
>
> **Sources:** docs/intent, configs/formulas/market_ontology.yaml, src/research/trade_trace/trade_trace.schema.json


## Intent contracts (docs/intent/)

- `000_governance.md` — Domain Contract: Governance
- `100_execution.md` — Domain Contract: Execution
- `200_risk.md` — Domain Contract: Risk
- `300_memory.md` — Domain Contract: Memory
- `400_research.md` — Domain Contract: Research
- `500_agent.md` — Domain Contract: Agent
- `900_preservation.md` — Domain Contract: Preservation (Truth Maintenance)

## Dependency & flow maps (authoritative — load on demand, not inlined)

- `docs/architecture/code-map.generated.md` — module dependency map
- `docs/architecture/signal-flow.md` — candle→order end-to-end flow
- `docs/architecture/service-boundary-map.md` — service contracts
- `docs/architecture/citation-map.generated.md` — symbol → citing docs


## Decision-chain identity registry

Registration and equality are separate. EQUAL is scoped to the cited dual proof.
Unverified quantities do not acquire a proof through this digest.

| Step | Identity | Unit | Verdict | Producer |
|---|---|---|---|---|
| Range | SEM-011 | price envelope | EQUAL | src/config_layer/m15_structural_range.py::from_child_window |
| Sweep | SP-001 | boolean | EQUAL | src/structure/predicates.py::<module> |
| Displacement | SP-002 | boolean | EQUAL | src/structure/predicates.py::directional_impulse |
| Expansion | SP-013 | boolean and optional price distances | UNVERIFIED | src/config_layer/expansion_geometry.py::evaluate_displacement_to_expansion |
| Retest | SP-003 | boolean and depth prices | EQUAL | src/config_layer/retest_geometry.py::evaluate_retest_geometry |
| Reset | SP-012 | boolean and reason | UNVERIFIED | src/config_layer/reset_geometry.py::evaluate_retrace_extension |
| Confirmation | FM-243 | boolean, reason, dimensionless score | UNVERIFIED | src/config_layer/crt_engine_v2.py::UltronRiskEngine.approve_with_soft_conf |
| Intent | SP-014 | categorical intent | UNVERIFIED | src/config_layer/crt_engine_v2.py::ExecutionEngine._derive_trade_intent |
| Stop | FM-244 | price or absence | UNVERIFIED | src/config_layer/crt_engine_v2.py::ExecutionEngine.stop_price |
| Targets | FM-245 | price pair | UNVERIFIED | src/config_layer/crt_engine_v2.py::ExecutionEngine.build_trade |
| Trail | FM-246 | price | UNVERIFIED | src/config_layer/crt_engine_v2.py::ExecutionEngine.update_trade |
| RR | FM-248 | dimensionless reward/risk | UNVERIFIED | src/config_layer/crt_engine_v2.py::Trade.risk_reward_tp1 |
| Size | FM-249 | broker lots or absence | UNVERIFIED | src/core/position_sizing.py::size_trade_lots |
| Cost | SEM-015 | round-trip price per unit | UNVERIFIED | src/execution/primitives/costs.py::ComponentCostModel.cost_price |
| P&L | FM-247 | price per unit | UNVERIFIED | src/config_layer/crt_engine_v2.py::ExecutionEngine.update_trade |

## Registered threshold catalog

All search ranges remain UNDECLARED. No grid is authorized.

| Knob group | Identity | Owning formula | Unit | Current value |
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
| planner.intent.pullback.lower | FM-221 | FM-177 | absolute ATR multiples of EMA distance | 0.3 |
| planner.intent.pullback.recency | FM-222 | FM-177 | bars | 5 |
| planner.intent.pullback.upper | FM-223 | FM-177 | absolute ATR multiples of EMA distance | 0.7 |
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

## Trade trace schema

Source: src/research/trade_trace/trade_trace.schema.json

Fields: account_id, capital_base_inr, checks_json, config_binding, config_context_json, contract_size, direction, economic_claims_allowed, entry_fill, entry_raw, entry_semantics, evidence, exit_fill, exit_reason, identity_status, instrument, intent, lot_step, lots, measurement_basis_json, missing, partial_fill, pnl_after_tax_inr, pnl_gross_inr, pnl_net_inr, r_multiple, risk_capital_inr, risk_distance, round_trip_cost_inr, rr_tp1, rr_tp2, run_id, schema_version, setup_ids, sl_anchor, sl_price, source_digests, source_events_json, source_manifest_json, source_row_json, tax_inr, tp1_price, tp2_policy, tp2_price, trade_allocation_inr, trade_id

REPORTED values and registry membership do not certify semantic equality or source identity.
