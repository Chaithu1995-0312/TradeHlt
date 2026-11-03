# FM implementation design, equation unknowns and reusable strategy/model

Prepared 03 Nov 2026. Status: **implementation specification complete for this design; equation/consumer adjudication and runtime implementation remain pending.** This document adds a new research strategy/model design. It does not register an ID, train a checkpoint, activate a strategy, close all semantic mappings or establish profitability.

The user's semantic criterion governs: intended measurement, units, reference object, source basis and causality determine acceptance. Existing code supplies evidence about current behavior, not a meaning oracle. Historical-output parity is not required. A declaration match, shared name or passing test cannot certify semantic equality by itself.

## Equation revision v3 — explicit reuse before implementation

[Current equation workbook](fm_equation_finalization_workbook.md) is the leading proposed implementation equation set. It adds **29 existing FM identities** to explicit wick, signed-retrace, expansion/retest geometry, complete scoring and approval equations. The proposal now selects **58 existing IDs** across separate modules; **43 of the 195** remaining strategy-path identities have planned roles, while **152** are not selected for these equations. These figures describe design coverage, not actual runtime use or certified unused counts.

The EMA rule gains a prior-bar FM-104>FM-103 condition with FM-003/004 ancestry. Its logistic vector remains five features. A separate CRT equation module reuses FM-096, FM-028, FM-070, FM-238..243 and admitted component/threshold identities; it is not silently made mandatory for the independent EMA strategy. The workbook supersedes the older v2 rule below where they differ. No registered equation/ID/state or runtime implementation changes; GPU and profitable-zone-ratio discussion remain deferred.

## Current counts and what completion means

| Item | Current source-bound result |
|---|---:|
| Current FM definitions / documented declarations | 279 / 279 |
| Recorded direct strategy-reference identities | 71 |
| Direct-reference scan: ambiguous candidates / no reference found | 21 / 187 |
| No recorded direct strategy link | 208 |
| Additional unique indirect strategy dependencies | 13 |
| Direct or indirect strategy-connected FMs | 84 |
| Without a uniquely resolved strategy path | 195 |
| Of the 208 without direct links, declared downstream FM dependents exist | 55 |
| Globally semantically certified definitions | 0; all 279 metadata values remain UNVERIFIED |
| Truly unused definitions | **Not established** |
| Prior targeted readiness/fallback contract revisions | 11; no new IDs |
| Current equation design selection | 58 existing IDs: prior 29 plus 29 new planned reuse roles; see v3 workbook |
| New model features | 5 existing FM identities; no new market measurement required by the proposed feature set |

There are no proven repository-wide unused identities in the evidence produced; that is not a claim that none are unused. Usage, semantic equality, implementation conformance, runtime activation and economic value are separate statuses. A proposed strategy dependency does not count as an implemented consumer. The shortlist does not change 71/208 or certify any of the 279 mappings.

### Updated usage criterion: internal dependencies count

The user confirmed that an FM counts as strategy-used when it feeds another FM that the strategy consumes. Apply this transitively: a source FM may connect through several internal FM equations. Trace uniquely resolved dependency edges back from the 71 direct source-reference identities, without assigning ambiguous aliases. This is the accepted inventory definition of indirect strategy use; semantic conformance and runtime activation remain separate.

Current result: **84 strategy-connected = 71 direct + 13 additional indirect**. The previous 208 was only the no-direct-link count. Under the new criterion, **195 lack a unique strategy path**, comprising **25 ambiguous possible paths** and **170 with no path found** in the bounded graph. Neither group is automatically repository-wide unused. The 55 previously noted FMs with dependent equations include FMs whose downstream equations do not reach a confirmed strategy root; do not simply add all 55 to 71.

The thirteen additional indirect identities are FM-002, FM-040, FM-045, FM-046, FM-074, FM-084, FM-086, FM-087, FM-097, FM-098, FM-099, FM-100 and FM-142. Example: FM-002 candle_range → FM-010 body_ratio → a recorded strategy read; FM-097 order_block_present → FM-142 active_zone_bounds → FM-145 zone_proximity → a recorded strategy read. A path establishes declared connectivity, not that the equations measure equal things.

See [all 279 usage classifications](fm_strategy_dependency_usage.csv), [per-strategy dependency paths and root source expressions](fm_strategy_dependency_paths.csv) and [scope/count evidence](fm_strategy_dependency_usage.json). The trace contains 431 uniquely resolved dependency declarations and five ambiguous dependency edges; all current definition hashes and all 50 atlas source fingerprints were checked. These are current existing dependencies; the proposed new strategy/model is excluded from the usage roots.

All 279 current definition hashes were checked against the equation inventory when this document was built. Full equations remain in [the grouped catalogue](fm_equation_catalogue.md). [The per-FM unknown register](fm_equation_unknowns.csv) contains all 279, with exact equation/version/hash, declaration-field gaps, candidate dependency questions, specific case references and next evidence. A populated field is not automatically a verified contract. Broad unknowns are closure obligations, not 279 separately demonstrated defects.

The shared unknown register currently has 297 rows: 279 registered definitions plus 18 preexisting draft rows FM-298..315 with placeholder hashes. The draft rows are absent from the current ontology and are not admitted FM identities, new registrations or selected equation inputs. Preserve them for separate registration/meaning review; their presence does not change the 279/84/195 inventory.

## Review in the requested group order

| Group | FM count | Recorded strategy reference | Reuse shortlist | Remaining review |
| --- | --- | --- | --- | --- |
| source_inputs | 37 | 3 | 16 | Equation/caller conformance pending |
| primitives | 5 | 1 | 4 | Equation/caller conformance pending |
| rolling_indicators | 28 | 18 | 6 | Equation/caller conformance pending |
| feature_compositions | 4 | 1 | 1 | Equation/caller conformance pending |
| derived_metrics | 82 | 38 | 9 | Equation/caller conformance pending |
| structural_states | 22 | 8 | 0 | Equation/caller conformance pending |
| temporal_context | 2 | 2 | 0 | Equation/caller conformance pending |
| decision_chain_formulas | 46 | 0 | 15 | Equation/caller conformance pending |
| decision_chain_thresholds | 52 | 0 | 7 | Equation/caller conformance pending |
| report_metrics | 1 | 0 | 0 | Equation/caller conformance pending |

Within a group use FM-ID order. Follow dependencies across groups before consumer acceptance; source inputs and primitive identities are admitted before rolling or stateful measurements. Do not add the per-group shortlist count to the usage count.

## Equation unknowns and proposed adjudications

| Case | Equation / contract unknown | Affected FMs | Required resolution |
| --- | --- | --- | --- |
| DOC-U01 | ATR argument units and denominator wording | FM-020, FM-021, FM-024, FM-025, FM-030, FM-031, FM-041, FM-074, FM-095 | Use typed a=FM-041 and A=FM-074. Preserve intended numerical equation; fix contradictory prose/argument binding together, version the changed contract, and independently verify price scaling. Never pass A into an a*C denominator. |
| DOC-U02 | Legacy versus normalized slot selectors | FM-022, FM-023, FM-030, FM-031 | Bind actual instance normalization_basis and definition hashes at every supply boundary; reject a legacy or ambiguous binding. Preserve historical identities; do not remap by active pointer alone. |
| DOC-U03 | Wick-ratio duplicate identity | FM-011, FM-012, FM-103, FM-104 | Compare complete domains and actual caller selectors. Reuse one canonical implementation only after route-specific admission; retain explicit historical migration instead of deleting IDs. |
| DOC-U04 | EMA distance versus displacement-body retrace | FM-021, FM-027, FM-095 | Keep all meanings distinct. Require founding displacement/EMA event provenance and selected mask; no alias equivalence. A proposed new consumer must name the exact reference. |
| DOC-U05 | Signed versus per-side sweep events | FM-060, FM-065, FM-090, FM-092, FM-093, FM-094, FM-296, FM-297 | Use admitted per-side event IDs and available_at for E01; preserve valid zero overshoot on known no-event bars; verify reset, expiry, same-bar two-sided events and founding absence. |
| DOC-U06 | MT5 volume source and inclusive window | FM-062, FM-063, FM-089, FM-276, FM-277, FM-278, FM-279 | Pin MT5_BAR_TICK_COUNT and full n-bar inclusive SMA for selected FM-062. Document current quantile interpolation/inclusivity for FM-063; a lagged threshold is a distinct variant, not a silent fix. Do not replace missing source with range proxy. |
| DOC-U07 | Z-score regularization absent from abbreviated equation | FM-064 | Adjudicate intended exact z-score versus explicit regularized variant. Specify epsilon units, scale sensitivity, zero-variance policy and tests before reuse. Do not treat the earlier positive-std native check as producer conformance. |
| DOC-U08 | Predicate validity versus false | FM-129, FM-143, FM-144 | Validate source availability first and carry reason separately from false. Require finite binary flags and exact weight version where pattern scores are used. Treat pattern evidence as policy score, not probability. |
| DOC-U09 | Quote synchrony, spread and observed versus assumed costs | FM-146, FM-262, FM-263, FM-280, FM-281, FM-282, FM-285, FM-286, FM-287, FM-288, FM-289 | Join one admitted native tick snapshot, source and receipt times, age/latency bounds and symbol. Preserve flags/stale carried fields. Record each cost component and avoid charging spread twice when bid/ask fill prices already include it. |
| DOC-U10 | Source clock, calendar and seed state | FM-043, FM-044, FM-283, FM-284, FM-295 | Freeze admitted clock/calendar, closed-bar publication/receipt, corpus prefix and EMA seed. Compare the same reference history. No hardcoded offset or convergence claim from finite output. |
| DOC-U11 | Per-consumer readiness and internal unavailability | cross-cutting | Introduce explicit consumer manifests/masks through existing supply/context, retaining timeline and reason codes. Selective admission requires actual route implementation and contract tests; never pad a 79-slot vector or drop interior rows. |
| DOC-U12 | Historical scorer declaration and model target | FM-028, FM-029 | Mark the source-bound lineage stale where appropriate, audit remaining callers before retirement, and reconcile units. Do not restore the old rescale merely to pass historical output assertions. |
| DOC-U13 | Model train/serve contract and confidence semantics | cross-cutting | Stamp exact feature identities/order/preprocessing/target/exit/cost hashes. New logistic raw probabilities require a separate calibration verdict; research scores must not be silently published as calibrated production confidence. |
| DOC-U14 | Full usage and no-use adjudication | cross-cutting | Reconcile engines, gates, train/serve, research, execution/report readers and dynamic dispatch; resolve declarations by route, not first alias. Publish USED / SCOPED_UNUSED / UNRESOLVED with source-bound scope. |
| DOC-U15 | Economic labels, broker costs and account constraints | cross-cutting | Freeze actual corpus/time split and measurement contract, cost and account specs. Walk outcomes from post-decision observable prices; no old scanner outcome/rr labels, guessed commission or relaxed account guards. |

These DOC-U labels are local document work items, not new registered financial/concept/hypothesis identities. Detailed observations, blocking scope and one review classification per case are in [the case register](fm_equation_unknown_cases.json). Cross-cutting cases apply even when an FM is not individually listed.

### ATR equations: fix the type contract before reuse

Define `TR_t=max(H_t-L_t, abs(H_t-C_(t-1)), abs(L_t-C_(t-1)))`, requiring an admitted preceding close and no guessed reference. Let `A_t=SMA_n(TR)_t` in symbol price units (FM-074) and `a_t=A_t/C_t` dimensionless (FM-041). For admitted positive `A_t,C_t`:

```text
FM-030 s_t = (EMA_fast_t-EMA_slow_t)/(a_t*C_t) = EMA_difference/A_t
FM-031 m_t = (C_t-C_(t-1))/(a_t*C_t)          = close_difference/A_t
FM-024     = (H_t-L_t)/(a_t*C_t)              = range/A_t
FM-021/095 active EMA distance = clip(abs(C_t-EMA_fast_t)/(a_t*C_t), lo, hi)
FM-022/023 legacy variants divide price differences by a_t, not A_t.
```

The independent dimensional check is `price/price = dimensionless`. Example `C=100, A=2, a=.02, EMA_difference=1, close_difference=.5` gives FM-030=.5 and FM-031=.25; legacy variants give 50 and 25. Multiplying every price by ten leaves the corrected ratios unchanged. Passing price-unit `A=2` into `atr*close` would instead give denominators of 200 and wrong outputs. The recently revised prose that calls the multiplied argument price-unit ATR must therefore be reconciled with FM-041; the readiness fix alone did not settle this type wording.

FM-027 remains a distinct displacement-body fraction. FM-028 and FM-029 require caller-qualified denominator and lineage review; the current scorer does not need to resume the retired rescale. Formula-policy clipping bounds are explicit parameters, distinct from imputing missing observations.

### Volume and z-score boundaries

For the selected profile, `v_t=MqlRates.tick_volume_t` (FM-089) and `V_t=v_t/mean(v_(t-n+1)..v_t)` (FM-062), full window, finite nonnegative source counts and positive mean. The current completed bar is included. `V_t` measures relative recorded tick activity, not lots, executed institutional volume or order flow. Tick Last-price volume and real bar trade volume remain separate source identities. Official structures support these distinctions: [MqlRates](https://www.mql5.com/en/docs/constants/structures/mqlrates), [MqlTick](https://www.mql5.com/en/docs/constants/structures/mqltick).

FM-063's adaptive threshold currently includes the current ratio. This is usable causally after that bar closes, but differs from a prior-only reference distribution. Document percentile/interpolation and inclusivity before choosing between variants. The new candidate uses continuous FM-062 and does not need FM-063.

FM-064's actual z-score denominator is `std(ddof=1)+1e-9`, whereas the abbreviated declaration says z-score. An exact z-score with zero standard deviation is unavailable; a regularized output is another explicit numerical contract. The old native readiness supplement evaluated a positive-std selected equation; it cannot certify this producer's regularization. FM-064 is excluded from the proposed first model.

### Warmup, absence and consumer admission

Keep historical bars for calculation. The current full-vector configuration derives 78 initial unavailable bars; this is a finite-readiness prefix, not a guarantee of settled EMA seed or later references. The new rule needs an admitted predecessor as well as the current bar. Do not hardcode 78 into the strategy. Resolve dependency-specific availability and actual contiguous trading bars from the admitted calendar.

The previous targeted change correctly rejects later unavailable canonical values. It can therefore stop a batch because a different canonical field is unavailable. A subset strategy needs a verified route through existing supply/context that admits exactly its dependency closure. This route is a **required implementation task**, not something this document claims already exists. No zeros/ones, midpoint, synthetic liquidity distance, range-volume substitution, forward fill or deletion of interior timestamps is permitted. Known false/zero stays distinct from unavailable.

## What can be reused

| FM | Measurement | Design role | Contract revision |
| --- | --- | --- | --- |
| FM-001 | body_size | DECLARED_ANCESTRY | 1 |
| FM-002 | candle_range | DECLARED_ANCESTRY | 1 |
| FM-003 | upper_wick | MEASUREMENT_ANCESTRY | 1 |
| FM-004 | lower_wick | MEASUREMENT_ANCESTRY | 1 |
| FM-010 | body_ratio | SIGNAL_OR_GEOMETRY | 2 |
| FM-028 | displacement_atr_ratio | STATE_EQUATION_INPUT | 3 |
| FM-030 | ema_spread_atr | SIGNAL_OR_GEOMETRY | 2 |
| FM-031 | momentum_score_atr | SIGNAL_OR_GEOMETRY | 2 |
| FM-040 | true_range | DECLARED_ANCESTRY | 1 |
| FM-041 | atr | DECLARED_ANCESTRY | 1 |
| FM-043 | ema_fast | SIGNAL_OR_GEOMETRY | 1 |
| FM-044 | ema_slow | SIGNAL_OR_GEOMETRY | 1 |
| FM-062 | volume_ratio | SIGNAL_OR_GEOMETRY | 3 |
| FM-070 | candles_since_retest_state | STATE_EQUATION_INPUT | 1 |
| FM-074 | atr_absolute | SIGNAL_OR_GEOMETRY | 1 |
| FM-085 | open | DECLARED_ANCESTRY | 2 |
| FM-086 | high | DECLARED_ANCESTRY | 2 |
| FM-087 | low | DECLARED_ANCESTRY | 2 |
| FM-088 | close | SIGNAL_OR_GEOMETRY | 2 |
| FM-089 | volume | DECLARED_ANCESTRY | 2 |
| FM-096 | displacement_retrace_signed | STATE_EQUATION_INPUT | 2 |
| FM-103 | upper_wick_ratio | WICK_SIGNAL_INPUT | 2 |
| FM-104 | lower_wick_ratio | WICK_SIGNAL_INPUT | 2 |
| FM-129 | reward_risk_bracket | EXECUTION_OR_PROVENANCE | 2 |
| FM-146 | quote_spread_fraction | EXECUTION_OR_PROVENANCE | 1 |
| FM-155 | confirmation_body_component | STATE_EQUATION_INPUT | 1 |
| FM-156 | confirmation_displacement_component | STATE_EQUATION_INPUT | 1 |
| FM-157 | confirmation_momentum_component | STATE_EQUATION_INPUT | 1 |
| FM-158 | confirmation_distance_component | STATE_EQUATION_INPUT | 1 |
| FM-168 | breakout_quality_score | STATE_EQUATION_INPUT | 1 |
| FM-169 | sweep_quality_score | STATE_EQUATION_INPUT | 1 |
| FM-170 | session_time_score | STATE_EQUATION_INPUT | 1 |
| FM-186 | threshold__engine__breakout__atr_saturation | STATE_PARAMETER_SUPPORT | 1 |
| FM-187 | threshold__engine__breakout__atr_weight | STATE_PARAMETER_SUPPORT | 1 |
| FM-188 | threshold__engine__breakout__body_weight | STATE_PARAMETER_SUPPORT | 1 |
| FM-189 | threshold__engine__confirmation__displacement_scale | STATE_PARAMETER_SUPPORT | 1 |
| FM-194 | threshold__engine__sweep__base_score | STATE_PARAMETER_SUPPORT | 1 |
| FM-195 | threshold__engine__sweep__proximity_penalty_cap | STATE_PARAMETER_SUPPORT | 1 |
| FM-196 | threshold__engine__time_score__overlap_count | STATE_PARAMETER_SUPPORT | 1 |
| FM-236 | base_risk_score | STATE_EQUATION_INPUT | 1 |
| FM-237 | risk_score_components | STATE_EQUATION_INPUT | 1 |
| FM-238 | retest_clock_score_decay | STATE_EQUATION_INPUT | 2 |
| FM-239 | retest_quality_score | STATE_EQUATION_INPUT | 1 |
| FM-240 | expansion_distance | STATE_EQUATION_INPUT | 1 |
| FM-241 | reset_extension_level | STATE_EQUATION_INPUT | 1 |
| FM-242 | soft_confirmation | STATE_EQUATION_INPUT | 1 |
| FM-243 | confirmation_approval | STATE_EQUATION_INPUT | 2 |
| FM-262 | bid | EXECUTION_OR_PROVENANCE | 1 |
| FM-263 | ask | EXECUTION_OR_PROVENANCE | 1 |
| FM-281 | tick_time_ms | EXECUTION_OR_PROVENANCE | 1 |
| FM-284 | terminal_chart_mode | EXECUTION_OR_PROVENANCE | 1 |
| FM-289 | price_point | EXECUTION_OR_PROVENANCE | 1 |
| FM-290 | trade_tick_size | EXECUTION_OR_PROVENANCE | 1 |
| FM-291 | contract_size | EXECUTION_OR_PROVENANCE | 1 |
| FM-292 | order_lot_min | EXECUTION_OR_PROVENANCE | 1 |
| FM-293 | order_lot_max | EXECUTION_OR_PROVENANCE | 1 |
| FM-294 | order_lot_step | EXECUTION_OR_PROVENANCE | 1 |
| FM-295 | source_origin | EXECUTION_OR_PROVENANCE | 1 |

[The reuse matrix](fm_reuse_plan.csv) carries current revisions/hashes, declared producer, existing reference classification and blockers. These are recommended reuse bindings, not semantic certification. FM-074 already supplies pipeline ATR-price: do not duplicate that measurement. The separate engine ATR producer requires its own explicit profile/readiness binding; price units alone do not establish equivalence. FM-030/FM-031 already provide the intended normalized inputs: do not register a duplicate because an alias is ambiguous. FM-010 already measures body/range. Bid/Ask, quote time, point/tick size and volume constraints already have source IDs.

Potential duplicate consolidations FM-011↔103 and FM-012↔104 require complete-domain and route review; no automatic merge is proposed. Retest, two-sided sweep, zone-distance, exact level price and policy score remain distinct where their measurements differ.

A genuinely new FM is justified only if a needed reusable market measurement has a distinct equation/domain/source/reference/timing contract and no existing identity. First search the ontology, registry, canonical implementations, geometry records and consumer matrix. Training-only standardization and explicit strategy predicates belong to versioned model/policy metadata; they do not justify duplicate raw-market FMs. If a new reusable standalone measurement is introduced during implementation, register it before code, assign its ID through existing authority and include affected consumers. No new FM ID is reserved here.

## GPU final-phase annotation and threshold-FM reuse

User clarification: **GPU IS THE FINAL PHASE.** Complete the remaining scoped reviews before GPU work. **Profitable zone ratio remains PENDING for later discussion**; no metric definition, search bounds, selected profitable numeric or GPU run is claimed.

Numeric threshold/window fields are marked `GPU_FINAL_PHASE_PARAMETER_SEARCH_PENDING` in [field ownership](fm_gpu_field_ownership.csv) and the proposal's `field_ownership` map. Existing displayed numbers are illustrative seeds; entry timing and account/data/risk constraints remain fixed contracts. GPU execution does not change FM identity or generate raw terminal observations.

[Detailed GPU/threshold design](fm_gpu_threshold_design.md) reviews all **52 threshold-specific FMs (FM-184..235)**: 34 final-phase review candidates, six fixed risk/data roles, two legacy roles, nine diagnostic roles and one retired role. The [52-row reuse matrix](fm_threshold_reuse_review.csv) records values, units, owner, exact current reads, constraints and reuse blockers. None is search-enabled and all current search ranges are null. New strategy policy thresholds cannot inherit an unrelated existing threshold ID just because units or numbers match.

## Links to the current state engine

The user requested documentation links from reusable FMs to existing states. [State-engine link review](fm_state_engine_link_review.md) and [195-row mapping](fm_state_engine_links.csv) connect current engine owners/predicates and proposed FM annotations to the nine execution-timeframe states; the three parent states retain their separate closed-parent track. Risk, source admission, diagnostics and reporting are labelled separately. No runtime wiring, new state or resolver switch is introduced; proposed links do not change the 84 connected / 195 pending strategy-path counts or semantic certification. GPU remains final and profitable zone ratio remains pending.

## New strategy design: EMA pullback recovery

Research name: **ema_pullback_recovery**, revision proposal-20261103-v3-equations. This is a new candidate design, not a registered S-code. First study: **XAUUSD M15, BUY only**. SELL or another symbol is a separate recorded study and requires that account/instrument's permission. Existing spot long-only restrictions must remain in force; no account size, leverage, risk budget or lot bound is invented.

Hypothesis: within a positive EMA regime, a negative-momentum close below the fast EMA followed by a recovery above it, a substantial candle body, elevated recorded tick activity and a prior lower wick larger than its upper wick may contain useful information about a later cost-adjusted trade outcome. Both the rule's edge and the incremental model value are falsifiable and currently unmeasured.

With `s=FM-030`, `m=FM-031`, `B=FM-010`, `V=FM-062`, `F=FM-043`, `C=FM-088`, `A=FM-074`, the rule is:

```text
eligible_t = admitted and consecutive completed bars (t-1,t)
             and s_(t-1) >= s_min and s_t >= s_min
             and C_(t-1) <= F_(t-1) and C_t > F_t
             and m_(t-1) <= 0 and m_t >= m_min
             and B_t >= b_min and V_t >= v_min
             and FM-104_(t-1) > FM-103_(t-1)
             and all required available_at <= decision_at
```

Every inequality and equality boundary is intentional. This defines a two-bar recovery condition, not an assertion about institutional intent or a CRT sweep. An EMA sign alone is not called a crossover. A predecessor across a missing bar or non-admitted calendar boundary is ineligible, not a reconstructed setup.

Independent predicate examples for the later tests (injected values test the rule, not producer conformance): `s_prev=.5, s_now=.6, C_prev=100, F_prev=100.2, C_now=101, F_now=100.5, m_prev=-.2, m_now=.5, B=.7, V=1.4` qualifies only when timing/source checks and the previous-bar FM-104>FM-103 geometry condition also pass. Equal previous wicks fail the strict v3 condition. Setting `C_now=F_now` fails the strict recovery inequality. `V=1.20` passes the inclusive activity boundary; unavailable V refuses admission rather than becoming a false market observation. Setting both current spread and momentum to a legacy price-scaled binding refuses semantic admission even if the numbers pass the thresholds.

Illustrative numeric seeds (never missing-data defaults or final GPU-selected settings): EMA spans 9/21, ATR SMA 14, volume SMA 20, `s_min=.10`, `m_min=.05`, `b_min=.50`, `v_min=1.20`; stop distance `1.50*A_t`, reward:risk 2, timeout after 16 completed trading bars, entry expiry no later than the next admitted M15 close. Existing active-file spans/windows match the four indicator settings, but the study must freeze its own exact injected configuration and EMA history seed. These numbers are illustrative seeds, not selected or optimized values. GPU search is deferred to the final phase after remaining reviews and the profitable-zone-ratio discussion; no search occurs in this documentation pass.

### Entry, exit, cost and invalidation

Signal time is the completed bar's admitted availability/publication time, not an assumed native open timestamp. Entry uses the first coherent executable Ask strictly after the decision and within the expiry; record receipt and latency. No quote/clock/freshness proof means no executable entry. Stop=`actual_entry-1.5*A_t`, target=`actual_entry+2*(actual_entry-stop)`. Use tradable tick-size rounding through the canonical instrument/planner authority, recheck FM-129 and account sizing after rounding; never round lots up to bypass a budget. Final geometry and actual fill are separate objects.

This proposed object is a **single-target fixed bracket with a time exit**, not the production partial-TP/trailing trade. It has no break-even/trailing assumption. Use ordered admitted quotes to evaluate exits, including post-fill ticks in the same entry bar. Long exits execute on Bid, with actual stop-gap/slippage rules and explicit limit-fill treatment. At timeout, exit on the first eligible executable Bid; missing exit coverage makes the label unavailable, not a win, loss or synthetic close. Cancel stale/unfilled intent and do not carry it to an unrelated recovery.

Independent geometry example: for a supplied actual entry of 100 and A=2, risk distance=3, stop=97 and target=106 before instrument rounding. With supplied actual exit fill 96, gross price R=(96-100)/3=-4/3, not a clipped -1; costs still require their own evidence. A post-fill touch of the stop during the entry bar must be seen, while a pre-fill touch must not be used as an exit.

The existing `research.measurement.forward_walk` accepts future bars strictly after `entry_index`; a next-bar-open entry adapter that then excludes the rest of its entry bar would miss genuine stops/targets. Do not solve this by lying about entry_index. Reuse this authority only when its object/timing contract matches, or extend it through governance for same-entry-bar post-fill evidence. OHLC without tick ordering can support a separately named conservative/ambiguous diagnostic scenario; it is not an executable label set and cannot be silently mixed with tick-labelled training rows.

Executable Bid/Ask prices already account for crossed spread. Apply only additional commission, nonduplicated slippage, financing and account-currency conversion from the frozen broker/instrument contract. Bar spread points, current Market Watch spread and a flat 12bps assumption are not interchangeable historical costs. No generic zero commission, zero swap or guessed fee is supplied when evidence is absent. Scope costs to the actual holding interval and retain gaps/expiry/unavailability.

One open position per instrument, no pyramiding or grid. Use existing capital/risk/planner gates and the selected account restrictions. Passing the signal rule does not authorize an order. Report setup ineligibility, no quote, no fill, invalid bracket and risk rejection separately.

### Comparison with existing strategies

S2 checks RSI/Bollinger proximity; S3 checks swing breakout geometry; S15 uses swing sequence/MACD and magnitude bands; S17 uses active range edges. Their inspected source predicates differ from this explicit two-bar EMA recovery. All are related research comparators, not proof that the proposed idea is economically novel. Do not rename one merely to claim a new strategy, and do not populate no-link FMs just to improve the usage count.

The current StrategyResult valid-ID set accepts S1..S17. Later implementation must register a reviewed fresh strategy identity and update the orchestrator/package/result authorities together. The model score cannot be stuffed into a field documented as calibrated confidence without defining and validating that interpretation. Reuse BaseStrategy strict reads/account checks, but review `_finalize` close-based suggested entry before claiming it implements the next-quote entry above.

## New model design: FM recovery logistic selector

Research name: **fm_recovery_logit**. A new **model design**, not a trained artifact or active model. It predicts the outcome of the exact proposed trade conditional on eligibility; it is not a Gaussian-similarity score or a generic market-direction classifier.

Fixed input order:

1. FM-030 normalized EMA spread, dimensionless.
2. FM-031 normalized one-bar move, dimensionless.
3. FM-010 body/range fraction.
4. FM-062 relative recorded tick activity.
5. FM-041 close-relative ATR.

Input identities include the exact revisions and definition hashes in [the machine-readable proposal](fm_strategy_model_proposal.json). No raw price, unknown zone state, event-age zero sentinel, FM-063 flag or FM-064 regularized z-score is included. Do not load an old 35/38/79-dimensional checkpoint under these five names.

```text
y_i = 1 if valid frozen research-trade net_R_i > 0, else 0 for a valid net_R_i <= 0
z_ij = (x_ij - training_mean_j) / training_std_j
p_i = sigmoid(beta_0 + sum_j beta_j * z_ij)
selected_i = eligible_i and p_i >= tau_selected
tau_selected = PENDING_FINAL_GPU_PHASE
```

The model is L2 logistic regression, with explicit proposed `C=1`, lbfgs, intercept on, no class weighting, max_iter=1000, tol=.0001. Learn coefficients only from the admitted development set. Means and population standard deviations (ddof=0) are fitted on each training fold only; no global fit, imputation or implicit column removal. A constant required column, single-class labels or optimizer nonconvergence produces INSUFFICIENT/MODEL_INVALID with a reason; it does not trigger fabricated coefficients or an alternate estimator. Pin the installed sklearn version and parameter interface before implementation. [Official logistic regression documentation](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) describes the estimator; this strategy and label design are proposals, not claims from that source.

Missing/ambiguous/incomplete outcomes are unavailable, never labelled zero. Derive labels from the exact post-decision execution object, with gross PnL, costs and risk denominator in the same instrument/account units. Do not reuse scanner `outcome`/`rr_achieved` labels or today's price to repair historical gaps. Binary positive-net classification does not by itself establish positive expected R; timeout payoffs, cost tails and selection must be evaluated directly.

The 0.55 threshold is an illustrative seed; final selection remains pending for the final GPU phase and its metric discussion. It is not a calibrated break-even probability or fitted optimum. Report log loss, Brier score, calibration curve and economic results separately. Do not assert calibration simply because logistic regression emits a number in [0,1]. Compare with a training-frequency/intercept-only predictor; a raw model prediction is not an execution or capital authority.

## Leakage control, evaluation and stopping rules

Before any fit freeze dataset identity/hash, source-clock/calendar admission, source coverage and exact development/holdout UTC boundaries, measurement/exit/cost/account contracts, feature versions, indicator seed, candidate rule, model specification, all prior touched windows and a trial ledger. Unknown runtime inputs are mandatory supplied fields, not defaults; exact corpus dates are currently pending. Use the existing UI research execution/plan and touch-ledger path for launched studies; do not bypass it with an unrecorded script.

Use up to five expanding chronological development folds when sample sufficiency allows. Each fitted transform sees only its training segment. Purge any training event whose **actual outcome interval** overlaps validation; entry delay, 16-bar holding timeout and delayed final fill are part of that interval. A fixed index gap of 16 is not automatically enough. The official [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) supplies chronological splits/gap mechanics, but does not implement this trade-interval purging or resolve an irregular trading calendar for us. Split after event/time admission, not by shuffled bars.

Build valid labels for raw eligible events independent of whether the current model would select them. Such event labels may overlap and require purge/block-aware diagnostics. Economic replay separately enforces one open position; model rejection can change later position eligibility and therefore must be simulated, not credited using an additive filtered ledger. Report both matched-candidate ranking and full sequential account outcomes; do not confuse the two.

First-study arms: (A) identical rule/exits/costs/account without model, (B) that rule with a logistic selection threshold frozen after development search and before holdout. Report intercept-only prediction as a diagnostic. These planned comparisons, not each FM input, define the trial family. Log every later threshold/feature/direction/window change as an additional exploration; no multiple variants quietly sharing a fresh holdout. Holdout must be later than all touched ends for the scoped family and used once.

Current repository policy specifies at least 30 holdout trades, 2000 bootstrap resamples, 95% CI and positive lower bound on mean net R. Preserve these minima. Add dependence-aware trade/calendar blocks chosen from development overlap, and report block-method details rather than assuming IID trades. Economic advancement also needs positive matched-window account net improvement over the rule baseline with a positive lower confidence bound, no breach of existing account drawdown/risk limits, and cost/slippage/tail sensitivity. AUC, hit rate or probability calibration alone cannot pass this gate. Exact sample-power and block-length sufficiency remain explicit evidence tasks; if insufficient, report INSUFFICIENT, not PASS. Failed/insufficient holdout is reported without reusing it for tuning.

No economic experiment has been run by this documentation pass. The cached 1000-bar native sample checks selected indicator arithmetic only and is not a permitted shortcut for prospective model validation.

## Implementation order and single-batch delivery boundary

| Step | Work | Existing authorities | Acceptance | Stop condition |
| --- | --- | --- | --- | --- |
| 1 | Freeze scope and inventory | ontology iterator, current atlas/inventory, representation and consumer records | 279 exact current definitions, version/source hashes, complete review universe; keep IDs and 79-vector order | Definition change invalidates affected evidence |
| 2 | Adjudicate equation unknowns | market_ontology.yaml, FM review ledger, canonical implementations | Each DOC-U01..15 has an evidence verdict, independent example/counterexample, affected edges and residual scope | Selected blockers cannot remain UNKNOWN |
| 3 | Resolve usage and aliases | equation map candidate sets, strategy/helper walker, consumer/ownership graph | Resolve 48 snapshot ambiguous sites and five declaration edges or retain exact unresolved requirements; include non-strategy consumers | No first-alias winner; no unused verdict from no-reference |
| 4 | Implement semantic dependency admission | existing semantic_contracts, semantic_equivalence, resolver_supply and strategy_context | Required/provided ID+origin+revision+units+basis+reference+selector+timing+validity+config compatibility on each actual edge | Hash identifies declaration; independent conformance still required |
| 5 | Implement subset readiness | FeaturePipeline and existing supplier/context authorities | Per-consumer dependency mask with source positions/reasons, consecutive previous/current bars, no unrelated full-vector gate leakage | Do not pad old model vector; no hidden row drops |
| 6 | Prepare the new research strategy adapter | BaseStrategy, StrategyResult, strategy orchestrator/registry, explicit research config | Implement proposal rule without re-deriving registered FM math; register fresh strategy ID through authorities; immutable versioned package; no production enable | Current IDs accept S1..S17; do not simply return S18 |
| 7 | Bind execution and outcomes | admitted corpus/terminal values, measurement contract, canonical single-target walk and component costs | Post-decision executable fills, same-entry-bar handling, exact bracket/expiry/cost object and signed account PnL; independent tiny paths | Current bar walker excludes entry bar; never pass wrong entry index to hide it |
| 8 | Prepare model contract and training recipe | existing model_registry, metadata/contract stamps and research training route | Five-feature contract, deterministic preprocessing/target/interface and independent tiny fixtures; data/parameter blockers explicit; training deferred to final research phase | No old 79/38/35-feature checkpoint reuse and no invented coefficients |
| 9 | Freeze prospective evaluation and pending-objective discussion | existing research plan/holdout route and touch ledger | Complete remaining reviews, settle profitable-zone-ratio equation and search domains, record all trials/windows and untouched holdout; no massive search before these close | No outcome/hash parity requirement and no self-awarded economic approval |
| 10 | Final GPU research phase and evidence publication | construction protocol, atlas generator, model/strategy metadata, status inventory | After prerequisites: admitted batch FM computation, constrained development candidate search/model fit, exact cost/account evaluation, frozen finalist and independent holdout; publish all outcomes and rereview | PENDING metric, domain, data or semantic blocker means no GPU run; no activation or economic approval from speed |

[Machine-readable acceptance checklist](fm_implementation_acceptance.csv) is the implementation handoff. Resolve semantic blockers and finalize the contract first; then implement the mutually dependent ontology/registry/supply/consumer/model changes coherently in the later batch. Independent documentation/adjudication may continue while a data blocker is open. Do not code guessed semantics to make a complete-looking batch.

The new candidate can be validated on its own reviewed dependency closure; that does not require making every research/historical FM active. Conversely, accepting this subset does not close global mapping or justify an unused count. New strategy/model paths need construction-impact and script registration obligations where applicable; maintain selected production config, account guards, immutable historical artifacts and original IDs.

Required independent contract cases: valid/flat OHLC; missing/zero volume mean versus valid volume zero; current-inclusive window edges; price rescaling; relative-versus-price ATR; wrong selector/hash/source; missing/stale/future quote; missing previous bar/calendar; EMA seed differences; exact inequality boundaries; pre-event absence in unaffected callers; same-entry-bar stop/target; delayed/gap fill; tick/point mismatch; lot rounding below budget; training-fold transform isolation; overlapping outcome purge; class/variance/convergence insufficiency; missing model; and an unregistered strategy/model ID. Expected values are independently specified from equations and small paths, not copied historical outputs.

Full-batch acceptance publishes per-route semantic verdicts separately from producer conformance and activation. Enumerate changed/reused/new FMs, consumer impact, model incompatibilities, tests and remaining rereview. Every FM must be classified used/scoped-unused/unresolved within a declared complete universe before a final unused count is issued. Never add a consumer solely to turn an unused number into zero.

## Current evidence and limits

Prior targeted readiness validation recorded 364 passed, 3 skipped and no failures, bound to its own source hashes. It is not a test result for this not-yet-implemented design. Historical diagnostic snapshot remains 225 passes/148 failures with mixed removed-domain and superseded expectations; it is not silently waived or called all preexisting. Repository-wide/model/trading approval remains open.

The cached native MT5 XAUUSD M15 sample has 1000 bars. Four selected bar-count equations had no nonfinite values after a derived 78-bar prefix; raw source times were left unconverted. See [native supplement](C:/Users/Hi/Documents/Codex/2026-11-02/pi/outputs/fm_nan_terminal_readiness.md). No quote-tick label archive, clock certificate, new backtest or trained model is produced by this document. External references establish API/estimator definitions only.

Current static pointer: `v2_htfcrt_2026_08`; selectors `atr_absolute` / `e01_lifecycle`. These are file observations, not proof of actual consumer injection. Source fingerprints, exact candidate pins and snapshot counters are in [design evidence](fm_implementation_design_evidence.json). Current equation inventory has no hash mismatch across 279 definitions. Any relevant source/selector/contract change invalidates affected decisions and requires rereview.

| Source | Symbol | Line |
| --- | --- | --- |
| [ src/features/feature_pipeline.py ](D:/Tradelatest/src/features/feature_pipeline.py:295) | required_warmup_rows | 295 |
| [ src/features/feature_pipeline.py ](D:/Tradelatest/src/features/feature_pipeline.py:576) | compute_volume_features | 576 |
| [ src/features/feature_pipeline.py ](D:/Tradelatest/src/features/feature_pipeline.py:949) | compute_normalization | 949 |
| [ src/features/feature_pipeline.py ](D:/Tradelatest/src/features/feature_pipeline.py:1012) | compute_canonical_volatility_features | 1012 |
| [ src/features/feature_pipeline.py ](D:/Tradelatest/src/features/feature_pipeline.py:1060) | compute_canonical_ema_features | 1060 |
| [ src/features/feature_pipeline.py ](D:/Tradelatest/src/features/feature_pipeline.py:1302) | promote_volume_spike | 1302 |
| [ src/features/derived_math.py ](D:/Tradelatest/src/features/derived_math.py:56) | retest_depth | 56 |
| [ src/features/derived_math.py ](D:/Tradelatest/src/features/derived_math.py:142) | volatility_ratio | 142 |
| [ src/features/candle_math.py ](D:/Tradelatest/src/features/candle_math.py:50) | body_ratio | 50 |
| [ src/features/resolver_supply.py ](D:/Tradelatest/src/features/resolver_supply.py:206) | finite_value | 206 |
| [ src/features/strategy_context.py ](D:/Tradelatest/src/features/strategy_context.py:297) | quote_spread_fraction | 297 |
| [ src/engines/scoring_engine.py ](D:/Tradelatest/src/engines/scoring_engine.py:37) | compute_scores | 37 |
| [ src/strategies/base_strategy.py ](D:/Tradelatest/src/strategies/base_strategy.py:302) | _finalize | 302 |
| [ src/research/measurement/forward_walk.py ](D:/Tradelatest/src/research/measurement/forward_walk.py:80) | signal_geometry | 80 |
| [ src/research/measurement/forward_walk.py ](D:/Tradelatest/src/research/measurement/forward_walk.py:105) | forward_walk | 105 |

Document completion verdict: **DOCUMENTATION GAP addressed for the requested handoff scope**. Runtime semantic mapping and the new strategy/model remain **pending evidence and implementation**, explicitly itemized above. No global EQUAL, model performance, production activation or unused-count claim is made.
