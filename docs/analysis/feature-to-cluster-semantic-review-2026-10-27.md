# Semantic review: feature production through feature_cluster_similarity

Date: 2026-10-27. Review status: **REVIEWED**. Production changes in this review: **none**.

## Tracking verdict

| Requested status | Evidence-based result |
|---|---|
| Reviewed | **YES**, for the source/config snapshot and boundaries below. All 79 canonical slots and all 38 selected model inputs are inventoried. |
| Implemented | **YES**, the operational feature/projection/scoring path exists and the listed earlier corrections are implemented. This does not mean every proposed semantic contract is implemented. |
| Fixed | **VERIFIED FOR THE SCOPED EARLIER FIXES** listed below. Open semantic-definition and training-binding gaps are not marked fixed. |
| Aligned | **PARTIAL**: schema structure, session projection and scoring arithmetic are aligned in the reviewed boundaries. Full producer-to-trained-model semantic alignment is **NOT CERTIFIED**. |
| Entire chain closed | **NO**. The remaining contract, binding and validation items stay open. |

Machine-readable evidence: [fresh source-bound inventory](feature-to-cluster-semantic-review-2026-10-27.json). It contains current hashes, source symbol locations, every slot's static/effective FM identity, grounding payload, formal-field gaps, trained-vector membership and nonzero model-weight usage. Earlier review snapshots are retained as historical evidence, not overwritten.

## Scope and authorities

Reviewed chain: ontology/formula and representation authorities → FeaturePipeline/schema → named/live and historical projections → selected zone input order/artifact → `feature_cluster_similarity` → shared zone/cluster arithmetic. The already-fixed FR-145 downstream eligibility handoff was checked as supporting integration evidence; this review does not extend full semantic certification to fusion, execution or risk.

Current selected configuration: `v2_htfcrt_2026_08`; `normalization_basis=atr_absolute`; `sweep_semantics=e01_lifecycle`. Canonical schema: version `9.0`, 79 slots, order hash `79e6c8f97c5d956e`. Selected zone artifact: `models/zone_registry_v4_2026_07.json`, eight zones, 38 ordered inputs, 24 nonzero-weight dimensions per zone.

The meaning plane owns declarations of meaning; source establishes current emitted behavior. A registry-grounded name is not proof that its runtime implementation or a historical training artifact used an equivalent definition. Model-input requirements remain separate from named rule inputs throughout this review.

## Boundary status matrix

| Boundary | Review | Implementation / correction | Alignment and limit |
|---|---|---|---|
| Corpus clock and instrument calendar into features | Reviewed | Existing corpus UTC normalization and instrument calendar selection; live feeder tags the frame with its symbol | Source-aligned in the inspected production callers. Untagged synthetic frames correctly require an explicit calendar; affected stale tests are disclosed below. |
| Ontology → canonical schema identity | Reviewed | FR-243 duplicate-name guard and immutable descriptor snapshots verified | **STRUCTURE ALIGNED**. Names, order, width and hashes do not certify emitted values or trained feature meaning. |
| Formula owner / executor registration | Reviewed | `features.registry.validate_registry()` returned `[]`; owner/parity tests exercised | **REGISTERED**, with semantic metadata gaps for seven configured FM selections. Do not equate registry consistency with complete formula/availability certification. |
| Feature production and configured identities | Reviewed | Existing source implementations and FR-240/FR-242 corrections verified | **PARTIAL**: configured behavior is explicit, but static semantic bindings and effective-identity metadata are not fully reconciled. |
| Session selection / named rule interface | Reviewed | FR-241 per-call configuration tests pass; named rule inputs retain their own interface | **REVIEWED BOUNDARY ALIGNED**. No vector width or numeric-only rule requirement is introduced. This does not certify every downstream rule. |
| Named session → numeric zone projection | Reviewed | Recognized labels use the canonical session owner in `_extract_vector`; regression and real-pipeline tests pass | **SOURCE-ALIGNED**, including immutable named inputs and existing numeric conversion. Trained semantic identity remains a separate artifact obligation. |
| Current artifact order and parameter-array dimensions | Reviewed | Current order is unique and all eight zones have matching mu/sigma/weights lengths | **LAYOUT ALIGNED FOR THIS ARTIFACT**. This is not a general malformed-artifact or training-meaning certificate. |
| Producer meanings → trained artifact | Reviewed | Binding checker returns **UNVERIFIED** because the artifact has no semantic contract | **OPEN**. Implementation of a complete trained-definition binding is not established. |
| Gaussian similarity and top-three cluster equation | Reviewed | Existing weighted per-feature Gaussian and cluster authorities called; GPU/actual CPU evidence retained | **ARITHMETIC ALIGNED** in tested finite-input paths. Score means similarity, not calibrated win probability or automatic trade approval. |
| Error/fallback/override result interpretation | Reviewed | Existing neutral fallback and force-pass/underpowered policies remain implemented | **PARTIAL / LEGACY**. `valid` is not an independent computation-integrity certificate; the proposed typed status/result contract remains unimplemented. |
| Previously corrected EngineRunner pass-flag handoff | Supporting review | FR-145 preserves the authoritative `passed` flag and maps eligibility into the decision context | **REVIEWED HANDOFF ALIGNED**, including tested failure and override cases. Not a full downstream semantic review. |

## Open semantic findings

### 1. The selected model is not bound to its training feature definitions

The current artifact supplies order, weights and numeric distributions, but no declared semantic contract. Calling the canonical `evaluate_artifact_binding` returns:

> UNVERIFIED — artifact has no semantic contract; n_features and aliases are not compatibility.

Order/dimension correctness and score parity cannot establish that training and serving share normalization, formula parameters, availability, missingness or encoding semantics. A current contract hash must not simply be stamped onto an old artifact without training evidence.

### 2. Seven stable vector names select different configured FM identities

Source/config selections were rechecked against the current ontology:

| Vector name | Static FM | Configured effective FM | Nonzero weight in selected zones |
|---|---|---|---|
| double_sweep | FM-060 | FM-092 | All eight |
| ema_spread | FM-022 | FM-030 | None |
| momentum_score | FM-023 | FM-031 | None |
| sweep_detected | FM-059 | FM-091 | All eight |
| liquidity_sweep | FM-058 | FM-090 | All eight |
| retest_depth | FM-021 | FM-095 | All eight |
| candles_since_sweep | FM-065 | FM-093 | All eight |

The replacement ontology entries still carry `active=false`, although current configuration selects the registered source branches. Five of these identity switches affect nonzero-weight inputs in the selected zone model. The other two remain required projection inputs despite zero scoring weight. This is an unresolved identity/metadata/training-binding gap; it does not by itself prove the current implementation formula is wrong.

### 3. Meaning-plane coverage is incomplete

| Surface | Concept representations | Raw observations | Explicitly unmapped |
|---|---:|---:|---:|
| All canonical slots | 34 | 5 | 40 |
| Selected model's 38 inputs | 10 | 5 | 23 |
| Inputs with nonzero model weight | 9 | 0 | 15 |

Raw OHLCV observations are deliberately separate from concept mappings. UNKNOWN results are reported verbatim and not assigned invented meanings. For example, `feature_pipeline:session` is **GROUNDED**, while `feature_pipeline:ema_spread` is **UNKNOWN**, explicitly unmapped in the current shard. A mapped representation is declaration evidence; derived AST consumer lists remain heuristic.

### 4. Formal contract comparison is incomplete

The current contract builder reports at least one required comparison field missing for **all 79 slots**, including all 38 selected model inputs. Its required fields cover formula, inputs, lookback, warmup, timing, units, normalization, encoding, missing values, edge cases and causal availability.

This is not proof of 79 runtime bugs. The checker also reads only particular field spellings: for example, `_behavior` reads normalization/normalization_policy and timing/value_timestamp, while ontology records may describe behavior using normalization_basis or temporal_semantics. Definitions and the adapter require reconciliation before issuing a complete certificate.

Re-running the declared-overlay audit returns **0 MATCH, 5 DRIFT, 3 UNMAPPED, 17 UNVERIFIED**, and `architecture_semantically_consistent=false`. That generator compares declared overlay records; it does not constitute fresh implementation or consumer equivalence proof. Those counts are retained with this qualification.

### 5. Legacy result flags do not distinguish fallback from successful computation

A direct review probe supplied valid complete features to `score_zone_cluster` and made the model check raise. The existing helper returned a neutral score `0.5`; at the configured `0.25` threshold, its public result was `passed=true`, `valid=true`, with no top scores or best zone ID.

This is the current documented neutral fallback policy, not a newly introduced change. It demonstrates why `valid` cannot be interpreted as “model computation succeeded.” Force-pass and underpowered behavior similarly need explicit provenance if the proposed richer result schema is implemented. The current reviewed fix preserves eligibility; it does not implement that future schema or alter these policies.

## Verified earlier corrections

| Correction | Status in this review |
|---|---|
| FR-240 sweep-age count width | Implemented; regression cases pass. |
| FR-241 explicit per-call session configuration | Implemented; regression cases pass. |
| FR-242 injected monitor threshold and warning value | Implemented; regression cases pass. |
| FR-243 duplicate names / immutable model descriptors | Implemented; regression cases pass. |
| Named-session encoding at the zone model-input boundary | Implemented; projection and real synthetic integration cases pass. |
| FR-145 zone eligibility handoff | Implemented; existing integration cases pass. Supporting evidence beyond the requested scoring endpoint. |

These closures remain scoped. They do not close open meaning mappings or certify an artifact's training definitions.

## Validation performed on this snapshot

Two targeted groups: **208 passed, 11 failed** before any review documentation changes. No source, test expectations or meaning declarations were edited to force a pass.

| Existing failure group | Count | Current evidence / consequence |
|---|---:|---|
| Stale 48-feature assertions | 2 | `test_feature_spec_schema` and `test_zone_gate_alignment` expect 48 while current canonical coverage is 79/79. |
| Stale drafted-contract assertion | 1 | `test_feature_contract_v1` expects DRAFTED_FC0_NOT_IMPLEMENTED; FC1-A's current change contract says IMPLEMENTED. |
| Meaning-registry CRT entry domain | 1 | Two CRT trade-field records reject configured approval_bar_close against resting_order. Outside this review's endpoint, but prevents a global meaning-registry green claim. |
| E01 sweep test fixtures omit calendar/instrument | 7 | FeaturePipeline refuses their untagged synthetic frames before the intended batch/live assertions run. These assertions are **not** counted as validated parity. The inspected live feeder explicitly tags its frame with the instrument. |

Passing coverage includes the scoped fix regressions, zone session/runner integration, formula registry, causal swing tests, v7 semantic fixes and model-order/bypass tests. `validate_registry()` returns `[]`. `semantics.registry.validate_all()` still returns the two CRT field-domain errors above.

Arithmetic evidence is source-bound separately in the [historical GPU report](xauusd-history-kaggle-gpu-2026-10-27.md): 377,576 actual CPU/GPU score comparisons with zero threshold disagreements. The standalone zone threshold passed all historical rows. This is a calibration/discrimination question, not evidence that the arithmetic or the entire semantic chain is aligned.

## What must close before marking full alignment

1. Reconcile the seven configured FM identities and metadata without conflating them with legacy meanings or changing vector layout merely to make names match.
2. Agree and register the selected inputs' missing meaning contracts; retain raw-observation distinctions and named rule interfaces. Do not invent the 23 unmapped meanings during a review.
3. Complete the formal behavior fields and reconcile the checker's accepted field names with the actual ontology schema.
4. Bind the artifact to evidenced training definitions, parameters, normalization, availability and encoding. If evidence is unavailable, a reconstruction/retraining decision is separate work.
5. Update stale assertions and explicit synthetic calendars under an authorized correction, then rerun the intended source/consumer parity checks. Resolve or explicitly exclude unrelated global registry failures from any scoped certificate.
6. Implement and validate explicit computation/fallback/override status if that proposed result contract is required. Do not reinterpret the current `valid` field silently.

Economic validation and the all-pass threshold question remain a separate lane. No threshold was changed, no model retrained, and no production or complete semantic approval is granted by this review.
