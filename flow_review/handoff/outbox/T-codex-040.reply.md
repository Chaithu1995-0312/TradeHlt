Created 27 files under `tests/flow_review/`:

```text
_t040_support.py
T-codex-040.impact.json
T-codex-040.completion.json
test_frc_127.py
test_frc_129.py
test_frc_132.py
test_frc_133.py
test_frc_134.py
test_frc_138.py
test_frc_140.py
test_frc_141.py
test_frc_142.py
test_frc_157.py
test_frc_159.py
test_frc_165.py
test_frc_166.py
test_frc_167.py
test_frc_169.py
test_frc_181.py
test_frc_187.py
test_frc_189.py
test_frc_190.py
test_frc_192.py
test_frc_193.py
test_frc_194.py
test_frc_195.py
test_frc_196.py
```

Each nodeid is `tests/flow_review/test_frc_NNN.py::` plus the suffix below.

| FRC | Nodeid suffix | `--runxfail` | Verdict / failure reason |
|---|---|---|---|
| 127 | `test_registry_metadata_is_not_a_model` | FAIL | CONFIRMED: lists `__active__` as a model. |
| 129 | `test_instrument_discovery_accepts_range_run` | FAIL | CONFIRMED: resolver accepts range run, discovery misses NZDUSD. |
| 132 | `test_opportunity_paths_stay_inside_logs` | FAIL | CONFIRMED: instrument traversal resolves outside logs. |
| 133 | `test_partial_scan_discloses_read_error` | FAIL | CONFIRMED: interrupted scan is indistinguishable from complete scan. |
| 134 | `test_scatter_sample_covers_late_records` | FAIL | CONFIRMED: scatter excludes the later half. |
| 137 | None | INSUFFICIENT | Negative page returns middle records, but no authority specifies rejection or clamping. |
| 138 | `test_linkage_uses_registry_for_unrelated_scanner` | FAIL | CONFIRMED: unrelated scanner overrides explicit registry binding. |
| 140 | `test_breakeven_does_not_dilute_average_loss` | FAIL | CONFIRMED: average loss is 1 instead of 2. |
| 141 | `test_executive_curve_agrees_with_equity_curve` | FAIL | CONFIRMED: executive and equity cumulative curves disagree. |
| 142 | `test_executive_discloses_unreadable_trades` | FAIL | CONFIRMED: unreadable trades produce successful zero KPIs. |
| 145 | None | INSUFFICIENT | Zero selects default; negative reaches search. Required boundary semantics are unspecified. |
| 155 | None | INSUFFICIENT | Status explicitly reports index presence; no contract requires an error for an absent index. |
| 157 | `test_manifest_jsonl_cannot_escape_run` | FAIL | CONFIRMED: manifest reads synthetic data outside the run directory. |
| 159 | `test_foreign_src_path_has_no_repo_module` | FAIL | CONFIRMED: foreign source maps to the repository’s graph module. |
| 161 | None | INSUFFICIENT | TruthConflict: module header says only hit functions; function docstring explicitly includes unhit functions. |
| 165 | `test_excel_export_handles_terminal_control_character` | FAIL | CONFIRMED: terminal escape character causes `IllegalCharacterError`. |
| 166 | `test_missing_api_key_returns_error_payload` | FAIL | CONFIRMED: missing key raises instead of returning the error payload. |
| 167 | `test_nonobject_model_json_preserves_response_envelope` | FAIL | CONFIRMED: JSON list causes `AttributeError`. |
| 169 | `test_monitor_history_rejects_parent_path` | FAIL | CONFIRMED: selector reads parent-directory JSONL. |
| 181 | `test_static_route_cannot_serve_parent_file` | FAIL | CONFIRMED: raw traversal request returns HTTP 200 and synthetic private contents. |
| 187 | `test_restored_run_can_be_stopped` | FAIL | CONFIRMED: restored record remains running after stop. |
| 189 | `test_bad_extractor_preserves_valid_monitor` | FAIL | CONFIRMED: malformed extractor discards valid monitors. |
| 190 | `test_run_server_rejects_nonloopback_binding` | FAIL | CONFIRMED: real server path reaches socket construction with `0.0.0.0`. Socket intercepted. |
| 192 | `test_zero_heartbeat_survives_second_warmup_bar` | FAIL | CONFIRMED: second warmup bar divides by zero. |
| 193 | `test_note_preserves_custom_structured_payload` | FAIL | CONFIRMED: serialized NOTE drops custom payload field. |
| 194 | `test_reporter_does_not_receive_fabricated_correlation` | FAIL | CONFIRMED: composite score supplied as correlation. |
| 195 | `test_update_gate_rejects_undersampled_correlation` | FAIL | CONFIRMED: update approved with two samples. |
| 196 | `test_evaluator_rejects_label_length_mismatch` | FAIL | CONFIRMED: mismatched labels silently produce accuracy 0.5. |

**24 CONFIRMED, 4 INSUFFICIENT EVIDENCE, 0 FALSE ALARMS.** Every retained test failed individually under `--runxfail`. Normal execution produced 24 strict XFAILs; the subsequently strengthened FRC-190 probe also failed raw and XFAILed normally.

Commit SHA: **NONE** for all batches. No tracked files changed. Test scratch artifacts remain under `.tmp_t040_*` in this clone.

Rerun from `C:\Tradelatest-codex-clone`:

```powershell
$env:PYTHONPATH = "$PWD;$PWD/src"
$env:PYTHONDONTWRITEBYTECODE = '1'
$ids = '127 129 132 133 134 138 140 141 142 157 159 165 166 167 169 181 187 189 190 192 193 194 195 196'.Split(' ')
$tests = @($ids | ForEach-Object { "tests/flow_review/test_frc_$_.py" })
foreach ($test in $tests) {
    $base = 'tests/flow_review/.tmp_t040_rerun_' + [guid]::NewGuid().ToString('N')
    python -B -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail --tb=short --basetemp=$base $test
}
$base = 'tests/flow_review/.tmp_t040_marked_' + [guid]::NewGuid().ToString('N')
python -B -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --basetemp=$base @tests
```

Impact validation passed. Repository completion validation remains **BLOCKED** by existing untracked artifacts and stale/ambiguous code citations; its checks reported 1 failed and 16 passed. The initial construction floor had 139 permission-related setup errors; a later retry was interrupted. Repository-wide GREEN is not claimed.

```text
SESSION LOG ENTRY
Date: 2026-10-24
Topic: T-codex-040 Tier C regression evidence
Decision/Output: 24 strict-xfail probes; four insufficient-evidence rows.
Belief Update / ROI / Goal: Claims require reproduced failures and established contracts.
Open Questions: Boundary policies for 137/145/155; documentation conflict for 161.
Next Step: Claude independently reviews and reruns the probes.
```

Section 3 reply block:

```text
CURRENT_TASK: T-codex-040 — Tier C C_batch07–09; tests only.
NEXT_10_STEPS: No queue changes. Claude independently reviews the listed evidence.
CONTEXT_DELTA: 24 test files, one isolation helper, two governance manifests. 24 CONFIRMED; four INSUFFICIENT EVIDENCE. Repository completion validation remains blocked.
FOR_NEXT_MODEL: Claude — verify contracts and failure reasons before updating findings.
PROMPT_FOR_NEXT_MODEL: Rerun every listed nodeid with --runxfail. Review FRC-137/145/155/161 without manufacturing contracts. Preserve unresolved strict xfails. No production fixes are authorized.
CONFIRMATION: YES — standalone clone only; no refresh, merge, worktree operation, or commit. Commit SHAs: NONE / NONE / NONE.
```

STATUS: DONE
checked: 2026-10-26 tracker imported the failing tests and helpers from the clone and re-ran every file with --runxfail on the D tree: 110 files fail as claimed (normal run 110 xfailed, strict); 49 skip placeholders (INSUFFICIENT EVIDENCE) not committed. Per-row nodeids: flow_review/handoff/codex_results_t040-044.json
