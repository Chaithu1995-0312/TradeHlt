reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET A-0173

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. Source inspection confirms `_FeatureIdentity.__init__` assigns identity attributes; the inferred call to `validate_features` is absent.

High-issue pytest tests: None required.

## PACKET A-0174

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/session_classifier.py:117-119` | Truncates numeric inputs before checking membership, silently converting invalid fractional values into valid session ordinals. | Accept integral ordinals in `{0,1,2,3,4}`; return the documented `-1` sentinel for unknown values. | `encode_session_ordinal(-0.5)` returns `0`; `encode_session_ordinal(3.9)` returns `3`. | Med | 100 | Require a finite, integral numeric value before converting and checking membership. |
| 2 | `src/features/session_classifier.py:118` | Converts non-finite floats with `int()`, which raises `ValueError` for NaN and `OverflowError` for infinity. | Return `-1` for numeric values outside the ordinal domain, preserving the documented unknown-input contract. | `encode_session_ordinal(float("nan"))`; `encode_session_ordinal(float("inf"))`. | Med | 99 | Check numeric finiteness before `int()` and return `-1` for non-finite values. |

Need to see: None for these static findings. Caller exposure and operational impact are **UNVERIFIED**.

High-issue pytest tests: None required. Examples were derived by reading; execution is **UNVERIFIED**.

## PACKET A-0175

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. Classification requires the declared vector-bound inputs, checks vector length against the current canonical schema, and explicitly marks non-finite or unmapped numeric values.

High-issue pytest tests: None required. Runtime behavior is **UNVERIFIED**.

## PACKET A-0176

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. `clear_fm_resolve_cache` clears both resolver caches. The binding helpers check registry identity and their expected binding sets.

High-issue pytest tests: None required. Cache behavior and binding execution are **UNVERIFIED**.

## PACKET A-0177

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None for the reviewed logic. Resolution uses ontology declarations and registered implementations; composition execution delegates to the composition registry.

High-issue pytest tests: None required. Callable identity at runtime and numerical parity are **UNVERIFIED**; existing test source was read but no tests were run.

## PACKET A-0178

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/features/gaussian_schema_contract.py:170` | Reports an empty saved schema as `alignable=True`: there are no missing names or duplicates. The load-time resolver explicitly rejects empty schemas at lines 78–81. | Report an empty schema as unalignable so the diagnostic agrees with the load-time contract. | `schema_alignment_report([])` reports `alignable=True`, while `resolve_trained_feature_schema([])` raises `GaussianSchemaError`. | Low | 99 | Include `bool(saved)` in the `alignable` condition. |

Need to see: None for this static inconsistency. Any consumer treating this diagnostic flag as approval is **UNVERIFIED**. The reviewed load-time resolver independently rejects empty schemas.

High-issue pytest tests: None required. Example execution is **UNVERIFIED**.

STATUS: DONE
checked: 2026-10-26
