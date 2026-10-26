reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed, and no tests or scripts were run. Findings below follow from source inspection; occurrence in historical results is **UNVERIFIED**.

## PACKET B-0353

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/sujan_crt/driver.py:60–69 | Converts structural stop/target prices to absolute distances. The walker reconstructs prices from direction, silently reflecting any level on the wrong side of entry. `_row` nevertheless records the original levels. | Preserve the frozen structural geometry or reject candidates whose geometry cannot be represented by the directional walker. | Long: entry=110, stop=100, Daily target=105. The resulting signal walks TP=115 while the ledger records target=105. | High | 99 | Validate directional ordering before conversion; reject incompatible geometry rather than reflecting it. |

Supporting reads: `signal_geometry` at `src/research/measurement/forward_walk.py:80–102` reconstructs long TP as entry plus reward. `detect_funnel_entries` does not check directional ordering, and the frozen RR formula uses absolute distances.

**Need to see:** None for the demonstrated conversion mismatch. Its frequency and effect on recorded results are **UNVERIFIED**.

Proposed pytest for High issue 1—**not created or run; execution result UNVERIFIED**:

```python
def test_signal_rejects_target_behind_long_entry():
    from datetime import datetime
    from types import SimpleNamespace
    import pytest
    from research.sujan_crt.driver import _signal

    candidate = SimpleNamespace(
        entry=110.0, stop=100.0, target=105.0,
        timestamp=datetime(2026, 1, 1),
        entry_index=10, direction="long", max_rung="R0",
    )
    with pytest.raises(ValueError):
        _signal(candidate, "XAUUSD")
```

Current `_signal` contains no such rejection.

## PACKET B-0354

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** None. Read the caller, predicates, bar loader, and frozen geometry specification. The loader supplies contiguous row indices; the displacement/return windows and location predicate match the stated rules.

**High-issue pytest:** None required.

## PACKET B-0355

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** None. The wrapper retains exactly `max_rung == "R4"`. Reading `detect_funnel_entries` confirms that R4 represents the nested conjunction; this wrapper does not use the diagnostic alignment score.

**High-issue pytest:** None required.

## PACKET B-0356

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/sujan_manipulation/driver.py:174–180 | Emits `APPROVED_PROXY_UNVALIDATED` alongside a manifest note claiming “No selector ships in this package” and that resolution requires a recorded freeze. | Accurately distinguish externally supplied parents in this run from the approved proxy already shipped in the package. | Any successful detection report carries that contradictory provenance description. | Low | 100 | Update the emitted note to describe this run’s explicit parent selection and the existing unvalidated SEM-034 proxy. |

Supporting source: `parent.py` declares `APPROVED_PROXY_UNVALIDATED`; `bulk_proxy.py` implements both proxy selectors. This is stale manifest content, not a formatting issue.

**Need to see:** An explicit input-clock/precision contract for external parent timestamps before judging timezone-bearing or subsecond inputs. Their supported interpretation is **UNVERIFIED**; no timezone bug is asserted here.

**High-issue pytest:** None required.

## PACKET B-0357

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/sujan_manipulation/parquet_check.py:105,145–150,194–197 | Checks freshness, then uses `iter_records(..., strict=True)` as though it guarantees Parquet reads. That reader still falls back to JSONL on projection-read exceptions. Matching fallback rows can produce `AGREES` with `projection_status="FRESH"`. | Report agreement only when the comparison actually consumed Parquet; report unavailable when that projection cannot be read. | Source and manifest satisfy freshness checks, but the Parquet payload is corrupt. JSONL contains matching magnitudes, so fallback can yield `AGREES`. | Med | 100 | Use a projection-only reader that raises on failure, or require reader provenance and reject fallback. |
| 2 | src/research/sujan_manipulation/parquet_check.py:174–181 | Rejects `None`, but accepts NaN as matching because `abs(NaN - expected) > _TOL` is false. | Treat nonfinite comparison values as invalid or mismatching. | A joined row has `candle_range=float("nan")`, a matching finite body value, and finite CSV magnitudes. No mismatch is appended. | Med | 99 | Check finiteness before applying the tolerance comparison. |

For issue 1, `src/utils/parquet_store.py:622–624` explicitly catches projection exceptions and yields JSONL records. Here, `strict=True` strengthens source fingerprint verification; it does not disable fallback.

For issue 2, the canonical writer normalizes nonfinite numeric values to null. NaN occurrence in an actual projection or fallback source is **UNVERIFIED**; the comparison itself remains unsafe if one reaches it.

**Need to see:** Actual projection/source artifacts to establish occurrence, corruption, or affected historical reports. Those outcomes remain **UNVERIFIED**.

**High-issue pytest:** None required.

## PACKET B-0358

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:** None. The parser requires a mode, requires parents for detection, and dispatches the two modes separately. Reading the selector constructor confirms downstream rejection of nonpositive `top_n`.

**High-issue pytest:** None required.

---
SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of B_batch41  
Decision/Output: Reviewed all six packets; returned findings and one proposed High-issue test in chat.  
Belief Update / ROI / Goal: Source inspection identified geometry and verification-provenance mismatches; historical impact remains UNVERIFIED.  
Open Questions: Historical occurrence and external parent timestamp contract.  
Next Step: Reproduce findings in a separately authorized execution session.
---

STATUS: DONE

checked: 2026-10-26
