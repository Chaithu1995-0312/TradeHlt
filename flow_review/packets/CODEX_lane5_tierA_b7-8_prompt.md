You are Codex, TEST LANE 5 of EPIC-86 (Tier A, Grok batches 7-8: runtime snapshot/bar driver/trace). Tests only, no fixes.

SETUP (headless protocol, 2026-10-24)
- Work in the standalone clone C:/Tradelatest-codex-clone. First sync the tree: git fetch origin is NOT possible
  (.git is read-only for you), so use the tree as it is; if the rows below do not exist in flow_review/bugs.jsonl
  there, STOP and reply BLOCKED (the tracker will refresh the clone).
- You CANNOT write .git: do NOT commit, branch, stash or merge. Only create the new test files named below.
- Interpreter: D:/Tradelatest/venv/Scripts/python.exe; set PYTHONPATH to <clone>/src, PYTHONDONTWRITEBYTECODE=1,
  and use a fresh --basetemp under tests/flow_review/.tmp_* for every pytest run.
- Rows: flow_review/bugs.jsonl (file:line, claim, source_check). Read each row before writing its test.

RULES
- Create ONLY tests/flow_review/test_fr_NNN.py (one per row). Never src/, configs/, bugs*.jsonl, .env. Never delete.
- Use tmp_path / monkeypatch; no corpus or backtest runs; tiny synthetic inputs. Exercise real production functions;
  no copied logic, no source-text greps.
- CONFIRMED only if the test FAILS under --runxfail FOR THE STATED REASON (read the message). Failing tests carry
  @pytest.mark.xfail(strict=True, reason="FR-NNN"). A test that PASSES = FALSE ALARM: report it (leave the file, the
  tracker will not import it). Contract unestablished = INSUFFICIENT EVIDENCE, no manufactured xfail.
  different != wrong; unreachable != bug; DORMANT paths: say so.

TASKS (Medium and above only; Low rows and FALSE ALARM rows are excluded: FR-061/062/064/066/067/071-075/077/078)
 FR-076 crt_baseline_trace.py:424-432  git failure returns 'UNKNOWN' (truthy) so dirty_worktree_status becomes DIRTY.
        Monkeypatch the git call to fail; assert the status is not DIRTY (unknown, not dirty).
 FR-063 bar_structure_snapshot.py:277,684-726  zone age_bars mixes occupancy index with candle.index (UNSURE: first
        establish which index base formed_at_index uses; if no contract, INSUFFICIENT EVIDENCE).
 FR-060 bar_structure_snapshot.py:174-177  from_prod_config catches every RuntimeError from get_prod_section, so a
        missing/invalid section silently disables the feature (violates strict _require, CLAUDE.md 6.5).
 FR-065 bar_structure_snapshot.py:808-811  flush clears _buffer only after the with block: a write error replays
        or loses records. Force a write failure; assert records are neither duplicated nor dropped on retry.
 FR-068 production_bundle.py:145-151,208-213  _config_enable_flag returns None for a missing path/non-bool leaf.
 FR-069 crt_bar_driver.py:186-192  GapDetector.check assigns _last_ts before formatting the reason, so both
        timestamps in the reason are the same.
 FR-070 crt_bar_driver.py:103  HTFBuilder calendar id calls self._cal_key.isoformat() but period_key returns a
        non-date; exercise the real builder.

RUN each file: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail --basetemp=tests/flow_review/.tmp_fr_<id> tests/flow_review/test_fr_<id>.py
and the set normally (expect strict XFAIL).

REPLY (to the reply_to file): list of files created; per row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid,
--runxfail result line + failure reason, DORMANT notes; the exact rerun commands. Last line STATUS: DONE or
STATUS: BLOCKED - <reason>. (No commit shas: the orchestrator imports the files and commits.)
