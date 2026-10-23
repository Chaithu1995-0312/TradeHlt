You are Codex, TEST LANE 4 of EPIC-86 (Tier B: research measurement + data_ingestion + identity). Tests only, no fixes.

SETUP (UPDATED 2026-10-24: the old worktree C:/Tradelatest-wt-fr86-codex2 keeps its git dir under D:/Tradelatest/.git,
which Codex cannot write -> "ORIG_HEAD.lock permission denied". Do NOT use it.)
- Work in the standalone clone C:/Tradelatest-codex-clone (own .git, writable; remote origin = D:/Tradelatest).
  git fetch origin && git switch -c lane/fr86-codex3 origin/semanticos_impl   (if the branch exists: git switch lane/fr86-codex3 && git merge --ff-only origin/semanticos_impl)
  Never reset/force. Commit tests there; the tracker fetches your branch from the clone to import them.
  Write the reply file in the clone's flow_review/handoff/outbox/ too and commit it (tests + reply in the same commit). The Tier B owner named BASE 75ef95ed, which is stale:
  re-test every claim on THIS tree; a row already fixed shows as PASS = FALSE ALARM (say "already fixed").
- Interpreter: D:/Tradelatest/venv/Scripts/python.exe. Rows: flow_review/bugs_B.jsonl (file:line, violated
  contract, source_check) - read each row before writing its test.

RULES
- Edit only tests/flow_review/ as NEW files tests/flow_review/test_frb_NNN.py (FRB, not FR). Never src/, configs/,
  bugs_B.jsonl, .env. Never delete, git clean, worktree remove, push, or git add -A.
- Use tmp_path / monkeypatch; no corpus or backtest runs; build tiny synthetic inputs.
- Exercise real production functions; no copied production logic; no source-text greps. Grok's drafts (in the Tier B
  session log) are hints only.
- CONFIRMED only if the test FAILS on this tree FOR THE STATED REASON (check the message). PASS = FALSE ALARM:
  report, do not commit. Failing tests are committed as @pytest.mark.xfail(strict=True, reason="FRB-NNN").
  Contract unestablished -> INSUFFICIENT EVIDENCE, no manufactured xfail.
- Commit --no-verify, own paths only, one commit per group:
  git commit --no-verify -m "EPIC-86: reproduce FRB-... [nolog]" -m "Co-Authored-By: Codex noreply@openai.com" -- <paths>

TASKS (High rows first inside each group)
GROUP 1 - research kernels (commit 1)
 FRB-009 reference_walker: direction other than 'long' must be rejected (not walked as short).
 FRB-010 reference_walker: inverted stop (long stop >= entry / short stop <= entry) must be rejected.
 FRB-011 reference_walker: trail_fraction=None must not TypeError and must equal a fixed-stop walk (multi_tp_walk accepts None).
 FRB-012 reference_walker: partial_fraction outside [0,1] and risk<=0 must be rejected consistently on both paths.
   (Contract for 009-012: reference_walker must match multi_tp_walk's validation.)
 FRB-002 forward_walk_oco: fill on the LAST supplied bar must mark to that bar's close, not TIMEOUT at 0R.
 FRB-016 multi_tp_walk: the TP1 bar must not loosen a policy-raised stop (tighten_only). Kernel API only; DORMANT in
   published arms - say so in the reply.
GROUP 2 - data_ingestion (commit 2)
 FRB-018 corpus_store.load(plausibility=True) on an own-identity file must run corpus_gate._plausibility
   (monkeypatch admit_csv_path / validate_dataset to isolate; assert the plausibility checks are invoked).
 FRB-023 AdmittedCorpus.canonical_data with a non-identity clock: '05/06/2024 10:15' must parse day-first like
   ohlcv_schema.parse_ohlcv_timestamp (DORMANT on ISO corpora - say so).
GROUP 3 - identity (commit 3)
 FRB-029 identity.certify.run_certification: a producer exception recorded in errors must not yield status PASS.
 FRB-033 identity.check._check_l3_event with no topology snapshot must be UNIDENTIFIED like _check_l3_occupancy.
   Note identity_check_event_series passes snapshots={}: the test must call the real entry points.
 FRB-040 IdentityQuery.at_l0 for a one-bar STATE_TRANSITION must not yield l3_event_series IDENTITY_INCOMPLETE.
DO NOT TEST: FRB-027, FRB-028 (certify resume shortcuts - need user intent).

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
and committed ones normally (expect strict XFAIL).

REPLY (section 3 block): per FRB row CONFIRMED / FALSE ALARM (already fixed?) / INSUFFICIENT EVIDENCE, nodeid,
pass/fail line + failure reason, 3 commit shas, rerun command. No src edits. Stop after these 11 rows.
