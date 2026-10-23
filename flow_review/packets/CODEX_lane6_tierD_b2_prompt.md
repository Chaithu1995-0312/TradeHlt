You are Codex, TEST LANE 6 of EPIC-86 (Tier D, second set: scripts/governance/_build_doc_tracking_index.py and
behavioral_constant_authority_trace.py). Tests only, no fixes. (FRD-007/008/010/011/012 are in T-codex-004; do not redo them.)

SETUP (headless protocol, 2026-10-24)
- Work in the standalone clone C:/Tradelatest-codex-clone. You CANNOT write .git: do NOT commit, branch, stash or merge.
  Create only the new test files below. If the rows are missing from flow_review/bugs_D.jsonl in the clone, reply BLOCKED.
- Interpreter: D:/Tradelatest/venv/Scripts/python.exe; PYTHONPATH=<clone>/src, PYTHONDONTWRITEBYTECODE=1, fresh
  --basetemp under tests/flow_review/.tmp_* each run.
- Rows: flow_review/bugs_D.jsonl (file:line, claim, source_check). Read each row first.

RULES
- Create ONLY tests/flow_review/test_frd_NNN.py. Never src/, scripts/, configs/, bugs*.jsonl, .env. Never delete.
- NEVER run a script's main() against the real repo (it writes docs/). Import the module by path
  (importlib.util.spec_from_file_location), monkeypatch its path constants/helpers to tmp_path, call the real functions.
  No corpus or backtest runs. No copied logic, no source-text greps.
- CONFIRMED only if the test FAILS under --runxfail FOR THE STATED REASON; failing tests carry
  @pytest.mark.xfail(strict=True, reason="FRD-NNN"). PASS = FALSE ALARM (report; tracker will not import).
  Contract unestablished = INSUFFICIENT EVIDENCE.

TASKS (Medium and above by either severity column; FRD-005/006/009 excluded: Low or FALSE ALARM)
 FRD-001 _build_doc_tracking_index.py:20  family ranker orders by mtime only; authority is never read.
 FRD-002 _build_doc_tracking_index.py:19  family key is (topic, family_key(basename)): same-name docs in different
         directories collapse into one family.
 FRD-003 _build_doc_tracking_index.py:16  OSError on stat is `continue`d: the file silently drops out of the inventory
         (force stat to raise for one file; the drop must be reported, not silent).
 FRD-004 _build_doc_tracking_index.py:47  SESSION_DATE hard-coded; days<=1 also covers negative days (future mtimes).
 FRD-013 behavioral_constant_authority_trace.py  small ints on lines matching for/range/split/index are OUT_OF_SCOPE (UNSURE:
         establish the intended scope rule from the script's docstring; else INSUFFICIENT EVIDENCE).
 FRD-014 behavioral_constant_authority_trace.py  SUR008_ANCHORS_FOUND uses loose matches (UNSURE: same rule).

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail --basetemp=tests/flow_review/.tmp_frd_<id> tests/flow_review/test_frd_<id>.py
and the set normally (expect strict XFAIL).

REPLY: files created; per row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid, --runxfail result line + failure
reason, rerun commands. Last line STATUS: DONE or STATUS: BLOCKED - <reason>. No commit shas.
