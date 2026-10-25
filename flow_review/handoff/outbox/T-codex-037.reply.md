Created 29 files under `tests/flow_review/`:

```text
_t037_support.py
test_frc_055.py
test_frc_058.py
test_frc_061.py
test_frc_064.py
test_frc_067.py
test_frc_072.py
test_frc_073.py
test_frc_075.py
test_frc_076.py
test_frc_077.py
test_frc_078.py
test_frc_079.py
test_frc_083.py
test_frc_086.py
test_frc_087.py
test_frc_088.py
test_frc_089.py
test_frc_090.py
test_frc_091.py
test_frc_092.py
test_frc_097.py
test_frc_098.py
test_frc_100.py
test_frc_101.py
test_frc_110.py
test_frc_111.py
test_frc_119.py
test_frc_123.py
```

Each nodeid below is `tests/flow_review/test_frc_NNN.py::` plus the listed suffix.

| FRC | Nodeid suffix | `--runxfail` | Verdict / evidence |
|---|---|---|---|
| 055 | `test_spaced_product_prefix_is_removed` | FAIL | CONFIRMED: leaves `ai to diagnose XAUUSD`. |
| 058 | `test_quoted_dotenv_hash_is_preserved` | FAIL | CONFIRMED: quoted `ab#cd` becomes `ab`. |
| 061 | `test_run_lookup_respects_full_id` | FAIL | CONFIRMED: returns the eight-character cousin. |
| 064 | `test_numeric_anomalies_do_not_escape` | FAIL | CONFIRMED: numeric anomalies raise `TypeError`. |
| 067 | `test_longer_finding_prefix_disambiguates` | FAIL | CONFIRMED: longer prefix still returns the cousin. |
| 072 | `test_run_query_skips_nonobject_json` | FAIL | CONFIRMED: integer JSON raises `AttributeError`. |
| 073 | `test_trade_seek_miss_falls_back` | FAIL | CONFIRMED: returns `None` despite matching fallback trade. |
| 075 | `test_run_query_accepts_unenveloped_entry` | FAIL | CONFIRMED: run query drops an unenveloped ENTRY. |
| 076 | `test_query_limits_after_global_timestamp_order` | FAIL | CONFIRMED: returns older trade instead of newest. |
| 077 | `test_incident_paths_stay_under_incidents` | FAIL | CONFIRMED: attempted paths escape `results/incidents/`; writes intercepted. |
| 078 | `test_snapshot_filter_does_not_count_other_instruments` | FAIL | CONFIRMED: EURUSD entry counted for XAUUSD. |
| 079 | `test_fail_reason_filter_does_not_relabel_other_instrument` | FAIL | CONFIRMED: XAUUSD artifact labelled EURUSD. |
| 083 | `test_tool_result_survives_session_roundtrip` | FAIL | CONFIRMED: restored tool result is `None`. |
| 086 | `test_copilot_schema_excludes_pipeline_promotion` | FAIL | CONFIRMED: copilot schema includes pipeline promotion. |
| 087 | `test_backtest_defaults_preserve_production_crt_knobs` | FAIL | CONFIRMED: default argv includes all three CRT overrides. |
| 088 | `test_backtest_accepts_explicit_xauusd` | FAIL | CONFIRMED: rejects XAUUSD with `ValueError`. |
| 089 | `test_from_report_forwards_required_data_dir` | FAIL | CONFIRMED: supplied `--data-dir` omitted. |
| 090 | `test_ui_one_percent_reaches_config_as_fraction` | FAIL | CONFIRMED: UI 1% reaches config as `1.0`, not `0.01`. |
| 091 | `test_live_runner_module_exists` | FAIL | CONFIRMED: `inout.runner` module absent. |
| 092 | `test_promote_rejects_missing_checkpoint` | FAIL | CONFIRMED: missing required checkpoint accepted. |
| 094 | None | INSUFFICIENT | Registry explicitly documents promotion as default; no authority established requiring an opt-out. |
| 097 | `test_auto_train_forwards_required_identity` | FAIL | CONFIRMED: required trace/analysis arguments omitted. |
| 098 | `test_gaussian_rejects_missing_logs_and_version` | FAIL | CONFIRMED: missing CLI-required inputs accepted. |
| 100 | `test_default_rag_job_requests_work` | FAIL | CONFIRMED: default command requests no RAG action. |
| 101 | `test_historical_fetch_rejects_missing_required_inputs` | FAIL | CONFIRMED: required pair/start/end accepted as missing. |
| 102 | None | INSUFFICIENT | Registry explicitly specifies `data/`; script shares the old config default. Different defaults alone do not establish a violation. |
| 110 | `test_missing_trades_differs_from_zero_trades` | FAIL | CONFIRMED: missing trades and zero-trade file produce identical payloads. |
| 111 | `test_missing_events_have_visible_unavailable_status` | PASS | FALSE ALARM: current payload explicitly reports `UNAVAILABLE:no events.jsonl`. |
| 119 | `test_promote_preserves_registry_metadata` | FAIL | CONFIRMED: promotion adds `active: false` to `_meta`. |
| 121 | None | INSUFFICIENT | GroqClient’s contract was not established as governing the separate report client. |
| 122 | None | INSUFFICIENT | Corrupt-state fallback exists, but no authoritative dashboard contract established the required alternative. |
| 123 | `test_status_active_model_agrees_with_registry` | FAIL | CONFIRMED: status reports unpromoted model instead of registry-active version. |

All 28 tests ran independently. Normal run: **27 strict XFAILs, 1 passed**. Commit SHA: **NONE** for all groups, as instructed. No tracked files changed.

Exact rerun command:

```powershell
$ids = '055 058 061 064 067 072 073 075 076 077 078 079 083 086 087 088 089 090 091 092 097 098 100 101 110 111 119 123'.Split(' ')
$tests = @($ids | ForEach-Object { "tests/flow_review/test_frc_$_.py" })
$base = 'tests/flow_review/.tmp_t037_rerun_' + [guid]::NewGuid().ToString('N')
python -X utf8 -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --basetemp=$base --runxfail --tb=short @tests
```

Section 3 reply block:

```text
CURRENT_TASK: T-codex-037 — Tier C batches C_batch04–06; tests only.
NEXT_10_STEPS: No queue changes. Claude independently reviews and reruns the listed tests.
CONTEXT_DELTA: 28 test files and one sandbox helper created; 27 CONFIRMED, one FALSE ALARM, four INSUFFICIENT EVIDENCE.
FOR_NEXT_MODEL: Claude — review source contracts and failure reasons before updating findings.
PROMPT_FOR_NEXT_MODEL: Rerun the listed nodeids with --runxfail. Preserve unresolved strict xfails. Review FRC-111's explicit unavailable status and the four insufficient-evidence rows. No production fixes are authorized.
CONFIRMATION: YES — standalone clone only; no refresh, merge, worktree operation, or commit. Commit SHAs: NONE / NONE / NONE.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests (and _t037_support.py helper) from the clone and re-ran every file with --runxfail on the D tree: 35 fail as claimed, 4 probes pass (FRC-093/104/111/113, matching FALSE ALARM claims); failing files normally: 35 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t037-039.json
