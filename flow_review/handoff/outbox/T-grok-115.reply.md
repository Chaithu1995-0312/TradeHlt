reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET A-0160

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/dataset_validator.py:217 | Accepts an EXIT without outcome fields and supplies `pnl_rr_net=0.0`, `win=False`. These become training targets in `src/training/train_pipeline.py:300`. | Reject incomplete outcomes rather than invent labels. | Valid ENTRY features followed by `{"event":"EXIT","trade_id":"t"}`. | High | 100 | Require the outcome fields consumed by training; validate their types and finiteness before accepting the pair. |
| 2 | src/features/dataset_validator.py:181 | Pairs records solely by ID without comparing ENTRY and EXIT timestamps. | Enforce the module’s stated requirement that EXIT follow ENTRY. | ENTRY at `2026-10-24T12:00:00Z`, matching EXIT at `2026-10-24T11:00:00Z`. | Med | 100 | Parse and validate timestamps, rejecting reversed or missing temporal information. |
| 3 | src/features/dataset_validator.py:166 | Keeps the first ENTRY and last EXIT for each ID. The later duplicate check iterates already unique dictionary keys and cannot detect discarded duplicates. | Detect conflicting duplicates before collapsing records; prevent features and outcomes from different trades being combined. | Two distinct ENTRY/EXIT pairs reuse `"t"` across files: the result combines the first ENTRY with the last EXIT. | Med | 100 | Detect duplicates during ingestion; reject conflicting records and validate pair provenance. |
| 4 | src/features/dataset_validator.py:202 | Accepts NaN/infinite feature values: extraction converts them to floats, while `validate_vector` checks only length. | Reject nonfinite vectors before counting records as valid for training. | Complete feature dictionary with `atr="NaN"` and other values finite. | Med | 100 | Check every extracted value with a finiteness predicate and count invalid vectors as bad features. |
| 5 | src/features/dataset_validator.py:161 | Assumes every successfully decoded JSON value is a dictionary. `[]` or `null` raises `AttributeError` and aborts validation. | Diagnose and skip malformed record shapes, consistent with the validator’s stated handling of untrusted logs. | A JSONL line containing `[]`. | Med | 100 | Require a dictionary before accessing record fields. |
| 6 | src/features/dataset_validator.py:197 | Calls `feature_dict.values()` outside the exception handler without validating its type. | Diagnose malformed feature payloads without terminating validation of subsequent records. | Paired ENTRY with `"features":[1]`. | Med | 100 | Check that features are a dictionary before the zero-vector check and extraction. |

Need to see:

- **UNVERIFIED:** Whether actual input logs contain these malformed, conflicting, or incomplete records; no runtime reproduction was performed.
- **UNVERIFIED:** Log-level schema identity and feature availability provenance. Length validation alone cannot establish schema-version compatibility or point-in-time correctness.

Proposed pytest for High issue 1, supplied only as text. **UNVERIFIED by execution; not created or run.** Static reading predicts failure at `assert records == []`.

```python
def test_missing_exit_outcome_is_rejected():
    import json
    from pathlib import Path
    from unittest.mock import mock_open, patch

    from features.dataset_validator import validate_logs
    from features.feature_schema import CANONICAL_FEATURES

    rows = [
        {
            "event": "ENTRY",
            "trade_id": "t",
            "instrument": "XAUUSD",
            "timestamp": "2026-10-24T12:00:00Z",
            "features": {key: 1.0 for key in CANONICAL_FEATURES},
        },
        {
            "event": "EXIT",
            "trade_id": "t",
            "instrument": "XAUUSD",
            "timestamp": "2026-10-24T12:15:00Z",
        },
    ]
    contents = "\n".join(json.dumps(row) for row in rows)

    with patch.object(Path, "exists", return_value=True):
        with patch("builtins.open", mock_open(read_data=contents)):
            records, report = validate_logs("memory.jsonl", verbose=False)

    assert records == []
    assert report.valid_for_training == 0
```

## PACKET A-0161

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/features/derived_math.py:52 | Python `min`/`max` clipping converts a NaN numerator into the lower clipping bound. The same happens at line 72 for a NaN EMA. | Preserve missing computed values, matching the vectorized pipeline’s division and clipping at `feature_pipeline.py:1167` and `1186`. | `disp_strength(float("nan"), 0.01, 100)` returns `0.0`; `retest_depth(100, float("nan"), 0.01)` also returns `0.0`. | Med | 100 | Explicitly preserve NaN before clipping, while retaining the documented unavailable-ATR fallbacks. |
| 2 | src/features/derived_math.py:156 | Filters levels using `lvl == lvl`, which excludes NaN but accepts positive and negative infinity. With only infinite levels it returns infinity. | Return NaN when no finite level exists, as required by the function contract and ontology FM-025 at `market_ontology.yaml:1124`. | `liquidity_distance(100, 0.01, float("inf"))`. | Med | 100 | Filter levels with `math.isfinite`. |

Need to see:

- **UNVERIFIED:** Whether current callers pass NaN numerators or infinite levels; the examples are established by static inspection, without execution.
- The inferred arrows between these scalar functions are not actual calls in their bodies; they do not establish an execution chain.

High-issue pytest tests: none required.

## PACKET A-0162

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The signed retracement calculation matches its stated directional convention and zero-body fallback. The rescaling and counter functions preserve their explicitly documented identities; no additional unit correction is justified by this packet.

Need to see:

- **UNVERIFIED:** Accepted parameter ranges for `liquidity_decay_coeff` and `liquidity_nan_sentinel`. Without those constraints, exceptional behavior under extreme parameter values cannot be classified as a supported-input defect.
- Runtime behavior and caller reachability remain **UNVERIFIED**; the inferred function sequence is not established by the reviewed bodies.

High-issue pytest tests: none required.

## PACKET A-0163

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

`build()` enforces the documented presence requirements and copies precomputed indicators. Its sentinel documents field presence; the reviewed contract does not establish that this shim must independently certify indicator mathematics or provenance.

Need to see:

- **UNVERIFIED:** The downstream adapter’s actual session whitelist and treatment of `"unknown"` and `"default"`. The comments alone do not verify rejection behavior.
- **UNVERIFIED:** Whether downstream consumers validate numeric values, units, and indicator availability.

High-issue pytest tests: none required.

## PACKET A-0164

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Source inspection confirms that name resolution rejects unknown or ambiguous matches, considers legacy aliases only when requested, and deduplicates matches by feature ID. The registry loader separately rejects duplicate feature IDs.

Need to see: none for the reviewed lookup behavior. Runtime verification is **UNVERIFIED**.

High-issue pytest tests: none required.

## PACKET A-0165

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The binding function checks the requested formula identity/version and consumer membership. The loader rejects empty identities, duplicate feature IDs, conflicting supplied formula definitions, and illegal statuses.

Need to see:

- **UNVERIFIED:** Whether an additional policy requires rejecting otherwise matching bindings based on status, such as `BLOCKED`. The reviewed function contract does not specify that requirement.
- Runtime validation remains **UNVERIFIED**.

High-issue pytest tests: none required.

---
SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of batch29, packets A-0160–A-0165.  
Decision/Output: Reported six validator defects and two scalar edge-case defects; excluded KNOWN items.  
Belief Update / ROI / Goal: Static inspection establishes validation gaps; runtime occurrence remains unverified.  
Open Questions: Input provenance, downstream validation, and parameter constraints noted above.  
Next Step: Review findings; no files changed and no tests or scripts run.  
---

STATUS: DONE
checked: 2026-10-26
