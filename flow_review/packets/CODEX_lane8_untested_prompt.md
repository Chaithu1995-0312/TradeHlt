You are Codex, TEST LANE 8 of EPIC-86 (every Medium+ row that still lacks a test: Tier A leftovers, Tier B data/research/identity, Tier C agent). Tests only, no fixes.
Your task file names ONE group (8a..8f): do only that group.

SETUP (headless protocol)
- Work in the standalone clone C:/Tradelatest-codex-clone. You CANNOT write .git: do NOT commit, branch, stash or merge.
  Create only the new test files named below. If a row id of your group is missing from its bugs file in the clone
  (flow_review/bugs.jsonl for FR-, bugs_B.jsonl for FRB-, bugs_C.jsonl for FRC-), STOP and reply BLOCKED.
- Interpreter: D:/Tradelatest/venv/Scripts/python.exe; PYTHONPATH=<clone>/src, PYTHONDONTWRITEBYTECODE=1, a fresh
  --basetemp under tests/flow_review/.tmp_* for every pytest run.
- Read each row (file:line, claim, source_check) before writing its test.

RULES
- Create ONLY new files tests/flow_review/test_fr_NNN.py (FR rows), test_frb_NNN.py (FRB rows), test_frc_NNN.py (FRC rows).
  Never src/, configs/, scripts/, bugs*.jsonl, .env. Never delete. Do not touch existing test files.
- Use tmp_path / monkeypatch; NO corpus or backtest runs, no network, no DB, no MT5; tiny synthetic inputs only.
  Never write the real tree (logs/, configs/production/, data/). Exercise real production functions; no copied logic;
  no source-text greps.
- CONFIRMED only if the test FAILS under --runxfail FOR THE STATED REASON (read the message, not just "failed").
  Failing tests carry @pytest.mark.xfail(strict=True, reason="<ROW-ID>"). A PASSING test = FALSE ALARM: report it
  (leave the file; the tracker will not import it). If the intended contract is not established by code/docs/tests,
  report INSUFFICIENT EVIDENCE and do NOT manufacture an xfail. different != wrong; unreachable != bug; say DORMANT
  where the path is not reached on the active config; a row marked DORMANT/"downgraded" in the ledger may still get a
  test of the stated defect. UNSURE rows: verify the claim against source first.
- If a row is a NaN / missing-value guard claim, test the real entry function with the NaN input and assert it
  rejects or reports, not that it returns something.

GROUP 8a - Tier A leftovers (9 rows): FR-027 FR-028 FR-029 FR-036 FR-040 FR-045 FR-046 FR-049 FR-050
GROUP 8b - Tier C agent leftovers (9 rows): FRC-006 FRC-018 FRC-024 FRC-027 FRC-028 FRC-031 FRC-037 FRC-048 FRC-051
GROUP 8c - data_ingestion corpus/integrity/registry (15 rows):
 FRB-021 FRB-022 FRB-024 FRB-025 FRB-026 FRB-043 FRB-100 FRB-104 FRB-105 FRB-107 FRB-114 FRB-118 FRB-119 FRB-120 FRB-019
GROUP 8d - data_ingestion clock_detector + historical_fetcher (13 rows):
 FRB-128 FRB-127 FRB-132 FRB-136 FRB-124 FRB-129 FRB-130 FRB-134 FRB-135 FRB-137 FRB-138 FRB-144 FRB-145
 (historical_fetcher: never import psycopg2 or open a DB; fake the connection object.)
GROUP 8e - research measurement / oracle / path (14 rows):
 FRB-006 FRB-072 FRB-074 FRB-013 FRB-014 FRB-045 FRB-047 FRB-048 FRB-049 FRB-055 FRB-059 FRB-060 FRB-064 FRB-073
GROUP 8f - research episodes + identity (15 rows):
 FRB-084 FRB-075 FRB-076 FRB-078 FRB-079 FRB-082 FRB-085 FRB-086 FRB-087 FRB-089 FRB-092 FRB-093 FRB-031 FRB-034 FRB-037
 DO NOT TEST FRB-027, FRB-028 (need user intent).

RUN each file: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail --basetemp=tests/flow_review/.tmp_<id> <test-file>
and the group's set normally (expect strict XFAIL).

REPLY (to the reply_to file): list of files created; per row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE,
nodeid, --runxfail result line + failure reason, DORMANT notes; rerun commands. Last line STATUS: DONE or
STATUS: BLOCKED - <reason>. No commit shas.
