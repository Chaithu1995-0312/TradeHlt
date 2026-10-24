You are Codex, TEST LANE 4b of EPIC-86 (Tier B: research + data_ingestion + episodes). Tests only, no fixes. This is the
second Tier B test task; the first (FRB-002/009-012/016/018/023/029/033/040) is done and its tests are already imported.

SETUP (same as lane 4)
- Work in the standalone clone C:/Tradelatest-codex-clone (own .git, writable; remote origin = D:/Tradelatest).
  git fetch origin && git switch lane/fr86-codex3 && git merge --ff-only origin/semanticos_impl
  (if the branch does not exist: git switch -c lane/fr86-codex3 origin/semanticos_impl). Never reset/force.
  Commit tests there; the tracker fetches your branch from the clone to import them. Write the reply file in the clone's
  flow_review/handoff/outbox/ and commit it with the tests. The Tier B owner named BASE 75ef95ed, which is stale:
  re-test every claim on THIS tree; a row already fixed shows as PASS = FALSE ALARM (say "already fixed").
- Interpreter: D:/Tradelatest/venv/Scripts/python.exe. Rows: flow_review/bugs_B.jsonl in D:/Tradelatest (file:line,
  violated_contract, source_check). Read each row before writing its test.

RULES
- Edit only tests/flow_review/ as NEW files tests/flow_review/test_frb_NNN.py. Never src/, configs/, bugs_B.jsonl, .env.
  Never delete, git clean, worktree remove, push, or git add -A.
- Use tmp_path / monkeypatch / tiny synthetic inputs; no corpus or backtest runs; do not write into data/.
  data_ingestion tests that need a clock: use clock_registry.declare_tree_in_process(tmp_path, "constructed_utc",
  reason="test") (and clear_in_process_declarations() afterwards).
- Exercise real production functions; no copied production logic; no source-text greps.
- CONFIRMED only if the test FAILS on this tree FOR THE STATED REASON (check the message). PASS = FALSE ALARM: report, do
  not commit. Failing tests are committed as @pytest.mark.xfail(strict=True, reason="FRB-NNN"). Contract unestablished
  -> INSUFFICIENT EVIDENCE, no manufactured xfail.
- Commit --no-verify, own paths only, one commit per group:
  git commit --no-verify -m "EPIC-86: reproduce FRB-... [nolog]" -m "Co-Authored-By: Codex noreply@openai.com" -- <paths>

TASKS
GROUP 1 - data_ingestion (commit 1)
 FRB-041 clock_registry.normalize_key / load_registry: a stored repo-relative path (e.g. 'data/mt5/XAUUSD_M15.csv') must
   key identically whatever the process cwd (monkeypatch.chdir to tmp_path; compare with the key from the repo root).
 FRB-042 AdmittedCorpus.to_source_rows must refuse a canonical frame produced by a DIFFERENT corpus (corpus_identity attr);
   build two AdmittedCorpus objects with different sha256 (see FRB-023's test for a constructor example).
 FRB-101 dataset_integrity.validate_dataset: a file named BTCUSDT_M15.csv.bak (or .txt) inside a directory named 'data'
   must not be APPROVED (name must match {symbol}_{timeframe}.csv). Declare the tmp tree's clock in-process.
 FRB-113 validate_dataset AND corpus_gate.admit_corpus (header-only CSV, in a dir named 'data', e.g. data/FOO_M30.csv):
   zero rows must not be APPROVE. Same fix family; one test file with two asserts is fine.
 FRB-121 dataset_registry.admit_csv_path('data/BTCUSDT_M15.csv', '') must not raise the XAUUSD FORENSIC error
   (substring '_M1' must not match '_M15'); with instrument='BTCUSDT' it is unbound passthrough. Needs the repo registry
   (run in D:/Tradelatest so data/mt5 exists); assert on the exception TYPE/message, no data writes.
 FRB-133 historical_fetcher._parse_csv_ts({'timestamp': '2024-05-22 00:15:00'}) must parse (canonical corpus form, see
   OHLCV_DATE_FORMATS); also HistoricalFetcher._load_from_csv on a 3-row tmp CSV must return 3 rows (require_reviewed_clock
   may need monkeypatching or an in-process clock declaration).
GROUP 2 - research (commit 2)
 FRB-056 oracle.exit_analysis.gate_verdict({}) (and blocks whose perfect_information_upper_bound is None) must not report
   EXIT_AXIS_CLOSED: closure requires at least one measured ceiling.
 FRB-058 oracle.labeler.main: a bar-matrix manifest WITHOUT corpus_sha256 must be refused (return 2) when the loaded SSOT
   corpus cannot be tied to the matrix. Isolate with tiny tmp matrix + manifest and monkeypatched corpus_load; the labeler
   comment says the manifest is 'required to carry' the hash.
 FRB-069 oracle.scan.l3_permutation_null: capture the permuted label frame (monkeypatch l3_conjunctions to record the
   frame it receives) for blocks of UNEQUAL row counts and assert each block's labels are one source block's labels intact.
 FRB-071 path.ambiguity_census.pool_census + stop_gate: an INSUFFICIENT cell (n_p1<30) must be excluded from max_bias_R
   (a lone insufficient cell -> max_bias_R None -> stop_gate 'INSUFFICIENT'); keep ambiguity_rate as the all-cell total.
 FRB-097 episodes.tensors: a mirrored long and short (same geometry) must give identical rows for ALL price channels
   including high_r/low_r (module docstring promise). Build two tiny episodes by hand.
 FRB-098 episode_agreement._verdict_agr_v0 / build_agreement: a CONFLICT proposition of a non-exit claim kind with
   O11 SAME_EVENT and O12 ORTHOGONAL must not return COHERENT with an empty unresolved list. DORMANT today (the
   builders never emit it) - say so in the reply.
GROUP 3 - episodes (commit 3)
 FRB-080 episodes.projectors.detection._geometry vs clean_labels.builder._geometry: for a record with tp=None/missing/NaN
   both must agree (clean_labels returns None). Population-identity contract in detection.py docstring.
 FRB-088 episodes.projectors.spine.aggregate_path_parity: its percentile estimator must equal runtime.backtest_v2's
   _v2_percentile (linear interpolation); show with two excursion values (0 and 10) that p90 differs (10 vs 9.0).
   Test through aggregate_path_parity with tiny episodes + a survival dict computed with backtest_v2._v2_percentile.
 FRB-091 episodes.query.EpisodeQuery: with join_labels('intrabar_fixed', evaluator=recorder).where_label(...).join_labels(
   'trailing').run(), the FIRST join must be evaluated with 'intrabar_fixed' (each step uses the policy captured when it
   was appended). Use a recording evaluator (Grok's draft idea is fine).
 FRB-099 episode_propositions.dir_sign_shape / build_direction_alignment: BuySideLiquidityGrab is bearish-leaning and
   SellSideLiquidityGrab bullish-leaning per configs/formulas/market_shapes.yaml:47-57; a LONG CRT + bullish trend +
   BuySideLiquidityGrab must be CONFLICT, not SAME_EVENT.

RUN each: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail <test-path>
and committed ones normally (expect strict XFAIL).

REPLY (section 3 block): per FRB row CONFIRMED / FALSE ALARM (already fixed?) / INSUFFICIENT EVIDENCE, nodeid,
pass/fail line + failure reason, 3 commit shas, rerun command. No src edits. Stop after these 16 rows.
