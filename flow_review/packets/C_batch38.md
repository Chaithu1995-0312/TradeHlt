
============================== PACKET C-0130 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0130 (tier C) - root monitoring.health_checker:HealthChecker.collect_status
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HealthChecker.collect_status -> _collect_status -> _now_iso -> KillSwitch.trip_reason [i] -> KillSwitch.daily_loss_inr [i] -> KillSwitch.weekly_loss_inr [i]
- Called from: monitoring.health_checker:_Handler.do_GET, runtime.live_engine_hook:HookedLiveEngine.process, runtime.live_engine_hook:register_trade_outcome, uat.uat_runner:UATRunner.run_area_6

CODE (only these functions are under review; STUBS are context only)
### monitoring.health_checker:_collect_status  (src/monitoring/health_checker.py:53-122)
   53| def _collect_status() -> dict:
   54|     """Build the status payload. Never raises — errors are reported in-payload."""
   55|     status: dict = {
   56|         "ts":          _now_iso(),
   57|         "service":     "tradelatest",
   58|         "overall":     "ok",
   59|         "components":  {},
   60|     }
   61| 
   62|     # Production config version
   63|     try:
   64|         from config_layer.production_config import get_prod_metadata  # type: ignore
   65|         meta = get_prod_metadata()
   66|         status["components"]["config"] = {
   67|             "version": meta.get("version", "unknown"),
   68|             "hash":    (meta.get("config_hash") or "")[:16],
   69|             "status":  "ok",
   70|         }
   71|     except Exception as exc:
   72|         status["components"]["config"] = {"status": "error", "detail": str(exc)}
   73|         status["overall"] = "degraded"
   74| 
   75|     # Kill switch
   76|     try:
   77|         from uat.kill_switch import KillSwitch  # type: ignore
   78|         ks = KillSwitch.from_prod_config()
   79|         tripped = ks.is_tripped()
   80|         status["components"]["kill_switch"] = {
   81|             "tripped":         tripped,
   82|             "trip_reason":     ks.trip_reason(),
   83|             "daily_loss_inr":  round(ks.daily_loss_inr(), 2),
   84|             "weekly_loss_inr": round(ks.weekly_loss_inr(), 2),
   85|             "status":          "tripped" if tripped else "ok",
   86|         }
   87|         if tripped:
   88|             status["overall"] = "halted"
   89|     except Exception as exc:
   90|         status["components"]["kill_switch"] = {"status": "unavailable", "detail": str(exc)}
   91| 
   92|     # Strategy orchestrator importability
   93|     try:
   94|         from strategies.strategy_orchestrator import StrategyOrchestrator  # type: ignore
   95|         status["components"]["orchestrator"] = {"status": "ok", "strategies": 10}
   96|     except Exception as exc:
   97|         status["components"]["orchestrator"] = {"status": "unavailable", "detail": str(exc)}
   98|         status["overall"] = "degraded"
   99| 
  100|     # Telegram bridge
  101|     try:
  102|         from live.telegram_bridge import TelegramBridge  # type: ignore
  103|         tg = TelegramBridge.from_prod_config()
  104|         status["components"]["telegram"] = {
  105|             "configured": tg.is_configured(),
  106|             "status":     "ok",
  107|         }
  108|     except Exception as exc:
  109|         status["components"]["telegram"] = {"status": "unavailable", "detail": str(exc)}
  110| 
  111|     # MT5 bridge
  112|     try:
  113|         from live.mt5_bridge import MT5Bridge  # type: ignore
  114|         mt5 = MT5Bridge.from_prod_config()
  115|         status["components"]["mt5"] = {
  116|             "dry_run": mt5._dry_run,
  117|             "status":  "ok",
  118|         }
  119|     except Exception as exc:
  120|         status["components"]["mt5"] = {"status": "unavailable", "detail": str(exc)}
  121| 
  122|     return status
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- live.telegram_bridge:TelegramBridge.is_configured  src/live/telegram_bridge.py:228  `def is_configured(self) -> bool:`
TRIVIAL (omitted, <= 4 lines): HealthChecker.collect_status, _now_iso, KillSwitch.trip_reason, KillSwitch.daily_loss_inr, KillSwitch.weekly_loss_inr

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.is_tripped[2]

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


============================== PACKET C-0181 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0181 (tier C) - root search.regime_weight_searcher:RegimeWeightSearcher.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RegimeWeightSearcher.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### search.regime_weight_searcher:RegimeWeightSearcher.__init__  (src/search/regime_weight_searcher.py:37-44)
   37|     def __init__(self, base_config, csv_paths, llama_gate, backtest_runner, evaluator):
   38|         self.base_config = base_config
   39|         self.csv_paths = csv_paths
   40|         self.llama_gate = llama_gate
   41|         self.backtest_runner = backtest_runner
   42|         self.evaluator = evaluator
   43|         
   44|         self.regimes = ["RANGING", "TRENDING", "HIGH_VOLATILITY"]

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


============================== PACKET C-0182 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0182 (tier C) - root search.regime_weight_searcher:RegimeWeightSearcher.run
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RegimeWeightSearcher.run -> RegimeWeightSearcher._search_regime -> RegimeWeightSearcher._build_trade_summary -> RegimeWeightSearcher._suggest_candidates -> RegimeWeightSearcher._mutate_config -> RegimeWeightSearcher._write_log_entry -> RegimeWeightSearcher._analyse_results
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### search.regime_weight_searcher:RegimeWeightSearcher.run  (src/search/regime_weight_searcher.py:46-67)
   46|     def run(self, regimes: Optional[List[str]] = None) -> List[RegimeSearchResult]:
   47|         """
   48|         Run weight search for specified regimes.
   49|         
   50|         Parameters
   51|         ----------
   52|         regimes : list of regimes to search, defaults to all 3
   53|         
   54|         Returns
   55|         -------
   56|         list of RegimeSearchResult per regime
   57|         """
   58|         target_regimes = regimes if regimes is not None else self.regimes
   59|         results = []
   60|         
   61|         for regime in target_regimes:
   62|             logger.info(f"Starting weight search for regime: {regime}")
   63|             result = self._search_regime(regime)
   64|             results.append(result)
   65|             logger.info(f"Completed search for {regime}: improvement {result.improvement_pct:.2f}%")
   66|             
   67|         return results

### search.regime_weight_searcher:RegimeWeightSearcher._search_regime  (src/search/regime_weight_searcher.py:69-212)
   69|     def _search_regime(self, regime: str, trades: Optional[List[Dict]] = None) -> RegimeSearchResult:
   70|         """
   71|         Execute full search loop for a single regime.
   72|         
   73|         Parameters
   74|         ----------
   75|         regime : regime to optimize
   76|         trades : optional pre-loaded trade list, falls back to TradeLogger if None
   77|         """
   78|         timestamp = datetime.utcnow().isoformat()
   79|         
   80|         # Load and filter trades
   81|         if trades is None:
   82|             trades = TradeLogger.from_prod_config().load_all()
   83|             
   84|         regime_trades = [t for t in trades if t.get("regime") == regime]
   85|         
   86|         if len(regime_trades) < 0:
   87|             logger.warning(f"Insufficient trades for {regime}: {len(regime_trades)} < 30. Returning baseline.")
   88|             baseline_candidate = RegimeWeightCandidate(
   89|                 regime=regime,
   90|                 fusion_weights={"crt": 0.40, "ema_momentum_kernel": 0.30, "feature_cluster_similarity": 0.20, "candle_commitment": 0.10},
   91|                 bitnet_threshold=0.50,
   92|                 rationale=f"Insufficient trade data ({len(regime_trades)} samples)",
   93|                 source="deterministic_fallback"
   94|             )
   95|             return RegimeSearchResult(
   96|                 regime=regime,
   97|                 best_candidate=baseline_candidate,
   98|                 baseline_score=0.0,
   99|                 best_score=0.0,
  100|                 improvement_pct=0.0,
  101|                 candidates_tested=0,
  102|                 candidates_accepted=0,
  103|                 insights="Insufficient data for regime search",
  104|                 timestamp=timestamp
  105|             )
  106|             
  107|         # Build trade summary for LLM
  108|         trade_summary = self._build_trade_summary(regime_trades, regime)
  109|         
  110|         # Get candidate suggestions from LLM
  111|         candidates = self._suggest_candidates(regime, trade_summary)
  112|         
  113|         # Run baseline first
  114|         baseline_result = self.backtest_runner.run(
  115|             self.base_config, 
  116|             regime_filter=regime
  117|         )
  118|         baseline_score = self.evaluator.score(baseline_result)
  119|         
  120|         accepted = []
  121|         rejected = []
  122|         
  123|         # Test each candidate
  124|         for candidate in candidates:
  125|             test_config = self._mutate_config(self.base_config, candidate)
  126|             
  127|             try:
  128|                 test_result = self.backtest_runner.run(
  129|                     test_config,
  130|                     regime_filter=regime
  131|                 )
  132|                 test_score = self.evaluator.score(test_result)
  133|                 
  134|                 # Handle negative baseline PnL correctly
  135|                 if baseline_result["pnl"] <= 0:
  136|                     # Baseline is unprofitable - any improvement is acceptable
  137|                     pnl_ratio = 1.0 if test_result["pnl"] >= baseline_result["pnl"] else 0.0
  138|                 else:
  139|                     pnl_ratio = test_result["pnl"] / baseline_result["pnl"]
  140|                 drawdown_ratio = test_result["max_drawdown"] / max(baseline_result["max_drawdown"], 1e-9)
  141|                 
  142|                 # Apply guardrails
  143|                 status = "accepted"
  144|                 reason = ""
  145|                 
  146|                 if pnl_ratio < MIN_PNL_RATIO:
  147|                     status = "rejected_pnl"
  148|                     reason = f"PnL ratio {pnl_ratio:.3f} < {MIN_PNL_RATIO}"
  149|                 elif drawdown_ratio > MAX_DRAWDOWN_RATIO:
  150|                     status = "rejected_drawdown"
  151|                     reason = f"Drawdown ratio {drawdown_ratio:.3f} > {MAX_DRAWDOWN_RATIO}"
  152|                 
  153|                 record = {
  154|                     "timestamp": timestamp,
  155|                     "regime": regime,
  156|                     "candidate": {
  157|                         "fusion_weights": candidate.fusion_weights,
  158|                         "bitnet_threshold": candidate.bitnet_threshold,
  159|                         "rationale": candidate.rationale,
  160|                         "source": candidate.source
  161|                     },
  162|                     "score": round(test_score, 6),
  163|                     "pnl_ratio": round(pnl_ratio, 6),
  164|                     "drawdown_ratio": round(drawdown_ratio, 6),
  165|                     "trade_count": test_result.get("total_trades", 0),
  166|                     "status": status,
  167|                     "reason": reason
  168|                 }
  169|                 
  170|                 self._write_log_entry(record)
  171|                 
  172|                 if status == "accepted":
  173|                     accepted.append({**record, "candidate_obj": candidate})
  174|                 else:
  175|                     rejected.append(record)
  176|                     
  177|             except Exception as e:
  178|                 logger.error(f"Failed to test candidate for {regime}: {e}")
  179|                 continue
  180|         
  181|         # Get LLM analysis of results
  182|         insights = self._analyse_results(regime, accepted, rejected)
  183|         
  184|         # Select best candidate
  185|         if accepted:
  186|             best = max(accepted, key=lambda x: x["score"])
  187|             best_candidate = best["candidate_obj"]
  188|             best_score = best["score"]
  189|             improvement_pct = ((best_score / baseline_score) - 1.0) * 100.0
  190|         else:
  191|             # Fallback to baseline
  192|             best_candidate = RegimeWeightCandidate(
  193|                 regime=regime,
  194|                 fusion_weights={"crt": 0.40, "ema_momentum_kernel": 0.30, "feature_cluster_similarity": 0.20, "candle_commitment": 0.10},
  195|                 bitnet_threshold=0.50,
  196|                 rationale="No candidates passed guardrails",
  197|                 source="deterministic_fallback"
  198|             )
  199|             best_score = baseline_score
  200|             improvement_pct = 0.0
  201|             
  202|         return RegimeSearchResult(
  203|             regime=regime,
  204|             best_candidate=best_candidate,
  205|             baseline_score=round(baseline_score, 6),
  206|             best_score=round(best_score, 6),
  207|             improvement_pct=round(improvement_pct, 4),
  208|             candidates_tested=len(candidates),
  209|             candidates_accepted=len(accepted),
  210|             insights=insights,
  211|             timestamp=timestamp
  212|         )

### search.regime_weight_searcher:RegimeWeightSearcher._build_trade_summary  (src/search/regime_weight_searcher.py:214-247)
  214|     def _build_trade_summary(self, trades: List[Dict], regime: str) -> Dict[str, Any]:
  215|         """Compute trade summary statistics for LLM suggestion."""
  216|         total_trades = len(trades)
  217|         wins = sum(1 for t in trades if t.get("pnl", 0.0) > 0.0)
  218|         win_rate = wins / total_trades if total_trades > 0 else 0.0
  219|         
  220|         avg_pnl = sum(t.get("pnl", 0.0) for t in trades) / total_trades if total_trades > 0 else 0.0
  221|         avg_drawdown = sum(t.get("max_drawdown", 0.0) for t in trades) / total_trades if total_trades > 0 else 0.0
  222|         
  223|         # Loss cluster detection
  224|         loss_clusters = []
  225|         zone_scores = [t.get("engine_scores", {}).get("feature_cluster_similarity", 0.0) for t in trades]
  226|         if sum(1 for s in zone_scores if s < 0.4) > total_trades * 0.4:
  227|             loss_clusters.append("low_zone")
  228|             
  229|         conf_scores = [t.get("engine_scores", {}).get("crt", 0.0) for t in trades]
  230|         if sum(1 for s in conf_scores if s < 0.45) > total_trades * 0.4:
  231|             loss_clusters.append("low_confidence")
  232|             
  233|         # Engine performance averages
  234|         engine_score_averages = {}
  235|         for engine in ("crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment"):
  236|             scores = [t.get("engine_scores", {}).get(engine, 0.0) for t in trades]
  237|             engine_score_averages[engine] = sum(scores) / len(scores) if scores else 0.5
  238|             
  239|         return {
  240|             "regime": regime,
  241|             "total_trades": total_trades,
  242|             "win_rate": round(win_rate, 4),
  243|             "avg_pnl": round(avg_pnl, 6),
  244|             "avg_drawdown": round(avg_drawdown, 4),
  245|             "loss_clusters": loss_clusters,
  246|             "engine_score_averages": {k: round(v, 4) for k, v in engine_score_averages.items()}
  247|         }

### search.regime_weight_searcher:RegimeWeightSearcher._suggest_candidates  (src/search/regime_weight_searcher.py:249-332)
  249|     def _suggest_candidates(self, regime: str, trade_summary: Dict) -> List[RegimeWeightCandidate]:
  250|         """Get weight candidates from LLM with validation and fallbacks."""
  251|         prompt = f"""
  252| You are a quantitative trading system optimizer. Analyze the following regime performance data
  253| and suggest up to 3 candidate fusion weight configurations and BitNet thresholds.
  254| 
  255| Return ONLY valid JSON, no preamble, no explanations.
  256| 
  257| Input data:
  258| {json.dumps(trade_summary, indent=2)}
  259| 
  260| Return format:
  261| {{
  262|   "candidates": [
  263|     {{
  264|       "fusion_weights": {{"crt": 0.30, "ema_momentum_kernel": 0.25, "feature_cluster_similarity": 0.35, "candle_commitment": 0.10}},
  265|       "bitnet_threshold": 0.45,
  266|       "rationale": "1 sentence explanation for this candidate"
  267|     }}
  268|   ],
  269|   "search_region": "1 sentence summary of search direction"
  270| }}
  271| 
  272| Rules:
  273| - Maximum 3 candidates
  274| - Weights must be positive
  275| - Higher weights for engines that performed better in this regime
  276| - Lower bitnet threshold for low-confidence regimes, higher for clean signals
  277| """
  278| 
  279|         try:
  280|             response = llm_chat([
  281|                 {"role": "system", "content": prompt},
  282|             ], max_tokens=512, temperature=0.1)
  283|             
  284|             if not response or not response.strip():
  285|                 raise ValueError("Empty response from LLM")
  286|             
  287|             data = json.loads(response)
  288|             raw_candidates = data.get("candidates", [])[:3]
  289|             
  290|             validated = []
  291|             for rc in raw_candidates:
  292|                 # Clamp to PARAM_BOUNDS
  293|                 w_crt = max(PARAM_BOUNDS["fusion_weight_crt"][0], 
  294|                            min(PARAM_BOUNDS["fusion_weight_crt"][1], rc["fusion_weights"]["crt"]))
  295|                 w_gaussian = max(PARAM_BOUNDS["fusion_weight_ema_momentum_kernel"][0], 
  296|                                 min(PARAM_BOUNDS["fusion_weight_ema_momentum_kernel"][1], rc["fusion_weights"]["ema_momentum_kernel"]))
  297|                 w_zone = max(PARAM_BOUNDS["fusion_weight_zone"][0], 
  298|                             min(PARAM_BOUNDS["fusion_weight_zone"][1], rc["fusion_weights"]["feature_cluster_similarity"]))
  299|                 w_rr = max(PARAM_BOUNDS["fusion_weight_candle_commitment"][0], 
  300|                           min(PARAM_BOUNDS["fusion_weight_candle_commitment"][1], rc["fusion_weights"]["candle_commitment"]))
  301|                 
  302|                 # Renormalize after clamping
  303|                 total = w_crt + w_gaussian + w_zone + w_rr
  304|                 w_crt /= total
  305|                 w_gaussian /= total
  306|                 w_zone /= total
  307|                 w_rr /= total
  308|                 
  309|                 bitnet = max(PARAM_BOUNDS["bitnet_threshold"][0],
  310|                             min(PARAM_BOUNDS["bitnet_threshold"][1], rc["bitnet_threshold"]))
  311|                 
  312|                 validated.append(RegimeWeightCandidate(
  313|                     regime=regime,
  314|                     fusion_weights={"crt": w_crt, "ema_momentum_kernel": w_gaussian, "feature_cluster_similarity": w_zone, "candle_commitment": w_rr},
  315|                     bitnet_threshold=bitnet,
  316|                     rationale=rc.get("rationale", ""),
  317|                     source="llm_suggested"
  318|                 ))
  319|                 
  320|             return validated
  321|             
  322|         except Exception as e:
  323|             logger.warning(f"Failed to get LLM candidates for {regime}: {e}. Using fallback.")
  324|             return [
  325|                 RegimeWeightCandidate(
  326|                     regime=regime,
  327|                     fusion_weights={"crt": 0.25, "ema_momentum_kernel": 0.25, "feature_cluster_similarity": 0.25, "candle_commitment": 0.25},
  328|                     bitnet_threshold=0.50,
  329|                     rationale="LLM suggestion failed - equal weight fallback",
  330|                     source="deterministic_fallback"
  331|                 )
  332|             ]

### search.regime_weight_searcher:RegimeWeightSearcher._mutate_config  (src/search/regime_weight_searcher.py:373-390)
  373|     def _mutate_config(self, base_config: Dict, candidate: RegimeWeightCandidate) -> Dict:
  374|         """Create mutated config copy with candidate weights applied. Never modifies original."""
  375|         config = copy.deepcopy(base_config)
  376|         
  377|         if "fusion_engine" not in config:
  378|             config["fusion_engine"] = {}
  379|             
  380|         config["fusion_engine"]["weight_crt"] = candidate.fusion_weights["crt"]
  381|         config["fusion_engine"]["weight_ema_momentum_kernel"] = candidate.fusion_weights["ema_momentum_kernel"]
  382|         config["fusion_engine"]["weight_feature_cluster_similarity"] = candidate.fusion_weights["feature_cluster_similarity"]
  383|         config["fusion_engine"]["weight_candle_commitment"] = candidate.fusion_weights["candle_commitment"]
  384|         
  385|         if "bitnet" not in config:
  386|             config["bitnet"] = {}
  387|             
  388|         config["bitnet"]["threshold"] = candidate.bitnet_threshold
  389|         
  390|         return config

### search.regime_weight_searcher:RegimeWeightSearcher._analyse_results  (src/search/regime_weight_searcher.py:334-371)
  334|     def _analyse_results(self, regime: str, accepted: List[Dict], rejected: List[Dict]) -> str:
  335|         """Get LLM pattern analysis of test results."""
  336|         prompt = f"""
  337| Analyze the following regime weight test results for {regime} regime.
  338| Return ONLY valid JSON.
  339| 
  340| Accepted candidates:
  341| {json.dumps([{k:v for k,v in r.items() if k != "candidate_obj"} for r in accepted], indent=2)}
  342| 
  343| Rejected candidates:
  344| {json.dumps(rejected, indent=2)}
  345| 
  346| Return format:
  347| {{
  348|   "pattern": "What pattern did you observe?",
  349|   "key_finding": "Most important single finding",
  350|   "recommended_direction": "What to try next?",
  351|   "confidence": "high | medium | low"
  352| }}
  353| """
  354|         try:
  355|             response = llm_chat([
  356|                 {"role": "system", "content": prompt},
  357|             ], max_tokens=256, temperature=0.1)
  358|             
  359|             if not response or not response.strip():
  360|                 raise ValueError("Empty response from LLM")
  361|             
  362|             data = json.loads(response)
  363|             return json.dumps(data)
  364|         except Exception as e:
  365|             logger.warning(f"Failed to get analysis for {regime}: {e}")
  366|             return json.dumps({
  367|                 "pattern": "insufficient data",
  368|                 "key_finding": "",
  369|                 "recommended_direction": "use deterministic baseline",
  370|                 "confidence": "low"
  371|             })
STUBS (callees outside this flow - signature + first docstring line only)
- journal.trade_logger:TradeLogger.load_all  src/journal/trade_logger.py:101  `def load_all(self) -> list:`  - Load all TradeRecord dicts from the log file.
- config_layer.llm_inference_client:llm_chat  src/config_layer/llm_inference_client.py:185  `def llm_chat(`  - Multi-turn chat with the local inference server, with Groq fallback.
TRIVIAL (omitted, <= 4 lines): RegimeWeightSearcher._write_log_entry

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], expansion.policy_schema.RegimeSearchResult, expansion.policy_schema.RegimeWeightCandidate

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


============================== PACKET C-0115 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0115 (tier C) - root feedback.ai_feedback:AIFeedback.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AIFeedback.__init__ -> AIFeedback.generate [i] -> AIFeedback._rule_based_feedback
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### feedback.ai_feedback:AIFeedback.__init__  (src/feedback/ai_feedback.py:47-55)
   47|     def __init__(self, llm_fn=None, min_trades: int = _MIN_TRADES):
   48|         """
   49|         Args:
   50|             llm_fn: callable(prompt: str) → str (JSON response)
   51|                     If None, returns empty suggestions (no LLM available).
   52|             min_trades: minimum trade count before feedback is generated.
   53|         """
   54|         self._llm_fn = llm_fn
   55|         self.min_trades = min_trades

### feedback.ai_feedback:AIFeedback.generate  (src/feedback/ai_feedback.py:57-101)
   57|     def generate(
   58|         self,
   59|         analytics_summary: dict,
   60|         loss_clusters: dict,
   61|         trade_count: int,
   62|     ) -> dict:
   63|         """
   64|         Generate feedback suggestions from analytics.
   65| 
   66|         Args:
   67|             analytics_summary: dict from PerformanceAnalyzer.compute()
   68|             loss_clusters: dict from TradeClustering.cluster_losses()
   69|             trade_count: total number of trades
   70| 
   71|         Returns:
   72|             {"insights": [...], "suggestions": [...], "skipped": bool}
   73|         """
   74|         if trade_count < self.min_trades:
   75|             log.info(
   76|                 "AIFeedback: skipping — insufficient trades (%d < %d)",
   77|                 trade_count, self.min_trades,
   78|             )
   79|             return {"insights": [], "suggestions": [], "skipped": True, "reason": "insufficient_trades"}
   80| 
   81|         if self._llm_fn is None:
   82|             log.info("AIFeedback: no LLM available — returning rule-based suggestions")
   83|             return self._rule_based_feedback(analytics_summary, loss_clusters)
   84| 
   85|         prompt = _PROMPT_TEMPLATE.format(
   86|             summary=json.dumps(analytics_summary, indent=2),
   87|             clusters=json.dumps({k: len(v) for k, v in loss_clusters.items()}, indent=2),
   88|         )
   89| 
   90|         try:
   91|             raw = self._llm_fn(prompt)
   92|             result = json.loads(raw)
   93|             log.info(
   94|                 "AIFeedback: generated %d insights, %d suggestions",
   95|                 len(result.get("insights", [])), len(result.get("suggestions", [])),
   96|             )
   97|             result["skipped"] = False
   98|             return result
   99|         except Exception as exc:
  100|             log.warning("AIFeedback: LLM call failed (%s) — falling back to rule-based", exc)
  101|             return self._rule_based_feedback(analytics_summary, loss_clusters)

### feedback.ai_feedback:AIFeedback._rule_based_feedback  (src/feedback/ai_feedback.py:103-127)
  103|     def _rule_based_feedback(self, summary: dict, clusters: dict) -> dict:
  104|         """Deterministic rule-based fallback when LLM unavailable."""
  105|         insights = []
  106|         suggestions = []
  107| 
  108|         win_rate = summary.get("win_rate", 0.0)
  109|         expectancy = summary.get("expectancy", 0.0)
  110| 
  111|         if win_rate < 0.40:
  112|             insights.append("Win rate below 40% — consider tightening entry filters")
  113|             suggestions.append({"param": "fusion_min_score", "change": "+0.05", "reason": "low win rate"})
  114| 
  115|         if expectancy < 0:
  116|             insights.append("Negative expectancy — review RR ratio targets")
  117|             suggestions.append({"param": "min_rr_ratio", "change": "+0.2", "reason": "negative expectancy"})
  118| 
  119|         if "low_zone" in clusters:
  120|             insights.append("Losses concentrated in low zone quality trades")
  121|             suggestions.append({"param": "zone_gate_threshold", "change": "+0.05", "reason": "high loss rate in low zone"})
  122| 
  123|         if "low_rr" in clusters:
  124|             insights.append("Low RR trades underperform — raise minimum RR")
  125|             suggestions.append({"param": "min_rr_ratio", "change": "+0.2", "reason": "high loss rate in low RR trades"})
  126| 
  127|         return {"insights": insights, "suggestions": suggestions, "skipped": False}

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

