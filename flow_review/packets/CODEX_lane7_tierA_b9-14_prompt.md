You are Codex, TEST LANE 7 of EPIC-86 (Tier A, Grok batches 9-14: FR-079..FR-142). Tests only, no fixes.
Your task file names ONE group below (7a, 7b, 7c or 7d): do only that group.

SETUP (headless protocol)
- Work in the standalone clone C:/Tradelatest-codex-clone. You CANNOT write .git: do NOT commit, branch, stash or merge.
  Create only the new test files named below. If a row id of your group is missing from flow_review/bugs.jsonl in the
  clone, STOP and reply BLOCKED (the tracker will refresh the clone).
- Interpreter: D:/Tradelatest/venv/Scripts/python.exe; PYTHONPATH=<clone>/src, PYTHONDONTWRITEBYTECODE=1, a fresh
  --basetemp under tests/flow_review/.tmp_* for every pytest run.
- Rows: flow_review/bugs.jsonl (file:line, claim, source_check). Read each row before writing its test.

RULES
- Create ONLY tests/flow_review/test_fr_NNN.py (one per row). Never src/, configs/, bugs*.jsonl, .env. Never delete.
- Use tmp_path / monkeypatch. NO corpus or backtest runs (build tiny synthetic inputs or monkeypatch the heavy
  calls). NEVER connect to MetaTrader5, a broker, a network or a real log/config path: replace the MT5 module,
  sockets and log paths with fakes/tmp_path. Exercise real production functions; no copied logic; no source-text greps.
- CONFIRMED only if the test FAILS under --runxfail FOR THE STATED REASON (read the message, not just "failed").
  Failing tests carry @pytest.mark.xfail(strict=True, reason="FR-NNN"). A PASSING test = FALSE ALARM: report it
  (leave the file; the tracker will not import it). If the intended contract is not established by code/docs, report
  INSUFFICIENT EVIDENCE and do not manufacture an xfail. different != wrong; unreachable != bug; say DORMANT where
  the path is not reached on the active config. UNSURE rows: verify the claim against source first.
- Timing/async rows (FR-118, FR-119, FR-121): drive the real code with fakes and bounded timeouts; no real threads
  that can hang (use asyncio.wait_for with a short limit).

GROUP 7a - backtest_v2 CLI / replay harness (12 rows)
 FR-085 (High) FR-086 FR-087 FR-088 FR-084 FR-079 FR-083 FR-092 FR-124 FR-125 FR-126 FR-127
GROUP 7b - runtime trace + collector (12 rows)
 FR-097 FR-134 FR-135 FR-095 FR-099 FR-132 FR-136 FR-093 FR-094 FR-096 FR-137 FR-138
GROUP 7c - live rail / mt5 bridge (14 rows, High first)
 FR-103 FR-107 FR-112 FR-106 FR-108 FR-113 FR-118 FR-121 FR-104 FR-114 FR-115 FR-116 FR-119 FR-120
GROUP 7d - core engine / decision (9 rows)
 FR-140 FR-080 FR-081 FR-102 FR-109 FR-130 FR-139 FR-141 FR-142

RUN each file: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail --basetemp=tests/flow_review/.tmp_fr_<id> tests/flow_review/test_fr_<id>.py
and the group's set normally (expect strict XFAIL).

REPLY (to the reply_to file): list of files created; per row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE,
nodeid, --runxfail result line + failure reason, DORMANT notes; rerun commands. Last line STATUS: DONE or
STATUS: BLOCKED - <reason>. No commit shas (the orchestrator imports the files and commits).
