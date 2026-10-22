# Divergence Branches: build audit log

Every rebuild or republish of <https://claude.ai/artifact/AZnzfViBRctbrFARiCdBrt> gets one row:
what was re-measured, what was carried over, and what moved. User decisions are not recorded here.
They live in the page's `branches/<id>` docs and their `log` subcollections. The page shows the same
trail in its "Audit trail" section.

| Date | Page version | Steps run (README #) | Carried over | Result |
|---|---|---|---|---|
| 2026-10-14 | early versions | 1–8, 8b, 8c | — | First build; H4 clock declared `mt5_icmarkets_xau`; resolver timeout branch (bba3e5ed). Picks: `h4-clock` = adopt_branch, `rsi_14-wilder` = research |
| 2026-10-15 | 1792006090-934b | 8a + render | — | Candle geometry group added (3 of 3 exact). A registration refresh (FM-130..139 raw-ATR distances + session/time aliases) was hand-added to `docs/artifacts/2026-10-14_divergence-branches.html` only, not published |
| 2026-10-21 | 14 (1792521255-ff7c) | 1–8b, 9 | 8c CRT resolver (it runs the full M15 corpus, and the user rule is no full-corpus runs); `crt_state_resolved` + `state_orders` copied from the 10-15 JSON | 61/61 re-measured features: numbers identical to the previous build, only consumer-file `refs` lists changed. Tiles unchanged (open 18 / follow 12 / closed 18). The 10-15 registration block was merged and published. Pre-rebuild outputs archived in `results/archive/divergence_2026-10-20_pre/`. Working tree had uncommitted additive `src/features` edits from other sessions (research registry, optional `mt5_tick_count`); no measured slot affected |
| 2026-10-21 (2) | 15 | 8c (patched copy in the session scratchpad: M15 sliced to 2026-01-01..2026-04-30, 7,631 bars) + 9 | — | Resolver re-checked after 99470875 (continuous EXPANSION entry on) + Combined CRT B0–B2. Timeout branch `>=` vs `>`: 0 bars differ on H4 and the M15 slice, so it stays closed. **Not resolved in code**: `crt_state_resolver.py _check_expired` still uses `>=` (declared `ge_legacy_research`); engine + both construction profiles use `gt_engine`. M15 EXPANSION 17% of slice vs 6% on the pre-flip full run. Page branch `retest-to-swept-level` is also unresolved: B0 records the pipeline retest as a different quantity (concept_contracts.yaml MKT-Z06 divergences, disposition RECORDED) |

## Fix sweep 2026-10-21 (user: "these all are bugs, no parity now, parity after clean-up")

Working tree only, nothing committed. Each row: what changed, the equation, where. Parity and
page re-measure are deliberately NOT done yet; they come after the test clean-up.

| # | Fix | Equation after | Code |
|---|---|---|---|
| X1 | Resolver EXPANSION expiry = engine rule | `expired = (age > 495) OR (hours > 124)` via `crt_transition_ops.expansion_ttl_exceeded(boundary=gt_engine)` | `features/crt_state_resolver.py _check_expired`; `crt_state_identity.yaml` token `gt_engine`, resolver constructor_id `4287ff44…` → `f7e60cd7…` |
| X2 | No silent UTC day on an untagged frame | `calendar = arg ?? calendar_for_instrument(df.attrs["instrument"])`, else **raise** | `features/feature_pipeline.py __init__`; live paper feeder now tags `frame.attrs["instrument"] = symbol` (`runtime/live_rail_feeder.py`) |
| X3 | Strict swing pivots (MKT-L01) | `pivot_high[j] = high[j] > max(high[j−k..j+k] \ {j})`, mirror for low | `feature_pipeline.compute_structure_liquidity`, `causal_structure._centered_flags`, `smc/_geometry.detect_causal_swings` + `collect_causal_swings` |
| X4 | Break = transition (MKT-E02) → order block / breaker / mitigation on the FIRST break | `event[i] ⇔ pos[i] ∈ {+1,−1} ∧ pos[i] ≠ pos[i−1]` | `smc/order_block._find_break_events` (shared by OB, breaker, mitigation) |
| X5 | Liquidity distance to ACTIVE levels only (MKT-E01/L01) | `d = min(|c − U*|, |c − L*|) / (atr·c)`, `U*`,`L*` = nearest active swing levels after bar i−1 (FM-140/141 book); BOS level dropped | `feature_pipeline.compute_liquidity_distance`, live twin `causal_structure.causal_structure_series` |
| X6 | Rejection block ends on a close beyond the wick (MKT-E07 analogy) + strict swing | bear dead ⇔ ∃ later `close > high_w`; bull dead ⇔ ∃ later `close < low_w` | `smc/rejection.find_live_rejection_blocks` |
| A1 | Per-account selection | `K = accounts[active_account].total_capital_inr` (strict; `active_account: "B"` added to the 17 configs that declare `accounts`; archives fail closed) | `core/position_sizing.AccountRules` |
| A2 | Stop budget from `max_sl_fraction_of_trade`, replaces risk_pct / risk_percent | `I = 0.1·K`, `SL_max = 0.3·I = 0.03·K`; `lots = floor((SL_max/84)/|E−S|/contract)` | backtest `BacktestConfig` (initial_capital, risk_pct_per_trade no longer read), `UltronRiskGate(account_rules=…)` (no account → reject; `max_risk_per_trade_pct`, trade `risk_percent` retired), live hook, paper rail, `strategies/base_strategy`, `governance/portfolio_validation`, research `ExecutionPlanAdapter` |
| A3 | Net target judged on the selected account | `net ≥ 0.3·0.1·K` with K from A1 (Ultron) | `ultron_risk_gate.py` Check 8 |
| A4 | Stale value | `inout.risk.risk_per_trade_pct: 0.5 → 0.3` (user: "0.3 for now"; no reader in src/) | active config |

Not fixed in this sweep: SMC window 100 (a lifecycle-based zone book is a redesign, not a
one-line change; `_find_break_events` is O(w²) per bar); retest_depth and FVG fill (no
contract rule yet); the HH/LL family mix and the half-CHoCH branch.

Known side effects to settle in clean-up: `UltronRiskGateWrapper` regime scaling of
`risk_percent` no longer changes the size (Ultron reads the account budget);
`backtest.use_compounding: true` still scales the budget by current capital, while the account
rule fixes K at the starting capital.

Tests red after the sweep (expected, fixtures assume the old behaviour): 33
`test_ultron_risk_gate.py`, 1 `test_ultron_wrapper.py`, 4 `test_net_target_rule.py` (no
`account_rules` passed), 6 `test_fc1a_swing_causal.py` + 4 `test_fc1a_swing_oracle_parity.py`
(untagged frames now raise). `test_crt_state_identity.py` 73/73 green after the id update.

## Test cases to repair in the single clean-up pass (recorded 2026-10-21, 48 red)

| Group | Count | Cause | Repair |
|---|---|---|---|
| `test_fc1a_swing_causal.py` | 6 | frame has no instrument tag; X2 raises | tag frames / `calendar=UTC_CALENDAR`; then re-check expected values against strict pivots (X3) |
| `test_fc1a_swing_oracle_parity.py` | 4 | same | same; the oracle itself must use the strict pivot rule |
| `test_net_target_rule.py` | 4 (`gate_approves…`, `gate_rejects…`, `gate_fails_closed_without_take_profit_2`, `gate_without_a_policy_is_unchanged`) | gate built without `account_rules` | pass `AccountRules` |
| `test_ultron_risk_gate.py` | 33 | same; plus old sizing numbers (`position_size_*`, `reject_size_below_broker_min_lot`, `reject_position_size_zero_from_zero_balance`), the retired per-trade cap (`exposure_risk_capped_at_per_trade_max`, `exposure_cap_allows_capped_risk`) and the removed required key (`missing_required_config_key_raises[max_risk_per_trade_pct]`) | shared account fixture; recompute lots from `SL_max = 0.3·0.1·K`; rewrite the 3 cap/key tests |
| `test_ultron_wrapper.py` | 1 (`missing_risk_percent_forwarded_unscaled_and_real_gate_rejects`) | `risk_percent` no longer a required trade key | assert the new contract |

Order: account fixture (groups 2–5) → frame tagging (groups 1) → expected-value review → parity.

## Strategy-vs-schema check 2026-10-21 (observation only; nothing fixed)

Source: S1–S6, S9, S10 `compute()` read from `src/strategies/`; real vector from `FeaturePipeline`
on XAUUSD M15 2026-04-01..04-20. Caller: `runtime/backtest_v2.py:4014-4029` builds
`_feat_dict = {name: vector[i]}` and then sets `_feat_dict["atr"] = engine.state.atr_abs`.

| # | Defect (CONFIRMED on the real vector / by calling the code) | Equation |
|---|---|---|
| S-1 | The backtest caller passes a price-unit ATR as `atr`; `BaseStrategy._atr_price` multiplies by close again (F-115 fix assumed the relative feature) | `_atr_price({"atr":5.0}, 2600) = 13000` (should be 5.0); relative `5/2600` gives 5.0 |
| S-2 | `trend_bias` is numeric, strategies compare to strings | vector value `-1.0 / 1.0`; `str(-1.0).lower() == "bullish"` is never true (S1, S2, S3, S4, S7, S8, S9) |
| S-3 | `swing_high` / `swing_low` are 0/1 flags in the vector, S3/S5/S10 use them as prices | distinct values `{0.0, 1.0}`; `close > swing_high + A·m` compares a price to ≈1 |
| S-4 | `volatility_regime` is an int tercile, S5 compares to `"TRENDING"` | vector value `2.0`; the S5 block never fires |
| S-5 | `break_of_structure` is signed, `bool()` accepts −1 (S1, S3) | vector value `-1.0` → `bool(-1.0) = True` |

Scope: strategy consensus weight is 0.0 (F-115), so no decision effect today. Out-of-schema keys the
strategies read: `bb_upper bb_lower rejection_wick is_inside_bar zone_strength spread_pct pattern_score`.
S7 and S8 not yet extracted.

## Decisions recorded 2026-10-21 (user), to be implemented in the single fix pass

| # | Decision | Scope / equation | Status |
|---|---|---|---|
| D-1 | S-1: fix at the CALLER, and align the whole codebase: **one keyword, one meaning** | `atr` ≡ FM-041 close-relative (`atr_14_raw / close`) everywhere; price-unit ATR is only ever keyed `atr_abs` (FM-074 `atr_absolute = atr·close`). Same rule for every duplicated name below | RECORDED, not implemented |
| D-2 | Continue: S7 and S8 extracted; S-2..S-5 fixed by making consumers read the schema's values | strategies stop comparing numeric slots to text | RECORDED, not implemented |
| D-3 | Add schema slots for the strategy keys that have none | schema 9.0 → 10.0 through the SCHEMA_EVOLUTION_CONTRACT; each slot gets an ontology formula first (no local math) | RECORDED, definitions pending (below) |

### D-1 inventory: places where one keyword carries two meanings (read from code, not yet changed)

| Keyword | Meaning A (schema) | Meaning B (found) | Sites |
|---|---|---|---|
| `atr` | close-relative, FM-041 | PRICE units `state.atr_abs` | `runtime/backtest_v2.py:4022` (strategy caller), `config_layer/crt_engine_v2.py:848, 1139, 2364, 2446, 1403, 1509`, `runtime/crt_baseline_trace.py:208`; `bitnet/encoders.py:166` maps `atr_abs` onto `atr`; `config_layer/execution_planner.py:506` literal 2.0 |
| `trend_bias` | numeric ±1/0 (`TREND_MAP`) | text "bullish"/"bearish"/"neutral" | strategies S1,S2,S3,S4,S7,S8,S9; `uat/uat_runner.py:451,495`; `feature_schema.py:32` declares type `str` |
| `swing_high`, `swing_low` | 0/1 pivot flag (FM-045/046) | price (last swing price) | S3, S5, S10; `features/crt_feature_builder.py:183` writes `float(state["swing_high"])` |
| `volatility_regime` | int tercile 0/1/2 (FM-050) | text "TRENDING" | S5 |
| `break_of_structure` | signed −1/0/+1 | boolean | S1, S3, S7 via `bool()` |
| `session` | ordinal 0..4 (`SESSION_MAP`) | text label | S1 f-string key, engine `state.active_range.session` |

Convention to apply: a numeric schema slot keeps its number; a price gets a `*_price` name (the pipeline
already has `last_swing_high_price`), a label gets a `*_label` name or is decoded at the one boundary.

### D-3 inventory: strategy keys with no schema slot

| Key | Used by | Existing source in code | Definition needed from user |
|---|---|---|---|
| `bb_upper`, `bb_lower` | S2 | pipeline columns `bb_upper/bb_lower` exist (price units, `bb_period`/`bb_std` in config), not in the vector | slot form: price vs ATR-relative distance |
| `rejection_wick` | S2, S5 | none as a bool; schema has `rejection_intensity_*` (FM-116/117/119) | which slot/threshold stands for it |
| `is_inside_bar` | S2 | schema slot `inside_bar` (65) exists | map name only |
| `zone_strength` | S5, S7 | only `engine_runner.py:688` from ZoneGate input | needs a formula |
| `pattern_score` | S9 | none | needs a formula |
| `spread_pct` | S6, S7 | none; the OHLCV corpus has no spread column (`dataset_integrity.py:516`) | needs a data source (MT5 spread) or removal |

## Strategy extraction, complete (S1–S10)

S7 news sentiment:
```
veto: volatility_ratio ≥ news_vol_ratio  ∨  spread_pct > max_spread
BUY ⇔ trend=bullish ∧ zone_strength ≥ zone_min;  SELL ⇔ trend=bearish ∧ zone_strength ≥ zone_min
conf = 0.55 + 0.15·[trend_strength_z>0.7] + 0.10·[momentum >0.3 BUY | <−0.3 SELL] + 0.10·bos + 0.05·[volume_ratio>1.2]
score = min(zone_strength·trend_strength_z, 1) if trend_strength_z>0 else zone_strength ;  intent PULLBACK
```
S8 ML ensemble:
```
ensemble = bitnet_weight·bitnet({body_ratio,retest_depth,disp_strength,atr,candles_since_sweep,double_sweep}) + feature_weight·feature_score
feature_score = Σ w_i·s_i,  s = {|rsi−50|/50, min(|momentum|,1), macd_hist_z, volume_ratio, trend_strength_z}
trade ⇔ ensemble ≥ min_score ∧ vote_signal ≠ None ;  conf = 0.50 + 0.50·ensemble ;  score = ensemble
```

## Strategy → schema usage, 2026-10-21 (source-read, `features.get`/`features[...]`)

Slots read by at least one strategy: 25 of 79 (all 10 read `atr` through `_atr_price`). Per strategy: S1 5, S2 3, S3 11,
S4 6, S5 4, S6 6, S7 6, S8 12, S9 3, S10 11. Not read by any strategy: 54. Consensus weight
(`fusion_engine.weight_strategy_consensus`) = 0.0, so none of it reaches a decision today.

## Single-pass implementation 2026-10-21 (user: "go as per recommendations")

Working tree only, nothing committed. Parity NOT run (user: after the bug clean-up).

| # | Change | Where |
|---|---|---|
| I-1 | D-1 caller fix: the strategy input keeps the schema's close-relative `atr` (the override with price-unit `state.atr_abs` is removed); swing PRICES delivered under `last_swing_high_price` / `last_swing_low_price` (FM-066/067) from the enriched frame, kept out of `_resolver_extra_arrays` (that dict is hashed into the run binding and is the resolver supply set) into `_strategy_swing_arrays` | `runtime/backtest_v2.py` |
| I-2 | D-1 one keyword one meaning inside strategies: `BaseStrategy._trend()` / `_bos()` read the numeric slots (a text `trend_bias` raises, never read as neutral); S1–S4, S7–S9 use them; S3/S5/S10 read swing prices from `last_swing_*_price`; S5 compares the `volatility_regime` tercile to config `block_volatility_regime` (2) instead of the text "TRENDING"; S2 reads slot `inside_bar` | `strategies/base_strategy.py`, `s01..s10` |
| I-3 | S1 direction made explicit: BUY needs `bos = +1` (or a sweep), SELL `bos = −1`, where `bool()` used to accept either sign | `s01_crt_wrapper.py` |
| I-4 | S11–S15 registered: classes, `strategy_engine.s11..s15` config (strict), `strategy_orchestrator.enabled_strategies`, `_STRATEGY_CLASSES`, `VALID_STRATEGY_IDS`, intent-builder families; shared `BaseStrategy._finalize()` and `load_strategy_cfg()` | `strategies/s11_zone_retest.py … s15_structure_momentum.py` |
| I-5 | Account rules in tests: `UltronRiskGate` zero/negative balance still rejects `position_size_zero` | `core/ultron_risk_gate.py` |
| I-6 | Parameter values for S11–S15 are DRAFT (no evidence; Authority Ladder: consensus weight stays 0.0) | production configs |

Test clean-up: `test_ultron_risk_gate.py` (33 → 67 pass; 3 tests rewritten for the account budget; +`test_no_account_rules_fails_closed`), `test_net_target_rule.py`, `test_ultron_wrapper.py` (1 rewritten: the wrapper's regime pre-scaling of `risk_percent` no longer changes the real gate's size), `test_fc1a_swing_*` (UTC calendar stated explicitly; no expected values changed by strict pivots), `test_strategy_orchestrator.py` (+`src/uat/uat_runner.py` fixtures) moved to schema-typed values. New `tests/test_strategies_s11_s15.py` (43 tests) incl. a coverage invariant: S11–S15 read exactly 48 slots, only `inside_bar` shared with S1–S10.

Not done (needs your definitions): D-3 schema slots for `bb_upper/bb_lower`, `rejection_wick`, `zone_strength`, `pattern_score`, `spread_pct` (no formula/source); S2/S5/S7/S9 still read those off-schema keys. Distance slots carry no zone side, so S11 uses the trend slot as the side.

### Verification of the single pass (2026-10-21, no parity yet)

| Run | Result |
|---|---|
| Related test files (47 files + 2 semantics files: strategies, sizing, features, resolver, live rail, Ultron, SMC) | 792 passed, 2 failed |
| Governance floor (`check_governance_invariants.py --all`) before the last test repairs | 926 passed, 20 failed, 5 errors |

Floor reds that were MINE and are repaired: `test_candle_math` (1), `test_timeframe_guards` (2), `test_derived_math` (5 errors) — untagged frames now raise (X2), tests state `UTC_CALENDAR`; `test_absence` and `test_audit_event_vs_condition` — their premise "a flat book confirms swings" is exactly the recorded MKT-L01 divergence that strict pivots (X3) removed, rewritten with one real peak/trough.

Floor reds NOT from this pass (other sessions' uncommitted work, left alone, 13):
`representation_registry v6-v10`, `terminal_reason_map`, `semantics/trading` x3 and `semantics/execution` (the `crt_engine:Trade.opened_at` `entry_semantics` domain), `doc_citations` (active_models.yaml:55 -> crt_engine_v2.py:3744 drifted), `session_log` x2 (entries without Open Questions; 234 entries over the cap, rotation due), `model_paths_literals` x3 (`src/retrieval/truth_tier.py`), `findings_export`, `corpus_read_lint` and `aggregation_authority` (`tools/btc_chart`, `tools/h4_long_holdout`, `tools/feature_audit/ohlcv_data.py`).

The 2 related-run failures are also not from this pass: `test_feature_contract_v1::test_change_contracts_drafted` (another session changed a contract status to IMPLEMENTED) and `test_live_rail_feeder::test_as_trade_data_has_all_required_keys_and_48_canonical` (pins 48 dims; the schema is 79).

Extra fix found by the tests: the live rail feeder now sends timestamps as UTC without a zone (the pipeline contract) and tags frames with the rail's symbol.

## Strategies from the unused FM ids, 2026-10-21 (user: "define new strategies out of unused ones ... or update current")

| # | Change | FM ids used | Equation |
|---|---|---|---|
| U-1 | S14 updated: the pattern bar ARMS, the next contiguous bar confirms | FM-128 `wait_for_next_candle` | `+1 ⇔ armed_long ∧ contiguous ∧ close>open`; entry = confirming close; gap / missing time = expire |
| U-2 | S15 updated: magnitude bands | FM-071 `body_commitment`, FM-072 `atr_magnitude`, FM-073 `momentum_magnitude` | `band(body_ratio) ≥ 1 ∧ band(pct(|mom|, last 200)) ≥ 1 ∧ band(pct(atr, last 200)) ≥ 1` (ontology band edges, `MagnitudeStateEncoder`) |
| U-3 | S16 new: structural target | FM-134..139 (raw ATR distance = atanh of the tanh slot), FM-129 `reward_risk_bracket` | `d* = min raw_x > 0` on the target side (pdh/eqh/bear rejection for BUY); `sl = c − 1·A`, `tp = c + d*·A`; trade ⇔ trend agrees ∧ `|tp−c|/|c−sl| ≥ 3` |
| U-4 | S17 new: active range | FM-140/141 nearest untaken swing levels, FM-129 | `pos = (c−L*)/(U*−L*)`; BUY ⇔ pos ≤ 0.25 ∧ bull bar ∧ trend ≥ 0, `sl = L* − 0.2A`, `tp = U*`; mirror SELL; `rr ≥ 2` |
| U-5 | `BaseStrategy`: `_finalize(sl=, tp=)` for structural targets, `_contiguous()`, `_magnitude_code()` | — | — |
| U-6 | Callers supply the inputs: backtest candle dict carries `timestamp`, FM-140/141 computed once (`nearest_active_levels`) into `_strategy_swing_arrays`; live hook candle carries `timestamp` (S17 gets no levels live → NO_TRADE) | — | — |
| U-7 | Bugs found by the smoke run and fixed: S8 `_vote_signal` still compared the text trend (TypeError on every bar); S4 `z = spread / atr` divided a price by the close-relative atr (D-1) → `z = spread / (atr·close)` | — | — |

Not used, on purpose: FM-090..095 and FM-030 carry the same values the active config already writes into the
consumed slots (duplicates, no new information); FM-130..133 raw distances carry no zone side.

Smoke (observation only, XAUUSD M15 2026-03..04, 3,879 bars, all 17 strategies, no parity):
signals S1 218, S3 143, S5 639, S6 575, S8 2,236, S9 1,062, S10 69, S11 549, S12 487, S13 59, S14 226, S15 506,
S16 351, S17 30; S2 / S7 0 (they need off-schema `bb_*` / `zone_strength`, D-3 pending); S4 0 — by construction:
`trend_bias = sign(ema spread)` and the trend filter blocks exactly the side z signals (definition issue, not fixed).
Tests: `test_strategies_s11_s15.py` 63 pass (S16/S17 added; S14 two-bar; S15 warm-up); orchestrator/sizing 118 pass.

## Strategy context + S2/S4/S5/S7/S9 migration, 2026-10-21 (user: "go as per recommendations, keep S9 and S14 separate")

Registered first (ontology, `validate_registry() == []`), one producer, then consumers.

| FM | Name | Equation | Producer |
|---|---|---|---|
| FM-142 | `active_zone_bounds` | per kind ∈ {order_block, fvg, breaker, mitigation_block, rejection_bull, rejection_bear}: `side` +1 support / −1 resistance / 0 none, `high`/`low` price (NaN none) — the zones the SMC finders already report, same window and break events | `FeaturePipeline` SMC loop → `features.strategy_context.active_zone_bounds` (18 non-vector columns) |
| FM-143 | `rejection_support` | BUY: `pin_lower ∨ hammer`; SELL: `pin_upper ∨ shooting_star` | `strategy_context` |
| FM-144 | `pattern_evidence_score` | `max_p∈side(d) w_p·flag_p`, weights `strategy_context.pattern_weights` (version v1, each in [0,1]); evidence, not a win probability | `strategy_context` |
| FM-145 | `zone_proximity` | `max_z: side_z = d  clip(1 − dist(ref, [low_z, high_z]) / (r·ATR_price), 0, 1)`, dist 0 inside, 0 no zone, None when context missing; `r = strategy_context.zone_proximity_radius_atr` (1.0) | `strategy_context` |
| FM-146 | `quote_spread_fraction` | `(ask − bid) / ((ask + bid)/2)`, fraction; None without a valid quote | `strategy_context` (live hook: from request `bid`/`ask` only) |
| — | pass-through | `bb_upper`/`bb_lower` (pipeline `μₙ ± kσₙ`), `last_swing_*_price` (FM-066/067), FM-140/141 | `strategy_context.context_arrays` / `context_for_row` |

One producer, three callers: backtest caller (`_strategy_swing_arrays = context_arrays(...)`), strategy
back-tester (`_row_to_features` = schema values + context; constants `pattern_score 0.5`, `zone_strength 0.5`,
`spread_pct 0.0001`, the trend/regime labels, swing price under `swing_high`, `rejection_wick`, `is_inside_bar`
all removed), live hook (FM-146 from a quote; zone/band/level context not available live → those strategies NO_TRADE).

| Strategy | New definition |
|---|---|
| S2 | bands from the context (missing → NO_TRADE); bonus only for FM-143 rejection on the trade's side |
| S4 | `ema_spread_atr = (ema_fast − ema_slow)/ATR_price`; SELL ⇔ `> spread_atr_entry` and contracting vs the previous contiguous bar; BUY mirrored; `trend_filter` and `z_exit_threshold` removed; config `z_entry_threshold` → `spread_atr_entry` |
| S5 | FM-145 proximity at the candidate grid level (missing → NO_TRADE); FM-143 rejection on the trade's side |
| S7 | FM-145 proximity at the candidate entry, `zone_strength_min` → `zone_proximity_min`; FM-146 spread required (missing → NO_TRADE, never 0) |
| S9 | FM-144 on the canonical flags; BUY ⇔ score_BUY ≥ `min_pattern_score` and > score_SELL (tie = no trade); private raw-candle detector removed; `hammer_wick_mult`/`engulf_body_mult` → `min_pattern_score` 0.6. Kept separate from S14 (same-bar weighted vs next-candle confirmed) |

Configs: top-level `strategy_context` section added (24 configs; hash-neutral), S4/S7/S9 keys renamed as above.
Smoke (XAUUSD M15 2026-03..04, 3,879 bars, no parity): S2 9 (was 0), S4 27 (was 0), S7 0 (no quote in the
corpus, by design), S9 890 (was 1,062 on its private detector); no errors. Pipeline time 17 s → 24 s (zone bounds).
Tests: `tests/test_strategy_context.py` 16 new; strategies/orchestrator/governance-adapter 152 pass; registry/lint/
ontology-parity 54 pass. Left red, not from this change: `test_feature_lineage::test_lineage_declared_consumers_resolve`
(hour_of_day consumer `s06_scalping`, another session's ontology edit), `test_feature_spec_schema` coverage pin
(48 vs 79), `test_fm_ownership_matrix` (generated matrix stale for many FMs incl. pre-existing ones).

## No hardcodes / no defaults in the strategy layer, 2026-10-21 (user)

Scope: `src/strategies/s01..s17`, `base_strategy.py`, `features/strategy_context.py`, the strategy back-tester
adapter and the UAT fixture. Every behavioral number is now a config key (strict `require_all`, no fallback);
every `features.get(key, default)` is a strict read `BaseStrategy._x(features, key)` that raises
`MissingStrategyInput` (the orchestrator / back-tester then record no signal for that strategy on that bar).
Optional-by-nature context (swing prices before the first confirmed swing, bands, zones, levels, quote spread)
is a presence check → NO_TRADE, never a value.

New config keys (all 24 production configs that carry the section; DRAFT values = the former literals, so
behaviour is unchanged except where a default was hiding a missing input):

| Section | Keys |
|---|---|
| s01_crt | pullback_retest_depth_min |
| s02_mean_reversion | base_confidence, rsi_extreme_low/high, rsi_extreme_step, rejection_step, low_volume_ratio, low_volume_step, inside_bar_step |
| s03_breakout | base_confidence, disp_strength_min, disp_step, momentum_min, momentum_step, structure_step, ema_step, score_without_displacement |
| s04_stat_arb | base_confidence, excess_step, excess_cap, rsi_confirm_buy/sell, rsi_step, momentum_confirm, momentum_step, score_scale |
| s05_grid | min_grid_step_atr, base_confidence, zone_proximity_threshold, zone_step, low_volume_ratio, low_volume_step, rejection_step |
| s06_scalping | max_volatility_ratio, base_confidence, cross_step, body_ratio_min, body_step, volume_ratio_min, volume_step, score_scale |
| s07_news_sentiment | base_confidence, trend_strength_min, trend_step, momentum_min, momentum_step, bos_step, volume_ratio_min, volume_step |
| s08_ml_ensemble | conf_base, conf_scale, volume_score_scale, macd_atr_scale, rsi_vote_buy/sell |
| s09_pattern_recog | trend_step, momentum_min, momentum_step, volume_ratio_min, volume_step |
| s10_trap | base_confidence, liquidity_sweep_step, disp_step, double_sweep_step, volume_ratio_min, volume_step |
| s14 / s16 / s17 | score_scale / score_rr_scale / score_rr_scale |
| strategy_context | roi_fill_fraction_min/max, legacy_lot_step, legacy_max_lots |

Kept in code on purpose — STRUCTURAL (§6.5: identities, not tunables): RSI midpoint/scale 50 (S2 score,
S8 rsi_score), grid midpoint n_levels/2 (S5), a MACD sign change needs 2 bars (S6), 1e-9 float guard on lot
steps, INR rounding to 2 decimals, ×100 for percent, the FX pip convention (JPY 100 / others 10,000), the
bid/ask mid (a+b)/2, `len(_ZONES)` as S11's normaliser.

Behaviour change exposed by removing a default: S6 read a missing spread as 0.0 and so always passed its
spread veto; it now needs a real quote (FM-146) like S7 → 0 signals in the OHLCV-only backtest.
Smoke (same 2-month slice): every other strategy's signal count identical to before; no errors; strategy
time 12 s → 8 s (context config cached). Tests: 211 (strategy / orchestrator / context / sizing / back-tester /
UAT / live-rail) pass.

## Repo-wide config-first rule, 2026-10-21 (user: "apply repo-wide, start with the census count")

Gate: `behavior_census.py --inline / --check-inline / --write-baseline` + `tests/test_hardcode_ratchet.py`, shrink-only baseline
`docs/governance/hardcode_baseline.json`. Scope: all `src/` except `research` (sealed constants) and `uat`. A literal is structural only
with `# structural: <reason>`; a zero-value `.get` default on a result/protocol dict is structural, on a feature/input dict it is debt.
Debt 1,515 (first count) -> 800 after the neutral-default rule + batches below. Helpers: `strict_config.tunables`, `declared_input`,
`config_layer/conventions.neutral_score`.
Done: strategies (0), scoring_engine, gate_intelligence, execution_planner (before/after outputs identical on 2,232 gate + 558 planner + 2,320 scoring cases),
engine_runner, fusion_engine, convergence_controller, crt_gaussian_scorer, collector, portfolio_validation, config_validator.
Left (tier 1, ~400): backtest_v2 39, crt_engine_v2 37, hierarchical_meta_fusion 32, tradenet_meta_engine 29, rr_trained 12, feature_monitor 11, live_engine_hook 9, others;
then tier 2 (models/training) and tier 3 (tooling). Signature defaults are not yet counted.

### Batch 4-5 (2026-10-21): debt 764 -> 633

- `feature_monitor`: missing features skip the sample instead of reading 0. `rr_trained`: `rr_model.calibration_buckets` / `ml_rr_scale` strict keys, math identities marked structural. `live_engine_hook`: ordinals / flag midpoints marked, probability fallback = `neutral_score()`.
- `hierarchical_meta_fusion` -> new top-level `hmf_fusion` section (weights, state score table, neutral, defaults, P1-P5 penalties, convergence). Before/after outputs identical on 400 random cases. Only configs that carry a top-level `cognitive_layer` (v1, v3) got it; the HTF configs have the bus off.
- `tradenet_meta_engine` -> `tradenet_meta_blend` section (blend + allocation weights, tier cut-offs, neutral priors, timeout) in 28 configs; the timeout test now patches `engine._p`.
- `backtest_v2` -> `backtest_telemetry` section (bar minutes, git probe timeout, progress cadence, reject-log cap, rolling window, correlation floor, top-N, modal share, toy threshold, default pip). Percentile levels, report width and calendar identities are marked structural. `bar_minutes` is still a single value, not read from the corpus (Timeframe SSOT item).
- Pre-existing, not from this work: `test_crt_engine_is_nested_not_flattened` (`displacement_origin_kill_enabled` differs), `test_backtest_bitnet_console_encoding` (missing `data/EURUSD_M15.csv`).
- Left: crt_engine_v2 37, others in tier 1, then tiers 2 and 3.

### Batch 6 (2026-10-21, options 2 + 3): debt 633 -> see baseline

- `crt_engine_v2` (option 2): telemetry / diagnostic literals marked `# structural:` with a reason (37 -> 26). The 26 left are behavioural (risk floor/band, intent thresholds, 0.5 partial fraction, sweep/breakout score weights) and wait for the parity phase because they need `CRTConfig` keys + a rehash.
- `crt_state_resolver`: the five lifecycle booleans/minutes and `expansion_atr_is_relative` are now strict reads (all declared in `market_crt_states.yaml`); zero-identity `.get` marked structural. 204 resolver / parity tests pass; the 6 `test_crt_threshold_authority_census` reds are identical with the change reverted (CRTConfig field count 49 vs pinned 45 = other session's WIP).
- `market_state_cluster_engine` -> new `market_state_scoring` section in 28 configs (the existing `market_state_cluster` section in v1/v3 was left alone). Output identical on 1,200 random classifications (two cooldowns).
- `live_engine` left as is: its soft defaults are documented as deliberate for standalone construction (EPIC-84 KEPT).

### Batch 7 (2026-10-21): analytics / search

- `sl_tp_comparator`: its private copy of the planner's intent classifier no longer carries literals - `derive_intent_from_features(features, direction, cfg)` reads the same five planner keys (`INTENT_CFG_KEYS`, copied from `planner_config_from_production` at run time) and strict feature reads; `_COMP_DEFAULTS` removed, `legacy_tp2_multiple` / `winner_epsilon` / `pip_size` added to `sl_tp_comparison` (21 configs). 44 tests pass.
- `regime_weight_searcher` -> `regime_weight_search` section (28 configs). Found while there, NOT changed: `if len(regime_trades) < 0:` in `_search_regime` can never be true, so the "insufficient trades" baseline branch is dead (its message says `< 30`).
- Floor run (`check_governance_invariants.py --all`): 20 failed / 931 passed. One was mine and is fixed (`portfolio.legacy_row_risk_pct` missing from `config_unit_registry.json`). The other 19 are the known branch reds (geometry census, model paths, findings export, feature-math lint, corpus-read lint, session log, doc citations, semantics validators). Doc-citation drift (`crt_engine_v2.py:3744`, `backtest_v2.py:2185`) is mostly other sessions' uncommitted edits to those files, left for whoever commits them.

### Batch 8 (2026-10-21): regime_weight_searcher guard removed; tier-3 marker pass (debt 527 -> 359)

- `regime_weight_searcher._search_regime`: the dead `if len(regime_trades) < 0:` insufficient-data branch removed (user: not required now). Consequence check: the branch never executed, so behaviour is unchanged; with zero regime trades `_build_trade_summary` returns zeros / neutral engine scores and the search proceeds to the LLM + backtests exactly as it did before. The baseline-weight keys stay in use at the "no candidate passed guardrails" fallback.
- Tier 3: 134 lines marked `# structural: <reason>` across 60 files - chart/report layout, sha256 digest lengths, cache sizes, Gaussian/AUC/clip math identities, calendar and weekday arithmetic, HTTP codes, menu ids, timeframe-seconds units. Only items that are not tunable were marked; thresholds, limits, timeouts, LLM token budgets and fallback defaults stay counted.
- Regression: 968 passed / 14 failed over bitnet, chart, clock, session, identity, feature-pipeline and semantic tests. None trace to the markers (untracked research files, missing `docs/topics/feature-schema.md`, old session-log entries without Open Questions, missing `data/EURUSD_M15.csv`, `df.attrs['instrument']` on an untagged frame).

### Batch 9 (2026-10-21): tooling tunables (debt 359 -> 170)

New top-level sections (28 configs each, hash-neutral): `control_plane_limits` (paging / limits / LLM tokens / read sizes; server, dashboard_api, report_api, monitors, jobs, code_context_extractor, dot_graph_context), `agent_tooling` (token budgets, timeouts, router confidence, resize bands, truncation sizes; 12 agent modules - the agent CLI's built-in fallback config is removed, the `agent` section is now required), `llm_research_params`, `replay_params` (drift governor, memory engine, similarity index, trade clustering), `governance_params` (strategy-backtest score, validator warnings, script-registry listing), `expansion_params` (+ feedback win-rate floor), `sweep_trace_params`; `backtest_telemetry` gained the BitNet-backtest keys and is reused for the default pip size and modal-bar share (`crt_bar_driver`, `unified_replay_harness`, `exit_model_band`, `crt_overlay`, `crt_replay_source`); `promotion_manager` reuses `config_validator.no_score_sentinel`.
- `phase5_calibration`: fail-open config load and hard defaults removed - the section and its seven keys are now strictly required (active config carries all seven; archived pre-2026-06 configs lack `require_cv_stable` and would raise if loaded).
- `advise.resize` bands are now a descending `[min_fusion, factor]` list; same four outcomes as before.
- Marked structural: chars-per-token estimates, AST depth guards, identity/store cadence, hash cut-off, integration fixtures, pattern-hash rounding precision, worst-case sentinels in phase5.
- Still debt (170): crt_engine_v2 behavioural 26 (parity phase), training (trainer / evaluator / stage1 builder), bitnet audit thresholds, retrieval (lexical / retriever / index), git/subprocess timeouts, engines fallbacks (neutral 0.5), several decision-path `.get` defaults.

### Batch 10 (2026-10-21): training / bitnet / retrieval (debt 170 -> 109)

- `training_params`, `bitnet_tooling`, `retrieval_params` sections (28 configs each). `trainer`'s CV stability bound now reads `phase5_calibration.cv_corr_std_max` (one source; was a private 0.05). Worst-case sentinels and filename / folder layouts marked structural.
- Tests: bitnet / training 223 passed; the 2 reds are the missing `data/EURUSD_M15.csv` and the pinned 79-vs-48 feature dimension (`test_tradenet_v2_pipeline`). Retrieval / corpus 115 passed; the 5 reds are corpus-boundary lints over untracked research files and `RetrievalConfig` lacking `hybrid_alpha` (not touched here).
- Left (109): 26 `crt_engine_v2` behavioural (parity phase); subprocess / git timeouts; `engines/*` neutral 0.5 fallbacks; decision-path `.get` defaults in `core/`, `engines/live_engine`, `features/`.

### Batch 11 (2026-10-21): engine neutral fallbacks + decision-path defaults (debt 109 -> 81)

- Every 0.5 "no edge" fallback in `engines/` (llm_engine, ema_momentum_kernel, zone_cluster_score, ml_gaussian_engine), `config_layer/rr/rr_fusion` (gaussian_p_win), `config_layer/llm_scorer` (circuit open / transient failure) and `core/signal_audit` (fusion-pass cut) now reads `score_conventions.neutral_score` through `config_layer.conventions.neutral_score()` - one source (`score_conventions` added to the 8 configs that lacked it, so all 28 carry it).
- `feature_cluster_similarity` zone-geometry priors -> new `engine_fallbacks` section (28 configs). `regime_governor`: unknown-regime penalty / acceptance percentile -> `regime_penalty_unknown`, `regime_accept_percentile_unknown` (+ class-constant defaults for the config=None test path). `execution/loop`: the "unreachable" `decision.get("factor", 0.5)` is now a strict `decision["factor"]`. crt_engine / llm_engine diagnostic logs record `null` instead of 0.0 for missing features.
- Marked structural: unit-scale sigma, no-scaling regime factor, worst-case calibration error, zero-division floors.
- Tests: 684 passed, 1 failed (`test_zone_gate_alignment`, the pinned 79-vs-48 feature dimension - pre-existing).
- Left (81): 26 `crt_engine_v2` behavioural (parity phase), `engines/live_engine` (documented standalone defaults), subprocess timeouts, `features/*` window and warmup numbers, small guards.

### Batch 12 (2026-10-21): live_engine soft defaults (debt 81 -> 74)

- `BitNetZoneGate` standalone tier (no engine_runner config: research adapters, unit tests, smoke test) keeps its two-tier design but its numbers moved out of code: `engine_fallbacks.zone_gate_top_k_standalone` (3), `zone_gate_min_samples_standalone` (50), `zone_default_threshold` (0.7). The live spine still passes its own fail-fast values, unchanged.
- Alert text: the `0.5` Gaussian p_win fallback reads `neutral_score()`; time decay rate is `engine_fallbacks.alert_time_decay_rate`; a trade without `candles_since_sweep` or `time_decay_feature` no longer shows a made-up age (the alert keeps its own display default). Display-only - does not touch whether or what fires.
- Tests: 105 passed, 1 failed (`test_zone_gate_alignment`, pinned 79-vs-48 dimension, pre-existing).

### Batch 13 (2026-10-21): small guards + timeouts (debt 74 -> 52)

- New `subprocess_timeouts` section (28 configs): `git_probe_s` (retrieval/monitor x2, run_manifest), `git_ls_files_s` (provenance_record), `measurement_log_s` (measurement_result_log). `backtest_telemetry.fetch_gap_tolerance` (historical fetcher gap detection); `feature_pipeline` bar-size check reads `backtest_telemetry.gap_reset_modal_min_share`.
- BEHAVIOUR CHANGE (small): `historical_fetcher._tf_to_seconds` raised no error for an unknown timeframe and silently used 900 s (M15); it now raises ValueError listing the known timeframes.
- Structural markers on 12 sites (zero-division floors, recursion/jitter/swing-window guards, float tolerances, name-encoded multiples, unclassified-rank sort, currency-code prefix, no-signal identity, zero-range midpoint).
- Tests: 208 passed.
- Left (52): 26 `crt_engine_v2` behavioural (parity phase) + 26 small tunables: feature-pipeline drop budget (300 rows / 2%, in the builder class with no cfg handle), `causal_structure` no-level distance 10.0, certify thresholds, `llm_logger` latency alert / runs_per_strategy / pip heuristic, `health_checker` hard-coded `strategies: 10`, `crt_baseline_trace` `== 38` (stale vs 79), msip defaults, `policy_builder` feature default 0, `engine_telemetry` passed default True, `ladder` pass default True, `pattern_hasher` double_sweep default.

### Batch 14 (2026-10-21): drop budget, liquidity sentinel, counts from source (debt 52 -> 46)

- CORRECTED: Batch 13 said the `feature_pipeline` drop budget "sits in a builder class with no cfg handle". `finalize()` is a method of `FeaturePipeline` (the only class in the file) and already uses `self._fp_cfg`. Budget now `feature_pipeline.drop_budget_rows` (300) / `drop_budget_fraction` (0.02), added to `_FP_CFG_KEYS` and the 13 configs that carry the section.
- `causal_structure` "no level" distance 10.0 was a second copy of `feature_pipeline.liquidity_nan_sentinel` (FM-026: "nan distance -> treated as 10.0"). New `resolve_liquidity_nan_sentinel()` next to `resolve_sweep_semantics()`; both uses read it. Value unchanged. NOT fixed (contract decision): the batch pipeline leaves the distance NaN while the causal twin stores the sentinel, and the sentinel is indistinguishable from a real distance of 10 (concept-contract I-7, disposition RECORDED).
- `health_checker`: orchestrator status now reports `len(_STRATEGY_CLASSES)` (17 registered) and the configured enabled count (17), not a literal 10. `crt_baseline_trace`: canonical-feature check compares to `len(CANONICAL_FEATURES)` (79 slots, schema 9.0), not 38.
- Tests: 68 passed, 9 red, none new: seven `test_e01_sweep_semantics` (untagged frame: `df.attrs['instrument']`), `test_crt_baseline_trace::test_artifact_invariants_if_present` (the stored artifact carries feature_count 39, so it fails against the current 79 whatever the code says), ratchet baseline refreshed.

## Still open (not done by any build)

- 8c on the full M15 corpus (only a slice was run, by user rule).
- None of the 18 open branches was resolved by the 2026-10-16 migration; they are all feature-pipeline definitions, which it did not touch.
- FM-130..139: pipeline parity not measured.
- 18 pattern slots (schema 9.0 has 79; 61 on the page) have no trunk check.
