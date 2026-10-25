Created `tests/flow_review/_t044_support.py` and the 19 test files identified by these node IDs:

| Node ID | `--runxfail` | Verdict / evidence |
|---|---|---|
| `tests/flow_review/test_frc_441.py::test_contract` | FAIL | CONFIRMED: aggregate record dropped during formatting. |
| `tests/flow_review/test_frc_442.py::test_contract` | FAIL | CONFIRMED: simulated UTC+05:30 timestamp incorrectly ends in `Z`. |
| `tests/flow_review/test_frc_443.py::test_contract` | FAIL | CONFIRMED: flush failure leaves handler attached after registry removal. |
| `tests/flow_review/test_frc_444.py::test_contract` | SKIP | INSUFFICIENT: API explicitly requires closing the previous symbol. |
| `tests/flow_review/test_frc_445.py::test_contract` | FAIL | CONFIRMED: ordinary root record dropped during formatting. |
| `tests/flow_review/test_frc_447.py::test_contract` | FAIL | CONFIRMED: float coercion changes large integer list values. |
| `tests/flow_review/test_frc_449.py::test_contract` | FAIL | CONFIRMED: lists retain NaN/Inf despite declared nonfinite normalization. |
| `tests/flow_review/test_frc_451.py::test_contract` | FAIL | CONFIRMED: SHADOW_PENDING/EXPIRED decode as SWEEP/EXPANSION. |
| `tests/flow_review/test_frc_452.py::test_contract` | SKIP | INSUFFICIENT: no authority equates TRENDING/RANGING regime with volatility buckets. |
| `tests/flow_review/test_frc_455.py::test_contract` | FAIL | CONFIRMED: upsert destroys the existing corrupt map. |
| `tests/flow_review/test_frc_457.py::test_contract` | SKIP | INSUFFICIENT: omitted metadata preservation is not promised. |
| `tests/flow_review/test_frc_458.py::test_contract` | SKIP | INSUFFICIENT: no map/history transaction guarantee; writes explicitly fail open. |
| `tests/flow_review/test_frc_460.py::test_contract` | SKIP | INSUFFICIENT: unknown provenance is explicitly permitted; universal nonempty validation is not established. |
| `tests/flow_review/test_frc_464.py::test_contract` | FAIL | CONFIRMED: complete input scores `0.875` with `0.10` penalty. |
| `tests/flow_review/test_frc_465.py::test_contract` | FAIL | CONFIRMED: explicit `NONE` adds a missing-data penalty. |
| `tests/flow_review/test_frc_466.py::test_contract` | SKIP | INSUFFICIENT: documented formula uses candle bounds; swept-range rejection is not established. |
| `tests/flow_review/test_frc_467.py::test_contract` | SKIP | INSUFFICIENT: NaN handling contract is unspecified. |
| `tests/flow_review/test_frc_470.py::test_contract` | SKIP | INSUFFICIENT: fail-open dual writes have no atomicity requirement. |
| `tests/flow_review/test_frc_471.py::test_contract` | FAIL | CONFIRMED: trade JSONL contains invalid JSON token `NaN`. |

All 11 failures also reproduced independently. Normal run: **11 strict XFAILs, eight skips**. No PASS/FALSE ALARM rows.

Section 3 reply block:

```text
CURRENT_TASK: T-codex-044 — Tier C batches C_batch24–25; tests only.
NEXT_10_STEPS: Independent review of the listed reproductions; no fixes applied.
CONTEXT_DELTA: Created 19 row modules and one isolation helper.
  --runxfail: 11 FAIL, 8 INSUFFICIENT EVIDENCE (SKIP).
  Normal run: 11 strict XFAIL, 8 SKIP.
FOR_NEXT_MODEL: Review the per-row evidence and rerun the tests.
PROMPT_FOR_NEXT_MODEL: Reproduce the confirmed assertions using the command
  below. Resolve authority questions before converting skipped rows to xfails.
CONFIRMATION: Tests created in C:/Tradelatest-codex-clone only.
  No production edits, refresh, merge, worktree operations, or commits.
COMMIT SHA: NONE — commits prohibited by the user.
```

Exact PowerShell rerun:

```powershell
$targets = @(441,442,443,444,445,447,449,451,452,455,457,458,460,464,465,466,467,470,471 |
    ForEach-Object { "tests/flow_review/test_frc_$_.py" })
$base = "tests/flow_review/.tmp_t044_rerun_" + [guid]::NewGuid().ToString("N")
python -B -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider "--basetemp=$base" --runxfail --tb=short @targets
```

SESSION LOG ENTRY — 2026-10-24  
Topic: T-codex-044 test adjudication.  
Decision/Output: 11 reproduced failures; eight insufficient-evidence rows.  
Belief Update / ROI / Goal: Assertions distinguish observed behavior from established defects.  
Open Questions: Contracts identified in skipped rows.  
Next Step: Independent review.

STATUS: DONE
checked: 2026-10-26 tracker imported the failing tests and helpers from the clone and re-ran every file with --runxfail on the D tree: 110 files fail as claimed (normal run 110 xfailed, strict); 49 skip placeholders (INSUFFICIENT EVIDENCE) not committed. Per-row nodeids: flow_review/handoff/codex_results_t040-044.json
