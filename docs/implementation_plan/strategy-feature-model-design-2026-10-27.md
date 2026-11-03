# Strategy, feature and model design — end-to-end implementation plan

Date: 2026-10-27. Status: **design specified through rollout; implementation partial; strategy semantic reviews pending**.

This is the implementation companion to [target strategy architecture](../architecture/target-strategy-architecture.md). It records the user's design discussion and the scoped consensus correction. It does not grant model promotion, certify strategy meanings or claim profitability. The research groupings below do not replace the family identifiers in `StrategyIntentBuilder._FAMILY_MAP`.

## Index

1. [Business purpose and boundary](#1-business-purpose-and-boundary)
2. [Verified current contribution and correction](#2-verified-current-contribution-and-correction)
3. [Strategy research map and review queue](#3-strategy-research-map-and-review-queue)
4. [Contracts and schemas](#4-contracts-and-schemas)
5. [Proposed processing sequence](#5-proposed-processing-sequence)
6. [Similarity design](#6-similarity-design)
7. [Synthetic happy flow and failure cases](#7-synthetic-happy-flow-and-failure-cases)
8. [Research, GPU and effective attribution](#8-research-gpu-and-effective-attribution)
9. [Delivery order, gates and rollback](#9-delivery-order-gates-and-rollback)
10. [Validation record](#10-validation-record)

## 1. Business purpose and boundary

Answer four separate questions, in order:

1. What setup exists, and what would invalidate it? A strategy emits a hypothesis.
2. What evidence supports that particular setup? Named rules, timing, structural location and model similarity supply evidence.
3. Can the trade be executed within the account's constraints? The existing decision, planner and risk authorities decide.
4. Did the additional evidence improve outcomes after costs? An isolated, chronological experiment answers this.

Preserve the existing production candle → four engines → fusion → decision → execution planner → risk → execution route. The proposed setup-conditioned research route below must first run in shadow. A target architecture is not a description of every current caller.

**Named inputs and model vectors remain distinct.** Rules receive named values plus explicit typed context. A trained model receives only its own ordered, encoded inputs, bound to the artifact's training contract. A named `session='london'` remains named for rules; its ordinal is projected only at the model boundary. Do not coerce the entire named record to numbers, expand a model to the current feature count, silently fill missing fields with zero, or stamp an unverified training contract with today's hash.

## 2. Verified current contribution and correction

Primary sources: [active config](../../configs/production/v2_htfcrt_2026_08.json), [fusion](../../src/core/fusion_engine.py), [runner](../../src/core/engine_runner.py), [live caller](../../src/runtime/live_engine_hook.py), [replay caller](../../src/runtime/backtest_v2.py), [orchestrator](../../src/strategies/strategy_orchestrator.py).

| Claim | Source check | Conclusion |
|---|---|---|
| Base consensus weight is 0.0 | Active `fusion_engine.weight_strategy_consensus` | Confirmed; applies to the scalar path |
| Regime profiles can override the base | `FusionEngine.compute` weight resolution | Confirmed: explicit weights → matched regime → scalar |
| Trend and range use strategy consensus | Active TRENDING/RANGING profiles; `_REGIME_NORM` | Each resolves to 0.10 before health renormalization |
| Volatile profile contributes during ordinary runner detection | `detect_regime` returns trend/range/neutral | Not established; VOLATILE is 0.30 only when that profile is selected by a caller |
| Neutral uses strategies numerically | neutral → UNKNOWN profile | Refuted for this config: consensus weight 0.0 |
| Live and replay supply the same quantity | Live previously used confidence; replay used score | Defect corrected using shared `to_fusion_context()` |
| Replay forwards the consensus direction | Replay previously used candidate feature direction | Defect corrected using the shared handoff |
| Strategies improve trading outcomes | No controlled outcome experiment in this correction | Unverified |

Both callers now hand off the **aggregate score**, with direction from the consensus result, only when `is_actionable()` passes. Confidence continues to control that existing actionability check. This adapter does not reinterpret either score as a calibrated win probability.

`FusionEngine.compute()` now returns `weight_audit` containing weight source, normalized regime, resolved weights, effective normalized weights, per-slot contributions, consensus presence/score, and the pre-convergence weighted score. EngineRunner retains this in its fusion result and audit. `final_score_path` distinguishes compute from the optional evaluate replacement. An evaluate-selected result retains a compute audit as a **shadow calculation**, not an explanation of the evaluate score. Convergence/calibration can also change the final score. Early rejection before weighted aggregation has no contribution audit and must be reported as not evaluated.

The existing absence policy is deliberately preserved: missing consensus has score zero but retains a nonzero configured weight in the denominator. Missing and observed zero are therefore distinguishable in the audit, although they can produce the same arithmetic result. A dead zone slot is excluded and the remaining weights renormalize. Consensus direction is forwarded correctly, but the current compute conflict check still examines the four core engine directions; this change does not add a new consensus direction veto.

**Attribution rule:** reporting a configured or effective weight alone is insufficient. Require an evaluated compute path, an observed consensus payload, nonzero contribution and the recorded downstream result. A causal performance claim additionally requires a counterfactual replay. Absence can suppress scores through the denominator; do not attribute that suppression to successful strategy evidence.

## 3. Strategy research map and review queue

All 17 entries have a **completed scoped FM/policy boundary review**; full individual semantic certification remains pending. See the [per-strategy review and findings](../analysis/strategy-fm-policy-boundary-review-2026-10-27.md) and [pinned source/probe evidence](../analysis/strategy-fm-policy-boundary-review-2026-10-27.json). Inputs below are review focus areas, not exhaustive dependency declarations. Helpers and caller context must be traced too. The proposed roles are experiment organization, not an immediate runtime migration or family rename.

**FM-specific instruction layer** means the strategy's trigger/decision rules, as clarified by the user. **Partial** means the inspected path calls a specific FM subrule but still composes it with strategy-owned conditions, thresholds or scoring. **No direct FM trigger** means the inspected strategy implements the trigger locally from feature values or delegated engine/model output; it does not mean those inputs lack FM producers. Common ATR conversion and sizing helpers alone do not qualify a trigger as FM-specific. This is a static call-path check dated 2026-10-27, not full transitive dependency mapping, formula-ownership adjudication or semantic certification. Local policy is not automatically a defect; any locally derived market quantity still needs its separate ownership review.

| ID | Current module | Proposed research role | Required meaning review | Instruction layer FM-specific? | Boundary review result |
|---|---|---|---|---|---|
| S1 | `s01_crt_wrapper.py` | Reversal setup | CRT lifecycle, sweep, retest, setup identity, session | **Partial, transitive** — CRT scoring resolves FM-029 through its delegated scorer; score, direction and pullback gates are local policy | Reviewed — Correction: SB-01 |
| S2 | `s02_mean_reversion.py` | Reversion setup | RSI/bands, reference mean, price distance, invalidation | **Partial** — FM-143 rejection support adjusts confidence; RSI/band entry conditions remain local | Reviewed — Caller correction: SB-02 |
| S3 | `s03_breakout.py` | Continuation setup | Structure break, swing prices, displacement, confirmation timing | **No direct FM trigger** — local break/volume gates and swing-price plus ATR threshold | Reviewed — Caller correction: SB-02 |
| S4 | `s04_stat_arb.py` | EMA-spread fade | ATR-normalized EMA spread; do not assume statistical z-score or pairs model | **No direct FM trigger** — local spread/ATR computation, contraction test and entry threshold | Reviewed — Corrections: SB-03/04 |
| S5 | `s05_grid.py` | Range setup | Range bounds, spacing, exposure accumulation, zone proximity | **Partial** — FM-143/145 support confidence/context checks; grid construction and entry selection are local | Reviewed — Caller + policy: SB-02/08 |
| S6 | `s06_scalping.py` | Timing/evidence candidate | Spread units and source, MACD raw units, session/bar timing | **No direct FM trigger** — local MACD/momentum entry thresholds and quality guards; consumes spread context | Reviewed — Caller correction: SB-03 |
| S7 | `s07_news_sentiment.py` | Context/evidence candidate | Volatility/spread guards and zone-confirmed trend; no news-feed claim without evidence | **Partial** — FM-145 zone proximity participates in entry eligibility; volatility/spread and trend policy remain local | Reviewed — Caller correction: SB-02 |
| S8 | `s08_ml_ensemble.py` | Model/evidence candidate | Weighted feature scorer, optional BitNet availability, score versus confidence | **No direct FM trigger** — local feature/model blend, score threshold and directional vote | Reviewed — Policy decision: SB-07 |
| S9 | `s09_pattern_recog.py` | Pattern evidence candidate | Pattern identity, helper dependencies, direction and confirmation | **Partial** — FM-144 directional pattern evidence supplies the base score; threshold, winner selection and confidence policy are local | Reviewed — Local boundary coherent; shared caller caveat |
| S10 | `s10_trap_strategy.py` | Trap/reversal setup | Sweep/trap, break versus failed break, setup age and rejection | **No direct FM trigger** — local sweep-age/body guards and close-versus-swing reversal test | Reviewed — Caller correction: SB-02 |
| S11 | `s11_zone_retest.py` | Retest setup | SMC zone presence, distance, bounds and retest identity | **No direct FM trigger** — local zone-distance count, trend gate and minimum-agreement policy | Reviewed — Correction: SB-05 |
| S12 | `s12_liquidity_magnet.py` | Location/target evidence | Liquidity references, distance units, target versus entry evidence | **No direct FM trigger** — local liquidity-pressure, reach and source-count gates | Reviewed — Local boundary coherent; shared caller caveat |
| S13 | `s13_rejection_block.py` | Rejection setup | Signed rejection, zone bounds, pin direction and invalidation | **No direct FM trigger** — local conjunction of rejection presence/distance and pin/intensity conditions | Reviewed — Local boundary coherent; shared caller caveat |
| S14 | `s14_schema_patterns.py` | Candle/timing evidence | Pattern definitions, closed-bar timing, next contiguous bar confirmation | **Partial** — FM-128 confirms the armed setup on the next bar; pattern arming and confidence composition are local | Reviewed — Caller correction: SB-03 |
| S15 | `s15_structure_momentum.py` | Continuation setup | Structure, EMA spread, MACD legs, momentum and ATR units | **Partial** — FM-071/072/073 magnitude encoding via the shared helper; minimum bands and directional conjunction remain local | Reviewed — Caller correction: SB-03 |
| S16 | `s16_structural_target.py` | Target evidence | Structural target identity, availability, target selection versus directional signal | **Partial** — FM-134..139 distance recovery and FM-129 reward/risk predicate; target selection, geometry and confidence policy remain local | Reviewed — Correction: SB-06 |
| S17 | `s17_active_range.py` | Range setup | Active swing level prices, provenance, trend helper, range validity | **Partial** — consumes FM-140/141 levels and calls FM-129 reward/risk predicate; edge-entry and range gates remain local | Reviewed — Caller + identity: SB-02/09 |

Column evidence: the `compute()` paths in the modules above; [shared strategy helpers](../../src/strategies/base_strategy.py); [FM-143/144/145 implementations](../../src/features/strategy_context.py); [registered derived executors](../../src/features/registry/derived_registry.py); [FM-128 confirmation](../../src/features/confirmation_state.py); [magnitude encoder](../../src/features/magnitude_states.py); [reward/risk predicate](../../src/features/reward_bracket.py); [distance recovery](../../src/features/smc/raw_distance.py); and their identities in the [market ontology](../../configs/formulas/market_ontology.yaml). **No row is certified as a wholly FM-bound strategy decision contract.**

The scoped review identifies named-session/context handoff and bar-observation scheduling as the first corrections, followed by S4 formula ownership, S11 zone-side meaning and S16 target precision. Full semantic review should continue with **S1, S3, S2**, then the remaining strategies, using those findings rather than assuming the boundary is already fixed. This is an initial experiment cohort, not a ranking of profitability. Do not remove any enabled strategy or alter consensus membership until its proposed role has been reviewed and the migration has separate evidence.

For each strategy, produce a review record with: business hypothesis; full direct/helper/context dependency map; concept and representation IDs; units and normalization; event time and lookback; warmup/missing policy; actual trigger and direction; score/confidence meaning; invalidation/expiry; entry/stop/target ownership; model dependency and artifact binding; cost assumptions; tests and discrepancies. Mark reviewed, fixed, implemented and aligned independently. A name or docstring alone cannot establish alignment.


## 4. Contracts and schemas

Reuse [StrategyResult](../../src/strategies/strategy_result.py), [StrategyIntent](../../src/strategies/strategy_intent.py) and [StrategyIntentBuilder](../../src/strategies/intent_builder.py). Do not create a second hypothesis authority. Add versioned research envelopes around these objects when implementation starts:

| Record | Required fields / constraints | Owner |
|---|---|---|
| Feature snapshot | Corpus/instrument/timeframe identity, bar close UTC, knowledge cutoff, feature schema hash, producer/config hashes, named values and per-field availability | Canonical pipeline/store; named values are authoritative |
| Strategy context | Typed price levels, bounds, synchronized quotes or configured spread source, ATR price versus relative ATR, session/calendar provenance | Existing context producers/callers; never disguised as extra model dimensions |
| Setup observation | Unique setup occurrence, strategy/version, snapshot reference, existing serialized intent/result, trigger event, lifecycle state, evidence references | Strategy adapter; distinguish a new setup from repeated observations of it |
| Model input contract | Artifact hash, ordered names, representation IDs/versions, units, normalization, encodings, missing policy, training data and fit cutoff | Registry/training authority; reject incompatible contracts before scoring |
| Model evidence | Setup reference, artifact/contract hashes, input snapshot hash, status, score, threshold, pass/eligibility and reason | Model boundary; success, unavailable, invalid, overridden and underpowered are distinct |
| Fusion observation | Run/setup/bar references, enabled/failed strategies, raw score and confidence, counts, agreement, resolved/effective weights, contributions, score path and later gate decisions | Runner/fusion audit; source values retained at full precision |
| Execution/outcome | Decision/setup/trade identity, planned and actual prices, fill/exit timestamps, costs, account risk, expiry, rejection reason, canonical realized outcome | Existing planner, risk, broker/simulator and ledger authorities |

Required fields are validated at envelope admission; absent evidence remains absent with a reason. Prices and flags have different representations even when names share a stem. Numeric model ordering is never inferred from dictionary order. Unknown historical training semantics block certification, rather than being repaired by guessed metadata.

Before implementing a new envelope, register its schema and lineage in the owning reference/registry and generate compatibility tests. Existing legacy zone neutral/override behavior remains explicit until a separately reviewed status migration; this plan does not silently change it.

## 5. Proposed processing sequence

1. Admit the corpus and session/calendar context. Produce closed-bar named features through canonical formulas. Reject incompatible identity, time or units at admission.
2. Execute enabled setup strategies against the same knowledge cutoff. Build existing typed intents and retain rejected/no-trade reasons. The orchestrator may observe CRT state but must not mutate it.
3. Identify setup occurrences and their lifecycle. Evaluate expiry/invalidation before adding current-bar evidence. Missing invalidation inputs are an explicit unavailable result in the proposed adapter, not proof the setup remains valid.
4. Attach supporting evidence by setup ID and direction. Location/target evidence does not become an independent directional vote merely because a strategy-shaped module produced it. This role-aware change is a future migration after each strategy review.
5. Score the current zone model as a baseline. In separate experiment arms, score a newly trained strategy-conditioned similarity model using its own contract. Do not obtain a new model by slicing the current trained vector.
6. Apply reviewed consensus/role aggregation. Detect duplicate evidence sources, so a shared momentum value or CRT event is not counted as several independent confirmations. Record membership, aggregation policy and failure handling.
7. Run existing engine completeness, fusion and decision gates. Store the weight audit, thresholds, health exclusions, convergence and optional evaluate path. Preserve rejection reasons even when a later stage is never reached.
8. Use existing execution planning and account risk approval. Strategy-suggested geometry remains evidence; planner and risk own executable prices, sizing and approval. An attractive similarity score cannot bypass either authority.
9. Simulate or execute through the canonical path and record costs/fills/exits. Join outcomes back to setup and model evidence using immutable identities. Repeated setup bars are not independent trades.

## 6. Similarity design

Current zone similarity compares an ordered numeric observation with stored centres and spreads using weighted per-feature Gaussian proximity. Its top-cluster aggregation and pass policy are owned by [feature cluster similarity](../../src/engines/feature_cluster_similarity.py). Similarity is not a sequence match or a calibrated probability of a profitable trade.

The proposed question is conditional: **among comparable instances of this strategy's setup, how familiar is this instance?** Candidate dimensions must follow reviewed meaning, availability and training evidence:

- CRT/trap: sweep, displacement, retest, rejection and setup age.
- Breakout: structure, trend/momentum, volume and volatility.
- Reversion: RSI/bands, rejection and distance to the reviewed mean.

Fit preprocessing and centres/spreads only on development data. Bind each artifact to the reviewed input contract and fit window. Validate zero-variance, unavailable and out-of-domain cases explicitly. Outcome-conditioned or success/failure templates are a separate supervised experiment requiring canonical outcome labels; do not retroactively describe unsupervised resemblance as quality prediction.

The [feature-to-cluster review](../analysis/feature-to-cluster-semantic-review-2026-10-27.md) records unresolved meanings and training bindings. Those findings remain open gates. Numerical parity does not close them.

## 7. Synthetic happy flow and failure cases

Illustrative setup: a closed XAUUSD bar has named session `london`; a reviewed strategy produces a BUY intent with explicit stop invalidation and expiry. Supporting evidence references the same bar/setup. The model adapter encodes session only in its trained input slot. Assume all required inputs, contracts, engine directions and risk prerequisites are valid; this example is not evidence that the real strategies trigger together.

Use controlled engine scores CRT=0.90, EMA/momentum=0.80, zone=0.70, candle commitment=0.85 and actionable consensus score=0.80 (confidence may differ). For TRENDING weights 0.38/0.20/0.12/0.20/0.10, the pre-convergence weighted result is **0.836**, including consensus contribution **0.080**. This exact arithmetic is covered by [runtime regression tests](../../tests/test_strategy_consensus_runtime.py). It is not a trade acceptance or profit assertion. Planner/risk rejection remains possible after scoring.

Required failure coverage: no consensus; consensus gate failure; confidence different from score; candidate opposite consensus; neutral profile; explicit weight override; missing profile falling back to scalar; dead zone renormalization; missing core engine; directional conflict; evaluate-selected score; invalid session; missing quote/level; incomplete warmup; stale setup; expiry/invalidation; contract/artifact mismatch; execution cost/risk rejection; repeated observation of one setup. The current scoped regression suite covers consensus handoff, active profile arithmetic, scalar/explicit priority, absent consensus, dead-zone weight reporting and actual runner-to-fusion routing. Remaining proposed-contract cases belong to their implementation stages, not a claim that all are tested now.

## 8. Research, GPU and effective attribution

Freeze corpus identity, clock, gaps, code/config/model hashes and chronological development/validation/test boundaries before examining outcomes. Fit and tune only in development; choose among preregistered candidates in validation; evaluate the final choice once on untouched test data. Purge overlapping setup/outcome windows across boundaries. Disclose prior use of any holdout; reserve new data if it is no longer independent.

Use paired setup cohorts and identical execution/cost/risk policies for three arms: A strategy baseline; B baseline plus current zone evidence; C baseline plus strategy-conditioned model. Include a fixed-core-weight consensus on/off ablation to isolate strategy aggregation; separately evaluate full configured regime profiles, which also change core engine weights. An explicit four-core profile in the experiment must include `strategy_consensus: 0.0`, so omission cannot inherit a scalar setting. Re-execute stateful decisions for each arm: subtracting a score contribution alone cannot estimate trading P&L effects.

Report trigger count, independent setup count, missing/failed evidence, score distribution, threshold rejection/coverage, accepted trades, costs, net expectancy, drawdown and stability by regime/period/direction. Account for shared trades and correlated strategies; use uncertainty intervals on independent blocks/setups. Freeze economic acceptance limits from the existing account/research authorities before testing. If no approved limits or adequate sample size exist, the experiment remains research-only and cannot pass promotion.

GPU work is batch arithmetic and offline parameter evaluation after CPU equivalence. Keep stateful feature timing, setup lifecycle, fill/exit ordering and risk simulation on the canonical reference path until separately proven equivalent. The [private XAUUSD GPU report](../analysis/xauusd-history-kaggle-gpu-2026-10-27.md) is arithmetic evidence; consult its pinned provenance and limitations before reuse. GPU parity neither establishes strategy causality nor certifies model meaning.

For every attributed decision, require the stored compute audit and downstream score path. Nonzero contributions prove arithmetic participation only. Promotion requires paired outcome evidence, valid contracts and account constraints, not configured weight or GPU speed.

## 9. Delivery order, gates and rollback

| Stage | Deliverable | Exit gate | Current status |
|---|---|---|---|
| D0 | End-to-end design and current source checks | Contract boundaries, owners, experiments and rollout specified | Specified in this document |
| D1 | Shared consensus caller handoff and effective contribution audit | Focused regressions; disclose repository-wide check failures | Implemented; see validation record |
| D2 | Individual semantic review, starting S1/S3/S2, covering all 17 | Every direct/helper/context input and output meaning reconciled; gaps fixed and tested separately | FM/policy boundary reviewed for all 17; findings open and full certification pending |
| D3 | Versioned envelopes and setup lifecycle joins | Schema/lineage registration; live/replay fixture parity; missing/expired evidence explicit | Planned after D2 for each admitted cohort |
| D4 | Paired CPU baseline and canonical outcome joins | Frozen chronology/costs, deterministic setup/trade joins, no leakage | Planned |
| D5 | Strategy-conditioned artifacts and GPU batch research | Trained contract binding, CPU/GPU score and eligibility parity, held-out evaluation | Planned after D4 |
| D6 | Role-aware shadow aggregation and attribution | Per-strategy participation, dependency de-duplication, reason coverage, no order authority | Planned after D2–D5 |
| D7 | Governed canary and production rollout | Required construction/governance checks green, approved ValidationReport and promotion/config authority | Not authorized by this design alone |
| D8 | Monitoring and rollback readiness | Reproducible release identity, replayable decisions, tested rollback and account limits | Required before rollout |

Each implementation stage gets its own impact/completion manifests. A strategy cannot advance to model training or role migration before its relevant semantic review passes. Do not hold up review documentation on unrelated experiments; do hold promotion on unresolved required contracts and governance failures.

Shadow writes observation artifacts only. Canary activation uses the existing configuration validation/promotion path and a versioned archived predecessor; no hidden code default enables a model. Monitor missing inputs, contribution coverage, score drift, rejection rates, execution costs and account risk against preregistered limits. On contract incompatibility or failed mandatory checks, stop promotion. On canary breach, use the existing risk/kill-switch authority and restore the approved predecessor through promotion governance. Preserve the failed run's ledger and provenance for diagnosis.

Design completion means all stages, owners, schemas, failure policies, evidence and release gates above are specified. Implementation completion means those gates have actually passed. Semantic alignment requires the individual reviews. These are separate tracker states.

## 10. Validation record

- Impact manifest: [CH-strategy-consensus-design-20261027](../governance/build_manifests/CH-strategy-consensus-design-20261027.impact.json), approved before implementation.
- Scoped tests: `tests/test_strategy_consensus_runtime.py`, `tests/test_fusion_weights_config_only.py`, `tests/test_engine_runner_dual_gate.py`, `tests/test_engine_runner_rr_fusion.py`, `tests/test_zone_runner_integration.py`: **40 passed** on 2026-10-27. The combined runtime/documentation run was **56 passed, 1 failed**: the citation floor reports stale references in `active_models.yaml`, `docs/architecture/entry-exit-map.md` and `docs/topics/scoring-engines.md`.
- Completion/floor outcomes are recorded in the matching completion manifest; global completion is not inferred from focused tests. The shared checkout already contained other source changes before this task.
- Required construction targets: **65 passed, 3 failed**. Failures are lint/census universe reconciliation, census freshness and adjudication closure. A dedicated lint rerun identifies unadjudicated existing conversation snapshots and `body_ratio` occurrences in S6/S8/S10; those formulas were not changed here. Construction also rejects undeclared edits elsewhere in the shared checkout. See [completion record](../governance/build_manifests/CH-strategy-consensus-design-20261027.completion.json). **Global status remains BLOCKED.**
