
============================== PACKET A-0078 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0078 (tier A) - root core.backtest_port:BacktestResult.win_rate
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BacktestResult.win_rate -> BacktestResult.avg_rr_net [i] -> BacktestResult.to_dict [i] -> BacktestPort.run [i] -> default_backtest_factory [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.backtest_port:BacktestPort.run  (src/core/backtest_port.py:54-59)
   54|     def run(
   55|         self,
   56|         candle_source: Iterator[Any],
   57|         total_candles: int,
   58|         output_dir: str = "results",
   59|     ) -> BacktestResult: ...

### core.backtest_port:default_backtest_factory  (src/core/backtest_port.py:66-78)
   66| def default_backtest_factory(
   67|     bt_config: Any,
   68|     csv_path: str | None = None,
   69|     **kwargs: Any,
   70| ) -> BacktestPort:
   71|     """Default factory: lazily resolve the concrete runtime implementation.
   72| 
   73|     The import lives **inside** the call so that importing this module (or any
   74|     consumer that injects this default) never triggers a ``runtime.backtest_v2``
   75|     import — that is the dependency inversion.
   76|     """
   77|     from runtime.backtest_v2 import BacktestRunner  # lazy: breaks module-level upward edge
   78|     return BacktestRunner(bt_config, csv_path=csv_path, **kwargs)
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
TRIVIAL (omitted, <= 4 lines): BacktestResult.win_rate, BacktestResult.avg_rr_net, BacktestResult.to_dict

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


============================== PACKET A-0079 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0079 (tier A) - root core.collector:Collector.log
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _json_serializable
- Called from: core.collector:collect
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### core.collector:_json_serializable  (src/core/collector.py:86-97)
   86| def _json_serializable(obj):
   87|     if isinstance(obj, np.floating):
   88|         return float(obj)
   89|     if isinstance(obj, np.integer):
   90|         return int(obj)
   91|     if isinstance(obj, np.ndarray):
   92|         return obj.tolist()
   93|     if isinstance(obj, dict):
   94|         return {k: _json_serializable(v) for k, v in obj.items()}
   95|     if isinstance(obj, (list, tuple)):
   96|         return [_json_serializable(i) for i in obj]
   97|     return obj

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


============================== PACKET A-0080 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0080 (tier A) - root core.collector:Collector.log
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Collector.log -> collect -> _to_float -> _engine_value -> _zonegate_value_keys -> _declared_zonegate_score_key -> _to_int -> _to_bool
- Called from: runtime.live_engine_hook:HookedLiveEngine.process
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### core.collector:Collector.log  (src/core/collector.py:200-230)
  200|     def log(self, record: dict):
  201|         try:
  202|             # Extract fields safely
  203|             trade_id = record.get("features", {}).get("id", "unknown")
  204| 
  205|             features = record.get("features", {})
  206| 
  207|             engine_outputs = record.get("engines", {})
  208| 
  209|             outcome = {
  210|                 "rr": record.get("pnl", 0.0),
  211|                 "win": record.get("decision") == "ACCEPT",
  212|             }
  213| 
  214|             context = {}
  215|             fusion_output = record.get("fusion", {})
  216| 
  217|             collect(
  218|                 trade_id=trade_id,
  219|                 features=features,
  220|                 engine_outputs=engine_outputs,
  221|                 outcome=outcome,
  222|                 context=context,
  223|                 fusion_output=fusion_output,
  224|             )
  225| 
  226|         except Exception as e:
  227|             _log.info(json.dumps({
  228|                 "error": str(e),
  229|                 "raw_record": record
  230|             }))

### core.collector:collect  (src/core/collector.py:99-195)
   99| def collect(
  100|     trade_id: str,
  101|     features: dict,
  102|     engine_outputs: dict,
  103|     outcome: dict,
  104|     context: dict | None = None,
  105|     fusion_output: dict | None = None,
  106| ) -> None:
  107|     features = features or {}
  108|     engine_outputs = engine_outputs or {}
  109|     outcome = outcome or {}
  110|     context = context or {}
  111|     fusion_output = fusion_output or {}
  112| 
  113|     p_win = _to_float(
  114|         context.get("gaussian_p_win", context.get("p_win", outcome.get("p_win", 0.0))),
  115|         0.0,
  116|     )
  117|     gaussian_rr = _to_float(outcome.get("gaussian_rr", 0.0), 0.0)
  118|     rr_fusion = _to_float(outcome.get("rr_fusion", 0.0), 0.0)
  119|     actual_rr = _to_float(outcome.get("rr", 0.0), 0.0)
  120| 
  121|     engines_flat = {
  122|         "crt": _engine_value(engine_outputs.get("crt"), ("score",)),
  123|         "ema_momentum_kernel": _engine_value(engine_outputs.get("ema_momentum_kernel"), ("score",)),
  124|         "adapter": _engine_value(engine_outputs.get("adapter"), ("score",)),
  125|         "candle_commitment": _engine_value(engine_outputs.get("candle_commitment"), ("score",)),
  126|         "feature_cluster_similarity": _engine_value(engine_outputs.get("feature_cluster_similarity"), _zonegate_value_keys()),
  127|         "llm": _engine_value(engine_outputs.get("llm"), ("score",)),
  128|     }
  129|     ema_momentum_kernel_score = _to_float(
  130|         context.get("ema_momentum_kernel_score", context.get("score", engines_flat.get("ema_momentum_kernel", 0.0))),
  131|         0.0,
  132|     )
  133| 
  134|     record = {
  135|         "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  136|         "config_version": _COLLECTOR_PROD_VERSION,
  137|         "id": trade_id,
  138|         "features": {
  139|             "body_ratio": _to_float(features.get("body_ratio", 0.0), 0.0),
  140|             "retest_depth": _to_float(features.get("retest_depth", 0.0), 0.0),
  141|             "displacement": _to_float(features.get("displacement", 0.0), 0.0),
  142|         },
  143|         "context": {
  144|             "ema_momentum_kernel_score": ema_momentum_kernel_score,
  145|             "p_win": p_win,
  146|             "candles_since_sweep": _to_int(
  147|                 context.get(
  148|                     "candles_since_sweep",
  149|                     features.get("candles_since_sweep", 0),
  150|                 ),
  151|                 0,
  152|             ),
  153|             "sweep_detected": _to_bool(
  154|                 context.get("sweep_detected", features.get("sweep_detected", False)),
  155|                 False,
  156|             ),
  157|             "double_sweep": _to_bool(
  158|                 context.get("double_sweep", features.get("double_sweep", False)),
  159|                 False,
  160|             ),
  161|         },
  162|         "engines": engines_flat,
  163|         "engines_raw": engine_outputs,
  164|         "fusion": fusion_output,
  165|         "outcome": {
  166|             "rr": actual_rr,
  167|             "predicted_rr": {
  168|                 "gaussian_rr": gaussian_rr,
  169|                 "rr_fusion": rr_fusion,
  170|             },
  171|             "gaussian_rr": gaussian_rr,
  172|             "rr_fusion": rr_fusion,
  173|             "actual": {
  174|                 "win": _to_bool(outcome.get("win", False), False),
  175|                 "rr": actual_rr,
  176|             },
  177|             "predicted": {
  178|                 "gaussian_rr": gaussian_rr,
  179|                 "rr_fusion": rr_fusion,
  180|                 "p_win": p_win,
  181|             },
  182|         },
  183|         # Phase D: strategy memory — populated from context["strategy"] when available.
  184|         # winning_id: strategy that produced the top signal ("S1" | "S3" | "").
  185|         # crt_path: compact CRT transition codes at decision time (["S","D","T","X"]).
  186|         # pattern_hash: 16-char SHA-256 cluster fingerprint for expectancy lookup.
  187|         # hypotheses: StrategyIntent.to_dict() list from OrchestratorResult.
  188|         "strategy": {
  189|             "winning_id":   str(context.get("strategy", {}).get("winning_id",   "")),
  190|             "crt_path":     list(context.get("strategy", {}).get("crt_path",    [])),
  191|             "pattern_hash": str(context.get("strategy", {}).get("pattern_hash", "")),
  192|             "hypotheses":   list(context.get("strategy", {}).get("hypotheses",  [])),
  193|         },
  194|     }
  195|     _log.info(json.dumps(_json_serializable(record)))

### core.collector:_engine_value  (src/core/collector.py:46-51)
   46| def _engine_value(engine_payload, keys: tuple[str, ...], default: float = 0.0) -> float:
   47|     if isinstance(engine_payload, dict):
   48|         for key in keys:
   49|             if key in engine_payload:
   50|                 return _to_float(engine_payload.get(key), default)
   51|     return default

### core.collector:_zonegate_value_keys  (src/core/collector.py:75-83)
   75| def _zonegate_value_keys() -> tuple[str, str]:
   76|     # COLLECTOR_ZONEGATE_SCORE_KEY stays an explicit operator override; when it is NOT set the
   77|     # declared config key is the authority (no literal default).
   78|     override = os.environ.get("COLLECTOR_ZONEGATE_SCORE_KEY")
   79|     raw = override if override is not None else _declared_zonegate_score_key()
   80|     preferred = str(raw).strip().lower()
   81|     if preferred in {"score", "zonegate.score"}:
   82|         return ("score", "zone")
   83|     return ("zone", "score")

### core.collector:_declared_zonegate_score_key  (src/core/collector.py:57-72)
   57| def _declared_zonegate_score_key() -> str:
   58|     """The declared ``collector.zonegate_score_key`` (EPIC-84 STORY-84.2: was the literal
   59|     env default 'zone'). A missing section/key raises ConfigKeyMissingError. Cached per process."""
   60|     global _ZONEGATE_SCORE_KEY_CACHE
   61|     if _ZONEGATE_SCORE_KEY_CACHE is None:
   62|         from config_layer.production_config import get_prod_section
   63|         try:
   64|             section = get_prod_section("collector")
   65|         except RuntimeError as exc:  # section absent from the production config
   66|             raise ConfigKeyMissingError(
   67|                 ["collector"], section="<root>", consumer="Collector",
   68|             ) from exc
   69|         _ZONEGATE_SCORE_KEY_CACHE = str(require(
   70|             section, "zonegate_score_key", section_name="collector", consumer="Collector",
   71|         ))
   72|     return _ZONEGATE_SCORE_KEY_CACHE

### core.collector:_to_bool  (src/core/collector.py:32-43)
   32| def _to_bool(value, default: bool = False) -> bool:
   33|     if isinstance(value, bool):
   34|         return value
   35|     if value is None:
   36|         return default
   37|     if isinstance(value, str):
   38|         norm = value.strip().lower()
   39|         if norm in {"1", "true", "yes", "y", "on"}:
   40|             return True
   41|         if norm in {"0", "false", "no", "n", "off"}:
   42|             return False
   43|     return bool(value)
STUBS (callees outside this flow - signature + first docstring line only)
- core.collector:_json_serializable  src/core/collector.py:86  `def _json_serializable(obj):`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _to_float, _to_int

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


============================== PACKET A-0081 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0081 (tier A) - root core.convergence_controller:ConvergenceController.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConvergenceController.from_prod_config -> ConvergenceController.__init__ [i] -> _clamp -> ConvergenceController.is_warm [i] -> ConvergenceController.threshold [i] -> ConvergenceController.apply [i] -> ConvergenceController.calibrate_score -> ConvergenceController.accept_rate [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.convergence_controller:ConvergenceController.from_prod_config  (src/core/convergence_controller.py:82-110)
   82|     def from_prod_config(cls, window_size: int) -> "ConvergenceController":
   83|         """Production constructor — fail-fast. Strict-reads the ``convergence_controller``
   84|         section (no silent defaults); a missing section or key raises. The BEHAVIORAL knobs
   85|         below were formerly module-level constants."""
   86|         from config_layer.production_config import get_prod_section
   87|         s = get_prod_section("convergence_controller")
   88| 
   89|         def _req(key: str):
   90|             if key not in s:
   91|                 raise KeyError(
   92|                     f"Required config key '{key}' missing from 'convergence_controller' section. "
   93|                     f"Add it to the production config (config-first doctrine: no silent defaults)."
   94|                 )
   95|             return s[key]
   96| 
   97|         return cls(
   98|             window_size=window_size,
   99|             warmup_bars=int(_req("warmup_bars")),
  100|             thresh_min=float(_req("thresh_min")),
  101|             thresh_max=float(_req("thresh_max")),
  102|             thresh_step=float(_req("thresh_step")),
  103|             accept_rate_high=float(_req("accept_rate_high")),
  104|             accept_rate_low=float(_req("accept_rate_low")),
  105|             abs_quality_floor=float(_req("abs_quality_floor")),
  106|             sig_k=float(_req("sig_k")),
  107|             sig_t=float(_req("sig_t")),
  108|             penalty_sig_k=float(_req("penalty_sig_k")),
  109|             penalty_sig_t=float(_req("penalty_sig_t")),
  110|         )

### core.convergence_controller:ConvergenceController.__init__  (src/core/convergence_controller.py:112-145)
  112|     def __init__(
  113|         self,
  114|         window_size:        int   = 500,
  115|         initial_threshold:  float = 0.50,
  116|         abs_quality_floor:  float = _ABS_QUALITY_FLOOR,
  117|         *,
  118|         # BEHAVIORAL knobs — canonical defaults (module constants) for unit-test / standalone
  119|         # construction; the live path always supplies these via from_prod_config (fail-fast).
  120|         warmup_bars:        int   = _WARMUP_BARS,
  121|         thresh_min:         float = _THRESH_MIN,
  122|         thresh_max:         float = _THRESH_MAX,
  123|         thresh_step:        float = _THRESH_STEP,
  124|         accept_rate_high:   float = _ACCEPT_RATE_HIGH,
  125|         accept_rate_low:    float = _ACCEPT_RATE_LOW,
  126|         sig_k:              float = _SIG_K,
  127|         sig_t:              float = _SIG_T,
  128|         penalty_sig_k:      float = 8.0,
  129|         penalty_sig_t:      float = 0.5,
  130|     ) -> None:
  131|         self._window_size      = window_size
  132|         self._warmup_bars      = int(warmup_bars)
  133|         self._thresh_min       = float(thresh_min)
  134|         self._thresh_max       = float(thresh_max)
  135|         self._thresh_step      = float(thresh_step)
  136|         self._accept_rate_high = float(accept_rate_high)
  137|         self._accept_rate_low  = float(accept_rate_low)
  138|         self._sig_k            = float(sig_k)
  139|         self._sig_t            = float(sig_t)
  140|         self._penalty_sig_k    = float(penalty_sig_k)
  141|         self._penalty_sig_t    = float(penalty_sig_t)
  142|         self._threshold        = _clamp(initial_threshold, self._thresh_min, self._thresh_max)
  143|         self._abs_quality_floor = _clamp(abs_quality_floor, 0.0, self._thresh_max)
  144|         # Rolling window of bool outcomes for accept_rate computation
  145|         self._outcome_window: deque[bool] = deque(maxlen=window_size)

### core.convergence_controller:ConvergenceController.apply  (src/core/convergence_controller.py:170-297)
  170|     def apply(
  171|         self,
  172|         scores: dict,
  173|         debug: bool = False,
  174|         weighted_score: Optional[float] = None,
  175|     ) -> dict:
  176|         """
  177|         Parameters
  178|         ----------
  179|         scores         : dict with keys "crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment"
  180|                          Missing keys default to 0.5 (neutral).
  181|         debug          : if True, include raw_scores breakdown in result.
  182|         weighted_score : pre-computed weighted fusion score from FusionEngine.
  183|                          When provided this is used as base_avg (layered mode),
  184|                          so the controller applies stability penalty on top of
  185|                          the already-weighted value rather than re-averaging.
  186|                          When None, falls back to flat average (legacy mode).
  187| 
  188|         Returns
  189|         -------
  190|         dict with keys:
  191|           final_score, scores (calibrated), missing_engines,
  192|           variance, entropy, threshold, accepted,
  193|           and optionally debug (dict of intermediate values).
  194|         """
  195|         # --- Extract raw scores (default 0.5 for missing engines) ---
  196|         raw = {
  197|             "crt":       float(scores.get("crt",       0.5)),
  198|             "ema_momentum_kernel":  float(scores.get("ema_momentum_kernel",  0.5)),
  199|             "feature_cluster_similarity": float(scores.get("feature_cluster_similarity", 0.5)),
  200|             "candle_commitment":        float(scores.get("candle_commitment",        0.5)),
  201|         }
  202|         missing = [k for k in ("crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment") if k not in scores]
  203| 
  204|         # Cold-start: skip transformations, honour weighted_score if supplied
  205|         if not self.is_warm:
  206|             base = float(weighted_score) if weighted_score is not None else sum(raw.values()) / 4.0
  207|             base = _clamp(base)
  208|             floor_breached_cs = base < self._abs_quality_floor
  209|             return {
  210|                 "final_score":       round(base, 4),
  211|                 "scores":            raw,
  212|                 "missing_engines":   missing,
  213|                 "variance":          0.0,
  214|                 "entropy":           0.0,
  215|                 "threshold":         self._threshold,
  216|                 "abs_quality_floor": round(self._abs_quality_floor, 4),
  217|                 "floor_breached":    floor_breached_cs,
  218|                 "accepted":          (base > self._threshold) and not floor_breached_cs,
  219|                 **({"debug": {"cold_start": True, "raw": raw, "weighted_score": weighted_score}} if debug else {}),
  220|             }
  221| 
  222|         # --- Step 1: BitNet dampening on feature_cluster_similarity only ---
  223|         zg = raw["feature_cluster_similarity"]
  224|         dampened_zg = (zg ** 4) if zg > 0.5 else zg
  225| 
  226|         working = {
  227|             "crt":       raw["crt"],
  228|             "ema_momentum_kernel":  raw["ema_momentum_kernel"],
  229|             "feature_cluster_similarity": dampened_zg,
  230|             "candle_commitment":        raw["candle_commitment"],
  231|         }
  232| 
  233|         # --- Step 2: Sigmoid calibration on all 4 scores ---
  234|         calibrated = {k: self.calibrate_score(v) for k, v in working.items()}
  235| 
  236|         cal_values = list(calibrated.values())
  237| 
  238|         # --- Step 3: Disagreement penalty ---
  239|         variance = float(np.var(cal_values))
  240|         # Penalty = sigmoid(variance) — reuse calibrate with the configured penalty knobs.
  241|         penalty  = self.calibrate_score(variance, k=self._penalty_sig_k, t=self._penalty_sig_t)
  242|         # Layered mode: use pre-weighted fusion score as base instead of re-averaging.
  243|         # Falls back to flat average of calibrated scores when no weighted_score supplied.
  244|         base_avg = (
  245|             _clamp(float(weighted_score))
  246|             if weighted_score is not None
  247|             else sum(cal_values) / 4.0
  248|         )
  249|         final    = _clamp(base_avg * (1.0 - penalty))
  250| 
  251|         # --- Step 4: Entropy ---
  252|         total    = sum(cal_values) + 1e-9
  253|         probs    = [v / total for v in cal_values]
  254|         entropy  = float(-sum(p * math.log(p + 1e-9) for p in probs))
  255| 
  256|         # --- Step 5: Adaptive threshold update ---
  257|         if len(self._outcome_window) > 0:
  258|             accept_rate = sum(self._outcome_window) / len(self._outcome_window)
  259|             if accept_rate > self._accept_rate_high:
  260|                 self._threshold = _clamp(self._threshold + self._thresh_step, self._thresh_min, self._thresh_max)
  261|             elif accept_rate < self._accept_rate_low:
  262|                 self._threshold = _clamp(self._threshold - self._thresh_step, self._thresh_min, self._thresh_max)
  263| 
  264|         # --- Step 6: Accept decision — enforce absolute quality floor ---
  265|         # The adaptive threshold can drift down to _THRESH_MIN (0.30) when the
  266|         # accept_rate is chronically low.  Without a floor, the controller forces
  267|         # trades during low-signal regimes.  The abs_quality_floor ensures that no
  268|         # matter how low the adaptive threshold falls, the final_score must still
  269|         # exceed a minimum absolute threshold before a trade is accepted.
  270|         floor_breached = final < self._abs_quality_floor
  271|         accepted = (final > self._threshold) and not floor_breached
  272| 
  273|         result: dict = {
  274|             "final_score":      round(final, 4),
  275|             "scores":           calibrated,
  276|             "missing_engines":  missing,
  277|             "variance":         round(variance, 6),
  278|             "entropy":          round(entropy, 6),
  279|             "threshold":        round(self._threshold, 4),
  280|             "abs_quality_floor": round(self._abs_quality_floor, 4),
  281|             "floor_breached":   floor_breached,
  282|             "accepted":         accepted,
  283|         }
  284| 
  285|         if debug:
  286|             result["debug"] = {
  287|                 "raw":            raw,
  288|                 "dampened_zg":    round(dampened_zg, 4),
  289|                 "calibrated":     calibrated,
  290|                 "weighted_score": weighted_score,
  291|                 "base_avg":       round(base_avg, 4),
  292|                 "penalty":        round(penalty, 4),
  293|                 "variance":       round(variance, 6),
  294|                 "entropy":        round(entropy, 6),
  295|             }
  296| 
  297|         return result

### core.convergence_controller:ConvergenceController.calibrate_score  (src/core/convergence_controller.py:160-168)
  160|     def calibrate_score(self, s: float, k: Optional[float] = None, t: Optional[float] = None) -> float:
  161|         """Sigmoid calibration: 1/(1+exp(-k*(s-t))). Output clamped to [0,1].
  162|         k/t default to the configured score-calibration knobs when omitted."""
  163|         k = self._sig_k if k is None else k
  164|         t = self._sig_t if t is None else t
  165|         try:
  166|             return _clamp(1.0 / (1.0 + math.exp(-k * (s - t))))
  167|         except OverflowError:
  168|             return 0.0 if s < t else 1.0
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): _clamp, ConvergenceController.is_warm, ConvergenceController.threshold, ConvergenceController.accept_rate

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


============================== PACKET A-0082 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0082 (tier A) - root core.decision_engine:DecisionResult.to_dict
- Intended behaviour (spec):
  [core.decision_engine] (authority: CLAUDE.md F-048 (RESOLVED 2026-07-24))
  - Semantic approval only: score, p_win, zone, weak-component checks.
  - Economic reward:risk is NOT evaluated here; it is owned solely by UltronRiskGate (decision_engine.rr_threshold is retained-but-RETIRED).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): DecisionResult.to_dict -> DecisionEngine.decide_batch [i] -> DecisionEngine.evaluate -> _require_decision_cfg -> DecisionEngine._reject -> DecisionEngine.reject [i] -> DecisionEngine.current_threshold [i]
- Called from: core.decision_engine:DecisionEngine.__init__
KNOWN (already recorded - do NOT re-report these):
- F-013: The multi-signal scan→allocate→ExecutionLoop path is BUILT but ORPHANED (live runs the single-candle spine)
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s

CODE (only these functions are under review; STUBS are context only)
### core.decision_engine:DecisionResult.to_dict  (src/core/decision_engine.py:61-68)
   61|     def to_dict(self) -> dict[str, Any]:
   62|         return {
   63|             "decision":       self.decision,
   64|             "reason":         self.reason,
   65|             "confidence":     round(float(self.confidence),     4),
   66|             "threshold_used": round(float(self.threshold_used), 4),  # FIX 5
   67|             "reject_stage":   self.reject_stage,                      # FIX 5
   68|         }

### core.decision_engine:DecisionEngine.decide_batch  (src/core/decision_engine.py:195-233)
  195|     def decide_batch(self, signals: list[dict]) -> list[dict]:
  196|         """
  197|         Decide on a batch of pre-scored signals.
  198|         Each signal dict must contain: score, p_win, feature_cluster_similarity, fusion, config.
  199|         FIX 4: if zero signals pass, promote top-N by score to ACCEPT.
  200| 
  201|         Returns list of evaluate() dicts with an added 'input_score' key.
  202|         """
  203|         if not signals:
  204|             return []
  205| 
  206|         results = []
  207|         for s in signals:
  208|             r = self.evaluate(
  209|                 score     = s.get("score", 0.0),
  210|                 p_win     = s.get("p_win", 0.0),
  211|                 feature_cluster_similarity = s.get("feature_cluster_similarity", {}),
  212|                 fusion    = s.get("fusion", {}),
  213|                 config    = s.get("config", self.config),
  214|             )
  215|             r["input_score"] = s.get("score", 0.0)
  216|             results.append(r)
  217| 
  218|         # FIX 4 — minimum acceptance fallback
  219|         accepted = sum(1 for r in results if r["decision"] == "execute")
  220|         if accepted == 0:
  221|             top_n = sorted(range(len(results)), key=lambda i: results[i]["input_score"], reverse=True)
  222|             for i in top_n[: self._fallback_n]:
  223|                 results[i]["decision"]     = "execute"
  224|                 results[i]["reason"]       = "fallback_top_n"
  225|                 results[i]["reject_stage"] = "fallback_top_n"
  226|             log.warning(
  227|                 "FIX4 fallback: 0 signals accepted — promoted top-%d by score.",
  228|                 min(self._fallback_n, len(results)),
  229|             )
  230| 
  231|         accepted_final = sum(1 for r in results if r["decision"] == "execute")
  232|         log.info("decide_batch | n=%d accepted=%d", len(results), accepted_final)
  233|         return results

### core.decision_engine:DecisionEngine.evaluate  (src/core/decision_engine.py:138-191)
  138|     def evaluate(
  139|         self,
  140|         score: float,
  141|         p_win: float,
  142|         feature_cluster_similarity: dict,
  143|         fusion: dict,
  144|         config: Any,
  145|     ) -> dict:
  146|         weak_component_threshold = _require_decision_cfg(config, "weak_component_threshold")
  147|         p_win_threshold          = _require_decision_cfg(config, "p_win_threshold")
  148| 
  149|         # Use the normalised score from fusion if present (FIX 2 output)
  150|         effective_score = float(fusion.get("normalized_score", score))
  151| 
  152|         # FIX 1 — compute dynamic threshold; update AFTER decision so signal
  153|         # is decided against historical distribution, not itself
  154|         threshold = self._dynamic_threshold.compute()
  155| 
  156|         # FIX 3 — bypass feature_cluster_similarity_invalid rejection when engine is dead
  157|         feature_cluster_similarity_dead = bool(fusion.get("feature_cluster_similarity_dead", False))
  158|         if not feature_cluster_similarity_dead and not bool(feature_cluster_similarity.get("valid", False)):
  159|             result = self._reject("feature_cluster_similarity_invalid", threshold)
  160|             self._dynamic_threshold.update(effective_score)
  161|             return result
  162| 
  163|         if effective_score < threshold:
  164|             result = self._reject("low_score", threshold)
  165|             self._dynamic_threshold.update(effective_score)
  166|             return result
  167| 
  168|         if float(p_win) < float(p_win_threshold):
  169|             result = self._reject("low_probability", threshold)
  170|             self._dynamic_threshold.update(effective_score)
  171|             return result
  172| 
  173|         # NO economic RR gate here (F-048 resolved 2026-07-24). Reward:risk — polarity (contract
  174|         # A, fused elsewhere) and true SL/TP RR (contract D) — is NOT a DecisionEngine concern.
  175|         # Economic RR is enforced downstream by UltronRiskGate.evaluate (cost-taxed min_rr_ratio),
  176|         # after ExecutionPlanner has built SL/TP. DecisionEngine stays purely semantic.
  177| 
  178|         if float(fusion.get("weak_component", 0.0)) > float(weak_component_threshold):
  179|             result = self._reject("weak_setup", threshold)
  180|             self._dynamic_threshold.update(effective_score)
  181|             return result
  182| 
  183|         self._dynamic_threshold.update(effective_score)
  184|         log.debug("execute | score=%.4f threshold=%.4f", effective_score, threshold)
  185|         return DecisionResult(
  186|             decision       = "execute",
  187|             reason         = "all_conditions_met",
  188|             confidence     = max(0.0, min(1.0, float(p_win))),
  189|             threshold_used = threshold,
  190|             reject_stage   = "passed",
  191|         ).to_dict()

### core.decision_engine:_require_decision_cfg  (src/core/decision_engine.py:71-86)
   71| def _require_decision_cfg(config: Any, key: str) -> float:
   72|     """Strict config accessor — raises if key missing."""
   73|     if isinstance(config, dict):
   74|         if key not in config:
   75|             raise KeyError(
   76|                 f"Required config key '{key}' missing from decision_engine config. "
   77|                 f"Add it to configs/production/v1_multi_2026_03.json."
   78|             )
   79|         return float(config[key])
   80|     val = getattr(config, key, _MISSING := object())
   81|     if val is _MISSING:
   82|         raise KeyError(
   83|             f"Required config attribute '{key}' missing from DecisionEngine config. "
   84|             f"Add it to configs/production/v1_multi_2026_03.json."
   85|         )
   86|     return float(val)

### core.decision_engine:DecisionEngine._reject  (src/core/decision_engine.py:237-245)
  237|     def _reject(self, reason: str, threshold: float) -> dict:
  238|         log.debug("reject | reason=%s threshold=%.4f", reason, threshold)
  239|         return DecisionResult(
  240|             decision       = "reject",
  241|             reason         = reason,
  242|             confidence     = 0.0,
  243|             threshold_used = threshold,
  244|             reject_stage   = reason,
  245|         ).to_dict()

### core.decision_engine:DecisionEngine.reject  (src/core/decision_engine.py:248-254)
  248|     def reject(reason: str) -> dict:
  249|         """Legacy static helper — preserved for backward compatibility."""
  250|         return DecisionResult(
  251|             decision   = "reject",
  252|             reason     = reason,
  253|             confidence = 0.0,
  254|         ).to_dict()
TRIVIAL (omitted, <= 4 lines): DecisionEngine.current_threshold

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28]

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


============================== PACKET A-0083 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0083 (tier A) - root core.dynamic_threshold:DynamicThreshold.update
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): DynamicThreshold.update -> DynamicThreshold.compute [i] -> DynamicThreshold.n_samples [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.dynamic_threshold:DynamicThreshold.compute  (src/core/dynamic_threshold.py:56-68)
   56|     def compute(self) -> float:
   57|         """
   58|         Return the current adaptive threshold.
   59| 
   60|         Returns the midpoint of [t_min, t_max] when the window is empty (no history).
   61|         """
   62|         if not self._scores:
   63|             return (self._t_min + self._t_max) / 2.0
   64|         sorted_scores = sorted(self._scores)
   65|         n   = len(sorted_scores)
   66|         idx = min(int(n * self._percentile / 100), n - 1)
   67|         raw = sorted_scores[idx]
   68|         return max(self._t_min, min(self._t_max, raw))
TRIVIAL (omitted, <= 4 lines): DynamicThreshold.update, DynamicThreshold.n_samples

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

