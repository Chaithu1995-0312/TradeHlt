You are Codex, TEST LANE 3 of EPIC-86 (Tier C: control_plane + agent packages). Tests only, no fixes.

SETUP (UPDATED 2026-10-24: the old worktree C:/Tradelatest-wt-fr86-codex2 keeps its git dir under D:/Tradelatest/.git,
which Codex cannot write -> "ORIG_HEAD.lock permission denied". Do NOT use it.)
- Work in the standalone clone C:/Tradelatest-codex-clone (own .git, writable; remote origin = D:/Tradelatest).
  git fetch origin && git switch -c lane/fr86-codex3 origin/semanticos_impl   (if the branch exists: git switch lane/fr86-codex3 && git merge --ff-only origin/semanticos_impl)
  Never reset/force. Commit tests there; the tracker fetches your branch from the clone to import them.
  Write the reply file in the clone's flow_review/handoff/outbox/ too and commit it (tests + reply in the same commit);
  the tracker imports both from branch lane/fr86-codex3.
  The handoff file says BASE 75ef95ed; that is stale. Re-test every claim on THIS tree. A row already fixed
  since BASE shows up as a PASS = FALSE ALARM (say "already fixed").
- Copy data/mt5 from D: only if a test needs it (none should). Interpreter: D:/Tradelatest/venv/Scripts/python.exe.
- Read D:/Tradelatest/flow_review/codex_C_handoff_01.md (ids, file:line, claim, source check) and
  flow_review/bugs_C.jsonl for the full rows.

RULES
- Edit only tests/flow_review/ (new files tests/flow_review/test_frc_NNN.py, one per row). Never src/, configs/,
  bugs_C.jsonl, .env. Never delete, never git clean, never worktree remove, never push, never git add -A.
- Several tools write under logs/ or configs/production/: use tmp_path / monkeypatch to redirect. NEVER write
  the real tree. No corpus / backtest runs.
- Exercise real production functions. No copied production logic, no assertions that grep source text.
  Grok's draft pytests in the handoff are hints, not authority.
- A bug is CONFIRMED only if the test FAILS on this tree FOR THE STATED REASON (check the failure message, not
  just "failed"). A passing test = FALSE ALARM: report it, do not commit it. Failing tests are committed as
  @pytest.mark.xfail(strict=True, reason="FRC-NNN").
- If the intended contract is not established, report INSUFFICIENT EVIDENCE; do not manufacture an xfail.
  different != wrong; unreachable != bug.
- Commit with --no-verify, only your own test paths:
  git commit --no-verify -m "EPIC-86: reproduce FRC-... [nolog]" -m "Co-Authored-By: Codex noreply@openai.com" -- <paths>
  Commit in the three groups below (one commit per group) so a failure in one does not block the rest.

PRIORITY (Tier C owner): do every High row first, then the Med rows, within each group's commit. High rows:
FRC-001, 012, 014, 015, 022, 023, 032, 033, 034, 035, 039, 040, 041, 044, 045, 050. Use the ids in
codex_C_handoff_01.md only (any other numbering you were told is wrong).

TASKS (grouping; rows skipped in the handoff: FRC-006..010, 018..021, 024, 027, 028, 031, 037, 038, 048)

GROUP 1 - control_plane + agent core (commit 1)
FRC-001, 002, 003, 004, 005, 011, 012, 013, 014, 015, 016, 017
GROUP 2 - goal_loop / LLM client / router (commit 2)
FRC-022, 023, 025, 026, 029, 030
GROUP 3 - mode tools (commit 3)
FRC-032, 033, 034, 035, 036, 039, 040, 041, 042, 043, 044, 045, 046, 047, 049, 050

Notes: FRC-004 is timing-dependent: monkeypatch Popen / ordering, no real threads. FRC-034 needs an APPROVING
feature set to reach the context.get call. FRC-025 and FRC-043 are UNSURE policy rows: if no authority fixes the
intent, answer INSUFFICIENT EVIDENCE. FRC-016/FRC-022 are linked (None dispatch result): test each at its own site.

RUN each test: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
and the committed ones normally (expect strict XFAIL).

REPLY (section 3 block): per FRC row: CONFIRMED / FALSE ALARM (already fixed?) / INSUFFICIENT EVIDENCE, nodeid,
pass/fail line + failure reason, plus the 3 commit shas and the exact rerun command. No src edits. Stop after these rows.
