Created in `C:/Tradelatest-codex-clone`:

- `tests/flow_review/test_frd_001.py`
- `tests/flow_review/test_frd_003.py`
- `tests/flow_review/test_frd_004.py`
- `tests/flow_review/test_frd_013.py`
- `tests/flow_review/test_frd_014.py`

| Row | Node ID | `--runxfail` result | Verdict / failure reason |
|---|---|---|---|
| FRD-001 | `tests/flow_review/test_frd_001.py::test_family_primary_respects_authority_before_mtime` | FAIL — `1 failed in 2.96s` | CONFIRMED: newer TIER3 archive becomes PRIMARY ahead of TIER2 plan, contrary to emitted Ambiguity_Rule. |
| FRD-003 | `tests/flow_review/test_frd_003.py::test_stat_failure_is_reported` | FAIL — `1 failed in 3.15s` | CONFIRMED: injected stat failure removes the file without a workbook row or stdout/stderr/log diagnostic. |
| FRD-004 | `tests/flow_review/test_frd_004.py::test_future_mtime_is_not_today_or_yesterday` | FAIL — `1 failed in 2.84s` | CONFIRMED: mtime one year after SESSION_DATE becomes TODAY/YESTERDAY. This tests future-date handling; the pinned anchor is explicitly documented. |
| FRD-013 | `tests/flow_review/test_frd_013.py::test_guard_threshold_beside_range_is_in_scope` | FAIL — `1 failed in 2.71s` | CONFIRMED: mutation changes the guard result, but line-wide loop matching classifies the threshold OUT_OF_SCOPE. |
| FRD-014 | `tests/flow_review/test_frd_014.py::test_display_literal_does_not_satisfy_scoring_weight_anchor` | FAIL — `1 failed in 2.59s` | CONFIRMED: OUT_OF_SCOPE `print(0.35)` satisfies the individual “scoring_engine weights” anchor check. |

FRD-002: **INSUFFICIENT EVIDENCE**. No established contract requires directory-specific families. No test created.

Normal set result: **`5 xfailed in 5.35s`**, exit 0. All five markers use `strict=True`, their FRD ID, and `raises=AssertionError`.

Rerun from the clone; each invocation receives a fresh temporary directory:

```powershell
$env:PYTHONPATH = 'C:/Tradelatest-codex-clone/src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$py = 'D:/Tradelatest/venv/Scripts/python.exe'
$files = @('001','003','004','013','014') |
    ForEach-Object { "tests/flow_review/test_frd_$_.py" }

foreach ($file in $files) {
    $temp = 'tests/flow_review/.tmp_frd_raw_' + [guid]::NewGuid().ToString('N')
    & $py -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail --basetemp=$temp $file
}
$temp = 'tests/flow_review/.tmp_frd_marked_' + [guid]::NewGuid().ToString('N')
& $py -m pytest -q -rx --confcutdir=tests/flow_review -p no:cacheprovider --basetemp=$temp @files
```

```text
CURRENT_TASK: T-codex-006 / EPIC-86 Tier D second-set tests only.
NEXT_10_STEPS: Queue unchanged; no additional task undertaken.
CONTEXT_DELTA: Five test files created. FRD-001/003/004/013/014 CONFIRMED by intended assertion failures under --runxfail; normal run gives five strict XFAILs. FRD-002 INSUFFICIENT EVIDENCE. No fixes, commits, refreshes, or writes to D:/Tradelatest.
FOR_NEXT_MODEL: Claude — independently rerun tests and cross-check contracts before tracker import.
PROMPT_FOR_NEXT_MODEL: Review the five listed tests in C:/Tradelatest-codex-clone. Rerun individually with --runxfail and together normally using fresh basetemp directories. Preserve FRD-002 as INSUFFICIENT EVIDENCE unless a family-identity contract is established. FRD-004 confirms future-date handling only; FRD-014 confirms the individual scoring-weight anchor false positive. No fixes are authorized.
CONFIRMATION: YES — produced by the explicitly assigned Codex test lane.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone into the D tree and re-ran each with --runxfail (failures match the reply; passing probes match the FALSE ALARM / INSUFFICIENT EVIDENCE claims); failing files normally: 63 xfailed (strict).
