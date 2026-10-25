Created files:

- `tests/flow_review/test_fr_027.py`
- `tests/flow_review/test_fr_028.py`
- `tests/flow_review/test_fr_036.py`
- `tests/flow_review/test_fr_040.py`
- `tests/flow_review/test_fr_045.py`
- `tests/flow_review/test_fr_046.py`
- `tests/flow_review/test_fr_049.py`
- `tests/flow_review/test_fr_050.py`

All node IDs below are relative to `tests/flow_review/`.

| Row | Verdict | Node ID | `--runxfail` result and reason |
|---|---|---|---|
| FR-027 | CONFIRMED | `test_fr_027.py::test_discovery_covers_declared_router_symbols` | FAILED — nine declared symbols undiscovered: ADAUSDT, BNBUSDT, DOGEUSDT, EURCAD, EURGBP, SOLUSDT, USDCAD, USDCHF, XRPUSDT. |
| FR-028 | CONFIRMED | `test_fr_028.py::test_candidate_session_override_is_canonical` | FAILED — `('london', 'new_york')` differs from canonical `('LONDON', 'NEWYORK')`. |
| FR-029 | INSUFFICIENT EVIDENCE | No test manufactured | Snapshot/live readers verified at `production_config.py:83,515` and `config_builder.py:191`; no contract found requiring mid-process snapshot refresh. |
| FR-036 | CONFIRMED | `test_fr_036.py::test_enabled_bitnet_does_not_approve_without_required_cache[none]` | FAILED — `approved=True`, `score_calls=0`, `S=1.0`. |
| FR-036 | CONFIRMED | `test_fr_036.py::test_enabled_bitnet_does_not_approve_without_required_cache[incomplete]` | FAILED — `approved=True`, `score_calls=0`, `S=1.0`. |
| FR-040 | CONFIRMED | `test_fr_040.py::test_corrupt_registry_is_reported_instead_of_counted_empty` | FAILED — malformed JSON did not raise; corruption is counted as empty. |
| FR-045 | CONFIRMED | `test_fr_045.py::test_nan_pipeline_join_reports_unavailable` | FAILED — returned `(nan, nan)` instead of reporting unavailable inputs. |
| FR-046 | CONFIRMED | `test_fr_046.py::test_orchestrator_lookup_respects_pair_and_timeframe` | FAILED — BTCUSDT/H4 lookup returned XAUUSD/M15 orchestrator. |
| FR-049 | CONFIRMED | `test_fr_049.py::test_month_filter_rejects_partial_timestamp_parse_failure` | FAILED — mixed valid/invalid timestamps did not raise `ValueError`. |
| FR-050 | CONFIRMED | `test_fr_050.py::test_missing_raw_decision_does_not_count_as_score_acceptance` | FAILED — missing raw decision incremented `accepted_by_score` to 1. |

Final individual summaries: **1 failed per file**, except FR-036: **2 failed**. Normal group run: **9 xfailed in 11.47s**, exit 0.

FR-036 is **DORMANT** on active `v2_htfcrt_2026_08`, where `use_bitnet=false`. FR-028 confirms supplied-candidate behavior; tuner emission remains unverified. FR-046 requires multiple pair/timeframe lookups in one process. FR-045 covers the NaN subclaim only. FR-049 covers the helper directly; upstream admission reach was not demonstrated.

Rerun commands from this clone:

```powershell
$env:PYTHONPATH = 'C:/Tradelatest-codex-clone/src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$ids = '027','028','036','040','045','046','049','050'
$tag = [guid]::NewGuid().ToString('N')

foreach ($id in $ids) {
    & 'D:/Tradelatest/venv/Scripts/python.exe' -m pytest -q --tb=short `
        --confcutdir=tests/flow_review -p no:cacheprovider --runxfail `
        --basetemp="tests/flow_review/.tmp_t031_${tag}_$id" `
        "tests/flow_review/test_fr_$id.py"
}

$files = $ids | ForEach-Object { "tests/flow_review/test_fr_$_.py" }
& 'D:/Tradelatest/venv/Scripts/python.exe' -m pytest -q -rx `
    --confcutdir=tests/flow_review -p no:cacheprovider `
    --basetemp="tests/flow_review/.tmp_t031_${tag}_marked" @files
```

No commits or tracked-file modifications. No writes to `D:/Tradelatest`.

```text
CURRENT_TASK: T-codex-031 — GROUP 8a tests only; completed.
NEXT_10_STEPS: Existing queue, unchanged; all pending: STORY-2.1, STORY-2.2, STORY-2.3, STORY-2.4, STORY-2.5, STORY-3.1, STORY-3.2, STORY-3.3, STORY-3.4, STORY-3.5.
CONTEXT_DELTA: Eight test files created; nine intended failures reproduced under --runxfail; normal run yielded nine strict XFAILs. FR-029 remains INSUFFICIENT EVIDENCE. No fixes or commits.
FOR_NEXT_MODEL: Claude — independently cross-check tests and adjudicate tracker updates.
PROMPT_FOR_NEXT_MODEL: Review the eight listed files in C:/Tradelatest-codex-clone. Rerun each with --runxfail using fresh basetemps and verify each failure reason. Preserve FR-036's dormant qualification and FR-029's insufficient-evidence disposition. No fixes without authorization.
CONFIRMATION: YES — Codex acted as the explicitly assigned test lane.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone and re-ran each file with --runxfail on the D tree (failures match; the 4 passing probes FRB-072/079/130/135 match the FALSE ALARM claims); failing files normally: 74 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t030-036.json
