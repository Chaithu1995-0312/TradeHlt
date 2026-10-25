Created:

- [test_frc_006.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_006.py)
- [test_frc_018.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_018.py)
- [test_frc_028.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_028.py)
- [test_frc_048.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_048.py)
- [test_frc_051.py](/C:/Tradelatest-codex-clone/tests/flow_review/test_frc_051.py)

All node IDs below have prefix `tests/flow_review/`.

| Row | Node ID | `--runxfail` result and reason |
|---|---|---|
| FRC-006 | `test_frc_006.py::test_false_string_does_not_enable_boolean[false]` | FAIL: `True is False` |
| FRC-006 | `test_frc_006.py::test_false_string_does_not_enable_boolean[0]` | FAIL: `True is False` |
| FRC-006 | `test_frc_006.py::test_false_string_does_not_enable_boolean[no]` | FAIL: `True is False` |
| FRC-018 | `test_frc_018.py::test_refused_read_tool_is_audited_as_read` | FAIL: refused read tool audited with `write=True` |
| FRC-028 | `test_frc_028.py::test_unknown_llm_intent_resets_confidence` | FAIL: confidence `0.95`, expected `0.0` |
| FRC-048 | `test_frc_048.py::test_h1_dry_run_builds_hour_long_bar` | FAIL: H1 bar spans 900 seconds, expected 3600 |
| FRC-051 | `test_frc_051.py::test_unrelated_word_is_not_pass_signal[TOKEN]` | FAIL: `mentions_pass=True` |
| FRC-051 | `test_frc_051.py::test_unrelated_word_is_not_pass_signal[BROKEN]` | FAIL: `mentions_pass=True` |
| FRC-051 | `test_frc_051.py::test_unrelated_word_is_not_pass_signal[BYPASS]` | FAIL: `mentions_pass=True` |

**CONFIRMED:** FRC-006, FRC-018, FRC-028, FRC-048, FRC-051. Normal group run: **9 xfailed in 5.30s**.

**INSUFFICIENT EVIDENCE — no test manufactured:**

- **FRC-024:** DORMANT potential divergence. Current branch table returns tune/validate, matching the implemented retry tail plus configured options.
- **FRC-027:** Redactor explicitly documents JSON-key and `KEY=value` formats; no established requirement for Authorization-header masking.
- **FRC-031:** Bare `veto` regex is configured; no negation-handling contract established.
- **FRC-037:** Explicit advisory TAKE fallback; copilot documentation retains UltronRiskGate as final authority.

FRC-048 confirms the timeframe defect only. Current duration comes from `_BAR["bar_minutes"]`, rather than a literal 15.

Rerun commands (PowerShell; fresh temporary directory per invocation):

```powershell
$env:PYTHONPATH = 'C:/Tradelatest-codex-clone/src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$files = @('006','018','028','048','051') |
    ForEach-Object { "tests/flow_review/test_frc_$_.py" }

foreach ($file in $files) {
    & D:/Tradelatest/venv/Scripts/python.exe -m pytest -q `
        --confcutdir=tests/flow_review -p no:cacheprovider --runxfail `
        --basetemp="tests/flow_review/.tmp_t032_$([guid]::NewGuid().ToString('N'))" $file
}
& D:/Tradelatest/venv/Scripts/python.exe -m pytest -q `
    --confcutdir=tests/flow_review -p no:cacheprovider `
    --basetemp="tests/flow_review/.tmp_t032_$([guid]::NewGuid().ToString('N'))" @files
```

```text
CURRENT_TASK: T-codex-032 — GROUP 8b, tests only.
NEXT_10_STEPS: Queue not advanced; next action is Claude cross-check.
CONTEXT_DELTA: Five new test files; nine intended assertion failures under --runxfail; normal run has nine strict XFAILs. Four rows lack sufficient defect-contract evidence.
FOR_NEXT_MODEL: Claude — independently rerun tests and adjudicate all nine rows.
PROMPT_FOR_NEXT_MODEL: Cross-check T-codex-032 GROUP 8b against source. Verify the five test files and four insufficient-evidence dispositions. Apply no fixes without separate authorization.
CONFIRMATION: YES — Codex test lane explicitly authorized. No commits, merges, refreshes, or writes to D:/Tradelatest.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone and re-ran each file with --runxfail on the D tree (failures match; the 4 passing probes FRB-072/079/130/135 match the FALSE ALARM claims); failing files normally: 74 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t030-036.json
