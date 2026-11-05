# STORY-85.5 / L-E — whole-codebase census audit

Status: **AUDITED WITH OPEN PROOF OBLIGATIONS**. This is a coverage audit,
not a declaration that every formula is semantically closed or production-admitted.
No runtime, configuration, ontology, canonical census or threshold pin is changed.

## Scope and source conflict

Snapshot: 5584f228f26f. Handoff counts 1,117 / 316 are stale for this BASE.
The committed census has **1014 occurrences** and 264 derivation records.
It is the coverage basis. Fresh additions are separate records, not silently incorporated.

geometry_census.py has no check CLI; main() writes canonical files.
This audit calls build_census() read-only and runs the existing freshness test.
Fresh scan: **1100 occurrences**, 95 added IDs / 9 dropped IDs.
Derivation-site freshness: **51 added / 3 removed**.
Occurrence-ID counts include reads and transports; the floor compares derivation sites.

## Committed-census verdict counts

| Verdict | Occurrences |
|---|---:|
| BOUND | 7 |
| NEEDS_ID | 0 |
| DISTINCT | 13 |
| UNVERIFIED | 994 |

## Counts per package

| Package | BOUND | NEEDS_ID | DISTINCT | UNVERIFIED |
|---|---:|---:|---:|---:|
| H-SECONDLOW-002_Complete_Package | 0 | 0 | 0 | 5 |
| msip_1_verification_package | 0 | 0 | 1 | 135 |
| mt5_analytics | 0 | 0 | 0 | 7 |
| reports | 0 | 0 | 0 | 1 |
| scripts | 0 | 0 | 2 | 290 |
| src/analytics | 0 | 0 | 0 | 3 |
| src/bitnet | 0 | 0 | 0 | 3 |
| src/charts | 0 | 0 | 0 | 1 |
| src/config_layer | 1 | 0 | 6 | 59 |
| src/core | 0 | 0 | 0 | 7 |
| src/engines | 0 | 0 | 0 | 13 |
| src/features | 6 | 0 | 1 | 104 |
| src/governance | 0 | 0 | 0 | 6 |
| src/msip | 0 | 0 | 0 | 3 |
| src/replay | 0 | 0 | 0 | 1 |
| src/research | 0 | 0 | 1 | 40 |
| src/runtime | 0 | 0 | 1 | 19 |
| src/strategies | 0 | 0 | 0 | 22 |
| src/uat | 0 | 0 | 0 | 3 |
| src/utils | 0 | 0 | 0 | 2 |
| tests | 0 | 0 | 0 | 236 |
| tools | 0 | 0 | 1 | 34 |

## Evidence and limits

Current geometry rows contain the inspected excerpt, file:line, committed citation,
role and prior adjudication. AST occurrence IDs resolve moved lines. Dropped occurrences
retain historical-only citations; manually admitted executors resolve to their function.
Prior CANONICAL_EQUIVALENT/SAME_MATH labels are hypotheses, not new dual proofs.
Reads/transports remain UNVERIFIED until producer lineage, caller behavior and parity
are proved; they do not automatically need new formula IDs.
Source snapshots and scan inventory are pinned in the JSONL metadata.

BOUND includes the retained L-B scope plus six direct canonical scalar outputs with
eleven-field source receipts and independent Decimal comparisons. The proof domain is
finite valid same-bar OHLC: no caller-state, callable-transport or NaN equivalence is claimed.
New synthetic comparisons use ten fixed candles; real comparisons use the same 4,013-row slice.
Absolute tolerance is predeclared at 1e-12, relative tolerance zero. Source and declaration
fingerprints and per-formula measurements are in metadata.canonical_geometry_proofs.
FM-013 stays DISTINCT: the scalar guards total_wick <= 1e-8, but the registry divides for
every positive denominator. The recorded tiny-wick counterexample returns zero versus over 1e8.
No runtime behavior is repaired by this audit.
The remaining L-B proofs are reused with their original scope and fingerprints.
Its fifteen decision-chain verdicts are reused separately with scope intact: EQUAL
becomes BOUND. Tolerance was fixed by L-B at 1e-12 with zero Boolean disagreements,
six synthetic candles and 4,013 XAUUSD rows, start 8624, end exclusive 2024-12-01.
Only formula parity is measured; no trading outcome is claimed. BTCUSD remains DEFERRED.

DISTINCT cites differing behavior fields from source: floored geometry, total-wick
denominators, pixel layout or random index sampling. NEEDS_ID proposes a complete
output absent from the pinned ontology; no FM/SP/SEM/op identity is minted.

## NEEDS_ID grouped by proposed meaning


Historical L-B full-rule NEEDS_ID list: expansion, confirmation, intent, stop, targets,
broker-lot size. L-A has registered these outputs; see decision_chain_registry.md. Its
reset/trail/RR/P&L distinctions and cost UNVERIFIED remain intact. Six former L-E
NEEDS_ID occurrences now name registered candidates and remain UNVERIFIED for equality.

## Thresholds outside the decision chain

Scanned **705 tracked src Python files**, excluding the unchanged
12-module decision-chain list; found **10698 literal contexts**.
Scan syntax/encoding errors: **0**; full inventory is in metadata.
Uses threshold_catalog.scan_file/_row_from_hit locally. Module list and pin are unchanged.
Config joins use active config, unit registry and local-key heuristics; full reachability
is not run. Config verdicts and units retain their heuristic status.
The scanner's structural/tunable flags are hypotheses outside its original scope.
Indices, conversions and sentinels are not automatically trading thresholds. All these
rows remain UNVERIFIED for enclosing-rule equality. No search range or authority is added.

## Fresh additions

The fresh scan includes this test harness. Its Decimal reference intermediates are
DISTINCT in encoding from Python-float producers; its name/id tuples and mutation-test
receipt reads are metadata rather than candle outputs. These audit-only occurrences
are listed with source evidence, not suppressed from the scan. Other fresh additions
retain their explicit proof obligations.

| Occurrence | Source | Role |
|---|---|---|
| GEO-O-0245199147fb | tests/test_decision_chain_registration_audit.py:128 | consumer_read |
| GEO-O-0382e7746127 | tests/test_census_closure_85_5.py:519 | transport |
| GEO-O-06a30c788e02 | tests/test_decision_chain_registration_audit.py:137 | consumer_read |
| GEO-O-0e470381ee79 | tools/feature_audit/candle_images_data.py:42 | derivation |
| GEO-O-116322cc4f77 | tools/feature_audit/rejection_data.py:33 | derivation |
| GEO-O-16fd6b263e9f | tests/test_census_closure_85_5.py:722 | consumer_read |
| GEO-O-185127d2329f | tests/test_feature_semantic_equivalence.py:198 | transport |
| GEO-O-1c13c4bfd8d4 | tests/test_feature_semantic_equivalence.py:138 | consumer_read |
| GEO-O-1d0072c3c68a | tests/test_census_closure_85_5.py:605 | test_oracle |
| GEO-O-1ef217f34eab | userinvestigation/h4_c1c2c3_1h_confirm_frozen.py:74 | derivation |
| GEO-O-23f98c873f67 | tools/feature_audit/candle_images_data.py:31 | derivation |
| GEO-O-265b563250ed | tests/test_census_closure_85_5.py:710 | consumer_read |
| GEO-O-296fed31d6c3 | tests/test_feature_semantic_equivalence.py:67 | consumer_read |
| GEO-O-2ac23b3469b3 | tests/test_census_closure_85_5.py:605 | test_oracle |
| GEO-O-2af16599838d | src/features/smc/rejection.py:43 | consumer_read |
| GEO-O-328e63964996 | tests/test_feature_semantic_equivalence.py:91 | consumer_read |
| GEO-O-329b3d65f661 | tests/test_crt_state_resolver_b1h_polish.py:33 | transport |
| GEO-O-38e3cfcbf106 | tests/test_feature_semantic_equivalence.py:149 | consumer_read |
| GEO-O-3be200bccae4 | tools/h4_long_holdout/render.py:29 | derivation |
| GEO-O-4103a9922cf4 | tools/feature_audit/candle_images_data.py:31 | derivation |
| GEO-O-465e74259183 | tools/feature_audit/ohlcv_data.py:97 | derivation |
| GEO-O-4894eb5c7f7d | tests/test_census_closure_85_5.py:717 | consumer_read |
| GEO-O-49263766298b | tests/test_census_closure_85_5.py:519 | transport |
| GEO-O-497f3f1384ae | tests/test_feature_semantic_equivalence.py:141 | consumer_read |
| GEO-O-49cb49277294 | tools/feature_audit/candle_images_data.py:50 | derivation |
| GEO-O-4be94a9fc1c1 | tests/test_census_closure_85_5.py:605 | test_oracle |
| GEO-O-4de1227e4ade | userinvestigation/h4_c1c2c3_near_level_frozen.py:68 | derivation |
| GEO-O-50ab1e935437 | tests/test_census_closure_85_5.py:605 | test_oracle |
| GEO-O-51d86a62ef23 | tests/test_decision_chain_registration_audit.py:126 | consumer_read |
| GEO-O-5308685f469c | tests/test_census_closure_85_5.py:605 | test_oracle |
| GEO-O-56256d81973b | src/config_layer/crt_constructor.py:374 | consumer_read |
| GEO-O-58f3554f4acc | tests/test_census_closure_85_5.py:519 | transport |
| GEO-O-590e5b291efc | scripts/research/xau_1009_pattern_info_test.py:60 | derivation |
| GEO-O-5f1b7c712a77 | tools/h4_long_holdout/render.py:33 | derivation |
| GEO-O-61de90eb8f8e | src/config_layer/crt_constructor.py:375 | consumer_read |
| GEO-O-6704f999ceab | tools/h4_long_holdout/replica.py:37 | derivation |
| GEO-O-67d45b8ce2ba | tools/feature_audit/candle_images_data.py:47 | derivation |
| GEO-O-691937e3325c | tools/feature_audit/divergence_data.py:206 | derivation |
| GEO-O-6ad66d88c131 | tests/test_decision_chain_registration_audit.py:125 | consumer_read |
| GEO-O-6c631fffeed4 | tools/h4_long_holdout/build_data.py:77 | consumer_read |
| GEO-O-6d6549ce7f85 | tests/test_decision_chain_registration_audit.py:142 | test_oracle |
| GEO-O-6d843d87d70e | src/features/candle_patterns.py:233 | consumer_read |
| GEO-O-6eb919e93bf7 | tests/test_feature_semantic_equivalence.py:80 | consumer_read |
| GEO-O-6ef3c78bd742 | tests/test_census_closure_85_5.py:519 | transport |
| GEO-O-751cb5d2eece | tools/h4_long_holdout/render.py:31 | derivation |
| GEO-O-753d8062b3cd | tools/h4_long_holdout/replica.py:65 | derivation |
| GEO-O-77987750a3a4 | src/features/candle_patterns.py:232 | consumer_read |
| GEO-O-7bd821369f18 | tools/h4_long_holdout/replica.py:49 | derivation |
| GEO-O-7d6687d8237a | tools/feature_audit/ohlcv_data.py:98 | derivation |
| GEO-O-7d8b0d5343d1 | src/config_layer/crt_constructor.py:370 | transport |
| GEO-O-7f6497d77dc4 | tests/test_feature_semantic_equivalence.py:157 | consumer_read |
| GEO-O-8095336ee412 | tools/feature_audit/divergence_data.py:206 | derivation |
| GEO-O-8109baa7bbb9 | tools/h4_long_holdout/render.py:35 | derivation |
| GEO-O-82cd392b4d13 | src/config_layer/crt_transition_ops.py:100 | consumer_read |
| GEO-O-8351aa1a3355 | tools/h4_long_holdout/build_data.py:55 | derivation |
| GEO-O-8409fce876bc | src/config_layer/crt_transition_ops.py:98 | consumer_read |
| GEO-O-86a6a58302dd | tools/feature_audit/candle_images_data.py:45 | derivation |
| GEO-O-86efd892c235 | tests/test_decision_chain_registration_audit.py:127 | consumer_read |
| GEO-O-891996432b7f | tools/feature_audit/candle_images_data.py:33 | derivation |
| GEO-O-89ccfc32bf0a | scripts/research/xau_1009_pattern_info_test.py:61 | derivation |
| GEO-O-8a052882951f | tools/feature_audit/candle_images_data.py:46 | derivation |
| GEO-O-92fa599fb7bf | tests/test_crt_state_resolver_b1h_polish.py:33 | transport |
| GEO-O-9683536a7ce5 | tests/test_decision_chain_registration_audit.py:126 | consumer_read |
| GEO-O-971b3df94527 | tools/feature_audit/candle_images_data.py:29 | derivation |
| GEO-O-998c8b986b67 | tools/feature_audit/candle_images_data.py:44 | derivation |
| GEO-O-9b0ebf1283b9 | tools/feature_audit/candle_images_data.py:29 | derivation |
| GEO-O-9fd476cd70a7 | tests/test_feature_semantic_equivalence.py:162 | consumer_read |
| GEO-O-a09b23d47bb0 | tests/test_feature_semantic_equivalence.py:234 | consumer_read |
| GEO-O-a1d765c050e5 | tools/feature_audit/candle_images_data.py:29 | derivation |
| GEO-O-a8a5176199ab | tests/test_feature_semantic_equivalence.py:148 | consumer_read |
| GEO-O-ac6a203622b8 | src/features/smc/rejection.py:50 | consumer_read |
| GEO-O-b0e6e6c444b2 | tools/h4_long_holdout/range_study.py:21 | derivation |
| GEO-O-b86469d6c98b | tools/feature_audit/candle_images_data.py:29 | derivation |
| GEO-O-ba7a8cbcc33b | tests/test_feature_semantic_equivalence.py:176 | consumer_read |
| GEO-O-be6547cf3b25 | tools/feature_audit/candle_images_data.py:48 | derivation |
| GEO-O-c48b7503a84f | tools/h4_long_holdout/replica.py:65 | derivation |
| GEO-O-c5ff7200c578 | src/config_layer/crt_transition_ops.py:77 | consumer_read |
| GEO-O-c7890f8e10e6 | src/features/candle_patterns.py:234 | consumer_read |
| GEO-O-c830f84cfde6 | tools/feature_audit/candle_images_data.py:31 | derivation |
| GEO-O-c8bcfd175fcb | tools/feature_audit/candle_images_data.py:42 | derivation |
| GEO-O-c91fd0d7aba5 | tools/feature_audit/render_divergence.py:195 | derivation |
| GEO-O-cc333ddf8cb7 | tests/test_decision_chain_registration_audit.py:144 | consumer_read |
| GEO-O-cf7d1152eadd | tests/test_census_closure_85_5.py:605 | test_oracle |
| GEO-O-d82ac33eae9c | tests/test_census_closure_85_5.py:519 | transport |
| GEO-O-d87ca492162b | tools/feature_audit/rejection_data.py:33 | derivation |
| GEO-O-dccc67770cdc | tools/feature_audit/disp_data.py:34 | derivation |
| GEO-O-e0dd020ba3d8 | src/config_layer/crt_constructor.py:402 | consumer_read |
| GEO-O-e24b8ca2040f | src/config_layer/crt_constructor.py:374 | derivation |
| GEO-O-e50ba5cc769f | tools/feature_audit/render_divergence.py:43 | derivation |
| GEO-O-e5781f8e8c98 | tools/feature_audit/candle_images_data.py:30 | derivation |
| GEO-O-ecabea4b020e | tools/h4_long_holdout/replica.py:63 | derivation |
| GEO-O-ed9b5c61665d | scripts/research/xau_1009_pattern_info_test.py:62 | derivation |
| GEO-O-f8275d04bda5 | tools/feature_audit/ohlcv_data.py:98 | derivation |
| GEO-O-f9e026e93a9b | tests/test_census_closure_85_5.py:519 | transport |
| GEO-O-fe0111f96dc9 | tools/h4_long_holdout/build_data.py:59 | derivation |

## Dropped occurrences

| Occurrence | Historical source |
|---|---|
| GEO-O-0b15c210a1e9 | docs/governance/geometry_census.jsonl:455 |
| GEO-O-d6f8d7c230f2 | docs/governance/geometry_census.jsonl:480 |
| GEO-O-3c3cf02ab9fb | docs/governance/geometry_census.jsonl:481 |
| GEO-O-7a90754ac876 | docs/governance/geometry_census.jsonl:482 |
| GEO-O-c0e22390f349 | docs/governance/geometry_census.jsonl:483 |
| GEO-O-bfb1e527e118 | docs/governance/geometry_census.jsonl:484 |
| GEO-O-9930c9714d0a | docs/governance/geometry_census.jsonl:485 |
| GEO-O-b31827dc6e54 | docs/governance/geometry_census.jsonl:826 |
| GEO-O-f261a543683f | docs/governance/geometry_census.jsonl:827 |

## Validation / handoff

Baseline: impact APPROVED; freshness FAILED (45 added / 3 removed derivation sites);
documentation checks 17 passed. Final execution is recorded in the completion manifest.
Canonical freshness remains an integration obligation outside L-E ownership.

CURRENT_TASK: STORY-85.5 / L-E, executed by Codex after DeepSeek exhausted tokens.
FILES_CHANGED: two census_closure_85_5 reports, their test and two construction manifests.
DECLARATIONS / NEEDS_ID: proposals above. PARITY: L-B scoped proofs reused after
source-hash verification; no engine replay. UNVERIFIED: explicit row-level missing_evidence.
BLOCKED: canonical census/adjudication repair is outside L-E ownership.
NEXT: continue occurrence proofs; integration refreshes canonical census/adjudication. 85.8 remains held.

---
📝 SESSION LOG ENTRY
Date: 2026-10-18
Topic: STORY-85.5 census audit
Decision/Output: Six canonical scalar proof receipts and an FM-013 edge-case distinction; audit projections refreshed.
Belief Update / ROI / Goal: Goal: explicit coverage. Belief: old adjudication is not dual proof. Knowledge ROI: visible proof debt. Action: retain UNVERIFIED.
Open Questions: Canonical freshness and remaining identity proofs.
Next Step: Continue occurrence proofs and separately refresh canonical census; 85.8 remains held.
---

Lane-specific OWNED-path rules prohibit editing assistant_project.md; this entry
is embedded in the owned report, following the existing L-B audit pattern.
