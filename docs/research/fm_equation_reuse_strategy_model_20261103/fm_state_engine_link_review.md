# FM links to the current state engine

03 Nov 2026. **Documentation links only.** The user asked to connect reusable FMs to the existing state engine. No new CRT state, predicate, threshold, vector slot or runtime link is introduced. Source/config/model behavior and resolver switches remain unchanged. GPU stays the final phase; profitable zone ratio stays pending.

The 195-row worksheet covers the current no-unique-strategy-path queue. Many of these FMs already have registered engine/decision owners; others could supply annotations. Absence of a strategy tag does not make them unused. Conversely, adding this document link does not make a proposed consumer real, reduce the 195 queue or certify semantic equality.

## Existing state-engine destinations

The engine enum has nine execution-timeframe identities plus three disjoint parent-timeframe identities. The grounded MKT-P01 episode contract distinguishes market stages from position execution/resolution; keep that distinction even though the engine enum contains both. Identity is authored in active_models.yaml and generated into _crt_state_generated.py; state_identity.py is the public import surface. Parent classifications belong to ParentCRTTrack and require closed calendar-true parent candles, not a child indicator or a current-day running high/low.

| Existing state | Current engine source destination | FM evidence/context links in the 195-row scope |
| --- | --- | --- |
| RANGE | [CRTConstructor._range_sweep_founding](D:/Tradelatest/src/config_layer/crt_constructor.py:248) | FM-159, FM-166, FM-174 |
| SHADOW_PENDING | [CRTConstructor._shadow_resume](D:/Tradelatest/src/config_layer/crt_constructor.py:373) | No new state-defining FM link proposed |
| SWEEP | [StateMachine.try_range_to_sweep](D:/Tradelatest/src/config_layer/crt_engine_v2.py:1209) | FM-003, FM-004, FM-005, FM-011, FM-012, FM-013, FM-058, FM-059, FM-060, FM-065, FM-090, FM-091, FM-092, FM-093, FM-103, FM-104, FM-160, FM-169, FM-172, FM-296, FM-297 |
| DISPLACEMENT | [StateMachine.try_sweep_to_displacement](D:/Tradelatest/src/config_layer/crt_engine_v2.py:1260) | FM-003, FM-004, FM-005, FM-011, FM-012, FM-013, FM-022, FM-023, FM-028, FM-030, FM-031, FM-065, FM-069, FM-071, FM-072, FM-073, FM-083, FM-093, FM-103, FM-104, FM-159, FM-160, FM-161, FM-162, FM-163, FM-168, FM-169, FM-173, FM-174, FM-240, FM-241 |
| EXPANSION | [StateMachine.try_displacement_to_expansion](D:/Tradelatest/src/config_layer/crt_engine_v2.py:1604) | FM-022, FM-023, FM-028, FM-030, FM-031, FM-069, FM-071, FM-072, FM-073, FM-075, FM-076, FM-077, FM-078, FM-130, FM-131, FM-132, FM-133, FM-134, FM-135, FM-136, FM-137, FM-138, FM-139, FM-159, FM-161, FM-162, FM-163, FM-168, FM-173, FM-174, FM-240, FM-241, FM-252, FM-253, FM-254, FM-255, FM-256, FM-257, FM-258, FM-259, FM-260, FM-261 |
| EXPIRED | [CRTConstructor._expansion_ttl](D:/Tradelatest/src/config_layer/crt_constructor.py:497) | No new state-defining FM link proposed |
| RETEST | [StateMachine.try_expansion_to_retest](D:/Tradelatest/src/config_layer/crt_engine_v2.py:1787) | FM-003, FM-004, FM-005, FM-011, FM-012, FM-013, FM-021, FM-022, FM-023, FM-027, FM-030, FM-031, FM-061, FM-070, FM-075, FM-076, FM-077, FM-078, FM-094, FM-095, FM-096, FM-103, FM-104, FM-130, FM-131, FM-132, FM-133, FM-134, FM-135, FM-136, FM-137, FM-138, FM-139, FM-155, FM-156, FM-157, FM-158, FM-160, FM-167, FM-170, FM-171, FM-172, FM-173, FM-177, FM-236, FM-237, FM-238, FM-239, FM-241, FM-242, FM-243, FM-252, FM-253, FM-254, FM-255, FM-256, FM-257, FM-258, FM-259, FM-260, FM-261 |
| EXECUTION | [StateMachine.try_retest_to_execution](D:/Tradelatest/src/config_layer/crt_engine_v2.py:2077) | FM-068, FM-070, FM-155, FM-156, FM-157, FM-158, FM-167, FM-170, FM-171, FM-172, FM-177, FM-236, FM-237, FM-238, FM-239, FM-242, FM-243 |
| RESOLUTION | [StateMachine.try_execution_to_resolution](D:/Tradelatest/src/config_layer/crt_engine_v2.py:2087) | No new state-defining FM link proposed |
| RANGE_C1 | [ParentCRTTrack.on_parent_close](D:/Tradelatest/src/config_layer/parent_crt.py:112) | No automatic FM binding proposed; preserve closed parent source/track |
| MANIPULATION_C2 | [ParentCRTTrack._detect_parent_sweep](D:/Tradelatest/src/config_layer/parent_crt.py:157) | No automatic FM binding proposed; preserve closed parent source/track |
| DISTRIBUTION_C3 | [ParentCRTTrack._directional_impulse_confirmed](D:/Tradelatest/src/config_layer/parent_crt.py:169) | No automatic FM binding proposed; preserve closed parent source/track |

These are destinations for review, not new acceptance predicates. Existing constructor/state-machine rules still decide transitions. In particular the RETEST row points to the engine swept-edge/range geometry, not pipeline EMA proximity; an EXECUTION annotation is not permission to open a position. SHADOW_PENDING and EXPIRED require memory/lifecycle, not a current float threshold alone.

## How the links should be used

| Link role | Treatment |
|---|---|
| Existing engine formula/geometry/confirmation owner | Link to the existing named source calculation and stage. Preserve its exact episode/reference and validity; the source function is evidence, not independent semantic certification. |
| Existing resolver declaration/link tag | Record the actual when-block/key and every candidate FM identity. Resolve entry versus dwell, actual normalization/sweep selector and variant activation. Never enable LINK-001 or another switch in this documentation pass. |
| Proposed FM annotation | Show admitted geometry/direction/participation/proximity beside the existing stage. No automatic gate, new state or threshold. |
| Parameter support | Link threshold FM to its owning decision formula and applicable stage/decision boundary. Keep risk/data constraints fixed and defer eligible search questions to the final GPU phase. |
| Source or execution context | Link clock/basis/quotes, point/lot/contract constraints to input or execution admission. These are not market-state votes. |
| Diagnostic/reporting/legacy/retired | Keep the observation/compatibility link where relevant; never use future PnL, aggregate telemetry or a retired scorer as causal stage evidence. |

## Important semantic boundaries

- FM-058/059/060 and FM-090/091/092 are legacy/E01 constructions. Neither automatically equals the engine sweep of its frozen active range. Link the named event only with matching reference ID, side and publication/availability.
- FM-021/061/094/095 are EMA-band proximity/retest constructions. The engine EXPANSION→RETEST entry uses swept-edge range/ATR geometry. Show the EMA values as context without substituting the founding rule.
- FM-027/096 displacement-body retrace, FM-070 RETEST age and FM-065/093 sweep ages have distinct reference objects/clocks. A common label is not an equal measurement.
- FM-022/023 and FM-030/031 need actual legacy versus price-ATR normalization binding. Do not choose by one global config pointer or an ambiguous vector key.
- FM-069 and FM-083 occur in feature-resolver declarations; a when-block is not necessarily a founding gate. The existing LINK-001 DISPLACEMENT condition is a dwell/variant relationship.
- FM-075..078, FM-130..139 and FM-252..261 can annotate zone proximity only with their named zone/level, side, lifecycle and representation. A distance is not an exact target price or a range-boundary identity.
- FM-296/297 overshoots require their original per-side consumed level events. Do not use a magnitude as a new engine sweep event.
- FM-153/154/247/250/251 and telemetry outcomes are reporting/position information, not pre-entry market-state evidence. Last-trade/day-extreme/real-volume source fields retain their granularity and cannot replace Bid candles, finished parent levels or recorded bar tick activity.

An eventual annotation envelope would identify existing state/episode, FM/origin/revision and parameterization, source/reference, value/unit, validity/reason, and event/available/receipt times. This is a review requirement, not an implemented envelope. Missing event/reference stays unavailable; no zero/one fill, inferred market state or future outcome is inserted.

## Review inventory

| Role | FM count |
| --- | --- |
| ANNOTATION_CANDIDATE_ONLY | 48 |
| DECISION_CONTEXT_ONLY | 5 |
| DECLARED_RESOLVER_LINK_TAG | 1 |
| DECLARED_RESOLVER_REFERENCE | 2 |
| DIAGNOSTIC_ONLY | 4 |
| EXISTING_APPROVAL_FORMULA | 4 |
| EXISTING_CONFIRMATION_FORMULA | 5 |
| EXISTING_ENGINE_SCORE | 5 |
| EXISTING_INVALIDATION_GEOMETRY | 1 |
| EXISTING_TRANSITION_GEOMETRY | 1 |
| LEGACY_NOT_STATE_PREDICATE | 2 |
| PARAMETER_SUPPORT_ONLY | 51 |
| REFERENCE_CONTEXT_CANDIDATE | 15 |
| REPORTING_ONLY | 5 |
| RETIRED_EXCLUDED | 1 |
| RISK_OR_EXECUTION_SUPPORT | 15 |
| SOURCE_ADMISSION_CONTEXT | 23 |
| SOURCE_OR_EXECUTION_CONTEXT | 7 |

[All 195 FM-to-engine links](fm_state_engine_links.csv) includes exact target source links, registered owner locations, resolver declaration candidates, rationale and pending admission for every row. [Source-bound evidence](fm_state_engine_links.json) retains source hashes and the unchanged 84 strategy-connected / 195 strategy-path-review counts. Several rows can annotate more than one stage, so stage totals overlap and must not be summed as distinct FMs.

The historical feature resolver (`features.crt_state_resolver`) and the opt-in shared-constructor resolver (`features.crt_construction_resolver`) remain separately named routes. Do not copy resolver predicates into the engine or assume both resolve the same object. No parent/execution cross-edge, source equality, deployment or trading authority is granted by this link map.
