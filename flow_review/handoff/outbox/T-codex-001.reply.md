Commit SHA: NONE. All three commits are blocked by read-only `.git` access: `git add` failed creating `.git/index.lock` with “Permission denied.” Existing HEAD is `f6ae934ce41f8236eb207813df5aa8d34c263255`; it is **not** a task commit.

```text
CURRENT_TASK: T-codex-001 — EPIC-86 Tier C tests only.
NEXT_10_STEPS: No queue changes; remaining task action is committing the three test groups.
CONTEXT_DELTA: 30 test files created; 33 strict XFAILs verified. Four rows classified INSUFFICIENT EVIDENCE. No tracked files changed.
FOR_NEXT_MODEL: Claude — independently rerun and review the evidence below.
PROMPT_FOR_NEXT_MODEL: Review tests/flow_review/test_frc_NNN.py for the confirmed rows, rerun with --runxfail, and verify each failure reason. Commit only the listed test files in the three requested groups when Git metadata is writable. Do not apply fixes.
CONFIRMATION: YES — Codex test lane; no production fixes.
```

Nodeids below use the exact prefix `tests/flow_review/test_frc_NNN.py::`, replacing `NNN` with the row number. All CONFIRMED rows failed under `--runxfail` and XFAIL normally.

| FRC | Verdict | Nodeid suffix | Failure reason |
|---|---|---|---|
| 001 | CONFIRMED | `test_empty_default_is_runnable` | Child argparse: `--write-stubs: expected one argument`; exit 2. |
| 002 | CONFIRMED | `test_monitor_resolves_job_log` | Monitor path differs from the job’s combined log path. |
| 003 | CONFIRMED | `test_instrument_cannot_escape_root` | `../../OUTSIDE` resolves outside the log root. |
| 004 | CONFIRMED | `test_stop_queued_run_prevents_launch` | Stopped queued job still invokes Popen. |
| 005 | CONFIRMED | `test_comparator_defaults_are_valid` | `Invalid value for instrument: UNKNOWN`. |
| 011 | CONFIRMED | `test_missing_required_arg_requests_clarification[]`, `[not JSON]` | Both replies leave required args missing and `clarify=None`. |
| 012 | CONFIRMED | `test_extract_market_symbol` | Returns `['TUNE', 'EURUSD']`. |
| 013 | CONFIRMED | `test_negated_promote_respects_explicit_false` | Includes promotion despite explicit False and “do not promote.” |
| 014 | CONFIRMED | `test_write_root_rejects_traversal` | Path guard accepts `results/../../.env`. No file opened. |
| 015 | CONFIRMED | `test_campaign_seed_reaches_confirmation` | Campaign seed is REFUSED for input path `data/`. |
| 016 | CONFIRMED | `test_handler_failure_is_visible_in_dispatch_result` | Handler exception and successful None return identical dispatch results. |
| 017 | CONFIRMED | `test_early_stop_excludes_prior_turn_calls` | Prior turn’s denial changes current outcome to `denied`. |
| 022 | CONFIRMED | `test_failed_dispatch_does_not_complete_goal` | Real Executor exception produces `success_met=True`. |
| 023 | CONFIRMED | `test_step_budget_does_not_complete_unfinished_recipe` | One-step budget completes an unfinished recipe. |
| 025 | INSUFFICIENT EVIDENCE | None | No established contract equates successful step execution with campaign success criteria or requires `campaign.complete`. |
| 026 | CONFIRMED | `test_response_log_redacts_secrets[False]`, `[True]` | Synthetic secret persists in response and HTTP-error logs. |
| 029 | CONFIRMED | `test_nonnumeric_llm_confidence_falls_back` | `ValueError` converting confidence `'high'`. |
| 030 | CONFIRMED | `test_router_calls_injected_llm` | Injected `llm_chat_fn` is never called. |
| 032 | CONFIRMED | `test_engine_tool_accepts_production_config` | EngineRunner requires dict; receives CRTConfig. |
| 033 | CONFIRMED | `test_fusion_tool_accepts_production_config` | Missing required `fusion_engine.<section>`. |
| 034 | CONFIRMED | `test_approving_plan_receives_mapping_context` | Approving path: `'CRTConfig' object has no attribute 'get'`. Valid mapping control executes. |
| 035 | CONFIRMED | `test_risk_tool_accepts_production_config` | Risk config must be a mapping; receives CRTConfig. |
| 036 | INSUFFICIENT EVIDENCE | None | Schema promises cached features, but no cache producer/access contract was established; unmodified calls encounter FRC-032 first. |
| 039 | CONFIRMED | `test_reflection_load_uses_supported_signature` | Unexpected keyword argument `collector_log`. |
| 040 | CONFIRMED | `test_generate_prompt_passes_dataframe` | Missing required positional argument `df`; preceding FRC-039 isolated. |
| 041 | CONFIRMED | `test_dry_run_supplies_prompt_path` | Real inference method opens returned prompt text as a filename; preceding reflection defects isolated. |
| 042 | CONFIRMED | `test_governance_tool_targets_active_version` | Targets `v1_multi_2026_03`; ACTIVE_VERSION is `v2_htfcrt_2026_08`. |
| 043 | INSUFFICIENT EVIDENCE | None | Scratch-write versus production-write classification remains a policy question. |
| 044 | CONFIRMED | `test_promotion_handler_calls_supported_api` | Unexpected keyword argument `data_dir`. |
| 045 | CONFIRMED | `test_backtest_handler_uses_runner_contract` | CRTConfig lacks BacktestConfig’s `construction_route`. |
| 046 | INSUFFICIENT EVIDENCE | None | No `live_toggle` reader found, but an executable consumer contract was not established; absence alone does not establish a defect. |
| 047 | CONFIRMED | `test_tuner_requires_checkpoint` | Reports `status=ok` despite missing checkpoint. |
| 049 | CONFIRMED | `test_missing_citation_floor_fails_closed` | Missing citation test reports `passed=True`. |
| 050 | CONFIRMED | `test_hygiene_pack_requires_passing_evidence[None]`, `[prior1]` | Missing evidence and nested failing evidence both report `hygiene.passed=True`. |

Validation: **33 xfailed** across 30 files. Each file was also run independently with `--runxfail`; failures were inspected for the stated reasons. No FALSE ALARM rows.

Exact PowerShell rerun commands, using the available local Python:

```powershell
$tests = @(Get-ChildItem tests/flow_review/test_frc_*.py | ForEach-Object FullName)

foreach ($test in $tests) {
    $base = 'tests/flow_review/.tmp_frc_raw_' + [guid]::NewGuid().ToString('N')
    python -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --basetemp=$base --runxfail --tb=short $test
}

$base = 'tests/flow_review/.tmp_frc_marked_' + [guid]::NewGuid().ToString('N')
python -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --basetemp=$base --tb=short @tests
```

Group 1 SHA: NONE. Group 2 SHA: NONE. Group 3 SHA: NONE. Tests remain uncommitted. Temporary test artifacts remain under `tests/flow_review/`; none were deleted. No D: writes were performed.

STATUS: BLOCKED - Read-only .git permissions prevent staging and the three requested commits.
checked: 2026-10-24 orchestrator re-ran test_frc_*.py on D tree with --runxfail: 33 failed (all CONFIRMED rows reproduce). Tests committed 8ce29964 (Codex cannot write .git).
