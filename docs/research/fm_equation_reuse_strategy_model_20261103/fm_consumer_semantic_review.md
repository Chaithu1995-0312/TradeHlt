# Complete FM consumer and semantic review ledger

03 Nov 2026. **All 279 current FMs have a recorded consumer and semantic review disposition, including every item in the prior 169 queue. End-to-end semantic certification is not complete.** This review found concrete blockers; it does not turn them into approvals. The canonical ontology remains UNVERIFIED. Runtime implementation stays on hold pending the designed fix pass.

| Review result | Count |
| --- | ---: |
| Consumer identities reviewed | 279 / 279 |
| Prior remaining queue reviewed | 169 / 169 |
| Semantic contracts reviewed | 279 / 279 |
| Existing consumer use established, deduplicated | 197 |
| Use not established / held / transport-only | 82 |
| End-to-end semantic certificates granted | 0 |
| Named review issues | 15 |

The use count includes strategy/state paths, uniquely resolved internal inputs, and the separately labelled actual execution/reporting/diagnostic consumers. It does not mean all consumers are live, economically useful, or semantically compatible. A producer, test, API declaration, disabled/default role or proposed annotation alone is insufficient. Active=false also is not proof of non-use: current callers can still consume a historical quantity under its explicit identity. Unique input names also are insufficient when source/profile differs: request bid/ask, configured contract size and engine ATR are not automatically native terminal or pipeline observations. The withheld edges are recorded explicitly.

## Consumer dispositions

- USED_STRATEGY_STATE: **137**
- PRODUCED_OR_REFERENCE_ROUTE_UNPROVEN: **3**
- HISTORICAL_OR_DORMANT_REFERENCE: **36**
- USED_OTHER_IMPLEMENTED_CONSUMER: **60**
- RETIRED_EXCLUDED: **1**
- CONTEXT_TRANSPORT_ONLY: **10**
- SOURCE_ADAPTER_NOT_WIRED: **32**

## Independent evidence

Five semantic identity questions are **closed as intentionally distinct**, without granting end-to-end certificates: retained share versus signed giveback; wick versus close-location fractions; native MT5 quantity fields; pattern shapes versus illustrated context; and clipped inverse versus direct distances. Exact decisions and counterexamples are in the evidence JSON.

The explicit equation/domain/causal-window probes ran **1979 cases: 1976 passed, 3 failed**. Two failures reproduce S15's missing causal index/window transport for FM-072/073; the third reproduces the state encoder's canonical-key supply mismatch for FM-090/091/092. None is waived. The focused existing suite ran **300 tests: 272 passed and 28 failed**. Its failures include superseded schema/NaN/activation expectations, unprepared calendar/window fixtures and state identity/key incompatibilities; the new probes separate stale expectations from actual caller defects. No tests or runtime code were rewritten to manufacture a pass.

Fresh read-only MT5 evidence captured XAUUSD, BTCUSD and EURUSD. Quotes were approximately two hours ahead of receipt and were refused by the adapter under the explicit review freshness policy. Current chart mode was BID; Last/deal volume and real bar volume were unavailable/zero in this sample. That does not establish historical CSV provenance, day-reset semantics or real-trade coverage. [MqlTick](https://www.mql5.com/en/docs/constants/structures/mqltick) defines Last-price volume separately from [MqlRates](https://www.mql5.com/en/docs/constants/structures/mqlrates) bar tick volume. [Symbol properties](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants) define chart mode and points-based spread. No timestamp offset, zero fill or volume substitution was inferred.

The observed server was ICMarketsSC-Demo (Raw Trading Ltd). The [Global broker help centre](https://www.icmarkets-global.com/en/help-resources/help-centre) documents its seasonal server/chart clock, and a [dated broker notice](https://www.icmarkets.com.au/blog/us-daylight-savings-server-time-changing-to-gmt2-2026/) identifies the November 2026 standard-time change. The measured difference is consistent with that policy. This is a supported explanation, not proof that every native epoch field or historical CSV has an admitted conversion. CERT-01 therefore requires a broker-specific source profile and boundary verification; it does not assert actual future market events.

The source census parsed **2,505** Python files in src/scripts/tools/tests, excluded snapshot/archive directories and separated tests. One syntax-invalid governance script is recorded. The census is a search boundary, not a repository-wide non-use proof.

## Blocking findings and implementation requirements

### CERT-01 — Native clock needs an admitted broker-specific interpretation

FMs: FM-262, FM-263, FM-280, FM-281, FM-282, FM-285, FM-287. Status: **OPEN**.

Fresh read-only MT5 snapshot: interpreting native time as UTC gives approximately -7200 seconds quote age on all three symbols. The current adapter refuses it. The observed server is ICMarketsSC-Demo, company Raw Trading Ltd. The broker Global help centre documents a server/chart clock with a two-hour standard offset and a three-hour US-DST offset. A dated broker notice identifies the November 2026 return to standard time. This corroborates a broker-server-clock explanation, not a proof of genuinely future market events or a complete native-field/historical-CSV conversion contract.

Required resolution: Bind the exact provider/server, native clock field and verified date/DST conversion in an explicit source profile; preserve raw native and receipt timestamps and test DST boundaries. Broker policy is primary supporting evidence, not permission to infer a universal two-hour repair or relax freshness.

### CERT-02 — S15 caller omits causal magnitude-window arguments

FMs: FM-072, FM-073. Status: **OPEN**.

Actual BaseStrategy._magnitude_code passes series only. MagnitudeStateEncoder requires series + as_of_index + window. Two independent probes return None rather than the admitted high-band code 2.

Required resolution: Pass declared trailing-window length and its causal last index from S15, preserve gap reset and full-window admission, then verify an actual S15 compute route. Runtime fix remains outside this review.

### CERT-03 — State encoder key supply and resolver identity projection disagree

FMs: FM-058, FM-059, FM-060, FM-061, FM-065, FM-090, FM-091, FM-092, FM-093, FM-094, FM-095. Status: **OPEN**.

Current FM-090/091/092 are vector-bound under *_e01 ontology entry names, but CANONICAL_FEATURES still carries unsuffixed dictionary keys. An independent FeatureStateEncoder.classify probe with every canonical key raises missing double_sweep_e01, sweep_detected_e01 and liquidity_sweep_e01. Historical unsuffixed declarations remain loaded as non-vector identities; matching numeric state codes do not establish event/reference equality.

Required resolution: Bind actual vector_key and FM revision/profile explicitly in dictionary/vector interpretation and resolver predicates. Verify a complete canonical mapping through resolve, then independently check per-side lifecycle and prior/current references. Do not restore historical identities by alias.

### CERT-04 — Relative ATR argument versus price-unit prose remains contradictory

FMs: FM-020, FM-021, FM-024, FM-025, FM-030, FM-031, FM-095. Status: **OPEN**.

The executable family reconstructs A=a*C; passing price-unit A into the same atr*C argument divides twice by price.

Required resolution: Declare a=FM-041 and A=FM-074 at every signature, version contradictory prose/metadata together, and bind each caller instance; positive-domain examples do not certify an ambiguous argument contract.

### CERT-05 — Range proxy / position declaration retains retired numeric fallbacks

FMs: FM-159, FM-160. Status: **OPEN**.

FM-159 formula says otherwise 1; current pipeline emits NaN when its trailing mean is unavailable. FM-160 formula says flat-range 0.5; current pipeline emits NaN.

Required resolution: Align the intended formula and invalid-domain declaration to explicit unavailable, retaining valid zero separately. Never restore fallback values to satisfy old wording.

### CERT-06 — Broker cap/grid declaration differs from current legal lot order

FMs: FM-249. Status: **OPEN**.

The declaration min(floor(raw),lot_max) can produce off-grid 0.37; current implementation floors after cap to 0.3 on a 0.1 grid.

Required resolution: Declare floor_to_step(min(raw,lot_max)) with minimum-lot refusal and matching account/quote currency, and verify both cap and risk-budget boundaries.

### CERT-07 — Z-score epsilon and zero-variance policy need an explicit identity

FMs: FM-064. Status: **OPEN**.

Current rolling z-score divides by std(ddof=1)+1e-9; the abbreviated equation omits the regularizer.

Required resolution: Choose and register exact or explicitly regularized z-score semantics, epsilon units and scale/zero-variance behavior before declaring equality.

### CERT-08 — Some confirmation formulas still describe zero fills for missing inputs

FMs: FM-156, FM-157, FM-158, FM-237, FM-242. Status: **OPEN**.

Component shorthand includes if ATR unavailable then 0; aggregate now refuses unavailable confirmation inputs. compute_score still assembles optional components from default-bearing RiskScore fields.

Required resolution: Complete the all-required-component validity contract and named aggregate admission. Preserve valid zero and forbid missing-component defaults; do not certify shorthand and aggregate as equal.

### CERT-09 — Parameter roles are not all actually injectable

FMs: FM-189, FM-189, FM-198, FM-199, FM-200, FM-217, FM-218, FM-227, FM-234. Status: **OPEN**.

FM-189 still multiplies the inline constant 1.5; several registered roles have literal/different/no current parameter reads.

Required resolution: Bind each named role into the owning equation with strict units/domains before GPU search. Keep retired roles excluded; GPU remains the final phase.

### CERT-10 — Historical corpus, day reset and real-volume coverage are not proved by a snapshot

FMs: FM-264, FM-265, FM-266, FM-267, FM-268, FM-269, FM-270, FM-271, FM-272, FM-273, FM-274, FM-275, FM-276, FM-277, FM-278, FM-279, FM-085, FM-086, FM-087, FM-088, FM-089. Status: **OPEN**.

Current terminal chart mode is BID and sample Last/deal volumes and real bar volume are zero. A current snapshot does not establish old CSV source basis, provider day reset or real-volume availability.

Required resolution: Attach historical feed-origin, bar completion/clock and quantity-coverage evidence; current-day extremes are not prior-day levels; MqlTick.volume is not bar tick_volume.

### CERT-11 — Quote and exact-reference transport lacks a certified complete caller envelope

FMs: FM-075, FM-076, FM-077, FM-078, FM-095, FM-103, FM-104, FM-129, FM-143, FM-144, FM-146, FM-249, FM-262, FM-263, FM-291, FM-252, FM-253, FM-254, FM-255, FM-256, FM-257, FM-258, FM-259, FM-260, FM-261. Status: **OPEN**.

Producer math and source reader identity can be grounded while source/reference/available_at validity is not carried and checked on every route. Do not propagate request bid/ask names to native MT5 FM-262/263, configured sizing contract_size to terminal FM-291, or engine ATR to a pipeline ATR identity without source/profile evidence. Those edges were withheld from this inventory.

Required resolution: Verify one complete producer -> transport -> selected consumer profile per supported route, including validity, side, exact event/zone reference, expiry and source/available times. A source read alone is insufficient.

### CERT-12 — Learned artifacts do not have admitted matching measurement snapshots

FMs: FM-029, FM-175, FM-243. Status: **OPEN**.

Registered dimensions/model files or identical code cannot prove training-time input semantics or selected serving activation.

Required resolution: Provide the exact training/serving feature definition and normalization hashes, frozen chronology and selected registry evidence. No model retraining, deployment or parity exercise is authorized by this review.

### CERT-13 — Verification has stale fixtures as well as real state/caller incompatibilities

FMs: FM-022, FM-023, FM-030, FM-031, FM-071, FM-072, FM-073, FM-090, FM-091, FM-092, FM-103, FM-104, FM-120. Status: **OPEN**.

The focused suites include stale schema/zero-range/activation expectations, missing calendar/window fixtures and state identity/key incompatibilities. All exact outcomes are retained in the test ledger.

Required resolution: Revise tests only against the independently adjudicated current contracts; keep regression tests that expose real caller defects. Do not change runtime to satisfy stale expectations.

### CERT-14 — Caller-side defaults remain outside a certified invalid-domain contract

FMs: FM-164, FM-165, FM-175, FM-180, FM-183, FM-234. Status: **OPEN**.

ExecutionEngine still has no-score/linear fallback risk stamps; legacy signal and diagnostic/admission boundaries need caller-specific validity proofs.

Required resolution: Trace and refuse missing measurements at each relevant caller, separating construction hints, diagnostics and actual economic admission; preserve account restrictions.

### CERT-15 — One source file cannot be parsed by the static consumer census

FMs: Search scope. Status: **OPEN**.

[{'path': 'scripts/governance/crt_config_construction_census.py', 'error': "unmatched ')' (<unknown>, line 117)"}]

Required resolution: Repair or separately adjudicate the syntax-invalid governance script. This prevents a repository-wide absence proof; no claim of global unused FMs is made.

## Per-FM audit and closure

[279-row CSV](fm_consumer_semantic_review.csv) and [complete evidence JSON](fm_consumer_semantic_review.json) retain each equation, units, inputs, window/warmup, timing, missing-value and lifecycle contract; current source proof; candidate/test-only references; numeric case links; blocker IDs; and next action. [Search manifest](fm_consumer_review_search_manifest.json) pins the inspected source universe. The atlas exposes the same ledger and filters.

A certificate requires the intended mathematical/market measurement, domain, unit, price/volume basis, reference/lifecycle and causal availability to match at an actual producer-to-consumer boundary, supported by independent checks. A test pass, schema hash, source-name match, ontology declaration or successful terminal call alone is insufficient. Current arithmetic scope passes are positive evidence, not global equality or economic validation.

Next implementation is a single separately scoped fix pass against the named findings. External clock/history/model evidence cannot be fabricated. GPU remains final; profitable zone ratio remains pending.
