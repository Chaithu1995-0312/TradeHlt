You are Codex, TEST LANE 4f of EPIC-86 (Tier B). Tests only, no fixes. Same setup/rules as lane 4e
(flow_review/packets/CODEX_lane4e_tierB_prompt.md): standalone clone C:/Tradelatest-codex-clone, interpreter
D:/Tradelatest/venv/Scripts/python.exe, new files only under tests/flow_review/ named test_frb_NNN.py, never src/ configs/
bugs_B.jsonl .env, tiny synthetic inputs, real production functions, CONFIRMED only if the test FAILS on this tree FOR THE
STATED REASON (PASS = FALSE ALARM, report it). Failing tests: @pytest.mark.xfail(strict=True, reason="FRB-NNN").
Commits are not possible: create the test files and report (the tracker imports them).
Rows: flow_review/bugs_B.jsonl in D:/Tradelatest (file:line, violated_contract, source_check) - read each row first.

TASKS
 FRB-323 research.probes.excursion.excursion(corpus, i, atr, horizon): a complete valid window must return
   {'up','down','spans_gap'} without NameError (GAP_THRESHOLD is undefined in the module). Corpus rows are dicts
   {index, ts, open, high, low, close}; see the draft in the T-grok-322 reply (flow_review/handoff/outbox) and read the function
   first so the expected 'up'/'down' values are right. Expected: no exception, spans_gap False for 15-minute spacing.
 FRB-326 research.probes.phase1_replay._tb_to_long_short: 1.0 -> 'LONG', -1.0 -> 'SHORT', 0.0 -> None, nan -> None, None -> None
   (today every float input raises NameError: `math` is not imported). Read the function for the exact accepted inputs.
 FRB-325 research.probes.persistence.walk_episode_chain: lag_to_displacement must be the cumulative bars to the START of the
   DISPLACEMENT episode measured from the SWEEP decision: episodes [SWEEP:30 bars, DISPLACEMENT:1 bar], start_k=0, horizon=20 ->
   reached_displacement False (lag 30 > 20); episodes [SWEEP:1, DISPLACEMENT:30] horizon=20 -> reached_displacement True, lag 1.
   Contract: scripts/analysis/sweep_state_persistence_probe.py:34-41. Episodes are dicts with 'state' and 'bars' (and optional
   'right_censored').
 FRB-284 research.model_runners.adapters.crt_state_machine.CrtStateMachineAdapter (constructor, lines ~28-60): the engine seed
   candles must be normalized to the SAME canonical-UTC basis as the substrate corpus (F-120). Test idea: write a tiny OHLCV CSV
   under tmp_path, declare its clock in-process to a NON-identity configured clock (see data_ingestion.clock_registry
   declare_tree_in_process and the clock ids in configs/data_provenance/ohlcv_clock_registry.json, e.g. mt5_icmarkets_xau),
   construct the adapter and assert the seeded timestamps equal corpus_store.load(csv).frame() timestamps for the same rows.
   If the adapter needs heavy production config, monkeypatch load_prod_config_from_registry / CRTEngine.from_production to stubs
   that record the seed candles; if that cannot be done cleanly say INSUFFICIENT EVIDENCE instead of manufacturing an xfail.

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
REPLY (section 3 block): per FRB row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid, pass/fail line + failure
reason, rerun command. No src edits. Stop after these 4 rows.
