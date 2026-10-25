reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET B-0171

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/envelope_offline/shadow.py:57–58` | Assigns distinct ranks to tied values using double `argsort`. Identical constant arrays receive identical rank permutations and produce IC=1, potentially making `calibration_ok=True` without predictive variation. | Use average ranks for ties; return undefined correlation when either input is constant. | At least 30 rows with constant predictions and constant actuals for every head. | Med | 100 | Use tie-aware ranks and explicitly reject zero-variance ranked inputs. |
| 2 | `src/research/envelope_offline/shadow.py:83–88` | Accepts an explicitly incorrect `required_protocol` when `dataset_protocol_id` is absent or correct. The nested condition allows one field to excuse an invalid other field. | Reject any explicitly declared protocol that contradicts `TN_ENV_CLEAN_L2`. | Otherwise valid bundle with `required_protocol="OTHER_PROTOCOL"` and no `dataset_protocol_id`. | Med | 100 | Validate each supplied protocol field independently; handle absent legacy fields separately. |

**Need to see**

- None for these source-level defects.
- Occurrence in existing datasets and runtime outcomes: **UNVERIFIED**. Only file reading and search were used; no files were changed and no tests or scripts were run.

**Pytest tests per High issue:** None; no High issues.

**Classification:** CONFIRMED DEFECT.

## PACKET B-0172

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

`require_all` checks required-key presence, consistent with its implementation in `src/config_layer/strict_config.py:109`. No source-backed contradiction was established for the reviewed conversions, hashing, report rendering, or prediction wrapper.

**Need to see**

- An explicit bundle-portability contract before treating working-directory-relative artifact paths in `predict_envelope_from_bundle` as a defect. Relocation support is **UNVERIFIED**.
- Runtime behavior and test results: **UNVERIFIED**.

**Pytest tests per High issue:** None.

**Classification:** INSUFFICIENT EVIDENCE for additional defects.

## PACKET B-0173

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/envelope_offline/train.py:105–106` | Gives tied observations arbitrary distinct ranks. Identical constant target/prediction arrays produce IC=1; `_tag_head` then labels that head `SIGNAL_RETAINED`. | Compute tie-correct Spearman correlation and mark constant inputs indeterminate. | A test partition with 100 identical labels and identical constant predictions. | High | 100 | Use average ranks and return `None` for constant inputs before tagging. |
| 2 | `src/research/envelope_offline/train.py:185–193` | Appends features and targets before checking `entry_index` and `side`. Missing identity fields therefore leave extra feature/target rows without corresponding index/side entries. Later split indices select the wrong observations. | Accept or reject each row atomically so all returned arrays describe the same records. | One otherwise valid row without `side`, followed by 500 valid rows. Features/targets contain 501 rows; identity arrays contain 500. | High | 100 | Validate identity fields before appending to any array; append every accepted row’s fields together. |

**Need to see**

- Existing-corpus frequency of missing identity fields or constant heads: **UNVERIFIED**.
- Empty-input handling in the installed regressor when an optional head has no finite validation/test labels: **UNVERIFIED**; not reported as a confirmed additional defect.

**Proposed pytest test for High issue 1 — not created or run:**

```python
import numpy as np

from research.envelope_offline.train import _spearman


def test_constant_heads_have_undefined_spearman():
    y = np.ones(100)
    pred = np.ones(100)
    assert _spearman(y, pred) is None
```

By source inspection, the current implementation returns 1.0. Execution result: **UNVERIFIED**.

**Proposed pytest test for High issue 2 — not created or run:**

```python
import io
import json
from pathlib import Path
from unittest.mock import patch

from research.envelope_offline.train import HEADS, load_l2_matrix


def test_missing_identity_cannot_misalign_training_arrays():
    def row(i):
        return {
            "feature_vector": [float(i)] * 38,
            "entry_index": i,
            "side": "long",
            **{head: 1.0 for head in HEADS},
        }

    malformed = row(-1)
    del malformed["side"]
    records = [malformed] + [row(i) for i in range(500)]
    source = "\n".join(json.dumps(r) for r in records)

    with (
        patch.object(Path, "is_file", return_value=False),
        patch.object(Path, "open", return_value=io.StringIO(source)),
    ):
        X, Y, entry_index, side_long, _ = load_l2_matrix(
            Path("synthetic.jsonl")
        )

    assert X.shape[0] == len(entry_index) == len(side_long)
    assert all(len(values) == len(entry_index) for values in Y.values())
```

By source inspection, the current implementation returns unequal lengths. Execution result: **UNVERIFIED**.

**Classification:** CONFIRMED DEFECT.

## PACKET B-0176

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The reviewed relation mappings preserve the documented distinction between O11 alignment and O12’s policy-resolved orthogonality. The omitted `Proposition` methods were also read: construction validates the closed claim/relation vocabularies, and serialization converts evidence references to a list.

**Need to see**

- None for the reviewed behavior.
- Runtime behavior and test results: **UNVERIFIED**.

**Pytest tests per High issue:** None.

**Classification:** INTENTIONAL SEMANTIC SEPARATION.

## PACKET B-0177

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/episode_propositions.py:301–302` | Rejects an incorrect nonempty testimony semantic but accepts an absent or empty semantic. A non-null value can then be adjudicated as the pinned `structure_rule_score` channel and yield `ORTHOGONAL`. | Require the pinned semantic before declaring that channel present; otherwise return `INSUFFICIENT`. | `crt.state="RETEST"` and `model_evidence.values.crt={"value": 0.9}`. | Med | 98 | Require `semantic == _CRT_STRUCTURE_SEMANTIC`; treat missing semantic as insufficient evidence. |
| 2 | `src/research/episode_agreement.py:194–210` | Accepts supplied propositions without checking their `episode_id` against the episode being folded. Valid aligned propositions from another episode can produce a `COHERENT` agreement labeled with the current episode’s ID. | Verify that propositions belong to the episode whose agreement is being constructed. | Episode `B` supplied with episode `A`’s O11 `SAME_EVENT` and O12 `ORTHOGONAL` propositions. | Med | 98 | Reject mismatched episode IDs before bucketing or computing the verdict. |
| 3 | `src/research/episode_propositions.py:393–396` | Reads quality testimony from `model_evidence.values.ema_momentum_kernel` but records its evidence reference as `model_evidence.values.gaussian`. | Cite the field actually consumed so the proposition’s evidence is traceable. | An episode containing `ema_momentum_kernel` testimony and no `gaussian` entry, as in the inspected test fixture. | Low | 100 | Change the evidence reference to `model_evidence.values.ema_momentum_kernel`. |

**Need to see**

- Existing-artifact occurrence of missing testimony semantics or mixed episode IDs: **UNVERIFIED**.
- Runtime outcomes and proposed-fix effects: **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues.

**Classification:** CONFIRMED DEFECT.

## PACKET B-0195

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/evidence/driver.py:51–61, 78–84` | Returns physical Parquet columns directly without manifest decoding. The projection writer stores dictionaries with varying key sets as JSON strings, so nested feature/diagnostic values can lose the dotted columns that the JSONL path supplies. | Present equivalent logical query inputs regardless of projection freshness or encoding policy. | Rows with `features={"atr": 1.0}` and `features={"atr": 2.0, "extra": 3.0}`. The projection policy stores `features` as JSON text; direct reading does not expose `features.atr`. | Med | 100 | Decode through the projection manifest before `rows_to_cols`, or use `iter_records` and then flatten. |
| 2 | `src/research/evidence/driver.py:81–82` | Lets a direct Parquet read exception escape, bypassing `iter_records`’ documented fallback for an unreadable projection. | Recover from an unusable derived sidecar by reading the JSONL system of record. | Source fingerprint still matches, but its Parquet sidecar is truncated or unreadable. | Med | 99 | Use the shared reader, or catch projection-read failures and explicitly fall back to JSONL. |
| 3 | `src/research/evidence/driver.py:69–74` | Checks the row cap after appending. `max_rows=0` returns one non-header row on the fallback path, while the direct Parquet path slices to zero rows. | Apply the same cap semantics on both paths. | `--max-rows 0` against a nonempty source without a usable Parquet projection. | Low | 100 | Check the cap before appending, or reject nonpositive caps consistently at configuration admission. |

The encoding behavior was checked in `src/utils/parquet_store.py:201–211`; manifest decoding and unreadable-sidecar fallback were checked at lines 553–624. No KNOWN item is re-reported.

**Need to see**

- None for the identified source-level differences.
- Their occurrence in the four current projection artifacts, actual query impact, and runtime results: **UNVERIFIED**.

**Pytest tests per High issue:** None; no High issues.

**Classification:** CONFIRMED DEFECT.

---
SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of batch19.  
Decision/Output: Returned all six packet reviews; no files changed; no tests or scripts executed.  
Belief Update / ROI / Goal: Source inspection identified ranking, row-alignment, provenance, and projection-reader defects; runtime impact remains unverified.  
Open Questions: Existing-artifact prevalence and execution results.  
Next Step: Review findings and authorize implementation separately.

STATUS: DONE
checked: 2026-10-26
