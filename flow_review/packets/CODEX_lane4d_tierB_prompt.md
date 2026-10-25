You are Codex, TEST LANE 4d of EPIC-86 (Tier B). Tests only, no fixes. Same setup/rules as lane 4c
(flow_review/packets/CODEX_lane4c_tierB_prompt.md): standalone clone C:/Tradelatest-codex-clone, interpreter
D:/Tradelatest/venv/Scripts/python.exe, new files only under tests/flow_review/ named test_frb_NNN.py, never src/ configs/
bugs_B.jsonl .env, tiny synthetic inputs, real production functions, CONFIRMED only if the test FAILS on this tree FOR THE
STATED REASON (PASS = FALSE ALARM, report it). Failing tests: @pytest.mark.xfail(strict=True, reason="FRB-NNN").
Commits are not possible: create the test files and report (the tracker imports them).
Rows: flow_review/bugs_B.jsonl in D:/Tradelatest (file:line, violated_contract, source_check) - read each row first.

TASKS
 FRB-204 research.envelope_offline.shadow._spearman: ties must get average ranks and a zero-variance input must return None:
   _spearman(ones(100), ones(100)) is None AND _spearman(ones(100), arange(100.)) is None (today both return 1.0).
 FRB-206 research.envelope_offline.train._spearman: same two assertions (separate copy of the function).
 FRB-207 research.envelope_offline.train.load_l2_matrix: a record missing 'side' (or 'entry_index') followed by >= 500 valid
   records must not leave X/Y longer than entry_index/side_long. Feed a tmp jsonl file of records (38-float feature_vector,
   every HEADS key, entry_index, side); assert X.shape[0] == len(entry_index) == len(side_long) == len(Y[h]).
 FRB-211 research.evidence.driver._load_cols: for the same rows, the JSONL path (rows_to_cols/flatten_row, dotted 'features.atr'
   columns) and a FRESH Parquet projection written by utils.parquet_store for rows whose `features` dicts have DIFFERENT key
   sets must expose the same logical columns. Skip with pytest.skip if pyarrow is unavailable (say so). Build a tmp jsonl,
   project it with the repo's projection writer, then compare _load_cols results.
 FRB-214 research.evidence.asymmetry_contract.fingerprint(...)['population_hash_inputs'] sorted must equal the sealed contract
   configs/research/measurement_contracts/instances/MC-ASYM-XAUUSD-M15-V1.json population.population_hash_inputs sorted
   (build a minimal AdmittedCorpus stub with dataset_id/sha256/path attributes as needed).
 FRB-220 research.evidence.context_attribution.fingerprint(rows, corpus)['population_hash_inputs'] sorted must equal
   MC-CTXATTR-XAUUSD-M15-V1.json population.population_hash_inputs sorted.
 FRB-221 same function: changing the snapshot schema version (the declared key snapshot_schema_version) must change the digest,
   i.e. the digest must cover every declared population_hash_input. Find how the schema version reaches fingerprint()
   (rows or corpus); if it cannot reach it at all, say so (that IS the defect).
 FRB-222 research.evidence.context_attribution.benjamini_hochberg: with 22 registered tests of which 21 are None and one
   p=0.05, q=0.10, the lone p must NOT survive (rank-1 threshold is q/22 ~ 0.00455 over the registered family of 22); today m=1.
 FRB-224 research.evidence.queries.join_cols vs join_ledger: for matching identities where opportunities and clean labels both
   carry a column (e.g. y_tp1 0 vs 1), join_cols must give the same value join_ledger gives (the clean-label value).
 FRB-229 research.evidence.mother_range_prior (the function that builds study rows from a clean-labels column dict and detected
   entries; see lines ~40-100): an entry whose joined row has features.trend_bias missing/None must NOT land in the disagree
   cell (agree must be None and counted as trend_zero_or_unknown). Use monkeypatch on detect_inside_close_entries to return one
   entry and a minimal cols dict.

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
REPLY (section 3 block): per FRB row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid, pass/fail line + failure
reason, rerun command. No src edits. Stop after these 10 rows.
