reviewer: codex (read-only fallback while Grok balance was exhausted)

Review performed using file reads and searches only. No files were changed, and no tests or scripts were run. Findings below are based on static inspection; runtime reproduction and test outcomes are **UNVERIFIED**.

## PACKET B-0030

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/governance/archive_manifest.py:265 | Checks live-file existence only when `original_path` is nonempty. A row with a required but blank original bypasses the deletion check. | Reject missing `original_path` for actions requiring a live original. | A valid, hashed `copied_before_edit` row with `original_path=""`; its archive copy exists, but no live original exists. Verification records no missing-original violation. | Med | 99 | Require a nonempty original path before checking existence for actions outside `LIVE_OPTIONAL_ACTIONS`. |
| 2 | src/governance/archive_manifest.py:319–322 | Checks legacy-schema compatibility while writing rows. Earlier rows remain appended when a later row raises `ValueError`. | Reject an incompatible batch before appending any of its rows, so retrying a rejected operation does not duplicate earlier entries. | Append two rows to a legacy manifest: a valid correction followed by an `edited_in_place` row containing `sha256_after`. The correction is written before rejection. | Med | 98 | Validate every row against the selected header before opening the append handle. |

Need to see: None for these findings.

High-issue pytest tests: None; no High issues identified.

## PACKET B-0031

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. The hashing helper was inspected; runtime backfill results remain **UNVERIFIED**.

High-issue pytest tests: None.

## PACKET B-0034

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: None. `_matches` and `representation_consumers` were inspected. The documented heuristic permits false consumers; those were not treated as bugs. Actual scan results remain **UNVERIFIED**.

High-issue pytest tests: None.

## PACKET B-0035

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings beyond the excluded KNOWN item | — | — | — | — | — |

Need to see: None for a substantiated additional finding. Grounding and relationship-query execution remain **UNVERIFIED**.

High-issue pytest tests: None.

## PACKET B-0036

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/governance/config_integrity.py:61–62 | Treats absence of the literal space character as sufficient key cleanliness. Internal tabs, newlines and path separators can pass when a matching promotion record exists. | Reject whitespace and path syntax inconsistent with a clean version key. | `ACTIVE_VERSION` contains `v2` followed by an internal tab and `scratch`; a matching `PROMOTED` record makes the guard return true. | Med | 99 | Define and enforce an explicit version-key grammar before consulting the log. |
| 2 | src/governance/config_integrity.py:70–74 | Accepts any syntactically valid JSON value, then calls `.get()` without checking its type. A non-object record aborts the guard and `audit()`. | Return a structured failure or explicitly handle malformed record shapes. | `promotion_log.jsonl` begins with `[]`, followed by a valid matching promotion record. The first line causes `AttributeError`. | Med | 100 | Check that each decoded record is a dictionary; report malformed records or skip them under an explicit policy. |

Need to see: None for these findings. `params_fingerprint` was inspected and uses `hashlib.sha256`. Runtime reproduction remains **UNVERIFIED**. F-006 was excluded.

High-issue pytest tests: None.

## PACKET B-0037

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

Need to see: **DOCUMENTATION GAP:** The packet supplies `SPEC: UNKNOWN`. An authoritative constructor contract is needed to judge argument and default semantics. Intended-behavior conformance is **UNVERIFIED**.

High-issue pytest tests: None.

STATUS: DONE

checked: 2026-10-26
