# EPIC-86 coverage audit — 2026-10-24 (snapshot; lanes were still writing while this ran)

Audit date: 2026-10-24. Coverage page: https://claude.ai/artifact/GHzkieeL3hfEtvUsr5XYwP — **artifact version 6** (includes the Audit section; regenerate with `flow_review/gen_coverage_report.py`, republish on every audit).

Auditor: independent, read-only on `src/`, `tests/`, lane files. Every number below was recomputed from
`flows.json`, `functions.json`, `coverage.json`, `ledger*.jsonl`, `bugs*.jsonl`, `packets/`, and by re-running the tests.
Generator: `flow_review/gen_coverage_report.py` (writes `coverage_report.html` + `coverage_stats.json`).

## 1. Denominator — VERIFIED
- 8,653 functions in `functions.json`; 1,716 flows; **every function is homed in exactly one flow** (0 duplicates, 0 unhomed, 0 homed-but-unknown).
- Per-tier flows / functions / trivial match `coverage.json` exactly: A 323/1,730/446, B 460/2,319/557, C 240/1,271/341, D 693/3,333/608. Non-trivial: A 1,284, B 1,762, C 930, D 2,725 (= 6,701).
- Ledgers: 1,716 flows, each in exactly one **lane** ledger (A→`ledger.jsonl`, B→`ledger_B`, C→`ledger_C`, D→`ledger_D`); none missing, none unknown, root/tier/function-count fields match `flows.json`.
- **Hazard H1:** `ledger.jsonl` still carries 1,393 stale B/C/D rows (all PENDING) that duplicate `ledger_B/C/D`. Any consumer that reads only `ledger.jsonl` under-reports B/C/D. My generator takes later files over earlier ones; `gen_ledger.py` should stop emitting B/C/D rows.

## 2. Flow status (ledger claims, by tier)
| Tier | Flows | PENDING | PACKET_ISSUED | CROSSCHECKED | TESTED | SKIPPED_TRIVIAL |
|---|---|---|---|---|---|---|
| A | 323 | 218 | 48 | 33 | 6 | 18 |
| B | 460 | 357 | 54 | 18 | 0 | 31 |
| C | 240 | 0 | 208 | 18 | 0 | 14 |
| D | 693 | 652 | 22 | 3 | 0 | 16 |

Reviewed (non-trivial functions in CROSSCHECKED/TESTED flows) / non-trivial mapped: **A 201/1,284 (15.7%), B 90/1,762 (5.1%), C 87/930 (9.4%), D 15/2,725 (0.6%) — total 393/6,701 (5.9%)**, in 82 of 1,112 files. Tier A is an upper bound (A-0263 was reviewed "part 3 only" but counts in full). Per tier×package: `coverage_stats.json` / `coverage_report.html`.

## 3. Status honesty
- 0 flows are GROK_DONE. Nothing is counted as reviewed unless the ledger says CROSSCHECKED/TESTED.
- **UNVERIFIED — Grok replies:** no Grok reply text is stored anywhere in `flow_review/`. `gen_ledger.py` hard-codes `REPLIED = {A_batch0, A_batch1: CROSSCHECKED}`. I cannot independently confirm any reply was received; I can only confirm a packet exists and bug rows exist.
- 15 CROSSCHECKED/TESTED flows fail the "packet + bug row or explicit no-findings note" rule: A-0007, A-0011, A-0018, A-0022, A-0023, A-0068, A-0069, A-0072, A-0256, A-0257, C-0098, C-0105 have **no bug rows and no "no findings" note** (a clean review is indistinguishable from a skipped one); A-0263, A-0311, A-0312 cite packet `pilot*`, which is `flow_review/pilot/PILOT-*.txt`, not `packets/`.
- **C: 208 flows are PACKET_ISSUED in bulk** (C_batch04..37 generated) and 256 PACKET_ISSUED rows (A/C) have no `issued` date, so the >1-day-without-reply rule cannot be evaluated. Only 76 rows carry a date (73 on 10-24, 3 on 10-23: none older than a day). "Issued" here means a packet file exists; there is no evidence it was pasted to Grok.
- **Bug-row flow keys that match no flow** (so no ledger row can link to them): `A-0263#3` (FR-008..013), `A-0263 (found via Codex replay, not Grok)` (FR-014), `A-0312/A-0263` (FR-006b), `A-0001/A-0005` (FR-031), `A-0254/A-0255`. They are reachable only via the ledger row's `bugs` list.

## 4. Claims
Bug rows: 166 (A 60, B 40, C 52, D 14), 0 id collisions across `bugs*.jsonl`, 0 cited source files missing.

**Tests re-run** (`--runxfail`, venv, 2026-10-24):
| Row | Result | Matches claim? |
|---|---|---|
| FR-002, 005, 006, 006b, 007, 008, 009, 012 (2 tests), 016, 018, 019, 021, 023, 024 | pass | yes (FIXED) |
| FR-020, FR-022 | fail | yes (CONFIRMED, awaiting approval) |
| **FR-001** | **fails** under `--runxfail` | **No.** Row says FIXED / valid regression guard. The test's fixture passes legacy `swing_high/swing_low` prices; since the FR-002 fix S5 reads `last_swing_*_price`, so the control returns NO_TRADE and the assertion "fixture must reach the regime guard" fails — for a reason unrelated to FR-001. It stays green only because of `xfail(strict=True)`. The FR-001 fix is **unverified** by a passing non-xfail test. |
| **FR-014** | **times out** (hard 420 s cap in the test, `replay_probe --no-fr014-stub`; failed alone, 424 s) | **Not reproduced.** Row says FIXED + committed b2af90b7 (the commit exists on `semanticos_impl`). UNVERIFIED here; FR-009/006b/002b needed 500–800 s for the same replay. |

- FIXED rows with a commit on `semanticos_impl`: FR-005/007/012 (73c07119), 008 (abea7607), 016 (589e9633), 018 (f6117a9c), 019 (942bee3d), 021 (c37cf235), 023/024 (a65e0d62), 002/006/006b/009/014 (27c7da00 / b2af90b7 via 7355bd7f). **FR-015** is "FIXED in working tree (F-122)" with **no `test_fr_015.py`** and no FR-015 commit — unverified. FR-001 likewise has no dedicated commit.
- **CONFIRMED without a failing test file (not "confirmed" by the epic's own rule):** Tier A FR-025/026/027/034/037/041/053/054/055/057/058 (CONFIRMED DEFECT; FR-025/026 cite "grok test 1/2" that are not files), and **all B/C/D CONFIRMED DEFECT rows**: B 12, C 42, D 5 rows with category CONFIRMED DEFECT. CONFIRMED-verdict rows in B/C/D = 81 (B 27, C 43, D 11); none has a `codex_test` yet. They are source-checked claims, not test-proven. DOCUMENTATION GAP / DEFENSE-IN-DEPTH / DORMANT rows legitimately have no test.
- Inconsistent rows: FR-007 and FR-012 are verdict CONFIRMED but close category INSUFFICIENT EVIDENCE (and FIXED); FR-001 is verdict "FALSE ALARM (already fixed)" with close category CONFIRMED DEFECT.
- **FALSE ALARM spot-check against current source (Tier A, 4 rows; B/C/D: FALSE ALARM rows exist (B 9, C 2, D 1) but I sampled only Tier A this pass — UNVERIFIED for B/C/D):**
  FR-030 (`market_router.py:66` `cfg["symbol_map"]` KeyError is a fail-closed raise) holds; FR-032 (`production_config.py:449` is the sole production `ConfigBuilder.build` caller and passes `PRODUCTION_MERGED` + its own note) holds; FR-033 (`validate_divergence` only called from `__main__` demo, `config_builder.py:271`) holds; FR-035 (`ConfigKeyMissingError.__init__` takes `Iterable[str]`, `strict_config.py:47-50`; existing callers pass lists) holds. **FR-003** is weaker: its own source_check says the adapter side was "NOT checked", yet verdict is FALSE ALARM (close category INSUFFICIENT EVIDENCE) — treat as open.

## 5. Cross-lane hazards
- H1 above (duplicate stale rows in `ledger.jsonl`).
- Bug-id namespaces are disjoint (FR-, FRB-, FRC-, FRD-): no collisions. Tier A's FR numbers run to FR-059 in `bugs.jsonl` while Codex lane files still use `FR-0xx` test names.
- `coverage_report.html` was previously generated by a scratchpad script that counted function-name substrings in pilot text and treated whole batches as reviewed; replaced by `gen_coverage_report.py` (flow-status-based, non-trivial only).
- Working tree: lanes were committing/writing `flow_review/` during this audit; numbers are a snapshot and will move. Untracked at audit time: `coverage_report.html`, `coverage_stats.json`, `gen_coverage_report.py`, this file (mine); the other lanes' new ledgers/packets/handoff files were not touched by me.

## 6. Could not verify
Grok reply content/receipt; whether any packet was actually delivered; FR-014 and FR-001 fixes; FR-015 fix; B/C/D FALSE ALARM rows; effect of fixes beyond the one-test-per-row scope; the 81 B/C/D CONFIRMED claims (no tests exist yet).

## 7. Handoff folder (`flow_review/handoff/`)
- 62 task files / 52 task ids: 4 codex + 58 grok files. Replies: **2** (`T-codex-001` BLOCKED, `T-grok-001` CHECKED); 50 ids QUEUED.
- `T-grok-001` (D_batch00 → flows D-0273/0275/0277): reply exists, carries `checked: 2026-10-24`, 14 bug rows FRD-001..014 (origin `T-grok-001`) and the three flows are CROSSCHECKED in `ledger_D.jsonl`. Consistent; the ledger shows issue date 2026-10-23, a day before the task file was created (2026-10-24) — minor date mismatch.
- `T-codex-001` replied BLOCKED (git `ORIG_HEAD.lock` permission denied, could not merge target b90a1c33, no tests written). `status.py` reports it as "REPLIED (BLOCKED)", correctly not counted as done; consequence: Tier C has 43 CONFIRMED rows and no tests.
- **Defect — task-id collisions:** 9 ids are used by 2–3 different task files (T-grok-013/014/015/016/017/022/027 = Tier A batch + Tier C batch; 040 = B+C; 041 = A+B+C) and each pair shares ONE `reply_to` path. One reply file would mark every sharing task REPLIED/CHECKED in `status.py` (it keys on id), so a reply to one batch would hide that the other is unanswered. Ids must be unique per task.
- Reviewed-before-checked rule: no flow is counted reviewed from a reply that lacks `checked:`; the only reply present is checked. But CROSSCHECKED flows in A (33), B (18), C (18) predate the folder and have **no reply artifact** (manual paste); their reply receipt stays UNVERIFIED.
- `status.py` treats any `^checked:` line as CHECKED; it does not verify the cross-check actually produced bug rows or ledger updates (done by hand above).

## 8. Codex lane re-verification (2026-10-24, later pass)
- Codex replies exist for T-codex-001/002/003, all `STATUS: BLOCKED` only because `.git` is read-only for Codex (`index.lock` denied); tests were written. The tracker imports them and commits (Tier C: 8ce29964).
- I re-ran everything in the D tree with `--runxfail`: **68 fail** (Tier C 33, Tier B 29, Tier A 6 = FR-037/041/053/054/055/058), matching the claims exactly; normal run: 68 xfailed (strict). I read failure messages for 6 (FRC-003, FRC-014, FRB-040, FRC-049, FR-054, FRC-032): they fail on an assertion consistent with the claim, but I did not adjudicate each test's logic (FR-001 shows a test can fail for the wrong reason).
- CONFIRMED rows still without a test file: B 16 (incl. FRB-024, a CONFIRMED DEFECT), C 11 (FRC-006/009/010/018/020/021/028/038/048/051), D 11 (T-codex-004 queued), Tier A FR-025/026/027/034/057. FR-057 and FR-059 files were never imported.
- Artifact republished with these figures (version 6).

## 9. Refresh (2026-10-24, third pass; artifact version 7)
- **Ledger snapshot:** A 75 CROSSCHECKED + 12 TESTED (was 33+6); B 18 CROSSCHECKED; C 18 TESTED; D 3 CROSSCHECKED. Reviewed non-trivial functions: A 420/1,284, B 90/1,762, C 87/930, D 15/2,725. 251 bug rows, 0 id collisions. No flow is CROSSCHECKED/TESTED from a Grok task whose reply lacks `checked:`; 9 Grok replies (T-grok-042..048, 056, 057 = Tier B batches etc.) are REPLIED but not yet cross-checked and correctly not counted.
- **Previously committed Codex tests** (B/C/A): re-run, 68 fail with `--runxfail`, unchanged.
- **New Codex tests (T-codex-004..010), untracked in the D tree:** 64 files / 80 cases. With `--runxfail` 63 fail and 17 pass; normal run 63 xfailed + 17 passed (the passing ones are characterization tests with no xfail). By row: 49 rows fail (33 CONFIRMED, 16 UNSURE), 15 rows pass.
- **Discrepancies:** (1) FR-108 and FR-135 are CONFIRMED DEFECT rows whose own Codex test passes, and Codex's reply calls them non-defects; the bug rows are stale until the tracker adjudicates. (2) 16 UNSURE rows have a failing test but are not upgraded. (3) The 64 test files are untracked, so no commit backs them yet; no Tier D test is committed. (4) Codex 006/009/010 report running in `C:/Tradelatest-codex-clone`, not the D tree; I re-ran the files only in the D tree. (5) I did not read each new test's logic or compare per-reply counts to my run, so wrong-reason failures are possible (see FR-001).
- **UNVERIFIED unchanged:** receipt of pre-handoff Grok replies; FR-001/014/015 fixes; B/C/D FALSE ALARM rows.

## 10. Audit 2026-10-26 (402 stubs, full test re-run) — artifact version 8
Audit date: 2026-10-26. Artifact: https://claude.ai/artifact/GHzkieeL3hfEtvUsr5XYwP, **version 8**.
- **Grok balance exhausted (HTTP 402):** 202 stub replies (318 B) were moved to `handoff/outbox/_402_stubs/`. Of 247 Grok tasks (A 45, B 69, C 35, D 98): 68 checked, 2 replied-unchecked (Tier B), 177 pending/no reply (A 22, B 54, C 4, D 97). Pending tasks count as NOT reviewed.
- **Finding:** 25 of the 202 moved files (T-grok-013..037, Tier C) were genuine cross-checked replies, committed at HEAD (11–18 KB, no 402 text), that the 402 re-runs had overwritten with stubs. I told the coordinating session; by this pass they are back in `outbox/` (Tier C: 31 checked, 4 pending). Genuine total = 68 checked + 2 unchecked.
- **Ledger check:** every ledger flow marked CROSSCHECKED/TESTED whose packet has a Grok task is backed by a CHECKED, non-stub reply (A 138, B 78, C 186, D 3 flows); 0 violations. The rest are manual/pilot batches with no Grok task (A batches 0–5 + pilot, B batches 1–3, C batches 1–3). **Anomaly:** A-0320 is CROSSCHECKED with bugs FR-205/206/207 but `reviewable:false` and no packet (all functions trivial) — unexplained.
- **Coverage (non-trivial functions in CROSSCHECKED/TESTED flows):** A 787/1,284, B 405/1,762, C 843/930, D 15/2,725. Flow status: A 147 CC + 31 T, B 88 CC + 8 T, C 125 CC + 79 T, D 3 CC.
- **Test re-run (`--runxfail`, all `test_fr*_*.py` except the 7 slow replay files, 117 s):** 278 cases, 241 fail, 37 pass; by bug row 192 fail, 34 pass. Fail by tier: A 54, B 58, C 70, D 10. Passing rows: 11 are FIXED Tier A rows (expected), 18 are characterization tests, and **5 contradict a CONFIRMED verdict: FR-108, FR-135, FRB-072, FRB-135, FRC-104** (test passes; row still CONFIRMED). 30 rows with failing tests are still UNSURE. The slow replay files (FR-001/002/002b/006b/008/009/014) were not re-run this pass (previous results stand: FR-001 stale, FR-014 timeout).
- **CONFIRMED rows without a running test:** of 472 CONFIRMED-verdict rows, 178 have a test that ran; CONFIRMED-DEFECT rows with none: C 185, A 28, B 8, D 3.
- **Handoff:** task-id collisions are gone. Remaining discrepancy: Tier C is far ahead of its Codex coverage (185 confirmed defects with no test).
