EPIC-86 TIER D batch 40 (wave D1): 8 flows, ~1409 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0388 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0388 (tier D) - root scripts.research.build_bar_matrix:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_l3_map -> _stream_jsonl -> _engine_state_name -> _default_layer_trace_path -> build_bar_matrix -> _load_candles -> _join_trace_identity
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated
- F-086: The declared feature and state vocabulary does not mark a profitable entry bar on XAUUSD M15 — outcome-first inversion finds real conditiona

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_bar_matrix:main  (scripts/research/build_bar_matrix.py:655-779)
  655| def main(argv=None) -> int:
  656|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  657|     ap.add_argument("--instrument", default="XAUUSD")
  658|     ap.add_argument("--timeframe", default="M15")
  659|     ap.add_argument("--csv", default=None, help="defaults to data/mt5/<INST>_<TF>.csv")
  660|     ap.add_argument("--out-dir", default=None)
  661|     ap.add_argument("--limit", type=int, default=None, help="first N raw bars (smoke runs)")
  662|     ap.add_argument(
  663|         "--xlsx", action="store_true",
  664|         help="also write features.xlsx (pipeline block only; needs openpyxl, takes minutes)",
  665|     )
  666|     ap.add_argument(
  667|         "--lt-id", default=None,
  668|         help="REQUIRED unless --no-trace-join: the layer-trace run_id to join against "
  669|              "(CH-oracle-join-spine). Never auto-picks 'the latest' -- omitting it refuses.",
  670|     )
  671|     ap.add_argument(
  672|         "--layer-trace-path", default=None,
  673|         help="override the shared layer-trace file (defaults to the active config's "
  674|              "layer_trace.output_dir / {instrument}{filename_suffix})",
  675|     )
  676|     ap.add_argument(
  677|         "--no-trace-join", action="store_true",
  678|         help="declared escape hatch: skip the identity join entirely. Every row gets "
  679|              "trace_join_status=DECLINED and NOT_JOINED identity columns. --lt-id is not "
  680|              "required with this flag.",
  681|     )
  682|     ap.add_argument(
  683|         "--allow-unjoined-bars", action="store_true",
  684|         help="accept a partial walk: matrix bars with no L3 row under --lt-id get "
  685|              "trace_join_status=NO_L3_ROW instead of refusing the whole build.",
  686|     )
  687|     ap.add_argument(
  688|         "--allow-trace-only-bars", action="store_true",
  689|         help="accept L3 bars under --lt-id that have no corresponding matrix row.",
  690|     )
  691|     args = ap.parse_args(argv)
  692| 
  693|     if not args.no_trace_join and not args.lt_id:
  694|         print("[FATAL] --lt-id is required unless --no-trace-join is passed "
  695|               "(never auto-picks 'the latest' run).")
  696|         try:
  697|             _, stats = _load_l3_map(
  698|                 _default_layer_trace_path(args.instrument), "__probe_unused__",
  699|                 instrument=args.instrument, timeframe=args.timeframe, corpus_sha256="",
  700|             )
  701|         except LtIdNotFound as exc:
  702|             print(f"        {exc}")
  703|         except Exception:  # noqa: BLE001 — this is a best-effort hint, not the real error
  704|             pass
  705|         return 2
  706| 
  707|     csv_path = Path(args.csv) if args.csv else (
  708|         _ROOT / "data" / "mt5" / f"{args.instrument}_{args.timeframe}.csv"
  709|     )
  710|     if not csv_path.exists():
  711|         print(f"[FATAL] corpus not found: {csv_path}")
  712|         return 2
  713|     out_dir = Path(args.out_dir) if args.out_dir else (
  714|         _ROOT / "results" / "research" / "bar_matrix" / f"{args.instrument}_{args.timeframe}"
  715|     )
  716|     out_dir.mkdir(parents=True, exist_ok=True)
  717| 
  718|     try:
  719|         frame, manifest = build_bar_matrix(
  720|             csv_path, instrument=args.instrument, timeframe=args.timeframe, limit=args.limit,
  721|             lt_id=args.lt_id,
  722|             layer_trace_path=Path(args.layer_trace_path) if args.layer_trace_path else None,
  723|             no_trace_join=args.no_trace_join,
  724|             allow_unjoined_bars=args.allow_unjoined_bars,
  725|             allow_trace_only_bars=args.allow_trace_only_bars,
  726|         )
  727|     except (LtIdNotFound, FrozenPkMismatch, DuplicateTraceBar,
  728|             UnjoinedMatrixBars, TraceMatrixCoverageMismatch) as exc:
  729|         print(f"[FATAL] {exc}")
  730|         return 2
  731|     # CSV is canonical: parquet is an OPTIONAL convenience here, not a dependency
  732|     # (`build_trace_corpus.py` established that). pyarrow ships only in the `[parquet]`
  733|     # extra, so the engine may legitimately be absent -- a missing optional writer must not
  734|     # lose the artifact, and `parquet_written` records which way it went so a skipped write
  735|     # is never mistaken for a completed one.
  736|     csv_out = out_dir / "bar_matrix.csv"
  737|     frame.to_csv(csv_out, index=False)
  738|     manifest["artifact_path"] = str(csv_out).replace("\\", "/")
  739|     try:
  740|         frame.to_parquet(out_dir / "bar_matrix.parquet", index=False)
  741|         manifest["parquet_written"] = True
  742|     except Exception as exc:  # noqa: BLE001 — CSV is canonical
  743|         manifest["parquet_written"] = False
  744|         manifest["parquet_skipped_reason"] = str(exc).splitlines()[0]
  745|     features = frame[manifest["feature_columns"]]
  746|     try:
  747|         features.to_parquet(out_dir / "features.parquet", index=False)
  748|         manifest["features_parquet_written"] = True
  749|     except Exception as exc:  # noqa: BLE001 — CSV is canonical
  750|         manifest["features_parquet_written"] = False
  751|         manifest["features_parquet_skipped_reason"] = str(exc).splitlines()[0]
  752|     if args.xlsx:
  753|         try:
  754|             if len(features) > 1_048_575:  # Excel sheet limit, header row included
  755|                 raise ValueError(f"{len(features)} rows exceed the Excel sheet limit")
  756|             features.to_excel(out_dir / "features.xlsx", index=False, sheet_name="features")
  757|             manifest["features_xlsx_written"] = True
  758|         except Exception as exc:  # noqa: BLE001 — optional convenience copy
  759|             manifest["features_xlsx_written"] = False
  760|             manifest["features_xlsx_skipped_reason"] = str(exc).splitlines()[0]
  761|     (out_dir / "manifest.json").write_text(
  762|         json.dumps(manifest, indent=2, default=str), encoding="utf-8"
  763|     )
  764| 
  765|     print(f"\n  bar_matrix -> {csv_out}")
  766|     print(f"  rows {manifest['rows_emitted']} of {manifest['rows_raw']} raw "
  767|           f"(warmup dropped {manifest['warmup_dropped']}) in {manifest['build_seconds']}s")
  768|     print(f"  schema v{manifest['schema_version']} dim {manifest['canonical_dim']} "
  769|           f"| columns {len(frame.columns)} | feature block {manifest['feature_column_count']}")
  770|     print(f"  features.parquet written={manifest['features_parquet_written']} "
  771|           f"| features.xlsx written={manifest.get('features_xlsx_written', 'not requested')}")
  772|     print(f"  ontology states : {manifest['ontology_state_distribution']}")
  773|     print(f"  trace join   : {manifest['trace_join_status']} "
  774|           f"(lt_id={manifest['lt_id']}, joined={manifest.get('rows_with_trace_id', 0)}, "
  775|           f"unjoined={manifest.get('rows_without_trace_id', 0)})")
  776|     print(f"  trade intent : {manifest['trade_intent_distribution']}")
  777|     print(f"  regime       : {manifest['regime_distribution']}")
  778|     print(f"  parent bias  : {manifest['parent_bias_distribution']}")
  779|     return 0

### scripts.research.build_bar_matrix:_load_l3_map  (scripts/research/build_bar_matrix.py:146-201)
  146| def _load_l3_map(
  147|     trace_path: Path,
  148|     lt_id: str,
  149|     *,
  150|     instrument: str,
  151|     timeframe: str,
  152|     corpus_sha256: str,
  153| ) -> tuple[dict[str, tuple[str, Optional[str]]], dict]:
  154|     """One streaming pass over the SHARED layer-trace file, filtered to `lt_id`'s L3 rows.
  155| 
  156|     L3 is authoritative for this join (module docstring: emitted exactly once per bar,
  157|     the only layer carrying the engine's own state; L4 is config-conditional NOT_REACHED,
  158|     L5/L6/L8 are sparse by design, L0/L1/L7 are run-scoped with bar_ts=None).
  159| 
  160|     Returns ``({bar_open_ts: (trace_id, engine_state_after)}, stats)``. Never loads the
  161|     file into memory — streamed line by line. Raises rather than silently accepting a
  162|     row whose declared frozen PK disagrees with the matrix being built.
  163|     """
  164|     if not trace_path.exists():
  165|         raise RuntimeError(f"build_bar_matrix: layer-trace file not found: {trace_path}")
  166|     seen_run_ids: set[str] = set()
  167|     m: dict[str, tuple[str, Optional[str]]] = {}
  168|     l3_rows_this_lt = 0
  169|     run_scoped_rows_ignored = 0
  170|     for rec in _stream_jsonl(trace_path):
  171|         rid = str(rec.get("run_id") or "")
  172|         seen_run_ids.add(rid)
  173|         if rid != lt_id or rec.get("layer") != "L3":
  174|             continue
  175|         pk = resolve_bar(rec)
  176|         if pk is None:          # run-scoped row (bar_ts=None) — not a bar, never joins on one
  177|             run_scoped_rows_ignored += 1
  178|             continue
  179|         rec_inst, rec_tf, bar_open_ts, rec_corpus = pk
  180|         if (rec_inst, rec_tf, rec_corpus) != (instrument, timeframe, corpus_sha256):
  181|             raise FrozenPkMismatch(
  182|                 f"build_bar_matrix: trace row frozen PK ({rec_inst!r}, {rec_tf!r}, "
  183|                 f"{rec_corpus!r}) != matrix's ({instrument!r}, {timeframe!r}, "
  184|                 f"{corpus_sha256!r}) for lt_id={lt_id}"
  185|             )
  186|         l3_rows_this_lt += 1
  187|         if bar_open_ts in m:
  188|             raise DuplicateTraceBar(
  189|                 f"build_bar_matrix: duplicate bar_open_ts {bar_open_ts!r} for lt_id={lt_id}"
  190|             )
  191|         m[bar_open_ts] = (str(rec.get("trace_id") or ""), _engine_state_name(rec.get("output_hash")))
  192|     if lt_id not in seen_run_ids:
  193|         raise LtIdNotFound(
  194|             f"build_bar_matrix: lt_id {lt_id!r} not found in {trace_path}. "
  195|             f"Available run_ids: {sorted(seen_run_ids)}"
  196|         )
  197|     return m, {
  198|         "l3_rows_this_lt": l3_rows_this_lt,
  199|         "unique_bar_open_ts": len(m),
  200|         "run_scoped_rows_ignored": run_scoped_rows_ignored,
  201|     }

### scripts.research.build_bar_matrix:_stream_jsonl  (scripts/research/build_bar_matrix.py:125-130)
  125| def _stream_jsonl(path: Path):
  126|     with path.open(encoding="utf-8") as fh:
  127|         for line in fh:
  128|             line = line.strip()
  129|             if line:
  130|                 yield json.loads(line)

### scripts.research.build_bar_matrix:_engine_state_name  (scripts/research/build_bar_matrix.py:133-143)
  133| def _engine_state_name(output_hash) -> Optional[str]:
  134|     """L3's `output_hash` on a CRT row is `str(CRTState.<NAME>)` == "CRTState.<NAME>"
  135|     (`runtime.layer_trace.LayerTraceEmitter.emit(..., output_hash=curr_state)`, serialized
  136|     via `json.dumps(..., default=str)` over a plain `Enum` — measured, not assumed). Strip
  137|     the class-name prefix so `engine_state_after` sits in the SAME bare-name format as
  138|     `ontology_state`, never a mismatched pair that reads as a formatting bug forever.
  139|     """
  140|     if output_hash is None:
  141|         return None
  142|     s = str(output_hash)
  143|     return s.split(".", 1)[1] if s.startswith("CRTState.") else s

### scripts.research.build_bar_matrix:_default_layer_trace_path  (scripts/research/build_bar_matrix.py:340-350)
  340| def _default_layer_trace_path(instrument: str) -> Path:
  341|     """Resolved from the active production config, never hardcoded (`LayerTraceConfig`
  342|     already owns `output_dir`/`filename_suffix` — reuse it rather than a second literal)."""
  343|     cfg = LayerTraceConfig.from_prod_config()
  344|     if cfg is None:
  345|         raise RuntimeError(
  346|             "build_bar_matrix: layer_trace is disabled in the active production config "
  347|             "(layer_trace.enabled=false) -- no shared trace file to join against. Pass "
  348|             "--no-trace-join to build without an identity join."
  349|         )
  350|     return _ROOT / cfg.output_dir / f"{instrument}{cfg.filename_suffix}"

### scripts.research.build_bar_matrix:build_bar_matrix  (scripts/research/build_bar_matrix.py:353-652)
  353| def build_bar_matrix(
  354|     csv_path: Path,
  355|     *,
  356|     instrument: str,
  357|     timeframe: str,
  358|     limit: int | None = None,
  359|     lt_id: str | None = None,
  360|     layer_trace_path: Path | None = None,
  361|     no_trace_join: bool = False,
  362|     allow_unjoined_bars: bool = False,
  363|     allow_trace_only_bars: bool = False,
  364| ) -> tuple[pd.DataFrame, dict]:
  365|     """Build the per-bar feature+state matrix. Returns (frame, manifest)."""
  366|     t_start = time.time()
  367|     fp_cfg = get_prod_section("feature_pipeline")
  368|     crt_cfg = get_prod_section("crt_engine")
  369|     bt_cfg = get_prod_section("backtest")
  370| 
  371|     magnitude_window = int(fp_cfg["volatility_percentile_window"])
  372|     htf_candles = int(bt_cfg["htf_candles_per_range"])
  373|     # EPIC-84 O1: the same per-symbol resolution the CRT engine and planner use
  374|     from config_layer.production_config import resolve_breakout_disp_threshold
  375|     breakout_thr = resolve_breakout_disp_threshold(crt_cfg, instrument, get_prod_section("params"))
  376| 
  377|     # Admission BEFORE any content is read: identity (dataset_id + hash) -> sequence
  378|     # (L3 validate_dataset) -> D-1..D-4 plausibility. Previously a bare `pd.read_csv`,
  379|     # which made this matrix's provenance coincidental rather than declared (F-039: the
  380|     # L3 gate is NOT universal, and a permissive stream is the sole net removed).
  381|     # `write_report=False` is mandatory -- the fingerprint slot is {symbol}_{tf}.json, so
  382|     # data/mt5/XAUUSD_M15.csv and the forensic data/XAUUSD_M15.csv COLLIDE on one report
  383|     # (corpus_gate.py docstring); the admission is carried in this run's manifest instead.
  384|     # CH-corpus-ssot (2026-10-08): admission + plausibility + the bytes themselves come from
  385|     # the corpus SSOT (corpus_store.load). The hash is computed once, over the exact bytes this
  386|     # matrix is built from — no recompute-and-compare, no second read.
  387|     corpus = corpus_load(csv_path, instrument, plausibility=True)
  388|     csv_path = Path(corpus.path)
  389|     corpus_sha256 = corpus.sha256
  390|     raw = corpus.frame(parse_dates=["timestamp"])
  391|     if limit:
  392|         raw = raw.head(limit)
  393|     raw = raw.reset_index(drop=True)
  394|     raw["_pos"] = range(len(raw))
  395|     n_raw = len(raw)
  396| 
  397|     # ── A. canonical 48-dim vector ───────────────────────────────────────────────
  398|     enriched, vectors = FeaturePipeline(raw.copy()).run()
  399|     if "_pos" not in enriched.columns:
  400|         raise RuntimeError("build_bar_matrix: `_pos` did not survive the pipeline")
  401|     missing = [c for c in CANONICAL_FEATURES if c not in enriched.columns]
  402|     if missing:
  403|         raise RuntimeError(f"build_bar_matrix: canonical columns absent: {missing}")
  404|     if enriched[list(CANONICAL_FEATURES)].isna().any().any():
  405|         raise RuntimeError("build_bar_matrix: NaN present in a canonical column")
  406|     for col in _NON_VECTOR_STATE_INPUTS:
  407|         if col not in enriched.columns:
  408|             raise RuntimeError(
  409|                 f"build_bar_matrix: pipeline did not emit `{col}`; the CRT resolver's "
  410|                 "supply contract cannot be satisfied and states would silently never fire"
  411|             )
  412|     if vectors.shape[1] != len(CANONICAL_FEATURES):
  413|         raise RuntimeError(f"build_bar_matrix: vector width {vectors.shape[1]}")
  414| 
  415|     n_rows = len(enriched)
  416|     pos = enriched["_pos"].astype(int).tolist()
  417|     if pos != sorted(pos) or len(set(pos)) != len(pos):
  418|         raise RuntimeError("build_bar_matrix: `_pos` is not strictly increasing and unique")
  419| 
  420|     rows = enriched.to_dict("records")
  421|     # The pipeline block (every FeaturePipeline column + `_pos`), before any state/CRT column is
  422|     # appended below. Written on its own as `features.parquet` / `features.xlsx`.
  423|     feature_cols = list(enriched.columns)
  424| 
  425|     # ── B. absolute ATR (FM-074). Canonical `atr` is close-relative (FM-041). ─────
  426|     enriched["atr_abs"] = enriched["atr"] * enriched["close"]
  427| 
  428|     # ── C. declared discrete state families ──────────────────────────────────────
  429|     fse = FeatureStateEncoder()
  430|     mse = MagnitudeStateEncoder(state_encoder=fse)
  431|     mcb = MarketContextBuilder(encoder=fse)
  432| 
  433|     vector_states = [fse.classify(r) for r in rows]
  434| 
  435|     # TRAILING window only — see the module docstring. Ranking against the whole corpus
  436|     # would make every magnitude state a function of its own future.
  437|     atr_series = enriched["atr"].tolist()
  438|     mom_series = enriched["momentum_score"].tolist()
  439|     magnitude_states = []
  440|     for i, r in enumerate(rows):
  441|         lo = max(0, i - magnitude_window + 1)
  442|         magnitude_states.append(
  443|             mse.classify_features(
  444|                 r,
  445|                 series_context={
  446|                     "atr": atr_series[lo : i + 1],
  447|                     "momentum_score": mom_series[lo : i + 1],
  448|                 },
  449|             )
  450|         )
  451| 
  452|     for fam in sorted(fse.stateful_features):
  453|         enriched[f"state__{fam}"] = [vs.get(fam) for vs in vector_states]
  454|     for fam in sorted(mse.magnitude_features):
  455|         enriched[f"state__{fam}"] = [ms.get(fam) for ms in magnitude_states]
  456| 
  457|     enriched["context_hash"] = [
  458|         mcb.build_with_magnitude(vector_states[i], magnitude_states[i]).context_hash
  459|         for i in range(n_rows)
  460|     ]
  461| 
  462|     # ── D. per-bar CRT state (declarative resolver, NOT the engine) ──────────────
  463|     # F-069 measured ~88% agreement with the engine and only ~11% EXPANSION recall, on a
  464|     # workflow this program treats as unverified. Stage 0.5 re-measures rather than
  465|     # importing that number. A pattern keyed on a resolved state is a statement about the
  466|     # resolver until that re-measurement says otherwise.
  467|     htf_timeline = build_htf_id_timeline(
  468|         n_raw, candles_per_htf=htf_candles, instrument=instrument
  469|     )
  470|     htf_aligned = [htf_timeline[p] for p in pos]
  471|     resolver = create_resolver(instrument=instrument)
  472|     # C2 (CH-oracle-join-spine): `ontology_state` (this column) and `engine_state_after`
  473|     # (stamped below by the trace join) are DIFFERENT quantities that must never share a
  474|     # column name again (F-069: divergent construction, not a lag). Both names are reused
  475|     # verbatim from `runtime/crt_construction_trace.py`, which already emits exactly these
  476|     # two producer-qualified fields for these two producers — never invent a third pair.
  477|     enriched["ontology_state"] = resolver.resolve_batch(
  478|         rows, enriched["timestamp"].tolist(), htf_ids=htf_aligned
  479|     )
  480|     enriched["htf_window_id"] = htf_aligned
  481| 
  482|     # ── E. parent / HTF dimension (F-075 / F-078) ───────────────────────────────
  483|     # Advances only on a parent close, so it is forward-filled between closes: the bias a
  484|     # bar trades under is the one established by the last COMPLETED parent.
  485|     candles = _load_candles(raw)
  486|     parent_feed = ParentCRTFeed.from_prod_config()
  487|     p_state, p_bias, p_htf, p_obj = [], [], [], []
  488|     if parent_feed is None:
  489|         p_state = p_bias = p_htf = p_obj = [None] * n_raw
  490|     else:
  491|         for c in candles:
  492|             parent_feed.push(c)
  493|             p_state.append(parent_feed.state.value if parent_feed.state else None)
  494|             p_bias.append(parent_feed.bias.value if parent_feed.bias else None)
  495|             p_htf.append(parent_feed.htf_state.value if parent_feed.htf_state else None)
  496|             obj = parent_feed.objective
  497|             p_obj.append(obj.status.value if obj and obj.status else None)
  498|     enriched["parent_track_state"] = [p_state[p] for p in pos]
  499|     enriched["parent_bias"] = [p_bias[p] for p in pos]
  500|     enriched["htf_state"] = [p_htf[p] for p in pos]
  501|     enriched["objective_status"] = [p_obj[p] for p in pos]
  502| 
  503|     # ── F. candle state (4 orthogonal axes) + volatility regime ─────────────────
  504|     cse = CandleStateEncoder()
  505|     window = 60  # covers the encoder's longest lookback (volume_window=50)
  506|     cs_dir, cs_vol, cs_str, cs_trend = [], [], [], []
  507|     for p in pos:
  508|         st = cse.encode(candles[max(0, p - window + 1) : p + 1])
  509|         cs_dir.append(st.direction)
  510|         cs_vol.append(st.vol)
  511|         cs_str.append(st.structure)
  512|         cs_trend.append(st.trend)
  513|     enriched["candle_direction"] = cs_dir
  514|     enriched["candle_vol"] = cs_vol
  515|     enriched["candle_structure"] = cs_str
  516|     enriched["candle_trend"] = cs_trend
  517| 
  518|     regime = RegimeLabeler().label_series(candles)
  519|     enriched["regime_label"] = [regime[p] for p in pos]
  520| 
  521|     # ── G. trade intent — selects tp1_atr_multiplier_<intent> downstream ────────
  522|     # EPIC-84 A3b: one intent PER SIDE (pullback is direction-aware). The engine's strict
  523|     # intent contract is fed EXPLICITLY here: an every-bar matrix has no engine RETEST cache,
  524|     # so FM-027/FM-028 are proxied by the pipeline's FM-021 retest_depth / FM-020
  525|     # disp_strength -- the same quantities the removed engine-side aliases used to supply.
  526|     from config_layer.crt_engine_v2 import Direction as _Dir
  527| 
  528|     def _intent_inputs(r):
  529|         return {
  530|             "displacement_retrace": r["retest_depth"],      # proxy (FM-021 for FM-027)
  531|             "displacement_atr_ratio": r["disp_strength"],   # proxy (FM-020 for FM-028)
  532|             "body_ratio": r["body_ratio"],
  533|             "double_sweep": r["double_sweep"],
  534|             "sweep_detected": r["sweep_detected"],
  535|             "candles_since_sweep": r["candles_since_sweep"],
  536|             "momentum_score": r["momentum_score"],
  537|         }
  538| 
  539|     _inputs = [_intent_inputs(r) for r in rows]
  540|     enriched["trade_intent_long"] = [
  541|         ExecutionEngine._derive_trade_intent(x, breakout_thr, _Dir.LONG) for x in _inputs
  542|     ]
  543|     enriched["trade_intent_short"] = [
  544|         ExecutionEngine._derive_trade_intent(x, breakout_thr, _Dir.SHORT) for x in _inputs
  545|     ]
  546| 
  547|     # ── H. join spine (CH-oracle-join-spine): lt_id/trace_id/bar_open_ts/
  548|     # engine_state_after inherited from L3 — never minted. `bar_idx` is deliberately NOT
  549|     # written: `l3.bar_idx == matrix._pos` is asserted only internally by the join (both
  550|     # equal 78 today, the measured warmup), never promoted to a column — writing it would
  551|     # invite the DENY_RAW_INDEX join (`identity_spine.JOIN_TABLE`).
  552|     resolved_lt_id = lt_id
  553|     if not no_trace_join and resolved_lt_id is None:
  554|         raise RuntimeError(
  555|             "build_bar_matrix: --lt-id is required unless --no-trace-join is passed "
  556|             "(never auto-picks 'the latest' run)"
  557|         )
  558|     resolved_trace_path = layer_trace_path or (
  559|         _default_layer_trace_path(instrument) if not no_trace_join else None
  560|     )
  561|     join_manifest = _join_trace_identity(
  562|         enriched,
  563|         lt_id=resolved_lt_id,
  564|         layer_trace_path=resolved_trace_path,
  565|         instrument=instrument,
  566|         timeframe=timeframe,
  567|         corpus_sha256=corpus_sha256,
  568|         no_trace_join=no_trace_join,
  569|         allow_unjoined_bars=allow_unjoined_bars,
  570|         allow_trace_only_bars=allow_trace_only_bars,
  571|     )
  572| 
  573|     manifest = {
  574|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  575|         "instrument": instrument,
  576|         "timeframe": timeframe,
  577|         "corpus_path": str(csv_path).replace("\\", "/"),
  578|         "corpus_sha256": corpus_sha256,
  579|         # Admission provenance (corpus_gate). `bound=False` means path passthrough: no
  580|         # dataset_id, no hash verification -- the run is unattributable and must be
  581|         # reported as such rather than silently trusted.
  582|         "admission": {
  583|             "dataset_id": corpus.dataset_id,
  584|             "bound": corpus.bound,
  585|             "rewritten": corpus.rewritten,
  586|             "decision": "ADMITTED",   # corpus_store.load raises on REJECT / failed plausibility
  587|             "plausibility": "checked",
  588|         },
  589|         "corpus_provenance": corpus.provenance(),
  590|         "rows_raw": n_raw,
  591|         "rows_emitted": n_rows,
  592|         "warmup_dropped": n_raw - n_rows,
  593|         "schema_version": SCHEMA_VERSION,
  594|         "schema_hash": SCHEMA_HASH,
  595|         "feature_order_hash": FEATURE_ORDER_HASH,
  596|         "canonical_dim": len(CANONICAL_FEATURES),
  597|         "feature_column_count": len(feature_cols),
  598|         "feature_columns": feature_cols,
  599|         **_code_identity(),
  600|         "magnitude_window": magnitude_window,
  601|         "htf_candles_per_range": htf_candles,
  602|         "breakout_disp_threshold": breakout_thr,
  603|         "normalization_basis": fp_cfg["normalization_basis"],
  604|         "timestamp_clock": "UTC",   # corpus SSOT canonical UTC (clock contract); no session basis switch
  605|         "parent_crt_enabled": parent_feed is not None,
  606|         "state_families": sorted(fse.stateful_features) + sorted(mse.magnitude_features),
  607|         "ontology_state_distribution": dict(Counter(enriched["ontology_state"])),
  608|         "trade_intent_distribution": {
  609|             "long": dict(Counter(enriched["trade_intent_long"])),
  610|             "short": dict(Counter(enriched["trade_intent_short"])),
  611|         },
  612|         "regime_distribution": dict(Counter(enriched["regime_label"])),
  613|         "parent_bias_distribution": dict(Counter(enriched["parent_bias"])),
  614|         "build_seconds": round(time.time() - t_start, 1),
  615|         "authority": "research_diagnostic_only",
  616|         "declares": ["SEM-018 population surface"],
  617|         # C2 (CH-oracle-join-spine): the two columns are DIFFERENT quantities that must
  618|         # never be read as one field again (F-069). Self-describing on the artifact, not
  619|         # only in a doc — a reader of just this JSON still gets the distinction.
  620|         "state_column_semantics": {
  621|             "ontology_state": {
  622|                 "producer_module": "features.crt_state_resolver.CRTStateResolver",
  623|                 "producer_callable": "resolve_batch",
  624|                 "construction": "declarative predicate + sticky dwell over the ontology",
  625|                 "finding_ref": "F-069",
  626|                 "forbidden_claim": "CC-L3-FORBIDDEN-JOIN",
  627|             },
  628|             "engine_state_after": {
  629|                 "producer_module": "config_layer.crt_engine_v2",
  630|                 "producer_callable": "process_candle (curr_state)",
  631|                 "construction": "the CRT state machine's own transition, read from the "
  632|                                  "L3 layer-trace row's output_hash",
  633|                 "finding_ref": "F-069",
  634|                 "forbidden_claim": "CC-L3-FORBIDDEN-JOIN",
  635|             },
  636|         },
  637|         **join_manifest,
  638|         "known_contaminated_inputs": {
  639|             "session": (
  640|                 "Timestamps are canonical UTC (corpus SSOT normalized the declared source clock "
  641|                 "once); session/hour_of_day derive from UTC. Matrices built BEFORE the clock "
  642|                 "contract (2026-10-08) carry broker-clock labels and must be regenerated."
  643|             ),
  644|             "ema_spread_momentum_score": (
  645|                 "feature_pipeline.normalization_basis is "
  646|                 f"{fp_cfg['normalization_basis']}; FM-022/FM-023 emit a price-scaled "
  647|                 "quantity, so these two slots saturate and will look uninformative for a "
  648|                 "mechanical reason rather than a market one."
  649|             ),
  650|         },
  651|     }
  652|     return enriched, manifest

### scripts.research.build_bar_matrix:_load_candles  (scripts/research/build_bar_matrix.py:314-337)
  314| def _load_candles(df: pd.DataFrame) -> list:
  315|     """Raw candle series, indexed by ORIGINAL row position.
  316| 
  317|     Producers with internal clocks (the parent feed, the regime labeller, the HTF id
  318|     timeline) must see every bar including warmup, or their phase drifts against the
  319|     engine. They are aligned back onto the surviving rows by `_pos` afterwards.
  320|     """
  321|     # Column zip, not itertuples: itertuples renames any leading-underscore column
  322|     # (`_pos` becomes a positional alias), which would silently break the join key.
  323|     return [
  324|         Candle(
  325|             timestamp=ts,
  326|             open=float(o),
  327|             high=float(h),
  328|             low=float(lo),
  329|             close=float(c),
  330|             volume=float(v),
  331|             index=int(p),
  332|         )
  333|         for ts, o, h, lo, c, v, p in zip(
  334|             df["timestamp"], df["open"], df["high"], df["low"],
  335|             df["close"], df["volume"], df["_pos"],
  336|         )
  337|     ]

### scripts.research.build_bar_matrix:_join_trace_identity  (scripts/research/build_bar_matrix.py:204-290)
  204| def _join_trace_identity(
  205|     enriched: pd.DataFrame,
  206|     *,
  207|     lt_id: Optional[str],
  208|     layer_trace_path: Path,
  209|     instrument: str,
  210|     timeframe: str,
  211|     corpus_sha256: str,
  212|     no_trace_join: bool,
  213|     allow_unjoined_bars: bool,
  214|     allow_trace_only_bars: bool,
  215| ) -> dict:
  216|     """Stamp lt_id / trace_id / bar_open_ts / engine_state_after / trace_join_status /
  217|     instrument / timeframe / corpus_sha256 onto `enriched` IN PLACE (inherited from L3,
  218|     never minted). Returns the manifest fragment.
  219| 
  220|     A value is NEVER blank; it is `JOINED` or a named non-value (`NOT_JOINED` /
  221|     `DECLINED`) — mirrors `layer_trace.py`'s own `NOT_REACHED` discipline.
  222|     """
  223|     n = len(enriched)
  224|     bar_open_ts_col = [normalize_bar_ts(ts) for ts in enriched["timestamp"]]
  225|     enriched["bar_open_ts"] = bar_open_ts_col
  226|     enriched["instrument"] = instrument
  227|     enriched["timeframe"] = timeframe
  228|     enriched["corpus_sha256"] = corpus_sha256
  229| 
  230|     if no_trace_join:
  231|         enriched["lt_id"] = lt_id or "NOT_JOINED"
  232|         enriched["trace_id"] = "NOT_JOINED"
  233|         enriched["engine_state_after"] = "NOT_JOINED"
  234|         enriched["trace_join_status"] = "DECLINED"
  235|         return {
  236|             "lt_id": lt_id, "trace_source_path": None, "trace_join_status": "DECLINED",
  237|             "l3_rows_this_lt": 0, "unique_bar_open_ts": 0,
  238|             "rows_with_trace_id": 0, "rows_without_trace_id": n,
  239|             "trace_bar_ts_absent_from_matrix": 0, "run_scoped_rows_ignored": 0,
  240|             "trace_id_copied_from": "L3.trace_id", "engine_state_after_copied_from": "L3.output_hash",
  241|         }
  242| 
  243|     m, stats = _load_l3_map(
  244|         layer_trace_path, lt_id,
  245|         instrument=instrument, timeframe=timeframe, corpus_sha256=corpus_sha256,
  246|     )
  247|     trace_ids, engine_states, statuses = [], [], []
  248|     unjoined_ts = []
  249|     for ts in bar_open_ts_col:
  250|         hit = m.get(ts)
  251|         if hit is None:
  252|             unjoined_ts.append(ts)
  253|             trace_ids.append("NOT_JOINED")
  254|             engine_states.append("NOT_JOINED")
  255|             statuses.append("NO_L3_ROW")
  256|         else:
  257|             trace_ids.append(hit[0])
  258|             engine_states.append(hit[1] if hit[1] is not None else "NOT_JOINED")
  259|             statuses.append("JOINED")
  260|     if unjoined_ts and not allow_unjoined_bars:
  261|         raise UnjoinedMatrixBars(
  262|             f"build_bar_matrix: {len(unjoined_ts)} of {n} matrix bars have no L3 row for "
  263|             f"lt_id={lt_id} (first 5 bar_open_ts: {unjoined_ts[:5]}). Pass "
  264|             "--allow-unjoined-bars to accept a partial walk, or check the lt_id."
  265|         )
  266|     matrix_ts_set = set(bar_open_ts_col)
  267|     trace_only_ts = sorted(ts for ts in m if ts not in matrix_ts_set)
  268|     if trace_only_ts and not allow_trace_only_bars:
  269|         raise TraceMatrixCoverageMismatch(
  270|             f"build_bar_matrix: {len(trace_only_ts)} L3 bars for lt_id={lt_id} have no "
  271|             f"matrix row (first 5: {trace_only_ts[:5]}). Pass --allow-trace-only-bars "
  272|             "to accept it."
  273|         )
  274|     enriched["lt_id"] = lt_id
  275|     enriched["trace_id"] = trace_ids
  276|     enriched["engine_state_after"] = engine_states
  277|     enriched["trace_join_status"] = statuses
  278|     return {
  279|         "lt_id": lt_id,
  280|         "trace_source_path": str(layer_trace_path).replace("\\", "/"),
  281|         "trace_join_status": "PARTIAL" if unjoined_ts else "COMPLETE",
  282|         "l3_rows_this_lt": stats["l3_rows_this_lt"],
  283|         "unique_bar_open_ts": stats["unique_bar_open_ts"],
  284|         "rows_with_trace_id": n - len(unjoined_ts),
  285|         "rows_without_trace_id": len(unjoined_ts),
  286|         "trace_bar_ts_absent_from_matrix": len(trace_only_ts),
  287|         "run_scoped_rows_ignored": stats["run_scoped_rows_ignored"],
  288|         "trace_id_copied_from": "L3.trace_id",
  289|         "engine_state_after_copied_from": "L3.output_hash",
  290|     }
STUBS (callees outside this flow - signature + first docstring line only)
- governance.identity_spine:resolve_bar  src/governance/identity_spine.py:181  `def resolve_bar(`  - Resolve one trace dict to its frozen-PK key ``(instrument, timeframe, bar_open_ts, corpus_sha256)``.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.production_config:resolve_breakout_disp_threshold  src/config_layer/production_config.py:192  `def resolve_breakout_disp_threshold(`  - Resolve the per-symbol BREAKOUT displacement threshold.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_states:FeatureStateEncoder.__init__  src/features/feature_states.py:68  `def __init__(self, ontology: dict | None = None):`
- features.magnitude_states:MagnitudeStateEncoder.__init__  src/features/magnitude_states.py:106  `def __init__(`
- features.market_context:MarketContextBuilder.__init__  src/features/market_context.py:226  `def __init__(self, encoder: FeatureStateEncoder | None = None,`
- features.crt_state_resolver:build_htf_id_timeline  src/features/crt_state_resolver.py:2472  `def build_htf_id_timeline(`  - Build per-bar HTF window ids using the engine's HTFBuilder semantics.
- features.crt_state_resolver:create_resolver  src/features/crt_state_resolver.py:2521  `def create_resolver(`  - Create a configured CRTStateResolver with optional overrides.
- research.candle_state.encoder:CandleStateEncoder.__init__  src/research/candle_state/encoder.py:72  `def __init__(`
- scripts.research.build_bar_matrix:_code_identity  scripts/research/build_bar_matrix.py:298  `def _code_identity() -> dict:`  - HEAD sha + whether tracked files differ from it. `None` = git unavailable, not clean.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4], ?.frame[2], ?.from_prod_config[33], ?.provenance[2], ?.push[6], config_layer.crt_engine_v2.Candle, interpreters.regime_observer.RegimeLabeler

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0390 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0390 (tier D) - root scripts.research.build_clean_labels_tn_env:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _iter_opportunities
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_clean_labels_tn_env:main  (scripts/research/build_clean_labels_tn_env.py:50-131)
   50| def main(argv=None) -> int:
   51|     ap = argparse.ArgumentParser(description=__doc__)
   52|     ap.add_argument(
   53|         "--opportunities",
   54|         default="logs/BNBUSDT/bnbusdt_training_20260524/opportunities.jsonl",
   55|     )
   56|     ap.add_argument("--candles", default="data/BNBUSDT_M15.csv")
   57|     ap.add_argument("--instrument", default="BNBUSDT")
   58|     ap.add_argument("--max-units", type=int, default=None, help="cap clean rows written")
   59|     ap.add_argument("--max-scan", type=int, default=None, help="cap source lines read")
   60|     ap.add_argument(
   61|         "--out-dir",
   62|         default=None,
   63|         help="default results/clean_labels/<instrument>/<run_id>/",
   64|     )
   65|     args = ap.parse_args(argv)
   66| 
   67|     opp_path = ROOT / args.opportunities
   68|     candle_path = ROOT / args.candles
   69|     if args.instrument.upper() == "XAUUSD":
   70|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   71|         candle_path = Path(guard_xauusd_csv_path(str(candle_path), args.instrument))
   72|     if not opp_path.is_file():
   73|         print(f"ERROR: opportunities not found: {opp_path}")
   74|         return 2
   75|     if not candle_path.is_file():
   76|         print(f"ERROR: candles not found: {candle_path}")
   77|         return 2
   78| 
   79|     run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
   80|     out_dir = (
   81|         Path(args.out_dir)
   82|         if args.out_dir
   83|         else ROOT / "results" / "clean_labels" / args.instrument / run_id
   84|     )
   85|     if not out_dir.is_absolute():
   86|         out_dir = ROOT / out_dir
   87| 
   88|     print(f"[clean-labels] protocol={PROTOCOL_ID} tp2_policy={TP2_POLICY}")
   89|     print(f"[clean-labels] loading candles {candle_path}")
   90|     candles, ts_to_idx, _ = load_candles(candle_path)
   91|     print(f"[clean-labels] candles={len(candles)} loading opportunities {opp_path}")
   92| 
   93|     cfg = BuildConfig(
   94|         instrument=args.instrument,
   95|         max_units=args.max_units,
   96|         source_path=str(args.opportunities),
   97|         candle_path=str(args.candles),
   98|         builder_entrypoint="scripts/research/build_clean_labels_tn_env.py",
   99|     )
  100|     records = list(_iter_opportunities(opp_path, args.max_scan))
  101|     print(f"[clean-labels] scanned={len(records)} building…")
  102|     result = build_dataset(records, candles, ts_to_idx, cfg)
  103|     paths = write_dataset_artifacts(result, out_dir)
  104| 
  105|     # LATEST pointer (instrument-scoped)
  106|     latest = ROOT / "results" / "clean_labels" / args.instrument / "LATEST"
  107|     latest.mkdir(parents=True, exist_ok=True)
  108|     (latest / "pointer.json").write_text(
  109|         json.dumps(
  110|             {
  111|                 "run_id": run_id,
  112|                 "out_dir": str(out_dir),
  113|                 "protocol_id": PROTOCOL_ID,
  114|                 "protocol_hash": result.protocol_hash,
  115|                 "n_clean": result.n_clean,
  116|                 "train_eligible": result.train_eligible,
  117|                 "paths": paths,
  118|             },
  119|             indent=2,
  120|         ),
  121|         encoding="utf-8",
  122|     )
  123| 
  124|     print(f"[clean-labels] n_raw={result.n_raw} n_clean={result.n_clean} "
  125|           f"train_eligible={result.train_eligible} (floor={MIN_SAMPLES_TRAIN_ELIGIBLE})")
  126|     print(f"[clean-labels] skips={result.skips}")
  127|     print(f"[clean-labels] agreement={result.agreement}")
  128|     print(f"[clean-labels] protocol_hash={result.protocol_hash}")
  129|     print(f"[clean-labels] wrote {out_dir}")
  130|     print(f"[clean-labels] GATE_L_DATASET={'PASS' if result.train_eligible else 'BELOW_FLOOR'}")
  131|     return 0 if result.n_clean > 0 else 1

### scripts.research.build_clean_labels_tn_env:_iter_opportunities  (scripts/research/build_clean_labels_tn_env.py:36-47)
   36| def _iter_opportunities(path: Path, max_scan: int | None):
   37|     with path.open(encoding="utf-8") as fh:
   38|         for i, line in enumerate(fh):
   39|             if max_scan is not None and i >= max_scan:
   40|                 break
   41|             line = line.strip()
   42|             if not line:
   43|                 continue
   44|             try:
   45|                 yield json.loads(line)
   46|             except json.JSONDecodeError:
   47|                 continue
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.clean_labels.builder:build_dataset  src/research/clean_labels/builder.py:386  `def build_dataset(`  - Build clean-label rows. Never uses stream outcome/mfe as primary y.
- research.clean_labels.builder:write_dataset_artifacts  src/research/clean_labels/builder.py:466  `def write_dataset_artifacts(`  - Write clean JSONL + sidecar metadata + rederive report. Returns path map.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
load_candles, research.clean_labels.builder.BuildConfig

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0391 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0391 (tier D) - root scripts.research.build_crt_zone_crosstab:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_crt_zone_crosstab:main  (scripts/research/build_crt_zone_crosstab.py:14-73)
   14| def main() -> int:
   15|     ap = argparse.ArgumentParser(description="CRT × Zone geometry relevance cross-tab")
   16|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
   17|     ap.add_argument("--instrument", default="XAUUSD")
   18|     ap.add_argument("--out-dir", default="results/zone_maps")
   19|     ap.add_argument("--stem", default="xauusd_phase1_crt_zone_crosstab")
   20|     ap.add_argument("--no-guard-xauusd", action="store_true")
   21|     args = ap.parse_args()
   22| 
   23|     csv_path = args.csv
   24|     if not args.no_guard_xauusd and args.instrument.upper() == "XAUUSD":
   25|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   26| 
   27|         csv_path = str(guard_xauusd_csv_path(csv_path, "XAUUSD"))
   28| 
   29|     from research.zone_mapping.crt_zone_crosstab import (
   30|         collect_crt_zone_joint_labels,
   31|         compute_crt_zone_crosstab,
   32|         crosstab_to_markdown,
   33|     )
   34|     from research.zone_mapping.historical_zone_mapper import ZoneMapConfig
   35|     from research.zone_mapping.build_corpus_zone_map import _registry_zone_ids
   36| 
   37|     zcfg = ZoneMapConfig.from_prod_engine_runner()
   38|     print(f"Collecting CRT×Zone joint labels on {csv_path} …", flush=True)
   39|     labels = collect_crt_zone_joint_labels(
   40|         csv_path, instrument=args.instrument, zone_config=zcfg
   41|     )
   42|     print(f"joint bars={len(labels)}", flush=True)
   43|     xt = compute_crt_zone_crosstab(
   44|         labels, registry_zone_ids=_registry_zone_ids(zcfg.registry_path)
   45|     )
   46|     xt["meta"] = {
   47|         "instrument": args.instrument,
   48|         "csv_path": csv_path,
   49|         "registry_path": zcfg.registry_path,
   50|         "feature_cluster_similarity_cluster_threshold": zcfg.feature_cluster_similarity_cluster_threshold,
   51|         "n_labels": len(labels),
   52|     }
   53| 
   54|     out = Path(args.out_dir)
   55|     out.mkdir(parents=True, exist_ok=True)
   56|     jp = out / f"{args.stem}.json"
   57|     mp = out / f"{args.stem}.md"
   58|     jp.write_text(json.dumps(xt, indent=2), encoding="utf-8")
   59|     mp.write_text(
   60|         crosstab_to_markdown(
   61|             xt, title=f"CRT State × Zone — {args.instrument} Phase-1"
   62|         ),
   63|         encoding="utf-8",
   64|     )
   65|     print(f"wrote {jp}")
   66|     print(f"wrote {mp}")
   67|     print("Top concentrations:")
   68|     for r in (xt.get("concentrations") or [])[:10]:
   69|         print(
   70|             f"  {r['crt_state']:16s} × {r['zone_id']}: "
   71|             f"n={r['count']} lift={r['lift']:.2f} P(z|s)={r['p_zone_given_state']:.3f}"
   72|         )
   73|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels  src/research/zone_mapping/crt_zone_crosstab.py:68  `def collect_crt_zone_joint_labels(`  - Align CRT post-candle state with mapper best_zone_id on every post-init bar.
- research.zone_mapping.crt_zone_crosstab:compute_crt_zone_crosstab  src/research/zone_mapping/crt_zone_crosstab.py:202  `def compute_crt_zone_crosstab(`  - Build count matrices, conditionals, lift, and entry-event tables.
- research.zone_mapping.build_corpus_zone_map:_registry_zone_ids  src/research/zone_mapping/build_corpus_zone_map.py:28  `def _registry_zone_ids(registry_path: str) -> list[str]:`
- research.zone_mapping.crt_zone_crosstab:crosstab_to_markdown  src/research/zone_mapping/crt_zone_crosstab.py:363  `def crosstab_to_markdown(xt: Mapping[str, Any], *, title: str = "CRT State × Zone Cross-Tab") -> str:`
- research.zone_mapping.historical_zone_mapper:ZoneMapConfig.from_prod_engine_runner  src/research/zone_mapping/historical_zone_mapper.py:58  `def from_prod_engine_runner(cls) -> "ZoneMapConfig":`  - Load knobs from active production engine_runner (fail-closed).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0393 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0393 (tier D) - root scripts.research.build_episodes:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _iter_jsonl
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_episodes:main  (scripts/research/build_episodes.py:64-184)
   64| def main(argv=None) -> int:
   65|     ap = argparse.ArgumentParser(description=__doc__)
   66|     ap.add_argument("--instrument", default="BNBUSDT")
   67|     ap.add_argument("--population", default="DETECTION_STREAM",
   68|                     choices=["DETECTION_STREAM", "SPINE_TRADE"],
   69|                     help="HYPOTHESIS_SIGNAL lands in a later phase")
   70|     ap.add_argument("--trades", default=None,
   71|                     help="SPINE_TRADE only: path to {INSTRUMENT}_trades.csv")
   72|     ap.add_argument("--probe-ledger", action="store_true",
   73|                     help="SPINE_TRADE only: report ledger completeness and exit")
   74|     ap.add_argument("--opportunities",
   75|                     default="logs/BNBUSDT/bnbusdt_training_20260524/opportunities.jsonl")
   76|     ap.add_argument("--candles", default="data/BNBUSDT_M15.csv")
   77|     ap.add_argument("--max-forward", type=int, default=MAX_FORWARD)
   78|     ap.add_argument("--max-units", type=int, default=None, help="cap episodes built")
   79|     ap.add_argument("--max-scan", type=int, default=None, help="cap source lines read")
   80|     ap.add_argument("--observation-only", action="store_true",
   81|                     help="drop the regenerable Derived cache from storage")
   82|     ap.add_argument("--sizing-probe", action="store_true",
   83|                     help="measure bytes/episode and exit without writing a corpus")
   84|     ap.add_argument("--out-root", default=None)
   85|     args = ap.parse_args(argv)
   86| 
   87|     candle_path = ROOT / args.candles
   88|     if not candle_path.is_file():
   89|         print(f"ERROR: candles not found: {candle_path}")
   90|         return 2
   91| 
   92|     protocol_hash = compute_protocol_hash({"instrument": args.instrument})
   93| 
   94|     if args.population == "SPINE_TRADE":
   95|         if not args.trades:
   96|             print("ERROR: --trades is required for SPINE_TRADE")
   97|             return 2
   98|         trades_path = ROOT / args.trades
   99|         if not trades_path.is_file():
  100|             print(f"ERROR: trades ledger not found: {trades_path}")
  101|             return 2
  102| 
  103|         rows = read_ledger(trades_path)
  104|         probe = probe_ledger(rows)
  105|         print("-- ledger completeness probe --")
  106|         print(json.dumps(probe, indent=2))
  107|         if not probe["required_present"]:
  108|             print("ERROR: ledger missing required columns — refusing to synthesize them")
  109|             return 2
  110|         if args.probe_ledger:
  111|             return 0
  112| 
  113|         candles, ts_to_idx, _ = load_candles(candle_path)
  114|         episodes, skips = project_ledger(
  115|             rows, candles, ts_to_idx,
  116|             instrument=args.instrument,
  117|             max_forward=args.max_forward,
  118|             protocol_hash=protocol_hash,
  119|             cache_derived=not args.observation_only,
  120|             candle_source=str(candle_path.relative_to(ROOT)),
  121|             source_run_id=trades_path.parent.name,
  122|         )
  123|         parity = entry_geometry_parity(episodes, rows, candles)
  124|         print(f"\nentry-geometry parity: "
  125|               f"{'OK' if parity['ok'] else 'MISMATCH ' + str(parity['mismatches'][:3])} "
  126|               f"({parity['n']} trades)")
  127|         if not parity["ok"]:
  128|             return 1
  129|     else:
  130|         opp_path = ROOT / args.opportunities
  131|         if not opp_path.is_file():
  132|             print(f"ERROR: opportunities not found: {opp_path}")
  133|             return 2
  134|         candles, ts_to_idx, _ = load_candles(candle_path)
  135|         episodes, skips = project_stream(
  136|             _iter_jsonl(opp_path, args.max_scan),
  137|             candles, ts_to_idx,
  138|             instrument=args.instrument,
  139|             max_forward=args.max_forward,
  140|             max_units=args.max_units,
  141|             protocol_hash=protocol_hash,
  142|             cache_derived=not args.observation_only,
  143|             candle_source=str(candle_path.relative_to(ROOT)),
  144|             source_run_id=opp_path.parent.name,
  145|         )
  146| 
  147|     print(f"protocol      : {PROTOCOL_ID} ({protocol_hash[:16]})")
  148|     print(f"instrument    : {args.instrument}  population: {args.population}")
  149|     print(f"candles       : {len(candles)} bars from {candle_path.name}")
  150|     print(f"episodes built: {len(episodes)}")
  151|     print(f"skips         : {json.dumps(skips, sort_keys=True)}")
  152| 
  153|     if not episodes:
  154|         print("no episodes built — nothing written")
  155|         return 1
  156| 
  157|     if args.sizing_probe:
  158|         probe = sizing_probe(episodes)
  159|         print("\n-- sizing probe (P5 gate) --")
  160|         print(json.dumps(probe, indent=2))
  161|         full_stream = 139_942  # F-022 detection count, BNBUSDT reference corpus
  162|         per = probe["gz_bytes_per_episode_observation_only"]
  163|         print(f"\nextrapolated full DETECTION_STREAM ({full_stream:,} units, observation-only): "
  164|               f"{per * full_stream / 1e9:.2f} GB")
  165|         return 0
  166| 
  167|     root = Path(args.out_root) if args.out_root else default_root(ROOT)
  168|     out_dir = corpus_dir(root, args.population, args.instrument)
  169|     run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
  170|     out_dir = out_dir / run_id
  171| 
  172|     manifest = write_episodes(episodes, out_dir,
  173|                               cache_derived=not args.observation_only)
  174|     manifest["skips"] = skips
  175|     manifest["protocol_id"] = PROTOCOL_ID
  176|     manifest["protocol_hash"] = protocol_hash
  177|     (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
  178| 
  179|     check = verify_corpus(manifest["path"])
  180|     print(f"\nwrote         : {manifest['path']}")
  181|     print(f"bytes         : {manifest['bytes_on_disk']:,} "
  182|           f"({manifest['bytes_per_episode']:,} B/episode)")
  183|     print(f"hash verify   : {'OK' if check['ok'] else 'MISMATCH ' + str(check)}")
  184|     return 0 if check["ok"] else 1

### scripts.research.build_episodes:_iter_jsonl  (scripts/research/build_episodes.py:50-61)
   50| def _iter_jsonl(path: Path, max_scan: int | None):
   51|     with path.open(encoding="utf-8") as fh:
   52|         for i, line in enumerate(fh):
   53|             if max_scan is not None and i >= max_scan:
   54|                 break
   55|             line = line.strip()
   56|             if not line:
   57|                 continue
   58|             try:
   59|                 yield json.loads(line)
   60|             except json.JSONDecodeError:
   61|                 continue
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.protocol:compute_protocol_hash  src/research/episodes/protocol.py:165  `def compute_protocol_hash(extra: dict[str, Any] | None = None) -> str:`  - Stable SHA-256 over freeze_block (+ optional scope, e.g. instrument).
- research.episodes.projectors.spine:read_ledger  src/research/episodes/projectors/spine.py:62  `def read_ledger(path: Path | str) -> list[dict[str, str]]:`
- research.episodes.projectors.spine:probe_ledger  src/research/episodes/projectors/spine.py:67  `def probe_ledger(rows: Sequence[dict[str, str]]) -> dict[str, Any]:`  - Report what the ledger can and cannot support. Never synthesizes a field.
- research.episodes.projectors.spine:project_ledger  src/research/episodes/projectors/spine.py:171  `def project_ledger(`
- research.episodes.projectors.spine:entry_geometry_parity  src/research/episodes/projectors/spine.py:201  `def entry_geometry_parity(episodes: Sequence[OpportunityEpisode],`  - Every projected entry must reproduce its ledger row exactly.
- research.episodes.projectors.detection:project_stream  src/research/episodes/projectors/detection.py:130  `def project_stream(`  - Project a whole stream. Returns (episodes, skip counts).
- research.episodes.store:sizing_probe  src/research/episodes/store.py:184  `def sizing_probe(episodes: Sequence[OpportunityEpisode]) -> dict[str, Any]:`  - Measured bytes/episode for both storage modes — the P5 gate's instrument.
- research.episodes.store:default_root  src/research/episodes/store.py:98  `def default_root(repo_root: Path | str) -> Path:`
- research.episodes.store:corpus_dir  src/research/episodes/store.py:94  `def corpus_dir(root: Path | str, population: str, instrument: str) -> Path:`
- research.episodes.store:write_episodes  src/research/episodes/store.py:105  `def write_episodes(`  - Write a corpus shard. Returns a manifest (counts, bytes, hashes).
- research.episodes.store:verify_corpus  src/research/episodes/store.py:165  `def verify_corpus(path: Path | str) -> dict[str, Any]:`  - Re-derive every stored content_hash and report mismatches.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
load_candles

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0400 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0400 (tier D) - root scripts.research.build_rr_dataset_from_clean_labels:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _resolve_clean_labels -> build -> _iter_rows
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_rr_dataset_from_clean_labels:main  (scripts/research/build_rr_dataset_from_clean_labels.py:160-225)
  160| def main(argv=None) -> int:
  161|     ap = argparse.ArgumentParser(description=__doc__,
  162|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  163|     ap.add_argument("--instrument", default="XAUUSD")
  164|     ap.add_argument("--run-id", "--run", dest="run_id", required=True,
  165|                     help="Run ID scoping the output path: models/{instrument}/{run_id}/")
  166|     ap.add_argument("--clean-labels", default=None,
  167|                     help="Explicit clean_labels.jsonl path (default: instrument LATEST pointer)")
  168|     ap.add_argument("--output", default=None,
  169|                     help="Explicit output path (default: models/{instrument}/{run_id}/rr_dataset.json)")
  170|     args = ap.parse_args(argv)
  171| 
  172|     src_path = _resolve_clean_labels(args.instrument, args.clean_labels)
  173|     if not src_path.is_file():
  174|         raise SystemExit(f"clean labels not found: {src_path}")
  175| 
  176|     out_path = (
  177|         Path(args.output)
  178|         if args.output
  179|         else ROOT / "models" / args.instrument / args.run_id / "rr_dataset.json"
  180|     )
  181|     if not out_path.is_absolute():
  182|         out_path = ROOT / out_path
  183| 
  184|     print(f"[rr-adapter] protocol={PROTOCOL_ID} dim={LEGACY_FEATURE_DIM}")
  185|     print(f"[rr-adapter] source={src_path}")
  186| 
  187|     X, y_rr, y_win, skips = build(_iter_rows(src_path), args.instrument)
  188|     print(f"[rr-adapter] usable={len(X)} skips={skips}")
  189| 
  190|     # Reuse the shared, width-agnostic degeneracy gate (empty / all-zero RR /
  191|     # single-class labels). It does not width-check, so it is safe at 38.
  192|     validate_dataset_integrity(X, y_rr, y_win)
  193| 
  194|     payload = {
  195|         "n_samples": len(X),
  196|         "n_features": LEGACY_FEATURE_DIM,
  197|         "feature_names": list(LEGACY_FEATURE_NAMES),
  198|         "schema_hash": LEGACY_SCHEMA_HASH,
  199|         "X": X,
  200|         "y_rr": y_rr,
  201|         "y_win": y_win,
  202|         "provenance": {
  203|             "builder": "scripts/research/build_rr_dataset_from_clean_labels.py",
  204|             "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  205|             "instrument": args.instrument,
  206|             "run_id": args.run_id,
  207|             "source_dataset": str(src_path),
  208|             "label_protocol": PROTOCOL_ID,
  209|             "label_authority": "forward_walk(intrabar_fixed) + cost — NOT the F-022 stream",
  210|             "y_rr_field": "y_R_net",
  211|             "y_win_field": "y_tp1",
  212|             "excluded_features": ["macd_hist_raw"],
  213|             "skips": skips,
  214|             "authority": "RESEARCH_ONLY — no promote, no production wire",
  215|         },
  216|     }
  217| 
  218|     out_path.parent.mkdir(parents=True, exist_ok=True)
  219|     out_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
  220| 
  221|     pos = sum(y_win)
  222|     print(f"[rr-adapter] win balance: {pos} pos / {len(y_win) - pos} neg")
  223|     print(f"[rr-adapter] y_rr range: {min(y_rr):.4f} .. {max(y_rr):.4f}")
  224|     print(f"[rr-adapter] wrote {out_path}")
  225|     return 0

### scripts.research.build_rr_dataset_from_clean_labels:_resolve_clean_labels  (scripts/research/build_rr_dataset_from_clean_labels.py:77-90)
   77| def _resolve_clean_labels(instrument: str, explicit: str | None) -> Path:
   78|     """Explicit path wins; otherwise follow the instrument's LATEST pointer."""
   79|     if explicit:
   80|         p = Path(explicit)
   81|         return p if p.is_absolute() else ROOT / p
   82| 
   83|     pointer = ROOT / "results" / "clean_labels" / instrument / "LATEST" / "pointer.json"
   84|     if not pointer.is_file():
   85|         raise SystemExit(
   86|             f"No clean-labels LATEST pointer at {pointer}. "
   87|             f"Run scripts/research/build_clean_labels_tn_env.py --instrument {instrument} first."
   88|         )
   89|     payload = json.loads(pointer.read_text(encoding="utf-8"))
   90|     return Path(payload["paths"]["dataset"])

### scripts.research.build_rr_dataset_from_clean_labels:build  (scripts/research/build_rr_dataset_from_clean_labels.py:105-157)
  105| def build(rows_iter, instrument: str) -> tuple[list, list, list, dict]:
  106|     """Reshape clean-label rows into (X, y_rr, y_win, skip_counts)."""
  107|     X: list[list[float]] = []
  108|     y_rr: list[float] = []
  109|     y_win: list[int] = []
  110|     skips = {
  111|         "wrong_instrument": 0,
  112|         "bad_vector_width": 0,
  113|         "missing_y_R_net": 0,
  114|         "missing_y_tp1": 0,
  115|         "non_finite": 0,
  116|     }
  117| 
  118|     for r in rows_iter:
  119|         if r.get("instrument") and r["instrument"] != instrument:
  120|             skips["wrong_instrument"] += 1
  121|             continue
  122| 
  123|         vec = r.get("feature_vector")
  124|         if not isinstance(vec, list) or len(vec) != LEGACY_FEATURE_DIM:
  125|             skips["bad_vector_width"] += 1
  126|             continue
  127| 
  128|         rr = r.get("y_R_net")
  129|         if rr is None:
  130|             skips["missing_y_R_net"] += 1
  131|             continue
  132| 
  133|         win = r.get("y_tp1")
  134|         if win is None:
  135|             skips["missing_y_tp1"] += 1
  136|             continue
  137| 
  138|         try:
  139|             fvec = [float(v) for v in vec]
  140|             frr = float(rr)
  141|             fwin = int(float(win) > 0.5)
  142|         except (TypeError, ValueError):
  143|             skips["non_finite"] += 1
  144|             continue
  145| 
  146|         if not all(v == v and v not in (float("inf"), float("-inf")) for v in fvec):
  147|             skips["non_finite"] += 1
  148|             continue
  149|         if frr != frr:
  150|             skips["non_finite"] += 1
  151|             continue
  152| 
  153|         X.append(fvec)
  154|         y_rr.append(frr)
  155|         y_win.append(fwin)
  156| 
  157|     return X, y_rr, y_win, skips

### scripts.research.build_rr_dataset_from_clean_labels:_iter_rows  (scripts/research/build_rr_dataset_from_clean_labels.py:93-102)
   93| def _iter_rows(path: Path):
   94|     with path.open(encoding="utf-8") as fh:
   95|         for line in fh:
   96|             line = line.strip()
   97|             if not line:
   98|                 continue
   99|             try:
  100|                 yield json.loads(line)
  101|             except json.JSONDecodeError:
  102|                 continue
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.rr.rr_dataset_builder:validate_dataset_integrity  src/config_layer/rr/rr_dataset_builder.py:214  `def validate_dataset_integrity(`  - Hard validation: dataset must be non-degenerate.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0402 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0402 (tier D) - root scripts.research.build_trace_corpus:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _collect_family_parallel -> _collect_signals -> _trace -> _null_features -> _collect_family -> _feature_lookup
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_trace_corpus:main  (scripts/research/build_trace_corpus.py:187-267)
  187| def main(argv=None) -> int:
  188|     ap = argparse.ArgumentParser(prog="build_trace_corpus",
  189|                                  description="Descriptive Mathematical Trace Corpus (XAUUSD toy+spine)")
  190|     ap.add_argument("--families", choices=["toy", "all"], default="all",
  191|                     help="'toy' = expansion_breakout+mean_reversion; 'all' also adds spine (n=1)")
  192|     ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1),
  193|                     help="parallel forward_walk workers; 1 = sequential run_instrument (determinism reference)")
  194|     ap.add_argument("--out-dir", default=None, help="output dir (default the canonical corpus dir)")
  195|     ap.add_argument("--only", default=None,
  196|                     help="restrict to a single family (skips others + spine) — used by the determinism test")
  197|     args = ap.parse_args(argv)
  198| 
  199|     def _collect(fam: str, cfg: ResearchConfig) -> list[dict]:
  200|         if args.jobs and args.jobs > 1:
  201|             return _collect_family_parallel(fam, cfg, guarded, candles, by_pos, args.jobs)
  202|         return _collect_family(fam, cfg, guarded, candles, by_pos)
  203| 
  204|     out_dir = Path(args.out_dir) if args.out_dir else OUT_DIR
  205|     out_dir.mkdir(parents=True, exist_ok=True)
  206|     guarded = guard_xauusd_csv_path("data/XAUUSD_M15.csv", INSTRUMENT)
  207|     candles = list(CandleLoader(guarded, INSTRUMENT).stream())
  208|     for i, c in enumerate(candles):
  209|         c.index = i
  210|     safe_print(f"Loaded {len(candles)} candles; building PIT feature matrix...")
  211|     by_pos = _feature_lookup(candles)
  212| 
  213|     toy_cfg = ResearchConfig.from_file(TOY_CONFIG)
  214|     per_family_counts: dict[str, int] = {}
  215|     combined: list[dict] = []
  216| 
  217|     toy_families = [args.only] if args.only else TOY_FAMILIES
  218|     for fam in toy_families:
  219|         rows = _collect(fam, toy_cfg)
  220|         (out_dir / f"{fam}.jsonl").write_text(
  221|             "\n".join(json.dumps(r) for r in rows) + ("\n" if rows else ""), encoding="utf-8")
  222|         per_family_counts[fam] = len(rows)
  223|         combined.extend(rows)
  224|         safe_print(f"  {fam}: {len(rows)} traces")
  225| 
  226|     if args.families == "all" and not args.only:
  227|         os.environ["RESEARCH_SPINE_CONFIG"] = SPINE_CONFIG
  228|         spine_cfg = ResearchConfig.from_file(SPINE_CONFIG)
  229|         rows = _collect("spine", spine_cfg)
  230|         (out_dir / "spine.jsonl").write_text(
  231|             "\n".join(json.dumps(r) for r in rows) + ("\n" if rows else ""), encoding="utf-8")
  232|         per_family_counts["spine"] = len(rows)
  233|         combined.extend(rows)
  234|         safe_print(f"  spine: {len(rows)} traces")
  235| 
  236|     (out_dir / "trace_corpus.jsonl").write_text(
  237|         "\n".join(json.dumps(r) for r in combined) + ("\n" if combined else ""), encoding="utf-8")
  238|     try:
  239|         pd.DataFrame(combined).to_parquet(out_dir / "trace_corpus.parquet", index=False)
  240|     except Exception as exc:  # noqa: BLE001 — parquet is a convenience, JSONL is canonical
  241|         safe_print(f"  (parquet skipped: {exc})")
  242| 
  243|     assertions = {
  244|         "descriptive_only": True, "non_promotable": True,
  245|         "corpus_status": PHASE1_STATUS,
  246|         "n_features": len(CANONICAL_FEATURES),
  247|         "per_family_rows": per_family_counts, "total_rows": len(combined),
  248|         "note": "PIT features (causal FeaturePipeline) at entry joined to no-lookahead forward_walk outcome; "
  249|                 "describes failure STRUCTURE, NOT profit; information not authority (D-04, §6.5); no edge claim",
  250|     }
  251|     manifest = build_manifest(
  252|         command="python scripts/research/build_trace_corpus.py",
  253|         argv=sys.argv,
  254|         validation_lens="trace_corpus_descriptive",
  255|         exit_model="intrabar_fixed",
  256|         cost_model_bps=int(toy_cfg.round_trip_bps),
  257|         label_source="forward_walk_intrabar_fixed",
  258|         instruments=[INSTRUMENT], timeframe="M15",
  259|         data_source="local_csv_mt5", network="none", dry_run=True,
  260|         intended_work_item_id="WI-005",
  261|     )
  262|     run_dir = RUNS_DIR / manifest["run_id"]
  263|     write_run(run_dir, manifest, assertions)
  264| 
  265|     safe_print(f"\nTrace corpus -> {OUT_DIR} (total {len(combined)} traces) | manifest -> {run_dir}")
  266|     safe_print("DESCRIPTIVE / UNTRUSTED_RAW / non-promotable — no edge claim (§6.5).")
  267|     return 0

### scripts.research.build_trace_corpus:_collect_family_parallel  (scripts/research/build_trace_corpus.py:168-184)
  168| def _collect_family_parallel(family: str, cfg: ResearchConfig, guarded: str, candles: list,
  169|                              by_pos: dict[int, dict], jobs: int) -> list[dict]:
  170|     sigs = _collect_signals(get_hypothesis(family), candles, cfg)
  171|     with ProcessPoolExecutor(
  172|         max_workers=jobs, initializer=_init_worker,
  173|         initargs=(guarded, INSTRUMENT, cfg.max_forward, cfg.entry_ttl, cfg.trail_mult, cfg.exit_model),
  174|     ) as ex:
  175|         outcomes = [oc for oc in ex.map(_fw_worker, sigs, chunksize=256) if oc is not None]
  176|     rows: list[dict] = []
  177|     n = len(candles)
  178|     for i, oc in enumerate(outcomes):
  179|         ei = int(oc.signal.entry_index)
  180|         entry_ts = str(getattr(candles[ei], "timestamp", "")) if 0 <= ei < n else ""
  181|         r = _trace(family, oc, by_pos.get(ei, _null_features()), entry_ts)
  182|         r["trade_id"] = f"{family}_{i:06d}"
  183|         rows.append(r)
  184|     return rows

### scripts.research.build_trace_corpus:_collect_signals  (scripts/research/build_trace_corpus.py:152-165)
  152| def _collect_signals(hyp, candles: list, cfg: ResearchConfig) -> list:
  153|     """Replicates HypothesisRunner.run_instrument's detection loop EXACTLY (order + apply_signal_defaults),
  154|     emitting (Signal, kind) pairs but NOT running forward_walk (that is parallelized)."""
  155|     ctx = {"instrument": INSTRUMENT}
  156|     sigs: list = []
  157|     n = len(candles)
  158|     for i in range(cfg.warmup, n):
  159|         lo = max(0, i - cfg.window_size + 1)
  160|         window = candles[lo:i + 1]
  161|         for s in hyp.detect(window, {}, ctx):
  162|             if cfg.apply_signal_defaults:
  163|                 s = dataclasses.replace(s, sl_atr_mult=cfg.sl_atr_mult, tp_atr_mult=cfg.tp_atr_mult)
  164|             sigs.append((s, "oco" if s.direction == "oco" else "std"))
  165|     return sigs

### scripts.research.build_trace_corpus:_trace  (scripts/research/build_trace_corpus.py:72-87)
   72| def _trace(family: str, outcome, feats: dict, entry_ts: str) -> dict:
   73|     s = outcome.signal
   74|     row = {
   75|         "trade_id": None,  # filled by caller (family + running index)
   76|         "family": family, "instrument": INSTRUMENT, "timeframe": "M15",
   77|         "entry_index": int(s.entry_index), "entry_timestamp": entry_ts,
   78|         "direction": s.direction, "entry": float(s.entry),
   79|         "atr": float(s.atr), "sl_atr_mult": float(s.sl_atr_mult), "tp_atr_mult": float(s.tp_atr_mult),
   80|         "outcome": outcome.outcome, "rr_achieved": outcome.rr_achieved,
   81|         "mfe": outcome.mfe, "mae": outcome.mae, "duration_candles": outcome.duration_candles,
   82|         "time_to_tp": outcome.time_to_tp, "time_to_failure": outcome.time_to_failure,
   83|         "reached_1r": bool(outcome.reached_1r),
   84|     }
   85|     for name in CANONICAL_FEATURES:
   86|         row[f"feature_{name}"] = feats.get(name)
   87|     return row

### scripts.research.build_trace_corpus:_collect_family  (scripts/research/build_trace_corpus.py:90-102)
   90| def _collect_family(family: str, cfg: ResearchConfig, guarded: str, candles: list,
   91|                     by_pos: dict[int, dict]) -> list[dict]:
   92|     runner = HypothesisRunner(cfg)
   93|     _, outcomes = runner.run_instrument(get_hypothesis(family), guarded, INSTRUMENT)
   94|     rows: list[dict] = []
   95|     n = len(candles)
   96|     for i, oc in enumerate(outcomes):
   97|         ei = int(oc.signal.entry_index)
   98|         entry_ts = str(getattr(candles[ei], "timestamp", "")) if 0 <= ei < n else ""
   99|         r = _trace(family, oc, by_pos.get(ei, _null_features()), entry_ts)
  100|         r["trade_id"] = f"{family}_{i:06d}"
  101|         rows.append(r)
  102|     return rows

### scripts.research.build_trace_corpus:_feature_lookup  (scripts/research/build_trace_corpus.py:54-65)
   54| def _feature_lookup(candles: list) -> dict[int, dict]:
   55|     """Map stream-position -> {canonical feature: value}. FeaturePipeline drops a warmup head and
   56|     resets the index, so we carry `_pos` (the true stream position) through and key by it."""
   57|     df = pd.DataFrame([{"timestamp": getattr(c, "timestamp", ""), "open": c.open, "high": c.high,
   58|                         "low": c.low, "close": c.close, "volume": c.volume} for c in candles])
   59|     df["_pos"] = range(len(df))
   60|     enriched, _ = FeaturePipeline(df).run()
   61|     by_pos: dict[int, dict] = {}
   62|     cols = list(CANONICAL_FEATURES)
   63|     for _, row in enriched.iterrows():
   64|         by_pos[int(row["_pos"])] = {f: (None if pd.isna(row[f]) else float(row[f])) for f in cols}
   65|     return by_pos
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- utils.run_manifest:build_manifest  src/utils/run_manifest.py:74  `def build_manifest(**fields: Any) -> dict[str, Any]:`  - Build a fully-populated manifest. Raises ManifestFieldError if any required field is absent.
- utils.run_manifest:write_run  src/utils/run_manifest.py:111  `def write_run(run_dir: Path | str, manifest: dict[str, Any],`  - Write run_manifest.json + assertions.json + RUN_SHA256.txt. Returns the written paths.
- research.registry:get_hypothesis  src/research/registry.py:50  `def get_hypothesis(name: str) -> Hypothesis:`
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.runner:HypothesisRunner.run_instrument  src/research/runner.py:180  `def run_instrument(self, hyp, csv_path: str, instrument: str) -> tuple[EdgeReport, list[Outcome]]:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
TRIVIAL (omitted, <= 4 lines): _null_features

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.detect[13], ?.from_file[3], ?.stream[2], _collect

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0404 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0404 (tier D) - root scripts.research.candle_state_report:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.candle_state_report:main  (scripts/research/candle_state_report.py:38-153)
   38| def main(argv=None) -> int:
   39|     ap = argparse.ArgumentParser(prog="candle_state_report")
   40|     ap.add_argument("--in", dest="indir", default="results/research/candle_state")
   41|     args = ap.parse_args(argv)
   42|     d = Path(args.indir)
   43| 
   44|     stage1 = _load(d / "transition_information.json")
   45|     stage2 = _load(d / "qualify_transitions.json")
   46| 
   47|     rows: list[dict] = []
   48|     if stage1:
   49|         for grp in ("crypto", "fx"):
   50|             for prog in PROGRAMS:
   51|                 s = stage1["pooled"][grp][prog]
   52|                 rows.append({
   53|                     "stage": "1_information",
   54|                     "program": prog,
   55|                     "group": grp,
   56|                     "n": s["n_decision"],
   57|                     "ig_k4": s["ig_curve"].get("4", ""),
   58|                     "perm_p": s["decision_p_value"],
   59|                     "half_life_bars": s["half_life"]["half_life_bars"],
   60|                     "mi_retention": s["stability"]["retention"],
   61|                     "stage1_pass": s["stage1_pass"],
   62|                     "cross_market": stage1["cross_market"][prog],
   63|                     "verdict": "",
   64|                     "pf": "", "expectancy": "", "win_rate": "", "max_lose_streak": "",
   65|                 })
   66|     if stage2:
   67|         for grp, g in stage2["groups"].items():
   68|             for scope, r in g["scopes"].items():
   69|                 v = r["verdict"]
   70|                 rep = r["reporting"]
   71|                 rows.append({
   72|                     "stage": "2_economic",
   73|                     "program": "compression_breakout",
   74|                     "group": f"{grp}:{scope}",
   75|                     "n": v["n"],
   76|                     "ig_k4": "", "perm_p": v["p_value"], "half_life_bars": "",
   77|                     "mi_retention": "",
   78|                     "stage1_pass": "",
   79|                     "cross_market": "",
   80|                     "verdict": v["verdict"],
   81|                     "pf": round(v["profit_factor"], 4),
   82|                     "expectancy": round(v["expectancy_rr"], 4),
   83|                     "win_rate": rep["win_rate"],
   84|                     "max_lose_streak": rep["max_losing_streak"],
   85|                 })
   86| 
   87|     d.mkdir(parents=True, exist_ok=True)
   88|     csv_path = d / "candle_state_results.csv"
   89|     fields = ["stage", "program", "group", "n", "ig_k4", "perm_p", "half_life_bars",
   90|               "mi_retention", "stage1_pass", "cross_market", "verdict", "pf", "expectancy",
   91|               "win_rate", "max_lose_streak"]
   92|     with open(csv_path, "w", newline="", encoding="utf-8") as f:
   93|         w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
   94|         w.writeheader()
   95|         w.writerows(rows)
   96| 
   97|     # Executive summary + closure status.
   98|     survivors = [p for p in PROGRAMS if stage1 and stage1["cross_market"][p] != "REJECTED"]
   99|     promoted = []
  100|     if stage2:
  101|         for grp, g in stage2["groups"].items():
  102|             for scope, r in g["scopes"].items():
  103|                 if r["verdict"]["verdict"] == "PROMOTE":
  104|                     promoted.append(f"{grp}:{scope}")
  105| 
  106|     # Program-4 closure: every program is (Stage1 FAIL) or (Stage1 PASS + Stage2 FAIL→no PROMOTE).
  107|     closure = bool(stage1 and stage2 and not promoted)
  108| 
  109|     lines = ["# Candle-State Transition Frontier — Evidence Summary (Program 4b/4c/4d)", ""]
  110|     lines.append("> Non-directional information gate (Stage 1) + economic gate (Stage 2). "
  111|                  "Authority: research/docs only. See docs/research/preregistration-program-4bcd.md.")
  112|     lines.append("")
  113|     lines.append("## Stage-1 cross-market verdicts")
  114|     lines.append("")
  115|     lines.append("| Program | crypto p | crypto half-life | crypto retention | fx p | cross-market |")
  116|     lines.append("|---|---|---|---|---|---|")
  117|     if stage1:
  118|         for prog in PROGRAMS:
  119|             c = stage1["pooled"]["crypto"][prog]
  120|             fx = stage1["pooled"]["fx"][prog]
  121|             lines.append(f"| {prog} | {c['decision_p_value']} | "
  122|                          f"{c['half_life']['half_life_bars']} | {c['stability']['retention']} | "
  123|                          f"{fx['decision_p_value']} | {stage1['cross_market'][prog]} |")
  124|     lines += ["", f"**Stage-1 survivors (→ Stage 2):** {survivors or 'none'}", ""]
  125|     lines.append("## Stage-2 economic verdicts (compression_breakout)")
  126|     lines.append("")
  127|     lines.append("| group:scope | n | PF | E(net) | WR | verdict |")
  128|     lines.append("|---|---|---|---|---|---|")
  129|     if stage2:
  130|         for grp, g in stage2["groups"].items():
  131|             for scope, r in g["scopes"].items():
  132|                 v = r["verdict"]
  133|                 lines.append(f"| {grp}:{scope} | {v['n']} | {round(v['profit_factor'],3)} | "
  134|                              f"{round(v['expectancy_rr'],4)} | {r['reporting']['win_rate']} | "
  135|                              f"{v['verdict']} |")
  136|     lines += ["", f"**PROMOTE:** {promoted or 'none'}", ""]
  137|     lines.append("## Program-4 closure")
  138|     lines.append("")
  139|     if closure:
  140|         lines.append("**CLOSED.** Every program resolved to (Stage-1 FAIL) or "
  141|                      "(Stage-1 PASS + Stage-2 FAIL). Per the pre-registered closure rule, no further "
  142|                      "candle-state work may be promoted without new data, a new market domain, or a "
  143|                      "new ontology (4e/4f/4g parameter variants = archaeology, out of bounds).")
  144|     else:
  145|         lines.append("Closure conditions NOT all met (a PROMOTE exists, or a stage is missing). "
  146|                      "Program 4 remains OPEN.")
  147|     (d / "EDGE_SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
  148| 
  149|     safe_print(f"-> {csv_path}")
  150|     safe_print(f"-> {d / 'EDGE_SUMMARY.md'}")
  151|     safe_print(f"Stage-1 survivors: {survivors or 'none'} | PROMOTE: {promoted or 'none'} | "
  152|                f"closure={'CLOSED' if closure else 'OPEN'}")
  153|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
TRIVIAL (omitted, <= 4 lines): _load

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.


============================== PACKET D-0406 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0406 (tier D) - root scripts.research.convert_zones_v1_to_gaussian:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_vectors -> convert -> scale_free_weights -> global_sigma
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.convert_zones_v1_to_gaussian:main  (scripts/research/convert_zones_v1_to_gaussian.py:157-192)
  157| def main(argv=None) -> int:
  158|     ap = argparse.ArgumentParser(description=__doc__,
  159|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  160|     ap.add_argument("--v1-registry", required=True,
  161|                     help="zone_v1 JSON emitted by discover_zones.py")
  162|     ap.add_argument("--source", required=True,
  163|                     help="opportunities JSONL the v1 registry was trained on (sigma is global)")
  164|     ap.add_argument("--output", required=True)
  165|     ap.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
  166|     ap.add_argument("--compare", default=None,
  167|                     help="existing v2_gaussian registry to diff against (verification mode)")
  168|     args = ap.parse_args(argv)
  169| 
  170|     v1 = json.loads(Path(args.v1_registry).read_text(encoding="utf-8"))
  171|     if v1.get("schema_version") != "zone_v1":
  172|         raise SystemExit(f"expected schema_version 'zone_v1', got {v1.get('schema_version')!r}")
  173| 
  174|     vectors = _load_vectors(Path(args.source))
  175|     out = convert(v1, vectors, threshold=args.threshold)
  176| 
  177|     if args.compare:
  178|         ref = json.loads(Path(args.compare).read_text(encoding="utf-8"))
  179|         same = json.dumps(ref, sort_keys=True) == json.dumps(out, sort_keys=True)
  180|         print(f"compare vs {args.compare}: {'IDENTICAL' if same else 'DIFFERS'}")
  181|         if not same:
  182|             for zi, (a, b) in enumerate(zip(ref["zones"], out["zones"])):
  183|                 for field in ("mu", "sigma", "weights"):
  184|                     d = max(abs(x - y) for x, y in zip(a[field], b[field]))
  185|                     if d > 0:
  186|                         print(f"  zone {zi} {field}: max abs delta {d}")
  187|             return 1
  188| 
  189|     Path(args.output).parent.mkdir(parents=True, exist_ok=True)
  190|     Path(args.output).write_text(json.dumps(out, indent=2), encoding="utf-8")
  191|     print(f"wrote {args.output} ({len(out['zones'])} zones)")
  192|     return 0

### scripts.research.convert_zones_v1_to_gaussian:_load_vectors  (scripts/research/convert_zones_v1_to_gaussian.py:145-154)
  145| def _load_vectors(source: Path) -> np.ndarray:
  146|     weights = [1.0] * len(CANONICAL_FEATURE_ORDER)
  147|     out = []
  148|     for rec in dz._load_records(source):
  149|         v = dz._vector_from_record(rec, weights)
  150|         if v is not None:
  151|             out.append(v)
  152|     if not out:
  153|         raise ValueError(f"no usable feature vectors in {source}")
  154|     return np.asarray(out, dtype=np.float64)

### scripts.research.convert_zones_v1_to_gaussian:convert  (scripts/research/convert_zones_v1_to_gaussian.py:109-142)
  109| def convert(v1: dict, vectors: np.ndarray, *, threshold: float = DEFAULT_THRESHOLD) -> dict:
  110|     feature_order = list(v1["feature_order"])
  111|     weights, zero_idx = scale_free_weights(feature_order)
  112|     sigma = global_sigma(vectors)
  113|     n_active = len(feature_order) - len(zero_idx)
  114| 
  115|     zones = []
  116|     for z in v1["zones"]:
  117|         zones.append({
  118|             "id":        f"zone_{z['zone_id']}",
  119|             "mu":        [round(float(c), ROUND_DP) for c in z["center"]],
  120|             "sigma":     sigma,
  121|             "weights":   weights,
  122|             "threshold": threshold,
  123|             "weight":    int(z["n_samples"]),
  124|             "meta": {
  125|                 "n_samples":         int(z["n_samples"]),
  126|                 "mean_rr":           z["mean_rr"],
  127|                 "tp_hit_rate":       z["tp_hit_rate"],
  128|                 "sl_hit_rate":       z["sl_hit_rate"],
  129|                 "source":            "discover_zones_v1_converted",
  130|                 "weight_strategy":   "scale_free_v1",
  131|                 "zero_indices":      zero_idx,
  132|                 "n_active_features": n_active,
  133|             },
  134|         })
  135| 
  136|     return {
  137|         "schema_version":  "v2_gaussian",
  138|         "feature_order":   feature_order,
  139|         "feature_weights": list(v1["feature_weights"]),
  140|         "source":          "discover_zones_v1_converted_to_gaussian",
  141|         "zones":           zones,
  142|     }

### scripts.research.convert_zones_v1_to_gaussian:scale_free_weights  (scripts/research/convert_zones_v1_to_gaussian.py:91-100)
   91| def scale_free_weights(feature_order) -> tuple[list[float], list[int]]:
   92|     """Return (weights, zero_indices) under the scale_free_v1 rule."""
   93|     zero_idx = [i for i, name in enumerate(feature_order)
   94|                 if name in ABSOLUTE_SCALE_FEATURES]
   95|     n_active = len(feature_order) - len(zero_idx)
   96|     if n_active <= 0:
   97|         raise ValueError("scale_free_v1: no active features remain")
   98|     w = round(1.0 / n_active, ROUND_DP)
   99|     weights = [0.0 if i in set(zero_idx) else w for i in range(len(feature_order))]
  100|     return weights, zero_idx
TRIVIAL (omitted, <= 4 lines): global_sigma

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
(none)

TASK
Find places where the code's actual behaviour differs from the intended behaviour. Check:
1. Wrong logic or formula (off-by-one, wrong operator, wrong unit, % vs fraction, ATR close-relative vs price-unit).
2. Data passed between functions that changes meaning (wrong field, wrong type, None/empty, stale value).
3. Missing edge cases (zero, negative, empty list, duplicates, timezone, rounding, concurrency, NaN).
4. Error handling that hides failures (bare except, silent defaults, swallowed returns).
5. Assumptions one function makes that its caller breaks.

RULES
- Only report issues you can point to in the code given. No style comments.
- If something depends on code not shown, list it under "Need to see" instead of guessing.
- If SPEC says UNKNOWN, a behaviour you cannot judge is a DOCUMENTATION GAP, not a bug.
- different != wrong; unreachable != bug; configured != must be reachable.
- If you're unsure, say so with a confidence level.

OUTPUT (table)
| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
Then: "Need to see" list, and 1 pytest test per High issue that would FAIL on current code.

