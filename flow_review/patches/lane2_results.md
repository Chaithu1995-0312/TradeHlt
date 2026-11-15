# EPIC-86 test lane 2: e519ab25

Scope: tests only. Worktree `C:/Tradelatest-wt-fr86-codex2`, branch `lane/fr86-codex2`.
Interpreter: `D:/Tradelatest/venv/Scripts/python.exe` (reported prefix `D:/Tradelatest/venv`).
No source/configuration edits or proposed source patches. Corpus copied without overwrites;
no market replay or full-corpus computation was needed for these probes. Models were not used.

## Method and limitations

The original FR-001/FR-005 tests and shared conftest/replay_probe were retrieved from
`lane/fr86-codex`. Running the original tests with `--runxfail` produced two setup
ERRORs (new required strategy configuration keys), not defect confirmations.
The reused conftest now merges active strategy configuration before its original
test overrides. FR-005's assertion is unchanged. FR-001 was rebased to current swing
price keys, zone context and numeric regime values; obsolete string TRENDING is no
longer accepted. Passing probes remain present but untracked, as instructed.

FR-003 invokes the real StrategyBacktester adapter, then the real S5 strategy:
old zone_strength/rejection_wick keys are absent, but they are no longer consumed.
Current zone bounds and directional rejection flags independently increase confidence.
This is a stale-input allegation, not a dead-input defect on this tree.

FR-012 and FR-013 execute exact, unmodified AST statement blocks from
BacktestRunner.run's post-TRADE_OPENED drift gates. They control the surrounding
runner collaborators and do not claim end-to-end runner/replay coverage. FR-012
injects failures into a real FeatureMonitor instance, separately at update and
detect_drift_severity; the logging collaborator records the invoked level even
though the shared conftest disables process logging.

FR-013's configuration declares drift_cooldown_candles=10, with no inclusive/exclusive
definition. The source calls the gate a post-HARD-drift pause. The controlled N=3
measurement observes trigger veto plus three later eligible trade-open attempts.
The decrement is inside TRADE_OPENED, so this is not evidence of N+1 consecutive
market bars. No established N-bars-total contract was found: INSUFFICIENT.

## Reproduction

Run from this worktree, with PYTHONPATH set to its src directory:

```text
D:/Tradelatest/venv/Scripts/python.exe -B -m pytest --confcutdir=tests/flow_review -p no:cacheprovider --runxfail -v tests/flow_review/test_fr_001.py tests/flow_review/test_fr_003.py tests/flow_review/test_fr_005.py tests/flow_review/test_fr_007.py tests/flow_review/test_fr_012.py tests/flow_review/test_fr_013.py
```

Observed unmasked result:

```text
tests/flow_review/test_fr_001.py::test_producer_upper_tercile_matches_legacy_trend_veto PASSED
tests/flow_review/test_fr_003.py::test_current_adapter_supplies_reachable_grid_confirmations PASSED
tests/flow_review/test_fr_005.py::test_tiny_macd_z_does_not_saturate_raw_floor FAILED
tests/flow_review/test_fr_007.py::test_cross_uses_adjacent_bar_after_session_rejection FAILED
tests/flow_review/test_fr_012.py::test_monitor_exception_is_visible_or_fails_closed[update] FAILED
tests/flow_review/test_fr_012.py::test_monitor_exception_is_visible_or_fails_closed[detect_drift_severity] FAILED
tests/flow_review/test_fr_013.py::test_measure_trigger_plus_configured_post_drift_attempts PASSED
4 failed, 3 passed in 4.55s
```

Failure evidence:

- FR-005 CONFIRMED: z=0.05, raw=0.000001 returns BUY, score=1.0 against macd_hist_min=0.00002.
- FR-007 CONFIRMED: skipped positive MACD observation is omitted; buffer [-1.0, 1.0]
  produces confidence 0.85 instead of adjacent-bar 0.70.
- FR-012 CONFIRMED: both injected RuntimeErrors call only log.debug; drift_veto=False,
  p5_veto=False. Mechanism belongs to the F-105 silent-except class, specifically
  the drift decision gate, not the optional end-of-run drift-summary enrichment.
- FR-001 FALSE ALARM / already fixed: numeric upper-tercile veto passes current inputs.
- FR-003 FALSE ALARM / already migrated: both replacement confirmations are reachable.
- FR-013 INSUFFICIENT: measured counting behavior alone does not establish wrongness.

Rerun without --runxfail: 3 passed, 4 xfailed in 5.25s (exit 0).
Only the three confirmed-defect files and their shared helpers are staged;
no passing/diagnostic test is committed.

The broader repository construction floor was started, then its verified owned
process tree was terminated before completion. It includes registry-seeding tests
that can write outside this lane's allowed directories. No green construction-floor
result is claimed. Final tracked diff is confined to tests/flow_review/ and
flow_review/patches/; src/ and configs/ match e519ab25.

---
SESSION LOG ENTRY
Date: 2026-10-23 (Asia/Calcutta)
Topic: EPIC-86 test lane 2
Decision/Output: Three confirmed issues; two false alarms; one insufficient-intent claim.
Belief Update / ROI / Goal: Ground the requested hypotheses on e519ab25; discard stale S5 claims; preserve failing evidence without fixes.
Open Questions: Inclusive/exclusive intended meaning of drift_cooldown_candles.
Next Step: Maintainer review of strict xfails; no source changes authorized in this lane.
---
