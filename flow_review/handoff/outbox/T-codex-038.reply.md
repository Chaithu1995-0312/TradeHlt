Files created:

- `tests/flow_review/test_frc_053.py`
- `tests/flow_review/test_frc_057.py`
- `tests/flow_review/test_frc_063.py`
- `tests/flow_review/test_frc_068.py`
- `tests/flow_review/test_frc_070.py`
- `tests/flow_review/test_frc_093.py`

| Node ID | `--runxfail` | Verdict and reason |
|---|---|---|
| `tests/flow_review/test_frc_053.py::test_unknown_step_does_not_report_plan_success` | FAIL: `1 failed` | CONFIRMED: missing step skipped, later step executed, outcome reported `success`. DORMANT: injected unregistered plan tool. |
| `tests/flow_review/test_frc_057.py::test_export_prefixed_key_is_preserved` | FAIL: `1 failed` | CONFIRMED: `exported_at` becomes `ed_at`. Synthetic dotenv content only. |
| `tests/flow_review/test_frc_063.py::test_zero_line_tail_is_empty` | FAIL: `1 failed` | CONFIRMED: zero-line tail returns the entire file. DORMANT: active `log_tail_lines=200`. |
| `tests/flow_review/test_frc_068.py::test_empty_id_does_not_match_any_finding` | FAIL: `1 failed` | CONFIRMED: empty ID selects an unrelated finding. |
| `tests/flow_review/test_frc_070.py::test_explain_skips_non_mapping_json` | FAIL: `1 failed` | CONFIRMED: `AttributeError: 'int' object has no attribute 'get'`. Requires a non-dictionary log entry; the module’s writer emits dictionaries. |
| `tests/flow_review/test_frc_093.py::test_validator_default_report_is_discovered` | PASS: `1 passed` | FALSE ALARM: `JobManager` discovers the explicit output path despite the glob mismatch. |

Normal group run: **`1 passed, 5 xfailed in 3.16s`**. All five failing tests have strict FRC-specific xfail markers.

Remaining rows—no test or manufactured xfail:

| Row | Verdict | Source finding |
|---|---|---|
| FRC-054 | INSUFFICIENT EVIDENCE | Explicit specialist aliases override routing; no contract establishes that this precedence is wrong. |
| FRC-060 | INSUFFICIENT EVIDENCE | Error and neutral factors are declared configuration values; parse errors carry an `error` field. |
| FRC-062 | INSUFFICIENT EVIDENCE | “Never raises” documentation conflicts with explicit strict-config behavior. No unambiguous behavioral contract established. |
| FRC-069 | INSUFFICIENT EVIDENCE | Lookup has a declared scan limit; no established requirement mandates searching beyond it. |
| FRC-095 | INSUFFICIENT EVIDENCE | Omitted `--data` reaches the script’s `data.csv` default, but no contract requires the registry to reject omission or choose another file. |
| FRC-103 | INSUFFICIENT EVIDENCE | Registry explicitly supplies `--out data`; script CLI overrides configuration. Its parser default is actually `None`. Different destinations alone do not establish a defect. |

Rerun from this clone, using fresh temporary directories:

```powershell
$env:PYTHONPATH='C:/Tradelatest-codex-clone/src'
$env:PYTHONDONTWRITEBYTECODE='1'
$files = @('053','057','063','068','070','093') |
    ForEach-Object { "tests/flow_review/test_frc_$_.py" }

foreach ($file in $files) {
    & 'D:/Tradelatest/venv/Scripts/python.exe' -B -m pytest -q `
        --confcutdir=tests/flow_review -p no:cacheprovider --runxfail `
        "--basetemp=tests/flow_review/.tmp_t038_$([guid]::NewGuid().ToString('N'))" $file
}
& 'D:/Tradelatest/venv/Scripts/python.exe' -B -m pytest -q `
    --confcutdir=tests/flow_review -p no:cacheprovider `
    "--basetemp=tests/flow_review/.tmp_t038_$([guid]::NewGuid().ToString('N'))" @files
```

No fixes or Git mutations were performed.

```text
CURRENT_TASK: T-codex-038, Group 9a only — completed test review.
NEXT_10_STEPS: Queue unchanged; no subsequent task started.
CONTEXT_DELTA: Six test files created; five confirmed reproductions, one false alarm, six insufficient-evidence rows.
FOR_NEXT_MODEL: Claude — independently rerun tests and adjudicate tracker updates.
PROMPT_FOR_NEXT_MODEL: Cross-check these Group 9a results against source. Preserve dormant qualifications and unresolved contracts. Do not implement fixes without per-bug authorization.
CONFIRMATION: YES — Codex test lane explicitly authorized by the user.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests (and _t037_support.py helper) from the clone and re-ran every file with --runxfail on the D tree: 35 fail as claimed, 4 probes pass (FRC-093/104/111/113, matching FALSE ALARM claims); failing files normally: 35 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t037-039.json
