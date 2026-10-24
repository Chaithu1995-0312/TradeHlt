
============================== PACKET A-0091 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0091 (tier A) - root core.fusion_engine:FusionEngine.compute
- Intended behaviour (spec):
  [core.fusion_engine] (authority: CLAUDE.md 1 (scores fused under a weighted-completeness gate))
  - Fuses the four engine scores under a weighted-completeness gate.
  - Weights and thresholds are config values, not code literals.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FusionEngine.compute -> _clamp -> EngineHealthTracker.is_dead [i] -> ScoreNormalizer.push_and_normalize [i] -> FusionEngine.evaluate [i] -> FusionEngine._decide -> FusionEngine.fuse_strategy_results [i]
- Called from: core.fusion_engine:GaussianAdapter.score
KNOWN (already recorded - do NOT re-report these):
- F-005: TradeNet v2 is BUILT but unwired (fusion neural slot is a stub)

CODE (only these functions are under review; STUBS are context only)
### core.fusion_engine:FusionEngine.compute  (src/core/fusion_engine.py:334-588)
  334|     def compute(self, engine_results: dict, trade=None, weights=None, regime: str = _REGIME_NOT_PROVIDED) -> dict:
  335|         """
  336|         Aggregate multi-engine outputs only.
  337|         Expects engine_results with keys: crt, gaussian, feature_cluster_similarity, rr.
  338| 
  339|         Parameters
  340|         ----------
  341|         weights : optional dict with keys "crt", "ema_momentum_kernel", "zone"|"feature_cluster_similarity",
  342|                   "candle_commitment" (and optionally "strategy_consensus"). If provided,
  343|                   overrides config and regime weights. Must sum to 1.0 ±0.01.
  344|         regime  : optional regime label ("TRENDING" / "RANGING" / "VOLATILE" /
  345|                   "UNKNOWN" — lowercase variants accepted via _REGIME_NORM).
  346|                   When omitted, the static FusionConfig scalar weights are used
  347|                   (backward-compatible path). When set, the matching profile
  348|                   from `cfg.regime_fusion_weights` is selected.
  349|         """
  350|         expected = ("crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment")
  351|         missing = [name for name in expected if name not in engine_results]
  352|         if missing:
  353|             return {
  354|                 "final_score": 0.0,
  355|                 "scores": {"crt": 0.0, "ema_momentum_kernel": 0.0, "feature_cluster_similarity": 0.0, "candle_commitment": 0.0},
  356|                 "missing_engines": missing,
  357|                 "reason": "missing_engine_outputs",
  358|             }
  359| 
  360|         # Regime-aware weight resolution.
  361|         # Priority: explicit `weights=` override → explicit `regime=` lookup →
  362|         # scalar config defaults (preserved for callers that pass neither).
  363|         regime_weights = None
  364|         if weights is None and regime is not _REGIME_NOT_PROVIDED:
  365|             regime_weights_table = self.cfg.regime_fusion_weights
  366|             regime_key = _REGIME_NORM.get(str(regime).lower().strip(), "UNKNOWN")
  367|             regime_weights = regime_weights_table.get(regime_key)
  368|             if regime_weights is not None:
  369|                 weights = regime_weights
  370|                 raw = str(regime).strip()
  371|                 if raw and raw.lower() not in _REGIME_NORM and regime_key == "UNKNOWN":
  372|                     try:
  373|                         from src.utils.integrity_events import emit_integrity_event
  374|                         emit_integrity_event(
  375|                             "FUSION_UNKNOWN_REGIME", "WARNING", "fusion_engine",
  376|                             {"regime_received": raw, "fallback": "UNKNOWN"},
  377|                         )
  378|                     except Exception:
  379|                         pass  # telemetry must never break fusion
  380| 
  381|         # Resolve weights
  382|         if weights is None:
  383|             w_crt = self.cfg.weight_crt
  384|             w_gaussian = self.cfg.weight_ema_momentum_kernel
  385|             w_zone = self.cfg.weight_feature_cluster_similarity
  386|             w_rr = self.cfg.weight_candle_commitment
  387|             w_consensus_override = None
  388|         else:
  389|             required = ("crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment")
  390|             if not all(k in weights for k in required):
  391|                 raise ValueError(f"Weights dict must contain keys: {required}")
  392|             weight_sum = sum(float(v) for v in weights.values())
  393|             if abs(weight_sum - 1.0) > 0.01:
  394|                 raise ValueError(f"Weights sum to {weight_sum:.3f}, must be 1.0 ±0.01")
  395|             w_crt = weights["crt"]
  396|             w_gaussian = weights["ema_momentum_kernel"]
  397|             w_zone = weights["feature_cluster_similarity"]
  398|             w_rr = weights["candle_commitment"]
  399|             w_consensus_override = weights.get("strategy_consensus")  # may be None
  400| 
  401|         def _extract_score(payload: dict, preferred_keys: tuple[str, ...]) -> float:
  402|             if not isinstance(payload, dict):
  403|                 return 0.0
  404|             for key in preferred_keys:
  405|                 if key in payload:
  406|                     try:
  407|                         return _clamp(float(payload[key]))
  408|                     except Exception:
  409|                         continue
  410|             return 0.0
  411| 
  412|         score_crt = _extract_score(engine_results.get("crt", {}), ("score", "final_score", "final"))
  413|         score_gaussian = _extract_score(
  414|             engine_results.get("ema_momentum_kernel", {}),
  415|             ("score", "final_score", "final"),
  416|         )
  417|         score_zonegate = _extract_score(engine_results.get("feature_cluster_similarity", {}), ("score", "zone", "final_score"))
  418|         score_rr = _extract_score(engine_results.get("candle_commitment", {}), ("score", "rr", "final_score"))
  419|         # 5th engine — StrategyOrchestrator consensus score (optional, 0.0 if absent)
  420|         score_consensus = _extract_score(
  421|             engine_results.get("strategy_consensus", {}),
  422|             ("score", "confidence", "final_score"),
  423|         )
  424| 
  425|         # FIX 3 — track feature_cluster_similarity health; exclude if always-zero (dead engine)
  426|         self._health_zonegate.push(score_zonegate)
  427|         feature_cluster_similarity_dead = self._health_zonegate.is_dead()
  428|         if feature_cluster_similarity_dead:
  429|             logger.warning("feature_cluster_similarity engine dead (mean=0, var=0) — excluded from fusion weights.")
  430| 
  431|         # ── Conflict detection ────────────────────────────────────────────────
  432|         # Extract non-zero direction signals (1=BUY, -1=SELL, 0=no opinion).
  433|         # Only engines that express an opinion participate in conflict detection.
  434|         def _dir(payload: dict) -> int:
  435|             if not isinstance(payload, dict):
  436|                 return 0
  437|             try:
  438|                 return int(payload.get("direction", 0))
  439|             except (TypeError, ValueError):
  440|                 return 0
  441| 
  442|         active_directions = [
  443|             _dir(engine_results.get(k, {}))
  444|             for k in ("crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment")
  445|         ]
  446|         active_directions = [d for d in active_directions if d != 0]
  447|         has_conflict = bool(active_directions) and (
  448|             any(d > 0 for d in active_directions) and any(d < 0 for d in active_directions)
  449|         )
  450| 
  451|         if has_conflict:
  452|             policy = self.cfg.conflict_resolution_policy
  453|             if policy == "conservative":
  454|                 logger.warning(
  455|                     "FusionEngine: directional conflict detected "
  456|                     "(policy=%s). Rejecting signal.", policy
  457|                 )
  458|                 return {
  459|                     "final_score": 0.0,
  460|                     "scores": {
  461|                         "crt":       round(score_crt,      4),
  462|                         "ema_momentum_kernel":  round(score_gaussian, 4),
  463|                         "feature_cluster_similarity": round(score_zonegate, 4),
  464|                         "candle_commitment":        round(score_rr,       4),
  465|                     },
  466|                     "missing_engines": [],
  467|                     "conflict_resolution_policy": policy,
  468|                     "reason": "directional_conflict",
  469|                 }
  470|             elif policy == "majority":
  471|                 majority_dir = 1 if sum(active_directions) > 0 else (-1 if sum(active_directions) < 0 else None)
  472|                 if majority_dir is None:
  473|                     # exact tie → fall back to conservative
  474|                     logger.warning(
  475|                         "FusionEngine: directional tie in majority policy — "
  476|                         "falling back to conservative reject."
  477|                     )
  478|                     return {
  479|                         "final_score": 0.0,
  480|                         "scores": {
  481|                             "crt":       round(score_crt,      4),
  482|                             "ema_momentum_kernel":  round(score_gaussian, 4),
  483|                             "feature_cluster_similarity": round(score_zonegate, 4),
  484|                             "candle_commitment":        round(score_rr,       4),
  485|                         },
  486|                         "missing_engines": [],
  487|                         "conflict_resolution_policy": policy,
  488|                         "reason": "directional_conflict_tie",
  489|                     }
  490|                 # majority wins — continue with scoring but log the conflict
  491|                 logger.info(
  492|                     "FusionEngine: directional conflict resolved by majority "
  493|                     "(majority_dir=%d, policy=%s).", majority_dir, policy
  494|                 )
  495|             # unknown policy → conservative default
  496|             else:
  497|                 logger.error(
  498|                     "FusionEngine: unknown conflict_resolution_policy '%s'. "
  499|                     "Defaulting to conservative reject.", policy
  500|                 )
  501|                 return {
  502|                     "final_score": 0.0,
  503|                     "scores": {
  504|                         "crt":       round(score_crt,      4),
  505|                         "ema_momentum_kernel":  round(score_gaussian, 4),
  506|                         "feature_cluster_similarity": round(score_zonegate, 4),
  507|                         "candle_commitment":        round(score_rr,       4),
  508|                     },
  509|                     "missing_engines": [],
  510|                     "conflict_resolution_policy": policy,
  511|                     "reason": "directional_conflict",
  512|                 }
  513| 
  514|         # ── Weighted aggregation (always computed) ───────────────────────────
  515|         # FIX 3: exclude feature_cluster_similarity weight when it is detected as dead so a
  516|         # permanently-zero engine cannot suppress all signals.
  517|         # 5th engine (strategy_consensus) included only when its weight > 0.
  518|         # Weights come from `weights=` override → regime profile → config defaults.
  519|         w_zonegate  = 0.0 if feature_cluster_similarity_dead else w_zone
  520|         w_consensus = (
  521|             w_consensus_override if w_consensus_override is not None
  522|             else self.cfg.weight_strategy_consensus
  523|         )
  524|         total_w = (
  525|             w_crt + w_gaussian + w_zonegate + w_rr + w_consensus
  526|         ) or 1.0  # guard: all-zero weights → equal contribution
  527|         weighted_fusion_score = _clamp(
  528|             (
  529|                 w_crt       * score_crt +
  530|                 w_gaussian  * score_gaussian +
  531|                 w_zonegate  * score_zonegate +
  532|                 w_rr        * score_rr +
  533|                 w_consensus * score_consensus
  534|             ) / total_w
  535|         )
  536| 
  537|         # ── Convergence Layer (stability gate, injected via __init__) ────────
  538|         # Option B — Layered: weighted score → convergence penalty + threshold.
  539|         # When convergence_controller is None, weighted_fusion_score is the result.
  540|         conv_debug: dict = {}
  541|         if self._convergence is not None:
  542|             raw_scores = {
  543|                 "crt":       score_crt,
  544|                 "ema_momentum_kernel":  score_gaussian,
  545|                 "feature_cluster_similarity": score_zonegate,
  546|                 "candle_commitment":        score_rr,
  547|             }
  548|             conv = self._convergence.apply(
  549|                 raw_scores,
  550|                 debug=True,
  551|                 weighted_score=weighted_fusion_score,
  552|             )
  553|             final_score = _clamp(conv["final_score"])
  554|             # Use calibrated scores for the returned scores dict
  555|             cal = conv.get("scores", {})
  556|             score_crt       = cal.get("crt",       score_crt)
  557|             score_gaussian  = cal.get("ema_momentum_kernel",  score_gaussian)
  558|             score_zonegate  = cal.get("feature_cluster_similarity", score_zonegate)
  559|             score_rr        = cal.get("candle_commitment",        score_rr)
  560|             conv_debug = {
  561|                 "variance":  conv.get("variance"),
  562|                 "entropy":   conv.get("entropy"),
  563|                 "threshold": conv.get("threshold"),
  564|                 "accepted":  conv.get("accepted"),
  565|             }
  566|         else:
  567|             final_score = weighted_fusion_score
  568| 
  569|         # FIX 2 — normalise compressed score to [0, 1] before returning
  570|         normalized = self._normalizer.push_and_normalize(final_score)
  571| 
  572|         scores_dict: dict = {
  573|             "crt":       round(score_crt,       4),
  574|             "ema_momentum_kernel":  round(score_gaussian,  4),
  575|             "feature_cluster_similarity": round(score_zonegate,  4),
  576|             "candle_commitment":        round(score_rr,        4),
  577|         }
  578|         if w_consensus > 0.0:
  579|             scores_dict["strategy_consensus"] = round(score_consensus, 4)
  580| 
  581|         return {
  582|             "final_score":      round(final_score, 4),
  583|             "normalized_score": round(normalized,  4),   # FIX 5 — always present
  584|             "scores":           scores_dict,
  585|             "missing_engines": [],
  586|             "feature_cluster_similarity_dead":   feature_cluster_similarity_dead,           # FIX 5 — signals dead engine state
  587|             **conv_debug,
  588|         }

### core.fusion_engine:EngineHealthTracker.is_dead  (src/core/fusion_engine.py:83-88)
   83|     def is_dead(self) -> bool:
   84|         if len(self._values) < 2:
   85|             return False
   86|         mean = sum(self._values) / len(self._values)
   87|         variance = sum((x - mean) ** 2 for x in self._values) / len(self._values)
   88|         return mean == 0.0 and variance == 0.0

### core.fusion_engine:ScoreNormalizer.push_and_normalize  (src/core/fusion_engine.py:49-57)
   49|     def push_and_normalize(self, score: float) -> float:
   50|         self._scores.append(score)
   51|         if len(self._scores) > self._window:
   52|             self._scores.pop(0)
   53|         lo = min(self._scores)
   54|         hi = max(self._scores)
   55|         if hi == lo:
   56|             return 0.5
   57|         return max(0.0, min(1.0, (score - lo) / (hi - lo)))

### core.fusion_engine:FusionEngine.evaluate  (src/core/fusion_engine.py:592-703)
  592|     def evaluate(
  593|         self,
  594|         features:   dict,
  595|         signal:     dict,
  596|         candle_idx: int = 0,
  597|     ) -> FusionResult:
  598|         """
  599|         Full pipeline: features → score → risk decision.
  600| 
  601|         Parameters
  602|         ----------
  603|         features   : raw CRT feature dict (retest_depth, body_ratio, disp_str, ...)
  604|                      as stamped by crt_engine_v2 at RETEST_CONFIRMED
  605|         signal     : context dict for LLM (symbol, direction, session, ...)
  606|         candle_idx : current candle index for scorer decay
  607| 
  608|         Returns
  609|         -------
  610|         FusionResult with final_score, per-layer scores, action, risk_mult
  611|         """
  612| 
  613|         # ── Layer 1: Gaussian (mandatory) ────────────────────────────────────
  614|         # Guard: adapter may be None when evaluate() is called in batch
  615|         # compute()-only mode (engine_runner uses compute(), not evaluate()).
  616|         if self.gaussian is None:
  617|             logger.warning("FusionEngine.evaluate(): gaussian_adapter is None — using 0.5 neutral.")
  618|             return FusionResult(
  619|                 final_score=0.5, gaussian=0.5, neural=None, llm=None,
  620|                 llm_fired=False, action="REJECT", risk_mult=0.0,
  621|             )
  622|         g_score = self.gaussian.score(features, candle_idx)
  623| 
  624|         # ── Layer 2: Neural (optional) ────────────────────────────────────────
  625|         n_score: Optional[float] = None
  626|         if self.neural is not None:
  627|             try:
  628|                 n_score = _clamp(float(self.neural(features)))
  629|             except Exception as e:
  630|                 logger.warning(f"Neural layer failed: {e}. Skipping.")
  631| 
  632|         # FIX 3 — exclude dead neural engine from fusion average
  633|         if n_score is not None:
  634|             self._health_neural.push(n_score)
  635|             if self._health_neural.is_dead():
  636|                 logger.warning("Neural engine dead (mean=0, var=0) — excluded from fusion.")
  637|                 n_score = None
  638| 
  639|         # ── Base fusion: weighted blend of available layers ──────────────────
  640|         if n_score is not None:
  641|             total_w = self.cfg.gaussian_weight + self.cfg.neural_weight
  642|             base    = (
  643|                 self.cfg.gaussian_weight * g_score +
  644|                 self.cfg.neural_weight   * n_score
  645|             ) / total_w
  646|         else:
  647|             base = g_score  # Gaussian alone
  648| 
  649|         base = _clamp(base)
  650| 
  651|         # ── Layer 3: LLM — uncertainty band arbiter ───────────────────────────
  652|         # Only fires when Gaussian score is in [lower_band, upper_band].
  653|         # Clear high/low confidence signals bypass LLM entirely.
  654|         l_score:   Optional[float] = None
  655|         llm_fired: bool            = False
  656| 
  657|         if (
  658|             self.cfg.enable_llm
  659|             and self.llm_fn is not None
  660|             and self.cfg.llm_lower_band <= g_score <= self.cfg.llm_upper_band
  661|         ):
  662|             try:
  663|                 l_score   = _clamp(float(self.llm_fn(signal)))
  664|                 llm_fired = True
  665|                 base      = _clamp(
  666|                     (1.0 - self.cfg.llm_weight) * base +
  667|                     self.cfg.llm_weight          * l_score
  668|                 )
  669|                 logger.debug(
  670|                     f"LLM fired in uncertainty band | "
  671|                     f"g={g_score:.3f} llm={l_score:.3f} → base={base:.3f}"
  672|                 )
  673|             except Exception as e:
  674|                 logger.warning(f"LLM layer failed (fail-open): {e}.")
  675| 
  676|         # FIX 2 — normalise compressed score before risk decision
  677|         normalized = self._normalizer.push_and_normalize(base)
  678| 
  679|         # ── Risk decision (operates on normalised score) ──────────────────────
  680|         action, risk_mult = self._decide(normalized)
  681| 
  682|         # FIX 5 — populate reject_stage
  683|         if action == "TRADE":
  684|             reject_stage = "passed"
  685|         elif normalized < self.cfg.tier_quarter:
  686|             reject_stage = "score_below_tier_quarter"
  687|         elif normalized < self.cfg.tier_half:
  688|             reject_stage = "score_below_tier_half"
  689|         else:
  690|             reject_stage = "score_below_tier_full"
  691| 
  692|         return FusionResult(
  693|             final_score      = base,
  694|             gaussian         = g_score,
  695|             neural           = n_score,
  696|             llm              = l_score,
  697|             llm_fired        = llm_fired,
  698|             action           = action,
  699|             risk_mult        = risk_mult,
  700|             normalized_score = normalized,
  701|             threshold_used   = self.cfg.tier_half,
  702|             reject_stage     = reject_stage,
  703|         )

### core.fusion_engine:FusionEngine._decide  (src/core/fusion_engine.py:707-716)
  707|     def _decide(self, score: float) -> tuple[str, float]:
  708|         """Map final score to (action, risk_mult)."""
  709|         if score >= self.cfg.tier_full:
  710|             return "TRADE", 1.0
  711|         elif score >= self.cfg.tier_half:
  712|             return "TRADE", 0.5
  713|         elif score >= self.cfg.tier_quarter:
  714|             return "TRADE", 0.25
  715|         else:
  716|             return "REJECT", 0.0

### core.fusion_engine:FusionEngine.fuse_strategy_results  (src/core/fusion_engine.py:720-805)
  720|     def fuse_strategy_results(
  721|         self,
  722|         results: list,
  723|         weights: Optional[dict] = None,
  724|         min_signals: int = 2,
  725|         min_agreement: float = 0.60,
  726|     ) -> dict:
  727|         """
  728|         Aggregate a list of StrategyResult objects into a scored fusion dict.
  729| 
  730|         Designed to be called with the output of StrategyOrchestrator.compute()
  731|         (all_results list) to produce a score compatible with FusionEngine.compute()
  732|         consumers.
  733| 
  734|         Parameters
  735|         ----------
  736|         results      : list[StrategyResult] — all strategy outputs for one candle
  737|         weights      : {strategy_id: weight} — defaults to equal weighting
  738|         min_signals  : completeness gate — minimum actionable strategies required
  739|         min_agreement: consensus gate — fraction of actionable that must agree
  740| 
  741|         Returns
  742|         -------
  743|         dict with keys: final_score, signal, confidence, signal_count,
  744|                         agree_count, agreement_ratio, action, strategy_scores
  745|         """
  746|         actionable = [r for r in results if r.signal in ("BUY", "SELL") and r.confidence > 0.0]
  747|         n_total = len(results)
  748|         n_signal = len(actionable)
  749| 
  750|         def _reject(reason: str) -> dict:
  751|             return {
  752|                 "final_score": 0.0, "signal": "NO_TRADE",
  753|                 "confidence": 0.0, "signal_count": n_signal,
  754|                 "agree_count": 0, "agreement_ratio": 0.0,
  755|                 "action": "REJECT", "reason": reason,
  756|                 "strategy_scores": {},
  757|             }
  758| 
  759|         if n_signal < min_signals:
  760|             return _reject(f"completeness_gate:{n_signal}<{min_signals}")
  761| 
  762|         buy_r  = [r for r in actionable if r.signal == "BUY"]
  763|         sell_r = [r for r in actionable if r.signal == "SELL"]
  764|         consensus = "BUY" if len(buy_r) >= len(sell_r) else "SELL"
  765|         agree_r = buy_r if consensus == "BUY" else sell_r
  766|         n_agree = len(agree_r)
  767|         agreement_ratio = n_agree / n_signal
  768| 
  769|         if agreement_ratio < min_agreement:
  770|             return _reject(f"consensus_gate:{agreement_ratio:.0%}<{min_agreement:.0%}")
  771| 
  772|         # Weighted aggregation over agreeing results
  773|         eq_w = 1.0 / n_agree
  774|         total_w = 0.0
  775|         w_score = 0.0
  776|         w_conf = 0.0
  777|         strategy_scores: dict = {}
  778| 
  779|         for r in agree_r:
  780|             w = float(weights.get(r.strategy_id, eq_w)) if weights else eq_w
  781|             w_score += r.score * w
  782|             w_conf += r.confidence * w
  783|             total_w += w
  784|             strategy_scores[r.strategy_id] = round(r.score, 4)
  785| 
  786|         if total_w > 0:
  787|             w_score /= total_w
  788|             w_conf /= total_w
  789| 
  790|         final_score = _clamp(w_score)
  791|         normalized = self._normalizer.push_and_normalize(final_score)
  792|         action, risk_mult = self._decide(normalized)
  793| 
  794|         return {
  795|             "final_score":      round(final_score, 4),
  796|             "normalized_score": round(normalized,  4),
  797|             "signal":           consensus,
  798|             "confidence":       round(_clamp(w_conf), 4),
  799|             "signal_count":     n_signal,
  800|             "agree_count":      n_agree,
  801|             "agreement_ratio":  round(agreement_ratio, 4),
  802|             "action":           action,
  803|             "risk_mult":        risk_mult,
  804|             "strategy_scores":  strategy_scores,
  805|         }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
TRIVIAL (omitted, <= 4 lines): _clamp

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.push[6]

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


============================== PACKET A-0092 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0092 (tier A) - root core.governance_mode:assert_isolated
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): assert_isolated -> is_strict -> governance_mode
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### core.governance_mode:assert_isolated  (src/core/governance_mode.py:59-72)
   59| def assert_isolated(condition: bool, message: str, logger=None) -> None:
   60|     """
   61|     Decision-path guard asserting execution-authority isolation.
   62| 
   63|     In ``strict`` mode a False ``condition`` raises ``AssertionError``; in
   64|     ``advisory`` mode it logs a WARNING and continues. Use this to assert that the
   65|     advisory LLM never gains execution authority on the decision spine.
   66|     """
   67|     if condition:
   68|         return
   69|     if is_strict():
   70|         raise AssertionError(f"GOVERNANCE(strict): {message}")
   71|     if logger is not None:
   72|         logger.warning("GOVERNANCE(advisory): %s", message)

### core.governance_mode:governance_mode  (src/core/governance_mode.py:30-52)
   30| def governance_mode() -> str:
   31|     """Return the active governance mode ("strict" | "advisory"). Fails closed (EPIC-84)."""
   32|     env = os.environ.get("GOVERNANCE_MODE")
   33|     if env is not None and env.strip().lower() in _VALID:
   34|         return env.strip().lower()
   35|     global _CONFIG_MODE_CACHE
   36|     if _CONFIG_MODE_CACHE is None:
   37|         from config_layer.production_config import get_prod_section
   38|         try:
   39|             gov = get_prod_section("governance")
   40|         except RuntimeError as exc:  # section absent from the production config
   41|             raise ConfigKeyMissingError(
   42|                 ["governance"], section="<root>", consumer="governance_mode",
   43|             ) from exc
   44|         mode = str(require(
   45|             gov, "governance_mode", section_name="governance", consumer="governance_mode",
   46|         )).strip().lower()
   47|         if mode not in _VALID:
   48|             raise ValueError(
   49|                 f"governance.governance_mode must be one of {_VALID}, got {mode!r}"
   50|             )
   51|         _CONFIG_MODE_CACHE = mode
   52|     return _CONFIG_MODE_CACHE
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): is_strict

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


============================== PACKET A-0093 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0093 (tier A) - root core.hierarchical_meta_fusion:HMFResult.to_dict
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HMFResult.to_dict -> _ConvergenceTracker.push [i] -> HierarchicalMetaFusion.__init__ [i] -> _ConvergenceTracker.__init__ -> HierarchicalMetaFusion.compute [i] -> HierarchicalMetaFusion._compute_inner
- Called from: cognitive.cognitive_bus:CognitiveBus._ensure_engines

CODE (only these functions are under review; STUBS are context only)
### core.hierarchical_meta_fusion:HMFResult.to_dict  (src/core/hierarchical_meta_fusion.py:63-76)
   63|     def to_dict(self) -> dict:
   64|         return {
   65|             "opportunity_score":       round(self.opportunity_score, 4),
   66|             "decision":                self.decision,
   67|             "market_state":            self.market_state,
   68|             "replay_intelligence":     self.replay_intelligence,
   69|             "liquidity_intelligence":  self.liquidity_intelligence,
   70|             "rr_intelligence":         self.rr_intelligence,
   71|             "structural_intelligence": self.structural_intelligence,
   72|             "execution_reliability":   self.execution_reliability,
   73|             "historical_statistics":   self.historical_statistics,
   74|             "risk_allocation":         self.risk_allocation,
   75|             "penalties":               self.penalties,
   76|         }

### core.hierarchical_meta_fusion:_ConvergenceTracker.push  (src/core/hierarchical_meta_fusion.py:91-106)
   91|     def push(self, score: float) -> float:
   92|         """
   93|         Append score and return convergence penalty ∈ [0, 0.20].
   94| 
   95|         Penalty = max(0, 0.20 - std × 2.0).
   96|         Below 10 samples returns 0.0 (insufficient history).
   97|         """
   98|         self._history.append(score)
   99|         if len(self._history) > self._w:
  100|             self._history.pop(0)
  101|         if len(self._history) < 10:
  102|             return 0.0
  103|         mean = sum(self._history) / len(self._history)
  104|         variance = sum((x - mean) ** 2 for x in self._history) / len(self._history)
  105|         std = math.sqrt(variance)
  106|         return min(0.20, max(0.0, 0.20 - std * 2.0))

### core.hierarchical_meta_fusion:HierarchicalMetaFusion.__init__  (src/core/hierarchical_meta_fusion.py:136-145)
  136|     def __init__(
  137|         self,
  138|         weights: Optional[dict] = None,
  139|         allow_threshold: float = 0.60,
  140|         reduce_threshold: float = 0.45,
  141|     ):
  142|         self._weights  = {**self._DEFAULT_WEIGHTS, **(weights or {})}
  143|         self._allow_t  = allow_threshold
  144|         self._reduce_t = reduce_threshold
  145|         self._convergence = _ConvergenceTracker()

### core.hierarchical_meta_fusion:HierarchicalMetaFusion.compute  (src/core/hierarchical_meta_fusion.py:147-174)
  147|     def compute(
  148|         self,
  149|         features: dict,
  150|         zone_result: dict,
  151|         rr_result: dict,
  152|         replay_result: Optional[dict] = None,
  153|         market_state_result: Optional[object] = None,   # MarketStateOutput
  154|         tradenet_meta_result: Optional[dict] = None,
  155|         base_fusion_result: Optional[dict] = None,       # FusionEngine.compute() output (unused, reserved)
  156|     ) -> HMFResult:
  157|         """
  158|         Compute Capital Allocation Quality Score.
  159| 
  160|         All parameters are optional beyond features/zone_result/rr_result.
  161|         Missing layers default to neutral (0.5) — never raises.
  162|         """
  163|         try:
  164|             return self._compute_inner(
  165|                 features, zone_result, rr_result,
  166|                 replay_result, market_state_result, tradenet_meta_result,
  167|             )
  168|         except Exception as exc:
  169|             logger.warning("HierarchicalMetaFusion.compute() failed (fail-open): %s", exc)
  170|             return HMFResult(
  171|                 opportunity_score=0.5,
  172|                 decision="REDUCE",
  173|                 risk_allocation={"reason": "hmf_fallback"},
  174|             )

### core.hierarchical_meta_fusion:HierarchicalMetaFusion._compute_inner  (src/core/hierarchical_meta_fusion.py:178-335)
  178|     def _compute_inner(
  179|         self,
  180|         features: dict,
  181|         zone_result: dict,
  182|         rr_result: dict,
  183|         replay_result: Optional[dict],
  184|         market_state_result: Optional[object],
  185|         tradenet_meta_result: Optional[dict],
  186|     ) -> HMFResult:
  187|         replay_r = replay_result or {}
  188|         ms       = market_state_result
  189|         tn       = tradenet_meta_result or {}
  190| 
  191|         # ── Layer 1: Zone Intelligence ─────────────────────────────────────────
  192|         zone_score = float(zone_result.get("score", 0.5))
  193|         zone_conf  = 1.0 if zone_result.get("passed") else 0.5
  194| 
  195|         # ── Layer 2: Liquidity Intelligence ───────────────────────────────────
  196|         liq_pressure = float(features.get("liquidity_pressure_score", 0.3))
  197|         liq_dist     = float(features.get("liquidity_distance",       5.0))
  198|         # High pressure = near liquidity = elevated sweep risk → lowers opportunity
  199|         liq_score    = max(0.0, 1.0 - liq_pressure * 0.8)
  200| 
  201|         # ── Layer 3: RR Intelligence ───────────────────────────────────────────
  202|         rr_score    = float(rr_result.get("score", 0.5))
  203|         rr_expected = float(
  204|             rr_result.get("expected_rr", rr_result.get("rr", 0.0))
  205|         )
  206| 
  207|         # ── Layer 4: Replay Intelligence ──────────────────────────────────────
  208|         hist_wr     = float(replay_r.get("historical_winrate",  0.5))
  209|         hist_rr     = float(replay_r.get("historical_rr",       0.0))
  210|         cluster_stb = float(replay_r.get("cluster_stability",   0.5))
  211|         replay_dens = float(replay_r.get("replay_density",      0.0))
  212|         # Blend: 60% win rate, 40% normalised RR contribution
  213|         hist_rr_norm = min(1.0, max(0.0, hist_rr / 2.0))
  214|         replay_score = hist_wr * 0.60 + hist_rr_norm * 0.40
  215| 
  216|         # ── Layer 5: Market-State Intelligence ────────────────────────────────
  217|         if ms is not None:
  218|             ms_conf    = float(getattr(ms, "cluster_confidence", 0.0))
  219|             trap_prob  = float(getattr(ms, "trap_probability",   0.3))
  220|             state_pers = float(getattr(ms, "state_persistence",  0.5))
  221|             ms_state   = str(getattr(ms, "market_state",         "TRANSITIONAL_CHAOS"))
  222|             # Weighted blend: state quality × confidence + neutral × (1 − confidence)
  223|             state_base = _STATE_SCORES.get(ms_state, 0.5)
  224|             ms_score   = state_base * ms_conf + 0.5 * (1.0 - ms_conf)
  225|         else:
  226|             ms_conf, trap_prob, state_pers = 0.0, 0.3, 0.5
  227|             ms_state, ms_score = "UNKNOWN", 0.5
  228| 
  229|         # ── Layer 6: TradeNet Meta ─────────────────────────────────────────────
  230|         tn_cq   = float(tn.get("capital_quality_score", 0.5))
  231|         tn_conf = float(tn.get("allocation_confidence",  0.0))
  232| 
  233|         # ── Weighted fusion ────────────────────────────────────────────────────
  234|         w = self._weights
  235|         total_w = sum(w.values()) or 1.0
  236|         raw_score = (
  237|             w.get("zone",          0.0) * zone_score
  238|             + w.get("liquidity",   0.0) * liq_score
  239|             + w.get("rr",          0.0) * rr_score
  240|             + w.get("replay",      0.0) * replay_score
  241|             + w.get("market_state",0.0) * ms_score
  242|             + w.get("tradenet_meta",0.0) * tn_cq
  243|         ) / total_w
  244| 
  245|         # ── Penalties ──────────────────────────────────────────────────────────
  246|         penalties: dict = {}
  247| 
  248|         # P1: Stale cluster (low replay density)
  249|         if replay_dens < 0.10:
  250|             p1 = 0.08
  251|             penalties["stale_cluster"] = p1
  252|         else:
  253|             p1 = 0.0
  254| 
  255|         # P2: High trap probability
  256|         if trap_prob > 0.60:
  257|             p2 = (trap_prob - 0.60) * 0.50    # max 0.20 at trap_prob=1.0
  258|             penalties["high_trap_prob"] = round(p2, 4)
  259|         else:
  260|             p2 = 0.0
  261| 
  262|         # P3: Very low replay density (separate from P1 — reinforces both)
  263|         if replay_dens < 0.05:
  264|             p3 = 0.05
  265|             penalties["low_replay_density"] = p3
  266|         else:
  267|             p3 = 0.0
  268| 
  269|         # P4: Score convergence (score stuck at same value)
  270|         p4 = self._convergence.push(raw_score)
  271|         if p4 > 0.01:
  272|             penalties["convergence"] = round(p4, 4)
  273| 
  274|         # P5: Low TradeNet confidence
  275|         if tn_conf < 0.20:
  276|             p5 = 0.05
  277|             penalties["low_tradenet_confidence"] = p5
  278|         else:
  279|             p5 = 0.0
  280| 
  281|         total_penalty = p1 + p2 + p3 + p4 + p5
  282|         opportunity_score = max(0.0, min(1.0, raw_score - total_penalty))
  283| 
  284|         # ── Decision ──────────────────────────────────────────────────────────
  285|         if opportunity_score >= self._allow_t:
  286|             decision = "ALLOW"
  287|         elif opportunity_score >= self._reduce_t:
  288|             decision = "REDUCE"
  289|         else:
  290|             decision = "REJECT"
  291| 
  292|         return HMFResult(
  293|             opportunity_score = opportunity_score,
  294|             decision          = decision,
  295|             market_state = {
  296|                 "state":       ms_state,
  297|                 "confidence":  round(ms_conf, 4),
  298|                 "persistence": round(state_pers, 4),
  299|                 "trap_prob":   round(trap_prob, 4),
  300|             },
  301|             replay_intelligence = {
  302|                 "historical_winrate": round(hist_wr, 4),
  303|                 "historical_rr":      round(hist_rr, 4),
  304|                 "cluster_stability":  round(cluster_stb, 4),
  305|                 "replay_density":     round(replay_dens, 4),
  306|             },
  307|             liquidity_intelligence = {
  308|                 "pressure_score": round(liq_pressure, 4),
  309|                 "distance_atr":   round(liq_dist, 4),
  310|                 "liq_score":      round(liq_score, 4),
  311|             },
  312|             rr_intelligence = {
  313|                 "score":       round(rr_score, 4),
  314|                 "expected_rr": round(rr_expected, 4),
  315|             },
  316|             structural_intelligence = {
  317|                 "zone_score": round(zone_score, 4),
  318|                 "zone_conf":  round(zone_conf, 4),
  319|             },
  320|             execution_reliability = {
  321|                 "tradenet_cq":   round(tn_cq, 4),
  322|                 "tradenet_conf": round(tn_conf, 4),
  323|             },
  324|             historical_statistics = {
  325|                 "sample_size":   int(replay_r.get("sample_size", 0)),
  326|                 "failure_modes": replay_r.get("failure_modes", []),
  327|             },
  328|             risk_allocation = {
  329|                 "raw_score":     round(raw_score, 4),
  330|                 "total_penalty": round(total_penalty, 4),
  331|                 "final_score":   round(opportunity_score, 4),
  332|                 "decision":      decision,
  333|             },
  334|             penalties = penalties,
  335|         )
TRIVIAL (omitted, <= 4 lines): _ConvergenceTracker.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.push[6]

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


============================== PACKET A-0094 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0094 (tier A) - root core.model_registry:ModelRegistry.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ModelRegistry.__init__ -> ModelRegistry.from_prod_config [i] -> ModelRegistry.register [i] -> ModelRegistry._save -> _assert_single_active -> _save_atomic -> ModelRegistry.get_best [i] -> ModelRegistry._load
- Called from: core.model_registry:GaussianModelRegistry._save, core.model_registry:ModelRegistry.get_active, core.model_registry:ModelRegistry.list_all, core.model_registry:ModelRegistry.try_promote, core.model_registry:RRModelRegistry._save
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:ModelRegistry.__init__  (src/core/model_registry.py:134-139)
  134|     def __init__(self, models_dir: Path = MODELS_DIR, promotion_margin: float = PROMOTION_MARGIN) -> None:
  135|         self.dir               = models_dir
  136|         self.reg_path          = models_dir / "registry.json"
  137|         self.act_path          = models_dir / "active.txt"
  138|         self._promotion_margin = promotion_margin
  139|         self.dir.mkdir(parents=True, exist_ok=True)

### core.model_registry:ModelRegistry.from_prod_config  (src/core/model_registry.py:142-154)
  142|     def from_prod_config(cls, models_dir: Path = MODELS_DIR) -> "ModelRegistry":
  143|         """Production constructor — fail-fast. Strict-reads the GOV-3 promotion margin from the
  144|         ``governance`` section (no silent default); a missing section/key raises. The
  145|         ``PROMOTION_MARGIN`` module constant remains the canonical default for unit-test /
  146|         standalone construction only (config-first doctrine §6.5)."""
  147|         from config_layer.production_config import get_prod_section
  148|         section = get_prod_section("governance")
  149|         if "promotion_margin" not in section:
  150|             raise KeyError(
  151|                 "Required config key 'promotion_margin' missing from 'governance' section. "
  152|                 "Add it to the production config (config-first doctrine: no silent defaults)."
  153|             )
  154|         return cls(models_dir=models_dir, promotion_margin=float(section["promotion_margin"]))

### core.model_registry:ModelRegistry.register  (src/core/model_registry.py:174-194)
  174|     def register(self, model_name: str, eval_result: EvalResult) -> ModelEntry:
  175|         """
  176|         Add a trained + evaluated model to the registry.
  177|         Does NOT promote automatically — call try_promote() separately.
  178|         """
  179|         reg  = self._load()
  180|         entry = ModelEntry(
  181|             name            = model_name,
  182|             composite_score = round(eval_result.composite_score, 6),
  183|             accuracy        = round(eval_result.accuracy,        4),
  184|             precision       = round(eval_result.precision,       4),
  185|             recall          = round(eval_result.recall,          4),
  186|             bucket_stats    = eval_result.bucket_stats,
  187|             n_val_samples   = eval_result.n_samples,
  188|             trained_at      = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  189|             promoted        = False,
  190|         )
  191|         reg[model_name] = asdict(entry)
  192|         self._save(reg)
  193|         log.info(f"Registered {model_name}  composite={entry.composite_score:.4f}")
  194|         return entry

### core.model_registry:_assert_single_active  (src/core/model_registry.py:98-108)
   98| def _assert_single_active(reg: dict, active_key: str = "promoted") -> None:
   99|     """
  100|     GOV-3 invariant: at most one entry may have active_key=True.
  101|     Raises RuntimeError before any write if the invariant would be violated.
  102|     """
  103|     active = [k for k, v in reg.items() if v.get(active_key, False)]
  104|     if len(active) > 1:
  105|         raise RuntimeError(
  106|             f"GOV-3 violation: dual-active state detected "
  107|             f"({active_key}=True on {active}). Write aborted."
  108|         )

### core.model_registry:_save_atomic  (src/core/model_registry.py:86-95)
   86| def _save_atomic(path: Path, data: dict) -> None:
   87|     """
   88|     Atomic JSON write: serialise to a .tmp sibling then os.replace().
   89|     os.replace() is atomic on POSIX (rename(2)) and Windows (MoveFileExW
   90|     with MOVEFILE_REPLACE_EXISTING) when source and target share a drive.
   91|     Guarantees readers never see a partial write.
   92|     """
   93|     tmp = path.with_suffix(".tmp")
   94|     tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
   95|     os.replace(tmp, path)

### core.model_registry:ModelRegistry.get_best  (src/core/model_registry.py:308-314)
  308|     def get_best(self) -> Optional[tuple[str, float]]:
  309|         """Return (name, score) of highest-scoring registered model."""
  310|         reg = self._load()
  311|         if not reg:
  312|             return None
  313|         best = max(reg.items(), key=lambda kv: kv[1]["composite_score"])
  314|         return best[0], best[1]["composite_score"]

### core.model_registry:ModelRegistry._load  (src/core/model_registry.py:158-165)
  158|     def _load(self) -> dict[str, dict]:
  159|         if not self.reg_path.exists():
  160|             return {}
  161|         try:
  162|             return json.loads(self.reg_path.read_text(encoding="utf-8"))
  163|         except Exception as e:
  164|             log.warning(f"Registry load failed: {e}. Starting fresh.")
  165|             return {}
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): ModelRegistry._save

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


============================== PACKET A-0096 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0096 (tier A) - root core.model_registry:GaussianScorer.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GaussianScorer.__init__ -> GaussianScorer.compute [i] -> _mirror_features_for_short -> GaussianScorer._predict_proba -> GaussianScorer._scale -> NoOpScorer.compute [i] -> ZoneGateRegistry.__init__ [i] -> ZoneGateRegistry.register [i]
- Called from: engines.ml_gaussian_engine:MLGaussianEngine.compute
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:GaussianScorer.__init__  (src/core/model_registry.py:739-748)
  739|     def __init__(self, params: dict, version: Optional[str] = None) -> None:
  740|         self.version       = version
  741|         self._n_features   = int(params["n_features"])
  742|         self._n_classes    = int(params["n_classes"])
  743|         self._priors       = params["class_priors"]
  744|         self._means        = params["means"]
  745|         self._vars         = params["vars"]
  746|         self._rr_weights   = params["rr_weights"]
  747|         self._scaler_mean  = params["scaler_mean"]
  748|         self._scaler_std   = params["scaler_std"]

### core.model_registry:GaussianScorer.compute  (src/core/model_registry.py:779-801)
  779|     def compute(self, features, candle_idx, direction: str = "long"):
  780|         if not features:
  781|             return None
  782|         try:
  783|             from features.feature_pipeline import build_feature_vector as _b
  784|             from features.feature_schema import CANONICAL_FEATURE_ORDER as _CFO
  785|             x  = _b(features)
  786|             if direction == "short":
  787|                 x = _mirror_features_for_short(x, _CFO)
  788|             p  = self._predict_proba(self._scale(x))
  789|             er = sum(w * q for w, q in zip(self._rr_weights, p))
  790|             sc = min(1.0, max(0.0, er / (max(self._rr_weights) or 1.0)))
  791|             return {
  792|                 "score":       round(sc, 4),
  793|                 "p_win":       round(p[2] + p[3], 4),
  794|                 "p_loss":      round(p[0], 4),
  795|                 "p_weak":      round(p[1], 4),
  796|                 "p_mid":       round(p[2], 4),
  797|                 "p_strong":    round(p[3], 4),
  798|                 "expected_rr": round(er, 4),
  799|             }
  800|         except Exception:
  801|             return None

### core.model_registry:_mirror_features_for_short  (src/core/model_registry.py:715-727)
  715| def _mirror_features_for_short(x: list, feature_order) -> list:
  716|     """Mirror a 35-dim feature vector from short perspective to long perspective."""
  717|     idx = {name: i for i, name in enumerate(feature_order)}
  718|     result = list(x)
  719|     for fname in _GMIRROR_NEGATE:
  720|         i = idx.get(fname)
  721|         if i is not None:
  722|             result[i] = -result[i]
  723|     for fa, fb in _GMIRROR_SWAP:
  724|         ia, ib = idx.get(fa), idx.get(fb)
  725|         if ia is not None and ib is not None:
  726|             result[ia], result[ib] = result[ib], result[ia]
  727|     return result

### core.model_registry:GaussianScorer._predict_proba  (src/core/model_registry.py:766-777)
  766|     def _predict_proba(self, xs):
  767|         lp = []
  768|         for c in range(self._n_classes):
  769|             v = _math.log(self._priors[c] + 1e-300)
  770|             for f in range(self._n_features):
  771|                 mu, va = self._means[c][f], self._vars[c][f]
  772|                 v -= 0.5 * _math.log(2 * _math.pi * va) + (xs[f] - mu) ** 2 / (2 * va)
  773|             lp.append(v)
  774|         mx = max(lp)
  775|         ex = [_math.exp(v - mx) for v in lp]
  776|         t  = sum(ex)
  777|         return [e / t for e in ex]

### core.model_registry:ZoneGateRegistry.register  (src/core/model_registry.py:893-917)
  893|     def register(
  894|         self,
  895|         version: str,
  896|         model_file: str,
  897|         n_zones: int,
  898|         n_clusters_requested: int,
  899|         feature_order: list,
  900|     ) -> dict:
  901|         reg = self._load()
  902|         if version in reg:
  903|             log.warning("ZoneGate version %s already registered — skipping", version)
  904|             return reg[version]
  905|         entry = {
  906|             "version":              version,
  907|             "model_file":           model_file,
  908|             "n_zones":              n_zones,
  909|             "n_clusters_requested": n_clusters_requested,
  910|             "feature_order":        feature_order,
  911|             "trained_at":           time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  912|             "active":               False,
  913|         }
  914|         reg[version] = entry
  915|         self._save(reg)
  916|         log.info("ZoneGateRegistry | registered %s (%d zones)", version, n_zones)
  917|         return entry
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:build_feature_vector  src/features/feature_pipeline.py:407  `def build_feature_vector(features: dict) -> list:`  - Convert a canonical feature dict to a deterministically-ordered list.
- core.model_registry:ZoneGateRegistry._load  src/core/model_registry.py:880  `def _load(self) -> dict:`
- core.model_registry:ZoneGateRegistry._save  src/core/model_registry.py:889  `def _save(self, reg: dict) -> None:`
TRIVIAL (omitted, <= 4 lines): GaussianScorer._scale, NoOpScorer.compute, ZoneGateRegistry.__init__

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


============================== PACKET A-0097 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0097 (tier A) - root core.model_registry:ZoneGateRegistry.promote
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ZoneGateRegistry.promote -> ZoneGateRegistry._save -> ZoneGateRegistry.get_active [i] -> ZoneGateRegistry._load -> ZoneGateRegistry.get_active_entry [i] -> ZoneGateRegistry.list_versions [i] -> RRModelRegistry.__init__ [i]
- Called from: core.model_registry:ZoneGateRegistry.register
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:ZoneGateRegistry.promote  (src/core/model_registry.py:919-931)
  919|     def promote(self, version: str) -> tuple[bool, str]:
  920|         lock_path = self.reg_path.with_suffix(".lock")
  921|         with _PROMOTE_LOCK, _file_lock(lock_path):
  922|             reg = self._load()
  923|             if version not in reg:
  924|                 return False, f"ZoneGate version {version} not in registry"
  925|             for k in reg:
  926|                 reg[k]["active"] = False
  927|             reg[version]["active"] = True
  928|             self._save(reg)
  929|             reason = f"ZoneGate promoted: {version}"
  930|             log.info(reason)
  931|             return True, reason

### core.model_registry:ZoneGateRegistry.get_active  (src/core/model_registry.py:933-938)
  933|     def get_active(self) -> Optional[str]:
  934|         reg = self._load()
  935|         for v, entry in reg.items():
  936|             if entry.get("active", False):
  937|                 return v
  938|         return None

### core.model_registry:ZoneGateRegistry._load  (src/core/model_registry.py:880-887)
  880|     def _load(self) -> dict:
  881|         if not self.reg_path.exists():
  882|             return {}
  883|         try:
  884|             return json.loads(self.reg_path.read_text(encoding="utf-8"))
  885|         except Exception as e:
  886|             log.warning("ZoneGateRegistry load failed: %s", e)
  887|             return {}

### core.model_registry:ZoneGateRegistry.get_active_entry  (src/core/model_registry.py:940-945)
  940|     def get_active_entry(self) -> Optional[dict]:
  941|         reg = self._load()
  942|         for entry in reg.values():
  943|             if entry.get("active", False):
  944|                 return entry
  945|         return None
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:_file_lock  src/core/model_registry.py:51  `def _file_lock(lock_path: Path, timeout: float = 5.0):`  - Cross-process exclusive lock via O_CREAT|O_EXCL atomic file creation.
- core.model_registry:_assert_single_active  src/core/model_registry.py:98  `def _assert_single_active(reg: dict, active_key: str = "promoted") -> None:`  - GOV-3 invariant: at most one entry may have active_key=True.
- core.model_registry:_save_atomic  src/core/model_registry.py:86  `def _save_atomic(path: Path, data: dict) -> None:`  - Atomic JSON write: serialise to a .tmp sibling then os.replace().
TRIVIAL (omitted, <= 4 lines): ZoneGateRegistry._save, ZoneGateRegistry.list_versions, RRModelRegistry.__init__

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

