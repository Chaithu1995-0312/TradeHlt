
============================== PACKET A-0057 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0057 (tier A) - root config_layer.rr.rr_dataset_builder:build_dataset
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_dataset -> _build_canonical_features_df -> _to_trade_dict -> extract_features -> validate_features -> validate_feature_values -> build_feature_vector -> extract_target
- Called from: config_layer.rr.rr_fusion:RRFusionLayer._extract_canonical_features, config_layer.rr.rr_fusion:RRFusionLayer.score, config_layer.rr.rr_fusion:RRFusionLayer.score_dict, core.feature_store:FeatureStore._validate_schema, core.feature_store:FeatureStore.validate_or_raise
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 
- F-045: The RR-model economic kill-test is INDETERMINATE — apparent OOS discrimination is measured against F-022-contaminated labels
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### config_layer.rr.rr_dataset_builder:build_dataset  (src/config_layer/rr/rr_dataset_builder.py:265-323)
  265| def build_dataset(
  266|     trades: List[Any],
  267|     df: Optional[pd.DataFrame] = None,
  268| ) -> Tuple[List[List[float]], List[float], List[int]]:
  269|     """
  270|     Build (X, y_rr, y_win) from trades aligned with FeaturePipeline rows.
  271| 
  272|     Args:
  273|         trades: list of trade dicts/objects; must have RR-related fields
  274|         df: optional pre-built OHLCV DataFrame (overrides trade-dict OHLCV)
  275| 
  276|     Returns:
  277|         (X, y_rr, y_win): feature matrix, RR labels, win labels
  278| 
  279|     Raises:
  280|         ValueError: if fewer than MIN_SAMPLES valid rows can be extracted
  281|         ValueError: if dataset integrity check fails
  282|     """
  283|     features_df = _build_canonical_features_df(trades, df=df)
  284| 
  285|     if len(features_df) > len(trades):
  286|         raise ValueError(
  287|             f"build_dataset: pipeline rows ({len(features_df)}) exceed "
  288|             f"trade rows ({len(trades)})."
  289|         )
  290| 
  291|     aligned_trades = list(trades)[-len(features_df):]
  292|     cols = list(CANONICAL_FEATURES)
  293| 
  294|     X: List[List[float]] = []
  295|     y_rr: List[float] = []
  296|     y_win: List[int] = []
  297|     skipped = 0
  298| 
  299|     for i, trade in enumerate(aligned_trades):
  300|         features = features_df.iloc[i][cols].to_dict()
  301|         try:
  302|             feats = extract_features(features)
  303|             rr, win = extract_target(trade, features)
  304|         except (ValueError, KeyError) as exc:
  305|             skipped += 1
  306|             logger.warning("build_dataset: skipping row %d: %s", i, exc)
  307|             continue
  308| 
  309|         X.append(feats)
  310|         y_rr.append(rr)
  311|         y_win.append(win)
  312| 
  313|     if skipped:
  314|         logger.info("build_dataset: skipped %d rows due to extraction errors", skipped)
  315| 
  316|     if len(X) < MIN_SAMPLES:
  317|         raise ValueError(
  318|             f"Insufficient training data: {len(X)} valid trades found, "
  319|             f"minimum required is {MIN_SAMPLES}."
  320|         )
  321| 
  322|     validate_dataset_integrity(X, y_rr, y_win)
  323|     return X, y_rr, y_win

### config_layer.rr.rr_dataset_builder:_build_canonical_features_df  (src/config_layer/rr/rr_dataset_builder.py:65-92)
   65| def _build_canonical_features_df(
   66|     trades: List[Any],
   67|     df: Optional[pd.DataFrame] = None,
   68| ) -> pd.DataFrame:
   69|     """
   70|     Build an enriched DataFrame with all 32 canonical columns.
   71| 
   72|     Args:
   73|         trades: list of trade dicts or objects (used when df is None)
   74|         df: optional pre-built DataFrame (takes priority over trades)
   75| 
   76|     Returns:
   77|         Enriched DataFrame from FeaturePipeline.run(), NaN rows dropped.
   78| 
   79|     Raises:
   80|         ValueError: if no valid rows can be produced
   81|     """
   82|     src_df = df if df is not None else pd.DataFrame(
   83|         [_to_trade_dict(t) for t in trades]
   84|     )
   85|     if src_df.empty:
   86|         raise ValueError("build_dataset: no rows available for FeaturePipeline input.")
   87| 
   88|     enriched_df, _ = FeaturePipeline(src_df).run()
   89|     if enriched_df.empty:
   90|         raise ValueError("build_dataset: FeaturePipeline produced no rows after warmup.")
   91| 
   92|     return enriched_df.reset_index(drop=True)

### config_layer.rr.rr_dataset_builder:_to_trade_dict  (src/config_layer/rr/rr_dataset_builder.py:45-51)
   45| def _to_trade_dict(trade: Any) -> dict:
   46|     """Coerce a trade object to a plain dict."""
   47|     if isinstance(trade, dict):
   48|         return dict(trade)
   49|     if hasattr(trade, "__dict__"):
   50|         return dict(vars(trade))
   51|     return {}

### config_layer.rr.rr_dataset_builder:extract_features  (src/config_layer/rr/rr_dataset_builder.py:99-119)
   99| def extract_features(features: dict) -> List[float]:
  100|     """
  101|     Convert a canonical feature dict to the model vector (CANONICAL_FEATURE_DIM-width).
  102| 
  103|     Args:
  104|         features: canonical feature dict keyed by CANONICAL_FEATURES
  105| 
  106|     Returns:
  107|         List of CANONICAL_FEATURE_DIM floats in CANONICAL_FEATURES order
  108| 
  109|     Raises:
  110|         ValueError: if schema validation fails or values are invalid
  111|     """
  112|     validate_features(features, CANONICAL_FEATURES)
  113|     validate_feature_values(features)
  114|     vec = build_feature_vector(features)
  115|     if len(vec) != N_FEATURES:
  116|         raise ValueError(
  117|             f"extract_features: vector length {len(vec)} != expected {N_FEATURES}"
  118|         )
  119|     return vec

### features.schema_validator:validate_features  (src/features/schema_validator.py:21-43)
   21| def validate_features(features: dict, schema: tuple) -> None:
   22|     """
   23|     Strict key-set validator — fail fast on ANY mismatch.
   24| 
   25|     Args:
   26|         features: dict produced by build_features()
   27|         schema:   CANONICAL_FEATURES tuple from features.feature_schema
   28| 
   29|     Raises:
   30|         ValueError with structured error dict if ANY key mismatch is detected.
   31|     """
   32|     feature_keys = set(features.keys())
   33|     schema_keys = set(schema)
   34| 
   35|     if feature_keys != schema_keys:
   36|         missing = [f for f in schema if f not in feature_keys]
   37|         extra = [f for f in feature_keys if f not in schema_keys]
   38| 
   39|         raise ValueError({
   40|             "error": "FEATURE_SCHEMA_VIOLATION",
   41|             "missing": missing,
   42|             "extra": extra,
   43|         })

### features.schema_validator:validate_feature_values  (src/features/schema_validator.py:46-60)
   46| def validate_feature_values(features: dict) -> None:
   47|     """
   48|     Validate all feature values are finite floats (no NaN, no None, no inf).
   49| 
   50|     Args:
   51|         features: canonical feature dict (already key-validated)
   52| 
   53|     Raises:
   54|         ValueError if any value is None, NaN, or infinite.
   55|     """
   56|     for k, v in features.items():
   57|         if v is None:
   58|             raise ValueError(f"Feature '{k}' is None — invalid feature value")
   59|         if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
   60|             raise ValueError(f"Feature '{k}' = {v} — NaN/inf is not allowed in feature vector")

### features.feature_pipeline:build_feature_vector  (src/features/feature_pipeline.py:407-420)
  407| def build_feature_vector(features: dict) -> list:
  408|     """
  409|     Convert a canonical feature dict to a deterministically-ordered list.
  410| 
  411|     Order is defined by CANONICAL_FEATURES (imported from features.feature_schema).
  412|     This is the ONLY place where dict → vector conversion happens.
  413| 
  414|     Args:
  415|         features: canonical feature dict (MUST pass validate_features first)
  416| 
  417|     Returns:
  418|         list of CANONICAL_FEATURE_DIM floats in canonical order
  419|     """
  420|     return [features[f] for f in CANONICAL_FEATURES]

### config_layer.rr.rr_dataset_builder:extract_target  (src/config_layer/rr/rr_dataset_builder.py:126-207)
  126| def extract_target(trade: Any, features: dict) -> Tuple[float, int]:
  127|     """
  128|     Extract RR regression and win/loss classification targets.
  129| 
  130|     RR resolution order (first non-None value wins):
  131|       1. trade["rr_achieved"]
  132|       2. trade["pnl_rr_net"]
  133|       3. Computed from trade["entry"], trade["sl"], trade["tp"]
  134| 
  135|     Win resolution order:
  136|       1. trade["outcome"]  → "WIN"/"W"/"TP"/"1" → 1, else 0
  137|       2. trade["win"]      → int/bool cast
  138|       3. Derived from rr > 0
  139| 
  140|     Args:
  141|         trade: trade dict or object
  142|         features: canonical feature dict (validated for schema conformance)
  143| 
  144|     Returns:
  145|         (rr, win): (float, int)
  146| 
  147|     Raises:
  148|         ValueError: if RR cannot be determined from any key
  149|         ValueError: if computed RR is zero-risk (entry == sl)
  150|     """
  151|     validate_features(features, CANONICAL_FEATURES)
  152| 
  153|     trade_dict = _to_trade_dict(trade)
  154| 
  155|     # ── RR: try all known key aliases ────────────────────────────────────────
  156|     rr: Optional[float] = None
  157| 
  158|     # Key 1: rr_achieved
  159|     rr = _safe_float(trade_dict.get("rr_achieved"))
  160| 
  161|     # Key 2: pnl_rr_net
  162|     if rr is None:
  163|         rr = _safe_float(trade_dict.get("pnl_rr_net"))
  164| 
  165|     # Key 3: compute from entry/sl/tp
  166|     if rr is None:
  167|         entry = _safe_float(trade_dict.get("entry"))
  168|         sl    = _safe_float(trade_dict.get("sl"))
  169|         tp    = _safe_float(trade_dict.get("tp"))
  170|         if entry is not None and sl is not None and tp is not None:
  171|             risk   = abs(entry - sl)
  172|             reward = abs(tp - entry)
  173|             if risk == 0.0:
  174|                 raise ValueError(
  175|                     "extract_target: computed RR impossible — entry == sl (zero risk)."
  176|                 )
  177|             rr = reward / risk
  178| 
  179|     if rr is None:
  180|         raise ValueError(
  181|             "extract_target: cannot determine RR — rr_achieved, pnl_rr_net, "
  182|             "and entry/sl/tp are all missing or invalid."
  183|         )
  184| 
  185|     # ── Win: try all known key aliases ───────────────────────────────────────
  186|     win: int
  187| 
  188|     outcome = trade_dict.get("outcome")
  189|     if outcome is not None:
  190|         if isinstance(outcome, str):
  191|             win = 1 if outcome.strip().upper() in ("WIN", "W", "TP", "TP_HIT", "1") else 0
  192|         else:
  193|             try:
  194|                 win = 1 if int(outcome) == 1 else 0
  195|             except (TypeError, ValueError):
  196|                 win = 1 if rr > 0 else 0
  197|     elif "win" in trade_dict:
  198|         win_val = trade_dict["win"]
  199|         try:
  200|             win = 1 if int(win_val) == 1 else 0
  201|         except (TypeError, ValueError):
  202|             win = 1 if rr > 0 else 0
  203|     else:
  204|         # Derive from rr sign — positive rr means the trade was profitable
  205|         win = 1 if rr > 0 else 0
  206| 
  207|     return rr, win
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.rr.rr_dataset_builder:validate_dataset_integrity  src/config_layer/rr/rr_dataset_builder.py:214  `def validate_dataset_integrity(`  - Hard validation: dataset must be non-degenerate.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.rr.rr_dataset_builder:_safe_float  src/config_layer/rr/rr_dataset_builder.py:54  `def _safe_float(v: Any) -> Optional[float]:`  - Return float(v) if valid and finite, else None.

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


============================== PACKET A-0058 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0058 (tier A) - root config_layer.rr.rr_fusion:RRFusionLayer.score
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RRFusionLayer.score -> RRFusionLayer._extract_gaussian_fields -> RRFusionLayer._get -> _passthrough -> RRFusionLayer._extract_canonical_features
- Called from: config_layer.rr.rr_fusion:RRFusionLayer.score_dict
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### config_layer.rr.rr_fusion:RRFusionLayer.score  (src/config_layer/rr/rr_fusion.py:141-205)
  141|     def score(
  142|         self,
  143|         trade: Any,
  144|         threshold: Optional[float] = None,
  145|     ) -> Dict[str, Any]:
  146|         g_score, g_pwin = self._extract_gaussian_fields(trade)
  147| 
  148|         if not self._enabled:
  149|             return _passthrough(g_score, g_pwin, "disabled")
  150| 
  151|         if not self._loaded:
  152|             return _passthrough(g_score, g_pwin, "model_not_loaded")
  153| 
  154|         thr = threshold if threshold is not None else self._threshold
  155| 
  156|         try:
  157|             features = self._extract_canonical_features(trade)
  158|             depth = float(features["retest_depth"])
  159|             body = float(features["body_ratio"])
  160|             disp = float(features["disp_strength"])
  161| 
  162|             if depth > _DRIFT_THRESHOLD or body > _DRIFT_THRESHOLD or disp > _DRIFT_THRESHOLD:
  163|                 logger.warning(
  164|                     "RRFusionLayer: feature drift detected (depth=%.3f body=%.3f disp=%.3f "
  165|                     "threshold=%.1f) — RR model bypassed, falling back to Gaussian.",
  166|                     depth, body, disp, _DRIFT_THRESHOLD,
  167|                 )
  168|                 # Audit-trail emit so TrainingTrigger._drift_gate_open() and
  169|                 # post-hoc forensics see this in logs/integrity_events.jsonl.
  170|                 # Wrapped: import failure must not break the hot-path fallback.
  171|                 try:
  172|                     from utils.integrity_events import emit_integrity_event
  173|                     emit_integrity_event(
  174|                         "RR_BYPASS", "WARNING", "rr_fusion",
  175|                         {"depth": depth, "body": body, "disp": disp,
  176|                          "threshold": _DRIFT_THRESHOLD},
  177|                     )
  178|                 except Exception:
  179|                     pass
  180|                 return _passthrough(g_score, g_pwin, "drift_detected")
  181| 
  182|             vector = build_feature_vector(features)
  183|             return self._engine.predict(  # type: ignore[union-attr]
  184|                 features=vector,
  185|                 ema_momentum_kernel_score=g_score,
  186|                 gaussian_p_win=g_pwin,
  187|                 threshold=thr,
  188|             )
  189|         except FeatureDimensionError as exc:
  190|             # Spine-safe refuse: do not score with a misaligned vector.
  191|             warnings.warn(f"[RRFusionLayer] {exc}")
  192|             try:
  193|                 from utils.integrity_events import emit_integrity_event
  194|                 emit_integrity_event(
  195|                     "RR_FEATURE_DIM_MISMATCH",
  196|                     "ERROR",
  197|                     "rr_fusion",
  198|                     {"error": str(exc), "action": "predict_refused"},
  199|                 )
  200|             except Exception:
  201|                 pass
  202|             return _passthrough(g_score, g_pwin, "feature_dimension_mismatch")
  203|         except Exception as exc:
  204|             warnings.warn(f"[RRFusionLayer] Inference error: {exc}")
  205|             return _passthrough(g_score, g_pwin, "inference_error")

### config_layer.rr.rr_fusion:_passthrough  (src/config_layer/rr/rr_fusion.py:39-46)
   39| def _passthrough(ema_momentum_kernel_score: float, gaussian_p_win: float, reason: str) -> Dict[str, Any]:
   40|     return {
   41|         "final_score": float(ema_momentum_kernel_score),
   42|         "expected_rr": 0.0,
   43|         "probability_of_win": float(gaussian_p_win),
   44|         "confidence": 0.0,
   45|         "status": reason,
   46|     }

### config_layer.rr.rr_fusion:RRFusionLayer._extract_canonical_features  (src/config_layer/rr/rr_fusion.py:127-139)
  127|     def _extract_canonical_features(self, trade: Any) -> dict:
  128|         trade_dict = trade if isinstance(trade, dict) else vars(trade) if hasattr(trade, "__dict__") else {}
  129| 
  130|         nested = trade_dict.get("features")
  131|         if isinstance(nested, dict):
  132|             validate_features(nested, CANONICAL_FEATURES)
  133|             validate_feature_values(nested)
  134|             return nested
  135| 
  136|         top_level = {k: trade_dict.get(k) for k in CANONICAL_FEATURES}
  137|         validate_features(top_level, CANONICAL_FEATURES)
  138|         validate_feature_values(top_level)
  139|         return top_level
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- features.feature_pipeline:build_feature_vector  src/features/feature_pipeline.py:407  `def build_feature_vector(features: dict) -> list:`  - Convert a canonical feature dict to a deterministically-ordered list.
- features.schema_validator:validate_features  src/features/schema_validator.py:21  `def validate_features(features: dict, schema: tuple) -> None:`  - Strict key-set validator — fail fast on ANY mismatch.
- features.schema_validator:validate_feature_values  src/features/schema_validator.py:46  `def validate_feature_values(features: dict) -> None:`  - Validate all feature values are finite floats (no NaN, no None, no inf).
TRIVIAL (omitted, <= 4 lines): RRFusionLayer._extract_gaussian_fields, RRFusionLayer._get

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


============================== PACKET A-0059 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0059 (tier A) - root config_layer.rr.rr_fusion:RRFusionLayer.is_loaded
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RRFusionLayer.is_loaded -> RRFusionLayer.load_error [i] -> RRFusionLayer.reload [i] -> RRFusionLayer._try_load -> score_trade [i] -> RRFusionLayer.__init__
- Called from: core.engine_runner:EngineRunner.__init__, scripts.analysis.implementation_model_validation_xauusd:validate_rr_fusion, scripts.analysis.rr_confidence_probe:main, scripts.analysis.run_rr_xauusd_2m:main
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### config_layer.rr.rr_fusion:RRFusionLayer.reload  (src/config_layer/rr/rr_fusion.py:267-277)
  267|     def reload(self, model_path: str = DEFAULT_MODEL_PATH) -> bool:
  268|         old_engine = self._engine
  269|         old_loaded = self._loaded
  270|         self._engine = None
  271|         self._loaded = False
  272|         self._try_load(model_path)
  273|         if not self._loaded:
  274|             self._engine = old_engine
  275|             self._loaded = old_loaded
  276|             return False
  277|         return True

### config_layer.rr.rr_fusion:RRFusionLayer._try_load  (src/config_layer/rr/rr_fusion.py:70-114)
   70|     def _try_load(self, path: str) -> None:
   71|         if not os.path.exists(path):
   72|             self._load_error = f"Model file not found: {path}"
   73|             warnings.warn(f"[RRFusionLayer] {self._load_error}. Running in passthrough mode.")
   74|             return
   75|         try:
   76|             engine = NanoInferenceEngine.load(path)
   77|             # P0 FAIL-CLOSED (2026-07-22): refuse to mark the layer loaded when the
   78|             # checkpoint width ≠ live canonical width. The spine always feeds
   79|             # build_feature_vector() → CANONICAL_FEATURE_DIM floats; a narrower
   80|             # model would previously silent-truncate (FAIL_OPEN). Keep the engine
   81|             # reference for diagnostics but is_loaded stays False so score() never
   82|             # runs predict on a misaligned contract.
   83|             model_n = int(getattr(engine, "n_features", len(engine.W)))
   84|             if model_n != CANONICAL_FEATURE_DIM:
   85|                 self._engine = engine
   86|                 self._loaded = False
   87|                 self._load_error = (
   88|                     f"FeatureDimensionError: rr model n_features={model_n} != "
   89|                     f"CANONICAL_FEATURE_DIM={CANONICAL_FEATURE_DIM}. "
   90|                     f"Remap or retrain before enabling rr_fusion — refusing load "
   91|                     f"(fail-closed; no silent truncate)."
   92|                 )
   93|                 warnings.warn(f"[RRFusionLayer] {self._load_error}")
   94|                 try:
   95|                     from utils.integrity_events import emit_integrity_event
   96|                     emit_integrity_event(
   97|                         "RR_FEATURE_DIM_MISMATCH",
   98|                         "ERROR",
   99|                         "rr_fusion",
  100|                         {
  101|                             "model_n_features": model_n,
  102|                             "canonical_feature_dim": CANONICAL_FEATURE_DIM,
  103|                             "model_path": path,
  104|                             "action": "load_refused",
  105|                         },
  106|                     )
  107|                 except Exception:
  108|                     pass
  109|                 return
  110|             self._engine = engine
  111|             self._loaded = True
  112|         except Exception as exc:
  113|             self._load_error = str(exc)
  114|             warnings.warn(f"[RRFusionLayer] Failed to load model: {exc}. Running in passthrough mode.")

### config_layer.rr.rr_fusion:score_trade  (src/config_layer/rr/rr_fusion.py:280-286)
  280| def score_trade(
  281|     trade_record: Any,
  282|     model_path: str = DEFAULT_MODEL_PATH,
  283|     threshold: float = 0.5,
  284| ) -> Dict[str, Any]:
  285|     layer = RRFusionLayer(model_path=model_path, threshold=threshold)
  286|     return layer.score(trade_record)

### config_layer.rr.rr_fusion:RRFusionLayer.__init__  (src/config_layer/rr/rr_fusion.py:54-68)
   54|     def __init__(
   55|         self,
   56|         model_path: str = DEFAULT_MODEL_PATH,
   57|         threshold: float = 0.5,
   58|         enabled: bool = True,
   59|     ) -> None:
   60|         self._threshold = threshold
   61|         self._enabled = enabled
   62|         self._engine: Optional[NanoInferenceEngine] = None
   63|         self._loaded = False
   64|         self._load_error = ""
   65| 
   66|         if not enabled:
   67|             return
   68|         self._try_load(model_path)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
TRIVIAL (omitted, <= 4 lines): RRFusionLayer.is_loaded, RRFusionLayer.load_error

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


============================== PACKET A-0060 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0060 (tier A) - root config_layer.rr.rr_trained:_require_rr_gate
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _require_rr_gate -> RRPatternTrainer.save [i] -> NanoInferenceEngine.__init__ [i] -> NanoInferenceEngine.load [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.rr.rr_trained:RRPatternTrainer.save  (src/config_layer/rr/rr_trained.py:309-314)
  309|     def save(self, path: str = DEFAULT_MODEL_PATH) -> None:
  310|         if self.state is None:
  311|             raise RuntimeError("Call train() before save().")
  312|         os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
  313|         with open(path, "w", encoding="utf-8") as f:
  314|             json.dump(self.state, f, separators=(",", ":"))

### config_layer.rr.rr_trained:NanoInferenceEngine.__init__  (src/config_layer/rr/rr_trained.py:429-448)
  429|     def __init__(self, state_dict: Dict[str, Any]) -> None:
  430|         self.W = tuple(float(x) for x in state_dict["ridge_w"])
  431|         self.b = float(state_dict["ridge_b"])
  432|         self.n_features = len(self.W)
  433| 
  434|         self.scale_mu = tuple(float(x) for x in state_dict["scale_mu"])
  435|         self.scale_sigma = tuple(float(x) for x in state_dict["scale_sigma"])
  436| 
  437|         self.gnb_C_loss = tuple(float(x) for x in state_dict["gnb_C"][0])
  438|         self.gnb_V_loss = tuple(float(x) for x in state_dict["gnb_V"][0])
  439|         self.gnb_mu_loss = tuple(float(x) for x in state_dict["gnb_mu"][0])
  440|         self.gnb_C_win = tuple(float(x) for x in state_dict["gnb_C"][1])
  441|         self.gnb_V_win = tuple(float(x) for x in state_dict["gnb_V"][1])
  442|         self.gnb_mu_win = tuple(float(x) for x in state_dict["gnb_mu"][1])
  443| 
  444|         self.conf_mu = tuple(float(x) for x in state_dict["conf_mu"])
  445|         self.conf_P = tuple(tuple(float(x) for x in row) for row in state_dict["conf_P"])
  446|         # zero_indices: features zeroed at train-time — apply same mask at predict-time.
  447|         # Empty tuple when loading models trained without --zero-price-features (backward compat).
  448|         self.zero_indices = tuple(int(i) for i in state_dict.get("zero_indices", []))
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _require_rr_gate, NanoInferenceEngine.load

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cls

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


============================== PACKET A-0061 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0061 (tier A) - root config_layer.rr.rr_trained:NanoInferenceEngine.predict
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): NanoInferenceEngine.predict -> _confidence_bypass -> _chi2_sf -> _gammq -> _gser -> _gcf -> _sigmoid
- Called from: scripts.analysis.rr_confidence_probe:_chi2_isf, scripts.analysis.rr_confidence_probe:_target_calibration_table

CODE (only these functions are under review; STUBS are context only)
### config_layer.rr.rr_trained:NanoInferenceEngine.predict  (src/config_layer/rr/rr_trained.py:456-544)
  456|     def predict(
  457|         self,
  458|         features: List[float],
  459|         ema_momentum_kernel_score: float,
  460|         gaussian_p_win: float,
  461|         threshold: float = 0.5,
  462|     ) -> Dict[str, Any]:
  463|         n = len(self.W)
  464|         # P0 FAIL-CLOSED (2026-07-22): never silently truncate longer vectors.
  465|         # Schema v4 (39-dim) vs v3 models (38-dim) would misalign every trailing
  466|         # feature under index truncation — that is a fail-open scoring path.
  467|         # Exact width only; remap or retrain to change width.
  468|         got = len(features)
  469|         if got != n:
  470|             raise FeatureDimensionError(
  471|                 f"NanoInferenceEngine.predict: expected exactly {n} features "
  472|                 f"(model n_features={n}), got {got}. "
  473|                 f"Refusing silent truncate/pad — remap or retrain for the live "
  474|                 f"schema (CANONICAL_FEATURE_DIM={CANONICAL_FEATURE_DIM})."
  475|             )
  476| 
  477|         # Apply same feature zeroing used at train-time (price-level de-anchoring).
  478|         # Mutating caller data is unexpected; always work on a copy when zeroing.
  479|         if self.zero_indices:
  480|             features = list(features)
  481|             for idx in self.zero_indices:
  482|                 if idx < n:
  483|                     features[idx] = 0.0
  484| 
  485|         X = [
  486|             (float(features[i]) - self.scale_mu[i]) / self.scale_sigma[i]
  487|             for i in range(n)
  488|         ]
  489| 
  490|         delta = [X[i] - self.conf_mu[i] for i in range(n)]
  491|         d_sq = 0.0
  492|         for i in range(n):
  493|             row_dot = 0.0
  494|             Pi = self.conf_P[i]
  495|             for j in range(n):
  496|                 row_dot += Pi[j] * delta[j]
  497|             d_sq += delta[i] * row_dot
  498| 
  499|         d_sq_raw = d_sq                        # F-044: keep pre-clip distance for the dof-aware gate
  500|         if d_sq > _MAHAL_CLIP:
  501|             d_sq = _MAHAL_CLIP
  502| 
  503|         confidence = math.exp(-0.5 * d_sq)
  504|         confidence = min(1.0, max(0.0, confidence))
  505| 
  506|         dof = n - len(self.zero_indices)       # rank of the Mahalanobis form (zeroed dims contribute 0)
  507|         if _confidence_bypass(d_sq_raw, dof, confidence):
  508|             return {
  509|                 "final_score": float(ema_momentum_kernel_score),
  510|                 "expected_rr": 0.0,
  511|                 "probability_of_win": float(gaussian_p_win),
  512|                 "confidence": float(confidence),
  513|                 "status": "bypassed_low_confidence",
  514|             }
  515| 
  516|         expected_rr = sum(X[i] * self.W[i] for i in range(n)) + self.b
  517|         expected_rr = min(RR_SCORE_MAX, max(RR_SCORE_MIN, expected_rr))
  518| 
  519|         ll_loss = 0.0
  520|         ll_win = 0.0
  521|         for i in range(n):
  522|             ll_loss += self.gnb_C_loss[i] - 0.5 * self.gnb_V_loss[i] * (X[i] - self.gnb_mu_loss[i]) ** 2
  523|             ll_win += self.gnb_C_win[i] - 0.5 * self.gnb_V_win[i] * (X[i] - self.gnb_mu_win[i]) ** 2
  524| 
  525|         max_ll = ll_win if ll_win > ll_loss else ll_loss
  526|         exp_loss = math.exp(ll_loss - max_ll)
  527|         exp_win = math.exp(ll_win - max_ll)
  528|         p_win = exp_win / (exp_loss + exp_win)
  529| 
  530|         ml_score = _sigmoid(expected_rr / 3.0)
  531|         final_score = _W_GAUSSIAN * ema_momentum_kernel_score + _W_ML * ml_score + _W_CONFIDENCE * confidence
  532| 
  533|         status = "success"
  534|         if ema_momentum_kernel_score < threshold and final_score > ema_momentum_kernel_score:
  535|             final_score = ema_momentum_kernel_score
  536|             status = "capped_by_threshold"
  537| 
  538|         return {
  539|             "final_score": float(final_score),
  540|             "expected_rr": float(expected_rr),
  541|             "probability_of_win": float(p_win),
  542|             "confidence": float(confidence),
  543|             "status": status,
  544|         }

### config_layer.rr.rr_trained:_confidence_bypass  (src/config_layer/rr/rr_trained.py:166-177)
  166| def _confidence_bypass(d_sq_raw: float, dof: int, confidence: float) -> bool:
  167|     """True → bypass rr_fusion to the Gaussian score. Dispatches on `_GATE_MODE`.
  168|     `d_sq_raw` is the UN-clipped Mahalanobis distance; `confidence` is exp(-0.5·clipped d_sq)."""
  169|     if _GATE_MODE == "legacy_scalar":
  170|         return confidence < _CONF_BYPASS                       # byte-identical to the historical gate
  171|     if _GATE_MODE == "chi2_tail":
  172|         return _chi2_sf(d_sq_raw, dof) < _GATE_P_THRESHOLD     # bypass only genuine upper-tail outliers
  173|     if _GATE_MODE == "dof_scaled":
  174|         return (d_sq_raw / dof) > _GATE_DOF_SCALED_MAX if dof > 0 else True
  175|     if _GATE_MODE == "percentile":
  176|         return d_sq_raw > _GATE_DSQ_CUT                         # cut calibrated from training-d_sq CDF
  177|     raise ValueError(f"unknown _GATE_MODE {_GATE_MODE!r}")      # unreachable (validated at import)

### config_layer.rr.rr_trained:_chi2_sf  (src/config_layer/rr/rr_trained.py:112-117)
  112| def _chi2_sf(x: float, dof: int) -> float:
  113|     """Survival function P(χ²_dof > x) = Q(dof/2, x/2), regularized upper incomplete gamma.
  114|     Pure-Python (Numerical Recipes gammq); the inference hot-path stays numpy-free."""
  115|     if dof <= 0:
  116|         return 1.0
  117|     return _gammq(dof / 2.0, x / 2.0)

### config_layer.rr.rr_trained:_gammq  (src/config_layer/rr/rr_trained.py:120-127)
  120| def _gammq(s: float, x: float) -> float:
  121|     if x < 0.0 or s <= 0.0:
  122|         raise ValueError("_gammq: require x>=0, s>0")
  123|     if x == 0.0:
  124|         return 1.0
  125|     if x < s + 1.0:
  126|         return 1.0 - _gser(s, x)          # series gives P; Q = 1 - P
  127|     return _gcf(s, x)                       # continued fraction gives Q directly

### config_layer.rr.rr_trained:_gser  (src/config_layer/rr/rr_trained.py:130-140)
  130| def _gser(s: float, x: float) -> float:
  131|     ap = s
  132|     total = 1.0 / s
  133|     delta = total
  134|     for _ in range(1000):
  135|         ap += 1.0
  136|         delta *= x / ap
  137|         total += delta
  138|         if abs(delta) < abs(total) * 1e-15:
  139|             break
  140|     return total * math.exp(-x + s * math.log(x) - math.lgamma(s))

### config_layer.rr.rr_trained:_gcf  (src/config_layer/rr/rr_trained.py:143-163)
  143| def _gcf(s: float, x: float) -> float:
  144|     tiny = 1e-300
  145|     b = x + 1.0 - s
  146|     c = 1.0 / tiny
  147|     d = 1.0 / b
  148|     h = d
  149|     for i in range(1, 1000):
  150|         an = -i * (i - s)
  151|         b += 2.0
  152|         d = an * d + b
  153|         if abs(d) < tiny:
  154|             d = tiny
  155|         c = b + an / c
  156|         if abs(c) < tiny:
  157|             c = tiny
  158|         d = 1.0 / d
  159|         delta = d * c
  160|         h *= delta
  161|         if abs(delta - 1.0) < 1e-15:
  162|             break
  163|     return math.exp(-x + s * math.log(x) - math.lgamma(s)) * h

### config_layer.rr.rr_trained:_sigmoid  (src/config_layer/rr/rr_trained.py:180-185)
  180| def _sigmoid(x: float) -> float:
  181|     if x >= 20.0:
  182|         return 1.0
  183|     if x <= -20.0:
  184|         return 0.0
  185|     return 1.0 / (1.0 + math.exp(-x))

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


============================== PACKET A-0062 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0062 (tier A) - root config_layer.rr.rr_trained:train_and_save
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): train_and_save -> RRPatternTrainer.__init__ -> _require_rr -> RRPatternTrainer.train [i] -> RRPatternTrainer.loocv_report [i]
- Called from: scripts.research.rr_kill_test_clean_l3:main, scripts.research.rr_shadow_value:main, scripts.training.train_rr_model:main, scripts.training.train_trade_net_v2:_train_model, training.trainer:train

CODE (only these functions are under review; STUBS are context only)
### config_layer.rr.rr_trained:train_and_save  (src/config_layer/rr/rr_trained.py:547-557)
  547| def train_and_save(
  548|     X: List[List[float]],
  549|     y_rr: List[float],
  550|     y_win: List[int],
  551|     path: str = DEFAULT_MODEL_PATH,
  552|     ridge_alpha: Optional[float] = None,
  553| ) -> Dict[str, Any]:
  554|     trainer = RRPatternTrainer(ridge_alpha=ridge_alpha)
  555|     trainer.train(X, y_rr, y_win)
  556|     trainer.save(path)
  557|     return trainer.loocv_report(X, y_rr, y_win)

### config_layer.rr.rr_trained:RRPatternTrainer.__init__  (src/config_layer/rr/rr_trained.py:191-201)
  191|     def __init__(
  192|         self,
  193|         ridge_alpha: Optional[float] = None,
  194|         gnb_var_smoothing: Optional[float] = None,
  195|     ):
  196|         # None = "use the declared rr_model value" (strict read), not a code literal.
  197|         self.ridge_alpha = _require_rr("ridge_alpha") if ridge_alpha is None else ridge_alpha
  198|         self.gnb_var_smoothing = (
  199|             _require_rr("gnb_var_smoothing") if gnb_var_smoothing is None else gnb_var_smoothing
  200|         )
  201|         self.state: Optional[Dict[str, Any]] = None

### config_layer.rr.rr_trained:RRPatternTrainer.train  (src/config_layer/rr/rr_trained.py:203-307)
  203|     def train(
  204|         self,
  205|         X: List[List[float]],
  206|         y_rr: List[float],
  207|         y_win: List[int],
  208|     ) -> Dict[str, Any]:
  209|         try:
  210|             import numpy as np
  211|             from sklearn.covariance import LedoitWolf
  212|             from sklearn.linear_model import Ridge
  213|         except ImportError as e:
  214|             raise ImportError(
  215|                 "Training requires numpy and scikit-learn. Install with: pip install numpy scikit-learn"
  216|             ) from e
  217| 
  218|         n = len(X)
  219|         if n < MIN_SAMPLES:
  220|             raise ValueError(f"Need >= {MIN_SAMPLES} samples, got {n}.")
  221| 
  222|         Xnp = np.array(X, dtype=np.float64)
  223|         yr = np.array(y_rr, dtype=np.float64)
  224|         yw = np.array(y_win, dtype=np.int32)
  225| 
  226|         if Xnp.ndim != 2 or Xnp.shape[1] != N_FEATURES:
  227|             raise ValueError(
  228|                 f"RRPatternTrainer.train: expected X shape (*,{N_FEATURES}), got {Xnp.shape}."
  229|             )
  230| 
  231|         scale_mu = Xnp.mean(axis=0)
  232|         scale_std = Xnp.std(axis=0)
  233|         scale_std[scale_std == 0.0] = 1.0
  234|         Xs = (Xnp - scale_mu) / scale_std
  235| 
  236|         ridge = Ridge(alpha=self.ridge_alpha, fit_intercept=True)
  237|         ridge.fit(Xs, yr)
  238|         ridge_w = ridge.coef_.tolist()
  239|         ridge_b = float(ridge.intercept_)
  240| 
  241|         gnb_C: List[List[float]] = []
  242|         gnb_V: List[List[float]] = []
  243|         gnb_mu: List[List[float]] = []
  244|         for c in [0, 1]:
  245|             mask = yw == c
  246|             n_c = int(mask.sum())
  247|             if n_c == 0:
  248|                 prior_c = 1e-10
  249|                 mu_c = Xs.mean(axis=0)
  250|                 var_c = np.ones(N_FEATURES)
  251|             else:
  252|                 prior_c = n_c / n
  253|                 mu_c = Xs[mask].mean(axis=0)
  254|                 var_c = Xs[mask].var(axis=0) + self.gnb_var_smoothing
  255| 
  256|             C_c = np.log(prior_c) - 0.5 * np.log(2.0 * math.pi * var_c)
  257|             V_c = 1.0 / var_c
  258| 
  259|             gnb_C.append(C_c.tolist())
  260|             gnb_V.append(V_c.tolist())
  261|             gnb_mu.append(mu_c.tolist())
  262| 
  263|         eps = 1e-6
  264|         try:
  265|             lw = LedoitWolf(assume_centered=False)
  266|             lw.fit(Xs)
  267|             conf_mu = lw.location_.tolist()
  268|             conf_P = lw.get_precision().tolist()
  269|         except Exception as exc:
  270|             warnings.warn(f"LedoitWolf failed ({exc}); falling back to diagonal precision.")
  271|             conf_mu = Xs.mean(axis=0).tolist()
  272|             var_all = Xs.var(axis=0) + eps
  273|             conf_P = np.diag(1.0 / var_all).tolist()
  274| 
  275|         # Training-distribution metadata (F-044 percentile-gate provenance): per-row Mahalanobis d_sq
  276|         # (SAME definition as predict()) → percentiles. Makes `confidence_gate.mode=percentile`
  277|         # d_sq_cut a reproducible contract instead of an implicit assumption. effective_dof accounts
  278|         # for constant-zero (price-anchored) columns, which contribute 0 to d_sq.
  279|         _delta = Xs - np.asarray(conf_mu)
  280|         _d_sq = np.einsum("ij,jk,ik->i", _delta, np.asarray(conf_P), _delta)
  281|         _n_const_zero = int(np.sum(scale_std == 1.0))  # cols the trainer forced to unit std (const)
  282|         training_distribution = {
  283|             "n": int(n),
  284|             "effective_dof": int(N_FEATURES - _n_const_zero),
  285|             "d_sq_p50": float(np.percentile(_d_sq, 50)),
  286|             "d_sq_p90": float(np.percentile(_d_sq, 90)),
  287|             "d_sq_p95": float(np.percentile(_d_sq, 95)),
  288|             "d_sq_p99": float(np.percentile(_d_sq, 99)),
  289|         }
  290| 
  291|         self.state = {
  292|             "ridge_w": ridge_w,
  293|             "ridge_b": ridge_b,
  294|             "gnb_C": gnb_C,
  295|             "gnb_V": gnb_V,
  296|             "gnb_mu": gnb_mu,
  297|             "conf_mu": conf_mu,
  298|             "conf_P": conf_P,
  299|             "scale_mu": scale_mu.tolist(),
  300|             "scale_sigma": scale_std.tolist(),
  301|             "n_features": N_FEATURES,
  302|             "n_train": n,
  303|             "ridge_alpha": self.ridge_alpha,
  304|             "feature_schema": f"canonical_{N_FEATURES}",
  305|             "training_distribution": training_distribution,
  306|         }
  307|         return self.state

### config_layer.rr.rr_trained:RRPatternTrainer.loocv_report  (src/config_layer/rr/rr_trained.py:316-401)
  316|     def loocv_report(
  317|         self,
  318|         X: List[List[float]],
  319|         y_rr: List[float],
  320|         y_win: List[int],
  321|     ) -> Dict[str, Any]:
  322|         try:
  323|             import numpy as np
  324|             from sklearn.linear_model import Ridge
  325|         except ImportError as e:
  326|             raise ImportError("LOOCV requires numpy and scikit-learn.") from e
  327| 
  328|         n = len(X)
  329|         if n < MIN_SAMPLES:
  330|             raise ValueError(f"Need >= {MIN_SAMPLES} samples for LOOCV, got {n}.")
  331| 
  332|         Xnp = np.array(X, dtype=np.float64)
  333|         yr = np.array(y_rr, dtype=np.float64)
  334|         yw = np.array(y_win, dtype=np.int32)
  335| 
  336|         pred_rr = np.zeros(n)
  337|         pred_pwin = np.zeros(n)
  338| 
  339|         for i in range(n):
  340|             idx_tr = list(range(n))
  341|             idx_tr.pop(i)
  342|             Xtr = Xnp[idx_tr]
  343|             ytr = yr[idx_tr]
  344|             ywtr = yw[idx_tr]
  345| 
  346|             mu = Xtr.mean(axis=0)
  347|             std = Xtr.std(axis=0)
  348|             std[std == 0.0] = 1.0
  349|             Xtr_s = (Xtr - mu) / std
  350|             Xte_s = (Xnp[i] - mu) / std
  351| 
  352|             ridge = Ridge(alpha=self.ridge_alpha, fit_intercept=True)
  353|             ridge.fit(Xtr_s, ytr)
  354|             pred_rr[i] = ridge.coef_.dot(Xte_s) + float(ridge.intercept_)
  355| 
  356|             log_probs = []
  357|             for c in [0, 1]:
  358|                 mask = ywtr == c
  359|                 n_c = int(mask.sum())
  360|                 if n_c == 0:
  361|                     log_probs.append(-1e9)
  362|                     continue
  363|                 prior_c = n_c / len(ywtr)
  364|                 mu_c = Xtr_s[mask].mean(axis=0)
  365|                 var_c = Xtr_s[mask].var(axis=0) + self.gnb_var_smoothing
  366|                 C_c = math.log(prior_c) - 0.5 * float(np.log(2.0 * math.pi * var_c).sum())
  367|                 ll = C_c - 0.5 * float(((Xte_s - mu_c) ** 2 / var_c).sum())
  368|                 log_probs.append(ll)
  369| 
  370|             max_lp = max(log_probs)
  371|             exps = [math.exp(lp - max_lp) for lp in log_probs]
  372|             pred_pwin[i] = exps[1] / (exps[0] + exps[1])
  373| 
  374|         rr_corr = float(np.corrcoef(pred_rr, yr)[0, 1])
  375|         if math.isnan(rr_corr):
  376|             rr_corr = 0.0
  377| 
  378|         brier = float(((pred_pwin - yw.astype(float)) ** 2).mean())
  379| 
  380|         n_buckets = 10
  381|         buckets = []
  382|         sorted_idx = np.argsort(pred_pwin)
  383|         chunk = n // n_buckets
  384|         for b in range(n_buckets):
  385|             start = b * chunk
  386|             end = start + chunk if b < n_buckets - 1 else n
  387|             bi = sorted_idx[start:end]
  388|             buckets.append(
  389|                 {
  390|                     "predicted_p_win": round(float(pred_pwin[bi].mean()), 4),
  391|                     "actual_win_rate": round(float(yw[bi].mean()), 4),
  392|                     "n": int(len(bi)),
  393|                 }
  394|             )
  395| 
  396|         return {
  397|             "rr_corr": round(rr_corr, 4),
  398|             "brier_score": round(brier, 4),
  399|             "calibration_buckets": buckets,
  400|             "n_samples": n,
  401|         }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _require_rr

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7]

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

