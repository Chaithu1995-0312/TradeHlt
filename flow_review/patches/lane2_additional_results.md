# EPIC-86 lane 2 — additional tasks 6–11

Review source: `e519ab251a28751a2466b8f58a1e52bd4bc4de9a`.
Continuation starts from test-only commit `26fa5fe4` on `lane/fr86-codex2`.
Worktree: `C:/Tradelatest-wt-fr86-codex2`.
Interpreter: `D:/Tradelatest/venv/Scripts/python.exe`.
Scope: FR-016, FR-018, FR-019, FR-021, FR-023, FR-024 only. No production fixes.

## Results and evidence boundaries

All six intended-behavior assertions fail on unchanged production code. Each test
is marked `pytest.mark.xfail(strict=True, reason="FR-NNN")`. All production functions
under test execute directly; only registry-path I/O and external integrity-event
emission are redirected. The existing shared conftest/replay_probe are reused.
No market replay, full-corpus run, or model copy was needed.

| FR | Verdict | Observed failure | Evidence boundary |
|---|---|---|---|
| 016 | CONFIRMED | direct OPEN LONG update at 120 returns TP1, pnl=5, status=TP1, SL=105; expected TP2, pnl=15 | BacktestRunner delegates through CRTBarDriver.process -> CRTEngine.process_candle -> advance_position. Intrabar OPEN gap input is staged to TP1=110; this scalar gap-through claim does not reach an OPEN trade on that route. The close-only branch passes candle.close=120 and reproduces it. Existing TP1 runners can receive TP2=120. This does not assert that intrabar staging is wrong, and does not test the declared runner-stop engine/ledger pricing gap. |
| 018 | CONFIRMED | requested router body_ratio_min=0.61 is reported as active 0.60, alongside requested production 0.65 | Real loaders and compare_surfaces run against two temporary registry documents, cloned from the active document with only the requested router profile changed. All checked-in FOREX profiles currently match, so no claim of an existing historical-output discrepancy. Real configs and ACTIVE_VERSION remain unchanged. |
| 019 | CONFIRMED | expiry reports retest_distance_abs=0 instead of 17 price units | Uses the supported engine_compatible native constructor profile and real constructor.step. The canonical retest geometry rejects depth=0.5 below min=1 before TTL fires at age=11 / limit=10. Adaptive price ceiling=17.5; tracked max depth=0.5. No unreachable accepted-retest example is used. |
| 021 | CONFIRMED | no UNBOUNDED_STATE event for nine dwells of 1 and one dwell of 20000 | Episodes are accumulated through real telemetry entry/end functions, then flush. The source comment promises the 20k anomaly fires reliably for n>=10; its p95 becomes 20000 and the offender masks itself. No alternative percentile convention is prescribed. |
| 023 | CONFIRMED | a five-bar reset-ended episode with candle TTL=10 records age_pct_of_threshold=0 and freshness_ratio=0; expected 50 and 0.5 | Runs real StateMachine.reset_to_range -> TelemetryCollector.on_reset with an explicitly active candle TTL and no hour TTL. Field comments define age/TTL and reserve zero for no active TTL. This is a diagnostics claim, not a trade-decision or performance claim. |
| 024 | CONFIRMED | real EXPANSION -> EXPIRED -> RANGE path closes candidate as RESET_OTHER | Runs constructor.step for both bars. The source reason is expansion_ttl_exceeded; terminal_reason_map.yaml explicitly classifies that reason as EXPIRED/EXPANSION_TTL. Test requires explicit expiry/TTL attribution without prescribing a new death-reason enum label. |

FR-019 fixture development initially stopped at a precondition: the production strict
profile rejected incomplete founding context before retest evaluation. That failure
was not treated as confirmation. The final probe explicitly selects the supported
engine_compatible profile and reaches the requested distance assertion through real
retest-before-expiry ordering.

## Run command

From the worktree, set PYTHONPATH to its src directory and repository root, then run:

```text
D:/Tradelatest/venv/Scripts/python.exe -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --runxfail -v --tb=short tests/flow_review/test_fr_016.py tests/flow_review/test_fr_018.py tests/flow_review/test_fr_019.py tests/flow_review/test_fr_021.py tests/flow_review/test_fr_023.py tests/flow_review/test_fr_024.py
```

Unmasked failure lines (each failed at the stated intended-behavior assertion):

```text
tests/flow_review/test_fr_016.py::test_open_trade_gap_through_tp2_closes_both_halves FAILED
tests/flow_review/test_fr_018.py::test_compare_surfaces_uses_requested_router_version FAILED
tests/flow_review/test_fr_019.py::test_expiry_retest_distance_uses_price_unit_ceiling FAILED
tests/flow_review/test_fr_021.py::test_ten_dwells_emit_unbounded_state_for_twenty_thousand_bar_outlier FAILED
tests/flow_review/test_fr_023.py::test_reset_preserves_age_fraction_when_expansion_ttl_is_active FAILED
tests/flow_review/test_fr_024.py::test_expansion_ttl_candidate_death_is_classified_as_expiry FAILED
```

Normal strict-xfail run: six XFAILs, exit 0. Only these six files, their input helper,
and this evidence note are included in the additional-task commit. Prior untracked
FR-001/003/013 probes remain untouched. No source patch proposed or applied.
No broader governance floor is claimed by this scoped continuation.

---
SESSION LOG ENTRY
Date: 2026-10-23 (Asia/Calcutta)
Topic: EPIC-86 lane 2 additional tasks 6–11
Decision/Output: Six assertion failures reproduce the requested claims; preserve as strict xfails.
Belief Update / ROI / Goal: Distinguish API defects and diagnostic errors from intrabar staging and declared pricing bases; ground all claims on e519ab25 without production changes.
Open Questions: No market-frequency or economic-impact claims established by these unit probes.
Next Step: Maintainer reviews committed tests; fixes remain outside this lane.
---
