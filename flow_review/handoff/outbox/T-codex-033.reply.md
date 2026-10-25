Created 11 files in `C:/Tradelatest-codex-clone`:

```text
tests/flow_review/test_frb_021.py
tests/flow_review/test_frb_022.py
tests/flow_review/test_frb_024.py
tests/flow_review/test_frb_026.py
tests/flow_review/test_frb_043.py
tests/flow_review/test_frb_104.py
tests/flow_review/test_frb_105.py
tests/flow_review/test_frb_107.py
tests/flow_review/test_frb_114.py
tests/flow_review/test_frb_118.py
tests/flow_review/test_frb_119.py
```

Each node below returned `1 failed` under `--runxfail`, for the stated reason. All are **CONFIRMED**.

| Node ID | Result and failure reason |
|---|---|
| `tests/flow_review/test_frb_021.py::test_ensure_fresh_follows_admitted_path` | FAIL — `CorpusStoreError`: status remains `ABSENT` immediately after build. DORMANT custom-path case. |
| `tests/flow_review/test_frb_022.py::test_build_rejects_dataset_clock_disagreement` | FAIL — `DID NOT RAISE ClockProvenanceError`; build accepts the dataset/registry clock disagreement. |
| `tests/flow_review/test_frb_024.py::test_normalize_frame_uses_schema_date_interpretation` | FAIL — May 6 returned instead of June 5. |
| `tests/flow_review/test_frb_026.py::test_duplicate_report_carries_effective_reject` | FAIL — report file decision is `APPROVE`, effective decision is `REJECT`. |
| `tests/flow_review/test_frb_043.py::test_source_rows_do_not_claim_utc` | FAIL — source-clock cells retain `timestamp_clock='UTC'`. |
| `tests/flow_review/test_frb_104.py::test_stream_reads_split_date_time` | FAIL — `ValueError: Cannot parse timestamp: '00:15'`. |
| `tests/flow_review/test_frb_105.py::test_short_row_returns_structured_reject` | FAIL — `IndexError: list index out of range`, rather than a structured rejection. |
| `tests/flow_review/test_frb_107.py::test_closed_session_extras_do_not_offset_missing` | FAIL — missing fraction is `0.0` instead of `0.25`. |
| `tests/flow_review/test_frb_114.py::test_h4_lattice_is_independent_of_host_dst` | FAIL — constant UTC H4 timestamps split into phases `[0, 3600]`. Conditional on a DST host; modeled through `datetime.timestamp()` because Windows lacks `time.tzset()`. |
| `tests/flow_review/test_frb_118.py::test_parent_relative_path_is_not_exact_canonical_match` | FAIL — parent-relative path incorrectly receives bound canonical admission. Non-XAU fixture isolates exact matching from legacy rewrites. |
| `tests/flow_review/test_frb_119.py::test_forced_m15_resolver_rejects_explicit_h4` | FAIL — `DID NOT RAISE Phase1CandidateError`. DORMANT behind the guard’s non-M15 bypass. |

Normal group run: **`11 xfailed in 4.88s`**, exit 0; no XPASS.

Four rows are **INSUFFICIENT EVIDENCE**; no files or xfails manufactured:

| Row | Reason |
|---|---|
| FRB-019 | No established requirement to rehash every memory-cache hit despite unchanged size and mtime. |
| FRB-025 | No established helper contract accepting `clock=None` or requiring `source_timestamp` retention. |
| FRB-100 | Existing tests explicitly accept temporary directories containing a `data` component; repository-root containment is not established. |
| FRB-120 | The ambiguous filename satisfies the explicit M15 heuristic; no contract establishes precedence for its H4 token. |

Rerun from the clone using PowerShell:

```powershell
$env:PYTHONPATH='C:/Tradelatest-codex-clone/src'
$env:PYTHONDONTWRITEBYTECODE='1'
$ids='021','022','024','026','043','104','105','107','114','118','119'
$targets=@($ids | ForEach-Object { "tests/flow_review/test_frb_$_.py" })

foreach ($target in $targets) {
    $scratch="tests/flow_review/.tmp_t033_raw_$([guid]::NewGuid().ToString('N'))"
    & D:/Tradelatest/venv/Scripts/python.exe -B -m pytest -q `
        --confcutdir=tests/flow_review -p no:cacheprovider `
        --runxfail --basetemp $scratch $target
}

$scratch="tests/flow_review/.tmp_t033_marked_$([guid]::NewGuid().ToString('N'))"
& D:/Tradelatest/venv/Scripts/python.exe -B -m pytest -q -rx --tb=line `
    --confcutdir=tests/flow_review -p no:cacheprovider `
    --basetemp $scratch @targets
```

```text
CURRENT_TASK: T-codex-033 — GROUP 8c tests only, completed.
NEXT_10_STEPS: Queue unchanged; no subsequent task taken.
CONTEXT_DELTA: 11 new strict-xfail tests; 11 intended failures under --runxfail; normal run 11 XFAIL; four rows INSUFFICIENT EVIDENCE. Tracked-file diff remains empty. No commits or D:/Tradelatest writes.
FOR_NEXT_MODEL: Claude — independently rerun tests and adjudicate all 15 rows.
PROMPT_FOR_NEXT_MODEL: Cross-check the 11 listed failures against production source and review the four insufficient-evidence decisions. Preserve dormant/conditional qualifications. No fixes are authorized.
CONFIRMATION: YES — Codex performed the explicitly assigned test lane under the user's standalone-clone and no-commit overrides.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone and re-ran each file with --runxfail on the D tree (failures match; the 4 passing probes FRB-072/079/130/135 match the FALSE ALARM claims); failing files normally: 74 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t030-036.json
