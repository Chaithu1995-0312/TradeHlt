reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed and no tests or scripts were run. Findings are based on source inspection; example execution and production impact are **UNVERIFIED**. Line references use the current source.

## PACKET A-0195

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/registry/__init__.py:78` | Replaces an explicitly supplied empty ontology with the repository ontology. The same fallback occurs in `build_lineage_graph` and `validate_semantic_registry`. | Distinguish omitted input from an empty document so validation examines the supplied document. | `validate_registry({})` validates the loaded ontology instead of reporting the supplied document’s missing schema. | Med | 100 | Use `ontology if ontology is not None else load_ontology()` consistently. |
| 2 | `src/features/registry/__init__.py:109` | Converts declarations to strings before checking emptiness. YAML null becomes `"None"`, passing the formula check and exempt-section implementation checks. | Reject null formulas and null computation-authority declarations. | In an otherwise valid rolling-indicator entry, set `formula: null` and `impl: null`; neither missing-declaration check reports it. | Med | 100 | Require a nonempty string before accepting these declarations; apply across the equivalent branches. |

**Need to see:** None for these local findings. Whether malformed declarations reach another consumer is **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

**Disposition: CONFIRMED DEFECT**

## PACKET A-0196

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/registry/__init__.py:541` | Checks a profile’s `walk` reference only when its value is a string. Present but invalid nonstring values bypass validation. | Require a declared ontology ID or the explicit `UNKNOWN` token. | Change an otherwise valid profile to `walk: null`, `walk: 123`, or `walk: []`; no walk problem is appended. | Med | 99 | Validate the value’s type before checking reference membership. |
| 2 | `src/features/registry/__init__.py:560` | Rejects numeric threshold values but explicitly exempts booleans and also accepts null or container values. | Enforce the declared contract that threshold references carry names rather than values. | `founding.threshold_refs: {armed: true, window: null}` passes these checks despite containing no field names. | Med | 99 | Require nonempty strings for threshold-reference values and reject other types. |

The threshold-name contract is explicit in `configs/formulas/structure_profiles.yaml` and the validator’s own comments.

**Need to see:** None for these validation gaps. Runtime consumption of malformed profiles is **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

**Disposition: CONFIRMED DEFECT**

## PACKET A-0197

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/registry/derived_registry.py:103` | Omits missing fixed parameters, then appends variadic levels positionally. A level can consequently fill a missing required parameter. | Preserve parameter-name binding and reject missing required inputs before appending variadic arguments. | `compute_derived("liquidity_distance", close=100, levels=[99, 101])` becomes `liquidity_distance(100, 99, 101)`: level `99` is interpreted as ATR instead of raising for missing `atr`. | Med | 100 | Bind and validate fixed parameters in signature order, including defaults, before adding the variadic tail. |

The actual callable signature is `liquidity_distance(close, atr, *levels)` at `src/features/derived_math.py:144`.

**Need to see:** None for the binding defect. An existing caller triggering this missing-input case is **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

**Disposition: CONFIRMED DEFECT**

## PACKET A-0198

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/registry/predicate_registry.py:215` | Writes arbitrary emitted field names into the result after initializing `hit` and `clauses`. Both selector loops can overwrite these reserved outputs. | Preserve the documented result contract: boolean `hit` and a clause-result mapping. Reject conflicting emitted names. | With clause `x` true, use `emit: {schema: predicate_emit/v1, hit: x, select_enum: {hit: {x: LONG}}}`. The returned `hit` becomes `"LONG"`. Selecting into `clauses` similarly replaces its mapping. | Med | 100 | Reject reserved output names and duplicate destinations across selector groups before evaluating emissions. |

**Need to see:** None for the result-contract violation. Existing ontology definitions using conflicting output names are **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

**Disposition: CONFIRMED DEFECT**

## PACKET A-0199

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/registry/predicate_registry.py:279` | Checks the emit schema and operation names but never validates the expression inside `emit.hit`. | Validate a supplied hit expression using the same closed vocabulary and name-resolution rules as clause expressions. | In an otherwise valid definition, set `emit.hit` to `{op: add, left: a, right: b}` or `"undeclared_name"`. The validator reports no problem for it, but evaluation raises `PredicateDefinitionError`. | Med | 100 | Walk `emit.hit` using declared dummy inputs and validated clause names; collect any definition error. |
| 2 | `src/features/registry/predicate_registry.py:286` | Treats a null selector mapping as empty through `(mapping or {})`, allowing validation to succeed. Evaluation subsequently calls `.get()` on the original null value. | Reject malformed selector mappings during static validation. | An otherwise valid definition with `select_enum: {direction: null}` passes this check; `evaluate_predicate` encounters an `AttributeError`. The same applies to `select_input`. | Med | 100 | Require each selector mapping to be a mapping and append a validation problem otherwise. |

**Need to see:** None for these validator/evaluator inconsistencies. Actual test outcomes are **UNVERIFIED**.

**High-issue pytest tests:** None; no High issues identified.

**Disposition: CONFIRMED DEFECT**

## PACKET A-0200

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/registry/review_ledger.py:61` | Stores only the last line matching each prefix. Consequently, extraction retains only the last `archive.reviews.push(...)` submission and silently drops earlier appended submissions. | Preserve every submitted review, as promised by extraction and `atlas_submitted_cells`, or reject unsupported repeated blocks explicitly. | An atlas containing two valid `archive.reviews.push(...)` lines for different reviewers loses the first appended reviewer’s cells during extraction. | Med | 99 | Collect append blocks in source order and parse each, or fail explicitly when multiple append blocks are encountered. |

The current atlas read contains one matching append line; current submission loss is **UNVERIFIED**. This finding concerns the demonstrated repeated-block edge case.

**Need to see:** None for the overwrite behavior.

**High-issue pytest tests:** None; no High issues identified.

**Disposition: CONFIRMED DEFECT**

---
📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Batch 34 read-only semantic review  
Decision/Output: Reviewed all six packets; reported source-supported findings without modifying files.  
Belief Update / ROI / Goal: Goal: identify semantic defects. Knowledge ROI: concrete validation and dispatch gaps. Action: findings supplied for separate adjudication.  
Open Questions: Runtime reproduction and production impact remain UNVERIFIED.  
Next Step: Adjudicate findings before any separately authorized implementation.
---

STATUS: DONE
checked: 2026-10-26
