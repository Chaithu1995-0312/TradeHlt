You are Codex, TEST LANE 4i of EPIC-86 (Tier B). Tests only, no fixes. Same setup/rules as lane 4h
(flow_review/packets/CODEX_lane4h_tierB_prompt.md): standalone clone C:/Tradelatest-codex-clone, interpreter
D:/Tradelatest/venv/Scripts/python.exe, new files only under tests/flow_review/ named test_frb_NNN.py, never src/ configs/
bugs_B.jsonl .env, tiny synthetic inputs, real production functions, CONFIRMED only if the test FAILS on this tree FOR THE
STATED REASON (PASS = FALSE ALARM, report it). Failing tests: @pytest.mark.xfail(strict=True, reason="FRB-NNN").
Commits are not possible: create the test files and report (the tracker imports them).
Rows: flow_review/bugs_B.jsonl in D:/Tradelatest (file:line, violated_contract, source_check) - read each row first.

TASKS
 FRB-364 research.sujan_crt.driver._signal(candidate, instrument) / the walk: a candidate whose stop or Daily target lies on the
   WRONG side of entry (long: entry 110, stop 100, target 105, i.e. target below entry; also a stop above entry) must either be
   rejected, or the levels actually walked by forward_walk (research.measurement.forward_walk.signal_geometry(signal)) must equal
   the candidate's recorded stop/target. Assert the consistency property (walked TP price == candidate.target) so that either fix
   passes; today the walked TP is entry + reward (115) while the ledger records 105. Use a SimpleNamespace candidate like the
   T-grok-328 reply draft but read SujanCandidate fields first. Note F-095 was measured with this driver.
 FRB-375 research.timeframe_ladder.run.assemble_report: 30 LONG clusters + 1 SHORT cluster (all net_r 1.0, passive_r 0) must not
   yield verdict CONTINUE (preregistration-program-12-timeframe-ladder.md:149 - SHORT needs n >= 30). Draft in the T-grok-331
   reply; read assemble_report / verdict / N_CLUSTERS_MIN first and adapt the row dicts and funnel_counts usage.
 FRB-376 research.timeframe_ladder.run._read_artifacts(output_dir): when the current output_dir contains only an events file for
   the current run and a trades CSV left by an OLDER run in a sibling/descendant directory with an older mtime (use os.utime to
   order them), the older trades must not be returned as the current run's trades. Design the assertion so that either fix
   (explicit current-run paths or run-id check) passes: e.g. trades == [] when the trades file is not in the same run directory
   as the events file.
 FRB-380 research.visual_crt.measure._stats([1.0]) and ([-1.0]) must have excludes_zero False (n=1 cannot carry inferential
   significance; contract: n<30 is INSUFFICIENT). Also assert _stats([]) stays excludes_zero False.
 FRB-387 research.zone_label_audit.classify_verdict([], 'VERIFIED') (and a list whose zones are all INSUFFICIENT) must not return
   HONEST_NO_EDGE: no powered zones is insufficient evidence. Read ZoneAudit to build minimal objects.
 FRB-388 research.zone_label_audit.classify_verdict: an audit with sufficiency 'INSUFFICIENT', sl_delta -1.0 (stored SL rate 1.0,
   honest 0.0) must make the verdict CONTAMINATED per the docstring 'any zone |sl_delta| > 0.10' (or the sample floor must be
   declared; if the module declares a floor for contamination, quote it and report INSUFFICIENT EVIDENCE).

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
REPLY (section 3 block): per FRB row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid, pass/fail line + failure
reason, rerun command. No src edits. Stop after these 6 rows.
