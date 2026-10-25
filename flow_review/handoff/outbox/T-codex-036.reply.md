Files created under `C:/Tradelatest-codex-clone/`:

- `tests/flow_review/test_frb_075.py`
- `tests/flow_review/test_frb_078.py`
- `tests/flow_review/test_frb_079.py`
- `tests/flow_review/test_frb_084.py`
- `tests/flow_review/test_frb_085.py`
- `tests/flow_review/test_frb_086.py`
- `tests/flow_review/test_frb_089.py`
- `tests/flow_review/test_frb_092.py`

Final `--runxfail` results follow. Every node below has the prefix `tests/flow_review/`.

| Row | Verdict | Node ID | Result and reason |
|---|---|---|---|
| FRB-075 | CONFIRMED | `test_frb_075.py::test_registered_rulepack_detaches_nested_caller_params` | FAILED: caller mutation changes registered rulepack hash. |
| FRB-078 | CONFIRMED | `test_frb_078.py::test_evaluate_rejects_nan_geometry[risk]` | FAILED: DID NOT RAISE ValueError. |
| FRB-078 | CONFIRMED | `test_frb_078.py::test_evaluate_rejects_nan_geometry[tp_multiple]` | FAILED: DID NOT RAISE ValueError. |
| FRB-079 | FALSE ALARM | `test_frb_079.py::test_net_return_and_signed_mae_meet_p2_comparison_contract` | PASSED: rounding and signed MAE satisfy the documented P2 comparison convention. |
| FRB-084 | CONFIRMED | `test_frb_084.py::test_project_trade_rejects_nan_geometry[entry_raw]` | FAILED: NaN geometry produces an episode with no skip reason. |
| FRB-084 | CONFIRMED | `test_frb_084.py::test_project_trade_rejects_nan_geometry[sl]` | FAILED: NaN geometry produces an episode with no skip reason. |
| FRB-085 | CONFIRMED | `test_frb_085.py::test_nan_advisory_index_does_not_raise_outside_projector` | FAILED: `ValueError: cannot convert float NaN to integer`. |
| FRB-086 | CONFIRMED | `test_frb_086.py::test_parity_accepts_direction_normalized_by_projector` | FAILED: parity reports `failed: ['direction']`. |
| FRB-089 | CONFIRMED | `test_frb_089.py::test_partial_path_oracle_does_not_claim_parity_executable` | FAILED: MFE-only oracle advertises executable path parity. |
| FRB-092 | CONFIRMED | `test_frb_092.py::test_label_join_does_not_replace_first_duplicate_id_label` | FAILED: `['TIMEOUT', 'TIMEOUT']` replaces expected `['TP_HIT', 'TIMEOUT']`. |

Normal group run: **1 passed, 9 xfailed**; no unexpected passes.

Rows without manufactured xfails:

| Row | Verdict | Source-grounded reason |
|---|---|---|
| FRB-076 | INSUFFICIENT EVIDENCE | `schema.py` uses zero for absent TP, but no required missing-value representation was established. |
| FRB-082 | INSUFFICIENT EVIDENCE | `builder.py` documents `.index` as an input prerequisite; mandatory rejection of indexless objects was not established. |
| FRB-087 | INSUFFICIENT EVIDENCE | `entry_geometry_parity` documents join validation; mandatory TP comparison remains unspecified. |
| FRB-093 | INSUFFICIENT EVIDENCE | `query_hash()` explicitly hashes ordered selection operations, without promising evaluator-configuration identity. |
| FRB-031 | INSUFFICIENT EVIDENCE | `certify.py` explicitly implements shadow XAUUSD certification; generic instrument/timeframe support was not established. |
| FRB-034 | INSUFFICIENT EVIDENCE | Record names undergo hash validation; mandatory agreement with an additionally supplied snapshot was not established. |
| FRB-037 | INSUFFICIENT EVIDENCE | Hash derivation contradicts the broad docstring wording, but an independently violated behavioral contract was not established. |

Scope notes: spine projection is offline-only. NaN tests establish malformed-input handling gaps, without claiming normal ledgers emit NaNs. No active-config DORMANT classification was established. FRB-027 and FRB-028 were not tested.

Rerun commands, from this clone:

```powershell
$env:PYTHONPATH = 'C:/Tradelatest-codex-clone/src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$ids = '075','078','079','084','085','086','089','092'
foreach ($id in $ids) {
    & D:/Tradelatest/venv/Scripts/python.exe -m pytest -q `
      --confcutdir=tests/flow_review -p no:cacheprovider --runxfail `
      "--basetemp=tests/flow_review/.tmp_t036_$id_$([guid]::NewGuid().ToString('N'))" `
      "tests/flow_review/test_frb_$id.py"
}
$files = $ids | ForEach-Object { "tests/flow_review/test_frb_$_.py" }
& D:/Tradelatest/venv/Scripts/python.exe -m pytest -q -rx `
  --confcutdir=tests/flow_review -p no:cacheprovider `
  "--basetemp=tests/flow_review/.tmp_t036_marked_$([guid]::NewGuid().ToString('N'))" `
  @files
```

No commits, production edits, or writes to `D:/Tradelatest`.

```text
CURRENT_TASK: T-codex-036 — GROUP 8f tests only, complete.
NEXT_10_STEPS: Queue not advanced; this task authorizes only GROUP 8f.
CONTEXT_DELTA: Eight test files; seven confirmed rows, one false alarm, seven insufficient-evidence rows. Normal run: 1 passed, 9 xfailed.
FOR_NEXT_MODEL: Claude — independently rerun tests and adjudicate tracker imports.
PROMPT_FOR_NEXT_MODEL: Review the eight listed files in the standalone clone. Reproduce each confirmed failure under --runxfail and verify its stated reason. Do not import FRB-079 as a defect. Review the seven insufficient-evidence dispositions before proposing contracts. No fixes are authorized.
CONFIRMATION: YES — Codex test-lane execution explicitly authorized by the user.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone and re-ran each file with --runxfail on the D tree (failures match; the 4 passing probes FRB-072/079/130/135 match the FALSE ALARM claims); failing files normally: 74 xfailed (strict). Per-row nodeids: flow_review/handoff/codex_results_t030-036.json
