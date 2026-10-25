Created only these test files:

- [test_frc_104.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_104.py)
- [test_frc_106.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_106.py)
- [test_frc_107.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_107.py)
- [test_frc_113.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_113.py)
- [test_frc_125.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_125.py)

Node IDs below are relative to `tests/flow_review/`.

| Row | Node ID | `--runxfail` result | Verdict / evidence |
|---|---|---|---|
| FRC-104 | `test_frc_104.py::test_empty_csv_default_preserves_training_cli_defaults` | PASS — `1 passed` | FALSE ALARM for CSV: empty list omits `--csv`, preserving script defaults. Output defaults differ, but a violated output-path contract was not established: INSUFFICIENT EVIDENCE for that portion. |
| FRC-106 | `test_frc_106.py::test_unresolved_corpus_is_not_reported_as_cache_miss` | FAIL — `1 failed` | CONFIRMED: `AssertionError: UNAVAILABLE:not_cached`; corpus-resolution failure loses its diagnostic. |
| FRC-107 | `test_frc_107.py::test_missing_clock_pin_records_why` | FAIL — `1 failed` | CONFIRMED conditionally: `clock_id=None` violates the documented per-field explanation contract. DORMANT/reachability unproved: test injects a clockless corpus object. |
| FRC-113 | `test_frc_113.py::test_api_bounds_with_offsets_slice_canonical_utc_bars` | PASS — `1 passed` | FALSE ALARM on the API path: offset-aware bounds normalize to naive UTC before slicing. |
| FRC-125 | `test_frc_125.py::test_unreadable_trades_are_distinguishable_from_zero` | FAIL — `1 failed` | CONFIRMED: injected `PermissionError` produces exactly the same payload as an observed zero trades. |

Remaining rows:

| Row | Verdict | Reason |
|---|---|---|
| FRC-114 | INSUFFICIENT EVIDENCE | Fetch-failure behavior resides in embedded JavaScript; Python serving alone cannot reproduce it. |
| FRC-115 | INSUFFICIENT EVIDENCE | JavaScript-only behavior. Source places EURUSD fallback on missing response data; fetch rejection instead warns and invokes the callback. |
| FRC-117 | INSUFFICIENT EVIDENCE | Embedded JavaScript expression; no Python runtime reproduction of the malformed cell. |
| FRC-118 | INSUFFICIENT EVIDENCE | Explicit promotion functionality conflicts with read-only documentation; the row requires a policy decision, not a manufactured xfail. |
| FRC-124 | INSUFFICIENT EVIDENCE | Missing pointer returns `unknown`; other I/O errors propagate. No contract requiring broader recovery was established. |
| FRC-126 | INSUFFICIENT EVIDENCE | Helper explicitly searches `results/run_*/<instrument>_trades.csv`; no requirement restricting the containing run-directory suffix was established. |

Normal group run: **`2 passed, 3 xfailed in 4.86s`**, exit 0. All three failing tests have strict FRC-specific xfail markers. No fixes or commits.

Rerun from this clone, with fresh temporary directories:

```powershell
$env:PYTHONPATH = 'C:/Tradelatest-codex-clone/src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$files = '104','106','107','113','125' |
    ForEach-Object { "tests/flow_review/test_frc_$_.py" }

foreach ($file in $files) {
    & 'D:/Tradelatest/venv/Scripts/python.exe' -m pytest -q `
        --confcutdir=tests/flow_review -p no:cacheprovider --runxfail `
        "--basetemp=tests/flow_review/.tmp_t039_$([guid]::NewGuid().ToString('N'))" $file
}

& 'D:/Tradelatest/venv/Scripts/python.exe' -m pytest -q -rx `
    --confcutdir=tests/flow_review -p no:cacheprovider `
    "--basetemp=tests/flow_review/.tmp_t039_$([guid]::NewGuid().ToString('N'))" @files
```

```text
CURRENT_TASK: T-codex-039 — Group 9b only; tests and adjudication complete.
NEXT_10_STEPS: Queue unchanged; no additional task taken.
CONTEXT_DELTA: Five test files created. Three confirmed failure reproductions, two passing probes; remaining rows lack sufficient defect evidence.
FOR_NEXT_MODEL: Claude — independently rerun tests and cross-check row dispositions.
PROMPT_FOR_NEXT_MODEL: Review the five listed files. Verify FRC-106/107/125 with --runxfail and normal strict-XFAIL execution. Preserve the FRC-107 reachability qualification and FRC-104 split disposition. Reassess insufficient-evidence rows without importing them as confirmed defects. No fixes authorized.
CONFIRMATION: YES — Codex test lane explicitly assigned by the user.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests (and _t037_support.py helper) from the clone and re-ran every file with --runxfail on the D tree: 35 fail as claimed, 4 probes pass (FRC-093/104/111/113, matching FALSE ALARM claims); failing files normally: 35 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t037-039.json
