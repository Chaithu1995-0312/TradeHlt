
============================== PACKET A-0245 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0245 (tier A) - root regime.config_router:ConfigRouter.select_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ConfigRouter.select_config -> ConfigRouter._find_config_file -> ConfigRouter.get_map [i] -> ConfigRouter.get_bitnet_threshold [i] -> ConfigRouter.update_regime_weights [i] -> ConfigRouter.save_map [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### regime.config_router:ConfigRouter.select_config  (src/regime/config_router.py:97-128)
   97|     def select_config(self, regime: str, config_dir: str) -> Optional[dict]:
   98|         """
   99|         Resolve regime to a loaded config dict from disk.
  100| 
  101|         Args:
  102|             regime: e.g. "TRENDING"
  103|             config_dir: directory containing {version}_{profile}.json files
  104| 
  105|         Returns:
  106|             Config dict or None if file not found.
  107|         """
  108|         profile = self.select_profile(regime)
  109|         config_path = self._find_config_file(config_dir, profile)
  110| 
  111|         if config_path is None:
  112|             log.warning(
  113|                 "ConfigRouter: no config file found for profile=%s in %s",
  114|                 profile, config_dir,
  115|             )
  116|             return None
  117| 
  118|         try:
  119|             with open(config_path, encoding="utf-8") as f:
  120|                 cfg = json.load(f)
  121|             log.info(
  122|                 "ConfigRouter: loaded config profile=%s from %s",
  123|                 profile, config_path,
  124|             )
  125|             return cfg
  126|         except Exception as exc:
  127|             log.warning("ConfigRouter: failed to load %s: %s", config_path, exc)
  128|             return None

### regime.config_router:ConfigRouter._find_config_file  (src/regime/config_router.py:204-222)
  204|     def _find_config_file(self, config_dir: str, profile: str) -> Optional[Path]:
  205|         """
  206|         Find a config file matching the profile in config_dir.
  207| 
  208|         Looks for files containing the profile name (case-insensitive):
  209|           e.g. v1_balanced.json, v1_multi_2026_03_BALANCED.json
  210|         """
  211|         base = Path(config_dir)
  212|         if not base.exists():
  213|             return None
  214| 
  215|         profile_lower = profile.lower()
  216|         candidates = sorted(base.glob("*.json"))
  217| 
  218|         for p in candidates:
  219|             if profile_lower in p.stem.lower():
  220|                 return p
  221| 
  222|         return None

### regime.config_router:ConfigRouter.get_bitnet_threshold  (src/regime/config_router.py:164-172)
  164|     def get_bitnet_threshold(self, regime: str) -> float:
  165|         """
  166|         Get optimized BitNet threshold for current regime.
  167|         Falls back to 0.50 default if no regime map entry exists.
  168|         """
  169|         if "bitnet_thresholds" not in self._map:
  170|             return DEFAULT_BITNET_THRESHOLD
  171|             
  172|         return self._map["bitnet_thresholds"].get(regime, DEFAULT_BITNET_THRESHOLD)

### regime.config_router:ConfigRouter.update_regime_weights  (src/regime/config_router.py:174-190)
  174|     def update_regime_weights(self, search_results: list) -> None:
  175|         """
  176|         Update regime map with optimized weights from RegimeSearchResult objects.
  177|         
  178|         Parameters
  179|         ----------
  180|         search_results : list of RegimeSearchResult objects from weight searcher
  181|         """
  182|         if "fusion_weights" not in self._map:
  183|             self._map["fusion_weights"] = {}
  184|         if "bitnet_thresholds" not in self._map:
  185|             self._map["bitnet_thresholds"] = {}
  186|             
  187|         for res in search_results:
  188|             self._map["fusion_weights"][res.regime] = res.best_candidate.fusion_weights
  189|             self._map["bitnet_thresholds"][res.regime] = res.best_candidate.bitnet_threshold
  190|             log.info("Updated weights for %s: improvement %.2f%%", res.regime, res.improvement_pct)

### regime.config_router:ConfigRouter.save_map  (src/regime/config_router.py:192-202)
  192|     def save_map(self, map_path: Optional[str] = None) -> None:
  193|         """
  194|         Save current regime map including optimized weights to disk.
  195|         """
  196|         path = Path(map_path) if map_path else _DEFAULT_MAP_PATH
  197|         path.parent.mkdir(exist_ok=True)
  198|         
  199|         with open(path, "w", encoding="utf-8") as f:
  200|             json.dump(self._map, f, indent=2)
  201|             
  202|         log.info("Saved regime map to %s", path)
STUBS (callees outside this flow - signature + first docstring line only)
- regime.config_router:ConfigRouter.select_profile  src/regime/config_router.py:83  `def select_profile(self, regime: str) -> str:`  - Map regime to config profile name.
TRIVIAL (omitted, <= 4 lines): ConfigRouter.get_map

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


============================== PACKET A-0247 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0247 (tier A) - root regime.market_state_cluster_engine:MarketStateClusterEngine.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MarketStateClusterEngine.__init__
- Called from: cognitive.cognitive_bus:CognitiveBus._ensure_engines, scripts.research.phase0_economic_edge_diagnosis:diagnose_instrument

CODE (only these functions are under review; STUBS are context only)
### regime.market_state_cluster_engine:MarketStateClusterEngine.__init__  (src/regime/market_state_cluster_engine.py:102-111)
  102|     def __init__(
  103|         self,
  104|         min_cluster_samples: int = 5,
  105|         cooldown_bars: int = _DEFAULT_COOLDOWN_BARS,
  106|     ):
  107|         self._min_samples    = min_cluster_samples
  108|         self._cooldown       = cooldown_bars
  109|         self._last_regime    = TRANSITIONAL_CHAOS
  110|         self._bars_since_change = 0
  111|         self._persistence_count = 0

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


============================== PACKET A-0248 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0248 (tier A) - root regime.market_state_cluster_engine:MarketStateClusterEngine.classify
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MarketStateClusterEngine.classify -> MarketStateClusterEngine._classify_inner -> MarketStateClusterEngine._score_trend_expansion -> MarketStateClusterEngine._score_range_trap -> MarketStateClusterEngine._score_liquidity_compression -> MarketStateClusterEngine._score_breakout_continuation -> MarketStateClusterEngine._score_volatile_reversal -> MarketStateClusterEngine._score_transitional_chaos
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### regime.market_state_cluster_engine:MarketStateClusterEngine.classify  (src/regime/market_state_cluster_engine.py:113-159)
  113|     def classify(
  114|         self,
  115|         features: dict,
  116|         cluster_stats: Optional[object] = None,    # ClusterStats from ReplayMemoryEngine
  117|         replay_features: Optional[dict] = None,    # from ReplayMemoryEngine.get_replay_features()
  118|     ) -> MarketStateOutput:
  119|         """
  120|         Classify market state from canonical features + cluster statistics.
  121| 
  122|         Parameters
  123|         ----------
  124|         features       : canonical feature dict. Required keys (no fallback):
  125|                          volatility_ratio, sweep_detected, double_sweep,
  126|                          break_of_structure, disp_strength, liquidity_distance,
  127|                          liquidity_pressure_score, volume_spike, atr,
  128|                          candles_since_sweep. A missing key raises
  129|                          ConfigKeyMissingError. retest_depth is not read.
  130|         cluster_stats  : ClusterStats object from ReplayMemoryEngine (optional).
  131|                          When None or under-sampled, the no-stats arm uses the
  132|                          neutral cluster statistics below.
  133|         replay_features: required when cluster_stats is present and n_samples
  134|                          clears the minimum. Keys: market_state_entropy,
  135|                          transition_probability.
  136| 
  137|         Returns
  138|         -------
  139|         MarketStateOutput. ConfigKeyMissingError is re-raised. Any other
  140|         exception still returns the fail-open transitional output.
  141|         """
  142|         try:
  143|             return self._classify_inner(features, cluster_stats, replay_features)
  144|         except ConfigKeyMissingError:
  145|             raise
  146|         except Exception as exc:
  147|             logger.warning(
  148|                 "MarketStateClusterEngine.classify() failed (fail-open): %s", exc
  149|             )
  150|             return MarketStateOutput(
  151|                 market_state       = TRANSITIONAL_CHAOS,
  152|                 cluster_id         = -1,
  153|                 cluster_confidence = 0.0,
  154|                 state_persistence  = 0.0,
  155|                 volatility_profile = "medium",
  156|                 liquidity_profile  = "normal",
  157|                 trap_probability   = 0.5,
  158|                 compression_score  = 0.0,
  159|             )

### regime.market_state_cluster_engine:MarketStateClusterEngine._classify_inner  (src/regime/market_state_cluster_engine.py:163-286)
  163|     def _classify_inner(
  164|         self,
  165|         features: dict,
  166|         cluster_stats: Optional[object],
  167|         replay_features: Optional[dict],
  168|     ) -> MarketStateOutput:
  169|         cluster_id = cluster_stats.cluster_id if cluster_stats is not None else -1
  170| 
  171|         if not isinstance(features, Mapping):
  172|             raise TypeError(
  173|                 f"MarketStateClusterEngine features must be a mapping, got {type(features).__name__}"
  174|             )
  175|         feat = require_all(
  176|             features, _FEATURE_KEYS,
  177|             section_name="features", consumer="MarketStateClusterEngine",
  178|         )
  179|         volatility_ratio     = float(feat["volatility_ratio"])
  180|         sweep_detected       = float(feat["sweep_detected"])
  181|         double_sweep         = float(feat["double_sweep"])
  182|         bos                  = float(feat["break_of_structure"])
  183|         disp_strength        = float(feat["disp_strength"])
  184|         liquidity_dist       = float(feat["liquidity_distance"])
  185|         liquidity_pressure   = float(feat["liquidity_pressure_score"])
  186|         vol_spike            = float(feat["volume_spike"])
  187|         atr                  = float(feat["atr"])
  188|         candles_since_sweep = float(feat["candles_since_sweep"])
  189| 
  190|         # ── Extract cluster/replay statistics ─────────────────────────────────
  191|         cs = cluster_stats
  192|         has_stats = cs is not None and cs.n_samples >= self._min_samples
  193| 
  194|         if has_stats:
  195|             hist_winrate    = float(cs.win_rate)
  196|             hist_mean_rr    = float(cs.mean_rr)
  197|             hist_std_rr     = float(cs.std_rr)
  198|             trap_freq       = float(cs.trap_frequency)
  199|             staleness       = float(cs.staleness_days)
  200|             cluster_conf    = min(1.0, cs.n_samples / 50.0)  # saturates at 50 samples
  201|             rf = require_all(
  202|                 replay_features if isinstance(replay_features, Mapping) else None,
  203|                 _REPLAY_KEYS,
  204|                 section_name="replay_features", consumer="MarketStateClusterEngine",
  205|             )
  206|             entropy         = float(rf["market_state_entropy"])
  207|             transition_prob = float(rf["transition_probability"])
  208|         else:
  209|             hist_winrate, hist_mean_rr, hist_std_rr = 0.5, 0.0, 1.0
  210|             trap_freq, staleness, entropy, transition_prob = 0.3, 0.0, 0.8, 0.3
  211|             cluster_conf = 0.0
  212| 
  213|         # ── Volatility profile ────────────────────────────────────────────────
  214|         if volatility_ratio > 1.8:
  215|             vol_profile = "high"
  216|         elif volatility_ratio < 0.8:
  217|             vol_profile = "low"
  218|         else:
  219|             vol_profile = "medium"
  220| 
  221|         # ── Liquidity profile ─────────────────────────────────────────────────
  222|         if double_sweep > 0 or sweep_detected > 0:
  223|             liq_profile = "swept"
  224|         elif liquidity_pressure > 0.7:
  225|             liq_profile = "compressed"
  226|         else:
  227|             liq_profile = "normal"
  228| 
  229|         # ── Compression score ─────────────────────────────────────────────────
  230|         # High when price is very close to a liquidity level AND ATR is small
  231|         compression_score = max(0.0, 1.0 - liquidity_dist / 5.0) * max(0.0, 1.0 - atr * 20.0)
  232|         compression_score = max(0.0, min(1.0, compression_score))
  233| 
  234|         # ── Regime scoring (emergent — no if-EMA-then-trend rules) ────────────
  235|         scores = {
  236|             TREND_EXPANSION:       self._score_trend_expansion(
  237|                                        hist_mean_rr, hist_winrate, bos,
  238|                                        disp_strength, trap_freq, hist_std_rr),
  239|             RANGE_TRAP:            self._score_range_trap(
  240|                                        trap_freq, sweep_detected, hist_mean_rr,
  241|                                        hist_std_rr, liq_profile),
  242|             LIQUIDITY_COMPRESSION: self._score_liquidity_compression(
  243|                                        compression_score, vol_profile, bos,
  244|                                        sweep_detected),
  245|             BREAKOUT_CONTINUATION: self._score_breakout_continuation(
  246|                                        hist_winrate, hist_mean_rr, bos,
  247|                                        disp_strength, candles_since_sweep),
  248|             VOLATILE_REVERSAL:     self._score_volatile_reversal(
  249|                                        hist_std_rr, sweep_detected, double_sweep,
  250|                                        vol_spike, vol_profile),
  251|             TRANSITIONAL_CHAOS:    self._score_transitional_chaos(
  252|                                        entropy, transition_prob, cluster_conf,
  253|                                        staleness),
  254|         }
  255| 
  256|         best_regime = max(scores, key=lambda k: scores[k])
  257| 
  258|         # ── Cooldown: only switch if cooldown elapsed ─────────────────────────
  259|         if best_regime != self._last_regime:
  260|             if self._bars_since_change < self._cooldown:
  261|                 # Suppress transition — stay in current regime
  262|                 best_regime = self._last_regime
  263|                 self._bars_since_change += 1
  264|                 # persistence count keeps incrementing while locked
  265|                 self._persistence_count += 1
  266|             else:
  267|                 # Transition allowed
  268|                 self._last_regime = best_regime
  269|                 self._bars_since_change = 0
  270|                 self._persistence_count = 0
  271|         else:
  272|             self._bars_since_change += 1
  273|             self._persistence_count += 1
  274| 
  275|         state_persistence = min(1.0, self._persistence_count / 20.0)
  276| 
  277|         return MarketStateOutput(
  278|             market_state       = best_regime,
  279|             cluster_id         = cluster_id,
  280|             cluster_confidence = round(cluster_conf, 4),
  281|             state_persistence  = round(state_persistence, 4),
  282|             volatility_profile = vol_profile,
  283|             liquidity_profile  = liq_profile,
  284|             trap_probability   = round(trap_freq, 4),
  285|             compression_score  = round(compression_score, 4),
  286|         )

### regime.market_state_cluster_engine:MarketStateClusterEngine._score_trend_expansion  (src/regime/market_state_cluster_engine.py:290-304)
  290|     def _score_trend_expansion(
  291|         self,
  292|         mean_rr: float,
  293|         win_rate: float,
  294|         bos: float,
  295|         disp: float,
  296|         trap_freq: float,
  297|         std_rr: float,
  298|     ) -> float:
  299|         score  = 0.35 * max(0.0, mean_rr / 2.0)          # high mean RR
  300|         score += 0.25 * win_rate                           # high win rate
  301|         score += 0.20 * abs(bos)                           # BOS present
  302|         score += 0.10 * min(1.0, disp / 1.5)              # displacement
  303|         score -= 0.10 * trap_freq                          # penalty for traps
  304|         return max(0.0, min(1.0, score))

### regime.market_state_cluster_engine:MarketStateClusterEngine._score_range_trap  (src/regime/market_state_cluster_engine.py:306-318)
  306|     def _score_range_trap(
  307|         self,
  308|         trap_freq: float,
  309|         sweep: float,
  310|         mean_rr: float,
  311|         std_rr: float,
  312|         liq_profile: str,
  313|     ) -> float:
  314|         score  = 0.40 * trap_freq
  315|         score += 0.25 * sweep
  316|         score += 0.20 * (1.0 if liq_profile == "swept" else 0.0)
  317|         score += 0.15 * (1.0 - min(1.0, abs(mean_rr) / 2.0))  # near-zero mean rr
  318|         return max(0.0, min(1.0, score))

### regime.market_state_cluster_engine:MarketStateClusterEngine._score_liquidity_compression  (src/regime/market_state_cluster_engine.py:320-331)
  320|     def _score_liquidity_compression(
  321|         self,
  322|         compression_score: float,
  323|         vol_profile: str,
  324|         bos: float,
  325|         sweep: float,
  326|     ) -> float:
  327|         score  = 0.50 * compression_score
  328|         score += 0.25 * (1.0 if vol_profile == "low" else 0.0)
  329|         score += 0.15 * (1.0 - abs(bos))     # no BOS = compression
  330|         score += 0.10 * (1.0 - sweep)         # no sweep
  331|         return max(0.0, min(1.0, score))

### regime.market_state_cluster_engine:MarketStateClusterEngine._score_breakout_continuation  (src/regime/market_state_cluster_engine.py:333-348)
  333|     def _score_breakout_continuation(
  334|         self,
  335|         win_rate: float,
  336|         mean_rr: float,
  337|         bos: float,
  338|         disp: float,
  339|         candles_since_sweep: float,
  340|     ) -> float:
  341|         score  = 0.35 * win_rate
  342|         score += 0.25 * max(0.0, mean_rr / 2.0)
  343|         score += 0.20 * abs(bos)
  344|         score += 0.20 * min(1.0, disp)
  345|         # Recency bonus: fresh retest (≤10 bars) boosts breakout continuation
  346|         if 0 < candles_since_sweep <= 10:
  347|             score += 0.10
  348|         return max(0.0, min(1.0, score))

### regime.market_state_cluster_engine:MarketStateClusterEngine._score_volatile_reversal  (src/regime/market_state_cluster_engine.py:350-362)
  350|     def _score_volatile_reversal(
  351|         self,
  352|         std_rr: float,
  353|         sweep: float,
  354|         double_sweep: float,
  355|         vol_spike: float,
  356|         vol_profile: str,
  357|     ) -> float:
  358|         score  = 0.35 * min(1.0, std_rr / 2.0)   # high RR variance
  359|         score += 0.25 * sweep
  360|         score += 0.25 * double_sweep
  361|         score += 0.15 * vol_spike
  362|         return max(0.0, min(1.0, score))

### regime.market_state_cluster_engine:MarketStateClusterEngine._score_transitional_chaos  (src/regime/market_state_cluster_engine.py:364-375)
  364|     def _score_transitional_chaos(
  365|         self,
  366|         entropy: float,
  367|         transition_prob: float,
  368|         cluster_conf: float,
  369|         staleness_days: float,
  370|     ) -> float:
  371|         score  = 0.40 * entropy
  372|         score += 0.30 * transition_prob
  373|         score += 0.20 * (1.0 - cluster_conf)              # low cluster confidence
  374|         score += 0.10 * min(1.0, staleness_days / 30.0)   # stale cluster
  375|         return max(0.0, min(1.0, score))
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.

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


============================== PACKET A-0249 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0249 (tier A) - root regime.regime_classifier:RegimeClassifier.classify
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RegimeClassifier.classify -> RegimeClassifier._classify_raw -> RegimeClassifier.reset_cooldown [i] -> RegimeClassifier.current_regime [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-116: S5 and S6 have read a different vocabulary/scale than the columns they load since their first commit — consumer-contract defects, not regres

CODE (only these functions are under review; STUBS are context only)
### regime.regime_classifier:RegimeClassifier.classify  (src/regime/regime_classifier.py:61-99)
   61|     def classify(self, features: dict) -> str:
   62|         """
   63|         Classify current market regime from feature dict.
   64| 
   65|         Args:
   66|             features: dict with at minimum 'atr' and 'trend_score'
   67| 
   68|         Returns:
   69|             Regime string: TRENDING | RANGING | HIGH_VOLATILITY
   70|         """
   71|         try:
   72|             new_regime = self._classify_raw(features)
   73|         except ConfigKeyMissingError:
   74|             raise
   75|         except Exception as exc:
   76|             log.warning("RegimeClassifier: classification error (%s) — returning RANGING", exc)
   77|             return REGIME_RANGING
   78| 
   79|         # Apply cooldown guard
   80|         if self._last_regime is not None and self._last_regime != new_regime:
   81|             self._candles_since_switch += 1
   82|             if self._candles_since_switch < self.cooldown_candles:
   83|                 log.debug(
   84|                     "RegimeClassifier: cooldown active (%d/%d candles) — keeping %s",
   85|                     self._candles_since_switch, self.cooldown_candles, self._last_regime,
   86|                 )
   87|                 return self._last_regime
   88|             else:
   89|                 self._candles_since_switch = 0
   90|         else:
   91|             self._candles_since_switch = 0
   92| 
   93|         if new_regime != self._last_regime:
   94|             log.info(
   95|                 "RegimeClassifier: regime switch %s → %s",
   96|                 self._last_regime, new_regime,
   97|             )
   98|         self._last_regime = new_regime
   99|         return new_regime

### regime.regime_classifier:RegimeClassifier._classify_raw  (src/regime/regime_classifier.py:101-123)
  101|     def _classify_raw(self, features: dict) -> str:
  102|         """Deterministic regime detection without cooldown logic."""
  103|         if not isinstance(features, Mapping):
  104|             raise TypeError(
  105|                 f"RegimeClassifier features must be a mapping, got {type(features).__name__}"
  106|             )
  107|         vals = require_all(
  108|             features, ["atr", "trend_score"],
  109|             section_name="features", consumer="RegimeClassifier",
  110|         )
  111|         atr = float(vals["atr"])
  112|         trend_score = float(vals["trend_score"])
  113| 
  114|         # Priority 1: High volatility overrides trend detection
  115|         if atr > self.atr_high_threshold:
  116|             return REGIME_HIGH_VOLATILITY
  117| 
  118|         # Priority 2: Strong directional trend
  119|         if trend_score > self.trend_threshold:
  120|             return REGIME_TRENDING
  121| 
  122|         # Default: ranging / sideways
  123|         return REGIME_RANGING
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
TRIVIAL (omitted, <= 4 lines): RegimeClassifier.reset_cooldown, RegimeClassifier.current_regime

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


============================== PACKET A-0238 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0238 (tier A) - root portfolio.allocator:PortfolioAllocator.close_position
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PortfolioAllocator.close_position -> ExposureTracker.remove_position [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### portfolio.exposure_tracker:ExposureTracker.remove_position  (src/portfolio/exposure_tracker.py:41-46)
   41|     def remove_position(self, trade_id: str) -> Optional[dict]:
   42|         """Remove and return position by trade_id. Returns None if not found."""
   43|         pos = self._positions.pop(trade_id, None)
   44|         if pos:
   45|             log.debug("ExposureTracker: removed trade_id=%s", trade_id)
   46|         return pos
TRIVIAL (omitted, <= 4 lines): PortfolioAllocator.close_position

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


============================== PACKET A-0242 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0242 (tier A) - root portfolio.replay:replay_allocator
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExposureTracker.add_position -> ExposureTracker.exposure_by_symbol [i] -> ExposureTracker.position_count [i] -> ExposureTracker.clear [i]
- Called from: portfolio.allocator:PortfolioAllocator.open_position

CODE (only these functions are under review; STUBS are context only)
### portfolio.exposure_tracker:ExposureTracker.add_position  (src/portfolio/exposure_tracker.py:30-39)
   30|     def add_position(self, position: dict) -> None:
   31|         """Add or update a position by trade_id."""
   32|         trade_id = position.get("trade_id")
   33|         if not trade_id:
   34|             raise ValueError("Position must have a 'trade_id' field")
   35|         self._positions[trade_id] = dict(position)
   36|         log.debug(
   37|             "ExposureTracker: added trade_id=%s symbol=%s risk=%.4f",
   38|             trade_id, position.get("symbol", "?"), position.get("risk", 0.0),
   39|         )

### portfolio.exposure_tracker:ExposureTracker.exposure_by_symbol  (src/portfolio/exposure_tracker.py:52-58)
   52|     def exposure_by_symbol(self) -> dict:
   53|         """Risk exposure aggregated by symbol: {symbol: total_risk}."""
   54|         out: dict = {}
   55|         for p in self._positions.values():
   56|             sym = p.get("symbol", "UNKNOWN")
   57|             out[sym] = out.get(sym, 0.0) + p.get("risk", 0.0)
   58|         return out
TRIVIAL (omitted, <= 4 lines): ExposureTracker.position_count, ExposureTracker.clear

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

