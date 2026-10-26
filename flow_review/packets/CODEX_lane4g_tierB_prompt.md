You are Codex, TEST LANE 4g of EPIC-86 (Tier B). Tests only, no fixes. Same setup/rules as lane 4f
(flow_review/packets/CODEX_lane4f_tierB_prompt.md): standalone clone C:/Tradelatest-codex-clone, interpreter
D:/Tradelatest/venv/Scripts/python.exe, new files only under tests/flow_review/ named test_frb_NNN.py, never src/ configs/
bugs_B.jsonl .env, tiny synthetic inputs, real production functions, CONFIRMED only if the test FAILS on this tree FOR THE
STATED REASON (PASS = FALSE ALARM, report it). Failing tests: @pytest.mark.xfail(strict=True, reason="FRB-NNN").
Commits are not possible: create the test files and report (the tracker imports them).
Rows: flow_review/bugs_B.jsonl in D:/Tradelatest (file:line, violated_contract, source_check) - read each row first.

TASKS
 FRB-327 research.ohlcv_volume_semantics._score_test2: with 20 requested samples of which only ONE has refetched_tick_volume
   (exact match), artifact_binding must NOT be BINDING_BOUND (preregistration-bc4-volume-semantics.md section 5: K >= 20 usable
   bars spread across the range). Also assert that 17 usable exact matches (the F-099 shape) are reported as insufficient
   coverage rather than BOUND, or say INSUFFICIENT EVIDENCE if you judge the preregistration shortfall rule unclear (quote the
   preregistration lines you read). Draft idea is in the T-grok-321 reply.
 FRB-329 research.ohlcv_volume_semantics.main(['score', ...]) (the `score` command, ~lines 380-442): the frozen volume for each
   snapshot sample must be looked up on the same clock as the snapshot. Build a tmp snapshot JSON (clock_basis broker_local,
   one test2 sample with T=2025-07-07T03:00:00+00:00 = broker clock) and monkeypatch data_ingestion.corpus_store.load to return
   an object whose records() yields rows with canonical-UTC `timestamp` and `source_timestamp` (broker clock), as in the draft in
   the T-grok-321 reply; capture what frozen_volume the scorer receives (monkeypatch score_volume_semantics). Expected: the
   volume of the bar whose SOURCE timestamp equals T.
 FRB-342 research.secondlow_v1.detector._strict_post_window (and detect_independent_events with require_post_window=True): a
   post window of eight rows where one 15-minute bar is missing in the middle must be rejected (None). Use a small DataFrame
   with a DatetimeIndex; read POST_WINDOW_BARS first.

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
REPLY (section 3 block): per FRB row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid, pass/fail line + failure
reason, rerun command. No src edits. Stop after these 3 rows.
