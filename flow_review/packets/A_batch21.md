
============================== PACKET A-0128 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0128 (tier A) - root engines.scoring_engine:ScoringEngine.score
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ScoringEngine.score -> ScoringEngine._maybe_report -> InsightReporter.trade_decision [i] -> ScoringEngine._should_trigger_llm
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### engines.scoring_engine:ScoringEngine.score  (src/engines/scoring_engine.py:164-230)
  164|     def score(self, features: dict, ema_momentum_kernel_score: float, sub_scores: Optional[Dict] = None) -> Dict:
  165|         """
  166|         Score a trade setup by mode.
  167|         """
  168|         if self.mode == "deterministic":
  169|             result = {
  170|                 "final_score": ema_momentum_kernel_score,
  171|                 "ema_momentum_kernel": ema_momentum_kernel_score,
  172|                 "neural": None,
  173|                 "llm": None,
  174|                 "decision": "EXECUTE" if ema_momentum_kernel_score >= self.threshold else "BLOCK",
  175|                 "reason": "deterministic_rule",
  176|                 "override": False,
  177|             }
  178|             self._maybe_report(result, sub_scores)
  179|             return result
  180| 
  181|         neural = 0.0
  182|         llm = 0.0
  183|         override = False
  184|         decision = "EXECUTE"
  185|         reason = "normal"
  186| 
  187|         if self.neural_fn:
  188|             try:
  189|                 neural = float(self.neural_fn(features))
  190|             except Exception:
  191|                 neural = 0.0
  192| 
  193|         if self.llm_enabled and self._should_trigger_llm(ema_momentum_kernel_score, neural):
  194|             try:
  195|                 llm = float(llm_score_safe(features))
  196|             except Exception:
  197|                 llm = 1.0
  198| 
  199|         final_score = 0.6 * ema_momentum_kernel_score + 0.3 * neural + 0.1 * llm
  200| 
  201|         if llm < 0.2:
  202|             decision = "BLOCK"
  203|             reason = "LLM_low_confidence"
  204|             override = True
  205|         elif neural > 0.8 and ema_momentum_kernel_score < self.threshold:
  206|             decision = "EXECUTE"
  207|             reason = "neural_override_rescue"
  208|             override = True
  209|         elif neural < 0.3 and ema_momentum_kernel_score < self.threshold:
  210|             decision = "BLOCK"
  211|             reason = "weak_confluence"
  212|             override = True
  213|         elif final_score < self.threshold:
  214|             decision = "BLOCK"
  215|             reason = "final_score_below_threshold"
  216|         elif final_score < self.threshold + 0.05:
  217|             decision = "WARN"
  218|             reason = "borderline_trade"
  219| 
  220|         result = {
  221|             "final_score": round(final_score, 4),
  222|             "ema_momentum_kernel": round(ema_momentum_kernel_score, 4),
  223|             "neural": round(neural, 4),
  224|             "llm": round(llm, 4),
  225|             "decision": decision,
  226|             "reason": reason,
  227|             "override": override,
  228|         }
  229|         self._maybe_report(result, sub_scores)
  230|         return result

### engines.scoring_engine:ScoringEngine._maybe_report  (src/engines/scoring_engine.py:232-238)
  232|     def _maybe_report(self, result: Dict, sub_scores: Optional[Dict]) -> None:
  233|         if self._reporter is None:
  234|             return
  235|         try:
  236|             self._reporter.trade_decision(result, sub_scores or {})
  237|         except Exception as e:
  238|             log.debug(f"ScoringEngine._maybe_report: reporter error (non-fatal): {e}")

### config_layer.insight_reporter:InsightReporter.trade_decision  (src/config_layer/insight_reporter.py:114-148)
  114|     def trade_decision(
  115|         self,
  116|         score_result: Dict[str, Any],
  117|         sub_scores: Optional[Dict[str, float]] = None,
  118|     ) -> str:
  119|         """
  120|         Narrate a single trade decision.
  121| 
  122|         Parameters
  123|         ----------
  124|         score_result : output from ScoringEngine.score() or RRFusionLayer.score()
  125|                        Expected keys: ema_momentum_kernel, decision, reason,
  126|                        plus optional: expected_rr, probability_of_win, final_score
  127|         sub_scores   : optional dict with keys sweep, breakout, retest, time
  128|                        (from engines.scoring_engine.compute_scores())
  129| 
  130|         Returns
  131|         -------
  132|         str — narrative string (logged + stored)
  133|         """
  134|         sub = sub_scores or {}
  135|         context = {
  136|             "ema_momentum_kernel_score":  _safe_fmt(score_result.get("ema_momentum_kernel", score_result.get("final_score", 0.0))),
  137|             "ml_expected_rr":  _safe_fmt(score_result.get("expected_rr")),
  138|             "ml_win_prob":     _safe_fmt(score_result.get("probability_of_win")),
  139|             "sweep":           _safe_fmt(sub.get("sweep", "N/A")),
  140|             "breakout":        _safe_fmt(sub.get("breakout", "N/A")),
  141|             "retest":          _safe_fmt(sub.get("retest", "N/A")),
  142|             "time":            _safe_fmt(sub.get("time", "N/A")),
  143|             "decision":        score_result.get("decision", "N/A"),
  144|             "reason":          score_result.get("reason", "N/A"),
  145|         }
  146|         narrative = self._generate("trade_decision", context)
  147|         self._record("TRADE", narrative)
  148|         return narrative

### engines.scoring_engine:ScoringEngine._should_trigger_llm  (src/engines/scoring_engine.py:119-125)
  119|     def _should_trigger_llm(self, gaussian: float, neural: float) -> bool:
  120|         """
  121|         Trigger LLM when score is near threshold or models disagree.
  122|         """
  123|         near_threshold = abs(gaussian - self.threshold) <= self.llm_trigger_margin
  124|         disagreement = abs(gaussian - neural) > 0.25
  125|         return near_threshold or disagreement
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.llm_scorer:llm_score_safe  src/config_layer/llm_scorer.py:282  `def llm_score_safe(metrics: dict) -> float:`  - Circuit-breaker wrapper: returns 0.5 (neutral abstention) after _FAIL_COUNT_DISABLE failures.
- config_layer.insight_reporter:_safe_fmt  src/config_layer/insight_reporter.py:58  `def _safe_fmt(value: Any, fmt: str = "") -> Any:`  - Return formatted value or 'N/A' if None.
- config_layer.insight_reporter:InsightReporter._generate  src/config_layer/insight_reporter.py:347  `def _generate(self, report_type: str, context: dict) -> str:`  - Call LLM or fallback, return narrative string.
- config_layer.insight_reporter:InsightReporter._record  src/config_layer/insight_reporter.py:355  `def _record(self, tag: str, narrative: str) -> None:`  - Log and accumulate a report entry.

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


============================== PACKET A-0129 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0129 (tier A) - root engines.tradenet_meta_engine:TradeNetMetaEngine.__init__
- Intended behaviour (spec):
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeNetMetaEngine.__init__ -> TradeNetMetaEngine._load -> get_active_tradenet
- Called from: cognitive.cognitive_bus:CognitiveBus._ensure_engines, engines.tradenet_meta_engine:TradeNetMetaEngine.compute, scripts.analysis.implementation_model_validation_xauusd:validate_tradenet, training.trainer:save_model
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### engines.tradenet_meta_engine:TradeNetMetaEngine.__init__  (src/engines/tradenet_meta_engine.py:61-70)
   61|     def __init__(self, config: dict, preload: bool = False):
   62|         self.config = config
   63|         self._model = None
   64|         self._scaler: Optional[dict] = None
   65|         self._n_features: Optional[int] = None
   66|         self._version: Optional[str] = None
   67|         self._load_failed: bool = False
   68| 
   69|         if preload:
   70|             self._load()

### engines.tradenet_meta_engine:TradeNetMetaEngine._load  (src/engines/tradenet_meta_engine.py:222-264)
  222|     def _load(self) -> None:
  223|         """
  224|         Lazy-load TradeNet model + scaler from active registry entry.
  225|         Sets _load_failed=True on any exception (fail-open).
  226|         """
  227|         if not _TORCH_AVAILABLE:
  228|             logger.warning(
  229|                 "TradeNetMeta: PyTorch unavailable — base p_win will be 0.5."
  230|             )
  231|             self._load_failed = True
  232|             return
  233|         try:
  234|             from core.model_registry import get_active_tradenet          # noqa: PLC0415
  235|             from training.trainer import load_model, load_tradenet_scaler  # noqa: PLC0415
  236| 
  237|             version = get_active_tradenet()
  238|             if version is None:
  239|                 logger.warning("TradeNetMeta: no active TradeNet in registry.")
  240|                 self._load_failed = True
  241|                 return
  242| 
  243|             model, n_features = load_model(version)
  244|             scaler_data = load_tradenet_scaler(version)
  245| 
  246|             self._model     = model
  247|             self._scaler    = scaler_data
  248|             self._n_features = n_features
  249|             self._version   = version
  250|             self._load_failed = False
  251| 
  252|             logger.info(
  253|                 "TradeNetMeta: loaded version=%s n_features=%d",
  254|                 version, n_features,
  255|             )
  256| 
  257|         except Exception as exc:
  258|             logger.warning(
  259|                 "TradeNetMeta: load failed (fail-open) — %s. "
  260|                 "base p_win will be 0.5.", exc,
  261|             )
  262|             self._model = None
  263|             self._scaler = None
  264|             self._load_failed = True
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:load_model  src/training/trainer.py:860  `def load_model(name: str):`
- training.trainer:load_tradenet_scaler  src/training/trainer.py:869  `def load_tradenet_scaler(name: str) -> Optional[StandardScaler]:`  - Load the StandardScaler saved alongside a TradeNet model.
TRIVIAL (omitted, <= 4 lines): get_active_tradenet

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.get_active[4], ?.get_active_version[2]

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


============================== PACKET A-0130 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0130 (tier A) - root engines.tradenet_meta_engine:TradeNetMetaEngine.compute
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeNetMetaEngine.compute -> TradeNetMetaEngine._fallback_output -> TradeNetMetaEngine._inference_base -> extract_feature_vector
- Called from: bitnet.zone_cosine_searcher:BitNetSearchEngine.search, features.dataset_builder:build_dataset_entry, features.dataset_builder:compute_feature_hash, features.dataset_builder:extract_bitnet_features, features.feature_builder:feature_dict_to_vector

CODE (only these functions are under review; STUBS are context only)
### engines.tradenet_meta_engine:TradeNetMetaEngine.compute  (src/engines/tradenet_meta_engine.py:74-218)
   74|     def compute(
   75|         self,
   76|         features: dict,
   77|         gaussian_result: dict,
   78|         rr_result: dict,
   79|         zone_result: dict,
   80|         replay_result: Optional[dict] = None,
   81|         market_state_result: Optional[object] = None,  # MarketStateOutput
   82|     ) -> dict:
   83|         """
   84|         Compute capital quality score.
   85| 
   86|         Parameters
   87|         ----------
   88|         features            : canonical feature dict
   89|         gaussian_result     : output from GaussianEngine.compute()
   90|         rr_result           : output from CandleCommitment.compute()
   91|         zone_result         : output from ZoneGateEngine.compute()
   92|         replay_result       : output from ReplayMemoryEngine.query() (optional)
   93|         market_state_result : MarketStateOutput dataclass (optional)
   94| 
   95|         Returns
   96|         -------
   97|         dict with keys:
   98|             capital_quality_score  : float [0, 1]
   99|             expected_trade_quality : "PREMIUM" | "STANDARD" | "MARGINAL" | "POOR"
  100|             allocation_confidence  : float [0, 1]
  101|             risk_authority         : "FULL" | "HALF" | "QUARTER" | "NONE"
  102|             meta                   : dict (breakdown for telemetry)
  103|         """
  104|         t0 = time.monotonic()
  105|         _fallback = self._fallback_output()
  106| 
  107|         try:
  108|             # Lazy model load
  109|             if not self._load_failed and self._model is None:
  110|                 self._load()
  111| 
  112|             # Base score from canonical features via existing TradeNet
  113|             base_p_win = self._inference_base(features)
  114| 
  115|             # Timeout check after model inference
  116|             elapsed_ms = (time.monotonic() - t0) * 1000.0
  117|             if elapsed_ms > _TIMEOUT_MS:
  118|                 logger.warning(
  119|                     "TradeNetMeta: timeout (%.1fms > %dms) — returning fallback.",
  120|                     elapsed_ms, _TIMEOUT_MS,
  121|                 )
  122|                 return _fallback
  123| 
  124|             # ── Meta-context extraction ───────────────────────────────────────
  125|             # EPIC-84 KEPT (this whole block): this class's own module
  126|             # docstring documents "Fail-safe contract: any exception returns
  127|             # neutral fallback" — a sibling engine's result missing a "score"
  128|             # key degrading to the neutral prior 0.5 (or 0.3/0.0 for the
  129|             # market-state/liquidity fields) is that same documented
  130|             # graceful-degradation contract, not a config-authoring gap.
  131|             g_score    = float(gaussian_result.get("score",  0.5))
  132|             rr_score   = float(rr_result.get("score",        0.5))
  133|             zone_score = float(zone_result.get("score",      0.5))
  134| 
  135|             replay_r    = replay_result or {}
  136|             hist_wr     = float(replay_r.get("historical_winrate",   0.5))
  137|             hist_rr     = float(replay_r.get("historical_rr",        0.0))
  138|             cluster_stb = float(replay_r.get("cluster_stability",    0.5))
  139|             replay_dens = float(replay_r.get("replay_density",       0.0))
  140| 
  141|             ms = market_state_result
  142|             trap_prob   = float(getattr(ms, "trap_probability",  0.3) if ms else 0.3)
  143|             state_pers  = float(getattr(ms, "state_persistence", 0.5) if ms else 0.5)
  144| 
  145|             liq_pressure = float(features.get("liquidity_pressure_score", 0.3))
  146| 
  147|             # ── Capital Quality composite ─────────────────────────────────────
  148|             # Weights sum to ~1.0 (net of penalty terms)
  149|             # Base TradeNet p_win     : 0.30
  150|             # Gaussian anchor         : 0.20
  151|             # RR engine               : 0.15
  152|             # Zone engine             : 0.10
  153|             # Historical win rate     : 0.15
  154|             # Cluster stability bonus : 0.05
  155|             # State persistence bonus : 0.05
  156|             # Trap penalty            : -0.05
  157|             # Liq-compression penalty : -0.05 × (1 − stability)
  158|             cq = (
  159|                 0.30 * base_p_win
  160|                 + 0.20 * g_score
  161|                 + 0.15 * rr_score
  162|                 + 0.10 * zone_score
  163|                 + 0.15 * hist_wr
  164|                 + 0.05 * cluster_stb
  165|                 + 0.05 * state_pers
  166|                 - 0.05 * trap_prob
  167|                 - 0.05 * liq_pressure * (1.0 - cluster_stb)
  168|             )
  169|             cq = max(0.0, min(1.0, cq))
  170| 
  171|             # Allocation confidence: how reliable is this quality score?
  172|             alloc_conf = (
  173|                 cluster_stb * 0.50
  174|                 + replay_dens * 0.30
  175|                 + state_pers  * 0.20
  176|             )
  177|             alloc_conf = max(0.0, min(1.0, alloc_conf))
  178| 
  179|             # ── Quality tier ──────────────────────────────────────────────────
  180|             if cq >= 0.75:
  181|                 quality   = "PREMIUM"
  182|                 risk_auth = "FULL"
  183|             elif cq >= 0.60:
  184|                 quality   = "STANDARD"
  185|                 risk_auth = "HALF"
  186|             elif cq >= 0.45:
  187|                 quality   = "MARGINAL"
  188|                 risk_auth = "QUARTER"
  189|             else:
  190|                 quality   = "POOR"
  191|                 risk_auth = "NONE"
  192| 
  193|             latency_ms = (time.monotonic() - t0) * 1000.0
  194| 
  195|             return {
  196|                 "capital_quality_score":  round(cq, 4),
  197|                 "expected_trade_quality": quality,
  198|                 "allocation_confidence":  round(alloc_conf, 4),
  199|                 "risk_authority":         risk_auth,
  200|                 "meta": {
  201|                     "base_p_win":        round(base_p_win, 4),
  202|                     "g_score":           round(g_score, 4),
  203|                     "rr_score":          round(rr_score, 4),
  204|                     "zone_score":        round(zone_score, 4),
  205|                     "hist_winrate":      round(hist_wr, 4),
  206|                     "cluster_stability": round(cluster_stb, 4),
  207|                     "trap_probability":  round(trap_prob, 4),
  208|                     "state_persistence": round(state_pers, 4),
  209|                     "latency_ms":        round(latency_ms, 2),
  210|                     "model_version":     self._version,
  211|                 },
  212|             }
  213| 
  214|         except Exception as exc:
  215|             logger.warning(
  216|                 "TradeNetMeta.compute() failed (fail-open): %s", exc
  217|             )
  218|             return _fallback

### engines.tradenet_meta_engine:TradeNetMetaEngine._fallback_output  (src/engines/tradenet_meta_engine.py:314-321)
  314|     def _fallback_output(self) -> dict:
  315|         return {
  316|             "capital_quality_score":  0.5,
  317|             "expected_trade_quality": "MARGINAL",
  318|             "allocation_confidence":  0.0,
  319|             "risk_authority":         "QUARTER",
  320|             "meta": {"reason": "tradenet_meta_fallback"},
  321|         }

### engines.tradenet_meta_engine:TradeNetMetaEngine._inference_base  (src/engines/tradenet_meta_engine.py:266-312)
  266|     def _inference_base(self, features: dict) -> float:
  267|         """
  268|         Run TradeNet forward pass. Returns p_win ∈ [0, 1]. Falls back to 0.5.
  269| 
  270|         Schema migration safety: input vector is truncated to model's n_features
  271|         when the pipeline runs schema v3.0 (38-dim) but the model was trained on
  272|         schema v2.0 (35-dim).
  273|         """
  274|         if self._model is None or self._scaler is None:
  275|             return 0.5
  276|         try:
  277|             from features.dataset_builder import extract_feature_vector  # noqa: PLC0415
  278| 
  279|             vec = extract_feature_vector(features)
  280| 
  281|             # Truncate to model's expected dimension (schema migration safety)
  282|             n = self._n_features or len(vec)
  283|             if len(vec) > n:
  284|                 vec = vec[:n]
  285|             if len(vec) != n:
  286|                 logger.debug(
  287|                     "TradeNetMeta._inference_base: vector length %d != model n_features %d, "
  288|                     "returning 0.5.", len(vec), n,
  289|                 )
  290|                 return 0.5
  291| 
  292|             # Standardise
  293|             # EPIC-84 KEPT: identity-transform defaults (no centering/scaling)
  294|             # for a scaler dict missing mu/sigma — same fail-safe contract as
  295|             # the rest of this class (module docstring), mathematically inert.
  296|             mu    = self._scaler.get("mu",    [0.0] * n)
  297|             sigma = self._scaler.get("sigma", [1.0] * n)
  298|             scaled = [
  299|                 (vec[i] - float(mu[i])) / max(float(sigma[i]), 1e-9)
  300|                 for i in range(n)
  301|             ]
  302| 
  303|             import torch  # noqa: PLC0415
  304|             with torch.no_grad():
  305|                 x = torch.tensor(scaled, dtype=torch.float32).unsqueeze(0)
  306|                 p_win = float(self._model(x).squeeze().item())
  307| 
  308|             return max(0.0, min(1.0, p_win))
  309| 
  310|         except Exception as exc:
  311|             logger.debug("TradeNetMeta._inference_base failed: %s", exc)
  312|             return 0.5

### features.dataset_builder:extract_feature_vector  (src/features/dataset_builder.py:38-98)
   38| def extract_feature_vector(features: dict) -> list:
   39|     """
   40|     Extract and order features into a canonical float vector for BitNet input.
   41| 
   42|     This is the SINGLE canonical implementation used across dataset_builder,
   43|     feature_cluster_similarity, feature_cluster_similarity, train_pipeline, and bitnet/zone_cosine_searcher.
   44| 
   45|     Rules:
   46|     - ALL keys from features.feature_schema must be present — no silent defaults.
   47|     - session must be a key in SESSION_MAP — raises ValueError otherwise.
   48|     - trend_bias must be a key in TREND_MAP — raises ValueError otherwise.
   49|     - candle must contain all of: open, high, low, close.
   50|     - rejection_wick, volatility_flag, is_inside_bar must be bool — converted to 1.0/0.0.
   51|     - Final vector length is asserted to equal CANONICAL_FEATURE_DIM.
   52| 
   53|     Args:
   54|         features: Raw feature dict matching FEATURE_SCHEMA.
   55| 
   56|     Returns:
   57|         List of floats of length CANONICAL_FEATURE_DIM.
   58| 
   59|     Raises:
   60|         ValueError: If any required key is missing or has an unmapped string value.
   61|         TypeError: If any value has the wrong type.
   62|         AssertionError: If the produced vector does not match CANONICAL_FEATURE_DIM.
   63|     """
   64|     # Step 1: Full schema validation (type-checked, no defaults).
   65|     #validate_features(features)
   66| 
   67|     # Step 2: Validate and expand candle dict.
   68|     candle = {
   69|         "open": features["open"],
   70|         "high": features["high"],
   71|         "low": features["low"],
   72|         "close": features["close"],
   73|     }
   74|     missing_candle = [k for k in CANDLE_KEYS if k not in candle]
   75|     if missing_candle:
   76|         raise ValueError(f"Missing candle sub-keys: {missing_candle}")
   77| 
   78|     # Step 3: Encode session — STRICT, no fallback.
   79|     session_val = float(features["session"])
   80|     trend_val = float(features["trend_bias"])
   81| 
   82|     # Step 5: Validate bool types explicitly before conversion.
   83|     missing = [k for k in CANONICAL_FEATURE_ORDER if k not in features]
   84|     if missing:
   85|         raise ValueError(f"Missing canonical features: {missing}")
   86| 
   87|     # Step 6: Build vector in CANONICAL_FEATURE_ORDER.
   88|    
   89| 
   90|     vector = [float(features[k]) for k in CANONICAL_FEATURE_ORDER]
   91|     # Step 7: Dimension assertion — hard fail on schema drift.
   92|     assert len(vector) == CANONICAL_FEATURE_DIM, (
   93|         f"extract_feature_vector produced {len(vector)} values "
   94|         f"but CANONICAL_FEATURE_DIM is {CANONICAL_FEATURE_DIM}. "
   95|         "This indicates a bug in the extraction logic."
   96|     )
   97| 
   98|     return vector
STUBS (callees outside this flow - signature + first docstring line only)
- engines.tradenet_meta_engine:TradeNetMetaEngine._load  src/engines/tradenet_meta_engine.py:222  `def _load(self) -> None:`  - Lazy-load TradeNet model + scaler from active registry entry.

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


============================== PACKET A-0131 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0131 (tier A) - root engines.trap_validator_engine:TrapValidatorEngine.compute
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
  [engines] (authority: CLAUDE.md 1; F-036, F-060, F-041)
  - Each engine returns a score in its declared range plus component reasons; score weights come from config.
  - ZoneGate is a geometric HARD gate through models/zone_registry.json when zone_mode=hard.
  - Gaussian score must depend on its inputs (a constant channel is a defect class, F-060).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TrapValidatorEngine.compute -> decode_session_ordinal -> canonical_session_name
- Called from: features.session_classifier:encode_session_ordinal, features.session_classifier:resolve_feature_windows

CODE (only these functions are under review; STUBS are context only)
### engines.trap_validator_engine:TrapValidatorEngine.compute  (src/engines/trap_validator_engine.py:55-108)
   55|     def compute(self, input_data: dict) -> dict:
   56|         # --- Gate 0: Data integrity sentinel ---
   57|         if input_data.get("_data_integrity") != "real":
   58|             return {"score": 0.0, "reason": "data_integrity_failed"}
   59| 
   60|         # --- Gate 1: Required field presence (canonical) ---
   61|         missing = [f for f in CANONICAL_REQUIRED if f not in input_data]
   62|         if missing:
   63|             logger.warning(f"TrapValidator: missing fields {missing}")
   64|             return {"score": 0.0, "reason": f"missing_fields:{missing}"}
   65| 
   66|         atr = input_data["atr"]
   67|         session = input_data["session"]
   68| 
   69|         # --- Gate 2: ATR must be positive and meet minimum ---
   70|         if atr <= 0:
   71|             return {"score": 0.0, "reason": f"non_positive_atr:{atr}"}
   72| 
   73|         if atr < self.min_atr:
   74|             return {"score": 0.0, "reason": f"low_atr:{atr}"}
   75| 
   76|         # --- Gate 3: Session whitelist (accept both int and string) ---
   77|         # Routed through features.session_classifier — the single owner of session semantics.
   78|         #
   79|         # v4.0 FIX (2026-07-22). This gate carried its own private map:
   80|         #     {0: "asia", 1: "london", 2: "new_york", "newyork": "new_york", ...}
   81|         # which knew only the three v3.0 ordinals. When FM-052 gained OVERLAP(3) and CLOSED(4),
   82|         # `session_map.get(3, 3)` fell through to the raw `3`, which is not in `allowed_sessions`,
   83|         # so every OVERLAP bar was rejected as `invalid_session:3.0` — even though "overlap" IS an
   84|         # allowed session. That silently cost 6 of 13 BNBUSDT setups before a ledger diff caught it.
   85|         #
   86|         # Comparing CANONICAL NAMES on both sides also removes the spelling trap this map encoded:
   87|         # the config says "new_york", the enum says NEWYORK, and older records say "newyork".
   88|         # Normalising both sides means a spelling can never again decide a trade.
   89|         from features.session_classifier import canonical_session_name, decode_session_ordinal
   90| 
   91|         if isinstance(session, (int, float)) and not isinstance(session, bool):
   92|             try:
   93|                 session_key = decode_session_ordinal(session)
   94|             except ValueError:
   95|                 # Out-of-domain ordinal (a v3 record replayed under v4, or a future value).
   96|                 # Reject loudly rather than guess, and say WHY — this is a schema problem, not a
   97|                 # session-policy block, and the two must not look alike in the rejection stream.
   98|                 return {"score": 0.0, "reason": f"unknown_session_ordinal:{session}"}
   99|         else:
  100|             session_key = canonical_session_name(session)
  101| 
  102|         allowed = {canonical_session_name(s) for s in self.allowed_sessions}
  103|         allowed.discard(None)
  104| 
  105|         if session_key is None or session_key not in allowed:
  106|             return {"score": 0.0, "reason": f"invalid_session:{session}"}
  107| 
  108|         return {"score": 1.0, "reason": "pass"}

### features.session_classifier:decode_session_ordinal  (src/features/session_classifier.py:124-135)
  124| def decode_session_ordinal(value) -> str:
  125|     """Ordinal -> canonical name. Raises on an out-of-domain value (fail loud, never guess)."""
  126|     try:
  127|         iv = int(value)
  128|     except (TypeError, ValueError) as exc:
  129|         raise ValueError(f"session ordinal must be an int, got {value!r}") from exc
  130|     if iv not in SESSION_ORDINAL_TO_NAME:
  131|         raise ValueError(
  132|             f"session ordinal {iv} is outside the FM-052 domain {sorted(SESSION_ORDINAL_TO_NAME)}. "
  133|             f"A record carrying this value predates schema v4.0 or came from a diverged encoder."
  134|         )
  135|     return SESSION_ORDINAL_TO_NAME[iv]

### features.session_classifier:canonical_session_name  (src/features/session_classifier.py:100-106)
  100| def canonical_session_name(raw) -> Optional[str]:
  101|     """Normalize any spelling to a canonical name, or None if unrecognised."""
  102|     if raw is None:
  103|         return None
  104|     s = str(raw).strip().upper().replace("-", "_").replace(" ", "_")
  105|     s = _NAME_ALIASES.get(s, s)
  106|     return s if s in SESSION_NAME_TO_ORDINAL else None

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


============================== PACKET A-0132 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0132 (tier A) - root execution.alert_manager:AlertManager.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AlertManager.__init__ -> AlertManager.send [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### execution.alert_manager:AlertManager.__init__  (src/execution/alert_manager.py:49-55)
   49|     def __init__(
   50|         self,
   51|         print_to_stdout: bool = False,
   52|         external_hook: Optional[Callable] = None,
   53|     ):
   54|         self.print_to_stdout = print_to_stdout
   55|         self.external_hook = external_hook

### execution.alert_manager:AlertManager.send  (src/execution/alert_manager.py:57-98)
   57|     def send(self, signal: dict) -> dict:
   58|         """
   59|         Send a trade signal alert through all configured channels.
   60| 
   61|         Args:
   62|             signal: dict with required keys 'symbol', 'action', 'confidence', 'rr',
   63|                 'risk' (EPIC-84: no field is defaulted — an incomplete signal is
   64|                 REJECTED, never alerted on with a placeholder value)
   65| 
   66|         Returns:
   67|             dict with keys: sent (bool), message (str), symbol (str)[, reason (str)
   68|             when rejected]
   69|         """
   70|         absent = missing_keys(signal, _REQUIRED_SIGNAL_KEYS)
   71|         if absent:
   72|             reason = missing_reason("signal", absent)
   73|             log.warning("AlertManager: signal REJECTED — %s", reason)
   74|             return {"sent": False, "message": "", "symbol": signal.get("symbol", ""), "reason": reason}
   75| 
   76|         symbol     = signal["symbol"]
   77|         action     = signal["action"]
   78|         confidence = signal["confidence"]
   79|         rr         = signal["rr"]
   80|         risk       = signal["risk"]
   81| 
   82|         message = (
   83|             f"TRADE SIGNAL | {symbol} | {action} | "
   84|             f"conf={confidence:.2f} rr={rr:.2f} risk={risk:.4f}"
   85|         )
   86| 
   87|         log.info("AlertManager: %s", message)
   88| 
   89|         if self.print_to_stdout:
   90|             print(message)
   91| 
   92|         if self.external_hook is not None:
   93|             try:
   94|                 self.external_hook(signal, message)
   95|             except Exception as exc:
   96|                 log.warning("AlertManager: external_hook failed: %s", exc)
   97| 
   98|         return {"sent": True, "message": message, "symbol": symbol}
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:missing_reason  src/config_layer/strict_config.py:155  `def missing_reason(section_name: str, missing: Iterable[str]) -> str:`  - Reject reason for a trade whose payload lacks required values.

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


============================== PACKET A-0133 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0133 (tier A) - root execution.execution_intent_v1_0:ExecutionIntentV1.__post_init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExecutionIntentV1.__post_init__ -> _utc_now_iso -> ExecutionIntentV1.propose [i] -> ExecutionIntentV1.to [i] -> can_transition -> ExecutionIntentV1.is_terminal [i] -> ExecutionIntentV1.to_dict [i] -> ExecutionIntentV1.from_dict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### execution.execution_intent_v1_0:ExecutionIntentV1.__post_init__  (src/execution/execution_intent_v1_0.py:62-72)
   62|     def __post_init__(self) -> None:
   63|         if not self.trade_id:
   64|             raise ValueError("ExecutionIntentV1.trade_id must be non-empty")
   65|         if self.state is IntentState.TERMINATED and self.reason is None:
   66|             raise ValueError("TERMINATED intent requires a TerminationReason")
   67|         if self.state is not IntentState.TERMINATED and self.reason is not None:
   68|             raise ValueError(
   69|                 f"reason must be None unless TERMINATED (state={self.state.value})"
   70|             )
   71|         if not self.created_at:
   72|             object.__setattr__(self, "created_at", _utc_now_iso())

### execution.execution_intent_v1_0:ExecutionIntentV1.to  (src/execution/execution_intent_v1_0.py:79-90)
   79|     def to(
   80|         self,
   81|         dst: IntentState,
   82|         *,
   83|         reason: "TerminationReason | None" = None,
   84|         at: "str | None" = None,
   85|     ) -> "ExecutionIntentV1":
   86|         """Return a NEW snapshot transitioned to `dst`; raises on an illegal transition."""
   87|         if not can_transition(self.state, dst):
   88|             raise ValueError(f"illegal transition {self.state.value} -> {dst.value}")
   89|         return ExecutionIntentV1(trade_id=self.trade_id, state=dst, reason=reason,
   90|                                  created_at=at or _utc_now_iso())

### execution.execution_intent_v1_0:ExecutionIntentV1.to_dict  (src/execution/execution_intent_v1_0.py:96-103)
   96|     def to_dict(self) -> dict:
   97|         return {
   98|             "trade_id": self.trade_id,
   99|             "state": self.state.value,
  100|             "reason": self.reason.value if self.reason else None,
  101|             "created_at": self.created_at,
  102|             "schema_version": self.schema_version,
  103|         }

### execution.execution_intent_v1_0:ExecutionIntentV1.from_dict  (src/execution/execution_intent_v1_0.py:106-122)
  106|     def from_dict(cls, d: dict) -> "ExecutionIntentV1":
  107|         """Deserialize a `to_dict()` snapshot.
  108| 
  109|         EPIC-84: ``to_dict()`` always emits ``state``/``created_at``/``schema_version``
  110|         (never omits them), so a dict missing one is a malformed/truncated record, not
  111|         a legitimate absence — each is read with bare indexing (raises ``KeyError``
  112|         naming the field), matching ``trade_id``'s existing strictness in this same
  113|         method rather than silently reconstructing a PROPOSED/now()/legacy snapshot.
  114|         """
  115|         reason = d.get("reason")
  116|         return cls(
  117|             trade_id=d["trade_id"],
  118|             state=IntentState(d["state"]),
  119|             reason=TerminationReason(reason) if reason else None,
  120|             created_at=d["created_at"],
  121|             schema_version=d["schema_version"],
  122|         )
TRIVIAL (omitted, <= 4 lines): _utc_now_iso, ExecutionIntentV1.propose, can_transition, ExecutionIntentV1.is_terminal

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

