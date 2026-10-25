Created only these test files:

- `tests/flow_review/test_frb_127.py`
- `tests/flow_review/test_frb_128.py`
- `tests/flow_review/test_frb_129.py`
- `tests/flow_review/test_frb_130.py`
- `tests/flow_review/test_frb_132.py`
- `tests/flow_review/test_frb_134.py`
- `tests/flow_review/test_frb_135.py`
- `tests/flow_review/test_frb_138.py`

Individual `--runxfail` results follow. Node IDs are prefixed with `tests/flow_review/`.

| Row | Classification | Node ID | Result and reason |
|---|---|---|---|
| FRB-127 | CONFIRMED | `test_frb_127.py::test_raw_loader_combines_split_date_and_time` | FAIL: split timestamp lost its date; returned execution-date time instead. |
| FRB-128 | CONFIRMED | `test_frb_128.py::test_raw_loader_uses_canonical_slash_date_order` | FAIL: returned March 4 instead of canonical April 3. |
| FRB-128 | CONFIRMED | `test_frb_128.py::test_raw_loader_reports_unparseable_timestamp` | FAIL: `DID NOT RAISE ValueError`; invalid timestamp silently dropped. |
| FRB-129 | CONFIRMED | `test_frb_129.py::test_reference_also_needs_minimum_days` | FAIL: two-day reference accepted with `status='OK'`. |
| FRB-130 | FALSE ALARM | `test_frb_130.py::test_filled_bins_counts_inferred_bins` | PASS: count matches documented inferred-bin meaning. |
| FRB-132 | CONFIRMED, DORMANT | `test_frb_132.py::test_empty_database_falls_back_to_csv` | FAIL: empty DB returned zero rows despite available CSV. DB branch exercised with fake connection; driver imports blocked. |
| FRB-134 | CONFIRMED | `test_frb_134.py::test_csv_load_returns_ascending_timestamps` | FAIL: CSV order preserved despite ascending-order promise. |
| FRB-135 | FALSE ALARM | `test_frb_135.py::test_csv_end_bound_is_exclusive` | PASS: half-open end boundary reproduced; no inclusive-end contract established. |
| FRB-138 | CONFIRMED | `test_frb_138.py::test_fetch_and_store_rejects_nan_mt5_candle` | FAIL: `DID NOT RAISE ValueError`; synthetic NaN candle reached mocked storage. |

Remaining rows:

| Row | Classification | Reason |
|---|---|---|
| FRB-124 | INSUFFICIENT EVIDENCE | T2 correlation is omitted from fall-through confidence, but no contract establishes a lower required confidence. |
| FRB-136 | INSUFFICIENT EVIDENCE | Source explicitly returns zero without psycopg2; no established CLI failure requirement. |
| FRB-137 | INSUFFICIENT EVIDENCE | Source explicitly describes edge-only fetching; interior-hole repair is not established. |
| FRB-144 | INSUFFICIENT EVIDENCE | Empty lists select configured defaults; explicit-empty selection semantics are unspecified. |
| FRB-145 | INSUFFICIENT EVIDENCE | Fixed default is present; no contract requires a moving end date. |

No tests or xfails were manufactured for those five rows.

Normal group run: **2 passed, 7 xfailed**, with no unexpected failures or XPASSes. No commits, production edits, or writes to `D:/Tradelatest`.

Rerun in PowerShell, using fresh basetemp names:

```powershell
$env:PYTHONPATH = 'C:/Tradelatest-codex-clone/src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$files = @('127','128','129','130','132','134','135','138') |
    ForEach-Object { "tests/flow_review/test_frb_$_.py" }

foreach ($file in $files) {
    $temp = "tests/flow_review/.tmp_t034_" + [guid]::NewGuid().ToString('N')
    & D:/Tradelatest/venv/Scripts/python.exe -m pytest -q `
        --confcutdir=tests/flow_review -p no:cacheprovider `
        --runxfail --basetemp=$temp $file
}

$temp = "tests/flow_review/.tmp_t034_" + [guid]::NewGuid().ToString('N')
& D:/Tradelatest/venv/Scripts/python.exe -m pytest -q -rx `
    --confcutdir=tests/flow_review -p no:cacheprovider `
    --basetemp=$temp @files
```

```text
CURRENT_TASK: T-codex-034 / GROUP 8d; tests only; completed.
NEXT_10_STEPS: Queue unchanged: STORY-2.1–2.5 and STORY-3.1–3.5 are pending.
CONTEXT_DELTA: Eight test files created; six rows confirmed through seven failures; two false alarms; five insufficient-evidence rows. Normal run: 2 passed, 7 strict XFAIL.
FOR_NEXT_MODEL: Claude, handoff cross-checker; independently rerun and assess classifications.
PROMPT_FOR_NEXT_MODEL: Cross-check only GROUP 8d results above against source and rerun the eight listed test files. Retain DORMANT qualification for FRB-132. Do not import passing characterization tests as confirmed defects. No fixes are authorized.
CONFIRMATION: YES — produced by Codex in the explicitly assigned test lane.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone and re-ran each file with --runxfail on the D tree (failures match; the 4 passing probes FRB-072/079/130/135 match the FALSE ALARM claims); failing files normally: 74 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t030-036.json
