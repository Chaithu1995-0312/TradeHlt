Created these 14 files under `tests/flow_review/`:

```text
test_fr_103.py
test_fr_107.py
test_fr_112.py
test_fr_106.py
test_fr_108.py
test_fr_113.py
test_fr_118.py
test_fr_121.py
test_fr_104.py
test_fr_114.py
test_fr_115.py
test_fr_116.py
test_fr_119.py
test_fr_120.py
```

Individual `--runxfail` results follow. Each node ID below is prefixed with `tests/flow_review/`.

| Node ID | Result | Verdict / observed reason |
|---|---|---|
| `test_fr_103.py::test_long_breakout_submits_buy` | FAIL | CONFIRMED: long BREAKOUT submitted as SELL (`1 != 0`). |
| `test_fr_107.py::test_unknown_action_does_not_submit_sell` | FAIL | CONFIRMED: invalid BREAKOUT action reached fake MT5 as SELL. |
| `test_fr_112.py::test_tripped_hook_result_does_not_submit_paper_order` | FAIL | CONFIRMED: actual hook result carried `ks_blocked=True`, yet paper submission occurred. |
| `test_fr_106.py::test_first_call_preserves_supplied_same_day_counters` | FAIL | CONFIRMED: first latch erased counters `7 / 2.5` to `0 / 0.0`. |
| `test_fr_108.py::test_zero_size_follows_documented_clamping` | PASS | FALSE ALARM as a demonstrated contract violation: bridge documentation explicitly specifies minimum-lot clamping. Refusal contract: INSUFFICIENT EVIDENCE. |
| `test_fr_113.py::test_hook_passes_same_day_counters_to_ultron` | FAIL | CONFIRMED: real risk wrapper passed erased counters to Ultron. |
| `test_fr_118.py::test_push_failure_does_not_strand_bar_queue` | FAIL | CONFIRMED: bar drain timed out after verified worker exception, leaving a queued item. |
| `test_fr_121.py::test_unhandled_stage_does_not_strand_bar_queue[as_trade_data]` | FAIL | CONFIRMED: worker exception stranded bar drain. |
| `test_fr_121.py::test_unhandled_stage_does_not_strand_bar_queue[preflight]` | FAIL | CONFIRMED: worker exception stranded bar drain. |
| `test_fr_121.py::test_unhandled_stage_does_not_strand_bar_queue[submit]` | FAIL | CONFIRMED: worker exception stranded bar drain. |
| `test_fr_121.py::test_unhandled_stage_does_not_strand_bar_queue[to_position]` | FAIL | CONFIRMED: worker exception stranded bar drain. |
| `test_fr_121.py::test_unhandled_stage_does_not_strand_bar_queue[register_fill]` | FAIL | CONFIRMED: worker exception stranded bar drain. |
| `test_fr_104.py::test_missing_stops_are_not_submitted` | FAIL | CONFIRMED: direct emitter submitted missing SL/TP as zero prices. |
| `test_fr_114.py::test_unclosed_plan_is_not_recorded_as_actual_loss` | FAIL | CONFIRMED: without a close, collector persisted `actual={'win': False, 'rr': 1.5}`. |
| `test_fr_115.py::test_direct_push_preserves_input_order` | PASS | FALSE ALARM as a demonstrated contract violation: reverse-order input is retained, but direct feeder rejection contract is INSUFFICIENT EVIDENCE. |
| `test_fr_116.py::test_ready_retries_failed_feature_build` | FAIL | CONFIRMED: second `ready()` did not raise after the failed build was cached. |
| `test_fr_119.py::test_time_reversed_tick_does_not_hang_drain` | FAIL | CONFIRMED: real BarBuilder time-reversal exception stranded the tick drain. |
| `test_fr_120.py::test_unrealized_percentage_agrees_with_equity` | FAIL | CONFIRMED quantity inconsistency: equity implied 3%, while `unrealized_pct` reported 1%. Zero-balance branch was not adjudicated. |

Normal group run: **2 passed, 16 xfailed**, exit code 0. All confirmed tests carry strict xfail markers.

Reach notes: FR-103 requires the historical `hook_submit_orders=True` path. FR-104 concerns direct emitter calls; normal `process()` has a naked-order guard. FR-115 concerns direct pushes; upstream BarBuilder rejects reversed periods. These tests establish no production activation.

Rerun from `C:/Tradelatest-codex-clone`:

```powershell
$env:PYTHONPATH="$PWD/src"
$env:PYTHONDONTWRITEBYTECODE='1'
$ids = 103,107,112,106,108,113,118,121,104,114,115,116,119,120

foreach ($id in $ids) {
    $temp = "tests/flow_review/.tmp_t009_$id_$([guid]::NewGuid().ToString('N'))"
    & D:/Tradelatest/venv/Scripts/python.exe -m pytest -q `
      --confcutdir=tests/flow_review -p no:cacheprovider --runxfail `
      "--basetemp=$temp" "tests/flow_review/test_fr_$id.py"
}

$files = @($ids | ForEach-Object { "tests/flow_review/test_fr_$_.py" })
$temp = "tests/flow_review/.tmp_t009_group_$([guid]::NewGuid().ToString('N'))"
& D:/Tradelatest/venv/Scripts/python.exe -m pytest -q `
  --confcutdir=tests/flow_review -p no:cacheprovider "--basetemp=$temp" @files
```

```text
CURRENT_TASK: T-codex-009 — GROUP 7c tests only, completed.
NEXT_10_STEPS: Tracker cross-checks results, adjudicates FR-108/FR-115 contracts, and imports selected tests. Queue unchanged.
CONTEXT_DELTA: Created 14 test files; 12 rows reproduced through 16 failing nodes; two passing evidence tests remain unmarked. No fixes or commits.
FOR_NEXT_MODEL: Claude / tracker — independently rerun and review the evidence.
PROMPT_FOR_NEXT_MODEL: Review the 14 listed GROUP 7c test files. Reproduce individual --runxfail results and the normal group result. Preserve the contract qualifications and reach limits. No production fixes are authorized.
CONFIRMATION: YES — produced by Codex in the explicitly assigned test-only role.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone into the D tree and re-ran each with --runxfail (failures match the reply; passing probes match the FALSE ALARM / INSUFFICIENT EVIDENCE claims); failing files normally: 63 xfailed (strict).
