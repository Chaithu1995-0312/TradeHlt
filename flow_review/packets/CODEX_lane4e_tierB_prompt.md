You are Codex, TEST LANE 4e of EPIC-86 (Tier B). Tests only, no fixes. Same setup/rules as lane 4d
(flow_review/packets/CODEX_lane4d_tierB_prompt.md): standalone clone C:/Tradelatest-codex-clone, interpreter
D:/Tradelatest/venv/Scripts/python.exe, new files only under tests/flow_review/ named test_frb_NNN.py, never src/ configs/
bugs_B.jsonl .env, tiny synthetic inputs, real production functions, CONFIRMED only if the test FAILS on this tree FOR THE
STATED REASON (PASS = FALSE ALARM, report it). Failing tests: @pytest.mark.xfail(strict=True, reason="FRB-NNN").
Commits are not possible: create the test files and report (the tracker imports them).
Rows: flow_review/bugs_B.jsonl in D:/Tradelatest (file:line, violated_contract, source_check) - read each row first.

TASKS
 FRB-258 research.hypotheses.weekly_sweep_reversal.WeeklySweepReversal.detect: for a HIGH sweep closing at 100.5 inside a weekly
   accumulation range [99, 101] the short's take-profit price (research.measurement.forward_walk.signal_geometry(signal)[3],
   or entry - tp_atr_mult*atr) must equal the OPPOSITE boundary (99.0), not entry - range_width (98.5). Mirror for a low sweep
   (long TP = 101.0). Build 3+ weekly bars like Grok's draft in T-grok-312 reply (min_accumulation_bars=2, stub encoder /
   regime_labeler), but read the real class/driver first so the constructor arguments are right. Contract: module docstring +
   configs/research weekly config _doc: 'target the opposite boundary of the swept weekly range'. Note F-042 was measured with
   the current geometry - say so in the reply.
 FRB-232 research.evidence.queries.exit_research({'y_tp1': [1.0]}) (a column absent) must return evidence records
   (INSUFFICIENT) rather than raise TypeError.
 FRB-235 research.evidence.queries.join_ledger: two clean-label rows with the same identity (decision_ts, instrument, side)
   and different y_tp1 must be refused (raise) or the duplicate policy must be explicit - today the last one silently wins.
   Also a duplicated opportunity row must not silently duplicate evidence. One test file with two asserts is fine.
 FRB-236 join_ledger([{'entry': 100}], [{'y_tp1': 1}]) (no identity on either side) must not join (today it returns one merged row).
 FRB-245 research.evidence.visual_crt_prior (the function that joins detected entries to labels, ~lines 40-100): an entry whose
   joined label has features.trend_bias missing/None must be excluded (agree None), not counted in the disagree cell. Use
   monkeypatch for the detector and a minimal cols dict; same pattern as FRB-229 (mother_range_prior).

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
REPLY (section 3 block): per FRB row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid, pass/fail line + failure
reason, rerun command. No src edits. Stop after these 5 rows.
