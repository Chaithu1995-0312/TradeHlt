
============================== PACKET A-0304 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0304 (tier A) - root strategies.base_strategy:BaseStrategy._tp_pips
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BaseStrategy._tp_pips -> BaseStrategy._pips_per_unit -> BaseStrategy.__repr__ [i]
- Called from: strategies.base_strategy:BaseStrategy._calc_sl_inr, strategies.base_strategy:BaseStrategy._calc_tp_inr, strategies.base_strategy:BaseStrategy._get_lot_size, strategies.base_strategy:BaseStrategy._sl_pips

CODE (only these functions are under review; STUBS are context only)
### strategies.base_strategy:BaseStrategy._pips_per_unit  (src/strategies/base_strategy.py:211-217)
  211|     def _pips_per_unit(self) -> float:
  212|         """
  213|         Converts price unit to pips.
  214|         JPY pairs: 1 pip = 0.01 price unit → multiply price diff by 100.
  215|         All others: 1 pip = 0.0001 price unit → multiply price diff by 10,000.
  216|         """
  217|         return 100.0 if self.pair.endswith("JPY") else 10_000.0
TRIVIAL (omitted, <= 4 lines): BaseStrategy._tp_pips, BaseStrategy.__repr__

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


============================== PACKET A-0305 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0305 (tier A) - root strategies.intent_builder:StrategyIntentBuilder.build
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StrategyIntentBuilder.build -> StrategyIntentBuilder._generic_invalidation -> StrategyIntentBuilder._build_evidence
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.intent_builder:StrategyIntentBuilder.build  (src/strategies/intent_builder.py:59-104)
   59|     def build(
   60|         self,
   61|         strategy_result: StrategyResult,
   62|         features: dict,
   63|     ) -> Optional[StrategyIntent]:
   64|         """Convert a StrategyResult to a StrategyIntent.
   65| 
   66|         Returns None only when signal is NO_TRADE (no hypothesis to form).
   67|         If ``strategy_result.intent_obj`` is already populated (self-explaining
   68|         strategy), it is returned directly — builder acts as fallback only.
   69| 
   70|         Parameters
   71|         ----------
   72|         strategy_result  Output from a strategy's compute() call.
   73|         features         Feature dict for the current candle (may contain
   74|                          ``"_transition_path"`` injected by live_engine_hook).
   75|         """
   76|         r = strategy_result
   77|         if r.signal == "NO_TRADE":
   78|             return None
   79| 
   80|         # Builder-as-fallback: respect intent already set by the strategy itself.
   81|         if r.intent_obj is not None:
   82|             return r.intent_obj
   83| 
   84|         direction = 1 if r.signal == "BUY" else -1
   85|         rr = (
   86|             abs((r.tp - r.entry) / (r.entry - r.sl + 1e-9))
   87|             if r.sl != r.entry
   88|             else 0.0
   89|         )
   90| 
   91|         invalidation   = self._generic_invalidation(r, features)
   92|         evidence_fn, path_hash = self._build_evidence(r, features)
   93| 
   94|         return StrategyIntent(
   95|             strategy_id       = r.strategy_id,
   96|             strategy_family   = self._FAMILY_MAP.get(r.strategy_id, "UNKNOWN"),
   97|             direction         = direction,
   98|             confidence        = r.confidence,
   99|             invalidation      = invalidation,
  100|             expected_rr       = round(rr, 3),
  101|             ttl               = self._DEFAULT_TTL,
  102|             source_path_hash  = path_hash,
  103|             _evidence_factory = evidence_fn,   # Callable — materialised on .evidence access
  104|         )

### strategies.intent_builder:StrategyIntentBuilder._generic_invalidation  (src/strategies/intent_builder.py:108-125)
  108|     def _generic_invalidation(
  109|         self, r: StrategyResult, features: dict
  110|     ) -> List[InvalidationRule]:
  111|         """Geometry-based invalidation applicable to every strategy."""
  112|         # price-unit ATR (FM-074): canonical `atr` is close-relative, this is a price offset
  113|         atr = (float(features.get("atr", 0.001)) or 0.001) * r.entry
  114|         rules: List[InvalidationRule] = []
  115|         if r.signal == "BUY":
  116|             rules.append(InvalidationRule(
  117|                 "close", "<", r.entry - atr,
  118|                 "price closed below entry - 1×ATR",
  119|             ))
  120|         else:
  121|             rules.append(InvalidationRule(
  122|                 "close", ">", r.entry + atr,
  123|                 "price closed above entry + 1×ATR",
  124|             ))
  125|         return rules

### strategies.intent_builder:StrategyIntentBuilder._build_evidence  (src/strategies/intent_builder.py:127-170)
  127|     def _build_evidence(
  128|         self, r: StrategyResult, features: dict
  129|     ) -> Tuple[Callable[[], List[str]], str]:
  130|         """Return (evidence_factory: Callable, path_hash: str).
  131| 
  132|         CRT-enriched path is taken when:
  133|           - ``"transition_path"`` is in r.capabilities   AND
  134|           - ``"_transition_path"`` is present + non-empty in features.
  135|         All other strategies use the generic feature-summary path.
  136| 
  137|         r.capabilities travels WITH the result (frozenset on StrategyResult) —
  138|         no registry lookup, works in offline replay and remote workers.
  139|         """
  140|         transition_path = features.get("_transition_path", [])
  141| 
  142|         if "transition_path" in r.capabilities and transition_path:
  143|             # path_hash computed eagerly — cheap, and needed for replay grouping.
  144|             # Includes sweep_type + disp_strength to prevent state-name collisions
  145|             # (RANGE→SWEEP is different for TYPE-A vs TYPE-B sweeps).
  146|             path_str = "→".join(
  147|                 f"{t.from_state}:{t.to_state}:{t.sweep_type or ''}:{round(t.disp_strength or 0.0, 1)}"
  148|                 for t in transition_path
  149|             )
  150|             path_hash = hashlib.sha256(path_str.encode()).hexdigest()[:16]
  151| 
  152|             # Capture last MAX_EVIDENCE transitions — prevents unbounded allocation
  153|             # for long paths (recent_transition_path() returns up to 16 items).
  154|             _tp = list(transition_path[-self.MAX_EVIDENCE:])
  155|             evidence_fn: Callable[[], List[str]] = lambda: [
  156|                 f"{t.from_state}→{t.to_state}:{t.trigger_reason[:40]}"
  157|                 for t in _tp
  158|             ]
  159|         else:
  160|             # Generic evidence — captures r by reference, evaluated lazily.
  161|             _r = r
  162|             evidence_fn = lambda: [
  163|                 f"intent:{_r.intent}",
  164|                 f"regime:{_r.regime}",
  165|                 f"score:{round(_r.score, 3)}",
  166|                 f"conf:{round(_r.confidence, 3)}",
  167|             ][:self.MAX_EVIDENCE]
  168|             path_hash = ""
  169| 
  170|         return evidence_fn, path_hash

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], strategies.strategy_intent.InvalidationRule, strategies.strategy_intent.StrategyIntent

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


============================== PACKET A-0306 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0306 (tier A) - root strategies.s01_crt_wrapper:S01CRTWrapper.__init__
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): S01CRTWrapper.__init__ -> _load_s1_cfg -> _load_score_component_weights -> S01CRTWrapper.strategy_id [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned

CODE (only these functions are under review; STUBS are context only)
### strategies.s01_crt_wrapper:S01CRTWrapper.__init__  (src/strategies/s01_crt_wrapper.py:78-95)
   78|     def __init__(
   79|         self,
   80|         pair: str,
   81|         timeframe: str,
   82|         config: Optional[dict] = None,
   83|     ) -> None:
   84|         super().__init__(pair, timeframe, config)
   85|         if config is not None:
   86|             self._cfg_s1 = require_all(
   87|                 config, _S01CRTWrapper_KEYS,
   88|                 section_name="strategy_engine.s01_crt", consumer="S01CRTWrapper",
   89|             )
   90|         else:
   91|             if not S01CRTWrapper._cfg_s1:
   92|                 S01CRTWrapper._cfg_s1 = _load_s1_cfg()
   93|             self._cfg_s1 = S01CRTWrapper._cfg_s1
   94|         if not S01CRTWrapper._score_component_weights:
   95|             S01CRTWrapper._score_component_weights = _load_score_component_weights()

### strategies.s01_crt_wrapper:_load_s1_cfg  (src/strategies/s01_crt_wrapper.py:39-48)
   39| def _load_s1_cfg() -> dict:
   40|     se = get_prod_section("strategy_engine")
   41|     if "s01_crt" not in se:
   42|         raise ConfigKeyMissingError(
   43|             ["s01_crt"], section="strategy_engine", consumer="S01CRTWrapper",
   44|         )
   45|     return require_all(
   46|         se["s01_crt"], _S01CRTWrapper_KEYS,
   47|         section_name="strategy_engine.s01_crt", consumer="S01CRTWrapper",
   48|     )

### strategies.s01_crt_wrapper:_load_score_component_weights  (src/strategies/s01_crt_wrapper.py:51-60)
   51| def _load_score_component_weights() -> tuple:
   52|     """PLAN-002: read the HOW-owned engines-path weights from production config.
   53|     Raises KeyError if missing — no CODE defaults permitted."""
   54|     try:
   55|         crt_sec = get_prod_section("crt_engine")
   56|         raw = crt_sec["score_component_weights"]
   57|         return tuple(float(c) for c in raw)
   58|     except Exception as exc:
   59|         logger.error("PLAN-002: score_component_weights not loadable from prod config: %s", exc)
   60|         raise
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
TRIVIAL (omitted, <= 4 lines): S01CRTWrapper.strategy_id

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314]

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


============================== PACKET A-0307 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0307 (tier A) - root strategies.s01_crt_wrapper:S01CRTWrapper.compute
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): S01CRTWrapper.compute -> BaseStrategy._no_trade [i] -> StrategyResult.no_trade [i] -> BaseStrategy._atr_price [i] -> BaseStrategy._sl_pips [i] -> BaseStrategy._get_lot_size [i] -> BaseStrategy._calc_sl_inr [i] -> BaseStrategy._calc_tp_inr [i]
- Called from: strategies.s02_mean_reversion:S02MeanReversion.compute, strategies.s03_breakout:S03Breakout.compute, strategies.s04_stat_arb:S04StatArb.compute, strategies.s05_grid:S05Grid.compute, strategies.s06_scalping:S06Scalping.compute
KNOWN (already recorded - do NOT re-report these):
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned

CODE (only these functions are under review; STUBS are context only)
### strategies.s01_crt_wrapper:S01CRTWrapper.compute  (src/strategies/s01_crt_wrapper.py:101-182)
  101|     def compute(self, features: dict, candle: dict) -> StrategyResult:
  102|         cfg = self._cfg_s1
  103|         min_score: float = float(cfg["min_score"])
  104|         sl_mult: float = float(cfg["sl_atr_mult"])
  105|         tp_rr: float = float(cfg["tp_rr_ratio"])
  106|         conf_scale: float = float(cfg["confidence_scale"])
  107| 
  108|         trade_id = f"S1_{self.pair}_{features.get('session', 'UNK')}"
  109|         try:
  110|             result = crt_engine.compute(
  111|                 trade_id, features,
  112|                 {"score_component_weights": list(self._score_component_weights)},
  113|             )
  114|         except Exception as exc:
  115|             logger.warning("S1 CRT engine error: %s", exc)
  116|             return self._no_trade("UNKNOWN")
  117| 
  118|         score = float(result.get("score", 0.0))
  119|         if score < min_score:
  120|             return self._no_trade("UNKNOWN")
  121| 
  122|         trend = str(features.get("trend_bias", "neutral")).lower()
  123|         bos = bool(features.get("break_of_structure", False))
  124|         sweep = bool(features.get("sweep_detected", False))
  125| 
  126|         if trend == "bullish" and (bos or sweep):
  127|             signal, regime, intent = "BUY", "TRENDING", "BREAKOUT"
  128|         elif trend == "bearish" and (bos or sweep):
  129|             signal, regime, intent = "SELL", "TRENDING", "BREAKOUT"
  130|         elif trend == "bullish" and float(features.get("retest_depth", 0.0)) > 0.3:
  131|             signal, regime, intent = "BUY", "RANGING", "PULLBACK"
  132|         elif trend == "bearish" and float(features.get("retest_depth", 0.0)) > 0.3:
  133|             signal, regime, intent = "SELL", "RANGING", "PULLBACK"
  134|         else:
  135|             return self._no_trade("UNKNOWN")
  136| 
  137|         close = float(candle["close"])
  138|         atr = self._atr_price(features, close)
  139|         if close <= 0.0 or atr <= 0.0:
  140|             return self._no_trade(regime)
  141| 
  142|         if signal == "BUY":
  143|             sl = close - atr * sl_mult
  144|             tp = close + (close - sl) * tp_rr
  145|         else:
  146|             sl = close + atr * sl_mult
  147|             tp = close - (sl - close) * tp_rr
  148| 
  149|         sl_pips = self._sl_pips(close, sl)
  150|         lot = self._get_lot_size(sl_pips)
  151|         if lot <= 0.0:
  152|             return self._no_trade(regime)
  153| 
  154|         sl_inr = self._calc_sl_inr(close, sl, lot)
  155|         tp_inr = self._calc_tp_inr(close, tp, lot)
  156|         confidence = min(score * conf_scale, 1.0)
  157| 
  158|         result_obj = StrategyResult(
  159|             score=score,
  160|             intent=intent,
  161|             regime=regime,
  162|             signal=signal,
  163|             confidence=confidence,
  164|             entry=close,
  165|             sl=sl,
  166|             tp=tp,
  167|             sl_inr=sl_inr,
  168|             tp_inr=tp_inr,
  169|             roi_min=self._calc_roi(close, tp, 0.4),
  170|             roi_max=self._calc_roi(close, tp, 1.0),
  171|             strategy_id=self.strategy_id,
  172|             pair=self.pair,
  173|             timeframe=self.timeframe,
  174|             # S01 understands CRT transition path — builder uses CRT-enriched evidence.
  175|             capabilities=frozenset({"transition_path"}),
  176|         )
  177|         result_obj.validate()
  178|         logger.info(
  179|             "S1 signal: %s %s score=%.3f conf=%.2f sl_inr=INR%.0f",
  180|             signal, self.pair, score, confidence, sl_inr,
  181|         )
  182|         return result_obj

### strategies.base_strategy:BaseStrategy._no_trade  (src/strategies/base_strategy.py:190-197)
  190|     def _no_trade(self, regime: str = "UNKNOWN") -> StrategyResult:
  191|         """Standard NO_TRADE return — call when conditions are not met."""
  192|         return StrategyResult.no_trade(
  193|             strategy_id=self.strategy_id,
  194|             pair=self.pair,
  195|             timeframe=self.timeframe,
  196|             regime=regime,
  197|         )

### strategies.strategy_result:StrategyResult.no_trade  (src/strategies/strategy_result.py:176-200)
  176|     def no_trade(
  177|         cls,
  178|         strategy_id: str,
  179|         pair: str,
  180|         timeframe: str,
  181|         regime: str = "UNKNOWN",
  182|     ) -> "StrategyResult":
  183|         """Standard NO_TRADE sentinel — every strategy uses this instead of None."""
  184|         return cls(
  185|             score=0.0,
  186|             intent="NO_TRADE",
  187|             regime=regime,
  188|             signal="NO_TRADE",
  189|             confidence=0.0,
  190|             entry=0.0,
  191|             sl=0.0,
  192|             tp=0.0,
  193|             sl_inr=0.0,
  194|             tp_inr=0.0,
  195|             roi_min=0.0,
  196|             roi_max=0.0,
  197|             strategy_id=strategy_id,
  198|             pair=pair,
  199|             timeframe=timeframe,
  200|         )

### strategies.base_strategy:BaseStrategy._atr_price  (src/strategies/base_strategy.py:220-229)
  220|     def _atr_price(features: dict, close: float) -> float:
  221|         """ATR in PRICE units, for SL/TP/range distances.
  222| 
  223|         The canonical ``atr`` feature (FM-041) is CLOSE-RELATIVE (atr_14_raw / close);
  224|         a price distance needs FM-074 ``atr_absolute`` = ``atr * close`` -- the same
  225|         recovery ``execution_planner`` and ``gate_intelligence`` already use (F-072/F-109).
  226|         Using the relative value as a distance put a gold stop ~$0.0007 from entry (F-115).
  227|         Ratio denominators against other canonical features must keep the relative ``atr``.
  228|         """
  229|         return float(features.get("atr", 0.0)) * close

### strategies.base_strategy:BaseStrategy._get_lot_size  (src/strategies/base_strategy.py:135-161)
  135|     def _get_lot_size(self, sl_pips: float) -> float:
  136|         """
  137|         ATR-based position sizing: maximum lots before sl_inr exceeds cap.
  138| 
  139|         lot_size = max_risk_inr / (sl_pips × pip_value_usd × usd_to_inr)
  140| 
  141|         Returns 0.0 if sl_pips is zero or negative (safe default).
  142|         """
  143|         if sl_pips <= 0.0:
  144|             return 0.0
  145|         if self._spec is not None:
  146|             # sl_pips == |entry - sl| * _pips_per_unit(); invert back to the price distance.
  147|             lots, reason = size_trade_lots(
  148|                 _MAX_RISK_PER_TRADE, _USD_TO_INR_RATE,
  149|                 sl_pips / self._pips_per_unit(), **self._spec,
  150|             )
  151|             if lots is None:
  152|                 logger.debug("%s %s sizing rejected: %s", self.strategy_id, self.pair, reason)
  153|                 return 0.0
  154|             return lots
  155|         lot_size = _MAX_RISK_PER_TRADE / (sl_pips * self._pip_value * _USD_TO_INR_RATE)
  156|         # FLOOR to the 0.01 step, never round-to-nearest: rounding up could risk MORE than
  157|         # the cap (sl_inr > max -> StrategyResult.validate raised on ~half of signals).
  158|         # Same policy as core.position_sizing.floor_to_lot_step. Epsilon guards exact steps.
  159|         lot_size = math.floor(lot_size * 100.0 + 1e-9) / 100.0
  160|         # Cap at 100 lots — sanity guard; realistic retail max is ~10 lots
  161|         return min(lot_size, 100.0)

### strategies.base_strategy:BaseStrategy._calc_sl_inr  (src/strategies/base_strategy.py:163-169)
  163|     def _calc_sl_inr(self, entry: float, sl: float, lot_size: float) -> float:
  164|         """INR loss if SL is hit."""
  165|         if self._spec is not None:
  166|             return round(usd_quote_pnl_inr(
  167|                 abs(entry - sl), self._spec["contract_size"], lot_size, _USD_TO_INR_RATE), 2)
  168|         sl_pips = abs(entry - sl) * self._pips_per_unit()
  169|         return round(sl_pips * lot_size * self._pip_value * _USD_TO_INR_RATE, 2)

### strategies.base_strategy:BaseStrategy._calc_tp_inr  (src/strategies/base_strategy.py:171-177)
  171|     def _calc_tp_inr(self, entry: float, tp: float, lot_size: float) -> float:
  172|         """INR gain if TP is hit."""
  173|         if self._spec is not None:
  174|             return round(usd_quote_pnl_inr(
  175|                 abs(tp - entry), self._spec["contract_size"], lot_size, _USD_TO_INR_RATE), 2)
  176|         tp_pips = abs(tp - entry) * self._pips_per_unit()
  177|         return round(tp_pips * lot_size * self._pip_value * _USD_TO_INR_RATE, 2)
STUBS (callees outside this flow - signature + first docstring line only)
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`
- strategies.base_strategy:BaseStrategy._calc_roi  src/strategies/base_strategy.py:179  `def _calc_roi(self, entry: float, tp: float, fill_fraction: float = 1.0) -> float:`  - Expected ROI as a percentage of capital deployed.
- strategies.base_strategy:BaseStrategy._pips_per_unit  src/strategies/base_strategy.py:211  `def _pips_per_unit(self) -> float:`  - Converts price unit to pips.
- core.position_sizing:size_trade_lots  src/core/position_sizing.py:91  `def size_trade_lots(`  - Convert an INR risk budget into a broker-legal LOT size.
- core.position_sizing:usd_quote_pnl_inr  src/core/position_sizing.py:203  `def usd_quote_pnl_inr(`  - INR money from a USD-quoted price move.
TRIVIAL (omitted, <= 4 lines): BaseStrategy._sl_pips

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate[7], cls, strategies.strategy_result.StrategyResult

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


============================== PACKET A-0308 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0308 (tier A) - root strategies.s02_mean_reversion:S02MeanReversion.__init__
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): S02MeanReversion.__init__ -> _load_s2_cfg -> S02MeanReversion.strategy_id [i] -> S02MeanReversion.compute [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.s02_mean_reversion:S02MeanReversion.__init__  (src/strategies/s02_mean_reversion.py:74-89)
   74|     def __init__(
   75|         self,
   76|         pair: str,
   77|         timeframe: str,
   78|         config: Optional[dict] = None,
   79|     ) -> None:
   80|         super().__init__(pair, timeframe, config)
   81|         if config is not None:
   82|             self._cfg_s2 = require_all(
   83|                 config, _S02MeanReversion_KEYS,
   84|                 section_name="strategy_engine.s02_mean_reversion", consumer="S02MeanReversion",
   85|             )
   86|         else:
   87|             if not S02MeanReversion._cfg_s2:
   88|                 S02MeanReversion._cfg_s2 = _load_s2_cfg()
   89|             self._cfg_s2 = S02MeanReversion._cfg_s2

### strategies.s02_mean_reversion:_load_s2_cfg  (src/strategies/s02_mean_reversion.py:52-61)
   52| def _load_s2_cfg() -> dict:
   53|     se = get_prod_section("strategy_engine")
   54|     if "s02_mean_reversion" not in se:
   55|         raise ConfigKeyMissingError(
   56|             ["s02_mean_reversion"], section="strategy_engine", consumer="S02MeanReversion",
   57|         )
   58|     return require_all(
   59|         se["s02_mean_reversion"], _S02MeanReversion_KEYS,
   60|         section_name="strategy_engine.s02_mean_reversion", consumer="S02MeanReversion",
   61|     )

### strategies.s02_mean_reversion:S02MeanReversion.compute  (src/strategies/s02_mean_reversion.py:95-199)
   95|     def compute(self, features: dict, candle: dict) -> StrategyResult:
   96|         cfg = self._cfg_s2
   97|         rsi_os: float = float(cfg["rsi_oversold"])
   98|         rsi_ob: float = float(cfg["rsi_overbought"])
   99|         bb_prox: float = float(cfg["bb_proximity_pct"])
  100|         sl_mult: float = float(cfg["sl_atr_mult"])
  101|         tp_rr: float = float(cfg["tp_rr_ratio"])
  102|         min_conf: float = float(cfg["min_confidence"])
  103| 
  104|         rsi = float(features.get("rsi_14", 50.0))
  105|         trend = str(features.get("trend_bias", "neutral")).lower()
  106|         bb_upper = float(features.get("bb_upper", 0.0))
  107|         bb_lower = float(features.get("bb_lower", 0.0))
  108|         rejection_wick = bool(features.get("rejection_wick", False))
  109|         volume_ratio = float(features.get("volume_ratio", 1.0))
  110|         is_inside_bar = bool(features.get("is_inside_bar", False))
  111| 
  112|         close = float(candle["close"])
  113|         atr = self._atr_price(features, close)
  114|         if close <= 0.0 or atr <= 0.0:
  115|             return self._no_trade("UNKNOWN")
  116| 
  117|         signal: Optional[str] = None
  118|         confidence = 0.55
  119| 
  120|         # BUY: RSI oversold + price near lower BB + not in strong downtrend
  121|         if (rsi < rsi_os
  122|                 and bb_lower > 0.0
  123|                 and abs(close - bb_lower) / close <= bb_prox
  124|                 and trend != "bearish"):
  125|             signal = "BUY"
  126|             if rsi < 20.0:
  127|                 confidence += 0.10
  128|             if rejection_wick:
  129|                 confidence += 0.10
  130|             if volume_ratio < 0.8:
  131|                 confidence += 0.10
  132|             if is_inside_bar:
  133|                 confidence += 0.05
  134| 
  135|         # SELL: RSI overbought + price near upper BB + not in strong uptrend
  136|         elif (rsi > rsi_ob
  137|                 and bb_upper > 0.0
  138|                 and abs(close - bb_upper) / close <= bb_prox
  139|                 and trend != "bullish"):
  140|             signal = "SELL"
  141|             if rsi > 80.0:
  142|                 confidence += 0.10
  143|             if rejection_wick:
  144|                 confidence += 0.10
  145|             if volume_ratio < 0.8:
  146|                 confidence += 0.10
  147|             if is_inside_bar:
  148|                 confidence += 0.05
  149| 
  150|         if signal is None:
  151|             return self._no_trade("RANGING")
  152| 
  153|         confidence = min(confidence, 1.0)
  154|         if confidence < min_conf:
  155|             return self._no_trade("RANGING")
  156| 
  157|         regime = "RANGING"
  158| 
  159|         if signal == "BUY":
  160|             sl = close - atr * sl_mult
  161|             tp = close + (close - sl) * tp_rr
  162|         else:
  163|             sl = close + atr * sl_mult
  164|             tp = close - (sl - close) * tp_rr
  165| 
  166|         sl_pips = self._sl_pips(close, sl)
  167|         lot = self._get_lot_size(sl_pips)
  168|         if lot <= 0.0:
  169|             return self._no_trade(regime)
  170| 
  171|         sl_inr = self._calc_sl_inr(close, sl, lot)
  172|         tp_inr = self._calc_tp_inr(close, tp, lot)
  173| 
  174|         # Normalised score: distance from RSI neutral (50) → 0..1
  175|         score = min(abs(rsi - 50.0) / 50.0, 1.0)
  176| 
  177|         result = StrategyResult(
  178|             score=score,
  179|             intent="REVERSAL",
  180|             regime=regime,
  181|             signal=signal,
  182|             confidence=confidence,
  183|             entry=close,
  184|             sl=sl,
  185|             tp=tp,
  186|             sl_inr=sl_inr,
  187|             tp_inr=tp_inr,
  188|             roi_min=self._calc_roi(close, tp, 0.4),
  189|             roi_max=self._calc_roi(close, tp, 1.0),
  190|             strategy_id=self.strategy_id,
  191|             pair=self.pair,
  192|             timeframe=self.timeframe,
  193|         )
  194|         result.validate()
  195|         logger.info(
  196|             "S2 MeanRev signal: %s %s rsi=%.1f conf=%.2f sl_inr=INR%.0f",
  197|             signal, self.pair, rsi, confidence, sl_inr,
  198|         )
  199|         return result
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- strategies.base_strategy:BaseStrategy._atr_price  src/strategies/base_strategy.py:220  `def _atr_price(features: dict, close: float) -> float:`  - ATR in PRICE units, for SL/TP/range distances.
- strategies.base_strategy:BaseStrategy._no_trade  src/strategies/base_strategy.py:190  `def _no_trade(self, regime: str = "UNKNOWN") -> StrategyResult:`  - Standard NO_TRADE return — call when conditions are not met.
- strategies.base_strategy:BaseStrategy._sl_pips  src/strategies/base_strategy.py:231  `def _sl_pips(self, entry: float, sl: float) -> float:`
- strategies.base_strategy:BaseStrategy._get_lot_size  src/strategies/base_strategy.py:135  `def _get_lot_size(self, sl_pips: float) -> float:`  - ATR-based position sizing: maximum lots before sl_inr exceeds cap.
- strategies.base_strategy:BaseStrategy._calc_sl_inr  src/strategies/base_strategy.py:163  `def _calc_sl_inr(self, entry: float, sl: float, lot_size: float) -> float:`  - INR loss if SL is hit.
- strategies.base_strategy:BaseStrategy._calc_tp_inr  src/strategies/base_strategy.py:171  `def _calc_tp_inr(self, entry: float, tp: float, lot_size: float) -> float:`  - INR gain if TP is hit.
- strategies.base_strategy:BaseStrategy._calc_roi  src/strategies/base_strategy.py:179  `def _calc_roi(self, entry: float, tp: float, fill_fraction: float = 1.0) -> float:`  - Expected ROI as a percentage of capital deployed.
TRIVIAL (omitted, <= 4 lines): S02MeanReversion.strategy_id

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314], ?.validate[7], strategies.strategy_result.StrategyResult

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


============================== PACKET A-0309 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0309 (tier A) - root strategies.s03_breakout:S03Breakout.__init__
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): S03Breakout.__init__ -> _load_s3_cfg -> S03Breakout.strategy_id [i] -> S03Breakout.compute [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.s03_breakout:S03Breakout.__init__  (src/strategies/s03_breakout.py:76-91)
   76|     def __init__(
   77|         self,
   78|         pair: str,
   79|         timeframe: str,
   80|         config: Optional[dict] = None,
   81|     ) -> None:
   82|         super().__init__(pair, timeframe, config)
   83|         if config is not None:
   84|             self._cfg_s3 = require_all(
   85|                 config, _S03Breakout_KEYS,
   86|                 section_name="strategy_engine.s03_breakout", consumer="S03Breakout",
   87|             )
   88|         else:
   89|             if not S03Breakout._cfg_s3:
   90|                 S03Breakout._cfg_s3 = _load_s3_cfg()
   91|             self._cfg_s3 = S03Breakout._cfg_s3

### strategies.s03_breakout:_load_s3_cfg  (src/strategies/s03_breakout.py:54-63)
   54| def _load_s3_cfg() -> dict:
   55|     se = get_prod_section("strategy_engine")
   56|     if "s03_breakout" not in se:
   57|         raise ConfigKeyMissingError(
   58|             ["s03_breakout"], section="strategy_engine", consumer="S03Breakout",
   59|         )
   60|     return require_all(
   61|         se["s03_breakout"], _S03Breakout_KEYS,
   62|         section_name="strategy_engine.s03_breakout", consumer="S03Breakout",
   63|     )

### strategies.s03_breakout:S03Breakout.compute  (src/strategies/s03_breakout.py:97-208)
   97|     def compute(self, features: dict, candle: dict) -> StrategyResult:
   98|         cfg = self._cfg_s3
   99|         bo_atr_mult: float = float(cfg["breakout_atr_mult"])
  100|         min_vol: float = float(cfg["min_volume_ratio"])
  101|         sl_mult: float = float(cfg["sl_atr_mult"])
  102|         tp_rr: float = float(cfg["tp_rr_ratio"])
  103|         min_conf: float = float(cfg["min_confidence"])
  104| 
  105|         bos = bool(features.get("break_of_structure", False))
  106|         if not bos:
  107|             return self._no_trade("UNKNOWN")
  108| 
  109|         volume_ratio = float(features.get("volume_ratio", 1.0))
  110|         if volume_ratio < min_vol:
  111|             return self._no_trade("UNKNOWN")
  112| 
  113|         trend = str(features.get("trend_bias", "neutral")).lower()
  114|         swing_high = float(features.get("swing_high", 0.0))
  115|         swing_low = float(features.get("swing_low", 0.0))
  116|         higher_high = bool(features.get("higher_high", False))
  117|         lower_low = bool(features.get("lower_low", False))
  118|         disp_strength = float(features.get("disp_strength", 0.0))
  119|         momentum = float(features.get("momentum_score", 0.0))
  120|         ema_fast = float(features.get("ema_fast", 0.0))
  121|         ema_slow = float(features.get("ema_slow", 0.0))
  122| 
  123|         close = float(candle["close"])
  124|         atr = self._atr_price(features, close)
  125|         if close <= 0.0 or atr <= 0.0:
  126|             return self._no_trade("UNKNOWN")
  127| 
  128|         signal: Optional[str] = None
  129|         confidence = 0.55
  130| 
  131|         # Bullish breakout
  132|         if (trend in ("bullish", "neutral")
  133|                 and swing_high > 0.0
  134|                 and close > swing_high + atr * bo_atr_mult):
  135|             signal = "BUY"
  136|             if disp_strength > 0.7:
  137|                 confidence += 0.15
  138|             if momentum > 0.6:
  139|                 confidence += 0.10
  140|             if higher_high:
  141|                 confidence += 0.10
  142|             if ema_fast > 0 and ema_slow > 0 and ema_fast > ema_slow:
  143|                 confidence += 0.05
  144| 
  145|         # Bearish breakout
  146|         elif (trend in ("bearish", "neutral")
  147|                 and swing_low > 0.0
  148|                 and close < swing_low - atr * bo_atr_mult):
  149|             signal = "SELL"
  150|             if disp_strength > 0.7:
  151|                 confidence += 0.15
  152|             if momentum < -0.6:
  153|                 confidence += 0.10
  154|             if lower_low:
  155|                 confidence += 0.10
  156|             if ema_fast > 0 and ema_slow > 0 and ema_fast < ema_slow:
  157|                 confidence += 0.05
  158| 
  159|         if signal is None:
  160|             return self._no_trade("BREAKOUT")
  161| 
  162|         confidence = min(confidence, 1.0)
  163|         if confidence < min_conf:
  164|             return self._no_trade("BREAKOUT")
  165| 
  166|         regime = "BREAKOUT"
  167| 
  168|         if signal == "BUY":
  169|             # SL below the breakout level (swing_high)
  170|             sl = swing_high - atr * sl_mult
  171|             tp = close + (close - sl) * tp_rr
  172|         else:
  173|             # SL above the breakout level (swing_low)
  174|             sl = swing_low + atr * sl_mult
  175|             tp = close - (sl - close) * tp_rr
  176| 
  177|         sl_pips = self._sl_pips(close, sl)
  178|         lot = self._get_lot_size(sl_pips)
  179|         if lot <= 0.0:
  180|             return self._no_trade(regime)
  181| 
  182|         sl_inr = self._calc_sl_inr(close, sl, lot)
  183|         tp_inr = self._calc_tp_inr(close, tp, lot)
  184|         score = min(disp_strength, 1.0) if disp_strength > 0.0 else 0.5
  185| 
  186|         result = StrategyResult(
  187|             score=score,
  188|             intent="BREAKOUT",
  189|             regime=regime,
  190|             signal=signal,
  191|             confidence=confidence,
  192|             entry=close,
  193|             sl=sl,
  194|             tp=tp,
  195|             sl_inr=sl_inr,
  196|             tp_inr=tp_inr,
  197|             roi_min=self._calc_roi(close, tp, 0.4),
  198|             roi_max=self._calc_roi(close, tp, 1.0),
  199|             strategy_id=self.strategy_id,
  200|             pair=self.pair,
  201|             timeframe=self.timeframe,
  202|         )
  203|         result.validate()
  204|         logger.info(
  205|             "S3 Breakout signal: %s %s vol_ratio=%.2f conf=%.2f sl_inr=INR%.0f",
  206|             signal, self.pair, volume_ratio, confidence, sl_inr,
  207|         )
  208|         return result
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- strategies.base_strategy:BaseStrategy._no_trade  src/strategies/base_strategy.py:190  `def _no_trade(self, regime: str = "UNKNOWN") -> StrategyResult:`  - Standard NO_TRADE return — call when conditions are not met.
- strategies.base_strategy:BaseStrategy._atr_price  src/strategies/base_strategy.py:220  `def _atr_price(features: dict, close: float) -> float:`  - ATR in PRICE units, for SL/TP/range distances.
- strategies.base_strategy:BaseStrategy._sl_pips  src/strategies/base_strategy.py:231  `def _sl_pips(self, entry: float, sl: float) -> float:`
- strategies.base_strategy:BaseStrategy._get_lot_size  src/strategies/base_strategy.py:135  `def _get_lot_size(self, sl_pips: float) -> float:`  - ATR-based position sizing: maximum lots before sl_inr exceeds cap.
- strategies.base_strategy:BaseStrategy._calc_sl_inr  src/strategies/base_strategy.py:163  `def _calc_sl_inr(self, entry: float, sl: float, lot_size: float) -> float:`  - INR loss if SL is hit.
- strategies.base_strategy:BaseStrategy._calc_tp_inr  src/strategies/base_strategy.py:171  `def _calc_tp_inr(self, entry: float, tp: float, lot_size: float) -> float:`  - INR gain if TP is hit.
- strategies.base_strategy:BaseStrategy._calc_roi  src/strategies/base_strategy.py:179  `def _calc_roi(self, entry: float, tp: float, fill_fraction: float = 1.0) -> float:`  - Expected ROI as a percentage of capital deployed.
TRIVIAL (omitted, <= 4 lines): S03Breakout.strategy_id

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314], ?.validate[7], strategies.strategy_result.StrategyResult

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

