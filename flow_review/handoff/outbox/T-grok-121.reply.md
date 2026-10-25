reviewer: codex (read-only fallback while Grok balance was exhausted)

Review completed using file reads and searches only. No files were changed; no tests or scripts were run. Example outcomes below follow from static inspection; runtime reproduction is **UNVERIFIED**.

## PACKET A-0201

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/registry/review_ledger.py:189,197 | Exempts name collisions using only the identity pair, ignoring the overlap entry’s `name`. | Exempt only the explicitly declared name collision. | With the existing FM-011/FM-103 overlap for `upper_wick_ratio`, add `new_collision` to both identities’ aliases. The new collision is also exempted. | Med | 100 | Match exceptions by both name and identity set. |
| 2 | src/features/registry/review_ledger.py:240-245 | Requires a different binding for `DISTINCT_IDENTITY`, but allows `ALIAS_OF_EXISTING` to bind to an identity different from `fm_id`. | Enforce the ledger’s declared distinction: an alias names the reviewed identity; a different quantity requires `DISTINCT_IDENTITY`. | A submitted record has `fm_id="FM-002"`, `semantic="ALIAS_OF_EXISTING"`, and `bound_id="FM-001"`; its normalized name exists only in FM-001’s aliases. No binding-status error is produced. | Med | 98 | Require `bound_id == fm_id` for `ALIAS_OF_EXISTING`; retain the opposite check for `DISTINCT_IDENTITY`. |

Need to see: None for these findings. The status meanings and named overlap exceptions were checked in `configs/formulas/fm_review_ledger.yaml`.

High-issue pytest tests: None; no High issues identified.

Disposition: CONFIRMED DEFECT.

## PACKET A-0202

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The source explicitly defines the fingerprint as identifying the sourced key set. Sorting those keys therefore matches that contract. Canonical values come from vectors, required noncanonical values come from the enriched frame, and zero-filling requires the explicit `nan_policy="zero"` option.

Need to see: None for the reviewed behavior. Actual row correspondence between supplied frames and vectors remains **UNVERIFIED** without execution.

High-issue pytest tests: None; no High issues identified.

## PACKET A-0203

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The absolute-distance ratio and zero-risk rejection match the FM-129 formula in `configs/formulas/market_ontology.yaml:2359`. The reviewed contract does not require directional bracket validation.

Need to see: None.

High-issue pytest tests: None; no High issues identified.

## PACKET A-0204

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

`validate_vector` implements its stated list-type and length checks. Key-set and value validation are separate functions in the same source file; their checks are outside this packet’s reviewed function.

Need to see: None for this function’s stated contract. Enforcement of schema identity across actual consumers remains **UNVERIFIED** by this review.

High-issue pytest tests: None; no High issues identified.

## PACKET A-0205

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/semantic_equivalence.py:284-285 | Uses an existing `definition_hash` without checking it against the feature’s current behavior fields. | Make `contract_hash()` reflect every current behavior field, as its docstring promises. | Build a contract, change a feature’s `formula`, retain its existing `definition_hash`, then call `contract_hash()`. The hash remains unchanged. | Med | 99 | Recompute each definition hash during contract hashing, or reject stale cached hashes. |
| 2 | src/features/semantic_equivalence.py:734-768 | Checks vector edges but drops their `vector_order` and slot-level dependency information from the audit output. | Preserve vector feature membership so change-impact reporting can identify affected branches. | The configured `gaussian_artifact.dimension_only` edge includes `body_ratio` in `vector_order`. Its audit row retains only `surface_name="gaussian_feature_schema"` and no feature membership, so `change_impact()` omits that branch for a `body_ratio` change. | Med | 100 | Preserve vector names as `surface_names`, or retain equivalent per-slot dependency data. |

Need to see: None for these findings. Both configured artifact vector edges were checked in `configs/formulas/feature_consumer_branches_v1.json:240` onward. Finding 2 is attributed here to the information loss in `audit()`, rather than repeated under A-0206.

High-issue pytest tests: None; no High issues identified.

Disposition: CONFIRMED DEFECT.

## PACKET A-0206

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/semantic_equivalence.py:664-698 | An empty feature-name sequence skips both validation loops and returns `{"status": "MATCH", "n_features": 0}`. | Fail closed when no named features are supplied, consistent with rejecting unnamed training inputs and the artifact-binding function’s empty-name handling. | `require_training_feature_contract([], contract=contract)` returns `MATCH` without checking a single feature. | Med | 97 | Reject an empty feature-name sequence with `FeatureSemanticIncompatible("UNVERIFIED", ...)` before the loops. |

Need to see: A caller supplying an empty name sequence alongside a nonempty training matrix would establish downstream exposure; that exposure is **UNVERIFIED**. The empty-input return path itself is established by reading the function.

High-issue pytest tests: None; no High issues identified.

Disposition: CONFIRMED DEFECT.

STATUS: DONE
checked: 2026-10-26
