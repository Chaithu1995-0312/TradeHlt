You are Codex, TEST LANE D of EPIC-86 (Tier D: scripts/ and tools/). Tests only, no fixes.

SETUP
- Reuse worktree C:/Tradelatest-wt-fr86-codex2 (branch lane/fr86-codex2); do not recreate or reset it; preserve its
  untracked files. Bring it to the current tip of semanticos_impl with git merge --ff-only (if not fast-forwardable,
  stop and report). The Tier D owner reviewed BASE 75ef95ed: re-test every claim on THIS tree; a row already fixed
  shows as PASS = FALSE ALARM (say "already fixed").
- Interpreter: D:/Tradelatest/venv/Scripts/python.exe. Rows: flow_review/bugs_D.jsonl (file:line, violated contract,
  source_check) - read each row before writing its test.

RULES
- Edit only NEW files tests/flow_review/test_frd_NNN.py. Never src/, configs/, scripts/, bugs_D.jsonl, .env.
  Never delete, git clean, worktree remove, push, or git add -A.
- NEVER run the script's main() against the real repo (it writes docs/). Import the module by path
  (importlib.util.spec_from_file_location), monkeypatch its path constants (_REPO, JSON_PATH, MD_PATH, _SPINE_REL_PATHS,
  _spine_paths) to tmp_path, and call the real functions (scan, render_md, _enumerate_raw, _spine_paths, main with
  --write only after redirecting the output paths). No corpus or backtest runs.
- Exercise real production functions; no copied logic; no source-text greps.
- CONFIRMED only if the test FAILS on this tree FOR THE STATED REASON (check the message). PASS = FALSE ALARM:
  report, do not commit. Failing tests are committed as @pytest.mark.xfail(strict=True, reason="FRD-NNN").
  Contract unestablished -> INSUFFICIENT EVIDENCE, no manufactured xfail.
- Commit --no-verify, own paths only, one commit per group:
  git commit --no-verify -m "EPIC-86: reproduce FRD-... [nolog]" -m "Co-Authored-By: Codex noreply@openai.com" -- <paths>

TASKS (all in scripts/governance/behavioral_constant_authority_trace.py)
 FRD-010 an unparseable declared spine file must not be silently dropped: _enumerate_raw must raise or the scan's
         population_summary CLOSURE_SCOPE_RESOLVED must be False (DORMANT today - say so).
 FRD-011 a declared _SPINE_REL_PATHS entry that does not exist must be reported (scan must not return
         CLOSURE_SCOPE_RESOLVED True with SPINE_MODULE_COUNT < len(declared)).
 FRD-007 render_md(scan()) 'Next step' text must agree with the plan table (plans IMPLEMENTED must not be described
         as 'start with RECERTIFIED PLAN-001').
 FRD-012 scan() provenance conclusion and top finding FND-CL-002 must agree with implementation_plans
         recertification_status (PLAN-001/002 are IMPLEMENTED in the same document).
 FRD-008 scan(): DS-004 surplus_status must not be PROVEN_NOT_IMPLEMENTED while PLAN-001/PLAN-002 are IMPLEMENTED for
         the same keys.
Stop after these 5 rows.

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
and committed ones normally (expect strict XFAIL).

REPLY (section 3 block): per FRD row CONFIRMED / FALSE ALARM (already fixed?) / INSUFFICIENT EVIDENCE, nodeid,
pass/fail line + failure reason, commit shas, rerun command.
