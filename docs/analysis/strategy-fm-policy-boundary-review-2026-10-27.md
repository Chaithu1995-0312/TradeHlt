# Strategy FM and policy boundary review

Date: 2026-10-27. Scope: all 17 registered strategy modules, relevant shared helpers, formula definitions, typed context, and live/backtest invocation boundaries. **Boundary review complete; subsequent scoped registration/integration/evidence updates are in sections 10–20; full semantic alignment NOT CERTIFIED.**

Companions: [design plan](../implementation_plan/strategy-feature-model-design-2026-10-27.md), [source hashes and synthetic evidence](strategy-fm-policy-boundary-review-2026-10-27.json). The evidence pins 46 source/config files in a shared dirty checkout. This is not a profitability study or a comparison with a historical baseline.

## Index

1. [Checked claims](#1-checked-claims)
2. [Responsibility rule used for the review](#2-responsibility-rule-used-for-the-review)
3. [Findings requiring correction](#3-findings-requiring-correction)
4. [Policy decisions and certification gaps](#4-policy-decisions-and-certification-gaps)
5. [Per-strategy disposition](#5-per-strategy-disposition)
6. [Grounding and remaining certification boundary](#6-grounding-and-remaining-certification-boundary)
7. [Validation and correction order](#7-validation-and-correction-order)
8. [Strategy input and output — current and target](#8-strategy-input-and-output--current-and-target)
9. [Existing FM semantic-equivalence and reuse check](#9-existing-fm-semantic-equivalence-and-reuse-check)
10. [First price FM registration batch](#10-first-price-fm-registration-batch)
11. [S16 exact-price integration](#11-s16-exact-price-integration)
12. [S1 observation evidence correction](#12-s1-observation-evidence-correction)
13. [S3 review and observation evidence correction](#13-s3-review-and-observation-evidence-correction)
14. [S2 review and observation evidence correction](#14-s2-review-and-observation-evidence-correction)
15. [S4 canonical spread and observation evidence correction](#15-s4-canonical-spread-and-observation-evidence-correction)
16. [S5 review and observation evidence correction](#16-s5-review-and-observation-evidence-correction)
17. [S6 review and observation evidence correction](#17-s6-review-and-observation-evidence-correction)
18. [S7 review and observation evidence correction](#18-s7-review-and-observation-evidence-correction)
19. [S8 review and observation evidence correction](#19-s8-review-and-observation-evidence-correction)
20. [S9 review and observation evidence correction](#20-s9-review-and-observation-evidence-correction)

## 1. Checked claims

| # | Claim | Primary-source check | Outcome |
|---|---|---|---|
| 1 | A strategy using FM features has an FM-owned decision rule | Strategy `compute()` paths versus ontology/registry definitions | **REFUTED**: feature production, registered subrules and trading policy are different responsibilities |
| 2 | S1 only delegates scoring and has no transitive FM subrule | `S01CRTWrapper.compute` → `crt_engine.compute` → `compute_scores` → `bind_phase3b_scoring_callables` | **REFUTED**: delegated scoring resolves FM-029; S1's trading gates remain policy |
| 3 | Named live sessions are usable by S1 | Live `_derive_session`, S1 trade ID construction, shared `_x` | **REFUTED**: `london` raises during float conversion; numeric 1.0 control returns BUY |
| 4 | Typed strategy context survives the live FeatureStore boundary | Live split/replacement and orchestrator handoff versus backtest `context_for_row` merge | **REFUTED** on the inspected FeatureStore-enabled path; supplied context keys are dropped |
| 5 | Backtest strategy state advances on every candle | AST parent guards of `self._orch.compute` | **REFUTED**: call is under `TRADE_OPENED`, active trade, drift and runner gates |
| 6 | S4's ATR-normalized spread is an unregistered strategy-only quantity | Its local arithmetic versus FM-030 and `derived_math.ema_spread_atr` | **REFUTED**: it duplicates that registered quantity; controlled values both equal 3.0 |
| 7 | S11 requires a zone supporting the chosen direction | Its dynamic presence/distance count versus FM-142 side context | **REFUTED**: a supplied resistance zone with a positive distance can support its BUY output |
| 8 | S16 recovers an exact structural target from any compressed distance | `atr_distance_from_tanh` saturation contract and S16 TP construction | **REFUTED**: saturated 20-ATR example recovers about 8.66434 ATR |
| 9 | S8's MACD vote uses raw histogram direction | `_vote_signal` reads `macd_hist_z`, not `macd_hist_raw` | **REFUTED**; whether relative-to-history direction is intended needs a policy decision |
| 10 | Passing strategy unit tests certifies live/replay meaning | Executed suites versus caller and probe findings | **REFUTED**: 149 tests pass while the reproduced boundary issues remain |

## 2. Responsibility rule used for the review

The formula layer owns what a measured value or registered predicate is: inputs, units, normalization, sign, timing, absence, and its canonical implementation. Strategies own which observations justify a trade: admissible sessions, entry thresholds, evidence composition, confidence weights, expiry and suggested trade geometry. The execution and risk authorities still own executable plans and admission.

Calling FM-143 or FM-129 does not transfer the whole strategy to the formula layer. Conversely, naming a local variable differently does not make a second implementation of FM-030 a new strategy policy. A strategy-local calculation of a trading plan or score is not automatically a duplicated market observation; establish quantity identity before requiring a formula migration.

The review follows actual call paths. Shared ATR conversion and sizing are traced separately from trigger-specific helpers. Literal AST input reads in the JSON are an inspection aid: dynamic zone keys, `_trend`/`_bos`, delegated scorers and helper inputs are not exhaustively captured by that list.

## 3. Findings requiring correction

### SB-01 — P1: S1 rejects the named live session before scoring

Evidence: [S1](../../src/strategies/s01_crt_wrapper.py), `compute()` trade ID construction at line 108; [base reader](../../src/strategies/base_strategy.py), `_x`; [live hook](../../src/runtime/live_engine_hook.py), `_derive_session` and `_build_ohlcv_and_auxiliary`.

S1 calls `_x(features, 'session')` solely to build a trade ID. That helper calls `float()`. The live builder supplies the named session `london`. The conversion is outside S1's scorer exception handler; the orchestrator's fail-open path substitutes NO_TRADE after the exception. A controlled observation with session 1.0 returns BUY with score 0.8611; the same observation with `london` raises `ValueError` before model/scorer invocation.

Correction boundary: keep the rule-side session label and use it directly in identity construction or a typed session accessor. Encode an ordinal only where a numeric model contract requires it. Do not make the whole named strategy record numeric. Regression must exercise the real live builder → S1 → orchestrator handoff with both representations.

### SB-02 — P1: live drops the typed context required by six strategies

Evidence: [live hook](../../src/runtime/live_engine_hook.py), `_build_ohlcv_and_auxiliary`, `engine_input = _frame.features` at line 1024 and orchestrator invocation at line 1131; [context producer](../../src/features/strategy_context.py), `context_arrays` / `context_for_row`; [backtest](../../src/runtime/backtest_v2.py), context merge at lines 4070–4071.

On the FeatureStore-enabled live path the canonical frame replaces `engine_input`. Before strategy evaluation, the hook adds transition-path context and quote spread, but does not restore bands, swing prices, zone bounds or active-level prices. The split probe supplied nine such keys and preserved none. This is a focused boundary probe plus source trace, not a complete broker/live execution test.

Affected requirements: S2 needs `bb_upper/bb_lower`; S3 and S10 need last-swing prices; S5 needs swing prices and zone context; S7 needs zone context; S17 needs nearest active swing levels. These strategies return NO_TRADE when those required contexts are absent. Backtest has a separate context merge, so passing backtest strategy tests does not prove live parity.

Correction boundary: carry a typed context alongside canonical features and join it only for named strategy consumers. Reuse the existing producers, the same completed-bar identity, and declared availability. Preserve the FeatureStore's exact canonical contract and each model's input order. Do not extend a trained vector merely to transport rule context.

### SB-03 — P1: backtest candidate-only invocation breaks bar-based strategy state

Evidence: [backtest](../../src/runtime/backtest_v2.py), orchestrator call at line 4080. Its enclosing guards are `self._orch_available and self.feature_vectors is not None` (4055), runner/drift admission (4026), and `'TRADE_OPENED' in action and engine.state.active_trade` (3852). The JSON records the AST-derived guard chain.

This is not an every-candle strategy observation schedule. S4 compares spread with its previous invocation and requires contiguous timestamps; S6 compares consecutive observed MACD values without a timestamp-contiguity check; S14 must see the immediately following bar; S15 fills its percentile buffers once per invocation. The active S15 `band_window` is 200, so this path gathers 200 admitted candidate observations, not necessarily 200 consecutive M15 bars. The score population for every strategy is also conditioned on CRT trade candidates.

A controlled S14 setup confirms BUY when its next observation is 15 minutes later and returns NO_TRADE when that next observation is 30 minutes later. The FM-128 helper works; omitting the required next bar is a caller problem. No claim is made here about the number of affected historical trades or whether every S14 opportunity is lost.

Correction boundary: advance strategy observation/state once per admitted closed candle, independent of trade-candidate approval. Cache the result by immutable bar identity for later candidate evaluation, avoiding duplicate state advances. Keep risk/planner gates downstream. Prove no future-bar leakage, gap expiry, deterministic warmup and matching live/replay observation schedules before using these strategy results in an outcome study.

### SB-04 — P2: S4 reimplements the registered FM-030 quantity

Evidence: [S4](../../src/strategies/s04_stat_arb.py), lines 106–110; [canonical derived math](../../src/features/derived_math.py), `ema_spread_atr`; [ontology](../../configs/formulas/market_ontology.yaml), `derived_metrics.ema_spread_atr`.

The local `(ema_fast - ema_slow) / (atr * close)` is FM-030, not a statistical z-score. The controlled parity example is 3.0 on both implementations. The active production normalization basis is `atr_absolute`, although the FM-030 declaration still carries `active: false`; this existing metadata/config discrepancy is not resolved here.

Correction boundary: call the canonical quantity's implementation, preserving inputs and invalid/warmup behavior. Keep `spread_atr_entry`, contraction, contiguity, RSI/momentum confirmation and confidence increments as strategy policy. Do not silently replace the calculation with the `ema_spread` slot across all configs: that slot can represent a different normalization basis. Numerical agreement in one synthetic case is not a full migration parity proof or a grandfather/adjudication disposition.

SB-04 follow-up (2026-10-28): the S4 consumer now calls resolved FM-030; see
section 15 for scoped numeric/state parity and remaining schedule/semantic gates.
This does not close a census/adjudication or global construction obligation.

### SB-05 — P2: S11 substitutes trend direction for zone-side identity

Evidence: [S11](../../src/strategies/s11_zone_retest.py), dynamic zone count at lines 70–72; [signed distance](../../src/features/smc/_geometry.py), `signed_atr_distance`; [zone context](../../src/features/strategy_context.py), FM-142 and FM-145.

A positive distance says the observation is on the selected zone's favorable side; it does not identify whether that zone is bullish support or bearish resistance. S11 counts present zones with `0 <= distance <= near_distance`, then chooses direction from trend. It ignores supplied `{kind}_zone_side`. The probe with trend +1, `fvg_zone_side=-1`, present=1 and distance=0.1 returns BUY with confidence 0.65. Its module docstring already acknowledges the side limitation.

Correction boundary: use typed zone identity/side to determine whether evidence supports BUY or SELL. Reuse the existing direction-aware helper where its semantics match the reviewed requirement; do not silently exchange a tanh-distance threshold for a proximity threshold with different units/meaning. Specify whether the strategy requires proximity, a touch, a retest sequence or confirmation before changing the policy. Static near-zone evidence alone does not prove a temporal retest.

### SB-06 — P2: S16 cannot promise an exact level target after saturation

Evidence: [S16](../../src/strategies/s16_structural_target.py), distance recovery and target at lines 88–92; [recovery contract](../../src/features/smc/raw_distance.py), `atr_distance_from_tanh`.

FM-134..139 recover distances from tanh-compressed float32 slots. The helper explicitly clips saturated values. In the synthetic case, a level 20 ATR above entry 2600 with ATR 5 is at 2700. Its stored float32 slot is 1.0; the canonical recovery is 8.664339742 ATR; S16 returns TP 2643.321699 and BUY. The canonical inverse is behaving as documented. Treating that bounded recovery as the exact original level is the consumer error; lower, unsaturated values also retain finite float32 approximation error.

Correction boundary: use a typed absolute level price with identity and availability for an exact structural target, or explicitly define and label a capped/approximate target policy. Retain FM-129 for the resulting reward/risk predicate and keep its configured multiple separate from the live risk gate. Do not change the inverse helper to invent information destroyed by compression.

**2026-10-28 update:** this consumer correction is implemented with registered exact prices, causal provenance and typed context (section 11). The counterexample above records the pre-change behavior, pinned by the original review evidence. Full strategy certification remains pending.

## 4. Policy decisions and certification gaps

**SB-07 — S8 representation choice needs an explicit policy contract.** `_feature_score` and `_vote_signal` read FM-053 `macd_hist_z`. The score applies another `tanh` after dividing by relative ATR and `macd_atr_scale`; its comment describes a small raw histogram, which does not justify this standardized input. The controlled raw histogram +0.1 / z-score -0.001 observation gives SELL with other votes neutral. Holding the z-score fixed, relative ATR 0.001 versus 0.1 changes its weighted feature score from about 0.20 to 0.01993. These results establish the current transformation, not that a SELL opinion or volatility conditioning is inherently wrong. Decide whether the intended evidence is raw histogram direction, deviation from recent history, or a deliberately volatility-conditioned standardized score. Then name/register any new market quantity and recalibrate the strategy policy. Do not substitute raw for z-score without that decision. The optional six-field BitNet call has a separate model boundary and fallback; this review does not certify its training semantics or calibration.

**SB-08 — S5 proximity is supporting evidence, not an entry veto.** With explicitly supplied empty zone context, zero zone proximity, and other valid grid inputs, the active policy returns BUY with confidence 0.50. Missing context rejects; present context with no eligible zone does not necessarily reject. S7, by contrast, explicitly requires proximity to clear its threshold. This distinction is valid if intentional and must be preserved or changed explicitly in the business specification.

**SB-09 — S17's interval is not automatically the canonical founding range.** It uses nearest active upper/lower swing prices, while accepted concept MKT-Z01 requires equal founding and formation. The strategy context contains prices but no join proving that founding identity. The active-level interval can be a valid strategy construction; it is not thereby a representation of MKT-Z01. A semantic mapping needs the missing identity evidence or a separate discussed concept. No new meaning contract is invented here.

**Shared scope:** confidence increments and weighted feature scores are bounded policy outputs, not evidenced calibrated win probabilities. `StrategyResult.validate()` checks bounds/geometry/account risk; those checks do not calibrate or unify cross-strategy scores. Existing family labels are not changed to match proposed research groupings. ATR recovery remains price-unit conversion for geometry, while the canonical relative ATR stays relative for declared consumers. Neither this review nor its fixes may blanket-coerce named inputs into model vectors.

Some strategy module headers also claim zero authority solely from the base consensus weight 0.0. Those comments are stale relative to the regime overrides already documented in the design. Treat them as documentation drift; neither that scalar nor an override establishes actual participation without the runtime weight audit and the selected score path.

## 5. Per-strategy disposition

“Reviewed” below means the **FM/policy boundary** was examined. It does not mean the whole strategy, its artifact, its execution, or its economics is aligned. All rows inherit candidate-population limitations from SB-03; rows with no additional local issue are not full semantic passes.

| Strategy and source | Formula/value responsibility | Strategy-owned policy | Disposition / next action |
|---|---|---|---|
| [S1](../../src/strategies/s01_crt_wrapper.py) | Named session; sweep/retest/body/displacement inputs; delegated CRT scorer resolves FM-029 | Minimum score, trend/BOS/sweep/pullback gates, confidence scale and suggested SL/TP | **Reviewed — correction required:** SB-01. Amend the earlier direct-call classification to include transitive FM-029; do not describe this wrapper as a complete CRT lifecycle/reversal implementation |
| [S2](../../src/strategies/s02_mean_reversion.py) | Pipeline RSI/band prices, FM-143 direction-specific rejection, volume and inside-bar observation | RSI/band proximity and trend eligibility, rejection/volume/pattern confidence steps | **Reviewed — caller correction required:** SB-02. FM-143 affects confidence; it is not the entry trigger. Preserve named price context |
| [S3](../../src/strategies/s03_breakout.py) | Signed BOS input, FM-066/067 swing prices, displacement, EMA and momentum values | Any-break and volume gates, directional swing-plus-ATR threshold, confidence and geometry | **Reviewed — caller correction required:** SB-02. Converting BOS to “any break” is explicit local policy; do not silently claim it enforces BOS-direction agreement |
| [S4](../../src/strategies/s04_stat_arb.py) | Resolved canonical FM-030; shared relative→price ATR conversion | Excess-spread threshold, contiguous contraction, RSI support, extension-direction momentum, confidence and geometry | **Reviewed — scoped SB-04 consumer correction implemented:** section 15. SB-03 coverage and full certification remain open. |
| [S5](../../src/strategies/s05_grid.py) | Swing prices, FM-143 rejection and FM-145 candidate-specific proximity, volatility regime | Grid divisions, nearest level selection, entry proximity, volatility veto and confidence composition | **Reviewed — caller correction plus policy clarification:** SB-02/SB-08. Grid levels are plan geometry, not an automatic new market observation |
| [S6](../../src/strategies/s06_scalping.py) | FM-049 raw histogram, hour, relative volatility/momentum, spread fraction from quote context | Session/spread/volatility guards, raw histogram and momentum thresholds, cross bonus | **Reviewed — caller correction required:** SB-03. Raw MACD threshold is price-scale sensitive; cross-instrument parameter validity is not established by the boundary check |
| [S7](../../src/strategies/s07_news_sentiment.py) | FM-145 directional zone proximity, spread fraction, volatility/trend/momentum observations | Volatility/spread veto, minimum proximity, trend direction and confidence composition | **Reviewed — caller correction required:** SB-02. The inspected decision uses market proxies, not an observed news event feed |
| [S8](../../src/strategies/s08_ml_ensemble.py) | Canonical features and optional model call; distinct raw and z-scored MACD representations | Local feature transforms, model/feature blending, thresholds and directional vote | **Reviewed — policy/binding unresolved:** SB-07. Feature scorer is not evidence of trained or calibrated ensemble quality |
| [S9](../../src/strategies/s09_pattern_recog.py) | FM-144 directional pattern evidence from canonical flags and versioned weights | Minimum pattern score, directional winner/tie handling and confidence increments | **Reviewed — local boundary coherent in inspected path.** Same-bar evidence is the current policy; FM-128 next-bar confirmation is not implicitly inherited from S14 |
| [S10](../../src/strategies/s10_trap_strategy.py) | Sweep flag/age, structure flags, swing prices, body/displacement/volume observations | Freshness/body veto, close-back-across-swing direction, evidence increments and intent labeling | **Reviewed — caller correction required:** SB-02. Boolean conversion of signed liquidity sweep means “any side” for its bonus, not side-matched evidence |
| [S11](../../src/strategies/s11_zone_retest.py) | Dynamic SMC presence and signed tanh-distance values | Count/minimum zones, near-distance threshold, trend direction and confidence | **Reviewed — correction required:** SB-05. Positive distance cannot substitute for directional zone identity; temporal retest meaning remains unspecified |
| [S12](../../src/strategies/s12_liquidity_magnet.py) | FM-026 bounded proximity score, FM-025 distance, EQH/EQL presence and signed tanh distances | Pressure/reach and source-count gates, trend choice and confidence | **Reviewed — local boundary coherent in inspected path.** `reach` is in tanh-space, not raw ATR units. FM-026 is unsigned proximity; choosing direction from trend is policy |
| [S13](../../src/strategies/s13_rejection_block.py) | Direction-specific rejection block presence/distances, pin and rejection-intensity observations | Proximity/intensity threshold, one-side-only eligibility, confidence and geometry | **Reviewed — local boundary coherent in inspected path.** It consumes presence separately from zero distance and rejects simultaneous BUY/SELL eligibility |
| [S14](../../src/strategies/s14_schema_patterns.py) | Canonical candle observations and FM-128 confirmation | Pattern subset/arming filters, thresholds, confidence composition and expiry handling | **Reviewed — caller correction required:** SB-03. Its standalone next-contiguous-bar behavior is demonstrated; candidate-only scheduling does not honor it |
| [S15](../../src/strategies/s15_structure_momentum.py) | FM-071/072/073 magnitude encoder and registered structural/MACD observations | History window, minimum bands, direction conjunction, volume requirement and spike bonus | **Reviewed — caller correction required:** SB-03. Encoder owns transforms/edges; strategy owns minimum accepted bands. Existing “shadow only” encoder comments conflict with this actual consumer and must not be used as reachability proof |
| [S16](../../src/strategies/s16_structural_target.py) | Exact PDH/PDL/EQH/EQL prices (FM-149..152), rejection near edges (FM-142), typed causal provenance and FM-129 reward/risk predicate | Nearest ahead candidate, SL multiple, target selection, required R multiple and confidence | **Reviewed — scoped correction implemented:** SB-06 exact-price integration and tests, section 11. Full strategy certification remains pending. |
| [S17](../../src/strategies/s17_active_range.py) | FM-140/141 active level prices and FM-129 reward/risk predicate | Range width, edge fraction, candle direction, trend guard, stop buffer and target | **Reviewed — caller correction and identity clarification:** SB-02/SB-09. Correct price context and level provenance are prerequisites |

## 6. Grounding and remaining certification boundary

- `feature_pipeline:session`: **GROUNDED**, representation encoding `session_ordinal`, concept MKT-C06. This does not require named strategy inputs to be recast as a full numeric model vector.
- MKT-C06: **GROUNDED**, accepted rule `FM-052.`; recorded divergence: `MT5 broker clock`.
- MKT-Z01: **GROUNDED**, accepted rule `[lower.price, upper.price] of two MKT-L01 levels with equal founding and formation.`; recorded divergence: `the word 'range'`. SB-09 identifies missing identity evidence rather than binding S17 to this concept.
- TRS-06: **GROUNDED**. Its accepted rule defines R as `|entry - stop|`, fixed-R targets as entry ± R multiple, and structural TP2 as the opposite founding-range edge with behind-entry / less-than-1R rejection; under structural TP2 the R multiple is not part of target identity. Target 1's multiple is selected by intent. Recorded divergences are the config keys `tp1_atr_multiplier_* / tp2_atr_multiplier` and `intent labels`. This grounding is not a mapping or certification of strategy-generated targets.
- `strategy_orchestrator:score`: **UNKNOWN** — `no representation shard declares 'strategy_orchestrator:score'`. The report does not invent a probability meaning for it.

Formula registry validation returned `[]`. Meaning registry validation returned two CRT entry-semantics domain errors (`approval_bar_close` versus the declared `resting_order` domain). They remain unresolved and are not strategy fixes performed by this review. Registration, correct call wiring, runtime validity and calibrated/economic usefulness are separate checks.

Full certification still needs exhaustive helper/input mapping to accepted meanings, availability and missing-value contracts, training bindings for optional models, a common outcome/cost definition, and a strategy-specific decision contract. The earlier [feature-to-cluster review](feature-to-cluster-semantic-review-2026-10-27.md) remains relevant; this strategy review does not close its outstanding model/feature meanings.

## 7. Validation and correction order

Executed existing tests: strategy context, S11–S17, orchestrator, instrument sizing, account-risk result validation and magnitude states: **149 passed, 1 failed**. The failing coverage assertion expects 47 newly consumed slots, but observes 46 because `macd_hist_raw` is now shared with an older strategy. It is a stale coverage expectation, not a correctness oracle proving the new strategy logic wrong. No tests or strategy code were changed to make this review green.

Controlled probes recorded: named/numeric S1 session, live context split, S4/canonical spread equality, S8 representation/ATR dependence, S11 side blindness, S16 saturated target recovery, S5 supplied-empty zone context, and S14 observation timing. These establish specific behaviors on synthetic inputs. They do not measure historical frequency, P&L or causal strategy value. The live split probe includes the required legacy feeder alias `macd_hist` for `macd_hist_z`; its first incomplete fixture was corrected before the recorded probe completed.

Recommended sequence:

1. Correct named-session access and typed live context handoff, preserving model-vector boundaries (SB-01/SB-02).
2. Separate per-bar strategy observation/state advancement from candidate evaluation and outcome/risk gates (SB-03). This is a runtime design change and needs its own impact and parity/behavior evidence.
3. Remove S4's duplicated quantity through the canonical authority; make S11 zone-side meaning explicit; correct S16 target precision/identity handling (SB-04/05/06).
4. Settle S8's representation policy, S5's zone-veto intention and S17's range identity before semantic certification. Do not silently choose trading policy during a formula refactor.
5. Re-run strategy and caller regressions, resolve the stale coverage assertion separately, then execute chronological paired experiments with recorded effective contribution. Configured consensus weight or unit-test success alone cannot attribute economic results to strategies.

Construction and documentation validation results are recorded in the [completion manifest](../governance/build_manifests/CH-strategy-fm-policy-review-20261027.completion.json). Global completion is not claimed from this scoped review.

Required documentation checks finished **16 passed, 1 failed** (existing source-citation drift). The construction validator also rejects prior/shared-checkout source edits under this documentation-only manifest. Final verification confirmed all 46 pinned source/config hashes unchanged, all 17 design dispositions present, linked files existing and the tracker section unique. These blockers do not turn the boundary findings into implemented fixes or grant semantic alignment.

## 8. Strategy input and output — current and target

**Current** describes the inspected strategy implementations; **target** records the proposed design and correction boundary, not completed implementation. Each source link below owns that row's current behavior. These are dependency summaries, including shared and delegated inputs, rather than exhaustive machine schemas. All 17 strategies are recorded; a proposed target does not close any SB finding or certify trading performance.

### Shared current contract

The entry point is `compute(features: dict, candle: dict)`. Strategies read named observations, context and strategy configuration; shared helpers also use instrument/account sizing and ROI configuration. Each uses the candle close and canonical relative `atr`, converting ATR to price units for geometry through `_atr_price`. Rows identify additional candle fields and state where relevant. See [base helpers](../../src/strategies/base_strategy.py) and [context producer and helper dependencies](../../src/features/strategy_context.py).

All return [StrategyResult](../../src/strategies/strategy_result.py): `strategy_id`, `pair`, `timeframe`, `ts`, `signal`, `intent`, `regime`, `score`, `confidence`, suggested `entry/sl/tp`, `sl_inr/tp_inr`, `roi_min/roi_max`, plus optional `intent_obj` and `capabilities`. The default `ts` is construction time, so it must not be assumed to identify the observed candle. The orchestrator's [intent builder](../../src/strategies/intent_builder.py) can attach typed intent evidence; that does not make every strategy a complete setup lifecycle implementation.

Successful directional outputs below are BUY or SELL. A rejected/no-signal path returns a NO_TRADE sentinel with zero score, confidence and geometry; some missing/invalid reads raise and are handled by the [orchestrator](../../src/strategies/strategy_orchestrator.py). The sentinel alone does not distinguish warmup, unavailable context, a failed threshold or an exception. Scores and confidence are bounded values with strategy-specific meanings; the field's probability wording is not evidence of calibration.

For compactness, **standard geometry** below means entry at current close, a configured price-ATR stop distance and a configured reward/risk target. S3, S16 and S17 use the exceptions stated in their rows. These are strategy suggestions; planner/risk admission remains downstream.

### Shared target contract — proposed

Preserve the existing result/intent authorities and wrap them with the versioned records in the [design plan, contracts and schemas](../implementation_plan/strategy-feature-model-design-2026-10-27.md#4-contracts-and-schemas). Target input is a completed-bar named feature snapshot joined to typed context, explicit availability, producer/schema/config identity, instrument/timeframe, bar close and knowledge cutoff. State advances once per closed bar, independently of candidate admission, with duplicate/gap handling. The target is not a blanket numeric conversion of strategy inputs.

Target output retains the raw result and intent while adding snapshot/bar/setup identity, strategy/policy version, evidence references, explicit status/reason, lifecycle state where applicable and geometry provenance. Distinguish NO_SETUP, WARMUP, UNAVAILABLE, INVALID and ERROR in the proposed envelope rather than interpreting every zero result as a policy rejection. These status names are design vocabulary pending schema registration. Keep score and confidence separately named and document their meaning; no probability label without calibration evidence. Execution, sizing approval and realized outcomes retain their existing owners.

**Model boundary:** named session labels and typed price/zone context remain available to rules. Each model receives only its own artifact-bound projection with declared names, order, units, encodings and missing policy. S8's optional six-field BitNet packet is a separate contract from the zone model's trained vector. A strategy's dependency list is not a request to retrain, resize or reorder either model.

### Per-strategy current and target record

Every target row inherits the shared target contract above. Role changes such as treating a location score as supporting evidence rather than an independent vote require a separate reviewed aggregation migration; they are not applied by this table.

| Strategy | Current inputs and state | Current output and meaning | Target inputs / boundary correction | Target output / acceptance condition |
|---|---|---|---|---|
| [S1 — CRT wrapper](../../src/strategies/s01_crt_wrapper.py) | Session [FM-052; rule-side label kept distinct from ordinal encoding]; trend `trend_bias` [FM-054], BOS `break_of_structure` [FM-057], `sweep_detected` [FM-059], `retest_depth` [FM-021]. Delegated CRT scorer inputs: `body_ratio` [FM-010], `disp_strength` [FM-020], relative `atr` [FM-041], retest depth [FM-021], `candles_since_sweep` [FM-065], sweep [FM-059], `double_sweep` [FM-060]; scorer rescale subrule [FM-029]. Component weights [no FM: configuration]; combined CRT score [no single FM: scorer composition]. Shared close/ATR and sizing context [see shared mapping below].<br>**Configured policy inputs [no FM]**, `strategy_engine.s01_crt`: `min_score`, `confidence_scale`, `pullback_retest_depth_min`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. Delegated weights [no FM]: `crt_engine.score_component_weights` (sweep, breakout, retest, time); scorer shape/weight parameters [no FM] under `scoring_engine`: `breakout_body_weight`, `breakout_disp_cap`, `breakout_disp_weight`, `retest_center`, `retest_variance`, `sweep_single_score`, `time_decay_lambda`. | Delegated CRT `score`; scaled/clipped confidence. BREAKOUT/TRENDING for trend plus BOS/sweep, or PULLBACK/RANGING for deep retest. Standard geometry; advertises transition-path capability. Named session currently fails before scoring (SB-01). | Preserve session label for identity/rules; encode only at a declared numeric model boundary. Declare delegated scorer dependencies and bind any transition evidence to the same bar/setup. | Preserve score versus confidence and actual gate path; identify the scorer/version and evidence. Named-session live handoff must succeed before closure. Do not claim a full CRT lifecycle from the wrapper. |
| [S2 — mean reversion](../../src/strategies/s02_mean_reversion.py) | `rsi_14` [FM-042], trend [FM-054], `bb_upper` / `bb_lower` prices [FM-147 / FM-148; registration batch in section 10], `volume_ratio` [FM-062], `inside_bar` [FM-114]; rejection support [FM-143] reads lower pin [FM-105], hammer [FM-107], upper pin [FM-106], shooting star [FM-108].<br>**Configured policy inputs [no FM]**, `strategy_engine.s02_mean_reversion`: `rsi_oversold`, `rsi_overbought`, `bb_proximity_pct`, `min_confidence`, `base_confidence`, `rsi_extreme_low`, `rsi_extreme_high`, `rsi_extreme_step`, `rejection_step`, `low_volume_ratio`, `low_volume_step`, `inside_bar_step`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | REVERSAL/RANGING; RSI extreme plus proximity to a band and trend eligibility. Score is capped distance of RSI from 50 divided by 50; confidence adds rejection/volume/pattern evidence. Standard geometry. | Deliver pipeline band prices with availability in live and replay (SB-02); keep band prices separate from flags/model slots. Retain RSI/proximity thresholds as policy. | Record band/RSI trigger and supporting evidence separately. Missing bands must be observable as unavailable, not indistinguishable from no setup. |
| [S3 — breakout](../../src/strategies/s03_breakout.py) | BOS [FM-057], trend [FM-054], last swing high/low prices [FM-066 / FM-067], volume ratio [FM-062], HH/LL flags [FM-055 / FM-056], displacement [FM-020], momentum [FM-031 active; FM-023 legacy], fast/slow EMA [FM-043 / FM-044].<br>**Configured policy inputs [no FM]**, `strategy_engine.s03_breakout`: `breakout_atr_mult`, `min_volume_ratio`, `min_confidence`, `base_confidence`, `disp_strength_min`, `disp_step`, `momentum_min`, `momentum_step`, `structure_step`, `ema_step`, `score_without_displacement`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | BREAKOUT/BREAKOUT; any BOS permits a directional swing-plus-ATR price test. Score is capped positive displacement or configured fallback. Stop beyond the broken swing; target uses suggested entry-to-stop risk. | Restore typed swing prices in live (SB-02), with identity/availability. Keep current any-BOS gate explicit unless direction agreement is separately approved. | Reference the broken swing, actual direction test and geometry source. Do not describe any-BOS as direction-matched BOS evidence. |
| [S4 — statistical arbitrage](../../src/strategies/s04_stat_arb.py) | Fast/slow EMA prices [FM-043 / FM-044], relative ATR [FM-041], price ATR recovery [FM-074], RSI [FM-042], momentum [FM-031 active; FM-023 legacy], candle timestamp [no FM: bar identity]. Normalized spread [FM-030 quantity, currently repeated locally in this review snapshot]; previous spread and timestamp [no separate FM: strategy state].<br>**Configured policy inputs [no FM]**, `strategy_engine.s04_stat_arb`: `spread_atr_entry`, `min_confidence`, `base_confidence`, `excess_step`, `excess_cap`, `rsi_confirm_buy`, `rsi_confirm_sell`, `rsi_step`, `momentum_confirm`, `momentum_step`, `score_scale`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | REVERSAL/RANGING on excessive spread contracting toward zero across contiguous observations. Score is capped absolute spread divided by configured threshold and scale. Standard geometry. | Consume canonical FM-030 implementation; provide every-bar observations and explicit contiguity (SB-03/04). Keep contraction and threshold policy local. | Emit previous/current observation references and contraction evidence. Name score as normalized spread strength; it is not a statistical z-score or probability. Prove canonical math and scheduling behavior. |
| [S5 — grid](../../src/strategies/s05_grid.py) | Last swing high/low price interval [FM-066 / FM-067], close [FM-088], ATR [FM-041 relative / FM-074 price], volatility regime [FM-050], volume ratio [FM-062], directional rejection [FM-143; underlying FM-105 / FM-107 / FM-106 / FM-108], zone side/bounds [FM-142] and directional proximity [FM-145]. Grid divisions, spacing and proximity thresholds [no FM: strategy policy].<br>**Configured policy inputs [no FM]**, `strategy_engine.s05_grid`: `n_levels`, `proximity_atr_mult`, `min_confidence`, `min_range_atr`, `block_volatility_regime`, `min_grid_step_atr`, `base_confidence`, `zone_proximity_threshold`, `zone_step`, `low_volume_ratio`, `low_volume_step`, `rejection_step`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. Shared proximity policy [no FM]: `strategy_context.zone_proximity_radius_atr`. | PULLBACK/RANGING near a derived grid level; score equals heuristic confidence. Standard geometry. Supplied empty zones can still allow a trade; missing zone context rejects. | Restore typed swings/zones (SB-02). Preserve missing versus explicitly empty. Decide whether zones remain a confidence bonus or become an entry veto (SB-08). | Reference selected grid level and interval, distinguish trigger from zone bonus, and record chosen veto policy. No automatic zone requirement or new FM for plan geometry. |
| [S6 — scalping](../../src/strategies/s06_scalping.py) | `macd_hist_raw` [FM-049]; observed histogram buffer and cross comparison [no separate FM: strategy state/policy]; momentum [FM-031 active; FM-023 legacy], hour [FM-051], quote `spread_pct` [FM-146], volatility ratio [FM-024], body ratio [FM-010], volume ratio [FM-062].<br>**Configured policy inputs [no FM]**, `strategy_engine.s06_scalping`: `macd_hist_min`, `momentum_min`, `min_confidence`, `session_hours_start`, `session_hours_end`, `max_spread_pct`, `max_volatility_ratio`, `base_confidence`, `cross_step`, `body_ratio_min`, `body_step`, `volume_ratio_min`, `volume_step`, `score_scale`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | BREAKOUT/TRENDING on raw-MACD/momentum thresholds after session/spread/volatility guards. Score is capped histogram magnitude relative to configured threshold/scale; cross adds confidence. Standard geometry. | Supply every-bar history with timestamp/gap checks (SB-03), valid quote provenance and declared raw-MACD units. Validate instrument-specific threshold suitability separately. | Record threshold signal separately from cross bonus, observation history and guard reasons. No claim that current buffer entries are adjacent bars merely because they are adjacent invocations. |
| [S7 — news/sentiment proxy](../../src/strategies/s07_news_sentiment.py) | Trend [FM-054], trend-strength z-score [FM-064], momentum [FM-031 active; FM-023 legacy], BOS [FM-057], volume ratio [FM-062], volatility ratio [FM-024], spread fraction [FM-146], zone side/bounds [FM-142] and directional proximity [FM-145].<br>**Configured policy inputs [no FM]**, `strategy_engine.s07_news_sentiment`: `news_volatility_ratio`, `max_spread_pct`, `zone_proximity_min`, `min_confidence`, `base_confidence`, `trend_strength_min`, `trend_step`, `momentum_min`, `momentum_step`, `bos_step`, `volume_ratio_min`, `volume_step`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. Shared proximity policy [no FM]: `strategy_context.zone_proximity_radius_atr`. | PULLBACK/TRENDING; minimum zone proximity plus market quality/direction rules. Score is capped proximity × positive trend strength, otherwise proximity. Standard geometry. No news-event feed is consumed by this inspected decision path. | Restore zone context (SB-02), preserve missing quote/context status. Document market-proxy scope; actual event/news inputs would require a separate reviewed contract. | Reference proximity, trend and spread evidence and name the output as a market-proxy signal. Do not attribute it to observed news sentiment. |
| [S8 — ML ensemble](../../src/strategies/s08_ml_ensemble.py) | Feature scorer/vote: RSI [FM-042], momentum [FM-031 active; FM-023 legacy], `macd_hist_z` [FM-053], relative ATR [FM-041], volume ratio [FM-062], trend-strength z-score [FM-064], trend [FM-054]. Optional BitNet packet: body ratio [FM-010], retest depth [FM-021], displacement [FM-020], relative ATR [FM-041], sweep age [FM-065], double sweep [FM-060]. Feature transforms, votes, blend weights and model score [no single FM: policy/model composition].<br>**Configured policy inputs [no FM]**, `strategy_engine.s08_ml_ensemble`: `min_score`, `min_confidence`, `bitnet_weight`, `feature_weight`, `rsi_weight`, `momentum_weight`, `macd_weight`, `volume_weight`, `trend_weight`, `conf_base`, `conf_scale`, `volume_score_scale`, `macd_atr_scale`, `rsi_vote_buy`, `rsi_vote_sell`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | Bounded feature score blended with optional model score; falls back to feature score on unavailability/error. Direction by indicator vote; BREAKOUT/TRENDING or PULLBACK/RANGING. Confidence is affine/clipped score; standard geometry. | Decide raw versus standardized MACD meaning and ATR conditioning (SB-07). Bind optional model packet to verified artifact/preprocessing. Preserve model-specific schema separately from named rule inputs. | Record feature score, model status/raw score, blend weights, fallback reason and directional votes. Do not label fallback as model inference or the ensemble score as calibrated quality. Policy/artifact binding must be reviewed. |
| [S9 — pattern recognition](../../src/strategies/s09_pattern_recog.py) | Directional pattern evidence [FM-144] consumes hammer [FM-107], lower pin [FM-105], dragonfly doji [FM-110], bullish engulfing [FM-112], morning star [FM-120], shooting star [FM-108], upper pin [FM-106], gravestone doji [FM-111], bearish engulfing [FM-113]. Pattern weights [no FM: configuration]; trend [FM-054], momentum [FM-031 active; FM-023 legacy], volume ratio [FM-062].<br>**Configured policy inputs [no FM]**, `strategy_engine.s09_pattern_recog`: `min_pattern_score`, `min_confidence`, `trend_step`, `momentum_min`, `momentum_step`, `volume_ratio_min`, `volume_step`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. Shared pattern policy [no FM]: `strategy_context.pattern_weights` and its `pattern_weights_version` metadata. | REVERSAL; TRENDING when trend nonzero, otherwise RANGING. Direction is stronger pattern side, ties reject. Score is best pattern evidence; confidence adds confirmations. Standard geometry. | Version the pattern weights and declare helper dependencies, completed-bar timing and tie policy. Keep present same-bar behavior distinct from S14's next-bar confirmation. | Record winning pattern evidence and confirmation increments separately; unchanged behavior is the proposed starting baseline, not full semantic certification. |
| [S10 — trap/sweep](../../src/strategies/s10_trap_strategy.py) | Sweep detection [FM-059], sweep age [FM-065], double sweep [FM-060], signed liquidity sweep [FM-058], HH/LL [FM-055 / FM-056], last swing high/low prices [FM-066 / FM-067], body ratio [FM-010], displacement [FM-020], volume ratio [FM-062]. Freshness/body thresholds and intent labels [no FM: strategy policy].<br>**Configured policy inputs [no FM]**, `strategy_engine.s10_trap`: `trap_min_disp_strength`, `reversal_body_ratio`, `min_confidence`, `max_candles_since_sweep`, `base_confidence`, `liquidity_sweep_step`, `disp_step`, `double_sweep_step`, `volume_ratio_min`, `volume_step`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | LIQ_SWEEP/VOLATILE with direction from close returning across a swing after freshness/body gates. Score is capped positive displacement, otherwise body ratio. Standard geometry; signed liquidity sweep is treated as any-side bonus. | Restore typed swing prices (SB-02) and evidence identity. Preserve any-side versus side-matched distinction; any change requires policy review. | Record swept level, direction, freshness and each bonus. Keep strategy intent labels separate from proof of the CRT execution lifecycle. |
| [S11 — zone retest](../../src/strategies/s11_zone_retest.py) | Trend [FM-054]; order-block presence/distance [FM-097 / FM-075], FVG presence/distance [FM-098 / FM-076], breaker presence/distance [FM-099 / FM-077], mitigation-block presence/distance [FM-100 / FM-078]. Near-distance threshold, minimum count and local agreeing-zone count [no FM: strategy policy/composition].<br>**Configured policy inputs [no FM]**, `strategy_engine.s11_zone_retest`: `near_distance`, `min_zones`, `base_confidence`, `zone_step`, `min_confidence`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | PULLBACK/TRENDING in trend direction. Score is agreeing count / 4; confidence increases with count. Standard geometry. Current count uses nonnegative near distances without zone-side identity. | Supply typed side/identity/bounds and establish direction-compatible evidence (SB-05). Decide whether policy means proximity, touch or a temporal retest; keep tanh and proximity units distinct. | Report direction-compatible zones and the actual temporal evidence required by the reviewed policy. A near-zone count must not be presented as a proven retest sequence. |
| [S12 — liquidity magnet](../../src/strategies/s12_liquidity_magnet.py) | Trend [FM-054], liquidity pressure/proximity score [FM-026], liquidity distance [FM-025], PDH/PDL signed distances [FM-079 / FM-080], EQH/EQL presence [FM-101 / FM-102], EQH/EQL signed distances [FM-081 / FM-082]. Reach, pressure and nearness thresholds; source count [no FM: strategy policy/composition].<br>**Configured policy inputs [no FM]**, `strategy_engine.s12_liquidity_magnet`: `reach`, `pressure_min`, `near_liquidity`, `base_confidence`, `source_step`, `pressure_step`, `min_confidence`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | LIQ_SWEEP/TRENDING in trend direction when pressure and ahead-source gates pass. Score is capped pressure; confidence adds source count/nearness. Standard geometry. | Declare signed tanh-space reach versus unsigned proximity, with source availability and identity. Preserve explicit trend-based directional policy. | Record supporting sources and proximity/pressure meaning. This is a liquidity-location hypothesis; the label alone does not prove an actual sweep event. |
| [S13 — rejection block](../../src/strategies/s13_rejection_block.py) | Bull/bear rejection-block presence [FM-124 / FM-125], bull/bear rejection distances [FM-126 / FM-127], upper/lower pin flags [FM-106 / FM-105], lower/upper rejection intensity [FM-117 / FM-119], signed rejection intensity [FM-116]. Proximity/intensity thresholds and contradictory-side veto [no FM: strategy policy].<br>**Configured policy inputs [no FM]**, `strategy_engine.s13_rejection_block`: `near_distance`, `min_intensity`, `base_confidence`, `intensity_step`, `signed_step`, `min_confidence`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | REVERSAL/RANGING for exactly one eligible side. Score is capped selected-side intensity; confidence adds intensity/sign support. Standard geometry. Both-side eligibility rejects. | Keep presence separate from zero distance; declare distance units and side identity, preserving contradictory-side rejection. | Record selected side/block, intensity and contradiction/no-block reasons. Preserve current local behavior pending complete semantic review. |
| [S14 — schema patterns](../../src/strategies/s14_schema_patterns.py) | Hammer [FM-107], shooting star [FM-108], bullish/bearish engulfing [FM-112 / FM-113], morning star [FM-120], dragonfly/gravestone doji [FM-110 / FM-111]; inside-bar/doji filters [FM-114 / FM-109], body size [FM-001], upper/lower wick ratios [FM-103 / FM-104], engulfing strength [FM-118], compression [FM-115]; candle open/close [FM-085 / FM-088], timestamp [no FM: bar identity]. Armed prior signal record [no separate FM: strategy state]; next-contiguous-bar confirmation predicate [FM-128].<br>**Configured policy inputs [no FM]**, `strategy_engine.s14_schema_patterns`: `min_wick`, `min_body_atr`, `base_confidence`, `pattern_step`, `engulf_step`, `compression_step`, `min_confidence`, `score_scale`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | REVERSAL/RANGING only after FM-128 next-contiguous-bar direction confirmation. Arming returns NO_TRADE. Successful score is stored pattern count / configured scale, capped; confidence carries setup evidence. Standard geometry at confirmation close. | Observe every bar (SB-03); join armed setup to confirming bar, handle gap expiry and duplicates without future knowledge. | Expose ARMED/CONFIRMED/EXPIRED lifecycle in proposed envelope while retaining legacy result. Record setup and confirmation identities and explicit expiry reason. |
| [S15 — structure/momentum](../../src/strategies/s15_structure_momentum.py) | Body ratio [FM-010], momentum [FM-031 active; FM-023 legacy], relative ATR [FM-041]; rolling momentum/ATR buffers [no separate FM: strategy state]. Body/momentum/ATR magnitude bands [FM-071 / FM-073 / FM-072]; HL/LH [FM-121 / FM-122], MACD line/signal/raw histogram [FM-047 / FM-048 / FM-049], EMA spread [FM-030 active; FM-022 legacy], sideways [FM-123], raw volume [FM-089], volume spike [FM-063]. Window length and minimum bands [no FM: configuration/policy].<br>**Configured policy inputs [no FM]**, `strategy_engine.s15_structure_momentum`: `base_confidence`, `spike_step`, `min_confidence`, `band_window`, `min_body_band`, `min_momentum_band`, `min_atr_band`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | BREAKOUT/TRENDING when accepted magnitude bands and directional conjunction pass. Warmup returns NO_TRADE; score equals confidence. Standard geometry. | Advance chronological bar history once per closed bar (SB-03); bind band encoder/config and warmup/window identity. | Record bands, history coverage, conjunction and spike bonus. Distinguish warmup from no setup; demonstrate identical live/replay observation windows. |
| [S16 — structural target](../../src/strategies/s16_structural_target.py) | Trend [FM-054], relative ATR [FM-041] and price ATR [FM-074]; exact PDH/PDL [FM-149 / FM-150], EQH/EQL [FM-151 / FM-152] with presence [FM-101 / FM-102]; rejection near-edge prices/side [FM-142], presence [FM-124 / FM-125]. Source IDs, formation/availability timestamps and observed-bar cutoff [no FM: identity/causal admission]; reward/risk predicate [FM-129]; nearest-ahead selection [no FM: strategy policy].<br>**Configured policy inputs [no FM]**, `strategy_engine.s16_structural_target`: `rr_multiple`, `base_confidence`, `rr_step`, `rr_cap`, `min_confidence`, `score_rr_scale`. Geometry parameters [no FM]: `sl_atr_mult`, `tp_rr_ratio`. | BREAKOUT/TRENDING toward the nearest eligible exact price ahead of entry. ATR stop; TP equals source price. Invalid/missing/future provenance makes that candidate unavailable; no tanh fallback. Score is scaled/capped reward/risk; confidence remains policy. | Implemented on 2026-10-28: registered exact prices and source provenance carried through typed context (SB-06). Preserve FM-129 and downstream risk/planner separation. | Scoped source/context/strategy tests pass; broader semantic/economic certification and live bar-delivery coverage remain pending. |
| [S17 — active range](../../src/strategies/s17_active_range.py) | Nearest active swing high/low prices [FM-140 / FM-141], trend [FM-054], candle open/close [FM-085 / FM-088]; interval width, edge fraction and stop buffer [no FM: strategy geometry/policy]; reward/risk predicate [FM-129].<br>**Configured policy inputs [no FM]**, `strategy_engine.s17_active_range`: `edge_fraction`, `min_range_atr`, `rr_multiple`, `base_confidence`, `rr_step`, `rr_cap`, `min_confidence`, `score_rr_scale`. Geometry parameters [no FM]: `stop_buffer_atr`, `sl_atr_mult`, `tp_rr_ratio`. | PULLBACK/RANGING at interval edge with candle/trend agreement. Stop outside edge, target opposite level; score is scaled/capped R multiple. | Restore level context (SB-02). Carry level identity and either prove equal founding/formation for MKT-Z01 or retain an explicitly distinct interval meaning (SB-09). | Reference both levels, interval identity, edge test and geometry. Do not certify canonical founding-range membership from two prices alone. |

### Input FM annotation key and shared dependencies

Square brackets in **Current inputs and state** identify the declared formula quantity or explicitly identify non-FM context, state or policy. They are not certification of the whole strategy, its encoding, its caller handoff or its implementation status. The rows remain this review's dependency snapshot; concurrent correction work is not marked closed by these annotations. Full feature dictionaries passed to scorers do not mean every dictionary field is consumed; S1 lists the fields actually read by its delegated scorer.

Shared by all rows: candle close [FM-088], relative `atr` [FM-041] and its price-unit recovery [FM-074]. Where an input candle includes open/high/low/volume, their source identities are open [FM-085], high [FM-086], low [FM-087], volume [FM-089]; presence in the candle dictionary does not prove every strategy reads each field. Candle timestamp, instrument/timeframe and bar identity [no FM: identity metadata]; account/instrument sizing, pip conventions, ROI fill fractions, thresholds, weights and SL/TP configuration [no FM: configuration/execution or strategy policy]. A buffer can contain FM-valued observations without the buffer or its update schedule having an FM identity.

Normalization is explicit: the active version `v2_htfcrt_2026_08` selects `feature_pipeline.normalization_basis = atr_absolute`. Thus pipeline `ema_spread` and `momentum_score` use [FM-030] and [FM-031]; legacy `atr_relative` selects [FM-022] and [FM-023]. This records the selected mathematics, not closure of the existing ontology active-flag discrepancy. Wick-ratio pattern inputs are [FM-103 / FM-104], rather than assuming the similarly named composition entries [FM-011 / FM-012] are interchangeable. Session [FM-052] identifies the declared session feature; the named rule-side label and trained ordinal representation still have distinct boundaries.

Verification authorities: [market ontology](../../configs/formulas/market_ontology.yaml), [registry dispatch](../../src/features/registry/derived_registry.py), [pipeline](../../src/features/feature_pipeline.py), [shared strategy helpers](../../src/strategies/base_strategy.py), [typed context and pattern helpers](../../src/features/strategy_context.py), [confirmation predicate](../../src/features/confirmation_state.py), [CRT wrapper's actual field reads](../../src/engines/crt_engine.py), and the individual strategy sources linked in each row. The initial review found no dedicated FM declarations for `bb_upper` / `bb_lower`; section 10 supersedes that registration gap with FM-147 / FM-148, preserving their existing pipeline producer. They are not assigned the RSI or ATR FM simply because those quantities support their consumer.

### Configuration inputs: weights, thresholds and geometry

The **Configured policy inputs [no FM]** additions in every current-input cell list the exact keys required by that strategy's source configuration declaration. Their section path is shown once per row; configuration overrides supplied to constructors remain subject to the same required keys. The annotation does not change config values, certify parameter calibration or activate any proposed behavior. Source-required keys are distinguished from a claim that every key changes every branch: for example, S16/S17 pass explicit structural geometry, so their loaded `tp_rr_ratio` is not the authority for the selected structural target.

Weights allocate contribution: S1's `crt_engine.score_component_weights` weights sweep/breakout/retest/time, S8's `bitnet_weight` / `feature_weight` blend scorers, and its RSI/momentum/MACD/volume/trend weights combine feature evidence. S9's `strategy_context.pattern_weights` weights directional pattern evidence under FM-144. The configured weights are HOW-owned inputs; FM-144 identifies the evidence calculation, not an FM identity for each configured weight value.

Thresholds gate conditions: examples are S1's `min_score`, per-strategy `min_confidence`, S2's RSI limits, S6's spread/session/MACD limits and S15's minimum magnitude bands. Confidence increments, score scales, time-decay settings, history lengths and geometry multipliers are additional policy inputs, not all thresholds and not all weights. S1's delegated `scoring_engine` list includes only keys read by `compute_scores`; unrelated neural/LLM scorer configuration is not attributed to that call.

Shared helper inputs also include `strategy_context.roi_fill_fraction_min` / `roi_fill_fraction_max`, and the legacy sizing path's `legacy_lot_step` / `legacy_max_lots` [no FM: ROI/sizing policy]. Instrument/account configuration continues to own capital, risk budget, conversion and contract facts; these are separate from the per-strategy signal weights and gates. Intent construction separately consumes `strategy_context.invalidation_atr_multiple` [no FM: intent policy], rather than turning it into a direct trigger input for every strategy. Exact parameter names in the rows are verified against the linked strategy source declarations and the inspected active config; no parameter values were changed by this update.

### Implementation and review gate

This section is a documentation deliverable. Targets remain **PROPOSED / NOT IMPLEMENTED BY THIS UPDATE**. First close named-session/context and per-bar scheduling corrections, then the specific formula/zone-side/target-precision findings; resolve policy choices before changing trading rules. Register proposed envelope schemas before implementation and prove each admitted strategy's missing-input, timing, geometry and live/replay behavior. Only then update its fixed/implemented/aligned status independently. Model binding and outcome evidence remain additional gates.

## 9. Existing FM semantic-equivalence and reuse check

This source-level check revisits the items described as having no standalone FM in section 8. **If a calculation represents an existing FM quantity or predicate, reuse its canonical implementation rather than registering a duplicate or retaining local formula math.** Establish equivalence through inputs, units, normalization, sign, output type, timing, availability and invalid/absent behavior. Similar names, arithmetic operators or business themes are not sufficient.

This is a review result, not an implementation change or a new parity proof. Existing runtime findings remain open. The sources below were checked for the named operations; concurrent implementation work must be rechecked before claiming closure.

### Confirmed equivalent and existing reuse

| Strategy / operation | Existing FM | Source-level result and action |
|---|---|---|
| [S4 normalized EMA spread](../../src/strategies/s04_stat_arb.py) | **FM-030** | **CONFIRMED equivalent quantity; reuse required.** Local `(ema_fast - ema_slow) / (atr * close)` repeats [canonical `ema_spread_atr`](../../src/features/derived_math.py). Replace the duplicated quantity through the public formula authority, retaining strategy eligibility guards and defined invalid/warmup behavior. Contraction, contiguity, thresholds and confidence remain policy. This is SB-04, not a missing FM registration. |
| [S1 delegated displacement rescale](../../src/strategies/s01_crt_wrapper.py) | FM-029 | **CONFIRMED already reused** by [CRT scoring](../../src/engines/scoring_engine.py) through the FM resolver. The aggregate sweep/breakout/retest/time score is a separate policy composition, not another name for FM-029. |
| [S2](../../src/strategies/s02_mean_reversion.py) / [S5](../../src/strategies/s05_grid.py) directional rejection | FM-143 | **CONFIRMED already reused:** `rejection_support`. The helper does not own RSI/grid triggers or confidence increments. |
| [S5](../../src/strategies/s05_grid.py) / [S7](../../src/strategies/s07_news_sentiment.py) directional zone proximity | FM-145 | **CONFIRMED already reused:** `zone_proximity`. Strategy reference price, configured radius, thresholds and subsequent composition remain explicit caller/policy inputs. |
| [S9 directional pattern evidence](../../src/strategies/s09_pattern_recog.py) | FM-144 | **CONFIRMED already reused:** `pattern_evidence_score`. Directional winner/tie policy and confidence increments are not the formula itself. |
| [S14 next-contiguous-bar confirmation](../../src/strategies/s14_schema_patterns.py) | FM-128 | **CONFIRMED already reused:** `wait_for_next_candle`. The armed record, pattern subset, pattern-count score and scheduling remain separate responsibilities. |
| [S15 magnitude bands](../../src/strategies/s15_structure_momentum.py) | FM-071 / FM-072 / FM-073 | **CONFIRMED already reused** through the shared magnitude encoder. Strategy history buffers, observation schedule, accepted minimum bands and directional conjunction remain policy/state. |
| [S16 compressed-distance recovery](../../src/strategies/s16_structural_target.py) | FM-134–139 | **Historical reuse, superseded for S16 on 2026-10-28:** the canonical inverse remains valid, but S16 now uses exact prices and causal provenance; see section 11. Other consumers of the bounded inverse are unchanged. |
| [S16](../../src/strategies/s16_structural_target.py) / [S17](../../src/strategies/s17_active_range.py) reward/risk eligibility | FM-129 | **CONFIRMED already reused:** `reward_risk_clears`. It returns a predicate, not a numeric score; target selection and scaled reward/risk scores cannot be replaced by that boolean. |

### Related FM does not establish equivalence

| Strategy-local calculation | Related FM | Equivalence result |
|---|---|---|
| S2/S8 RSI distance from neutral | FM-068 RSI state | **NOT EQUIVALENT:** continuous distance from 50 differs from an overbought/oversold state with its own thresholds and boundary comparisons. Do not substitute based on the shared RSI input. |
| S8 clipped momentum magnitude | FM-073 momentum magnitude | **NOT EQUIVALENT:** `min(abs(momentum), 1)` is continuous; FM-073 produces historical percentile bands. A substitution changes strategy policy and needs explicit review. |
| S11 near-zone count | FM-142 bounds / FM-145 proximity | **NOT EQUIVALENT:** typed bounds or directional proximity are neither a count of zones nor a temporal retest. Reuse them for their declared subquantities when correcting SB-05; they do not supply the whole decision sequence. |
| S12 eligible liquidity-source count | FM-025 distance / FM-026 proximity score | **NOT EQUIVALENT:** counting qualifying sources differs from distance/proximity strength. The strategy already consumes the registered distance/score as inputs. |
| S14 pattern-count score | FM-144 pattern evidence | **NOT EQUIVALENT:** counting the strategy's eligible patterns differs from the maximum weighted directional evidence used by FM-144. FM-128 still owns its separate confirmation predicate. |

### No exact existing FM equivalent established

The inspected [ontology](../../configs/formulas/market_ontology.yaml) and [registry](../../src/features/registry/__init__.py), compared with the linked strategy implementations, do not establish an exact existing FM for:

- At the pre-registration checkpoint, S2's `bb_upper` / `bb_lower` had pipeline producers but no dedicated FM declarations. Section 10 subsequently registers them as FM-147 / FM-148. They remain market input quantities, distinct from strategy policy.
- S3/S6/S10/S13 local score and decision compositions; S6's histogram-cross decision and buffer state; S5's grid construction/selection; S17's interval position and edge-entry policy.
- S1's aggregate CRT score, S7's zone-proximity × trend-strength score, S8's local transforms/vote/blend, and S11/S12/S14/S15 local count/confidence/history compositions beyond the registered suboperations listed above.

These are **no exact match found in the inspected authorities**, not proof that each needs a new FM. A new reusable market quantity requires reviewed meaning and registration first. Strategy-specific composition stays with strategy policy unless an existing contract establishes the same quantity. Configured weights/thresholds, identity metadata and buffers do not become missing FM formulas merely because they participate in a calculation.

### Reuse acceptance boundary

For each future correction, identify the existing FM and canonical public callable, preserve required guards and caller representations, and test valid, invalid, warmup and boundary cases. A related FM with different units, chronology or missing behavior must not be substituted silently. FM-030's ownership correction is confirmed here; actual migration, regression evidence and fixed/implemented/aligned tracker statuses require the separate implementation change. No source code, model inputs, configuration values or formula registrations were changed by this documentation update.

## 10. First price FM registration batch

Date: 2026-10-27. This subsequent implementation batch registers the first two recommended families. Earlier review statements are point-in-time findings; registration alone does not close the SB runtime findings or certify a strategy as aligned. **Follow-up 2026-10-28:** section 11 implements exact-price publication and the scoped S16 migration; the pending-publication statements below describe the registration checkpoint.

| FM | Registered quantity | Canonical authority and status |
|---|---|---|
| FM-147 | `bb_upper` | Existing `FeaturePipeline.compute_indicators`: configured rolling mean plus configured multiplier times sample standard deviation (`ddof=1`). Existing S2 context input; mathematics unchanged. |
| FM-148 | `bb_lower` | Same existing producer, subtracting the deviation term. Full-window warmup remains NaN; flat prices yield coincident bands once the window is available. |
| FM-149 | `pdh_level` | New registered reader in `features.smc.levels`: exact high of the last caller-supplied CLOSED D1 parent. None before a parent is available. Runtime publication pending. |
| FM-150 | `pdl_level` | Exact low of that same closed parent, with the same absence rule. Runtime publication pending. |
| FM-151 | `eqh_level` | Exact price of the EQH SwingPoint selected by the existing causal `find_equal_clusters`, preserving its tolerance, maximum-swing parameters and most-recent-member selection. None when absent. Runtime publication pending. |
| FM-152 | `eql_level` | Exact price of the EQL SwingPoint from that same finder. None when absent. Runtime publication pending. |

All six declarations have lifecycle **registered**, with no canonical feature-vector slot. FM-147/148 describe already-produced band columns; FM-149–152 have canonical callable dispatch but are **inactive for runtime publication**. They are not added to trained model inputs. Call exact-level readers through the public formula API, for example `compute_derived("pdh_level", d1_parent_history=closed_parents)` or `compute_derived("eqh_level", window=causal_bars, k=k, atr=atr_price, tolerance_atr=tolerance, max_swings=max_swings)`. Caller-supplied ATR here is price-unit ATR, matching the existing finder/distance contract.

The new readers return source prices; they do not invert tanh or choose the nearest target ahead of entry. Parent aggregation/calendar admission stays with the existing D1 builder. EQH/EQL causality stays with the existing cluster finder. A scalar price does not carry formation, availability or instrument identity: the separately reviewed context-envelope integration must transport that provenance and validate the completed-bar join before S16 consumes these values. No source metadata is invented from the current timestamp.

Focused tests in [test_strategy_price_fm_registration.py](../../tests/test_strategy_price_fm_registration.py) verify all six identities and empty vector bindings, Bollinger sample standard deviation/full-window warmup/flat-price behavior and prefix consistency, exact closed-parent prices after distance saturation, and EQH/EQL confirmation delay, source selection, tolerance and unavailable cases. **Six tests passed.** Existing pipeline formulas and existing distance/presence helpers were not changed; live/backtest callers, S16 target selection, configuration and model artifacts were not migrated.

Pre-change required registration floor: **94 passed, 4 failed**. Failures were an existing unresolved `hour_of_day` consumer reference (`s06_scalping`), lint-universe reconciliation and the two census/adjudication freshness checks. Post-change construction validation also returned **94 passed, 4 failed**; its failure tail includes census freshness/adjudication, and unrelated shared production-config changes prevent isolated global completion. Documentation checks returned **16 passed, 1 existing citation failure**. The [completion manifest](../governance/build_manifests/CH-strategy-price-fm-registration-20261027.completion.json) records these checks and shared-tree blockers. No repository-wide completion or semantic certification is granted by this registration batch. Remaining RSI-distance, interval-position, MACD/ATR and numeric reward/risk candidates remain proposals, not registered identities.

## 11. S16 exact-price integration

Implemented 2026-10-28, tracked as **F-127 / SB-06 scoped correction**. S16 now consumes the exact registered PDH/PDL/EQH/EQL prices and FM-142 rejection near edges. It selects the nearest eligible price ahead of entry; source prices and valid provenance are required. A missing/invalid candidate can be skipped in favor of another valid one; compressed distance is never a fallback. Stop sizing, the configured reward/risk multiple, FM-129, confidence/score policy and downstream planner/risk ownership remain separate.

[ExactTargetPublisher](../../src/features/structural_target_context.py) is instantiated per pipeline run. It uses registered FM-149..152 readers and the existing causal source finders, with the same finder parameters as current distance producers. Each record includes a stable ID, originating source-bar timestamp and first causally observed availability timestamp. IDs use kind, source time, exact price, instrument and timeframe, rather than rolling array offsets. D1 prices come only from ParentCandleBuilder's closed history. Rejection targets remain bearish block low for BUY and bullish block high for SELL. An anonymous frame publishes no target records, rather than inventing instrument identity.

The pipeline emits these as non-vector columns. The existing typed [context schema and transport](../../src/features/strategy_context.py) carry them beside canonical features to strategy callers. S16 requires finite positive prices, nonempty IDs and `formed_at <= available_at <= observed_bar_time`; malformed, numeric-encoded or missing timestamps do not qualify. Formation is the originating source candle/parent period; availability is the observed publication bar, not an inferred calendar close or a timestamp copied from a later observation. This is logical source provenance, not a claim of a cryptographic artifact seal.

Affected suite before this change: **98 passed, 1 failed** (existing stale slot-coverage expectation). After implementation: **115 passed, 1 failed**, with the same named coverage assertion. All **17 new exact-target tests pass**, covering exact 20-ATR targets, no compressed fallback, both directions, nearest-source and rejection near-edge selection, invalid/future/missing provenance, D1 admission, causal EQH confirmation, stable IDs under index rebasing, source publication, both context compositions and S16 invocation.

A before/after synthetic XAUUSD fixture with 220 M15 rows and an explicit UTC test calendar produced the identical **142 × 79** canonical-vector hash: `d09a07857d7781aa91f6b7501d4ba15d29b8aa725a5b663c4503246bcc08aaa2`. No trained vector/model artifact or production config was changed by this correction. This is a bounded numeric regression, not a historical ledger, economic or full live/replay parity claim.

Full semantic certification, live preflight/bar-delivery gaps and FeatureStore history completeness remain open. Source availability from a truncated observation history is conservative to that admitted history; it does not assert an earlier unobserved publication. See the [impact](../governance/build_manifests/CH-s16-exact-target-integration-20261028.impact.json) and [completion](../governance/build_manifests/CH-s16-exact-target-integration-20261028.completion.json) records for construction status.

Construction validation returned **89 passed, 5 failed**, with census/adjudication failures and shared-checkout config surfaces blocking completion. The attempt began before finding-format corrections; corrected current-findings/topic checks subsequently passed **14 tests**. Existing source-citation drift remains open. These results do not negate the scoped S16 tests or grant repository-wide completion.

## 12. S1 observation evidence correction

Date: 2026-10-28. **Scoped correction implemented; full S1 semantic certification open.**

S1's supplied candle timestamp now survives both signal and no-trade outputs,
normalized to UTC. Missing/invalid time stays explicitly unavailable (`ts=""`),
without changing legacy decisions or inventing processing-time bar identity.
Naive runtime timestamps use the existing UTC convention. The timestamp is the
supplied bar key; this correction does not infer candle-close availability.

An additive optional `StrategyResult.reason` preserves returned and raised CRT
scorer failures, distinct from low-score, no-direction, invalid-price/ATR and
sizing vetoes. Serialization retains the reason; older records deserialize
with an empty reason. Other strategies retain their timestamp defaults.

The [focused tests](../../tests/test_s1_observation_evidence.py), live-context
tests and orchestrator tests passed **69 tests**. Controlled scorer/sizing cases
retain BUY/SELL direction, score and SL/TP geometry. This is synthetic adapter
evidence, not historical performance or a live-delivery parity claim. The
pre-change focused baseline was **66 passed, 1 failed**, with the existing
three source-citation drifts. The broader pre-change ownership/census run was
interrupted after partial progress; it is not a passing baseline.

**Active input identity correction:** with active `feature_pipeline.sweep_semantics`
set to `e01_lifecycle`, the named `sweep_detected`, `double_sweep`,
`candles_since_sweep` and `retest_depth` inputs select **FM-091/092/093/095**.
The earlier FM-059/060/065/021 table entries describe the legacy selection.
Body/displacement/ATR remain FM-010/020/041; delegated rescaling calls FM-029.
Weights, thresholds, confidence and suggested geometry remain policy inputs.

**Still open:** the grounding query for `feature_pipeline:retest_depth` returns
**UNKNOWN/unmapped**, describing an EMA-band measurement rather than MKT-Z06.
S1 does not prove a CRT event sequence. Its unsigned sweep can support a
trend-directed BUY despite opposite BOS; sufficient depth can select PULLBACK
without BOS agreement. Tests preserve those existing policies rather than
silently redefining them. Source/feature presence does not certify setup
identity, calibration or profitability. Full observation scheduling/live
coverage, setup/outcome joins and semantic certification remain open.

See [impact](../governance/build_manifests/CH-s1-observation-evidence-20261028.impact.json)
and [completion](../governance/build_manifests/CH-s1-observation-evidence-20261028.completion.json)
for the mechanically bounded construction status.

Final saved-audit follow-up: per-strategy `ts` and `reason` also survive
`_build_audit_record`, rather than being dropped at that projection. The final
affected regression selection returned **91 passed, 2 failed**. Both failures
are in the session-log floor: the historical prefix already contains 318
recognized entries (limit 30) and entries 65/67/73/75 missing `Open Questions`.
This change's own log entry has all required fields. Existing citation drift
also remains open. Required ownership/census construction attempts were
interrupted and are **not completed/passed**; global construction remains BLOCKED.

## 13. S3 review and observation evidence correction

Date: 2026-10-28. **Scoped timestamp/reason corrections implemented and tested;
full S3 semantic certification remains open.**

Inputs traced through the pipeline, typed strategy context, live hook and replay
caller: signed BOS [FM-057], relative volume [FM-062], trend [FM-054], confirmed
swing prices [FM-066/067], current-bar prior-reference pierce flags `higher_high`
and `lower_low` [FM-055/056], displacement [FM-020], active normalized momentum
[FM-031], EMA prices [FM-043/044], close [FM-088], relative ATR [FM-041] recovered
to price ATR [FM-074]. Timestamp is bar identity, not a new FM. Swing-price
context is separate from pivot flags and trained vectors. The pipeline delays
confirmed swing publication by its configured swing window; the BOS and pierce
conditions use the previous published references. This is not proof of an
independent fresh breakout or one entry per setup.

Configuration owns `breakout_atr_mult`, `min_volume_ratio`, `sl_atr_mult`,
`tp_rr_ratio`, `min_confidence`, `base_confidence`, `disp_strength_min`,
`disp_step`, `momentum_min`, `momentum_step`, `structure_step`, `ema_step`,
and `score_without_displacement`. These are policy parameters, not new FMs.
The active values at review were 0.5 breakout margin, 1.3 minimum volume,
1.0 stop multiple and 2.5 target R multiple. Entry remains candle close;
BUY stop is below the upper swing and SELL stop above the lower swing.
The existing account sizing/planner/risk authorities retain their roles.

**Reviewed behaviours preserved:** BOS is reduced to any nonzero side, with
direction selected by trend and price conditions. EMA evidence is alignment,
not a crossover. Sustained conditions can emit on consecutive bars. With the
same synthetic conditions and controlled sizing, zero displacement produces
score 0.5, but displacement 0.0001 produces score 0.0001; both confidence values
are 0.8. That score discontinuity and its consensus contribution remain an
explicit policy question, not a silently corrected FM formula.

**Corrections:** S3 now retains supplied UTC bar identity on signals and all
explicit no-trade returns. Missing/invalid time stays empty without changing
legacy decisions. Seven veto reasons distinguish no BOS, insufficient volume,
missing swing context, invalid price/ATR, no eligible breakout, insufficient
confidence and sizing rejection. Existing JSON and per-strategy audit paths
retain `ts` and `reason`. Input exceptions retain the existing propagation and
orchestrator fallback semantics; their reason coverage is not closed here.
Module descriptions now reflect those actual rules and configured increments.

**Semantic grounding:** `feature_pipeline:break_of_structure` is **GROUNDED**
to MKT-C01, encoded as a signed beyond-reference condition; its recorded absence
divergence conflates missing reference with inside. The query for
`feature_pipeline:last_swing_high_price` returns **UNKNOWN**, with no declared
representation. Its FM-066 registration/producer does not constitute a meaning
binding. No concept contract was invented or amended by this correction.

**Verification:** pre-change focused baseline **72 passed, 1 failed**, the
existing three source-citation drifts. After implementation, S3/S1 observation,
orchestrator, live-context and price-FM suites passed **95 tests**, including
all explicit S3 vetoes and saved-audit projections. Synthetic fixtures hold
account sizing constant; no historical frequency, profitability, calibrated
confidence, live-delivery parity or full semantic certification is inferred.
See [impact](../governance/build_manifests/CH-s3-observation-evidence-20261028.impact.json)
and [completion](../governance/build_manifests/CH-s3-observation-evidence-20261028.completion.json)
for the bounded construction status.

Construction validation was executed: **65 passed, 3 failed** in the required
targets, including census freshness/adjudication failures. Undeclared governed
surfaces elsewhere in the shared checkout also block completion. The validation
state was `d23701efbcc2+769ffe0a6feb`; subsequent status-only documentation/log
updates are separately bound in the completion record. Documentation/account-risk
checks returned **20 passed, 1 failed**, the same three pre-existing citation
drifts as the baseline. Global status is **BLOCKED**; scoped S3 evidence fixes
and the 95 focused passing checks do not grant full semantic certification.

## 14. S2 review and observation evidence correction

Date: 2026-10-28. **Scoped timestamp/reason corrections implemented and tested;
full semantic certification remains open.**

**Input trace:** RSI [FM-042, configured SMA gain/loss producer], numeric trend
[FM-054], exact pipeline Bollinger prices [FM-147/148, rolling mean plus/minus
configured multiplier times sample standard deviation, ddof=1], relative volume
[FM-062], inside-bar [FM-114], close [FM-088], relative ATR [FM-041] converted to
price ATR [FM-074]. Direction-specific rejection support [FM-143] calls the
existing canonical helper using lower pin/hammer [FM-105/107] for BUY and upper
pin/shooting star [FM-106/108] for SELL. Band prices are transported through the
existing typed named context beside the canonical features, not added to model
vectors or recomputed inside the strategy.

**Configuration-owned policy inputs:** `rsi_oversold`, `rsi_overbought`,
`bb_proximity_pct`, `sl_atr_mult`, `tp_rr_ratio`, `min_confidence`,
`base_confidence`, `rsi_extreme_low`, `rsi_extreme_high`, `rsi_extreme_step`,
`rejection_step`, `low_volume_ratio`, `low_volume_step`, `inside_bar_step`.
The active thresholds at review were strict RSI below 30 / above 70 and
band distance `abs(close-band)/close <= 0.002` (0.2%). Both band fields must be
supplied. The directional band proximity accepts either side; no touch,
return-inside, crossover or subsequent-bar reversal is required. Any opposing
numeric trend sign rejects; the strategy does not inspect trend strength.

**Output policy retained:** entry at close; stop 1.5 price ATR away and target
1.5 times entry-to-stop risk under the active config. TP is not the Bollinger
midpoint. Score remains capped normalized RSI distance from 50; confidence
adds configured extreme/rejection/low-volume/inside-bar increments. Synthetic
RSI 25 BUY passes at confidence 0.55 with all positive supporting flags absent;
right-side rejection raises it to 0.65, while wrong-side rejection adds nothing.
Those flags must still be supplied; absent required inputs are not assumed false.
Sustained conditions can emit on subsequent bars. No independent setup identity
or calibrated probability is established. RSI distance remains a proposed FM
candidate: FM-068's configured threshold state is not an equivalent quantity.

**Corrections:** S2 now preserves supplied UTC bar identity and all five explicit
veto reasons through result JSON and saved per-strategy audit projection. Missing
or invalid time is empty, preserving legacy decisions without inventing historical
identity. Input exceptions preserve the existing propagation/fallback semantics;
their reason coverage remains open. Source descriptions now state these actual
rules and distinguish suggested geometry from executable planner/risk authority.

**Meaning binding:** representation queries returned **UNKNOWN** for
`feature_pipeline:rsi_14` (unmapped measurement) and `feature_pipeline:bb_lower`
(no declared representation), and **GROUNDED** for `feature_pipeline:inside_bar`
to GP-09, with absence on the first bar or after a gap. FM registration and
production use do not by themselves certify the missing concept bindings.
No concept contract or FM was introduced in this scoped correction.

**Verification:** pre-change focused baseline **88 passed, 1 failed** (the same
three existing source-citation drifts). Post-change S2/S1/S3 evidence, orchestrator,
canonical context/price registration and live-context suites passed **136 tests**.
Fixtures isolate account sizing; directional bonuses, strict RSI boundaries,
either-side proximity, repeated conditions, score and BUY/SELL geometry are
preserved. No historical frequency, profitability or live-delivery parity claim.
See [impact](../governance/build_manifests/CH-s2-observation-evidence-20261028.impact.json)
and [completion](../governance/build_manifests/CH-s2-observation-evidence-20261028.completion.json)
for global construction status; full semantic/economic certification remains open.

Executed construction validation: **65 passed, 3 failed**, including census
freshness/adjudication failures; unrelated undeclared governed changes in the
shared checkout also block completion. Check state:
`d23701efbcc2+fd4b55357a52`. Subsequent status-only documentation/log updates
are separately bound in the completion record. Documentation/account-risk
checks returned **20 passed, 1 pre-existing citation failure**. Global status
remains **BLOCKED**; neither scoped implementation nor passing synthetic
regressions certifies S2's economics or complete semantic alignment.

## 15. S4 canonical spread and observation evidence correction

Date: 2026-10-28. **Scoped canonical-consumer and observation corrections
implemented and tested; full semantic alignment remains uncertified.**

Inputs: raw EMA prices [FM-043/044], relative ATR [FM-041], close [FM-088],
price ATR recovery [FM-074], RSI [FM-042], active normalized momentum [FM-031;
legacy FM-023 under other normalization configs], timestamp [bar identity] and
previous normalized spread/time [strategy state]. S4 now calls the registered
FM-030 callable resolved through `features.fm_resolve`; the duplicate local
subtraction/division is removed. It deliberately does not read `ema_spread`,
whose identity can be FM-022 under legacy configs. No canonical producer,
formula, model vector or artifact changes.

Policy parameters remain configuration-owned: `spread_atr_entry`, `sl_atr_mult`,
`tp_rr_ratio`, `min_confidence`, `base_confidence`, `excess_step`, `excess_cap`,
`rsi_confirm_buy`, `rsi_confirm_sell`, `rsi_step`, `momentum_confirm`,
`momentum_step`, `score_scale`. Contraction, strict entry boundaries, continuous
excess scaling and confidence composition remain strategy policy. Positive
momentum supports SELL and negative momentum BUY as extension evidence; these
are not silently flipped into reversal-direction confirmations.

The ratio can contract solely because ATR grows while both EMAs stay unchanged.
The label is EMA-spread fade, not a fitted statistical z-score or established
arbitrage/reversion probability. Entry remains close, with configured ATR stop
and fixed-R target; planner/risk retain execution authority.

S4 now retains supplied UTC bar time and seven explicit veto reasons through
JSON and saved per-strategy audit. Invalid/missing time stays empty. Raw time
continues to drive the existing contiguity check; state-update order is preserved.
A valid gap bar rejects and seeds a new reference for the next contiguous bar.
Invalid-price/ATR/EMA bars do not advance state; late RSI/momentum exceptions
still follow the prior update order and propagation. Exception-fallback reason
coverage remains open. Timestamp normalization grants no availability-time proof.

Verification: pre-change focused baseline **77 passed, 1 existing citation
failure**. Post-change canonical/state/gap/observer/schedule and S1/S2/S3
regressions passed **147 tests**. A separate old/new comparison over **160
synthetic observations** produced identical decisions, all numeric result/
geometry fields and previous-spread/time state, excluding intentionally changed
output timestamp/reason. Baseline source SHA-256:
`e6cd84659448176dc22ec674a46d0be78470bbdf7f49f42d184a0bb4273cef89`.
Sizing was controlled; this is not historical ledger or economic parity.

Still open: active replay remains `candidate`, not `every_bar`; live preflight
delivery gaps remain. Meaning queries for `feature_pipeline:ema_spread` and
`feature_pipeline:momentum_score` return **UNKNOWN**, with unmapped explanations
still referring to legacy FM-022/023 while the active config selects FM-030/031.
No missing meaning contract is invented here. This scoped SB-04 consumer fix
does not certify calibration, independent setups, observation parity or global
construction. See [impact](../governance/build_manifests/CH-s4-canonical-observation-20261028.impact.json)
and [completion](../governance/build_manifests/CH-s4-canonical-observation-20261028.completion.json).

Executed construction checks: **65 passed, 3 failed**, including census
freshness/adjudication failures; unrelated undeclared shared governed surfaces
also block completion. Check state: `d23701efbcc2+99fad442a0a0`. Subsequent
status-only docs/log updates are separately bound in the completion record.
Documentation/account-risk checks: **20 passed, 1 existing citation failure**.
Global status remains **BLOCKED**, distinct from the tested scoped consumer fix.

## 16. S5 review and observation evidence correction

Date: 2026-10-28. **Scoped observation/description corrections implemented
and tested; full semantic alignment and SB-08 business intent remain open.**

Inputs traced: confirmed swing prices [FM-066/067], close [FM-088], relative
ATR [FM-041] recovered to price ATR [FM-074], relative volume [FM-062],
ATR-volatility category [FM-050]. Canonical FM-145 proximity consumes typed
zone-side/bounds context [FM-142] for the proposed direction at the selected
grid price. FM-143 rejection support consumes the existing directional pin/
hammer/shooting-star flags [FM-105/106/107/108]. The canonical helpers are
called, not reimplemented. Named context remains separate from trained vectors.

Configuration owns `n_levels`, `proximity_atr_mult`, `sl_atr_mult`,
`tp_rr_ratio`, `min_confidence`, `min_range_atr`, `block_volatility_regime`,
`min_grid_step_atr`, `base_confidence`, `zone_proximity_threshold`, `zone_step`,
`low_volume_ratio`, `low_volume_step`, `rejection_step`; shared
`strategy_context.zone_proximity_radius_atr` controls FM-145's radius. Grid
construction/selection and confidence composition are strategy policy, not
automatically new market FMs.

**Current policy retained:** five configured intervals yield six endpoint-inclusive
prices. Nearest-level ties retain the lower index, and an exact central index
selects BUY. Candidate distance is admitted inclusively at the configured ATR
proximity; no actual touch or temporal rejection is established. Missing/incomplete
zone context rejects, while supplied context with no eligible zones permits a
base-confidence entry. Synthetic BUY: no eligible/opposite zones give score and
confidence 0.50; supporting zone proximity raises both to 0.60. Rejection and low
volume are also bonuses, not mandatory positive evidence. Required input flags
must still be supplied rather than assumed false.

FM-050 blocks the configured high-volatility category (active cutoff 2), not trend
direction or strength. S5 does not read `trend_bias`; its `RANGING` output is a
strategy label, not proof of a ranging market. Entry stays close, active stop
0.8 price ATR away, TP 1.2 times entry-to-stop risk rather than next-grid price.
Score remains equal to confidence, not independent evidence or a calibrated
probability. This module emits one suggestion; it does not place/manage a ladder,
accumulated positions or exposure. Persistent conditions may emit on later bars.

**Correction:** supplied UTC candle identity and nine explicit veto reasons now
survive JSON and saved strategy audits. Missing/invalid time is empty, without
changing legacy decisions or inferring availability. Descriptions now state the
actual count, tie/midpoint, volatility and optional evidence policies. No trading
rule, threshold, helper formula, geometry, activation or schema version changed.
Numeric/pattern exceptions retain existing propagation and fallback semantics;
their diagnostic coverage remains open.

Representation queries for `feature_pipeline:volatility_regime` and
`feature_pipeline:last_swing_low_price` return **UNKNOWN** (unmapped categorical
measurement / no declared representation). FM availability does not close
those meaning bindings. No canonical founding-range identity or independent
setup lifecycle is established by dividing latest swing prices into a grid.

**Verification:** pre-change focused baseline **88 passed, 1 existing citation
failure**. Post-change S5/S1/S2/S3/S4 evidence and strategy/context/live/price-FM
regressions passed **183 tests**, including all nine explicit vetoes, audit
projection, UTC/absent time, tie/midpoint/proximity boundaries, optional bonuses,
repeated conditions and BUY/SELL geometry. Sizing was controlled; no economic or
historical-frequency claim. See [impact](../governance/build_manifests/CH-s5-observation-evidence-20261028.impact.json)
and [completion](../governance/build_manifests/CH-s5-observation-evidence-20261028.completion.json)
for global construction status. Semantic certification, SB-08 intended policy,
live coverage and setup/outcome joins remain open.

Executed construction checks: **65 passed, 3 failed**, including census
freshness/adjudication failures. Unrelated undeclared governed changes in the
shared checkout also block completion. Check state:
`d23701efbcc2+aeecba1b5dee`; subsequent status-only docs/log updates are separately
bound in the completion record. Documentation/account-risk checks returned
**20 passed, 1 existing citation failure**. Global status remains **BLOCKED**,
distinct from the 183 passing focused checks and scoped implementation.

## 17. S6 review and observation evidence correction

Date: 2026-10-28. **Scoped observation/description corrections implemented
and tested; full semantic certification and zero-cross business policy remain open.**

Input trace: raw MACD histogram [FM-049, price-unit line minus signal; legs
FM-047/048], active normalized momentum [FM-031; FM-023 under legacy configs],
UTC bar-hour feature [FM-051], spread fraction [live FM-146 from request bid/ask;
replay configured simulated fraction], candle-range/price-ATR ratio [FM-024],
body ratio [FM-010], relative volume [FM-062], close [FM-088], relative ATR
[FM-041] recovered to price ATR [FM-074], and raw candle timestamp [bar identity].
No ordinal session/model-vector encoding is substituted for these named inputs.
The raw histogram is distinct from FM-053 z-score. Its configured threshold is
price-unit/instrument-sensitive; scale calibration is not certified here.

Configuration-owned policy: `macd_hist_min`, `momentum_min`, `sl_atr_mult`,
`tp_rr_ratio`, `min_confidence`, `session_hours_start`, `session_hours_end`,
`max_spread_pct`, `max_volatility_ratio`, `base_confidence`, `cross_step`,
`body_ratio_min`, `body_step`, `volume_ratio_min`, `volume_step`, `score_scale`.
The inspected active guard is inclusive UTC hours 7 through 17, spread fraction
at most 0.0003 (0.03%), and range/ATR ratio at most 2.0. The entire end hour
passes the hour-only condition, including an M15 bar keyed 17:45. These are
configured proxies, not proof of London/NY identity, liquidity or absence of news.

Each delivered raw histogram is appended before quote/session/quality vetoes;
gaps or unprovable adjacency reset the prior. Cross is optional confidence
evidence using `(previous >= 0) != (current >= 0)`. Zero is nonnegative:
negative-to-zero-to-positive gets no BUY bonus on the positive bar, while
positive-to-zero-to-negative gets the SELL bonus. This convention is preserved,
not newly certified as intended business meaning. A quality-rejected prior bar
still supplies adjacent history; a missing required histogram still raises
before observation. Candidate-only replay and live preflight delivery gaps mean
this is not proof of every market bar being observed.

Score remains capped absolute raw histogram divided by the configured threshold
and scale; confidence adds configured cross/body/volume increments. Synthetic
first-bar BUY passes at 0.55 confidence without a cross; a direct adjacent cross
raises it to 0.70. Neither scalar is a calibrated outcome probability. Entry
remains close, active stop 0.5 price ATR away and target 1.5R. No fixed holding
duration or frequency of wins is established. BREAKOUT/TRENDING are strategy
labels, not evidence that a structural break or trend regime was observed.

**Correction:** S6 now retains supplied UTC bar identity and eight explicit veto
reasons through JSON and saved audits. Missing/invalid time stays empty; raw
timestamps, existing buffer/gap work, update order and all trading policy remain
unchanged. Descriptions now state exact boundaries, input units, optional cross
and quality-proxy limits. Numeric exceptions retain existing propagation and
orchestrator fallback semantics; their diagnostic coverage remains open.

Grounding queries for `feature_pipeline:macd_hist_raw`,
`feature_pipeline:hour_of_day`, and `feature_pipeline:volatility_ratio` returned
**UNKNOWN** (unmapped measurement / clock measurement / measurement). Existing
FM registrations do not supply the missing meaning bindings; none is invented
here. Full semantic/economic certification, setup identity, quote/clock provenance,
activation of every-bar replay and full live delivery remain open.

Verification: pre-change focused baseline **127 passed, 1 existing citation
failure**. Post-change S6/S1/S2/S3/S4/S5 evidence and state/context/orchestrator/
live/observer/schedule suites passed **253 tests**. Coverage includes every
explicit veto, audit serialization, timestamps, raw-versus-z input distinction,
strict signal versus inclusive quality boundaries, zero convention, rejected-bar
history, gap reset and unchanged score/BUY/SELL geometry. Sizing was controlled;
no historical-frequency, profitability or live/replay parity claim. See
[impact](../governance/build_manifests/CH-s6-observation-evidence-20261028.impact.json)
and [completion](../governance/build_manifests/CH-s6-observation-evidence-20261028.completion.json).

Executed construction validation: **65 passed, 3 failed**, including census
freshness/adjudication failures; unrelated undeclared shared governed changes
also block completion. Check state: `d23701efbcc2+8d449c694ca9`. Subsequent
status-only docs/log updates are separately bound in the completion record.
Documentation/account-risk checks: **20 passed, 1 existing citation failure**.
Global status remains **BLOCKED**, distinct from the 253 passing focused checks
and scoped S6 evidence correction.

## 18. S7 review and observation evidence correction

Date: 2026-10-29. Turn 14 reviewed S7; Turn 15 implements the authorized scoped
correction. Earlier S7 rows remain the original boundary-review snapshot; the
current caller already restores typed zone context. **Scoped correction
implemented and focused tests passed; construction validation BLOCKED.
Full semantic alignment NOT CERTIFIED.**

Current inputs: trend [FM-054], signed slope-derived strength z-score [FM-064],
one-bar momentum [active FM-031; legacy configurations FM-023], signed BOS
[FM-057], relative volume [FM-062], candle-range/price-ATR ratio [FM-024],
spread fraction [live FM-146 request quote; replay configured simulated
fraction], zone sides/bounds [FM-142], directional proximity [FM-145], close
[FM-088], relative ATR [FM-041] recovered to price units [FM-074], and candle
timestamp [bar identity]. Zone context remains outside the trained model vector.

Configuration-owned policy inputs, `strategy_engine.s07_news_sentiment`:
`news_volatility_ratio`, `max_spread_pct`, `zone_proximity_min`, `sl_atr_mult`,
`tp_rr_ratio`, `min_confidence`, `base_confidence`, `trend_strength_min`,
`trend_step`, `momentum_min`, `momentum_step`, `bos_step`, `volume_ratio_min`,
`volume_step`; shared `strategy_context.zone_proximity_radius_atr` also remains
policy. These thresholds and weights are not new FM measurements.

Inspected active policy rejects range/ATR ratio >= 2, spread fraction > 0.0005
(0.05%), neutral trend, unavailable proximity or supporting-zone proximity
< 0.55. Quote absence rejects; supplied empty/opposite-only zone context has
zero proximity and rejects. No news feed, sentiment analysis, temporal
pullback sequence or historical zone-quality estimate is consumed. The guard
only rejects S7's own result; orchestration still evaluates other strategies.
Repeated eligible observations can produce repeated signals. Output labels
PULLBACK/TRENDING are not independent event or regime certification.

Base confidence 0.55 receives configured bonuses for strength > 0.7, directional
momentum beyond +/-0.3, any nonzero BOS, and volume > 1.2. Opposite and aligned
BOS both raise a base BUY to 0.65. Score is capped proximity times positive
strength, otherwise proximity: with proximity 1, strength 0 yields score 1,
but strength 0.000001 yields 0.000001. These are preserved, unresolved policy
decisions, not FM-definition corrections or calibrated probabilities. Entry
stays close, SL 1.5 price ATR away and TP 1.5R under the active configuration.

Correction: supplied candle time is normalized to UTC; naive time is UTC and
missing/invalid time stays empty without changing eligibility. Eleven explicit
veto reasons now survive JSON and saved audits (see reference schema). NaN and
infinities in spread/volatility guards now fail closed; finite thresholds and
decision geometry are preserved. Required numeric absence/type errors retain
existing exception propagation and orchestrator fallback; their metadata
coverage remains open. Unavailable proximity includes an invalid radius/ATR,
so its reason does not assert that zone context alone was absent. The live
FM-146 helper already rejects invalid quotes; direct-call probes demonstrated
the consumer gap, not a proven live quote bypass.

Turn 14 grounding: trend and BOS representations returned **GROUNDED**, with
BOS's recorded absence/inside conflation. Strength, momentum and volatility
representations returned **UNKNOWN**. No new meaning binding is invented.
Score/BOS intent, other nonfinite input handling, setup/outcome joins,
quote/clock provenance, every-bar activation and live delivery remain open.

Pre-change focused baseline: **66 passed**. Post-change S7/S1–S6 evidence and
context/orchestration/live-boundary suites: **244 passed**. Tests cover UTC and
unavailable times, eleven vetoes in serialization/audits, nonfinite rejection,
exact guard/proximity boundaries, directional zone selection, BUY/SELL geometry,
and preserved BOS/score policies. Sizing is controlled; no economic claim.
Documentation/findings/topic checks: **16 passed, 1 failed** on the previously
identified three stale code citations (active-model CRT, entry/exit writer,
scoring-engine symbol). Scoped whitespace, syntax, HTML section/links and
review index checks passed. Executed required construction checks:
**65 passed, 3 failed, 4 warnings in 416.06s**; failures include census freshness
and adjudication closure. Unrelated undeclared shared governed changes also
block completion. Check state: `d23701efbcc2+c3ad26ff5961`; subsequent status-only
docs/log edits are separately bound in the completion record. Global status
remains **BLOCKED**, distinct from the scoped S7 correction and 244 focused passes.
See [tests](../../tests/test_s7_observation_evidence.py),
[impact](../governance/build_manifests/CH-s7-observation-evidence-20261029.impact.json)
and [completion](../governance/build_manifests/CH-s7-observation-evidence-20261029.completion.json).

## 19. S8 review and observation evidence correction

Date: 2026-10-29. Turn 16 reviewed S8; Turn 17 implements the authorized scoped
correction. Earlier S8 rows are the original boundary-review snapshot, including
legacy sweep FM references. **Scoped correction implemented and focused tests
passed; construction validation BLOCKED. Full semantic alignment NOT CERTIFIED.**

Current rule inputs: RSI [FM-042], one-bar momentum [FM-031 active; FM-023
legacy], MACD histogram z-score [FM-053], relative ATR [FM-041], volume ratio
[FM-062], trend-strength z-score [FM-064], and EMA trend [FM-054]. Geometry
uses close [FM-088] and price ATR recovered from the relative input [FM-074].
The optional model's separate named packet is body ratio [FM-010], retest depth
[FM-095 active; FM-021 legacy], displacement [FM-020], relative ATR [FM-041],
integer sweep age [FM-093 active; FM-065 legacy], and boolean-valued double
sweep [FM-092 active; FM-060 legacy]. This packet is not the zone model's
trained ordered vector; named rule inputs remain independently available.

Configuration-owned policy inputs, `strategy_engine.s08_ml_ensemble`:
`rsi_weight`, `momentum_weight`, `macd_weight`, `volume_weight`, `trend_weight`,
`min_score`, `sl_atr_mult`, `tp_rr_ratio`, `min_confidence`, `bitnet_weight`,
`feature_weight`, `conf_base`, `conf_scale`, `volume_score_scale`,
`macd_atr_scale`, `rsi_vote_buy`, and `rsi_vote_sell`. None is a new FM identity.

Feature score combines RSI distance from 50, capped absolute momentum,
absolute tanh(MACD z-score / relative ATR / configured scale), capped volume,
and capped absolute strength. On a controlled MACD-only fixture, fixed z-score
-0.001 with ATR 0.001 versus 0.1 gives feature scores approximately 0.20 versus
0.01993. Changing raw histogram direction does not change the MACD-z vote.
SB-07 remains open: no silent raw/z substitution or ATR redefinition.

The active optional blend is 0.4 model plus 0.6 feature score, clipped to [0,1];
unavailable/error fallback uses feature score alone. Synthetic feature score
0.875 and controlled model score 0.8 yield ensemble 0.845, while an exception
falls back to 0.875. The model scalar affects score eligibility and confidence,
not BUY/SELL direction. Net trend/RSI/MACD-z/momentum vote chooses direction;
one non-abstaining vote can suffice, opposing votes can cancel. Countertrend
SELL with BOS zero can still carry BREAKOUT/TRENDING, because those labels
depend only on nonzero EMA trend. They do not establish a breakout or temporal
pullback. Active entry is close, SL 1.5 price ATR away and TP 2R. Confidence
is 0.5 + 0.5 times score (upper clipped); min score 0.45 already implies 0.725,
above min confidence 0.58. Calibration/economic value is not established.

Turn 16's local facade call returned a scalar from registry-default `model.json`,
a legacy six-input JSON composition, not the GGUF described in the old S8 text.
Its artifact's feature-order metadata says `candles_since_retest`, whereas
the encoder's fixed keys use `candles_since_sweep`; verified training-time
equivalence, units and preprocessing remain **UNVERIFIED**. S8 attempts its
optional call based on import availability, independently of the CRT rail's
`use_bitnet` flag. No artifact, encoder, selection or activation was changed.

Correction: supplied UTC candle identity and five explicit veto reasons now
survive output JSON and saved audit. Missing/invalid time stays empty without
changing eligibility. Additive optional `StrategyResult.score_evidence` records
the actual model path, scores, configured/effective weights and vote
contributions; old records default to empty. Facade-attempt status is not proof
of artifact load or a numerical forward pass. Model packet failures are
distinguished from inference/decode/blend failures; successful fallback has an
empty rejection reason and explicit fallback evidence. Logging reports actual
model status. Existing strict feature errors and broad model fallback remain;
orchestrator exception substitution can still lose metadata. Reference schema
defines the diagnostic fields; they do not participate in decisions.

Turn 16 grounding returned **UNKNOWN** for MACD-z, RSI, momentum, strength,
retest depth and sweep age representations. Double sweep returned **GROUNDED**
to MKT-C04 with recorded absence/reference divergence. FM registration does not
close those meaning gaps. Full semantic/economic certification, model packet
binding, SB-07, missing/invalid input coverage, setup/outcome joins and live
delivery remain open.

Pre-change focused baseline: **106 passed**. Final focused S8/S1–S7 evidence,
context/orchestration/live-boundary/observer and BitNet suites: **310 passed**.
The first run had one fixture error (neutral voting was rejected by the earlier
score gate); the fixture was corrected and a gate-order regression was added.
Coverage includes explicit vetoes, timestamps, old-record defaults, JSON/audit
evidence, input/inference/decode fallback stages, effective weights, actual
votes, model-packet projection, retained MACD-z policy and geometry.

Two-instrument in-memory comparison against S8's pre-edit committed source,
using identical current shared helpers and controlled sizing/model calls:
**486 synthetic observations** produced identical decisions and numeric
geometry across XAUUSD/EURUSD and unavailable/success/error model paths.
Only intended timestamp/reason/score-evidence fields were excluded. Pre-edit
source SHA-256: `e69655da997a0fa755a0ea2dc179939044cf446c843005ee83c64ac2e67016c1`.
This is synthetic consumer-policy evidence, not a corpus replay or economic
claim. Documentation/findings/topic checks: **16 passed, 1 failed** on three
previously identified stale citations. Scoped syntax/whitespace, HTML unique
section/evidence links and review index passed. Executed construction checks:
**65 passed, 3 failed, 4 warnings in 811.79s**; failures include census freshness
and adjudication closure. Unrelated undeclared shared governed changes also
block completion. Check state: `d23701efbcc2+15ae10379645`; later status-only
docs/log edits are separately bound in the completion record. Global status
remains **BLOCKED**, distinct from the scoped correction and 310 focused passes.
See [tests](../../tests/test_s8_observation_evidence.py),
[impact](../governance/build_manifests/CH-s8-observation-evidence-20261029.impact.json)
and [completion](../governance/build_manifests/CH-s8-observation-evidence-20261029.completion.json).

## 20. S9 review and observation evidence correction

2026-10-29, Turns 18–19. **Scoped correction implemented; focused tests passed;
global construction BLOCKED. Full semantic/economic alignment NOT CERTIFIED.**

| Checked claim | Source result |
|---|---|
| S9 reuses registered pattern evidence | **CONFIRMED:** `features.strategy_context.pattern_evidence_score` (FM-144), registered in the derived registry |
| S9 maintains a three-candle pattern buffer | **REFUTED:** stale class text; the compute path reads supplied flags, with no local detector or history |
| Next-bar confirmation is required | **REFUTED:** S9 selects same-bar evidence; S14/FM-128 confirmation is a separate policy |
| Opposing trend blocks entry | **REFUTED:** trend alignment only adds a bonus; synthetic hammer with bearish trend still yields BUY |
| Multiple pattern weights accumulate | **REFUTED:** the strongest active configured weight on each side determines the score; equal directional scores reject |
| Registered flags imply complete concept grounding | **REFUTED:** Turn 18 returned GROUNDED for hammer (GP-09 lower probe), but UNKNOWN for morning_star: "card candle-geometry flag (FM-120); no slice-1 concept yet" |

Inputs: lower pin [FM-105], upper pin [FM-106], hammer [FM-107], shooting star
[FM-108], dragonfly/gravestone doji [FM-110/111], bullish/bearish engulfing
[FM-112/113], morning star [FM-120], directional pattern evidence [FM-144],
trend [FM-054], momentum [FM-031 active; FM-023 in legacy normalization], volume
ratio [FM-062], candle close [FM-088], and relative ATR [FM-041] recovered to
price ATR [FM-074]. Pattern flags come from `FeaturePipeline.compute_candle_patterns`
and the canonical `candle_patterns` authority. Multi-bar pattern geometry does
not mean that S9 waits for an additional confirmation candle.

Configuration-owned policy inputs, not new FMs: all nine
`strategy_context.pattern_weights` and `pattern_weights_version`, plus
`strategy_engine.s09_pattern_recog.min_pattern_score`, `min_confidence`,
`trend_step`, `momentum_min`, `momentum_step`, `volume_ratio_min`, `volume_step`,
`sl_atr_mult`, and `tp_rr_ratio`. Active weights span 0.6–1.0; the configuration
labels them **DRAFT values, no evidence**. Active minimum score is 0.6 and
minimum confidence 0.5, so ordinary eligible nonnegative-bonus observations
already satisfy the confidence threshold. These are policy evidence weights,
not empirically calibrated win probabilities.

Correction: S9 now preserves supplied UTC candle identity; naive timestamps
mean UTC, missing/invalid time remains empty without changing eligibility.
Five explicit rejection reasons distinguish pattern score below minimum,
tied directional scores, low confidence, invalid price/ATR, and rejected
sizing. The original minimum-score-before-tie order is retained, including
zero/zero evidence. Strict missing-pattern and missing-numeric-input exceptions
continue to raise; generic orchestrator exception substitution remains outside
this correction and can lose metadata.

Existing optional `StrategyResult.score_evidence` and saved audit projection
retain the pattern-weight version, copied weights and observed flags, active
patterns on each side, maximum-weight patterns on each side (including tied
maxima), both authority scores, selected direction and confidence increments
before/after upper clipping. Unreached direction/bonus stages stay `None`.
Winning patterns are score attribution, not extra votes or setup identities.
The evidence is diagnostic and is not consumed by aggregation/admission.

Preserved: same-bar strongest-side selection, tie rejection, optional trend/
momentum/volume bonuses, confidence clipping, gate order, strict inputs,
REVERSAL intent, and TRENDING when trend is nonzero even if it opposes the
signal. Active entry is close, SL 1.2 price ATR away, TP 1.8R. Synthetic
XAUUSD close 2600 and price ATR 5 gives BUY SL 2594 / TP 2610.8; adding all
bonuses to hammer score 0.8 gives 1.05 before clipping and confidence 1.0.
These labels and scores do not establish an actual reversal or profitability.

Pre-change baseline: **66 passed**. Focused S9 evidence, context, canonical
patterns, orchestrator and S8 shared-evidence regressions: **112 passed**.
Coverage includes all explicit vetoes, offset/naive/missing/invalid timestamps,
JSON/audit preservation, same-bar stateless behavior, score-gate ordering,
overlapping and opposing patterns, tied maxima, configuration snapshots,
confidence clipping, boundary equalities, preserved exceptions and geometry.

Against pre-edit S9 source SHA-256
`0069b687a91568b69ea6f9c54406bb3d95bdb89ae0372c827c1291d534699a94`,
**9,216 synthetic XAUUSD/EURUSD observations** matched every decision and
numeric result field, excluding intended timestamp/reason/evidence changes.
The comparison enumerated all 512 binary flag combinations, three trend
states and three momentum/volume cases for both instruments, using identical
current shared helpers and controlled sizing. This is synthetic consumer-policy
evidence, not historical ledger replay, live parity or economic certification.

Open: full concept grounding, finite/domain input validation, policy calibration,
setup identity and outcome joins, upstream completed-bar delivery/provenance and
live coverage. No FM, feature vector, production config or model change.
Documentation/findings/topic checks: **16 passed, 1 failed**, on the three
previously identified stale citations in `active_models.yaml`, entry/exit map
and scoring-engine topic. Scoped AST, JSON, whitespace, HTML unique IDs/local
evidence links, review index and latest session-log fields passed.

Executed construction checks: **65 passed, 3 failed, 4 warnings in 264.24s**,
including census freshness/adjudication failures. Undeclared shared governed
changes also block completion. No claim is made that every census failure
predates this patch; source line shifts can affect freshness. Check state:
`d23701efbcc2+b1b52b1dd9a6`. Later status-only docs/log changes are separately
bound in the completion record. Scoped implementation and passing consumer
tests are distinct from the **BLOCKED** global construction result.
See [tests](../../tests/test_s9_observation_evidence.py),
[impact](../governance/build_manifests/CH-s9-observation-evidence-20261029.impact.json)
and [completion](../governance/build_manifests/CH-s9-observation-evidence-20261029.completion.json).
