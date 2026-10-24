
============================== PACKET A-0310 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0310 (tier A) - root strategies.s04_stat_arb:S04StatArb.__init__
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): S04StatArb.__init__ -> _load_s4_cfg -> S04StatArb.strategy_id [i] -> S04StatArb.compute [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.s04_stat_arb:S04StatArb.__init__  (src/strategies/s04_stat_arb.py:70-85)
   70|     def __init__(
   71|         self,
   72|         pair: str,
   73|         timeframe: str,
   74|         config: Optional[dict] = None,
   75|     ) -> None:
   76|         super().__init__(pair, timeframe, config)
   77|         if config is not None:
   78|             self._cfg_s4 = require_all(
   79|                 config, _S04StatArb_KEYS,
   80|                 section_name="strategy_engine.s04_stat_arb", consumer="S04StatArb",
   81|             )
   82|         else:
   83|             if not S04StatArb._cfg_s4:
   84|                 S04StatArb._cfg_s4 = _load_s4_cfg()
   85|             self._cfg_s4 = S04StatArb._cfg_s4

### strategies.s04_stat_arb:_load_s4_cfg  (src/strategies/s04_stat_arb.py:48-57)
   48| def _load_s4_cfg() -> dict:
   49|     se = get_prod_section("strategy_engine")
   50|     if "s04_stat_arb" not in se:
   51|         raise ConfigKeyMissingError(
   52|             ["s04_stat_arb"], section="strategy_engine", consumer="S04StatArb",
   53|         )
   54|     return require_all(
   55|         se["s04_stat_arb"], _S04StatArb_KEYS,
   56|         section_name="strategy_engine.s04_stat_arb", consumer="S04StatArb",
   57|     )

### strategies.s04_stat_arb:S04StatArb.compute  (src/strategies/s04_stat_arb.py:91-192)
   91|     def compute(self, features: dict, candle: dict) -> StrategyResult:
   92|         cfg = self._cfg_s4
   93|         z_entry: float = float(cfg["z_entry_threshold"])
   94|         sl_mult: float = float(cfg["sl_atr_mult"])
   95|         tp_rr: float = float(cfg["tp_rr_ratio"])
   96|         min_conf: float = float(cfg["min_confidence"])
   97|         trend_filter: bool = bool(cfg["trend_filter"])
   98| 
   99|         ema_fast = float(features.get("ema_fast", 0.0))
  100|         ema_slow = float(features.get("ema_slow", 0.0))
  101|         atr = float(features.get("atr", 0.0))
  102|         close = float(candle["close"])
  103|         atr_px = self._atr_price(features, close)   # price-unit ATR for SL; z-score keeps relative `atr`
  104| 
  105|         if close <= 0.0 or atr <= 0.0 or ema_fast <= 0.0 or ema_slow <= 0.0:
  106|             return self._no_trade("UNKNOWN")
  107| 
  108|         ema_spread = ema_fast - ema_slow
  109|         z_score = ema_spread / atr
  110| 
  111|         if abs(z_score) < z_entry:
  112|             return self._no_trade("RANGING")
  113| 
  114|         trend = str(features.get("trend_bias", "neutral")).lower()
  115|         rsi = float(features.get("rsi_14", 50.0))
  116|         momentum = float(features.get("momentum_score", 0.0))
  117| 
  118|         signal: Optional[str] = None
  119| 
  120|         # Spread overextended upward → expect reversion → SELL
  121|         if z_score > z_entry:
  122|             # Trend filter: don't fade a strong bullish trend
  123|             if trend_filter and trend == "bullish":
  124|                 return self._no_trade("RANGING")
  125|             signal = "SELL"
  126| 
  127|         # Spread overextended downward → expect reversion → BUY
  128|         elif z_score < -z_entry:
  129|             if trend_filter and trend == "bearish":
  130|                 return self._no_trade("RANGING")
  131|             signal = "BUY"
  132| 
  133|         if signal is None:
  134|             return self._no_trade("RANGING")
  135| 
  136|         # Confidence
  137|         excess = max(abs(z_score) - z_entry, 0.0)
  138|         confidence = 0.55 + min(excess * 0.10, 0.20)
  139|         if signal == "BUY" and rsi < 45.0:
  140|             confidence += 0.05
  141|         elif signal == "SELL" and rsi > 55.0:
  142|             confidence += 0.05
  143|         if signal == "BUY" and momentum < -0.2:
  144|             confidence += 0.05
  145|         elif signal == "SELL" and momentum > 0.2:
  146|             confidence += 0.05
  147|         confidence = min(confidence, 1.0)
  148| 
  149|         if confidence < min_conf:
  150|             return self._no_trade("RANGING")
  151| 
  152|         regime = "RANGING"
  153| 
  154|         if signal == "BUY":
  155|             sl = close - atr_px * sl_mult
  156|             tp = close + (close - sl) * tp_rr
  157|         else:
  158|             sl = close + atr_px * sl_mult
  159|             tp = close - (sl - close) * tp_rr
  160| 
  161|         sl_pips = self._sl_pips(close, sl)
  162|         lot = self._get_lot_size(sl_pips)
  163|         if lot <= 0.0:
  164|             return self._no_trade(regime)
  165| 
  166|         sl_inr = self._calc_sl_inr(close, sl, lot)
  167|         tp_inr = self._calc_tp_inr(close, tp, lot)
  168|         score = min(abs(z_score) / (z_entry * 2), 1.0)
  169| 
  170|         result = StrategyResult(
  171|             score=score,
  172|             intent="REVERSAL",
  173|             regime=regime,
  174|             signal=signal,
  175|             confidence=confidence,
  176|             entry=close,
  177|             sl=sl,
  178|             tp=tp,
  179|             sl_inr=sl_inr,
  180|             tp_inr=tp_inr,
  181|             roi_min=self._calc_roi(close, tp, 0.4),
  182|             roi_max=self._calc_roi(close, tp, 1.0),
  183|             strategy_id=self.strategy_id,
  184|             pair=self.pair,
  185|             timeframe=self.timeframe,
  186|         )
  187|         result.validate()
  188|         logger.info(
  189|             "S4 StatArb signal: %s %s z=%.2f conf=%.2f sl_inr=INR%.0f",
  190|             signal, self.pair, z_score, confidence, sl_inr,
  191|         )
  192|         return result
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
TRIVIAL (omitted, <= 4 lines): S04StatArb.strategy_id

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


============================== PACKET A-0313 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0313 (tier A) - root strategies.s07_news_sentiment:S07NewsSentiment.__init__
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): S07NewsSentiment.__init__ -> _load_s7_cfg -> S07NewsSentiment.strategy_id [i] -> S07NewsSentiment.compute [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.s07_news_sentiment:S07NewsSentiment.__init__  (src/strategies/s07_news_sentiment.py:78-93)
   78|     def __init__(
   79|         self,
   80|         pair: str,
   81|         timeframe: str,
   82|         config: Optional[dict] = None,
   83|     ) -> None:
   84|         super().__init__(pair, timeframe, config)
   85|         if config is not None:
   86|             self._cfg_s7 = require_all(
   87|                 config, _S07NewsSentiment_KEYS,
   88|                 section_name="strategy_engine.s07_news_sentiment", consumer="S07NewsSentiment",
   89|             )
   90|         else:
   91|             if not S07NewsSentiment._cfg_s7:
   92|                 S07NewsSentiment._cfg_s7 = _load_s7_cfg()
   93|             self._cfg_s7 = S07NewsSentiment._cfg_s7

### strategies.s07_news_sentiment:_load_s7_cfg  (src/strategies/s07_news_sentiment.py:55-64)
   55| def _load_s7_cfg() -> dict:
   56|     se = get_prod_section("strategy_engine")
   57|     if "s07_news_sentiment" not in se:
   58|         raise ConfigKeyMissingError(
   59|             ["s07_news_sentiment"], section="strategy_engine", consumer="S07NewsSentiment",
   60|         )
   61|     return require_all(
   62|         se["s07_news_sentiment"], _S07NewsSentiment_KEYS,
   63|         section_name="strategy_engine.s07_news_sentiment", consumer="S07NewsSentiment",
   64|     )

### strategies.s07_news_sentiment:S07NewsSentiment.compute  (src/strategies/s07_news_sentiment.py:99-205)
   99|     def compute(self, features: dict, candle: dict) -> StrategyResult:
  100|         cfg = self._cfg_s7
  101|         news_vol_ratio: float = float(cfg["news_volatility_ratio"])
  102|         max_spread: float = float(cfg["max_spread_pct"])
  103|         zone_min: float = float(cfg["zone_strength_min"])
  104|         sl_mult: float = float(cfg["sl_atr_mult"])
  105|         tp_rr: float = float(cfg["tp_rr_ratio"])
  106|         min_conf: float = float(cfg["min_confidence"])
  107| 
  108|         volatility_ratio = float(features.get("volatility_ratio", 1.0))
  109|         spread_pct = float(features.get("spread_pct", 0.0))
  110| 
  111|         # Layer 1: news veto
  112|         if volatility_ratio >= news_vol_ratio:
  113|             logger.debug(
  114|                 "S7 news guard: vol_ratio=%.2f >= %.2f — NO_TRADE",
  115|                 volatility_ratio, news_vol_ratio,
  116|             )
  117|             return self._no_trade("VOLATILE")
  118|         if spread_pct > max_spread:
  119|             logger.debug(
  120|                 "S7 news guard: spread=%.5f > %.5f — NO_TRADE",
  121|                 spread_pct, max_spread,
  122|             )
  123|             return self._no_trade("VOLATILE")
  124| 
  125|         # Layer 2: zone-confirmed trend
  126|         trend = str(features.get("trend_bias", "neutral")).lower()
  127|         zone_strength = float(features.get("zone_strength", 0.0))
  128|         trend_strength_z = float(features.get("trend_strength_z", 0.0))
  129|         momentum = float(features.get("momentum_score", 0.0))
  130|         bos = bool(features.get("break_of_structure", False))
  131|         volume_ratio = float(features.get("volume_ratio", 1.0))
  132| 
  133|         if trend == "neutral" or zone_strength < zone_min:
  134|             return self._no_trade("RANGING")
  135| 
  136|         signal: Optional[str] = None
  137|         if trend == "bullish":
  138|             signal = "BUY"
  139|         elif trend == "bearish":
  140|             signal = "SELL"
  141|         else:
  142|             return self._no_trade("RANGING")
  143| 
  144|         confidence = 0.55
  145|         if trend_strength_z > 0.7:
  146|             confidence += 0.15
  147|         if signal == "BUY" and momentum > 0.3:
  148|             confidence += 0.10
  149|         elif signal == "SELL" and momentum < -0.3:
  150|             confidence += 0.10
  151|         if bos:
  152|             confidence += 0.10
  153|         if volume_ratio > 1.2:
  154|             confidence += 0.05
  155|         confidence = min(confidence, 1.0)
  156| 
  157|         if confidence < min_conf:
  158|             return self._no_trade("RANGING")
  159| 
  160|         close = float(candle["close"])
  161|         atr = self._atr_price(features, close)
  162|         if close <= 0.0 or atr <= 0.0:
  163|             return self._no_trade("RANGING")
  164| 
  165|         regime = "TRENDING"
  166| 
  167|         if signal == "BUY":
  168|             sl = close - atr * sl_mult
  169|             tp = close + (close - sl) * tp_rr
  170|         else:
  171|             sl = close + atr * sl_mult
  172|             tp = close - (sl - close) * tp_rr
  173| 
  174|         sl_pips = self._sl_pips(close, sl)
  175|         lot = self._get_lot_size(sl_pips)
  176|         if lot <= 0.0:
  177|             return self._no_trade(regime)
  178| 
  179|         sl_inr = self._calc_sl_inr(close, sl, lot)
  180|         tp_inr = self._calc_tp_inr(close, tp, lot)
  181|         score = min(zone_strength * trend_strength_z, 1.0) if trend_strength_z > 0 else zone_strength
  182| 
  183|         result = StrategyResult(
  184|             score=score,
  185|             intent="PULLBACK",
  186|             regime=regime,
  187|             signal=signal,
  188|             confidence=confidence,
  189|             entry=close,
  190|             sl=sl,
  191|             tp=tp,
  192|             sl_inr=sl_inr,
  193|             tp_inr=tp_inr,
  194|             roi_min=self._calc_roi(close, tp, 0.4),
  195|             roi_max=self._calc_roi(close, tp, 1.0),
  196|             strategy_id=self.strategy_id,
  197|             pair=self.pair,
  198|             timeframe=self.timeframe,
  199|         )
  200|         result.validate()
  201|         logger.info(
  202|             "S7 News+Trend signal: %s %s zone=%.2f conf=%.2f sl_inr=INR%.0f",
  203|             signal, self.pair, zone_strength, confidence, sl_inr,
  204|         )
  205|         return result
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
TRIVIAL (omitted, <= 4 lines): S07NewsSentiment.strategy_id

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


============================== PACKET A-0314 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0314 (tier A) - root strategies.s08_ml_ensemble:S08MLEnsemble.__init__
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): S08MLEnsemble.__init__ -> _load_s8_cfg -> S08MLEnsemble.strategy_id [i] -> S08MLEnsemble.compute [i] -> S08MLEnsemble._feature_score -> S08MLEnsemble._vote_signal
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.s08_ml_ensemble:S08MLEnsemble.__init__  (src/strategies/s08_ml_ensemble.py:91-106)
   91|     def __init__(
   92|         self,
   93|         pair: str,
   94|         timeframe: str,
   95|         config: Optional[dict] = None,
   96|     ) -> None:
   97|         super().__init__(pair, timeframe, config)
   98|         if config is not None:
   99|             self._cfg_s8 = require_all(
  100|                 config, _S08MLEnsemble_KEYS,
  101|                 section_name="strategy_engine.s08_ml_ensemble", consumer="S08MLEnsemble",
  102|             )
  103|         else:
  104|             if not S08MLEnsemble._cfg_s8:
  105|                 S08MLEnsemble._cfg_s8 = _load_s8_cfg()
  106|             self._cfg_s8 = S08MLEnsemble._cfg_s8

### strategies.s08_ml_ensemble:_load_s8_cfg  (src/strategies/s08_ml_ensemble.py:69-78)
   69| def _load_s8_cfg() -> dict:
   70|     se = get_prod_section("strategy_engine")
   71|     if "s08_ml_ensemble" not in se:
   72|         raise ConfigKeyMissingError(
   73|             ["s08_ml_ensemble"], section="strategy_engine", consumer="S08MLEnsemble",
   74|         )
   75|     return require_all(
   76|         se["s08_ml_ensemble"], _S08MLEnsemble_KEYS,
   77|         section_name="strategy_engine.s08_ml_ensemble", consumer="S08MLEnsemble",
   78|     )

### strategies.s08_ml_ensemble:S08MLEnsemble.compute  (src/strategies/s08_ml_ensemble.py:112-203)
  112|     def compute(self, features: dict, candle: dict) -> StrategyResult:
  113|         cfg = self._cfg_s8
  114|         min_score: float = float(cfg["min_score"])
  115|         sl_mult: float = float(cfg["sl_atr_mult"])
  116|         tp_rr: float = float(cfg["tp_rr_ratio"])
  117|         min_conf: float = float(cfg["min_confidence"])
  118|         bn_weight: float = float(cfg["bitnet_weight"])
  119|         feat_weight: float = float(cfg["feature_weight"])
  120| 
  121|         close = float(candle["close"])
  122|         atr = float(features.get("atr", 0.0))
  123|         atr_px = self._atr_price(features, close)   # price-unit ATR for SL; score/BitNet keep relative `atr`
  124|         if close <= 0.0 or atr <= 0.0:
  125|             return self._no_trade("UNKNOWN")
  126| 
  127|         feature_score = self._feature_score(features, atr, cfg)
  128| 
  129|         # Blend with BitNet when available
  130|         if _BITNET_AVAILABLE:
  131|             try:
  132|                 # bitnet_score() uses hard key access on 6 canonical keys
  133|                 raw = _bitnet_score({
  134|                     "body_ratio":          float(features.get("body_ratio", 0.0)),
  135|                     "retest_depth":        float(features.get("retest_depth", 0.0)),
  136|                     "disp_strength":       float(features.get("disp_strength", 0.0)),
  137|                     "atr":                 atr,
  138|                     "candles_since_sweep": int(features.get("candles_since_sweep", 0)),
  139|                     "double_sweep":        float(bool(features.get("double_sweep", False))),
  140|                 })
  141|                 bn_val = float(raw) if isinstance(raw, (int, float)) else float(raw.get("score", 0.5))
  142|                 ensemble_score = bn_weight * bn_val + feat_weight * feature_score
  143|             except Exception as exc:
  144|                 logger.warning("S8: BitNet call failed (%s) — feature scorer only", exc)
  145|                 ensemble_score = feature_score
  146|         else:
  147|             ensemble_score = feature_score
  148| 
  149|         ensemble_score = min(max(ensemble_score, 0.0), 1.0)
  150| 
  151|         if ensemble_score < min_score:
  152|             return self._no_trade("UNKNOWN")
  153| 
  154|         signal = self._vote_signal(features)
  155|         if signal is None:
  156|             return self._no_trade("UNKNOWN")
  157| 
  158|         trend = str(features.get("trend_bias", "neutral")).lower()
  159|         regime = "TRENDING" if trend in ("bullish", "bearish") else "RANGING"
  160| 
  161|         confidence = 0.50 + ensemble_score * 0.50
  162|         confidence = min(confidence, 1.0)
  163|         if confidence < min_conf:
  164|             return self._no_trade(regime)
  165| 
  166|         if signal == "BUY":
  167|             sl = close - atr_px * sl_mult
  168|             tp = close + (close - sl) * tp_rr
  169|         else:
  170|             sl = close + atr_px * sl_mult
  171|             tp = close - (sl - close) * tp_rr
  172| 
  173|         sl_pips = self._sl_pips(close, sl)
  174|         lot = self._get_lot_size(sl_pips)
  175|         if lot <= 0.0:
  176|             return self._no_trade(regime)
  177| 
  178|         sl_inr = self._calc_sl_inr(close, sl, lot)
  179|         tp_inr = self._calc_tp_inr(close, tp, lot)
  180| 
  181|         result = StrategyResult(
  182|             score=ensemble_score,
  183|             intent="BREAKOUT" if regime == "TRENDING" else "PULLBACK",
  184|             regime=regime,
  185|             signal=signal,
  186|             confidence=confidence,
  187|             entry=close,
  188|             sl=sl,
  189|             tp=tp,
  190|             sl_inr=sl_inr,
  191|             tp_inr=tp_inr,
  192|             roi_min=self._calc_roi(close, tp, 0.4),
  193|             roi_max=self._calc_roi(close, tp, 1.0),
  194|             strategy_id=self.strategy_id,
  195|             pair=self.pair,
  196|             timeframe=self.timeframe,
  197|         )
  198|         result.validate()
  199|         logger.info(
  200|             "S8 ML signal: %s %s score=%.3f conf=%.2f sl_inr=INR%.0f bitnet=%s",
  201|             signal, self.pair, ensemble_score, confidence, sl_inr, _BITNET_AVAILABLE,
  202|         )
  203|         return result

### strategies.s08_ml_ensemble:S08MLEnsemble._feature_score  (src/strategies/s08_ml_ensemble.py:207-229)
  207|     def _feature_score(self, features: dict, atr: float, cfg: dict) -> float:
  208|         """Weighted combination of five normalised sub-scores."""
  209|         w_rsi = float(cfg["rsi_weight"])
  210|         w_mom = float(cfg["momentum_weight"])
  211|         w_macd = float(cfg["macd_weight"])
  212|         w_vol = float(cfg["volume_weight"])
  213|         w_trend = float(cfg["trend_weight"])
  214| 
  215|         rsi = float(features.get("rsi_14", 50.0))
  216|         momentum = float(features.get("momentum_score", 0.0))
  217|         macd_hist = float(features.get("macd_hist_z", 0.0))   # v4.0: v3.0 emitted the z-score under `macd_hist`
  218|         volume_ratio = float(features.get("volume_ratio", 1.0))
  219|         trend_strength_z = float(features.get("trend_strength_z", 0.0))
  220| 
  221|         rsi_score = abs(rsi - 50.0) / 50.0
  222|         mom_score = min(abs(momentum), 1.0)
  223|         # MACD hist is ~100x smaller than ATR; scale divisor accordingly
  224|         macd_score = abs(math.tanh(macd_hist / (atr * 0.1))) if atr > 0 else 0.0
  225|         vol_score = min(volume_ratio / 2.0, 1.0)
  226|         trend_score = min(abs(trend_strength_z), 1.0)
  227| 
  228|         return (w_rsi * rsi_score + w_mom * mom_score + w_macd * macd_score
  229|                 + w_vol * vol_score + w_trend * trend_score)

### strategies.s08_ml_ensemble:S08MLEnsemble._vote_signal  (src/strategies/s08_ml_ensemble.py:231-248)
  231|     def _vote_signal(self, features: dict) -> Optional[str]:
  232|         """Majority vote across four directional indicators."""
  233|         trend = str(features.get("trend_bias", "neutral")).lower()
  234|         rsi = float(features.get("rsi_14", 50.0))
  235|         macd_hist = float(features.get("macd_hist_z", 0.0))   # v4.0: v3.0 emitted the z-score under `macd_hist`
  236|         momentum = float(features.get("momentum_score", 0.0))
  237| 
  238|         votes = 0
  239|         votes += 1 if trend == "bullish" else (-1 if trend == "bearish" else 0)
  240|         votes += 1 if rsi < 45.0 else (-1 if rsi > 55.0 else 0)
  241|         votes += 1 if macd_hist > 0 else (-1 if macd_hist < 0 else 0)
  242|         votes += 1 if momentum > 0 else (-1 if momentum < 0 else 0)
  243| 
  244|         if votes > 0:
  245|             return "BUY"
  246|         if votes < 0:
  247|             return "SELL"
  248|         return None
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- bitnet.bitnet_inference:bitnet_score  src/bitnet/bitnet_inference.py:325  `def bitnet_score(features: dict) -> float:`  - Input:  CRT features dict (canonical keys only)
- strategies.base_strategy:BaseStrategy._atr_price  src/strategies/base_strategy.py:220  `def _atr_price(features: dict, close: float) -> float:`  - ATR in PRICE units, for SL/TP/range distances.
- strategies.base_strategy:BaseStrategy._no_trade  src/strategies/base_strategy.py:190  `def _no_trade(self, regime: str = "UNKNOWN") -> StrategyResult:`  - Standard NO_TRADE return — call when conditions are not met.
- strategies.base_strategy:BaseStrategy._sl_pips  src/strategies/base_strategy.py:231  `def _sl_pips(self, entry: float, sl: float) -> float:`
- strategies.base_strategy:BaseStrategy._get_lot_size  src/strategies/base_strategy.py:135  `def _get_lot_size(self, sl_pips: float) -> float:`  - ATR-based position sizing: maximum lots before sl_inr exceeds cap.
- strategies.base_strategy:BaseStrategy._calc_sl_inr  src/strategies/base_strategy.py:163  `def _calc_sl_inr(self, entry: float, sl: float, lot_size: float) -> float:`  - INR loss if SL is hit.
- strategies.base_strategy:BaseStrategy._calc_tp_inr  src/strategies/base_strategy.py:171  `def _calc_tp_inr(self, entry: float, tp: float, lot_size: float) -> float:`  - INR gain if TP is hit.
- strategies.base_strategy:BaseStrategy._calc_roi  src/strategies/base_strategy.py:179  `def _calc_roi(self, entry: float, tp: float, fill_fraction: float = 1.0) -> float:`  - Expected ROI as a percentage of capital deployed.
TRIVIAL (omitted, <= 4 lines): S08MLEnsemble.strategy_id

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


============================== PACKET A-0315 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0315 (tier A) - root strategies.s09_pattern_recog:S09PatternRecog.__init__
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): S09PatternRecog.__init__ -> _load_s9_cfg -> S09PatternRecog.strategy_id [i] -> S09PatternRecog.compute [i] -> S09PatternRecog._detect_pattern -> S09PatternRecog._check_engulfing -> S09PatternRecog._check_single_candle
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.s09_pattern_recog:S09PatternRecog.__init__  (src/strategies/s09_pattern_recog.py:74-90)
   74|     def __init__(
   75|         self,
   76|         pair: str,
   77|         timeframe: str,
   78|         config: Optional[dict] = None,
   79|     ) -> None:
   80|         super().__init__(pair, timeframe, config)
   81|         self._candle_buf: deque = deque(maxlen=3)
   82|         if config is not None:
   83|             self._cfg_s9 = require_all(
   84|                 config, _S09PatternRecog_KEYS,
   85|                 section_name="strategy_engine.s09_pattern_recog", consumer="S09PatternRecog",
   86|             )
   87|         else:
   88|             if not S09PatternRecog._cfg_s9:
   89|                 S09PatternRecog._cfg_s9 = _load_s9_cfg()
   90|             self._cfg_s9 = S09PatternRecog._cfg_s9

### strategies.s09_pattern_recog:_load_s9_cfg  (src/strategies/s09_pattern_recog.py:51-60)
   51| def _load_s9_cfg() -> dict:
   52|     se = get_prod_section("strategy_engine")
   53|     if "s09_pattern_recog" not in se:
   54|         raise ConfigKeyMissingError(
   55|             ["s09_pattern_recog"], section="strategy_engine", consumer="S09PatternRecog",
   56|         )
   57|     return require_all(
   58|         se["s09_pattern_recog"], _S09PatternRecog_KEYS,
   59|         section_name="strategy_engine.s09_pattern_recog", consumer="S09PatternRecog",
   60|     )

### strategies.s09_pattern_recog:S09PatternRecog.compute  (src/strategies/s09_pattern_recog.py:98-179)
   98|     def compute(self, features: dict, candle: dict) -> StrategyResult:
   99|         self._candle_buf.append(candle)
  100| 
  101|         cfg = self._cfg_s9
  102|         wick_mult: float = float(cfg["hammer_wick_mult"])
  103|         engulf_mult: float = float(cfg["engulf_body_mult"])
  104|         sl_mult: float = float(cfg["sl_atr_mult"])
  105|         tp_rr: float = float(cfg["tp_rr_ratio"])
  106|         min_conf: float = float(cfg["min_confidence"])
  107| 
  108|         pattern, signal, base_conf = self._detect_pattern(
  109|             candle, features, wick_mult, engulf_mult
  110|         )
  111|         if signal is None or pattern is None:
  112|             return self._no_trade("UNKNOWN")
  113| 
  114|         # Confidence adjustments
  115|         trend = str(features.get("trend_bias", "neutral")).lower()
  116|         momentum = float(features.get("momentum_score", 0.0))
  117|         volume_ratio = float(features.get("volume_ratio", 1.0))
  118| 
  119|         confidence = base_conf
  120|         if signal == "BUY" and trend == "bullish":
  121|             confidence += 0.10
  122|         elif signal == "SELL" and trend == "bearish":
  123|             confidence += 0.10
  124|         if signal == "BUY" and momentum > 0.5:
  125|             confidence += 0.10
  126|         elif signal == "SELL" and momentum < -0.5:
  127|             confidence += 0.10
  128|         if volume_ratio > 1.2:
  129|             confidence += 0.05
  130|         confidence = min(confidence, 1.0)
  131| 
  132|         if confidence < min_conf:
  133|             return self._no_trade("UNKNOWN")
  134| 
  135|         close = float(candle["close"])
  136|         atr = self._atr_price(features, close)
  137|         if close <= 0.0 or atr <= 0.0:
  138|             return self._no_trade("UNKNOWN")
  139| 
  140|         regime = "TRENDING" if trend in ("bullish", "bearish") else "RANGING"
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
  156| 
  157|         result = StrategyResult(
  158|             score=float(features.get("pattern_score", base_conf)),
  159|             intent="REVERSAL",
  160|             regime=regime,
  161|             signal=signal,
  162|             confidence=confidence,
  163|             entry=close,
  164|             sl=sl,
  165|             tp=tp,
  166|             sl_inr=sl_inr,
  167|             tp_inr=tp_inr,
  168|             roi_min=self._calc_roi(close, tp, 0.4),
  169|             roi_max=self._calc_roi(close, tp, 1.0),
  170|             strategy_id=self.strategy_id,
  171|             pair=self.pair,
  172|             timeframe=self.timeframe,
  173|         )
  174|         result.validate()
  175|         logger.info(
  176|             "S9 pattern=%s signal=%s %s conf=%.2f sl_inr=INR%.0f",
  177|             pattern, signal, self.pair, confidence, sl_inr,
  178|         )
  179|         return result

### strategies.s09_pattern_recog:S09PatternRecog._detect_pattern  (src/strategies/s09_pattern_recog.py:183-202)
  183|     def _detect_pattern(
  184|         self,
  185|         candle: dict,
  186|         features: dict,
  187|         wick_mult: float,
  188|         engulf_mult: float,
  189|     ) -> Tuple[Optional[str], Optional[str], float]:
  190|         """
  191|         Returns (pattern_name, signal, base_confidence) or (None, None, 0.0).
  192|         Checks multi-candle patterns first (higher priority), then single.
  193|         """
  194|         # Multi-candle: requires >= 2 candles in buffer
  195|         if len(self._candle_buf) >= 2:
  196|             prev = self._candle_buf[-2]
  197|             result = self._check_engulfing(prev, candle, engulf_mult)
  198|             if result[0]:
  199|                 return result
  200| 
  201|         # Single-candle patterns from features or raw OHLCV
  202|         return self._check_single_candle(candle, features, wick_mult)

### strategies.s09_pattern_recog:S09PatternRecog._check_engulfing  (src/strategies/s09_pattern_recog.py:204-240)
  204|     def _check_engulfing(
  205|         self,
  206|         prev: dict,
  207|         curr: dict,
  208|         engulf_mult: float,
  209|     ) -> Tuple[Optional[str], Optional[str], float]:
  210|         p_open = float(prev["open"])
  211|         p_close = float(prev["close"])
  212|         c_open = float(curr["open"])
  213|         c_close = float(curr["close"])
  214| 
  215|         if any(v <= 0.0 for v in [p_open, p_close, c_open, c_close]):
  216|             return None, None, 0.0
  217| 
  218|         prev_body = abs(p_close - p_open)
  219|         curr_body = abs(c_close - c_open)
  220| 
  221|         if prev_body <= 0.0:
  222|             return None, None, 0.0
  223| 
  224|         # Bullish engulfing: prev bearish, curr bullish, curr body > prev body
  225|         if (p_close < p_open
  226|                 and c_close > c_open
  227|                 and c_close >= p_open
  228|                 and c_open <= p_close
  229|                 and curr_body >= prev_body * engulf_mult):
  230|             return "BULLISH_ENGULFING", "BUY", 0.60
  231| 
  232|         # Bearish engulfing: prev bullish, curr bearish, curr body > prev body
  233|         if (p_close > p_open
  234|                 and c_close < c_open
  235|                 and c_close <= p_open
  236|                 and c_open >= p_close
  237|                 and curr_body >= prev_body * engulf_mult):
  238|             return "BEARISH_ENGULFING", "SELL", 0.60
  239| 
  240|         return None, None, 0.0

### strategies.s09_pattern_recog:S09PatternRecog._check_single_candle  (src/strategies/s09_pattern_recog.py:242-288)
  242|     def _check_single_candle(
  243|         self,
  244|         candle: dict,
  245|         features: dict,
  246|         wick_mult: float,
  247|     ) -> Tuple[Optional[str], Optional[str], float]:
  248|         o = float(candle["open"])
  249|         h = float(candle["high"])
  250|         l = float(candle["low"])
  251|         c = float(candle["close"])
  252| 
  253|         if any(v <= 0.0 for v in [o, h, l, c]) or h <= l:
  254|             return None, None, 0.0
  255| 
  256|         body = abs(c - o)
  257|         upper_wick = h - max(o, c)
  258|         lower_wick = min(o, c) - l
  259|         total_range = h - l
  260| 
  261|         if total_range <= 0.0:
  262|             return None, None, 0.0
  263| 
  264|         body_pct = body / total_range
  265| 
  266|         # Bullish Marubozu — strong bull candle, minimal wicks
  267|         if c > o and body_pct > 0.85 and upper_wick < body * 0.1:
  268|             return "BULL_MARUBOZU", "BUY", 0.55
  269| 
  270|         # Bearish Marubozu — strong bear candle, minimal wicks
  271|         if c < o and body_pct > 0.85 and lower_wick < body * 0.1:
  272|             return "BEAR_MARUBOZU", "SELL", 0.55
  273| 
  274|         # Hammer — small body, long lower wick, small upper wick (< 15% range)
  275|         if (body > 0.0
  276|                 and lower_wick >= body * wick_mult
  277|                 and upper_wick <= total_range * 0.15
  278|                 and body_pct < 0.4):
  279|             return "HAMMER", "BUY", 0.55
  280| 
  281|         # Shooting star — small body, long upper wick, small lower wick (< 15% range)
  282|         if (body > 0.0
  283|                 and upper_wick >= body * wick_mult
  284|                 and lower_wick <= total_range * 0.15
  285|                 and body_pct < 0.4):
  286|             return "SHOOTING_STAR", "SELL", 0.55
  287| 
  288|         return None, None, 0.0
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
TRIVIAL (omitted, <= 4 lines): S09PatternRecog.strategy_id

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


============================== PACKET A-0316 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0316 (tier A) - root strategies.s10_trap_strategy:S10TrapStrategy.__init__
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): S10TrapStrategy.__init__ -> _load_s10_cfg -> S10TrapStrategy.strategy_id [i] -> S10TrapStrategy.compute [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.s10_trap_strategy:S10TrapStrategy.__init__  (src/strategies/s10_trap_strategy.py:82-97)
   82|     def __init__(
   83|         self,
   84|         pair: str,
   85|         timeframe: str,
   86|         config: Optional[dict] = None,
   87|     ) -> None:
   88|         super().__init__(pair, timeframe, config)
   89|         if config is not None:
   90|             self._cfg_s10 = require_all(
   91|                 config, _S10TrapStrategy_KEYS,
   92|                 section_name="strategy_engine.s10_trap", consumer="S10TrapStrategy",
   93|             )
   94|         else:
   95|             if not S10TrapStrategy._cfg_s10:
   96|                 S10TrapStrategy._cfg_s10 = _load_s10_cfg()
   97|             self._cfg_s10 = S10TrapStrategy._cfg_s10

### strategies.s10_trap_strategy:_load_s10_cfg  (src/strategies/s10_trap_strategy.py:60-69)
   60| def _load_s10_cfg() -> dict:
   61|     se = get_prod_section("strategy_engine")
   62|     if "s10_trap" not in se:
   63|         raise ConfigKeyMissingError(
   64|             ["s10_trap"], section="strategy_engine", consumer="S10TrapStrategy",
   65|         )
   66|     return require_all(
   67|         se["s10_trap"], _S10TrapStrategy_KEYS,
   68|         section_name="strategy_engine.s10_trap", consumer="S10TrapStrategy",
   69|     )

### strategies.s10_trap_strategy:S10TrapStrategy.compute  (src/strategies/s10_trap_strategy.py:103-217)
  103|     def compute(self, features: dict, candle: dict) -> StrategyResult:
  104|         cfg = self._cfg_s10
  105|         min_disp: float = float(cfg["trap_min_disp_strength"])
  106|         rev_body: float = float(cfg["reversal_body_ratio"])
  107|         sl_mult: float = float(cfg["sl_atr_mult"])
  108|         tp_rr: float = float(cfg["tp_rr_ratio"])
  109|         min_conf: float = float(cfg["min_confidence"])
  110|         max_age: int = int(cfg["max_candles_since_sweep"])
  111| 
  112|         sweep = bool(features.get("sweep_detected", False))
  113|         if not sweep:
  114|             return self._no_trade("UNKNOWN")
  115| 
  116|         higher_high = bool(features.get("higher_high", False))
  117|         lower_low = bool(features.get("lower_low", False))
  118|         liquidity_sweep = bool(features.get("liquidity_sweep", False))
  119|         double_sweep = bool(features.get("double_sweep", False))
  120|         body_ratio = float(features.get("body_ratio", 0.0))
  121|         disp_strength = float(features.get("disp_strength", 0.0))
  122|         candles_since = int(features.get("candles_since_sweep", 0))
  123|         volume_ratio = float(features.get("volume_ratio", 1.0))
  124| 
  125|         swing_high = float(features.get("swing_high", 0.0))
  126|         swing_low = float(features.get("swing_low", 0.0))
  127|         close = float(candle["close"])
  128|         atr = self._atr_price(features, close)
  129| 
  130|         if close <= 0.0 or atr <= 0.0:
  131|             return self._no_trade("UNKNOWN")
  132| 
  133|         # Stale sweep guard
  134|         if candles_since > max_age:
  135|             return self._no_trade("UNKNOWN")
  136| 
  137|         # Reversal candle strength guard
  138|         if body_ratio < rev_body:
  139|             return self._no_trade("UNKNOWN")
  140| 
  141|         signal: Optional[str] = None
  142|         intent: str = "TRAP"
  143| 
  144|         # Bull trap: swept high but closed back below it → SELL
  145|         if higher_high and swing_high > 0.0 and close < swing_high:
  146|             signal = "SELL"
  147| 
  148|         # Bear trap: swept low but closed back above it → BUY
  149|         elif lower_low and swing_low > 0.0 and close > swing_low:
  150|             signal = "BUY"
  151| 
  152|         if signal is None:
  153|             return self._no_trade("UNKNOWN")
  154| 
  155|         # Confidence build-up
  156|         confidence = 0.55
  157|         if liquidity_sweep:
  158|             confidence += 0.15
  159|         if disp_strength > min_disp:
  160|             confidence += 0.10
  161|         if double_sweep:
  162|             confidence += 0.10
  163|         if volume_ratio > 1.5:
  164|             confidence += 0.10
  165|         confidence = min(confidence, 1.0)
  166| 
  167|         if confidence < min_conf:
  168|             return self._no_trade("VOLATILE")
  169| 
  170|         # Classify as LIQ_SWEEP when both liquidity_sweep + double_sweep present
  171|         if liquidity_sweep and double_sweep:
  172|             intent = "LIQ_SWEEP"
  173| 
  174|         # Geometry — SL placed beyond the sweep spike; TP at RR multiple
  175|         if signal == "BUY":
  176|             sl = close - atr * sl_mult
  177|             tp = close + (close - sl) * tp_rr
  178|             regime = "VOLATILE"
  179|         else:
  180|             sl = close + atr * sl_mult
  181|             tp = close - (sl - close) * tp_rr
  182|             regime = "VOLATILE"
  183| 
  184|         sl_pips = self._sl_pips(close, sl)
  185|         lot = self._get_lot_size(sl_pips)
  186|         if lot <= 0.0:
  187|             return self._no_trade(regime)
  188| 
  189|         sl_inr = self._calc_sl_inr(close, sl, lot)
  190|         tp_inr = self._calc_tp_inr(close, tp, lot)
  191|         score = min(disp_strength, 1.0) if disp_strength > 0 else body_ratio
  192| 
  193|         result = StrategyResult(
  194|             score=score,
  195|             intent=intent,
  196|             regime=regime,
  197|             signal=signal,
  198|             confidence=confidence,
  199|             entry=close,
  200|             sl=sl,
  201|             tp=tp,
  202|             sl_inr=sl_inr,
  203|             tp_inr=tp_inr,
  204|             roi_min=self._calc_roi(close, tp, 0.4),
  205|             roi_max=self._calc_roi(close, tp, 1.0),
  206|             strategy_id=self.strategy_id,
  207|             pair=self.pair,
  208|             timeframe=self.timeframe,
  209|             # S10 trap detection uses CRT structure — builder uses CRT-enriched evidence.
  210|             capabilities=frozenset({"transition_path"}),
  211|         )
  212|         result.validate()
  213|         logger.info(
  214|             "S10 TRAP signal: %s %s intent=%s conf=%.2f sl_inr=INR%.0f",
  215|             signal, self.pair, intent, confidence, sl_inr,
  216|         )
  217|         return result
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
TRIVIAL (omitted, <= 4 lines): S10TrapStrategy.strategy_id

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


============================== PACKET A-0317 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0317 (tier A) - root strategies.strategy_intent:InvalidationRule.to_dict
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): InvalidationRule.to_dict -> StrategyIntent.evidence [i] -> StrategyIntent.is_valid [i] -> StrategyIntent.check_invalidation [i] -> InvalidationRule.is_violated [i] -> StrategyIntent.to_dict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### strategies.strategy_intent:InvalidationRule.to_dict  (src/strategies/strategy_intent.py:61-67)
   61|     def to_dict(self) -> dict:
   62|         return {
   63|             "field":       self.field,
   64|             "op":          self.op,
   65|             "value":       self.value,
   66|             "description": self.description,
   67|         }

### strategies.strategy_intent:InvalidationRule.is_violated  (src/strategies/strategy_intent.py:44-59)
   44|     def is_violated(self, features: dict) -> bool:
   45|         """Return True when this rule's condition is met (hypothesis invalidated)."""
   46|         v = features.get(self.field)
   47|         if v is None:
   48|             return False
   49|         try:
   50|             v = float(v)
   51|         except (TypeError, ValueError):
   52|             return False
   53|         return {
   54|             "<":  v < self.value,
   55|             ">":  v > self.value,
   56|             ">=": v >= self.value,
   57|             "<=": v <= self.value,
   58|             "==": v == self.value,
   59|         }.get(self.op, False)

### strategies.strategy_intent:StrategyIntent.to_dict  (src/strategies/strategy_intent.py:121-133)
  121|     def to_dict(self) -> dict:
  122|         """Serialise to JSON-safe dict.  Materialises evidence at call time."""
  123|         return {
  124|             "strategy_id":      self.strategy_id,
  125|             "strategy_family":  self.strategy_family,
  126|             "direction":        self.direction,
  127|             "confidence":       self.confidence,
  128|             "invalidation":     [r.to_dict() for r in self.invalidation],
  129|             "expected_rr":      self.expected_rr,
  130|             "ttl":              self.ttl,
  131|             "source_path_hash": self.source_path_hash,
  132|             "evidence":         self.evidence,  # materialised here
  133|         }
TRIVIAL (omitted, <= 4 lines): StrategyIntent.evidence, StrategyIntent.is_valid, StrategyIntent.check_invalidation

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

