Created these 8 files under `tests/flow_review/`:

- `test_frb_013.py`
- `test_frb_014.py`
- `test_frb_047.py`
- `test_frb_048.py`
- `test_frb_049.py`
- `test_frb_060.py`
- `test_frb_072.py`
- `test_frb_073.py`

All node IDs below have prefix `tests/flow_review/`.

| Row | Node ID | `--runxfail` | Classification / reason |
|---|---|---|---|
| FRB-013 | `test_frb_013.py::test_unknown_pricing_rejected[runner_stop_pricing]` | FAIL | CONFIRMED: reference walker did not raise `ValueError`; canonical walker rejected the string. |
| FRB-013 | `test_frb_013.py::test_unknown_pricing_rejected[timeout_pricing]` | FAIL | CONFIRMED: same missing rejection. File result: `2 failed`. |
| FRB-014 | `test_frb_014.py::test_reachable_policy_not_structurally_inert` | FAIL | CONFIRMED: reachable policy labeled `STRUCTURALLY_INERT` solely from zero observed changes. `1 failed`. |
| FRB-047 | `test_frb_047.py::test_forward_walk_rejects_nan_atr` | FAIL | CONFIRMED: NaN ATR did not raise `ValueError`. `1 failed`. |
| FRB-048 | `test_frb_048.py::test_forward_walk_rejects_nan_gap_open` | FAIL | CONFIRMED: NaN gap open did not raise `ValueError`. `1 failed`. |
| FRB-049 | `test_frb_049.py::test_label_one_unit_locates_unrounded_mfe` | FAIL | CONFIRMED: timing returned `None` instead of bar `1` after MFE rounded upward. `1 failed`. Ledger precision-related DORMANT note retained. |
| FRB-060 | `test_frb_060.py::test_labeler_rejects_all_null_lt_id` | FAIL | CONFIRMED: all-null identity passed the gate and reached the mocked corpus loader. `1 failed`. |
| FRB-072 | `test_frb_072.py::test_same_cell_pool_matches_event_mean` | PASS | FALSE ALARM numerically: valid same-cell events have constant swing; pooled result equals the event mean. `1 passed`. |
| FRB-073 | `test_frb_073.py::test_census_matches_kernel_when_entry_ttl_exceeds_exit_horizon` | FAIL | CONFIRMED: kernel filled on pending bar 2; census reported zero fills. `1 failed`. Ledger DORMANT note retained. |

Normal group run: **`1 passed, 8 xfailed`**, exit 0. All eight expected failures carry strict row-ID xfail markers.

No tests manufactured for these six rows:

| Row | Classification | Reason |
|---|---|---|
| FRB-006 | INSUFFICIENT EVIDENCE | Asymmetry exists, but `measure()` establishes no bracket-side validation contract. |
| FRB-045 | INSUFFICIENT EVIDENCE | PARTIAL returns exit 0; no nonzero-exit contract established. |
| FRB-055 | INSUFFICIENT EVIDENCE | Independent finite filtering exists; unequal NaN masks were not established through the caller’s aligned population. |
| FRB-059 | INSUFFICIENT EVIDENCE | Instrument verification is absent; the intended cross-instrument admission contract remains unestablished. |
| FRB-064 | INSUFFICIENT EVIDENCE | Permutation preserves the overall mean; no replacement control behavior is specified. |
| FRB-074 | INSUFFICIENT EVIDENCE | Literal BH-pass count versus positive-information count remains an intent conflict. |

Rerun from `C:/Tradelatest-codex-clone`, using fresh temporary paths:

```powershell
$env:PYTHONPATH = "$PWD/src"
$env:PYTHONDONTWRITEBYTECODE = "1"
$files = '013','014','047','048','049','060','072','073' |
    ForEach-Object { "tests/flow_review/test_frb_$_.py" }

foreach ($file in $files) {
    & D:/Tradelatest/venv/Scripts/python.exe -m pytest -q `
      --confcutdir=tests/flow_review -p no:cacheprovider --runxfail `
      "--basetemp=tests/flow_review/.tmp_$([guid]::NewGuid().ToString('N'))" $file
}
& D:/Tradelatest/venv/Scripts/python.exe -m pytest -q -rx `
  --confcutdir=tests/flow_review -p no:cacheprovider `
  "--basetemp=tests/flow_review/.tmp_$([guid]::NewGuid().ToString('N'))" @files
```

No fixes, commits, or writes to `D:/Tradelatest`.

```text
CURRENT_TASK: T-codex-035 — GROUP 8e tests only, completed.
NEXT_10_STEPS: Queue unchanged; no queue advancement authorized.
CONTEXT_DELTA: 8 test files; 7 rows CONFIRMED, 1 FALSE ALARM,
  6 INSUFFICIENT EVIDENCE. Normal run: 1 passed, 8 strict XFAIL.
FOR_NEXT_MODEL: Claude — independently rerun and adjudicate tracker import.
PROMPT_FOR_NEXT_MODEL: Review the files and results above. Import only
  independently confirmed tests. Retain dormant qualifications for
  FRB-049 and FRB-073. Resolve the six evidence/intent gaps before
  asserting defects or authorizing fixes.
CONFIRMATION: YES — Codex performed the explicitly assigned test role.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone and re-ran each file with --runxfail on the D tree (failures match; the 4 passing probes FRB-072/079/130/135 match the FALSE ALARM claims); failing files normally: 74 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t030-036.json
