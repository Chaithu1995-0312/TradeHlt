Created 16 test files:

```text
tests/flow_review/test_frb_041.py
tests/flow_review/test_frb_042.py
tests/flow_review/test_frb_056.py
tests/flow_review/test_frb_058.py
tests/flow_review/test_frb_069.py
tests/flow_review/test_frb_071.py
tests/flow_review/test_frb_080.py
tests/flow_review/test_frb_088.py
tests/flow_review/test_frb_091.py
tests/flow_review/test_frb_097.py
tests/flow_review/test_frb_098.py
tests/flow_review/test_frb_099.py
tests/flow_review/test_frb_101.py
tests/flow_review/test_frb_113.py
tests/flow_review/test_frb_121.py
tests/flow_review/test_frb_133.py
```

`--runxfail`: **21 failed**, each for the stated reason. Normal run: **21 strict XFAIL**, exit code 0.

```text
FAIL tests/flow_review/test_frb_041.py::test_registry_keys_are_independent_of_cwd
FAIL tests/flow_review/test_frb_042.py::test_to_source_rows_refuses_another_corpus
FAIL tests/flow_review/test_frb_056.py::test_unmeasured_exit_axis_is_not_closed[empty]
FAIL tests/flow_review/test_frb_056.py::test_unmeasured_exit_axis_is_not_closed[none-ceiling]
FAIL tests/flow_review/test_frb_058.py::test_labeler_refuses_matrix_without_corpus_hash
FAIL tests/flow_review/test_frb_069.py::test_unequal_blocks_are_permuted_intact
FAIL tests/flow_review/test_frb_071.py::test_insufficient_cell_cannot_drive_stop_gate
FAIL tests/flow_review/test_frb_080.py::test_invalid_tp_has_identical_population_selection[none]
FAIL tests/flow_review/test_frb_080.py::test_invalid_tp_has_identical_population_selection[missing]
FAIL tests/flow_review/test_frb_080.py::test_invalid_tp_has_identical_population_selection[nan]
FAIL tests/flow_review/test_frb_088.py::test_aggregate_path_parity_uses_runtime_percentile
FAIL tests/flow_review/test_frb_091.py::test_first_label_join_keeps_its_policy
FAIL tests/flow_review/test_frb_097.py::test_mirrored_episodes_have_identical_price_channels
FAIL tests/flow_review/test_frb_098.py::test_non_exit_conflict_is_preserved_in_agreement
FAIL tests/flow_review/test_frb_099.py::test_liquidity_grabs_use_catalog_direction
FAIL tests/flow_review/test_frb_101.py::test_non_csv_filename_is_not_approved[.csv.bak]
FAIL tests/flow_review/test_frb_101.py::test_non_csv_filename_is_not_approved[.txt]
FAIL tests/flow_review/test_frb_113.py::test_header_only_csv_is_not_approved_by_either_gate
FAIL tests/flow_review/test_frb_121.py::test_blank_instrument_does_not_make_btc_m15_xauusd_forensic
FAIL tests/flow_review/test_frb_133.py::test_parse_canonical_space_timestamp
FAIL tests/flow_review/test_frb_133.py::test_csv_fallback_keeps_all_three_canonical_rows
```

Section 3 reply block:

```text
CURRENT_TASK: T-codex-030 / EPIC-86 Tier B test lane 4b; all 16 rows tested.
NEXT_10_STEPS: No queue advancement; stop after the assigned 16 rows.
CONTEXT_DELTA: 16 new test files; 21 stated-reason failures under --runxfail;
               21 strict XFAIL normally. No production edits or commits.
FOR_NEXT_MODEL: Claude — cross-check reproductions and fixture boundaries.
PROMPT_FOR_NEXT_MODEL: Re-run the listed tests in this clone. Review the findings
                      below without applying fixes. FRB-098 remains dormant.
CONFIRMATION: YES — Codex performed the explicitly assigned test-only role.
```

| Row | Classification | Observed failure reason |
|---|---|---|
| FRB-041 | CONFIRMED | Normalized key and loaded registry keys change with cwd. |
| FRB-042 | CONFIRMED | Foreign-corpus frame accepted; no exception raised. |
| FRB-056 | CONFIRMED | Empty/all-None ceilings produce `EXIT_AXIS_CLOSED`. |
| FRB-058 | CONFIRMED | Missing hash permits consumption of an untied corpus instead of returning 2. |
| FRB-069 | CONFIRMED | Destination block contains labels spliced from different source blocks. |
| FRB-071 | CONFIRMED | Insufficient cell produces bias `0.3` and `PROCEED_TO_0B`. |
| FRB-080 | CONFIRMED | Detection accepts invalid TP geometry that clean labels rejects. |
| FRB-088 | CONFIRMED | Episode p90 is `10.0`; runtime p90 is `9.0`. |
| FRB-091 | CONFIRMED | Both joins execute `trailing`; first filter receives `trailing`. |
| FRB-097 | CONFIRMED | Mirrored `high_r`/`low_r` differ; other tested price channels agree. |
| FRB-098 | CONFIRMED — DORMANT | Both APIs return `COHERENT` with empty unresolved conflicts. Current builders do not emit this non-exit conflict. |
| FRB-099 | CONFIRMED | Grab signs are inverted; alignment returns `SAME_EVENT`. |
| FRB-101 | CONFIRMED | Both `.csv.bak` and `.txt` files receive `APPROVE`. |
| FRB-113 | CONFIRMED | Both gates return `APPROVE` for header-only CSV. |
| FRB-121 | CONFIRMED | Blank instrument raises `DatasetAdmissionError` identifying BTC M15 as XAUUSD `FORENSIC / NOT_ADMITTED`; explicit BTC passes through. |
| FRB-133 | CONFIRMED | Parser returns `None`; CSV fallback returns 0 of 3 rows. |

Fixture boundaries: FRB-113 isolates the unbound registry lookup. FRB-121 reads the real registry while bypassing unrelated artifact-hash verification because a registered corpus file is absent from this clone. FRB-058 stops at the first unverified corpus consumption.

Group 1/2/3 commit SHAs: **N/A — commits prohibited by user override.**

Rerun from `C:\Tradelatest-codex-clone`:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$paths = @(41,42,56,58,69,71,80,88,91,97,98,99,101,113,121,133) |
    ForEach-Object { 'tests/flow_review/test_frb_{0:D3}.py' -f $_ }

& 'D:/Tradelatest/venv/Scripts/python.exe' -m pytest -q `
    --confcutdir=tests/flow_review -p no:cacheprovider --runxfail `
    --basetemp=("tests/flow_review/.tmp_t030_" + [guid]::NewGuid()) @paths
```

Omit `--runxfail` for the strict-XFAIL run.

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone and re-ran each file with --runxfail on the D tree (failures match; the 4 passing probes FRB-072/079/130/135 match the FALSE ALARM claims); failing files normally: 74 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t030-036.json
