You are Codex, TEST LANE 4h of EPIC-86 (Tier B). Tests only, no fixes. Same setup/rules as lane 4g
(flow_review/packets/CODEX_lane4g_tierB_prompt.md): standalone clone C:/Tradelatest-codex-clone, interpreter
D:/Tradelatest/venv/Scripts/python.exe, new files only under tests/flow_review/ named test_frb_NNN.py, never src/ configs/
bugs_B.jsonl .env, tiny synthetic inputs, real production functions, CONFIRMED only if the test FAILS on this tree FOR THE
STATED REASON (PASS = FALSE ALARM, report it). Failing tests: @pytest.mark.xfail(strict=True, reason="FRB-NNN").
Commits are not possible: create the test files and report (the tracker imports them).
Rows: flow_review/bugs_B.jsonl in D:/Tradelatest (file:line, violated_contract, source_check) - read each row first.

TASKS
 FRB-344 research.provenance.write_report(out_dir, stem, body, ...): the manifest's body_sha256 must equal the SHA-256 of the
   report file's bytes on disk (read the file with read_bytes). On Windows today the file has CRLF while the hash is of the LF
   string. Use tmp_path; body like {"a": 1, "b": [1, 2]}. Skip nothing: this host is Windows; note the OS in the reply.
 FRB-345 research.qualification.permutation_p_value([0.1], [0.1, 0.1], 999, seed) must be 1.0 (identical samples cannot
   reject; ties count as extreme). Today it returns 0.001 (verified by the tracker: float rounding of total - s). Add a second
   parametrized case that already returns 1.0 so the test also guards the non-degenerate tie shapes.
 FRB-352 research.regime_conditioning.evaluate_scope: with one adequately sampled beneficial cell and two EMPTY cells, the empty
   cells must not count as harmful (cell expectancy is unavailable below min_cell_samples) so the consumer verdict must not be
   REGIME_HARMFUL. Use the monkeypatch stub idea from the T-grok-324 reply (stub evaluate_pre_bh to isolate) but read
   evaluate_scope first so the stubs match the real structures (_GateState fields, REGIMES, _cells). If that cannot be built
   cleanly, say INSUFFICIENT EVIDENCE with the reason.
 FRB-357 research.state_entry.extract.extract_units(events, bars): a RANGE->SHADOW_PENDING STATE_TRANSITION without a preceding
   SWEEP event must NOT inherit the previous setup's sweep row / direction (acceptable: explicit exclusion, or a unit with its
   own founding context). Use Grok's draft in the T-grok-326 reply, adapting to the real Bar/Event shapes (read the module).

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
REPLY (section 3 block): per FRB row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid, pass/fail line + failure
reason, rerun command. No src edits. Stop after these 4 rows.
