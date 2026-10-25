Created:

- `tests/flow_review/test_frd_010.py`
- `tests/flow_review/test_frd_011.py`
- `tests/flow_review/test_frd_007.py`
- `tests/flow_review/test_frd_012.py`
- `tests/flow_review/test_frd_008.py`

All node IDs below are prefixed with `tests/flow_review/`.

| Node ID | Under `--runxfail` | Failure reason |
|---|---|---|
| `test_frd_010.py::test_unparseable_spine_prevents_closure` | FAIL | Malformed declared file silently omitted; closure remains True. Dormant today: existing spine parses. |
| `test_frd_011.py::test_missing_declared_spine_prevents_closure` | FAIL | Closure True with 16 scanned versus 17 declared modules. Existing declarations all exist. |
| `test_frd_007.py::test_rendered_next_step_matches_implemented_plans` | FAIL | Next step says RECERTIFIED PLAN-001 while table says IMPLEMENTED. |
| `test_frd_012.py::test_scan_narrative_matches_plan_status[provenance]` | FAIL | Provenance says PLAN-001 RECERTIFIED while plan says IMPLEMENTED. |
| `test_frd_012.py::test_scan_narrative_matches_plan_status[FND-CL-002]` | FAIL | Finding says PLAN-001 RECERTIFIED / PLAN-002 REVISED while both plans say IMPLEMENTED. |
| `test_frd_008.py::test_surplus_matches_implemented_how_keys` | FAIL | DS-004 says PROVEN_NOT_IMPLEMENTED for keys covered by IMPLEMENTED plans. |

Normal run: **6 strict XFAIL**, exit 0.

```text
CURRENT_TASK: T-codex-004 — Tier D tests only; completed all five rows.
NEXT_10_STEPS: Stop after these five rows, as instructed.
CONTEXT_DELTA: FRD-010, FRD-011, FRD-007, FRD-012, FRD-008 CONFIRMED.
  Six nodes fail under --runxfail for the stated reasons.
  All six report strict XFAIL normally.
  Commit SHAs: none; commits prohibited by user.
  Used local Python 3.14.64 with pytest 9.0.3.
  No writes to D:/Tradelatest or .git.
FOR_NEXT_MODEL: Claude — cross-check tests and failure reasons.
PROMPT_FOR_NEXT_MODEL: From this clone, rerun each created test with:
  python -B -m pytest -q --confcutdir=tests/flow_review
  -p no:cacheprovider --basetemp=<fresh-directory-inside-clone>
  --runxfail <test-path>
  Repeat without --runxfail to verify strict XFAIL.
  Set PYTHONDONTWRITEBYTECODE=1. Do not implement fixes.
CONFIRMATION: YES — Codex test lane D; tests only.
```

STATUS: DONE
checked: 2026-10-24 tracker imported the failing tests from the clone into the D tree and re-ran each with --runxfail (failures match the reply; passing probes match the FALSE ALARM / INSUFFICIENT EVIDENCE claims); failing files normally: 63 xfailed (strict).
