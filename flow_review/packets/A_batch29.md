
============================== PACKET A-0160 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0160 (tier A) - root features.dataset_validator:validate_logs_multi_instrument
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_logs_multi_instrument -> validate_logs -> feature_dict_to_vector -> validate_vector
- Called from: scripts.data.build_tradenet_dataset:main, scripts.training.phase5_calibration:TradeDataset._build, training.train_pipeline:run_gaussian_update, training.trainer:GaussianNBModel.fit
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-112: The sweep feature slots test only the latest swing level and never consume it; the MKT-E01 contract sweeps any ACTIVE level once — conformin
- F-116: S5 and S6 have read a different vocabulary/scale than the columns they load since their first commit — consumer-contract defects, not regres

CODE (only these functions are under review; STUBS are context only)
### features.dataset_validator:validate_logs_multi_instrument  (src/features/dataset_validator.py:237-252)
  237| def validate_logs_multi_instrument(
  238|     log_dir: str | Path = "logs",
  239|     pattern: str = "*_fusion.jsonl",
  240|     verbose: bool = True,
  241| ) -> tuple[list[dict], ValidationReport]:
  242|     """
  243|     Convenience wrapper: load all instrument fusion logs from a directory.
  244|     """
  245|     paths = list(Path(log_dir).glob(pattern))
  246|     if not paths:
  247|         rpt = ValidationReport()
  248|         rpt.errors.append(f"No files matching {pattern} in {log_dir}")
  249|         if verbose:
  250|             rpt.print()
  251|         return [], rpt
  252|     return validate_logs(*paths, verbose=verbose)

### features.dataset_validator:validate_logs  (src/features/dataset_validator.py:108-234)
  108| def validate_logs(
  109|     *log_paths: str | Path,
  110|     verbose: bool = True,
  111| ) -> tuple[list[dict], ValidationReport]:
  112|     """
  113|     Load and validate one or more JSONL fusion log files.
  114| 
  115|     Pairing logic:
  116|       - ENTRY records are indexed by trade_id
  117|       - EXIT records are matched by trade_id
  118|       - A paired record has: features (from ENTRY) + outcome (from EXIT)
  119|       - Only paired, validated records are returned for training
  120| 
  121|     Returns
  122|     -------
  123|     (records, report)
  124|       records : list of dicts ready for dataset_builder — each has
  125|                 'features' (dict), 'fusion' (dict), 'outcome' (dict)
  126|       report  : ValidationReport with full diagnostics
  127|     """
  128|     rpt = ValidationReport()
  129| 
  130|     # EPIC-84 KEPT (every `.get(key, default)` in this function below): this
  131|     # is the log VALIDATOR (module docstring: "Validates fusion trade logs")
  132|     # — a raw JSONL line is untrusted input by definition; an absent/
  133|     # unrecognized field falls through to a skip/diagnostic-counter path
  134|     # (e.g. an unknown `event` matches no ENTRY/EXIT/REJECT branch and is
  135|     # silently not counted), never a trading decision. Robustness against
  136|     # malformed records is this function's job, not a config-authoring gap.
  137|     # ── Pass 1: load all lines, split by event type ──────────────────────────
  138|     entries: dict[str, dict] = {}   # trade_id → ENTRY record
  139|     exits:   dict[str, dict] = {}   # trade_id → EXIT record
  140|     seen_ids: set[str] = set()
  141| 
  142|     for path in log_paths:
  143|         path = Path(path)
  144|         if not path.exists():
  145|             rpt.errors.append(f"Log file not found: {path}")
  146|             continue
  147| 
  148|         for line_no, line in enumerate(open(path, encoding="utf-8"), 1):
  149|             rpt.total_lines += 1
  150|             line = line.strip()
  151|             if not line:
  152|                 continue
  153| 
  154|             try:
  155|                 rec = json.loads(line)
  156|             except json.JSONDecodeError as e:
  157|                 rpt.skipped_parse_error += 1
  158|                 rpt.warnings.append(f"{path.name}:{line_no} JSON parse error: {e}")
  159|                 continue
  160| 
  161|             event = rec.get("event", "")
  162| 
  163|             if event == "ENTRY":
  164|                 rpt.entry_records += 1
  165|                 tid = rec.get("trade_id", "")
  166|                 if tid and tid not in entries:   # keep first occurrence; discard zero-padded duplicates
  167|                     entries[tid] = rec
  168| 
  169|             elif event == "EXIT":
  170|                 rpt.exit_records += 1
  171|                 tid = rec.get("trade_id", "")
  172|                 if tid:
  173|                     exits[tid] = rec
  174| 
  175|             elif event == "REJECT":
  176|                 rpt.reject_records += 1
  177| 
  178|     # ── Pass 2: pair ENTRY + EXIT ─────────────────────────────────────────────
  179|     paired_records: list[dict] = []
  180| 
  181|     for tid, entry in entries.items():
  182|         if tid not in exits:
  183|             rpt.skipped_no_outcome += 1
  184|             continue
  185| 
  186|         rpt.paired_trades += 1
  187|         exit_rec = exits[tid]
  188| 
  189|         # Duplicate check
  190|         if tid in seen_ids:
  191|             rpt.skipped_duplicate += 1
  192|             continue
  193|         seen_ids.add(tid)
  194| 
  195|         # Feature extraction + validation
  196|         feature_dict = entry.get("features", {})
  197|         if feature_dict and all(v == 0.0 for v in feature_dict.values()):
  198|             rpt.skipped_bad_features += 1
  199|             rpt.warnings.append(f"trade_id={tid[:8]}… all-zero feature vector, skipped")
  200|             continue
  201|         try:
  202|             vec = feature_dict_to_vector(feature_dict)
  203|             validate_vector(vec, TRADENET_SCHEMA, label=f"trade_id={tid[:8]}")
  204|         except (ValueError, TypeError, KeyError, AssertionError) as exc:
  205|             rpt.skipped_bad_features += 1
  206|             rpt.warnings.append(f"trade_id={tid[:8]}… bad features: {exc}")
  207|             continue
  208| 
  209|         paired_records.append({
  210|             "trade_id":  tid,
  211|             "timestamp": entry.get("timestamp", ""),
  212|             "instrument": entry.get("instrument", ""),
  213|             "features":  feature_dict,
  214|             "feature_vec": vec,
  215|             "fusion":    entry.get("fusion", {}),
  216|             "outcome": {
  217|                 "pnl_rr_net":       exit_rec.get("pnl_rr_net", 0.0),
  218|                 "win":              exit_rec.get("win", False),
  219|                 "exit_reason":      exit_rec.get("exit_reason", ""),
  220|                 "duration_candles": exit_rec.get("duration_candles", 0),
  221|             },
  222|         })
  223| 
  224|     rpt.valid_for_training = len(paired_records)
  225| 
  226|     if rpt.valid_for_training < MIN_RECORDS_RECOMMEND:
  227|         rpt.warnings.append(
  228|             f"Only {rpt.valid_for_training} valid records — recommend {MIN_RECORDS_RECOMMEND}+ for reliable training."
  229|         )
  230| 
  231|     if verbose:
  232|         rpt.print()
  233| 
  234|     return paired_records, rpt

### features.feature_builder:feature_dict_to_vector  (src/features/feature_builder.py:19-37)
   19| def feature_dict_to_vector(features: dict) -> list:
   20|     """
   21|     Convert a canonical feature dict to a CANONICAL_FEATURE_DIM-length float vector.
   22| 
   23|     COMPATIBILITY SHIM — the canonical implementation lives in
   24|     dataset_builder.extract_feature_vector(). Use that directly for new code.
   25| 
   26|     Parameters
   27|     ----------
   28|     features : dict with all CANONICAL_FEATURES keys present as floats
   29| 
   30|     Returns
   31|     -------
   32|     list of CANONICAL_FEATURE_DIM floats in CANONICAL_FEATURE_ORDER
   33|     (48 under schema v5.0, F-076; this docstring said "32" from the v2.0 era — the length is
   34|     whatever the schema declares, never a literal in a caller.)
   35|     """
   36|     from features.dataset_builder import extract_feature_vector
   37|     return extract_feature_vector(features)

### features.feature_schema:validate_vector  (src/features/feature_schema.py:549-578)
  549| def validate_vector(vec, schema, label: str = "") -> bool:
  550|     """
  551|     Validate that a feature vector has the expected number of features.
  552| 
  553|     Parameters
  554|     ----------
  555|     vec    : sequence of floats
  556|     schema : SchemaObject or dict
  557|     label  : optional context label for error messages
  558| 
  559|     Returns
  560|     -------
  561|     bool — True if length matches schema n_features.
  562| 
  563|     Raises
  564|     ------
  565|     ValueError
  566|         If the vector length does not match.
  567|     """
  568|     if isinstance(schema, dict):
  569|         expected = schema.get("n_features", 0)
  570|     else:
  571|         expected = schema.n_features
  572| 
  573|     if len(vec) != expected:
  574|         ctx = f" [{label}]" if label else ""
  575|         raise ValueError(
  576|             f"validate_vector{ctx}: expected {expected} features, got {len(vec)}."
  577|         )
  578|     return True
STUBS (callees outside this flow - signature + first docstring line only)
- features.dataset_builder:extract_feature_vector  src/features/dataset_builder.py:38  `def extract_feature_vector(features: dict) -> list:`  - Extract and order features into a canonical float vector for BitNet input.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.print[3]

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


============================== PACKET A-0161 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0161 (tier A) - root features.derived_math:disp_strength
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): disp_strength -> retest_depth [i] -> momentum_score [i] -> ema_spread_atr [i] -> momentum_score_atr [i] -> volatility_ratio [i] -> liquidity_distance [i] -> displacement_retrace [i]
- Called from: scripts.analysis.feature_dag_structural_certification:_liquidity_distance, scripts.analysis.feature_semantic_adjudication_pass_a:target_c, scripts.analysis.fm021_retest_depth_certification:run_battery, scripts.analysis.fm027_displacement_retrace_certification:run_battery, scripts.analysis.phase1_duplicate_formula_identity_closure:_oracle_checks
KNOWN (already recorded - do NOT re-report these):
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-050: `retest_depth` had TWO mathematical definitions under one name — CRT emission renamed to FM-027/FM-028 [REMEDIATED CH-002]
- F-117: Four feature semantic defects fixed and activated (user-authorized): FM-027 retrace was the share KEPT and abs-folded failed setups into the

CODE (only these functions are under review; STUBS are context only)
### features.derived_math:disp_strength  (src/features/derived_math.py:31-53)
   31| def disp_strength(
   32|     body_size: float, atr: float, close: float,
   33|     *, clip_low: float = 0.0, clip_high: float = 3.0,
   34| ) -> float:
   35|     """
   36|     Displacement strength: clip(body_size / (atr * close), clip_low, clip_high), NaN when
   37|     ATR/close unavailable.
   38| 
   39|     Canonical: feature_pipeline.py:950-960. `atr` is the close-relative ATR (atr_14_raw/close);
   40|     `atr * close` reconstructs absolute-price ATR. The former naming collision with
   41|     scoring_engine.py's local `disp_strength = move/atr` closed 2026-07-11 as the distinct
   42|     FM-029 `disp_strength_atr_rescale` (GD-004 retirement).
   43| 
   44|     `clip_low`/`clip_high` default to the pipeline's `feature_pipeline.disp_strength_clip_low`/
   45|     `disp_strength_clip_high` DEFAULT VALUES (0.0/3.0) so every existing caller is unaffected
   46|     (2026-07-31: previously hardcoded; this scalar authority silently diverged from the pipeline
   47|     the moment those config keys were changed off-default). Pass the live config values to
   48|     verify parity under a non-default config.
   49|     """
   50|     if atr > 0 and close > 0:
   51|         val = body_size / (atr * close)
   52|         return min(clip_high, max(clip_low, val))
   53|     return math.nan

### features.derived_math:retest_depth  (src/features/derived_math.py:56-73)
   56| def retest_depth(
   57|     close: float, ema_fast: float, atr: float,
   58|     *, clip_low: float = 0.0, clip_high: float = 1.0,
   59| ) -> float:
   60|     """
   61|     Retest depth: clip(|close - ema_fast| / (atr * close), clip_low, clip_high), 0.0 when
   62|     ATR/close unavailable.
   63| 
   64|     Canonical: feature_pipeline.py:969-978. The pipeline additionally gates this on
   65|     `retest_flag == 1` (a stateful condition); this function is the MATH when the retest is active.
   66| 
   67|     `clip_low`/`clip_high` default to `feature_pipeline.retest_depth_clip_low`/
   68|     `retest_depth_clip_high`'s DEFAULT VALUES (0.0/1.0) — see `disp_strength`'s docstring for why.
   69|     """
   70|     if atr > 0 and close > 0:
   71|         val = abs(close - ema_fast) / (atr * close)
   72|         return min(clip_high, max(clip_low, val))
   73|     return 0.0

### features.derived_math:momentum_score  (src/features/derived_math.py:83-91)
   83| def momentum_score(close_delta: float, atr: float) -> float:
   84|     """
   85|     Momentum score: close_delta / atr, NaN when ATR unavailable. (feature_pipeline.py:875-879)
   86| 
   87|     `close_delta` is the one-bar price change (close.diff()).
   88|     """
   89|     if atr > 0:
   90|         return close_delta / atr
   91|     return math.nan

### features.derived_math:ema_spread_atr  (src/features/derived_math.py:108-117)
  108| def ema_spread_atr(ema_fast: float, ema_slow: float, atr: float, close: float) -> float:
  109|     """
  110|     FM-030 — scale-invariant correction of FM-022 `ema_spread`.
  111| 
  112|     (ema_fast - ema_slow) / (atr * close); NaN when ATR/close unavailable (mirrors FM-022's
  113|     NaN discipline exactly, so warm-up rows are dropped identically by finalize()).
  114|     """
  115|     if atr > 0 and close > 0:
  116|         return (ema_fast - ema_slow) / (atr * close)
  117|     return math.nan

### features.derived_math:momentum_score_atr  (src/features/derived_math.py:120-129)
  120| def momentum_score_atr(close_delta: float, atr: float, close: float) -> float:
  121|     """
  122|     FM-031 — scale-invariant correction of FM-023 `momentum_score`.
  123| 
  124|     close_delta / (atr * close); NaN when ATR/close unavailable. `close_delta` is the one-bar
  125|     price change (close.diff()), as in FM-023.
  126|     """
  127|     if atr > 0 and close > 0:
  128|         return close_delta / (atr * close)
  129|     return math.nan

### features.derived_math:volatility_ratio  (src/features/derived_math.py:132-141)
  132| def volatility_ratio(high: float, low: float, atr: float, close: float) -> float:
  133|     """
  134|     Volatility ratio: (high - low) / (atr * close), 1.0 (neutral) when ATR/close unavailable.
  135| 
  136|     Canonical: feature_pipeline.py:821-825. Fallback is 1.0 (NOT NaN/0.0) — mirror exactly.
  137|     (high - low) is candle_range.
  138|     """
  139|     if atr > 0 and close > 0:
  140|         return (high - low) / (atr * close)
  141|     return 1.0

### features.derived_math:liquidity_distance  (src/features/derived_math.py:144-159)
  144| def liquidity_distance(close: float, atr: float, *levels: float) -> float:
  145|     """
  146|     ATR-normalized distance to the nearest liquidity level:
  147|         min over finite `levels` of |close - level| / (atr * close), clipped >= 0.
  148| 
  149|     Returns NaN when atr*close <= 0 or no finite level is supplied. Canonical:
  150|     feature_pipeline.py:1017-1043. The registry owns this DISTANCE MATH; the pipeline owns which
  151|     levels (trailing swing highs/lows, ffill'd BOS) — that structural resolution is out of scope.
  152|     """
  153|     atr_abs = atr * close
  154|     if not (atr_abs > 0):
  155|         return math.nan
  156|     dists = [abs(close - lvl) / atr_abs for lvl in levels if lvl == lvl]  # lvl==lvl drops NaN
  157|     if not dists:
  158|         return math.nan
  159|     return max(0.0, min(dists))

### features.derived_math:displacement_retrace  (src/features/derived_math.py:162-176)
  162| def displacement_retrace(retest_close: float, disp_open: float, disp_close: float) -> float:
  163|     """
  164|     FM-027 (F-050 remediation CH-001): CROSS-CANDLE retracement — how far the retest close moved
  165|     back toward the displacement open, normalized by the displacement body; clipped [0, 1].
  166| 
  167|     Canonical: crt_engine_v2.py:1372 / crt_gaussian_scorer.py:190 (historically EMITTED under the
  168|     colliding name "retest_depth" — a DISTINCT quantity from FM-021). Returns 0.0 when the
  169|     displacement body is zero (the source sites skip/None-guard; scalar mirrors as 0.0-with-note —
  170|     callers that need skip semantics test disp_move themselves).
  171|     """
  172|     disp_move = abs(disp_close - disp_open)
  173|     if disp_move <= 0:
  174|         return 0.0
  175|     val = abs(retest_close - disp_open) / disp_move
  176|     return min(1.0, max(0.0, val))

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


============================== PACKET A-0162 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0162 (tier A) - root features.derived_math:displacement_retrace_signed
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): displacement_retrace_signed -> disp_strength_atr_rescale [i] -> liquidity_pressure_score [i] -> candles_since_retest_state [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-050: `retest_depth` had TWO mathematical definitions under one name — CRT emission renamed to FM-027/FM-028 [REMEDIATED CH-002]
- F-117: Four feature semantic defects fixed and activated (user-authorized): FM-027 retrace was the share KEPT and abs-folded failed setups into the

CODE (only these functions are under review; STUBS are context only)
### features.derived_math:displacement_retrace_signed  (src/features/derived_math.py:179-197)
  179| def displacement_retrace_signed(retest_close: float, disp_open: float, disp_close: float) -> float:
  180|     """
  181|     FM-096 (CH-feature-semantic-fixes-v7, 2026-10-08): the RETRACEMENT FM-027 is named for.
  182| 
  183|     Fraction of the displacement body given back by the retest close, signed by the displacement's
  184|     own direction: ``(disp_close - retest_close) / (disp_close - disp_open)``, UNCLIPPED.
  185|     0 = no retrace (retest closed at the displacement close), 0.5 = half given back, 1 = back to
  186|     the displacement open, > 1 = closed beyond the open (the displacement failed), < 0 = extended
  187|     past the displacement close. Same sign convention for bullish and bearish displacements.
  188| 
  189|     FM-027 (``displacement_retrace``) returns ``|retest_close - disp_open| / |body|`` clipped to
  190|     [0, 1]: the share KEPT (= 1 - this, inside the body), and its abs() folds a close beyond the
  191|     open back into [0, 1] (a 150% retrace reads 0.5). FM-027 is kept unchanged for the legacy arm.
  192|     Returns 0.0 when the displacement body is zero (same skip convention as FM-027).
  193|     """
  194|     disp_move = disp_close - disp_open
  195|     if disp_move == 0:
  196|         return 0.0
  197|     return (disp_close - retest_close) / disp_move

### features.derived_math:disp_strength_atr_rescale  (src/features/derived_math.py:211-223)
  211| def disp_strength_atr_rescale(disp_strength: float, atr: float) -> float:
  212|     """
  213|     FM-029 (GD-004 closure): the scoring-engine breakout displacement input — the FM-020
  214|     disp_strength feature rescaled by the close-relative ATR; 0.0 when ATR unavailable.
  215| 
  216|     Canonical: scoring_engine.py:31 (`move/atr`, sole caller crt_engine.py:23 passes the FM-020
  217|     feature as `move`). A THIRD identity, distinct from FM-020 body/(atr·close) and FM-028
  218|     candle_range/atr. The suspected call-site mis-wire (raw move plausibly intended) is tracked
  219|     as FU-CRT-MOVE-MISWIRE; this function freezes the AS-WIRED math, byte-identical.
  220|     """
  221|     if atr > 0:
  222|         return disp_strength / atr
  223|     return 0.0

### features.derived_math:liquidity_pressure_score  (src/features/derived_math.py:226-241)
  226| def liquidity_pressure_score(
  227|     distance: float,
  228|     *, decay_coeff: float = -0.5, nan_sentinel: float = 10.0,
  229| ) -> float:
  230|     """
  231|     Liquidity pressure: clip(exp(decay_coeff * distance), 0, 1); a NaN distance is treated as
  232|     nan_sentinel (the pipeline's fillna sentinel -> exp(-0.5*10.0) ~= 0.0067 at the defaults).
  233|     (feature_pipeline.py:1049-1054)
  234| 
  235|     `decay_coeff`/`nan_sentinel` default to `feature_pipeline.liquidity_decay_coeff`/
  236|     `liquidity_nan_sentinel`'s DEFAULT VALUES (-0.5/10.0) — see `disp_strength`'s docstring for
  237|     why this matters off-default.
  238|     """
  239|     d = nan_sentinel if distance != distance else distance   # != self is True only for NaN
  240|     val = math.exp(decay_coeff * d)
  241|     return min(1.0, max(0.0, val))

### features.derived_math:candles_since_retest_state  (src/features/derived_math.py:244-256)
  244| def candles_since_retest_state(current_candle_index: float, retest_candle_index: float) -> float:
  245|     """
  246|     FM-070 — CRT engine's live bars-since-the-RETEST-CANDLE count. Registered 2026-07-31 to
  247|     resolve the FM-065 name collision: this is a DISTINCT quantity from FM-065
  248|     `candles_since_sweep` (the pipeline's bars-since-SWEEP canonical vector column), despite
  249|     historically sharing the bare name `candles_since_sweep` in config_layer/crt_engine_v2.py's
  250|     approve() / approve_with_soft_conf().
  251| 
  252|     Verbatim transcription of the pre-existing inline expression — no guard, since none existed
  253|     at the call site (current_candle_index >= retest_candle_index always holds by construction:
  254|     the retest index is set from a bar the engine has already processed).
  255|     """
  256|     return float(current_candle_index - retest_candle_index)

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


============================== PACKET A-0163 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0163 (tier A) - root features.feature_builder:FeatureBuilder.__init__
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FeatureBuilder.__init__ -> FeatureBuilder.build [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.feature_builder:FeatureBuilder.build  (src/features/feature_builder.py:58-90)
   58|     def build(self, raw: dict) -> dict:
   59|         # --- Step 1: Validate raw OHLCV fields ---
   60|         missing_raw = [f for f in REQUIRED_RAW_FIELDS if f not in raw]
   61|         if missing_raw:
   62|             raise ValueError(f"FeatureBuilder: missing raw fields {missing_raw}")
   63| 
   64|         result = {k: raw[k] for k in REQUIRED_RAW_FIELDS}
   65| 
   66|         # --- Step 2: Validate derived / indicator fields (NO DEFAULTS) ---
   67|         missing_derived = [f for f in REQUIRED_DERIVED_FIELDS if f not in raw]
   68|         if missing_derived:
   69|             raise ValueError(
   70|                 f"FeatureBuilder: missing required feature(s) {missing_derived}. "
   71|                 "Synthetic defaults are not permitted — supply pre-computed indicators."
   72|             )
   73| 
   74|         result["atr"] = raw["atr"]
   75|         result["ema_fast"] = raw["ema_fast"]
   76|         result["ema_slow"] = raw["ema_slow"]
   77|         result["rsi"] = raw["rsi"]
   78| 
   79|         # --- Step 3: Session — intentionally NO safe default ---
   80|         # "unknown" is NOT in the adapter's allowed_sessions list, so the adapter
   81|         # will reject rows where session is absent rather than silently accepting.
   82|         result["session"] = raw.get("session", "unknown")
   83| 
   84|         # symbol is used by BitNet zone lookup; "default" is unlikely in registry.
   85|         result["symbol"] = raw.get("symbol", "default")
   86| 
   87|         # --- Step 4: Data integrity sentinel ---
   88|         result["_data_integrity"] = "real"
   89| 
   90|         return result
TRIVIAL (omitted, <= 4 lines): FeatureBuilder.__init__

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


============================== PACKET A-0164 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0164 (tier A) - root features.feature_identity:FeatureIdentity.binding_tuple
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FeatureIdentity.binding_tuple -> resolve_by_name [i] -> prohibit_same_name_substitution [i] -> identities_by_family [i] -> registry_path [i] -> clear_cache [i]
- Called from: scripts.analysis.phase1_duplicate_formula_identity_closure:main

CODE (only these functions are under review; STUBS are context only)
### features.feature_identity:resolve_by_name  (src/features/feature_identity.py:150-183)
  150| def resolve_by_name(
  151|     name: str,
  152|     *,
  153|     path: str | None = None,
  154|     allow_legacy_alias: bool = False,
  155| ) -> FeatureIdentity:
  156|     """
  157|     Resolve a bare feature name.
  158| 
  159|     Default: only ``canonical_name`` matches (must be unique).
  160|     With ``allow_legacy_alias=True``: also match ``legacy_names`` when that name
  161|     appears on exactly one identity. Multiple matches → AmbiguousFeatureIdentityError.
  162|     """
  163|     matches: list[FeatureIdentity] = []
  164|     for ident in all_identities(path):
  165|         if ident.canonical_name == name:
  166|             matches.append(ident)
  167|         # EPIC-84 KEPT: legacy_names is always a list by construction
  168|         # (_as_identity above: `list(row.get("legacy_names") or [])`) —
  169|         # unreachable None-guard, not a live fallback.
  170|         elif allow_legacy_alias and name in (ident.legacy_names or []):
  171|             matches.append(ident)
  172|     # de-dupe by feature_id
  173|     by_id = {m.feature_id: m for m in matches}
  174|     matches = list(by_id.values())
  175|     if not matches:
  176|         raise UnknownFeatureIdentityError(f"unknown feature name: {name}")
  177|     if len(matches) > 1:
  178|         ids = sorted(m.feature_id for m in matches)
  179|         raise AmbiguousFeatureIdentityError(
  180|             f"bare name {name!r} is ambiguous across identities {ids}; "
  181|             "resolve by feature_id"
  182|         )
  183|     return matches[0]

### features.feature_identity:prohibit_same_name_substitution  (src/features/feature_identity.py:216-230)
  216| def prohibit_same_name_substitution(
  217|     name: str,
  218|     *,
  219|     path: str | None = None,
  220| ) -> None:
  221|     """
  222|     Fail if a historical bare name is still claimed as canonical by multiple
  223|     identities (registry invariant).
  224|     """
  225|     canons = [i for i in all_identities(path) if i.canonical_name == name]
  226|     if len(canons) > 1:
  227|         raise AmbiguousFeatureIdentityError(
  228|             f"canonical_name collision on {name!r}: "
  229|             f"{[c.feature_id for c in canons]}"
  230|         )
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_identity:all_identities  src/features/feature_identity.py:138  `def all_identities(path: str | None = None) -> list[FeatureIdentity]:`
TRIVIAL (omitted, <= 4 lines): FeatureIdentity.binding_tuple, identities_by_family, registry_path, clear_cache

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


============================== PACKET A-0165 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0165 (tier A) - root features.feature_identity:assert_consumer_binding
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): assert_consumer_binding -> get_by_feature_id -> all_identities -> load_identity_registry -> _load_json -> _as_identity
- Called from: features.feature_identity:identities_by_family, features.feature_identity:prohibit_same_name_substitution, features.feature_identity:resolve_by_name, scripts.analysis.phase1_duplicate_formula_identity_closure:_closure_report, scripts.analysis.phase1_duplicate_formula_identity_closure:_consumer_bindings

CODE (only these functions are under review; STUBS are context only)
### features.feature_identity:assert_consumer_binding  (src/features/feature_identity.py:186-213)
  186| def assert_consumer_binding(
  187|     consumer: str,
  188|     feature_id: str,
  189|     formula_id: str,
  190|     formula_version: str,
  191|     *,
  192|     path: str | None = None,
  193| ) -> FeatureIdentity:
  194|     """Fail closed if consumer is not bound to the given identity triple."""
  195|     ident = get_by_feature_id(feature_id, path=path)
  196|     if ident.formula_id != formula_id or str(ident.formula_version) != str(formula_version):
  197|         raise FeatureIdentityError(
  198|             f"binding mismatch for {feature_id}: registry has "
  199|             f"{ident.formula_id}@{ident.formula_version}, "
  200|             f"consumer requested {formula_id}@{formula_version}"
  201|         )
  202|     # EPIC-84 KEPT: consumer_bindings is always a list by construction
  203|     # (_as_identity: `list(row.get("consumer_bindings") or [])`).
  204|     bound = {
  205|         c if isinstance(c, str) else c.get("consumer")
  206|         for c in (ident.consumer_bindings or [])
  207|     }
  208|     if consumer not in bound and "*" not in bound:
  209|         raise FeatureIdentityError(
  210|             f"consumer {consumer!r} not bound to {feature_id}; "
  211|             f"bound={sorted(x for x in bound if x)}"
  212|         )
  213|     return ident

### features.feature_identity:load_identity_registry  (src/features/feature_identity.py:82-111)
   82| def load_identity_registry(path: str | None = None) -> dict:
   83|     p = Path(path) if path else _DEFAULT_REGISTRY
   84|     if not p.is_file():
   85|         raise FileNotFoundError(f"feature identity registry missing: {p}")
   86|     data = _load_json(p)
   87|     # EPIC-84 KEPT: immediately validated below (raises if empty).
   88|     identities = data.get("identities") or []
   89|     if not identities:
   90|         raise FeatureIdentityError(f"empty identities in {p}")
   91|     # uniqueness floors
   92|     fids = [i["feature_id"] for i in identities]
   93|     if len(fids) != len(set(fids)):
   94|         raise FeatureIdentityError("duplicate feature_id in registry")
   95|     # formula_id may be shared by symmetric high/low identities only when the
   96|     # formula_definition is identical (not merely related). semantic_description
   97|     # may differ (high vs low).
   98|     formulas: dict[str, str] = {}
   99|     for i in identities:
  100|         fid = i["formula_id"]
  101|         defn = i.get("formula_definition")
  102|         if defn is not None:
  103|             if fid in formulas and formulas[fid] != defn:
  104|                 raise FeatureIdentityError(
  105|                     f"formula_id {fid} maps to divergent formula_definition values"
  106|                 )
  107|             formulas[fid] = defn
  108|         st = i.get("status")
  109|         if st not in ALLOWED_STATUSES:
  110|             raise FeatureIdentityError(f"illegal status {st!r} on {i['feature_id']}")
  111|     return data

### features.feature_identity:_as_identity  (src/features/feature_identity.py:114-135)
  114| def _as_identity(row: dict) -> FeatureIdentity:
  115|     # EPIC-84 KEPT (every .get() below): core identity fields above use bare
  116|     # indexing (raise if absent) — these are documentation/metadata fields
  117|     # (descriptions, units, legacy-alias lists), deliberately optional.
  118|     return FeatureIdentity(
  119|         feature_id=row["feature_id"],
  120|         canonical_name=row["canonical_name"],
  121|         formula_id=row["formula_id"],
  122|         formula_version=str(row["formula_version"]),
  123|         semantic_description=row.get("semantic_description", ""),
  124|         source_semantics=row.get("source_semantics", ""),
  125|         units=row.get("units", ""),
  126|         temporal_semantics=row.get("temporal_semantics", ""),
  127|         parameters=dict(row.get("parameters") or {}),
  128|         implementation_authority=row.get("implementation_authority", ""),
  129|         consumer_bindings=list(row.get("consumer_bindings") or []),
  130|         legacy_names=list(row.get("legacy_names") or []),
  131|         legacy_implementations=list(row.get("legacy_implementations") or []),
  132|         status=row["status"],
  133|         family=row.get("family", ""),
  134|         raw=row,
  135|     )
TRIVIAL (omitted, <= 4 lines): get_by_feature_id, all_identities, _load_json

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

