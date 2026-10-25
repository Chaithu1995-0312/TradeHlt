Created these 12 files under `tests/flow_review/`:

```text
test_fr_079.py
test_fr_083.py
test_fr_084.py
test_fr_085.py
test_fr_086.py
test_fr_087.py
test_fr_088.py
test_fr_092.py
test_fr_124.py
test_fr_125.py
test_fr_126.py
test_fr_127.py
```

All node IDs below have prefix `tests/flow_review/`.

| Row | Verdict | Node ID | `--runxfail` result and reason |
|---|---|---|---|
| FR-079 | CONFIRMED | `test_fr_079.py::test_report_carriers_share_supplied_identity` | FAIL — summary/report use `identity-run`; trades/events use `argument-run`. |
| FR-083 | FALSE ALARM¹ | `test_fr_083.py::test_failed_instrument_is_explicitly_skipped` | PASS — failure is logged and skipped; aggregate records zero instruments. |
| FR-084 | CONFIRMED | `test_fr_084.py::test_same_symbol_attribution_preserves_all_trades` | FAIL — symbol attribution records 3 trades while total is 5. |
| FR-085 | CONFIRMED | `test_fr_085.py::test_auto_instrument_resolves_symbol_and_pip` | FAIL — gets `('XAUUSD_M15', 0.0001)` instead of `('XAUUSD', 0.01)`. |
| FR-086 | CONFIRMED | `test_fr_086.py::test_informational_config_does_not_retarget_registry` | FAIL — informational flag changes `PROD_VERSION` to `CUSTOM:custom.json`. |
| FR-087 | CONFIRMED | `test_fr_087.py::test_cli_cost_hash_matches_effective_knobs[flags0]` | FAIL — `--spread` leaves the pre-override cost hash. |
| FR-087 | CONFIRMED | `test_fr_087.py::test_cli_cost_hash_matches_effective_knobs[flags1]` | FAIL — `--no-slip` leaves the pre-override cost hash. |
| FR-088 | CONFIRMED | `test_fr_088.py::test_batch_enforces_same_htf_guard_as_single_file` | FAIL — batch walks a configuration rejected by the real G1 guard. |
| FR-092 | FALSE ALARM¹ | `test_fr_092.py::test_rewritten_basename_can_diverge_from_request_symbol` | PASS — divergence reproduced using a synthetic rewrite; admissibility of that rewrite remains unproven. |
| FR-124 | FALSE ALARM¹ | `test_fr_124.py::test_replay_builder_combines_active_base_with_supplied_params` | PASS — builder combines the active CRT base with supplied parameters, as its source documents. |
| FR-125 | CONFIRMED | `test_fr_125.py::test_missing_decision_log_is_not_diagnosed_as_missing_model` | FAIL — missing decision log is diagnosed as a missing BitNet model. |
| FR-126 | CONFIRMED | `test_fr_126.py::test_failed_audit_write_does_not_duplicate_accepted_row` | FAIL — one input produces both EXECUTE and ERROR records; summary reports `ACCEPT=1 REJECT=1`. |
| FR-127 | FALSE ALARM¹ | `test_fr_127.py::test_month_window_silently_excludes_partial_nat` | PASS — synthetic partial-NaT input loses one row silently; no explicit reporting contract established. |

¹ **INSUFFICIENT EVIDENCE of a defect.** These are passing observation tests without xfail markers; do not import them as confirmed regressions.

Individual runs: **9 failed, 4 passed** across 13 nodes. Each reported failure was checked for the stated reason. Normal group run: **4 passed, 9 xfailed**, exit code 0.

Reach limitations: FR-079 requires conflicting caller IDs; the canonical caller supplies one ID. FR-088 uses a synthetic mismatch, while the active profile declares H4 with 16 candles per range. FR-085 confirms symbol/pip selection only; downstream sizing and net-target rejection were not exercised.

Rerun from `C:/Tradelatest-codex-clone`:

```powershell
$env:PYTHONPATH = "$PWD/src"
$env:PYTHONDONTWRITEBYTECODE = '1'
$python = 'D:/Tradelatest/venv/Scripts/python.exe'
$ids = '079','083','084','085','086','087','088','092','124','125','126','127'
$files = $ids | ForEach-Object { "tests/flow_review/test_fr_$_.py" }

foreach ($id in $ids) {
    $temp = "tests/flow_review/.tmp_t007_raw_${id}_$([guid]::NewGuid().ToString('N'))"
    & $python -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail "--basetemp=$temp" "tests/flow_review/test_fr_$id.py"
}

$temp = "tests/flow_review/.tmp_t007_marked_$([guid]::NewGuid().ToString('N'))"
& $python -m pytest -q -rx --confcutdir=tests/flow_review -p no:cacheprovider "--basetemp=$temp" @files
```

---
📝 SESSION LOG ENTRY  
Date: 2026-10-24  
Topic: T-codex-007 Group 7a tests  
Decision/Output: Created 12 test files; eight rows confirmed through nine failing nodes; four passing observations remain unconfirmed.  
Belief Update / ROI / Goal: Synthetic tests isolate the reported behavior without corpus runs.  
Open Questions: Contracts/admissibility remain insufficient for FR-083, FR-092, FR-124 and FR-127.  
Next Step: Claude cross-checks and imports accepted tests.  
---

```text
CURRENT_TASK: T-codex-007 — Group 7a tests completed in standalone clone.
NEXT_10_STEPS: Relevant queue entries STORY-86.2, STORY-86.3 and STORY-86.4 remain pending; queue unchanged.
CONTEXT_DELTA: 12 new test files; 9 expected failures across 8 confirmed rows; 4 passing observation nodes. No commits, fixes or tracker edits.
FOR_NEXT_MODEL: Claude — independently cross-check results and import accepted tests.
PROMPT_FOR_NEXT_MODEL: Rerun the listed Group 7a files normally and with --runxfail. Verify each failure reason before importing. Exclude the four passing observation files from confirmed-defect imports. Keep production fixes outside this task.
CONFIRMATION: YES — Codex test-lane work performed under explicit user authorization.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone into the D tree and re-ran each with --runxfail (failures match the reply; passing probes match the FALSE ALARM / INSUFFICIENT EVIDENCE claims); failing files normally: 63 xfailed (strict).
