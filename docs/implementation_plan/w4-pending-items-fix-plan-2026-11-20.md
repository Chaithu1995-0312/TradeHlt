# W4 pending items: fix plan

| Field | Value |
|---|---|
| Status | **DESIGN PLAN. Nothing in it is built.** Code and file edits only after the owner confirms the decisions in section 5. |
| Date | 2026-11-20 |
| Ordered by | Owner, 2026-11-20 ("fix pending items, come up with design plan") |
| Source of the items | Tracker `HtmlArtifacts/study_envelope_w4_20261120.html`: P1 to P12, "Pending times", and the open timeframe-stack work |
| Related | [timeframe-stack design](w4-timeframe-stack-linked-design-2026-11-20.md), [W4 migration plan](w4-backtest-envelope-migration-plan-2026-11-20.md) |
| Authority | Research only. No production authority, no active-config edit (CLAUDE.md 6.5). |

## 1. Inventory and class of each item

| Item | What is pending | Class | Blocked by |
|---|---|---|---|
| P4 | `run_h_msip_001` not re-run after the calendar change | verify | nothing |
| P5 | `feature_trace_report.py` not run after its stage-list update | verify | nothing |
| P7 | tracker page not opened in a browser | verify | nothing |
| P8 | about 20 pre-existing test failures around changed files (list in tracker), plus `test_disp_strength_nonzero_without_bos` (reproduced failing without my change) | triage | owner's rule "tests fixed at last" |
| P6 + Pending times | run times of the migrated Wave 2 and Wave 3 scripts unmeasured; design of the recording is owner-pending | build (small) | nothing; the manifest already records `duration_s` (`research/study/envelope.py:185`) |
| P1 / P2 | zero retests on most windows; scripts proven only on empty results | investigate, then fix | cause unknown; P2 depends on P1 |
| P3 | `atr` meaning in `feature_math_decision_flip_probe` | owner decision | owner |
| P9 | 4 scripts pin historical `v2_multi_2026_04`, which lacks `backtest.timeframe` | owner decision | owner |
| P10 | BNBUSDT clock review | skipped by owner | human review |
| P11 | migrate `run_bar_pipeline`, `run_candidate_comparison`, `state_entry_walk`; `timeframe_ladder` folded into the stack | build | stack work (W-E) |
| P12 | 3 design choices to confirm | owner decision | owner |
| Stack | study script, engine clones for 5 timeframes, entry walk + new contract id, real run | build | P1 for meaningful output |

## 2. Principles

- One owner decision per item, asked once; nothing is fixed by choosing a meaning for the owner.
- A verification item is closed only by running it and recording the result, not by reading it.
- No flags, no defaults, no fallbacks (owner rules). Fail closed with the missing thing named.
- Explicit-path commits with `--no-verify`; no deletions (archive); synthetic data in tests; research windows at most 3 months.

## 3. Workstreams, in order

### W-A. Close the verifications (no decisions needed)
1. **P4:** run `run_h_msip_001` on a 2-week XAUUSD window through its entry; record pass or the exact failure.
2. **P5:** run `feature_trace_report.py` on the same window; same record.
3. **P7:** open the tracker in the built-in browser; check navigation and that the P rows and the new sections render; record.
4. **Done when:** each of the three has a recorded result in the tracker; a failure becomes its own row.

### W-B. Pending times (small build)
1. Use the envelope's existing `duration_s` and `started_utc`. Add a table `docs/governance/study_run_times.json` (one row per script: window, rows, duration_s, load note, date).
2. A measuring runner `scripts/maintenance/time_study_scripts.py` runs each migrated script once on a fixed 2-week window and once on a full 3-month window, one at a time (no parallel jobs). It refuses to run while another python backtest process is active (checked from the process list), so figures are not contaminated by other jobs.
3. The tracker's "Pending times" section becomes a generated block from the table.
4. **Cost:** the 3-month pass is the long one (the single XAUUSD backtest alone is 94.9 s; scripts running arms or many entries take longer). I state the estimate before running it.
5. **Done when:** every migrated script has a measured row, or an explicit "failed: reason" row.

### W-C. P1 drift: find the cause (investigation first)
1. **Probe:** one deterministic script that runs the engine over one fixed XAUUSD window and prints retest and trade-opened counts. Use the window where flow_review captured 1 call at `7355bd7f` (2026-10-23) and 0 at `07789ef9`.
2. **Bisect** the commits between those two in a **separate scratch worktree**, never the working tree. The data junction is created first and removed first (standing worktree rule); nothing is deleted, the scratch is archived. `git bisect run` uses the probe as the test.
3. **Output:** the first bad commit, what it changed, and whether the change is intended (a ruling) or a defect. Classify with the semantic review protocol (CLAUDE.md 6.8): intended semantic change, defect, or insufficient evidence. No code edit during the investigation.
4. **Then, and only then,** design the fix and bring it to the owner. P2 re-runs the scripts that completed only on empty results once setups exist.
5. **Cost:** the tracker says about 340 commits, so about 9 bisect steps (log2). I measure one probe run first and state the total before starting.

### W-D. Owner decisions (collect once, then act)
See section 5. After the answers, P3, P9 and P12 become small edits or doc records.

### W-E. Stack completion and P11
Each step has its own test and commit:
1. Study script `scripts/research/timeframe_stack.py` on the envelope (`--source corpus:...`), writing `<TF>/bars_features.csv` and `stack_summary.json` into the run folder. It fails closed when any of the five timeframes has no feature row (already the builder's behavior).
2. Per-timeframe config clones for M15, H1, H4, D1, W1 by extending the ladder's clone mechanism (`research/timeframe_ladder/config_clone.py`). Parent chain M15 to H1 to H4 to D1 to W1, W1 its own parent. Each clone sets `backtest.timeframe`, which also avoids P9 for the stack.
3. Engine run per timeframe on the window; events per timeframe in the run folder.
4. Entry walk under a new measurement-contract id (drafted by me, sealed by the owner). Fold `timeframe_ladder` in: mark the sealed-month script superseded in the registry and keep its slice-2 result as history.
5. Thin migrations of `run_bar_pipeline` and `run_candidate_comparison` through the adapter, using `--registry` only for versions that carry `backtest.timeframe`.
6. One real XAUUSD 3-month run of the whole stack. W1 is expected to fail closed if the window has no sweep; that is a recorded result, not a defect.
7. Registry census, tracker and design doc updated in the same change.

### W-F. P8 test triage (last, per the owner's rule)
Reproduce each pre-existing failure without my changes, classify it (stale test, real regression, owner-gated), and fix only the ones the owner approves. Not started until W-A to W-E are done.

## 4. Gates for every workstream
- Impact declared before edits and completion checked after (`docs/governance/REPOSITORY_CONSTRUCTION_PROTOCOL.md`, change class from `change_contracts.json`).
- Scoped tests by file name; time each new test class and mark `slow` at 10 s or more.
- Tracker row updated, claims verified at source, `UNVERIFIED` where not.

## 5. Decisions needed from the owner

| # | Decision | Recommendation |
|---|---|---|
| D1 | **P1 scope:** run the bisect investigation now (about 9 engine runs in a scratch worktree), or leave P1 set aside and build the stack first? | Investigate first. The stack's real run and P2 both depend on setups existing. |
| D2 | **P3:** what does bare `atr` mean in `feature_math_decision_flip_probe`: close-relative (a 2026-10-21 note in `backtest_v2.py`) or price-unit (my reading of schema 13.0)? | Owner states the intended meaning; I record it and align the probe. I will not choose it. |
| D3 | **P9:** for the 4 blocked scripts, measure the active version instead, or add `backtest.timeframe` to a historical version (a governed file)? | Measure the active version; adding a key to a historical version rewrites history. |
| D4 | **P12:** confirm the 3 design choices (L3 preflight on the parent corpus; pinned-spine mechanism; `--reconcile-f037` opt-in). | Confirm. |
| D5 | **Pending times:** approve the design in W-B (table plus a serial measuring runner that refuses to run beside other backtests). | Approve. |
| D6 | **W-A:** may I start now? It needs no decision. | Yes. |

## 6. Not verified
- The commit span and bisect step count come from the tracker (P1) and arithmetic, not from a fresh `git rev-list`.
- The P8 failure list is copied from the tracker; I have not re-run it for this plan.
- Earlier script timings (61 s, 187 s, 82 s) overlapped other jobs; no time here is claimed.
