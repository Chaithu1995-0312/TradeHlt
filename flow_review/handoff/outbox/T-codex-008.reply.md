Created these 12 files under `tests/flow_review/`:

```text
test_fr_093.py
test_fr_094.py
test_fr_095.py
test_fr_096.py
test_fr_097.py
test_fr_099.py
test_fr_132.py
test_fr_134.py
test_fr_135.py
test_fr_136.py
test_fr_137.py
test_fr_138.py
```

All node IDs below have prefix `tests/flow_review/`.

| Row | Node ID | `--runxfail` result and verdict |
|---|---|---|
| FR-093 | `test_fr_093.py::test_bridge_artifact_contains_only_its_run` | **FAIL — CONFIRMED:** bridge contains both `first` and `second` run IDs. |
| FR-094 | `test_fr_094.py::test_bridge_does_not_hide_missing_registry` | **FAIL — CONFIRMED:** factory did not raise `RuntimeError` for a missing registry. String coercion and zero-flush subclaims lack an established rejection contract. |
| FR-095 | `test_fr_095.py::test_trace_metadata_matches_current_post_resolve_memory` | **PASS — FALSE ALARM:** emitted metadata matches current post-resolution memory, consistent with `resolve_metadata()`’s documented contract. |
| FR-096 | `test_fr_096.py::test_failed_supply_is_visible_and_ohlc_is_retained` | **PASS — INSUFFICIENT EVIDENCE:** failed-bar OHLC retention and `RESOLVER_ERROR` reproduced; no rollback contract established. No xfail manufactured. |
| FR-097 | `test_fr_097.py::test_zero_trade_intrabar_does_not_reuse_close_only_ledger` | **FAIL — CONFIRMED:** zero-trade intrabar result reports one trade from the close-only ledger. |
| FR-099 | `test_fr_099.py::test_layer_trace_does_not_enable_on_missing_registry` | **FAIL — CONFIRMED:** factory did not raise `RuntimeError`; missing registry becomes enabled defaults. |
| FR-132 | `test_fr_132.py::test_collect_serializes_numpy_boolean` | **FAIL — CONFIRMED:** `TypeError: Object of type bool is not JSON serializable` for `np.bool_` in an engine payload. Other listed types remain untested. |
| FR-134 | `test_fr_134.py::test_collect_works_with_active_profile_without_override` | **FAIL — CONFIRMED:** `ConfigKeyMissingError` for `<root>.collector` with the active profile and no environment override. |
| FR-135 | `test_fr_135.py::test_execute_preserves_supplied_pnl_and_none_defaults_to_zero` | **PASS — FALSE ALARM as stated:** supplied `pnl=2.0` remains RR `2.0`; `None` becomes zero. Execution acceptance alone does not establish a realized win. |
| FR-136 | `test_fr_136.py::test_collector_log_preserves_supplied_prediction_and_strategy_context` | **FAIL — CONFIRMED:** wrapper discards supplied context; `p_win` becomes `0.0` instead of `0.8`. RR loss is not established by this test. |
| FR-137 | `test_fr_137.py::test_collector_uses_feature_identity_or_explicit_unknown` | **PASS — INSUFFICIENT EVIDENCE:** `features.id` and `"unknown"` behavior reproduced; no alternate identity contract established. No xfail manufactured. |
| FR-138 | `test_fr_138.py::test_collector_error_handler_does_not_raise_on_raw_numpy_payload` | **FAIL — CONFIRMED:** fallback serialization raises a second `TypeError` while handling the initial serialization failure. |

Normal group run: **`4 passed, 8 xfailed in 4.68s`**, exit code 0. All eight xfails use `strict=True` and their FR ID as the reason.

DORMANT notes: active profile `v2_htfcrt_2026_08` has no `bar_clock_bridge` or `crt_construction_trace` section. FR-093/095/096 require those optional paths; FR-094 exercises an explicitly requested missing version. FR-097 is on-demand reporting. Collector payload reach in real traffic remains unmeasured; FR-134 exercises the real collector, without running the live hook.

Rerun from `C:/Tradelatest-codex-clone`:

```powershell
$env:PYTHONPATH = 'C:/Tradelatest-codex-clone/src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$ids = '093','094','095','096','097','099','132','134','135','136','137','138'
foreach ($id in $ids) {
    $temp = "tests/flow_review/.tmp_fr_${id}_$([guid]::NewGuid().ToString('N'))"
    & 'D:/Tradelatest/venv/Scripts/python.exe' -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail "--basetemp=$temp" "tests/flow_review/test_fr_$id.py"
}
$files = $ids | ForEach-Object { "tests/flow_review/test_fr_$_.py" }
$temp = "tests/flow_review/.tmp_t008_marked_$([guid]::NewGuid().ToString('N'))"
& 'D:/Tradelatest/venv/Scripts/python.exe' -m pytest -q -rx --confcutdir=tests/flow_review -p no:cacheprovider "--basetemp=$temp" @files
```

```text
CURRENT_TASK: T-codex-008 / STORY-86.3, Group 7b only; tests complete.
NEXT_10_STEPS: Queue snapshot, all pending: STORY-2.1, STORY-2.2, STORY-2.3, STORY-2.4, STORY-2.5, STORY-3.1, STORY-3.2, STORY-3.3, STORY-3.4, STORY-3.5. Queue unchanged.
CONTEXT_DELTA: Created 12 test files. Eight strict xfails reproduced their stated failures under --runxfail; four passing characterization checks establish no defect confirmation. No production fixes, commits, setup operations, or writes to D:/Tradelatest.
FOR_NEXT_MODEL: Claude — cross-check evidence and import confirmed failing tests.
PROMPT_FOR_NEXT_MODEL: Re-run the 12 Group 7b files using the commands above. Review each failure reason and the stated scope limits. Do not import the four passing files as confirmed-defect xfails. Preserve the distinction between observed behavior and an established violated contract. Obtain per-bug user authorization before fixes.
CONFIRMATION: YES — Codex performed the explicitly assigned test-only lane; Claude cross-check is next.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone into the D tree and re-ran each with --runxfail (failures match the reply; passing probes match the FALSE ALARM / INSUFFICIENT EVIDENCE claims); failing files normally: 63 xfailed (strict).
