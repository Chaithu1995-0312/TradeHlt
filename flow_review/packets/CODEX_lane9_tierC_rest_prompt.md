You are Codex, TEST LANE 9 of EPIC-86 (Tier C remainder: FRC-053.. rows not in codex_C_handoff_02.md). Tests only, no fixes.
Your task file names ONE group (9a or 9b): do only that group.

SETUP (headless protocol)
- Work in the standalone clone C:/Tradelatest-codex-clone. You CANNOT write .git: do NOT commit, branch, stash or merge.
  Create only the new test files named below. If a row id is missing from flow_review/bugs_C.jsonl in the clone,
  STOP and reply BLOCKED.
- Interpreter: D:/Tradelatest/venv/Scripts/python.exe; PYTHONPATH=<clone>/src, PYTHONDONTWRITEBYTECODE=1, a fresh
  --basetemp under tests/flow_review/.tmp_* for every pytest run.
- Read each row (file:line, claim, source_check) in flow_review/bugs_C.jsonl before writing its test.

RULES
- Create ONLY new files tests/flow_review/test_frc_NNN.py. Never src/, configs/, scripts/, bugs*.jsonl, .env. Never delete.
  Do not touch existing test files.
- Use tmp_path / monkeypatch; NO corpus or backtest runs, no network, no browser. Never write the real tree (logs/,
  configs/production/, results/, data/). Exercise real production functions; no copied logic; no source-text greps.
- CONFIRMED only if the test FAILS under --runxfail FOR THE STATED REASON (read the message). Failing tests carry
  @pytest.mark.xfail(strict=True, reason="FRC-NNN"). A PASSING test = FALSE ALARM: report it (leave the file; the
  tracker will not import it). Contract not established by code/docs/tests = INSUFFICIENT EVIDENCE, no manufactured xfail.
  different != wrong; unreachable != bug; say DORMANT where relevant. UNSURE rows: verify against source first.
- Rows whose defect lives only in JavaScript embedded in an HTML string (FRC-114, 115, 117) are testable only if you can
  exercise the Python side that builds/serves it; otherwise report INSUFFICIENT EVIDENCE (no browser).

GROUP 9a - agent + control_plane registry (12 rows):
 FRC-053 FRC-054 FRC-057 FRC-060 FRC-062 FRC-063 FRC-068 FRC-069 FRC-070 FRC-093 FRC-095 FRC-103
GROUP 9b - registry / charts / dashboard (11 rows):
 FRC-104 FRC-106 FRC-107 FRC-113 FRC-114 FRC-115 FRC-117 FRC-118 FRC-124 FRC-125 FRC-126
 (FRC-056 and FRC-096 are duplicates of FRC-017 and FRC-005: skip.)

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail --basetemp=tests/flow_review/.tmp_<id> <test-file>
and the group's set normally (expect strict XFAIL).

REPLY: files created; per row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid, --runxfail result line + failure
reason, DORMANT notes; rerun commands. Last line STATUS: DONE or STATUS: BLOCKED - <reason>. No commit shas.
