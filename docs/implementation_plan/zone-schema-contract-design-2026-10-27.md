# Zone model schema and integration design

Date: 2026-10-27. Status: DESIGN WITH SCOPED HANDOFF IMPLEMENTED; remaining schema phases are proposed.

## EngineRunner integration delivered — 2026-10-27

User-authorized implementation of the handoff slice now preserves the existing scorer's
authoritative `passed` flag in EngineRunner's engine result and supplies it directly as
DecisionEngine's legacy zone eligibility. The earlier absent-field lookup (FR-145) is
corrected. Scoring, thresholds, session projection and override policies are unchanged.

The [integration regression](../../tests/test_zone_runner_integration.py) runs deterministic
500-row synthetic OHLCV through FeaturePipeline, the live-hook feature conversion,
FeatureStore, a temporary registry's real BitNetZoneGate loader and scorer,
EngineRunner.run and the real DecisionEngine. Two trained feature orders pass;
below-threshold results in hard and soft score modes reject; an unknown session rejects;
force-pass and underpowered-registry behavior are retained. Zone output survives a JSON
round trip with its eligibility flag. Other engine/regime evidence and non-decision
logging/controllers are controlled. EngineRunner's production constructor/model resolver,
broker execution and risk approval are not exercised by this fixture.

Before the correction all seven new cases failed on the absent result flag; after it,
the integration and existing scoped zone/runner suite passed all 58 cases.

This deliberately does not reinterpret legacy `valid=passed` as computation integrity.
The new typed status/result contract, observation/binding identities, richer artifact
validation and semantic certification below remain future phases. No production model
selection or artifact is changed. The historical isolated illustration below is retained
with its original evidence limits.

## Purpose and business behavior

Make the zone model answer one question reliably: **does the current feature pattern resemble the stored model patterns sufficiently to pass the configured zone check?** The score describes similarity. It is not a win probability, a price support/resistance level, or an approval to place an order.

This design extends the schema and consumers already in this repository. It preserves the user's boundary: **named rule inputs and model-vector requirements are separate contracts.** Gaussian and zone models must each use their own declared trained inputs; neither determines what all named consumers must receive.

## Verified current foundation

| Contract or consumer | Existing authority | Design implication |
|---|---|---|
| Canonical feature names and layout | `src/features/feature_schema.py`, `SchemaObject` | Reuse its names, uniqueness and layout identity; do not create a competing global feature list. |
| Feature calculations and meanings | `src/features/feature_pipeline.py`, formula ontology/registry, Semantic OS representation registry | Reference existing definitions; do not recalculate features in adapters. Structural compatibility does not certify semantic equivalence. |
| Session encoding | `src/features/session_classifier.py` and `_extract_vector` in `src/engines/feature_cluster_similarity.py` | Preserve named sessions for rules; encode only the requested model session slot. |
| Trained zone input order | Loaded registry `feature_order`, validated by `BitNetZoneGate` in `src/engines/live_engine.py` | Project by trained order, never dictionary order or a newly assumed canonical dimension. |
| Artifact format validation/migration | `src/utils/zone_schema_migrator.py` | Extend this authority for structural validation rather than adding a parallel parser. |
| Zone similarity and cluster aggregation | `src/bitnet/zone_cosine_searcher.py`, `src/engines/zone_cluster_score.py`, `src/engines/feature_cluster_similarity.py` | Call the existing math. Per-zone standalone `allowed` is not the live cluster pass decision. |
| Runtime handoff | `src/core/engine_runner.py` | At design time the wrapper nested `passed` under `meta` while decision-context construction read it at the top level (FR-145). The scoped implementation above now preserves it explicitly. |
| Decision owner | `src/core/decision_engine.py` | A successful zone check is one input to the decision. Fusion, probability and weak-component checks still apply. |

The current scorer uses `valid=passed` on its normal path. Some existing registry/scoring error paths return neutral scores or pass through. Therefore new status fields cannot be truthfully populated by relabeling that boolean alone. Preserve and expose those outcomes explicitly before considering any policy change.

The companion [semantic review](../governance/feature_semantic_equivalence_audit.md) records unresolved feature meaning and declaration gaps. This plan does not resolve them by assigning invented concepts. Whole-schema semantic consistency remains uncertified.

## Required contracts

### 1. Named feature record

Keep the current feature dictionary compatible. Add a contract description around it, rather than forcing every consumer onto a numeric vector.

| Field group | Required design |
|---|---|
| Identity/context | Instrument, timeframe, bar timestamp and availability timestamp, carried as explicit context alongside values. Distinguish bar open, bar close and availability. |
| Values | Existing canonical and consumer-approved named values. A session label such as `london` is valid for the named rule interface. |
| Meaning reference | Producer/key, formula or representation identity where established; explicit UNKNOWN where unmapped. Include identity-bearing parameters and normalization/timing references. |
| Missing data | Describe absence per field; do not silently substitute zero, an empty string or a different feature. Warmup and unavailable values must be distinguishable from genuine zero. |
| Consumer requirements | Each rule declares its required names and types. It does not inherit the zone model's dimension or numeric-only restrictions. |

Availability and provenance are proposed context fields, not claims that all current feature values already provide this metadata. Initially describe existing producers accurately; enforce new requirements only through an explicit migration.

### 2. Model input binding and projected vector

Use one immutable binding per loaded model artifact:

| Field | Requirement |
|---|---|
| `model_id`, artifact identity/hash | Resolve through existing model-selection authorities. |
| `feature_order` | Ordered, unique names required by that artifact. |
| `dimension` | Equals `len(feature_order)` and every model parameter vector length. |
| Feature definition references | Bind each input to the effective formula, parameters, units, normalization and timing used in training. Unknown bindings are disclosed, not certified. |
| Encoder references | Explicit transformations owned by canonical implementations, including the trained session ordinal mapping. |
| Layout and semantic fingerprints | Keep layout identity distinct from semantic-definition identity; a name-list hash alone is insufficient. |

The projection returns numeric values in exactly that order, with binding identity and source observation identity alongside the vector. It does not mutate the feature record. No blanket encoding of arbitrary strings is permitted. Preserve the scoped session fix's numeric compatibility; any tighter numeric-domain policy is a separately tested behavior change.

Projection validation must specify missing, nonnumeric and nonfinite handling explicitly. Strict nonfinite rejection is proposed for the new validated contract; do not silently claim current callers already enforce it uniformly.

### 3. Zone artifact

Retain the existing registry representation and migration authority. Validate unique zone IDs; ordered model inputs; equal lengths of `mu`, `sigma` and `weights`; finite values; positive sigma; nonnegative weights with positive total; finite bounded thresholds; and consistent training sample metadata. These are proposed validation obligations, not a statement that the current validator enforces all of them.

Distinguish `weights` (per-feature scoring weights) from legacy `weight` (sample-count evidence used by the underpowered guard). Do not rename one into the other.

Add training semantic bindings through a versioned metadata extension or companion manifest. Use existing model registry/resolver and promotion authorities. Legacy artifacts without sufficient metadata remain explicitly legacy/unverified; do not fabricate their training semantics or activate a replacement model automatically.

### 4. Zone result and decision adapter

Introduce a small immutable result type owned alongside the zone scorer, with one compatibility adapter in EngineRunner. Proposed result fields:

| Field | Meaning |
|---|---|
| `status` | `scored`, `invalid_input`, `model_error`, `bypassed`, or `fallback`. These must come from the actual path taken. |
| `computed_valid` | Input and model computation succeeded. This is independent of threshold pass/fail. |
| `score` | Finite similarity in `[0,1]`, or absent when not computed; fallback scores must be marked as fallback. |
| `passed` | Actual configured cluster comparison for a computed score; absent when not evaluated. |
| `reason` | Explicit rejection, fallback or bypass reason. |
| `model_id`, binding identity, observation identity | Connect the result to its model and input. |
| `top_scores`, best zone ID, threshold used | Explain the scoring result; retain existing audit details. |
| `override` / policy outcome | Expose any authorized force-pass, soft mode, underpowered or dead-engine treatment separately from the computed result. |

For **normal hard mode with a computed result**, the adapter supplies the existing DecisionEngine interface as:

```python
zone_gate_ctx = {
    "valid": result.computed_valid and result.passed,
    "score": result.score,
}
```

Here DecisionEngine's legacy `valid` means eligible to pass its zone check, not merely successful computation. Keep that compatibility meaning documented. Serialize the result once; do not reconstruct eligibility from differently nested dictionaries or infer it from direction.

Fallback and bypass cases require a separate explicit mapping of existing policy. No new result type may accidentally turn a model exception into an ordinary successful score, or silently remove an existing approved bypass. Changing those policies requires a distinct behavior decision and regression evidence.

## Synthetic happy flow

Assume an available observation, valid model bindings, normal hard mode, sufficient training samples, no bypass, and passing evidence from the other engines. The three-input fixture below is a small teaching/test model, not the production artifact or a declaration of production feature semantics.

```json
{
  "named_values": {"close": 100.0, "body_ratio": 0.8, "session": "london"},
  "feature_order": ["close", "body_ratio", "session"],
  "projected_vector": [100.0, 0.8, 1.0],
  "zones": [
    {"id": "synthetic-a", "mu": [100.0, 0.8, 1.0], "sigma": [2.0, 0.1, 1.0], "weights": [1.0, 1.0, 1.0], "threshold": 0.25, "weight": 100},
    {"id": "synthetic-b", "mu": [100.0, 0.75, 1.0], "sigma": [2.0, 0.1, 1.0], "weights": [1.0, 1.0, 1.0], "threshold": 0.25, "weight": 100},
    {"id": "synthetic-c", "mu": [100.0, 0.85, 1.0], "sigma": [2.0, 0.1, 1.0], "weights": [1.0, 1.0, 1.0], "threshold": 0.25, "weight": 100}
  ],
  "cluster_policy": {"top_k": 3, "cluster_min_n": 2, "spread_max": 0.15, "threshold": 0.25}
}
```

The following isolated stages were executed on 2026-10-27 using the workspace code and the repository venv. No market file was loaded; the fixture consists of one observation and three constructed zones.

1. Actual `_extract_vector` produces `[100.0, 0.8, 1.0]`; original session remains `london`.
2. Actual `compute_gaussian_score` produces `1.0`, `0.9608323008615317`, `0.9608323008615319`.
3. Actual `compute_weighted_cluster_score` returns `0.9742382541374037`; this exceeds the synthetic `0.25` cluster threshold.
4. The **proposed** eligible-result mapping supplies `valid=True` to the real DecisionEngine. Separately assumed fusion score `0.9`, probability `0.9`, weak component `0.1` and dead-engine flag `False` are provided. Similarity is never reused as win probability.
5. With the decision section from selected `v2_htfcrt_2026_08`, a fresh DecisionEngine returns `execute`, `all_conditions_met`, threshold `0.55`.

This demonstrates isolated stage compatibility using a proposed handoff. It does **not** exercise the current EngineRunner wrapper end to end, load a complete artifact through its resolver, validate the full pipeline, or prove execution/risk approval, fills or profitability.

```mermaid
flowchart LR
    A[Named feature record] --> B[Named rule consumers]
    A --> C[Model binding and projection]
    C --> D[Zone similarity and cluster check]
    D --> E[Explicit zone result]
    E --> F[EngineRunner adapter]
    F --> G[DecisionEngine]
    G --> H[Execution planning and risk checks]
```

## Implementation sequence

| Phase | Work and existing integration points | Acceptance evidence |
|---|---|---|
| 1. Freeze contracts | Document named types, required model names, session encoding and availability. Reconcile selected inputs against formula/representation authorities. Record unresolved training semantics. | Consumer table separates rules, Gaussian and zone inputs; no unresolved meaning is labeled certified. |
| 2. Add binding validation | Extend the existing schema/migrator/model loader authorities with immutable bindings and structural checks. Keep legacy handling explicit. | Load real supported artifacts; reject duplicate names, dimension mismatch and malformed parameter arrays. Existing numeric vectors retain parity. |
| 3. Repair handoff | Add explicit zone result and one EngineRunner adapter. Resolve FR-145 without changing similarity math, thresholds or model selection. | Passing computed result reaches the decision check; a below-threshold computed result remains ineligible. No flag is lost during serialization. |
| 4. Expose exceptional paths | Capture actual errors, neutral fallback, force-pass and bypass status where they occur. Preserve approved policy through explicit adapter branches. | Tests cover each existing path and prove it cannot be mistaken for an ordinary computed pass. Any proposed policy change is reviewed separately. |
| 5. Integration and governance | Add the synthetic scenarios below, audit bindings, and update affected runtime documentation. Classify actual implementation changes and run construction validation. | Scoped tests pass; baseline failures and remaining unknowns are disclosed. Model activation, retraining and economics require separate evidence. |

Implementation should use `MODEL_INPUT_CHANGE` and `RUNTIME_DECISION_PATH_CHANGE` obligations as applicable; artifact/config changes must be classified separately if introduced. This plan itself is `DOCUMENTATION_ONLY`.

## Required integration tests

- Full controlled happy flow: synthetic OHLCV with warmup through real FeaturePipeline, live-hook conversion, FeatureStore, model loader, zone scorer, actual EngineRunner adapter and DecisionEngine. Other engines may provide explicitly controlled evidence. Assert the final proposal and exact input/result identities; do not patch out the zone scoring or handoff under test.
- Use deterministic varied highs/lows to satisfy existing pipeline invariants. Reuse the current real-pipeline session regression as a feeder reference; its mocked model response alone does not prove Gaussian scoring or the decision handoff.
- Named `london` and its trained numeric control produce identical model vectors and scores; named rule values remain unchanged. Repeat for supported sessions and aliases.
- Rule-only extra fields and unrelated labels do not become zone requirements. Distinct Gaussian and zone feature orders remain independent.
- Missing required feature, unsupported label, nonfinite input, unknown model field, duplicate order and malformed artifact have explicit outcomes before decision admission.
- Valid computation below threshold produces `computed_valid=True`, `passed=False` and cannot pass the hard-mode zone check. Model exception cannot become `status=scored`.
- Preserve configured soft/force-pass/underpowered/dead-engine behavior with explicit status assertions. Include a serialization round trip to prevent recurrence of FR-145.
- Repeated observation/model identity and bar availability are retained in audit output; future information is never introduced by projection.

## Completion boundaries

Initial design deliverable: this design and the isolated synthetic illustration. Subsequent user authorization delivered the scoped handoff and integration tests described above. The remaining proposed phases are not implemented; this document itself grants no authority to change model selection or formula/meaning registries.

Implementation is complete only when contracts, adapter and actual EngineRunner integration tests are delivered with required construction checks and disclosed baselines. Synthetic success establishes software behavior under the stated assumptions. Semantic certification requires resolved definitions and training bindings; business usefulness requires separate out-of-sample economic evaluation.
