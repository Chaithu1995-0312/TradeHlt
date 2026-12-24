# FM words linked to the main equation - 2026-12-24

Point-in-time map for the active config `v2_htfcrt_throughput_tau55_sess59_wick_firm_balance_2026_11` at commit `077af652` plus the FM-349 to FM-359 entries. It describes the code and changes no behaviour.
Catalogue: `configs/formulas/market_ontology.yaml`. Every FM word with its formula is in `fm-equation-links-2026-12-24.csv`.

`FM` = formula, `SP` = structure rule, `SEM` = named market object. All three come from the same catalogue.

**All 47 terms have an id.** The 11 that had none were registered on 2026-12-24 as FM-349 to FM-359.

## 1. Equation term to FM

| Step | Term | Linked id | Meaning |
|---|---|---|---|
| Inputs | O, H, L, C | FM-085 `open`, FM-086 `high`, FM-087 `low`, FM-088 `close` | candle prices |
| Inputs | A (ATR14) | FM-074 `atr_absolute`, FM-040 `true_range` | average candle size in price; FM-040 is one candle's true range |
| Inputs | candle range, body, body ratio | FM-002 `candle_range`, FM-001 `body_size`, FM-010 `body_ratio` | H-L, abs(C-O), body/range |
| Inputs | h, l, midpoint (M15 range) | SEM-011 | highest high and lowest low of the range candles |
| 1. H4 filter | candle 2 sweep | SP-001, SP-011 | H4 candle takes one side and closes back inside |
| 1. H4 filter | candle 3 confirmation | SP-002, SP-011 | H4 candle closes away from the sweep |
| 1. H4 filter | trade allowed if bias is 0 or equals d | FM-349 `crt_parent_bias_gate` | refuses a trade against the H4 bias |
| 2. Setup | sweep | SP-001 | M15 candle takes h or l and closes back inside |
| 2. Setup | displacement: direction | SP-002 | closes away from the sweep |
| 2. Setup | displacement: size and age | SP-015 | body, body ratio, range and 40-candle limit |
| 2. Setup | expansion | SP-013, FM-240 `expansion_distance` | closes at least 0.3 ATR past the displacement close |
| 2. Setup | retest band | SP-003 | returns near h or l, not too deep |
| 2. Setup | displacement not too large | FM-028 `displacement_atr_ratio` | (D high - D low)/ATR, at most 2 |
| 2. Setup | retest reference | SP-017 | measures from the swept range edge |
| 2. Setup | reset | SP-012, SP-016, FM-241 `reset_extension_level` | cancels a failed or overextended setup |
| 3. Quality | sweep score | FM-169 `sweep_quality_score`, FM-194 `threshold__engine__sweep__base_score`, FM-195 `threshold__engine__sweep__proximity_penalty_cap` | 0.6 less an overshoot penalty |
| 3. Quality | breakout score | FM-168 `breakout_quality_score`, FM-186 `threshold__engine__breakout__atr_saturation`, FM-187 `threshold__engine__breakout__atr_weight`, FM-188 `threshold__engine__breakout__body_weight` | displacement body and range |
| 3. Quality | retest score | FM-239 `retest_quality_score` | shallower retest scores higher |
| 3. Quality | time score | FM-170 `session_time_score`, FM-196 `threshold__engine__time_score__overlap_count` | number of open sessions |
| 3. Quality | decay | FM-238 `retest_clock_score_decay`, FM-070 `candles_since_retest_state` | score fades with candles since the retest |
| 3. Quality | G | FM-236 `base_risk_score`, FM-237 `risk_score_components` | weighted sum of the four scores times decay |
| 3. Quality | body part | FM-155 `confirmation_body_component` | body ratio/0.6 |
| 3. Quality | momentum part | FM-157 `confirmation_momentum_component`, FM-043 `ema_fast`, FM-044 `ema_slow` | (EMA9 - EMA21)/ATR in the trade direction |
| 3. Quality | distance part | FM-158 `confirmation_distance_component` | fades as price leaves the range edge |
| 3. Quality | displacement part | FM-156 `confirmation_displacement_component`, FM-189 `threshold__engine__confirmation__displacement_scale` | displacement body/(1.5 ATR) |
| 3. Quality | Q | FM-242 `soft_confirmation` | the four parts plus the weak-link term |
| 3. Quality | S = G^0.7 x Q^0.3 >= 0.30 | FM-243 `confirmation_approval` | approval score |
| 4. Location | buy at or below, sell at or above the midpoint | FM-350 `crt_entry_location_gate` | uses the SEM-011 midpoint; compares it with the entry |
| 4. Location | London or New York only | FM-351 `crt_session_admission_gate` | window ends are included; FM-052 is a separate session word read by the features |
| 5. Trade plan | entry = approval close | FM-088 `close` | the price has an FM; the entry choice is concept TRS-04, not an FM |
| 5. Trade plan | stop (backtest) | FM-244 `engine_stop` | beyond the sweep wick by 0.2 ATR |
| 5. Trade plan | stop (live path) | FM-166 `live_current_candle_levels` | beyond the current candle by 0.2 ATR |
| 5. Trade plan | target | FM-245 `engine_targets` | 2 x the stop distance |
| 5. Trade plan | trade type (sets the unused first target) | SP-014, FM-190 `threshold__engine__intent__breakout__body_min`, FM-191 `threshold__engine__intent__pullback__lower`, FM-192 `threshold__engine__intent__pullback__recency`, FM-193 `threshold__engine__intent__pullback__upper`, FM-096 `displacement_retrace_signed`, FM-028 `displacement_atr_ratio`, FM-010 `body_ratio`, FM-031 `momentum_score_atr`, FM-091 `sweep_detected_e01`, FM-092 `double_sweep_e01`, FM-093 `candles_since_sweep_e01` | breakout, pullback, liquidity sweep or reversal |
| 6. Votes | market type | FM-298 `engine_runner_regime`, FM-030 `ema_spread_atr`, FM-031 `momentum_score_atr`, FM-024 `volatility_ratio` | trend, range or neutral |
| 6. Votes | breakout vote (recorded only) | FM-299 `engine_runner_breakout_vote`, FM-030 `ema_spread_atr`, FM-031 `momentum_score_atr`, FM-054 `trend_bias` | does not refuse trades |
| 6. Votes | trap vote (recorded only) | FM-300 `engine_runner_trap_vote`, FM-091 `sweep_detected_e01`, FM-020 `disp_strength`, FM-054 `trend_bias` | does not refuse trades |
| 6. Votes | CRT vote score | FM-352 `crt_vote_score` | inputs FM-091, FM-092, FM-010, FM-020, FM-095, FM-093 |
| 6. Votes | EMA momentum vote score | FM-353 `ema_momentum_kernel_score` | inputs FM-043, FM-044, FM-031 |
| 6. Votes | zone vote score | FM-354 `zone_cluster_vote_score` | score of the nearest zones; the zone table is missing from this PC |
| 6. Votes | candle close vote | FM-163 `candle_polarity_score`, FM-161 `fraction_above_close`, FM-162 `fraction_below_close` | how near the close is to the high or low |
| 6. Votes | strategy consensus vote | FM-355 `strategy_consensus_vote` | mean score of the agreeing strategies |
| 6. Votes | F, weighted vote total | FM-356 `fusion_weighted_score` | weights depend on the market type |
| 7. Disagreement | opposite directions refuse the trade | FM-357 `fusion_direction_conflict` | cannot fire on the current runner: only the zone vote carries a direction |
| 7. Disagreement | P, variance penalty | FM-358 `convergence_variance_penalty` | lowers F when the four scores differ, after 10 outcomes |
| 8. Decision | F >= 0.60, momentum vote >= 0.40 | FM-359 `final_decision_admission` | limits on F and the momentum vote; also covers the configured 0.55 threshold |
| 8. Decision | lot size | FM-249 `broker_lot_size` | rounded down to the lot step |

## 2. The 11 new words

They describe code that already runs. Registration changed no behaviour.

| ID | Word | Formula | Code |
|---|---|---|---|
| FM-349 | `crt_parent_bias_gate` | pass = (not parent_crt.enabled) or bP = 0 or bP = d | `src/config_layer/crt_engine_v2.py:4211` |
| FM-350 | `crt_entry_location_gate` | pass = d * (E - (h + l) / 2) <= 0 | `src/config_layer/crt_engine_v2.py:4211` |
| FM-351 | `crt_session_admission_gate` | pass = session_label(t) in allowed_sessions | `src/config_layer/crt_engine_v2.py:4211` |
| FM-352 | `crt_vote_score` | s_crt = round(w1*a + w2*b + w3*c + w4*e, 4); a = 0 without a sweep, 1 for a double sweep, else sweep_single_score; b = breakout_body_weight*min(body_ratio,1) + breakout_disp_weight*min(disp_strength/breakout_disp_cap,1); c = exp(-(retest_depth-retest_center)^2/retest_variance); e = exp(-time_decay_lambda*candles_since_sweep) | `src/engines/scoring_engine.py:37` |
| FM-353 | `ema_momentum_kernel_score` | x = ((ema_fast - ema_slow)/ema_slow + tanh(momentum_score))/2; s_kernel = round(exp(-(x - mu)^2/(2*sigma^2)), 4) | `src/engines/ema_momentum_kernel.py:357` |
| FM-354 | `zone_cluster_vote_score` | with z_i the finite top_scores clipped to [0,1] and n >= cluster_min_n: s_zone = 0 if max(z) - min(z) > cluster_spread_max else clip(sum(z_i^2)/sum(z_i), 0, 1); with fewer scores: s_zone = the best zone score | `src/engines/zone_cluster_score.py:27` |
| FM-355 | `strategy_consensus_vote` | s_cons = min(1, sum(w_i*score_i)/sum(w_i)) over the strategies on the side with more votes; unavailable if the number of signals < min_signal_strategies or agreeing/signals < min_agreement_ratio | `src/strategies/strategy_orchestrator.py:309` |
| FM-356 | `fusion_weighted_score` | F0 = clip(sum(w_i*s_i)/sum(w_i), 0, 1) over crt, kernel, zone, candle close and consensus | `src/core/fusion_engine.py:336` |
| FM-357 | `fusion_direction_conflict` | conflict = any(dir_i > 0) and any(dir_i < 0) over crt, kernel, zone and candle close; under the conservative policy conflict sets F = 0 | `src/core/fusion_engine.py:336` |
| FM-358 | `convergence_variance_penalty` | P = sig(var(sig(s_i; sig_k, sig_t)); penalty_sig_k, penalty_sig_t); F = clip(F0*(1 - P), 0, 1); sig(v; k, t) = 1/(1 + exp(-k*(v - t))) | `src/core/convergence_controller.py:176` |
| FM-359 | `final_decision_admission` | execute = zone_ok and F >= tau and s_kernel >= p_win_threshold and (1 - F) <= weak_component_threshold | `src/core/decision_engine.py:138` |

The separate `fusion_min_score` check (F at least 0.25) and the pass-through market-type vote still have no id of their own.

## 3. Same word, two meanings

- **EMA fast / slow:** the quality score uses FM-043 and FM-044, which are 9 and 21 candles. The `ema_fast: 2` and `ema_slow: 5` settings under `crt_engine` are not the ones it reads.
- **Retest depth:** the setup measures distance from the range edge (SP-003). The CRT vote uses FM-095, the distance from EMA fast in ATRs.
- **Sweep:** the setup uses the M15 range edge (SP-001). The votes use FM-091, a sweep of a swing level on the entry candle.
- **CRT score:** the approval score S (FM-243) and the CRT vote score are different numbers.
- **Stop:** the backtest uses the sweep wick (`backtest.sl_anchor = sweep_extreme`, FM-244). The live path uses the current candle (`execution_planner.live_sl_anchor = current_bar`, FM-166). Backtest results therefore do not describe the live stop.
- **ATR:** the equation uses price ATR (FM-074). FM-041 is the same ATR divided by the close.

The M15 range starts from 16 candles. When it is rebuilt later, the code uses the last 14.

## 4. FM words by group

| Group | Count |
|---|---|
| NOT NAMED - market word | 141 |
| IN EQUATION | 70 |
| SETTING | 36 |
| OTHER | 32 |
| RAW BROKER FIELD | 31 |
| RETIRED | 17 |
| UNDER A LINKED FM | 5 |

### Market words not named in the equation

No equation term names these words directly. Some can still reach it through the zone vote, which compares a whole feature vector, or through the strategy vote. Those two paths were not traced word by word.

The heading is the step each word could be tested in. It is a suggestion, not a link in the code.

**Retest or approval candle shape** (38): FM-003 `upper_wick`, FM-004 `lower_wick`, FM-005 `total_wick`, FM-013 `body_to_total_wick_ratio`, FM-071 `body_commitment`, FM-103 `upper_wick_ratio`, FM-104 `lower_wick_ratio`, FM-105 `pin_lower`, FM-106 `pin_upper`, FM-107 `hammer`, FM-108 `shooting_star`, FM-109 `doji_material`, FM-110 `dragonfly_doji`, FM-111 `gravestone_doji`, FM-112 `engulfing_bull`, FM-113 `engulfing_bear`, FM-114 `inside_bar`, FM-115 `compression_ratio`, FM-116 `rejection_intensity_signed`, FM-117 `rejection_intensity_lower`, FM-118 `engulfing_strength`, FM-119 `rejection_intensity_upper`, FM-120 `morning_star`, FM-124 `rejection_bull_present`, FM-125 `rejection_bear_present`, FM-126 `rejection_bull_distance`, FM-127 `rejection_bear_distance`, FM-128 `wait_for_next_candle`, FM-143 `rejection_support`, FM-144 `pattern_evidence_score`, FM-260 `rejection_bull_distance_direct_atr`, FM-261 `rejection_bear_distance_direct_atr`, FM-315 `body_size_atr`, FM-316 `candle_range_atr`, FM-317 `upper_wick_atr`, FM-318 `lower_wick_atr`, FM-319 `total_wick_atr`, FM-320 `true_range_atr`

**Swings and structure (sweep, H4 agreement)** (37): FM-055 `higher_high`, FM-056 `lower_low`, FM-057 `break_of_structure`, FM-058 `liquidity_sweep`, FM-059 `sweep_detected`, FM-060 `double_sweep`, FM-061 `retest_flag`, FM-065 `candles_since_sweep`, FM-066 `last_swing_high_price`, FM-067 `last_swing_low_price`, FM-069 `displacement_flag`, FM-083 `change_of_character`, FM-121 `higher_low`, FM-122 `lower_high`, FM-123 `sideways`, FM-140 `nearest_active_swing_high_level`, FM-141 `nearest_active_swing_low_level`, FM-296 `sweep_upper_overshoot`, FM-297 `sweep_lower_overshoot`, FM-304 `higher_high_sequence`, FM-305 `lower_low_sequence`, FM-306 `structure_break_event`, FM-307 `structure_bias`, FM-308 `break_of_structure_event`, FM-309 `change_of_character_structure`, FM-310 `level_retest_flag`, FM-311 `retest_depth_level`, FM-314 `sideways_range_bound`, FM-323 `sweep_upper_overshoot_atr`, FM-324 `sweep_lower_overshoot_atr`, FM-330 `last_swing_high_distance_atr`, FM-331 `last_swing_low_distance_atr`, FM-332 `nearest_active_swing_high_distance_atr`, FM-333 `nearest_active_swing_low_distance_atr`, FM-337 `lifecycle_event_age_bars`, FM-338 `lifecycle_invalidation_distance_atr`, FM-339 `parent_child_direction_agreement`

**Zones and levels (retest location, room to target)** (32): FM-025 `liquidity_distance`, FM-026 `liquidity_proximity_score`, FM-075 `order_block_distance`, FM-076 `fvg_distance`, FM-077 `breaker_distance`, FM-078 `mitigation_block_distance`, FM-079 `pdh_distance`, FM-080 `pdl_distance`, FM-081 `eqh_distance`, FM-082 `eql_distance`, FM-097 `order_block_present`, FM-098 `fvg_present`, FM-099 `breaker_present`, FM-100 `mitigation_block_present`, FM-101 `eqh_present`, FM-102 `eql_present`, FM-142 `active_zone_bounds`, FM-145 `zone_proximity`, FM-149 `pdh_level`, FM-150 `pdl_level`, FM-151 `eqh_level`, FM-152 `eql_level`, FM-252 `order_block_distance_direct_atr`, FM-253 `fvg_distance_direct_atr`, FM-254 `breaker_distance_direct_atr`, FM-255 `mitigation_block_distance_direct_atr`, FM-256 `pdh_distance_direct_atr`, FM-257 `pdl_distance_direct_atr`, FM-258 `eqh_distance_direct_atr`, FM-259 `eql_distance_direct_atr`, FM-312 `mitigation_block_failure_swing_distance`, FM-313 `mitigation_block_failure_swing_present`

**Trend and momentum (approval)** (19): FM-022 `ema_spread`, FM-023 `momentum_score`, FM-042 `rsi_14`, FM-047 `macd_line`, FM-048 `macd_signal`, FM-049 `macd_hist_raw`, FM-053 `macd_hist_z`, FM-064 `ma_slope_z`, FM-068 `rsi_state`, FM-073 `momentum_magnitude`, FM-084 `ma_slope_raw`, FM-147 `bb_upper`, FM-148 `bb_lower`, FM-321 `macd_line_atr`, FM-322 `macd_signal_atr`, FM-326 `ema_fast_distance_atr`, FM-327 `ema_slow_distance_atr`, FM-328 `bb_upper_distance_atr`, FM-329 `bb_lower_distance_atr`

**Volatility and volume (displacement)** (6): FM-050 `volatility_regime`, FM-062 `volume_ratio`, FM-063 `volume_spike`, FM-072 `atr_magnitude`, FM-089 `volume`, FM-159 `volume_range_proxy_ratio`

**Time and cost (entry)** (9): FM-051 `hour_of_day`, FM-052 `session`, FM-146 `quote_spread_fraction`, FM-285 `spread_price`, FM-288 `bar_spread_points`, FM-325 `spread_price_atr`, FM-334 `bar_spread_atr`, FM-335 `research_entry_cost_r`, FM-336 `research_bars_before_rollover`

## 5. What was checked

Random-input comparison of the FM formula with the running code, no mismatch: FM-168, FM-169, FM-170, FM-238, FM-239 and FM-242 (400 cases each); FM-163, FM-298, FM-299 and FM-300 (2,000 cases each).
The other links were matched by reading the code, the catalogue and `docs/architecture/execution_state_equation.md`. FM-349 to FM-359 are tested against the code in `tests/features/test_equation_gap_formulas.py`.
