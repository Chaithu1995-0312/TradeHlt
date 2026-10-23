
============================== PACKET A-0286 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0286 (tier A) - root runtime.live_engine_hook:_DailyResetTracker.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _DailyResetTracker.__init__ -> _DailyResetTracker.apply_reset_if_new_day [i] -> _get_live_cfg [i]
- Called from: runtime.live_engine_hook:HookedLiveEngine.process
KNOWN (already recorded - do NOT re-report these):
- F-008: Concept drift is detected but NOT acted on
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla
- F-085: The FeatureStore canonical ingestion boundary never ran on the live path — a missing `global` declaration discarded the singleton, so every 
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 
- F-115: Every strategy sized and placed stops from the CLOSE-RELATIVE `atr` as if it were a price distance, and rounded lots to nearest instead of f

CODE (only these functions are under review; STUBS are context only)
### runtime.live_engine_hook:_DailyResetTracker.apply_reset_if_new_day  (src/runtime/live_engine_hook.py:753-764)
  753|     def apply_reset_if_new_day(self, portfolio_state: dict) -> bool:
  754|         today = datetime.now(timezone.utc).date()
  755|         if self._last_reset_date == today:
  756|             return False
  757|         portfolio_state["trades_today"] = 0
  758|         portfolio_state["daily_loss_pct"] = 0.0
  759|         self._last_reset_date = today
  760|         logger.warning(
  761|             "DailyResetTracker: new UTC day %s — reset trades_today=0, daily_loss_pct=0.0",
  762|             today,
  763|         )
  764|         return True

### runtime.live_engine_hook:_get_live_cfg  (src/runtime/live_engine_hook.py:772-777)
  772| def _get_live_cfg() -> dict:
  773|     global _live_cfg
  774|     if _live_cfg is None:
  775|         _live_cfg = require_section({"live_integration": get_prod_section("live_integration")},
  776|                                     "live_integration", consumer="live_engine_hook")
  777|     return _live_cfg
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): _DailyResetTracker.__init__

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


============================== PACKET A-0287 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0287 (tier A) - root runtime.live_engine_hook:HookedLiveEngine.process
- Intended behaviour (spec):
  [config_layer.execution_planner] (authority: CLAUDE.md 11 (Phase 4), F-072, F-108)
  - Derives entry/SL/TP/RR/TTL from accepted signals; intent-specific TP multipliers and TTLs come from config.
  - SL/TP distances need a PRICE-UNIT ATR: canonical `atr` is close-relative (FM-041), price-unit is atr*close (FM-074).
  - Intent labels include REVERSAL and CONTINUATION; UNKNOWN is a rejection (F-108).
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _get_mt5 -> TelegramBridge.send_signal_alert [i] -> MT5Bridge.send_order [i] -> ConfigRouter.get_fusion_weights [i] -> ExecutionPlannerV1_2.plan [i] -> ExecutionPlannerV1_2._validate_features -> ExecutionPlannerV1_2._validate_prices -> ExecutionPlannerV1_2._derive_intent
- Called from: agent.modes.copilot_mode:_planner_plan, llm_research.forward_tester:run_forward_test, research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.score_bar, runtime.live_engine_hook:HookedLiveEngine._emit_live_io, runtime.live_engine_hook:HookedLiveEngine.process
KNOWN (already recorded - do NOT re-report these):
- F-008: Concept drift is detected but NOT acted on
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla
- F-085: The FeatureStore canonical ingestion boundary never ran on the live path — a missing `global` declaration discarded the singleton, so every 
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion
- F-108: The live-rail planner had no with-trend intent label — 32–41% of bars fell to UNKNOWN and were rejected; three tests had encoded the hole as
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang

CODE (only these functions are under review; STUBS are context only)
### runtime.live_engine_hook:_get_mt5  (src/runtime/live_engine_hook.py:824-832)
  824| def _get_mt5() -> "MT5Bridge | None":
  825|     global _mt5
  826|     if _mt5 is None and _MT5_AVAILABLE and MT5Bridge is not None:
  827|         try:
  828|             _mt5 = MT5Bridge.from_prod_config()
  829|             _mt5.connect()
  830|         except Exception as exc:
  831|             logger.warning("LIVE_HOOK: MT5Bridge init failed (ignored): %s", exc)
  832|     return _mt5

### live.telegram_bridge:TelegramBridge.send_signal_alert  (src/live/telegram_bridge.py:152-179)
  152|     def send_signal_alert(
  153|         self,
  154|         pair: str,
  155|         timeframe: str,
  156|         signal: str,
  157|         confidence: float,
  158|         entry_price: float,
  159|         sl_inr: float,
  160|         tp_inr: float,
  161|         rr_ratio: float,
  162|         strategy_scores: Optional[dict] = None,
  163|     ) -> bool:
  164|         """Format and send a new BUY/SELL signal alert."""
  165|         lines = [
  166|             f"SIGNAL | {pair} {timeframe}",
  167|             f"Action:     {signal}",
  168|             f"Entry:      {entry_price:.5f}",
  169|             f"Confidence: {confidence:.0%}",
  170|             f"SL (INR):   {sl_inr:,.0f}",
  171|             f"TP (INR):   {tp_inr:,.0f}",
  172|             f"RR:         {rr_ratio:.2f}R",
  173|             f"Time:       {_now_iso()}",
  174|         ]
  175|         if strategy_scores:
  176|             top = sorted(strategy_scores.items(), key=lambda x: -x[1])[:3]
  177|             lines.append("Top strategies: " + ", ".join(f"{s}={v:.2f}" for s, v in top))
  178| 
  179|         return self._send("\n".join(lines))

### live.mt5_bridge:MT5Bridge.send_order  (src/live/mt5_bridge.py:169-244)
  169|     def send_order(
  170|         self,
  171|         symbol: str,
  172|         action: str,          # "BUY" | "SELL"
  173|         lot_size: float,
  174|         sl_price: float,
  175|         tp_price: float,
  176|         comment: str = "tradelatest",
  177|     ) -> Optional[int]:
  178|         """
  179|         Place a market order.
  180| 
  181|         Parameters
  182|         ----------
  183|         symbol    MT5 symbol string (e.g. "EURUSD")
  184|         action    "BUY" or "SELL"
  185|         lot_size  Position size in lots (clamped to [lot_min, lot_max])
  186|         sl_price  Stop-loss price
  187|         tp_price  Take-profit price
  188|         comment   Order comment (visible in MT5 trade history)
  189| 
  190|         Returns
  191|         -------
  192|         int ticket number on success, None on failure.
  193|         """
  194|         if not self._enabled:
  195|             logger.debug("MT5Bridge: disabled — order not sent.")
  196|             return None
  197| 
  198|         lot_size = max(self._lot_min, min(self._lot_max, round(lot_size, 2)))
  199|         order_type = self._ORDER_BUY if action.upper() == "BUY" else self._ORDER_SELL
  200| 
  201|         logger.info(
  202|             "MT5Bridge: %s %s lot=%.2f sl=%.5f tp=%.5f %s",
  203|             "DRY-RUN" if self._dry_run else "ORDER",
  204|             symbol, lot_size, sl_price, tp_price, action,
  205|         )
  206| 
  207|         if self._dry_run or not _MT5_AVAILABLE:
  208|             return -1  # sentinel dry-run ticket
  209| 
  210|         try:
  211|             tick = _mt5.symbol_info_tick(symbol)
  212|             if tick is None:
  213|                 logger.warning("MT5Bridge: no tick for symbol %s", symbol)
  214|                 return None
  215| 
  216|             price = tick.ask if order_type == self._ORDER_BUY else tick.bid
  217|             request = {
  218|                 "action":    _mt5.TRADE_ACTION_DEAL,
  219|                 "symbol":    symbol,
  220|                 "volume":    lot_size,
  221|                 "type":      order_type,
  222|                 "price":     price,
  223|                 "sl":        sl_price,
  224|                 "tp":        tp_price,
  225|                 "deviation": self._deviation,
  226|                 "magic":     self._magic,
  227|                 "comment":   comment,
  228|                 "type_time": _mt5.ORDER_TIME_GTC,
  229|                 "type_filling": _mt5.ORDER_FILLING_IOC,
  230|             }
  231|             result = _mt5.order_send(request)
  232|             if result is None or result.retcode != _mt5.TRADE_RETCODE_DONE:
  233|                 logger.warning(
  234|                     "MT5Bridge: order failed — retcode=%s comment=%s",
  235|                     getattr(result, "retcode", "None"),
  236|                     getattr(result, "comment", ""),
  237|                 )
  238|                 return None
  239|             ticket = result.order
  240|             logger.info("MT5Bridge: order placed — ticket=%d", ticket)
  241|             return ticket
  242|         except Exception as exc:
  243|             logger.warning("MT5Bridge: send_order error: %s", exc)
  244|             return None

### regime.config_router:ConfigRouter.get_fusion_weights  (src/regime/config_router.py:154-162)
  154|     def get_fusion_weights(self, regime: str) -> Dict[str, float]:
  155|         """
  156|         Get optimized fusion weights for current regime.
  157|         Falls back to default hardcoded weights if no regime map entry exists.
  158|         """
  159|         if "fusion_weights" not in self._map:
  160|             return DEFAULT_FUSION_WEIGHTS.copy()
  161|             
  162|         return self._map["fusion_weights"].get(regime, DEFAULT_FUSION_WEIGHTS.copy())

### config_layer.execution_planner:ExecutionPlannerV1_2.plan  (src/config_layer/execution_planner.py:189-334)
  189|     def plan(
  190|         self,
  191|         engine_result: dict[str, Any],
  192|         features: dict[str, Any],
  193|         context: dict[str, Any],
  194|     ) -> dict[str, Any]:
  195|         """
  196|         Build a trade execution plan.
  197| 
  198|         Parameters
  199|         ----------
  200|         engine_result : dict
  201|             Output from EngineRunner.run().
  202|             Required keys: "decision", "selected_direction" (1/-1; 0=NONE→reject), "confidence", "regime".
  203|         features : dict
  204|             Canonical feature dict (must contain at minimum _REQUIRED_FEATURE_KEYS).
  205|         context : dict
  206|             Trade context. Required keys: "symbol", "signal", "score".
  207|             Optional key: "account_balance" (float).
  208| 
  209|         Returns
  210|         -------
  211|         dict with decision, execution_id, trade_intent, entry_price, gate result, trace.
  212|         SL/TP/RR are NOT set here — injected by live_engine_hook via compute_crt_levels().
  213| 
  214|         Raises
  215|         ------
  216|         ValueError
  217|             If required feature keys are missing or prices are invalid.
  218|         """
  219|         trace: dict[str, Any] = {}
  220| 
  221|         # Step 1: Validate
  222|         missing = self._validate_features(features)
  223|         if missing:
  224|             logger.error(f"ExecutionPlanner: missing feature keys: {missing}")
  225|             return {
  226|                 "decision": "reject_invalid",
  227|                 "trace": {"error": f"missing_features: {missing}"},
  228|             }
  229| 
  230|         price_err = self._validate_prices(features)
  231|         if price_err:
  232|             logger.error(f"ExecutionPlanner: price validation failed: {price_err}")
  233|             return {
  234|                 "decision": "reject_invalid",
  235|                 "trace": {"error": price_err},
  236|             }
  237| 
  238|         # Step 2: Engine decision gate
  239|         if engine_result.get("decision", "").lower() != "execute":
  240|             return {
  241|                 "decision": "reject_engine",
  242|                 "trace": {"engine_decision": engine_result.get("decision")},
  243|             }
  244| 
  245|         # RR-002/003: `selected_direction` is the canonical typed engine-output field
  246|         # (core/types.py:60 `selected_direction: int  # 1=BUY,-1=SELL,0=none`). The `direction`
  247|         # alias (schema drift) and the silent `0` default are removed: a MISSING field now fails
  248|         # loud (KeyError), while a modeled `0`=NONE is still gracefully rejected by the gate below.
  249|         direction = int(engine_result["selected_direction"])
  250|         if direction not in (1, -1):
  251|             return {
  252|                 "decision": "reject_invalid",
  253|                 "trace": {"error": f"invalid_direction: {direction}"},
  254|             }
  255| 
  256|         # Step 3: Derive trade intent
  257|         intent, intent_reason = self._derive_intent(features, engine_result)
  258|         trace["intent"] = intent
  259|         trace["intent_reason"] = intent_reason
  260|         logger.info(f"ExecutionPlanner: intent={intent} ({intent_reason})")
  261| 
  262|         # Reject UNKNOWN intent if configured
  263|         if intent == "UNKNOWN" and bool(_planner_require(self.config, "reject_unknown_intent")):
  264|             logger.warning(f"ExecutionPlanner: rejecting UNKNOWN intent: {intent_reason}")
  265|             return {
  266|                 "decision": "reject_unknown_intent",
  267|                 "trace": {"intent_reason": intent_reason},
  268|             }
  269| 
  270|         # Step 4: Entry
  271|         entry_type, entry_price, entry_reason = self._compute_entry(
  272|             intent, features, direction
  273|         )
  274|         trace["entry_reason"] = entry_reason
  275| 
  276|         # Step 5: Gate intelligence — approve or reject the signal
  277|         gate = GateIntelligence(self.config)
  278|         gate_result = gate.decide(features, intent, direction)
  279|         trace["gate"] = gate_result
  280| 
  281|         if not gate_result["approved"]:
  282|             logger.info(
  283|                 "ExecutionPlanner: gate_reject | score=%.4f | %s",
  284|                 gate_result["final_score"],
  285|                 gate_result["reason"],
  286|             )
  287|             return {
  288|                 "decision":     "reject_gate",
  289|                 "trade_intent": intent,
  290|                 "gate":         gate_result,
  291|                 "trace":        trace,
  292|             }
  293| 
  294|         # Step 6: Timestamps and TTL
  295|         now_utc = datetime.now(timezone.utc)
  296|         ttl_key = _TTL_MAP.get(intent, "ttl_unknown_sec")
  297|         ttl = int(_planner_require(self.config, ttl_key))
  298|         expires_at = now_utc + timedelta(seconds=ttl)
  299| 
  300|         # Step 7: Precision rounding for entry price
  301|         symbol = str(context.get("symbol", "UNKNOWN"))
  302|         precision = int(
  303|             _planner_require(self.config, "precision_overrides").get(
  304|                 symbol, _planner_require(self.config, "precision_default")
  305|             )
  306|         )
  307|         entry_price = round(entry_price, precision)
  308| 
  309|         # Step 8: Deterministic execution ID (symbol + intent + entry + direction)
  310|         id_str = f"{symbol}_{intent}_{round(entry_price, 4)}_{direction}"
  311|         exec_hash = hashlib.md5(id_str.encode()).hexdigest()[:12]
  312|         execution_id = f"EX_{exec_hash}"
  313| 
  314|         # Step 9: HTF context stub (future use)
  315|         trace["context_regime"] = engine_result.get("context_regime", {})
  316| 
  317|         return {
  318|             "decision":        "execute",
  319|             "execution_id":    execution_id,
  320|             "trade_intent":    intent,
  321|             "direction":       direction,
  322|             "entry_type":      entry_type,
  323|             "entry_price":     entry_price,
  324|             "gate":            gate_result,
  325|             "validity_ttl_sec": ttl,
  326|             "created_at":      now_utc.isoformat(),
  327|             "expires_at":      expires_at.isoformat(),
  328|             "confidence":      engine_result.get("confidence"),
  329|             "regime":          engine_result.get("regime"),
  330|             "symbol":          symbol,
  331|             "signal":          context.get("signal"),
  332|             "score":           context.get("score"),
  333|             "trace":           trace,
  334|         }

### config_layer.execution_planner:ExecutionPlannerV1_2._validate_features  (src/config_layer/execution_planner.py:338-343)
  338|     def _validate_features(self, features: dict[str, Any]) -> list[str]:
  339|         """Return list of missing required feature keys."""
  340|         required = _REQUIRED_FEATURE_KEYS
  341|         if self._liq_sweep_semantics == "e01_direction_aligned":
  342|             required = required + ("liquidity_sweep",)  # signed MKT-E01 slot; no default
  343|         return [k for k in required if k not in features]

### config_layer.execution_planner:ExecutionPlannerV1_2._validate_prices  (src/config_layer/execution_planner.py:345-360)
  345|     def _validate_prices(self, features: dict[str, Any]) -> str | None:
  346|         """
  347|         Validate price sanity. Returns error string if invalid, else None.
  348|         """
  349|         close = features.get("close", 0)
  350|         high = features.get("high", 0)
  351|         low = features.get("low", 0)
  352|         atr = features.get("atr", 0)
  353| 
  354|         if close is None or not math.isfinite(float(close)) or float(close) <= 0:
  355|             return f"invalid_close: {close}"
  356|         if atr is None or not math.isfinite(float(atr)) or float(atr) <= 0:
  357|             return f"invalid_atr: {atr}"
  358|         if float(high) <= float(low):
  359|             return f"high_not_above_low: high={high}, low={low}"
  360|         return None

### config_layer.execution_planner:ExecutionPlannerV1_2._derive_intent  (src/config_layer/execution_planner.py:364-442)
  364|     def _derive_intent(
  365|         self,
  366|         features: dict[str, Any],
  367|         engine_result: dict[str, Any],
  368|     ) -> tuple[str, str]:
  369|         """
  370|         Derive trade intent from features and engine direction.
  371| 
  372|         Priority order:
  373|             1. LIQ_SWEEP  — legacy_unsigned: sweep_detected or double_sweep;
  374|                             e01_direction_aligned: a sweep event whose implied bias == direction
  375|                             (see LIQ_SWEEP_SEMANTICS)
  376|             2. PULLBACK   — retest_depth in [0.3, 0.7], recent, positive momentum
  377|             3. BREAKOUT   — strong body + strong displacement
  378|             4. REVERSAL     — counter-trend (EMA against direction)
  379|             5. CONTINUATION — with-trend (EMA with direction)
  380|             6. UNKNOWN      — no clear pattern (after 4/5, only an exact ema_fast == ema_slow tie)
  381| 
  382|         CONTINUATION (CH-intent-schema-alignment, 2026-09-16): REVERSAL tests only ONE half of the
  383|         EMA-vs-direction relationship, so every with-trend entry that was not a sweep, pullback or
  384|         breakout used to fall through to UNKNOWN and be rejected by `reject_unknown_intent` --
  385|         measured on XAUUSD M15 at 40.70% of bars for LONG and 31.97% for SHORT. That was a missing
  386|         label, not an absent pattern. Splitting the test gives with-trend entries their own label and
  387|         leaves UNKNOWN meaning what its reason string says.
  388| 
  389|         This is a CLASSIFIER change only, by explicit user decision. GateIntelligence._intent_score
  390|         has no CONTINUATION branch and scores it 0.0 (its "unrecognised" fallthrough). On the XAUUSD
  391|         M15 corpus that MEASURED 0.0% gate approval over a 3,000-bar sample per direction, so these
  392|         entries are still rejected there -- now as `reject_gate` with an honest label instead of
  393|         `reject_unknown_intent`. That is a measurement, NOT a structural guarantee: with the intent
  394|         component at 0.0 the other three weights still sum to 0.65, above the 0.55 threshold, so a
  395|         CONTINUATION can be approved when vol/liquidity/structure are all strong. On production
  396|         features `volume_ma20` is never emitted (F-065 H7), which plausibly holds approval down;
  397|         supplying it would change that. Giving CONTINUATION a gate score is a separate,
  398|         evidence-gated decision: REVERSAL's formula `1 - min(1, |momentum_score|)` would inherit
  399|         F-061's magnitude saturation (~0 on nearly every bar), and a sign-only confirmation would
  400|         approve ~37%.
  401|         """
  402|         direction = int(engine_result["selected_direction"])  # RR-002/003: canonical field, fail-loud on absence
  403| 
  404|         sweep_detected = bool(features.get("sweep_detected", False))
  405|         double_sweep = bool(features.get("double_sweep", False))
  406|         retest_depth = float(features.get("retest_depth", 0.0))
  407|         candles_since_sweep = int(features.get("candles_since_sweep", 99))
  408|         momentum_score = float(features.get("momentum_score", 0.0))
  409|         body_ratio = float(features.get("body_ratio", 0.0))
  410|         disp_strength = float(features.get("disp_strength", 0.0))
  411|         ema_fast = float(features.get("ema_fast", 0.0))
  412|         ema_slow = float(features.get("ema_slow", 0.0))
  413| 
  414|         if self._liq_sweep_semantics == "e01_direction_aligned":
  415|             ls = int(features["liquidity_sweep"])
  416|             implied_bias = -1 if ls > 0 else (1 if ls < 0 else 0)  # MKT-E01: UPPER -> SHORT
  417|             if implied_bias != 0 and implied_bias == direction:
  418|                 return "LIQ_SWEEP", "sweep event aligned with direction"
  419|         elif sweep_detected or double_sweep:
  420|             return "LIQ_SWEEP", "sweep detected"
  421| 
  422|         if (
  423|             0.3 <= retest_depth <= 0.7
  424|             and candles_since_sweep <= 5
  425|             and momentum_score > 0
  426|         ):
  427|             return "PULLBACK", "retest depth within 0.3-0.7, recent, positive momentum"
  428| 
  429|         if body_ratio > 0.6 and disp_strength > float(self.config["breakout_disp_threshold"]):
  430|             return "BREAKOUT", "strong body and displacement"
  431| 
  432|         if (ema_fast > ema_slow and direction == -1) or (
  433|             ema_fast < ema_slow and direction == 1
  434|         ):
  435|             return "REVERSAL", "counter-trend signal (EMA vs direction)"
  436| 
  437|         if (ema_fast > ema_slow and direction == 1) or (
  438|             ema_fast < ema_slow and direction == -1
  439|         ):
  440|             return "CONTINUATION", "with-trend signal (EMA vs direction)"
  441| 
  442|         return "UNKNOWN", "no clear pattern"
STUBS (callees outside this flow - signature + first docstring line only)
- live.telegram_bridge:_now_iso  src/live/telegram_bridge.py:61  `def _now_iso() -> str:`
- live.telegram_bridge:TelegramBridge._send  src/live/telegram_bridge.py:233  `def _send(self, text: str) -> bool:`  - POST message to Telegram. Returns True on success, False on any error.
- config_layer.execution_planner:_planner_require  src/config_layer/execution_planner.py:147  `def _planner_require(config: dict, key: str) -> Any:`  - Strict accessor — raises KeyError if key absent from execution_planner config.
- config_layer.execution_planner:ExecutionPlannerV1_2._compute_entry  src/config_layer/execution_planner.py:446  `def _compute_entry(`  - Returns (entry_type, entry_price, reason).
- core.gate_intelligence:GateIntelligence.__init__  src/core/gate_intelligence.py:139  `def __init__(self, config: dict[str, Any] | None = None) -> None:`
- core.gate_intelligence:GateIntelligence.decide  src/core/gate_intelligence.py:156  `def decide(`  - Evaluate the signal and return approve/reject with component breakdown.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33]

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


============================== PACKET A-0288 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0288 (tier A) - root runtime.live_engine_hook:register_trade_outcome
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): register_trade_outcome -> TelegramBridge.send_kill_switch [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-008: Concept drift is detected but NOT acted on
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla
- F-085: The FeatureStore canonical ingestion boundary never ran on the live path — a missing `global` declaration discarded the singleton, so every 
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 
- F-115: Every strategy sized and placed stops from the CLOSE-RELATIVE `atr` as if it were a price distance, and rounded lots to nearest instead of f

CODE (only these functions are under review; STUBS are context only)
### runtime.live_engine_hook:register_trade_outcome  (src/runtime/live_engine_hook.py:835-857)
  835| def register_trade_outcome(pnl_inr: float) -> bool:
  836|     """
  837|     Call this when a position closes to update the KillSwitch loss accumulators.
  838| 
  839|     Returns True if the kill switch just tripped on this outcome.
  840|     Safe to call even if KillSwitch is unavailable (returns False).
  841|     """
  842|     ks = _get_kill_switch()
  843|     if ks is None:
  844|         return False
  845|     just_tripped = ks.register_trade(pnl_inr=pnl_inr)
  846|     if just_tripped:
  847|         tg = _get_telegram()
  848|         if tg is not None:
  849|             try:
  850|                 tg.send_kill_switch(
  851|                     reason       = ks.trip_reason(),
  852|                     daily_loss_inr  = ks.daily_loss_inr(),
  853|                     weekly_loss_inr = ks.weekly_loss_inr(),
  854|                 )
  855|             except Exception as exc:
  856|                 logger.warning("LIVE_HOOK: Telegram kill-switch alert failed: %s", exc)
  857|     return just_tripped

### live.telegram_bridge:TelegramBridge.send_kill_switch  (src/live/telegram_bridge.py:181-198)
  181|     def send_kill_switch(
  182|         self,
  183|         reason: str,
  184|         daily_loss_inr: float,
  185|         weekly_loss_inr: float,
  186|         pair: str = "",
  187|     ) -> bool:
  188|         """Send an urgent kill switch trip notification."""
  189|         lines = [
  190|             "KILL SWITCH TRIPPED",
  191|             f"Reason:      {reason.upper()} limit breached",
  192|             f"Daily loss:  INR {daily_loss_inr:,.0f}",
  193|             f"Weekly loss: INR {weekly_loss_inr:,.0f}",
  194|             f"Pair:        {pair or 'ALL'}",
  195|             f"Time:        {_now_iso()}",
  196|             "Trading halted. Manual reset required.",
  197|         ]
  198|         return self._send("\n".join(lines))
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.live_engine_hook:_get_kill_switch  src/runtime/live_engine_hook.py:803  `def _get_kill_switch() -> "KillSwitch | None":`
- runtime.live_engine_hook:_get_telegram  src/runtime/live_engine_hook.py:814  `def _get_telegram() -> "TelegramBridge | None":`
- uat.kill_switch:KillSwitch.register_trade  src/uat/kill_switch.py:103  `def register_trade(self, pnl_inr: float) -> bool:`  - Record a completed trade P&L.
- uat.kill_switch:KillSwitch.trip_reason  src/uat/kill_switch.py:155  `def trip_reason(self) -> str:`  - 'daily' | 'weekly' | '' — reason the switch tripped.
- uat.kill_switch:KillSwitch.daily_loss_inr  src/uat/kill_switch.py:159  `def daily_loss_inr(self) -> float:`
- uat.kill_switch:KillSwitch.weekly_loss_inr  src/uat/kill_switch.py:162  `def weekly_loss_inr(self) -> float:`
- live.telegram_bridge:_now_iso  src/live/telegram_bridge.py:61  `def _now_iso() -> str:`
- live.telegram_bridge:TelegramBridge._send  src/live/telegram_bridge.py:233  `def _send(self, text: str) -> bool:`  - POST message to Telegram. Returns True on success, False on any error.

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


============================== PACKET A-0289 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0289 (tier A) - root runtime.live_rail_orchestrator:LiveRailOrchestrator.from_prod_config
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HookedLiveEngine.__init__ -> LiveRailFeeder.__init__ [i] -> build_crt_shadow_if_configured [i] -> BarBuilder.__init__ [i] -> BarBuilder._reset -> LiveRailConfig.assert_safe_to_start [i]
- Called from: agent.modes.pipeline_mode:_live_dry_run, inout.live_rail.bar_builder:BarBuilder.drop_in_progress, inout.live_rail.bar_builder:BarBuilder.on_tick, runtime.live_rail_orchestrator:LiveRailOrchestrator.from_config
KNOWN (already recorded - do NOT re-report these):
- F-008: Concept drift is detected but NOT acted on
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla
- F-085: The FeatureStore canonical ingestion boundary never ran on the live path — a missing `global` declaration discarded the singleton, so every 
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 
- F-115: Every strategy sized and placed stops from the CLOSE-RELATIVE `atr` as if it were a price distance, and rounded lots to nearest instead of f

CODE (only these functions are under review; STUBS are context only)
### runtime.live_engine_hook:HookedLiveEngine.__init__  (src/runtime/live_engine_hook.py:868-877)
  868|     def __init__(
  869|         self,
  870|         config: LiveEngineConfig | None = None,
  871|         *,
  872|         hook_submit_orders: bool = False,
  873|         ultron_gate: UltronRiskGate | None = None,
  874|     ) -> None:
  875|         super().__init__(config)
  876|         self._hook_submit_orders = bool(hook_submit_orders)
  877|         self._ultron_gate = ultron_gate

### runtime.live_rail_feeder:LiveRailFeeder.__init__  (src/runtime/live_rail_feeder.py:99-114)
   99|     def __init__(self, *, symbol: str, timeframe: str, crt_shadow=None) -> None:
  100|         """`crt_shadow`: a `runtime.crt_bar_driver.CRTShadowEngine`, only when
  101|         `execution_planner.live_sl_anchor == "crt_engine_stop"`. None (the default) leaves
  102|         the feeder exactly as before and emits no `crt_shadow` key."""
  103|         if not symbol.strip():
  104|             raise ValueError("LiveRailFeeder: empty symbol")
  105|         if not timeframe.strip():
  106|             raise ValueError("LiveRailFeeder: empty timeframe")
  107|         self._symbol = symbol
  108|         self._timeframe = timeframe
  109|         self._bars: list[ClosedBar] = []
  110|         self._warmup = int(required_warmup_rows())
  111|         self._last_features: dict[str, float] | None = None
  112|         self._last_bar_features: dict[str, float] | None = None
  113|         self._features_for_n = -1
  114|         self._crt_shadow = crt_shadow

### runtime.live_rail_orchestrator:build_crt_shadow_if_configured  (src/runtime/live_rail_orchestrator.py:50-65)
   50| def build_crt_shadow_if_configured(symbol: str):
   51|     """The feeder's shadow CRT engine when `execution_planner.live_sl_anchor` is
   52|     `crt_engine_stop`, else None (legacy `current_bar`: no shadow, feeder unchanged).
   53|     Strict read: a config without the key raises (§6.5)."""
   54|     from config_layer.strict_config import require as _req
   55|     from runtime.live_engine_hook import LIVE_SL_ANCHORS
   56| 
   57|     anchor = _req(get_prod_section("execution_planner"), "live_sl_anchor",
   58|                   section_name="execution_planner", consumer="LiveRailOrchestrator")
   59|     if anchor not in LIVE_SL_ANCHORS:
   60|         raise ValueError(
   61|             f"execution_planner.live_sl_anchor={anchor!r} must be one of {LIVE_SL_ANCHORS}")
   62|     if anchor != "crt_engine_stop":
   63|         return None
   64|     from runtime.crt_bar_driver import CRTShadowEngine
   65|     return CRTShadowEngine.from_prod_config(symbol)

### inout.live_rail.bar_builder:BarBuilder.__init__  (src/inout/live_rail/bar_builder.py:37-46)
   37|     def __init__(self, cfg: LiveRailConfig) -> None:
   38|         bb = cfg.bar_builder
   39|         self._tf = cfg.timeframe_seconds
   40|         self._emit_incomplete = bb.emit_incomplete_on_stop
   41|         self._volume_mode = bb.volume_mode
   42|         self._clock = cfg.clock_basis
   43|         self._venue = cfg.data_venue
   44|         self._symbol = cfg.symbol
   45|         self._reset()
   46|         self._index = 0

### inout.live_rail.bar_builder:BarBuilder._reset  (src/inout/live_rail/bar_builder.py:48-53)
   48|     def _reset(self, period_start: Optional[datetime] = None) -> None:
   49|         self._start = period_start
   50|         self._open = self._high = self._low = self._close = None
   51|         self._vol = 0.0
   52|         self._n = 0
   53|         self._bid = self._ask = self._mid = None

### inout.live_rail.config:LiveRailConfig.assert_safe_to_start  (src/inout/live_rail/config.py:218-241)
  218|     def assert_safe_to_start(self) -> None:
  219|         if self.data_venue is DataVenue.LONGPORT or self.longport_enabled:
  220|             raise RuntimeError("LongPort adapter is a stub — refuse to start")
  221|         if self.data_venue is DataVenue.BINANCE and self.symbol.upper() == "XAUUSD":
  222|             raise RuntimeError(
  223|                 "Binance data_venue cannot feed XAUUSD. Use tickdb or mt5_candles."
  224|             )
  225|         if self.hook_submit_orders and self.order_manager.enabled:
  226|             raise RuntimeError(
  227|                 "XOR violated: hook_submit_orders and order_manager.enabled both true"
  228|             )
  229|         if not self.dry_run and self.auto_execute:
  230|             raise RuntimeError("Refusing live auto-execute at config load.")
  231|         if self.order_venue is OrderVenue.MT5:
  232|             raise RuntimeError(
  233|                 "order_venue=mt5 is factory-unreachable in this design. "
  234|                 "MT5VenueExecutor is isolation-tested only (PR-3). "
  235|                 "A later authorized turn may open the factory."
  236|             )
  237|         if self.account_balance_source != "paper":
  238|             raise RuntimeError(
  239|                 "account_balance_source must be 'paper' in this design "
  240|                 "(broker-balance source is unauthorized)."
  241|             )
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:required_warmup_rows  src/features/feature_pipeline.py:284  `def required_warmup_rows(cfg: Optional[dict] = None) -> int:`  - THE single source of truth for the canonical feature warmup (rows `finalize()` drops).
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314], ?.from_prod_config[33]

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


============================== PACKET A-0290#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0290#1/2 (tier A) - root runtime.live_engine_hook:HookedLiveEngine.process
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HookedLiveEngine.process -> _build_engine_input -> _require_ohlcv_value -> _require_feature_value -> _derive_session -> _normalize_session -> _safe_float -> _load_engine_config
- Called from: runtime.live_engine_hook:_build_ohlcv_and_auxiliary
KNOWN (already recorded - do NOT re-report these):
- F-008: Concept drift is detected but NOT acted on
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla
- F-085: The FeatureStore canonical ingestion boundary never ran on the live path — a missing `global` declaration discarded the singleton, so every 
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 
- F-115: Every strategy sized and placed stops from the CLOSE-RELATIVE `atr` as if it were a price distance, and rounded lots to nearest instead of f

CODE (only these functions are under review; STUBS are context only)
### runtime.live_engine_hook:HookedLiveEngine.process  (src/runtime/live_engine_hook.py:961-1459)  [WINDOW 961-1310 of a 499-line function: names defined above line 961 are out of view - list them under Need to see, do not guess]
  961|     def process(
  962|         self,
  963|         trade_data: dict,
  964|         gaussian_model,
  965|         scaler,
  966|         neural_fn=None,
  967|         candle_idx: int = 0,
  968|         timeframe: str = "M15",
  969|     ) -> dict:
  970|         result = super().process(
  971|             trade_data, gaussian_model, scaler, neural_fn, candle_idx, timeframe
  972|         )
  973| 
  974|         trade_id = str(trade_data.get("symbol", "UNKNOWN")) + "_" + str(candle_idx)
  975| 
  976|         # Build raw engine input (fallback path and baseline for FeatureStore split).
  977|         # _build_engine_input enforces the six OHLCV fields (fail-fast here, not
  978|         # swallowed by the FeatureStore try-block below). timestamp is likewise
  979|         # mandatory and must never be derived from the candle index.
  980|         engine_input = _build_engine_input(trade_data)
  981|         if "timestamp" not in trade_data or trade_data["timestamp"] is None:
  982|             raise ValueError("Live trade_data missing required field: timestamp")
  983| 
  984|         # FeatureStore path — canonical ingestion boundary.
  985|         # On success: engine_input is replaced by a validated FeatureFrame dict containing all
  986|         #   CANONICAL_FEATURES + _data_integrity="real"; history-derived double_sweep is computed
  987|         #   from the rolling sweep window.
  988|         #
  989|         # T-11 (2026-07-19) — FAIL CLOSED. This block previously caught every exception, logged a
  990|         # WARNING and CONTINUED with the un-validated `_build_engine_input` dict. Because
  991|         # FeatureStore._ensure_required() is the ONLY thing enforcing the canonical field
  992|         # contract, catching its failure meant the validation failure was itself what disabled
  993|         # the validation — the engine then scored a real decision on defaulted data with nothing
  994|         # but a warning line. A validation failure must REJECT the tick, never downgrade it.
  995|         # No kill-switch flag by deliberate decision: such a flag gets switched on under pressure
  996|         # and left on.
  997|         if _STORE_AVAILABLE and _feature_store is None:
  998|             # The T-11 fail-closed intent above covers FeatureStore RAISING. It did not
  999|             # cover FeatureStore never being CONSTRUCTED -- which is what the missing
 1000|             # `global` produced: the guard below was simply skipped and the engines were
 1001|             # handed the un-validated dict with no warning at all. Silence is the bug.
 1002|             #
 1003|             # _load_engine_config() is the only builder and is cache-idempotent, so call it
 1004|             # here rather than depending on it having run earlier in process() (it is first
 1005|             # reached below, at the EngineRunner config line). Order-independent by design.
 1006|             _load_engine_config()
 1007|         if _STORE_AVAILABLE and _feature_store is None:
 1008|             raise RuntimeError(
 1009|                 "LIVE_HOOK: FeatureStore is importable but the singleton is still None "
 1010|                 "after _load_engine_config() -- its assignment is not reaching the module "
 1011|                 "global. Refusing to score on un-validated features (fail closed)."
 1012|             )
 1013|         if _STORE_AVAILABLE and _feature_store is not None:
 1014|             _ohlcv, _auxiliary = _build_ohlcv_and_auxiliary(trade_data)
 1015|             _timestamp = trade_data["timestamp"]  # guaranteed present (checked above)
 1016|             _frame = _feature_store.process(candle_idx, _timestamp, _ohlcv, _auxiliary)
 1017|             engine_input = _frame.features  # dict: canonical keys + _data_integrity
 1018|             logger.debug(
 1019|                 "FeatureStore: validated frame idx=%d sym=%s",
 1020|                 candle_idx, trade_data.get("symbol", "UNKNOWN"),
 1021|             )
 1022| 
 1023|         _get_regime_classifier()  # ensure singleton initialised before context block
 1024| 
 1025|         # Direct indexing, no defaults: engine_input is now the STRICT/validated frame, so these
 1026|         # keys are guaranteed present. A `.get(k, 0.0)` here could only mask a contract break.
 1027|         drift_features = {
 1028|             "body_ratio": float(engine_input["body_ratio"]),
 1029|             "retest_depth": float(engine_input["retest_depth"]),
 1030|             "disp_strength": float(engine_input["disp_strength"]),
 1031|         }
 1032| 
 1033|         context = {
 1034|             "ema_momentum_kernel_score": float(result.get("confidence", 0.0)),
 1035|             "gaussian_p_win": float(
 1036|                 max(result.get("probabilities") or [0.5]) if result.get("probabilities") else 0.5
 1037|             ),
 1038|             # Read from the VALIDATED engine_input, not raw trade_data. These three were
 1039|             # re-read from the feeder with defaults while the same fields were strict in
 1040|             # engine_input — the same value could be real in one path and defaulted in the
 1041|             # other. double_sweep in particular is history-derived by FeatureStore, so the
 1042|             # feeder's raw value was the wrong source regardless.
 1043|             "candles_since_sweep": int(engine_input["candles_since_sweep"]),
 1044|             "sweep_detected": bool(engine_input["sweep_detected"]),
 1045|             "double_sweep": bool(engine_input["double_sweep"]),
 1046|             "symbol": str(trade_data.get("symbol", "UNKNOWN")),
 1047|             "timeframe": str(trade_data.get("timeframe", timeframe)),
 1048|         }
 1049| 
 1050|         # Regime injection — classify market regime and inject into context so
 1051|         # EngineRunner can select regime-aware fusion weights via ConfigRouter.
 1052|         if _REGIME_AVAILABLE and _regime_classifier is not None:
 1053|             try:
 1054|                 regime_label = _regime_classifier.classify(engine_input)
 1055|                 context["regime"] = regime_label
 1056|                 if _config_router is not None:
 1057|                     context["fusion_weights"] = _config_router.get_fusion_weights(regime_label)
 1058|                 logger.debug(
 1059|                     "LIVE_HOOK: regime=%s for %s candle %d",
 1060|                     regime_label, trade_data.get("symbol", "UNKNOWN"), candle_idx,
 1061|                 )
 1062|             except Exception as _regime_err:
 1063|                 logger.debug("LIVE_HOOK: RegimeClassifier failed (ignored): %s", _regime_err)
 1064| 
 1065|         engine_config = _load_engine_config()
 1066| 
 1067|         # Drift detection (FeatureMonitor)
 1068|         _drift_severity = "none"
 1069|         if _MONITOR_AVAILABLE and _feature_monitor is not None:
 1070|             try:
 1071|                 _feature_monitor.update(drift_features)
 1072|                 _drift_severity = _feature_monitor.detect_drift_severity(drift_features)
 1073|                 if _drift_severity == "hard":
 1074|                     logger.error(
 1075|                         "FeatureMonitor: HARD drift for %s at candle %d - "
 1076|                         "features strongly out-of-distribution (Z > 3.0). "
 1077|                         "Trade signal unreliable.",
 1078|                         trade_data.get("symbol", "UNKNOWN"),
 1079|                         candle_idx,
 1080|                     )
 1081|                 elif _drift_severity == "soft":
 1082|                     logger.warning(
 1083|                         "FeatureMonitor: soft drift for %s at candle %d - "
 1084|                         "features mildly out-of-distribution (Z > 2.5).",
 1085|                         trade_data.get("symbol", "UNKNOWN"),
 1086|                         candle_idx,
 1087|                     )
 1088|             except Exception as _drift_err:
 1089|                 logger.debug("FeatureMonitor update/detect failed (ignored): %s", _drift_err)
 1090| 
 1091|         # ── 5th engine: StrategyOrchestrator consensus ──────────────────────────
 1092|         # Must run BEFORE EngineRunner.run() so the score can be injected into
 1093|         # the context dict and picked up by FusionEngine.compute() as a 5th
 1094|         # weighted input.  The parallel post-hoc call in Sprint 6 is removed.
 1095|         _orch_pair = _require_symbol(trade_data)
 1096|         _orch_tf   = str(trade_data.get("timeframe", timeframe))
 1097|         _orch_pre  = _get_orchestrator(pair=_orch_pair, timeframe=_orch_tf)
 1098|         _orch_result = None
 1099|         if _orch_pre is not None:
 1100|             try:
 1101|                 _orch_candle = {
 1102|                     "open":   float(engine_input["open"]),
 1103|                     "high":   float(engine_input["high"]),
 1104|                     "low":    float(engine_input["low"]),
 1105|                     "close":  float(engine_input["close"]),
 1106|                     "volume": float(engine_input["volume"]),
 1107|                 }
 1108|                 # Phase A/B: inject CRT transition path so StrategyIntentBuilder
 1109|                 # can use CRT-enriched evidence for S01/S10.
 1110|                 # Live hook is request-based (no continuous CRT state machine here).
 1111|                 # [] → builder falls back to generic feature-summary evidence (graceful).
 1112|                 # TODO: when a live CRT state machine is wired, replace with:
 1113|                 #   from config_layer.crt_engine_v2 import recent_transition_path
 1114|                 #   engine_input["_transition_path"] = recent_transition_path(crt_state)
 1115|                 engine_input.setdefault("_transition_path", [])
 1116|                 _orch_result = _orch_pre.compute(engine_input, _orch_candle)
 1117|                 # Inject consensus into context so EngineRunner forwards it to FusionEngine
 1118|                 context["strategy_consensus_score"] = float(_orch_result.confidence)
 1119|                 context["strategy_consensus_direction"] = (
 1120|                     1 if _orch_result.signal == "BUY"
 1121|                     else (-1 if _orch_result.signal == "SELL" else 0)
 1122|                 )
 1123|                 logger.debug(
 1124|                     "LIVE_HOOK: StrategyOrchestrator pre-run %s/%s signal=%s conf=%.2f",
 1125|                     _orch_pair, _orch_tf, _orch_result.signal, _orch_result.confidence,
 1126|                 )
 1127|             except Exception as _orch_pre_err:
 1128|                 logger.warning(
 1129|                     "LIVE_HOOK: StrategyOrchestrator pre-run failed (ignored): %s",
 1130|                     _orch_pre_err,
 1131|                 )
 1132| 
 1133|         # Thread direction into engine_input so Gaussian engine scores direction-aware.
 1134|         # Mirrors backtest_v2.py lines 1639-1641 (direction / signal_dir / trade_direction).
 1135|         _dir_val = int(context.get("strategy_consensus_direction", 0))
 1136|         engine_input["direction"]        = _dir_val
 1137|         engine_input["signal_dir"]       = _dir_val
 1138|         engine_input["trade_direction"]  = _dir_val
 1139| 
 1140|         # Instrument-aware Gaussian lookup (mirrors backtest_v2.py's
 1141|         # `_er_cfg["instrument"] = self.cfg.instrument`, ~:3352). Without this, EngineRunner ->
 1142|         # EmaMomentumKernel fell through to its "EURUSD" default on every live symbol,
 1143|         # so e.g. XAUUSD silently scored against the EURUSD registry entry.
 1144|         engine_config["instrument"] = _orch_pair
 1145|         engine_outputs = EngineRunner(engine_config).run(engine_input, context)
 1146| 
 1147|         exec_planner_cfg = engine_config.get("execution_planner")
 1148|         if not isinstance(exec_planner_cfg, dict):
 1149|             raise RuntimeError(
 1150|                 "LIVE_HOOK: 'execution_planner' section missing from engine_config. "
 1151|                 "Ensure _load_engine_config() includes it from the active production config."
 1152|             )
 1153|         # F-109: the vol-score ATR basis is a behaviour-bearing knob — no silent default at the
 1154|         # production boundary. A config without it fails closed here.
 1155|         _gi_cfg = engine_config.get("gate_intelligence")
 1156|         if not isinstance(_gi_cfg, dict) or "gate_vol_atr_basis" not in _gi_cfg:
 1157|             raise RuntimeError(
 1158|                 "LIVE_HOOK: 'gate_intelligence.gate_vol_atr_basis' missing from engine_config "
 1159|                 "(declare 'legacy_relative' or 'absolute'; see F-109)."
 1160|             )
 1161|         # EPIC-84: execution_planner ∪ gate_intelligence ∪ the CRT-resolved per-symbol
 1162|         # breakout_disp_threshold (was: planner DEFAULT_CONFIG's 1.5), fail closed.
 1163|         from config_layer.execution_planner import planner_config_from_production
 1164|         exec_planner_cfg = planner_config_from_production(engine_config, trade_data["symbol"])
 1165|         # account_balance must be supplied by caller; no inline default
 1166|         if "account_balance" not in trade_data:
 1167|             raise KeyError(
 1168|                 "LIVE_HOOK: 'account_balance' missing from trade_data. "
 1169|                 "Caller must supply portfolio balance."
 1170|             )
 1171|         trade_context = {
 1172|             "symbol": str(trade_data.get("symbol", "UNKNOWN")),
 1173|             "signal": int(trade_data.get("signal", 0)),
 1174|             "score": float(engine_outputs.get("final_score", 0.0)),
 1175|             "account_balance": float(trade_data["account_balance"]),
 1176|         }
 1177|         planner = ExecutionPlannerV1_2(exec_planner_cfg)
 1178|         trade_plan = planner.plan(engine_outputs, engine_input, trade_context)
 1179|         logger.info(
 1180|             "ExecutionPlanner: %s | intent=%s | gate_score=%s",
 1181|             trade_plan.get("decision"),
 1182|             trade_plan.get("trade_intent"),
 1183|             trade_plan.get("gate", {}).get("final_score"),
 1184|         )
 1185| 
 1186|         ultron_result = {"decision": "skipped", "risk_reason": "planner_did_not_execute"}
 1187|         # EPIC-84 STORY-84.4: the per-intent TP1 multiplier and tp2 are REQUIRED. An intent with
 1188|         # no declared `crt_engine.tp1_atr_multiplier_<intent>` rejects THIS trade with a named
 1189|         # reason (D7) instead of silently borrowing the base multiplier / a 1.0/2.0 literal.
 1190|         _tp_missing: list = []
 1191|         if trade_plan.get("decision") == "execute":
 1192|             _crt_cfg  = engine_config["crt_engine"]   # presence enforced in _load_engine_config()
 1193|             _intent   = trade_plan.get("trade_intent", "UNKNOWN").upper()
 1194|             _tp1_key  = f"tp1_atr_multiplier_{_intent.lower()}"
 1195|             _tp_reject = _tp_multiplier_reject(
 1196|                 _crt_cfg, _intent, trade_plan.get("execution_id", "UNKNOWN"))
 1197|             if _tp_reject is not None:
 1198|                 _tp_missing = [_tp_reject["risk_reason"]]
 1199|                 logger.error("LIVE_HOOK: rejecting trade -- %s", _tp_reject["risk_reason"])
 1200|                 ultron_result = _tp_reject
 1201|         # Live SL anchor (CH-live-sl-anchor, 2026-10-15). `current_bar` = legacy: the stop sits
 1202|         # beyond THIS bar's low/high. `crt_engine_stop` = the stop the backtest's ExecutionEngine
 1203|         # would place now (`stop_price`: displacement candle or sweep wick + buffer x price ATR),
 1204|         # read from the feeder's shadow CRT engine. No setup for the plan's direction -> REJECT
 1205|         # with a named reason; never a fall-back to the bar anchor (one label, one policy).
 1206|         _sl_override = None
 1207|         if trade_plan.get("decision") == "execute" and not _tp_missing:
 1208|             _sl_override, _sl_reject = _live_sl_anchor_stop(
 1209|                 engine_config["execution_planner"], trade_data, trade_plan)
 1210|             if _sl_reject is not None:
 1211|                 _tp_missing = [_sl_reject["risk_reason"]]
 1212|                 logger.error("LIVE_HOOK: rejecting trade -- %s", _sl_reject["risk_reason"])
 1213|                 ultron_result = _sl_reject
 1214|         if trade_plan.get("decision") == "execute" and not _tp_missing:
 1215|             # ── CRT-style SL/TP (CRT engine is sole SL/TP authority) ─────────
 1216|             # ── T-16 (2026-07-23) RESOLVED by C3 (2026-07-29). The config illusion this
 1217|             # block used to document is CLOSED: `_load_engine_config()` now carries the
 1218|             # `crt_engine` section (nested), so `_crt_cfg` is the real section rather than
 1219|             # an always-empty dict.
 1220|             #
 1221|             # What that changed, stated plainly (this was a LIVE BEHAVIOUR CHANGE, made by
 1222|             # explicit user decision, not a parity-safe refactor):
 1223|             #   * `sl_atr_buffer` below used to raise KeyError on EVERY execute — the strict
 1224|             #     read hit the empty dict — so the live path could never reach SL/TP at all.
 1225|             #   * the per-intent TP1 multipliers now GOVERN instead of collapsing to 1.0:
 1226|             #     breakout 1.0->1.5, liq_sweep 1.0->1.2, pullback 1.0->0.8
 1227|             #     (reversal 1.0 and tp2 2.0 are unchanged in value).
 1228|             #
 1229|             # EPIC-84: the former `.get(..., <literal>)` fallbacks are gone; a missing key is
 1230|             # rejected above. Floor: tests/test_live_hook_crt_config_plumbing.py.
 1231|             _tp1_mult = float(_crt_cfg[_tp1_key])
 1232|             _tp2_mult = float(_crt_cfg["tp2_atr_multiplier"])
 1233|             # F-072 / DM-001: canonical atr is close-relative (FM-041).
 1234|             # compute_crt_levels wants price-unit ATR (FM-074 == atr * close).
 1235|             _atr_abs = float(engine_input["atr"]) * float(engine_input["close"])
 1236|             _crt = compute_crt_levels(
 1237|                 entry        = float(trade_plan["entry_price"]),
 1238|                 direction    = int(trade_plan["direction"]),
 1239|                 low          = float(engine_input["low"]),
 1240|                 high         = float(engine_input["high"]),
 1241|                 atr          = _atr_abs,
 1242|                 sl_atr_buffer= float(_require_cfg(_crt_cfg, "sl_atr_buffer", "crt_engine")),
 1243|                 tp1_mult     = _tp1_mult,
 1244|                 tp2_mult     = _tp2_mult,
 1245|                 sl_override  = _sl_override,   # None on live_sl_anchor=current_bar (legacy)
 1246|             )
 1247|             _prec = _precision(trade_plan["symbol"], exec_planner_cfg)
 1248|             trade_plan["stop_loss"]        = round(_crt["sl"],  _prec)
 1249|             trade_plan["take_profit_1"]    = round(_crt["tp1"], _prec)
 1250|             trade_plan["take_profit_2"]    = round(_crt["tp2"], _prec)
 1251|             # Contract D — true economic RR from SL/TP geometry (not CandleCommitment polarity).
 1252|             # Primary target = TP1; TP2 R stored for audit. UltronRiskGate.min_rr_ratio
 1253|             # consumes trade_plan["rr_ratio"] (post cost tax when configured).
 1254|             _entry_px = float(trade_plan["entry_price"])
 1255|             _sl_px = float(trade_plan["stop_loss"])
 1256|             _tp1_px = float(trade_plan["take_profit_1"])
 1257|             _tp2_px = float(trade_plan["take_profit_2"])
 1258|             _risk_px = abs(_entry_px - _sl_px)
 1259|             if _risk_px > 0:
 1260|                 trade_plan["rr_ratio"] = round(abs(_tp1_px - _entry_px) / _risk_px, 6)
 1261|                 trade_plan["rr_ratio_tp2"] = round(abs(_tp2_px - _entry_px) / _risk_px, 6)
 1262|             else:
 1263|                 trade_plan["rr_ratio"] = 0.0
 1264|                 trade_plan["rr_ratio_tp2"] = 0.0
 1265|             trade_plan["rr_source"] = "sl_tp_geometry"
 1266|             trade_plan["risk_percent"]     = float(_require_cfg(exec_planner_cfg, "risk_percent", "execution_planner"))
 1267|             _risk_dist = _crt["risk_dist"]
 1268|             # D11 (2026-09-30): account_balance is the DEPOSIT currency (INR). The hint
 1269|             # is now denominated in LOTS via the SAME bridge UltronRiskGate itself calls,
 1270|             # so the two can never disagree in units. Unlike Ultron's own Check 7, a
 1271|             # sizing-context/spec problem here does not fail the trade closed -- it just
 1272|             # leaves the hint unset (None), which UltronRiskGate treats as "compute the
 1273|             # size yourself"; Ultron's own strict sizing is still the authoritative gate.
 1274|             _balance   = float(trade_data["account_balance"])
 1275|             _hint_lots = None
 1276|             if _risk_dist > 0:
 1277|                 _risk_capital_inr = _balance * trade_plan["risk_percent"] / 100.0
 1278|                 try:
 1279|                     _spec = instrument_spec(
 1280|                         engine_config.get("instrument_specs"), trade_plan["symbol"],
 1281|                         consumer="live_engine_hook.position_size_hint",
 1282|                     )
 1283|                     _hint_lots, _hint_reason = size_trade_lots(
 1284|                         _risk_capital_inr,
 1285|                         float(engine_config.get("usd_to_inr_rate")),
 1286|                         _risk_dist,
 1287|                         float(_spec["contract_size"]), float(_spec["lot_step"]),
 1288|                         float(_spec["lot_min"]), float(_spec["lot_max"]),
 1289|                     )
 1290|                 except (ConfigKeyMissingError, TypeError) as exc:
 1291|                     logger.warning(
 1292|                         "LIVE_HOOK: position_size_hint sizing bridge unavailable for "
 1293|                         "%r (%s) -- leaving hint unset; UltronRiskGate performs its own "
 1294|                         "authoritative sizing.", trade_plan.get("symbol"), exc,
 1295|                     )
 1296|                     _hint_lots = None
 1297|             trade_plan["position_size_hint"] = _hint_lots
 1298|             logger.info(
 1299|                 "CRT levels: sl=%.5f tp1=%.5f tp2=%.5f risk_dist=%.5f rr_tp1=%.4f rr_tp2=%.4f (D/SL-TP)",
 1300|                 trade_plan["stop_loss"],
 1301|                 trade_plan["take_profit_1"],
 1302|                 trade_plan["take_profit_2"],
 1303|                 _risk_dist,
 1304|                 float(trade_plan.get("rr_ratio", 0.0)),
 1305|                 float(trade_plan.get("rr_ratio_tp2", 0.0)),
 1306|             )
 1307| 
 1308|             # ── GAP-6 fix: Naked-order guard ──────────────────────────────────
 1309|             # compute_crt_levels() returns sl=0.0 / tp=0.0 when ATR=0 or the
 1310|             # direction is unknown.  UltronRiskGate's Check 6 handles sl==entry
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.live_engine_hook:_build_ohlcv_and_auxiliary  src/runtime/live_engine_hook.py:597  `def _build_ohlcv_and_auxiliary(trade_data: dict) -> tuple[dict, dict]:`  - Split trade_data into (ohlcv, auxiliary) for FeatureStore.process().
- runtime.live_engine_hook:_get_regime_classifier  src/runtime/live_engine_hook.py:791  `def _get_regime_classifier() -> "RegimeClassifier | None":`
- runtime.live_engine_hook:_require_symbol  src/runtime/live_engine_hook.py:314  `def _require_symbol(data: dict, *, source: str = "Live trade_data") -> str:`  - Strict accessor for the instrument symbol — no fabricated default (T-11).
- runtime.live_engine_hook:_get_orchestrator  src/runtime/live_engine_hook.py:780  `def _get_orchestrator(pair: str, timeframe: str) -> "StrategyOrchestrator | None":`
- core.engine_runner:EngineRunner.__init__  src/core/engine_runner.py:355  `def __init__(self, config: dict):`
- config_layer.execution_planner:planner_config_from_production  src/config_layer/execution_planner.py:125  `def planner_config_from_production(prod_config: dict, symbol: str) -> dict:`  - The planner config for ``symbol`` from a loaded production config (fail closed).
- config_layer.execution_planner:ExecutionPlannerV1_2.__init__  src/config_layer/execution_planner.py:176  `def __init__(self, config: dict[str, Any]) -> None:`
- runtime.live_engine_hook:_tp_multiplier_reject  src/runtime/live_engine_hook.py:186  `def _tp_multiplier_reject(crt_cfg: dict, intent: str, execution_id: str) -> "dict | None":`  - EPIC-84 D7: the reject result when the TP multipliers for ``intent`` are undeclared.
- runtime.live_engine_hook:_live_sl_anchor_stop  src/runtime/live_engine_hook.py:212  `def _live_sl_anchor_stop(exec_cfg: dict, trade_data: dict,`  - Resolve the live stop's anchor. Returns (sl_override, reject).
- core.gate_intelligence:compute_crt_levels  src/core/gate_intelligence.py:24  `def compute_crt_levels(`  - Compute SL, TP1, TP2 using the CRT engine formula.
- runtime.live_engine_hook:_require_cfg  src/runtime/live_engine_hook.py:168  `def _require_cfg(cfg: dict, key: str, section: str) -> object:`  - Strict CONFIG accessor — raises if the key is absent (T-22, CLAUDE.md Section 6.5).
- runtime.live_engine_hook:_precision  src/runtime/live_engine_hook.py:255  `def _precision(symbol: str, exec_cfg: dict) -> int:`  - Return decimal precision for rounding prices for a given symbol.
TRIVIAL (omitted, <= 4 lines): _safe_float

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4], ?.compute[28], ?.evaluate[10], ?.is_tripped[2], ?.process[4]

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


============================== PACKET A-0290#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0290#2/2 (tier A) - root runtime.live_engine_hook:HookedLiveEngine.process
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HookedLiveEngine.process -> _build_engine_input -> _require_ohlcv_value -> _require_feature_value -> _derive_session -> _normalize_session -> _safe_float -> _load_engine_config
- Called from: runtime.live_engine_hook:_build_ohlcv_and_auxiliary
KNOWN (already recorded - do NOT re-report these):
- F-008: Concept drift is detected but NOT acted on
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla
- F-085: The FeatureStore canonical ingestion boundary never ran on the live path — a missing `global` declaration discarded the singleton, so every 
- F-103: Backtest and live run on two rails with disjoint decision-plane reachability — confirmed by import-graph assertion
- F-109: On the Engine rail, the planner's gate can never approve a REVERSAL or CONTINUATION entry on XAUUSD — `_vol_score` divides a dollar bar rang
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 
- F-115: Every strategy sized and placed stops from the CLOSE-RELATIVE `atr` as if it were a price distance, and rounded lots to nearest instead of f

CODE (only these functions are under review; STUBS are context only)
### runtime.live_engine_hook:HookedLiveEngine.process  (src/runtime/live_engine_hook.py:961-1459)  [WINDOW 1281-1459 of a 499-line function: names defined above line 1281 are out of view - list them under Need to see, do not guess]
  961|     def process(
  962|         self,
  963|         trade_data: dict,
  964|         gaussian_model,
  965|         scaler,
  966|         neural_fn=None,
  967|         candle_idx: int = 0,
  ...
 1281|                         consumer="live_engine_hook.position_size_hint",
 1282|                     )
 1283|                     _hint_lots, _hint_reason = size_trade_lots(
 1284|                         _risk_capital_inr,
 1285|                         float(engine_config.get("usd_to_inr_rate")),
 1286|                         _risk_dist,
 1287|                         float(_spec["contract_size"]), float(_spec["lot_step"]),
 1288|                         float(_spec["lot_min"]), float(_spec["lot_max"]),
 1289|                     )
 1290|                 except (ConfigKeyMissingError, TypeError) as exc:
 1291|                     logger.warning(
 1292|                         "LIVE_HOOK: position_size_hint sizing bridge unavailable for "
 1293|                         "%r (%s) -- leaving hint unset; UltronRiskGate performs its own "
 1294|                         "authoritative sizing.", trade_plan.get("symbol"), exc,
 1295|                     )
 1296|                     _hint_lots = None
 1297|             trade_plan["position_size_hint"] = _hint_lots
 1298|             logger.info(
 1299|                 "CRT levels: sl=%.5f tp1=%.5f tp2=%.5f risk_dist=%.5f rr_tp1=%.4f rr_tp2=%.4f (D/SL-TP)",
 1300|                 trade_plan["stop_loss"],
 1301|                 trade_plan["take_profit_1"],
 1302|                 trade_plan["take_profit_2"],
 1303|                 _risk_dist,
 1304|                 float(trade_plan.get("rr_ratio", 0.0)),
 1305|                 float(trade_plan.get("rr_ratio_tp2", 0.0)),
 1306|             )
 1307| 
 1308|             # ── GAP-6 fix: Naked-order guard ──────────────────────────────────
 1309|             # compute_crt_levels() returns sl=0.0 / tp=0.0 when ATR=0 or the
 1310|             # direction is unknown.  UltronRiskGate's Check 6 handles sl==entry
 1311|             # but never validates TP — a broker order with tp=0 goes out naked.
 1312|             # Reject before touching portfolio state to keep the gate stateless.
 1313|             _sl_ok = bool(trade_plan.get("stop_loss"))
 1314|             _tp_ok = bool(trade_plan.get("take_profit_1"))
 1315|             if not _sl_ok or not _tp_ok:
 1316|                 logger.error(
 1317|                     "LIVE_HOOK: SL/TP incomplete after CRT levels "
 1318|                     "(sl=%s tp1=%s risk_dist=%.5f) — rejecting to prevent naked order.",
 1319|                     trade_plan.get("stop_loss"), trade_plan.get("take_profit_1"), _risk_dist,
 1320|                 )
 1321|                 ultron_result = {
 1322|                     "decision":            "reject",
 1323|                     "risk_reason":         "MISSING_SL_TP",
 1324|                     "execution_id":        trade_plan.get("execution_id", "UNKNOWN"),
 1325|                     "final_position_size": 0.0,
 1326|                     "portfolio_state":     {},
 1327|                 }
 1328|             else:
 1329|                 # Portfolio state keys must all be present in trade_data — no defaults
 1330|                 required_portfolio_keys = (
 1331|                     "account_balance", "total_open_risk_pct",
 1332|                     "trades_today", "daily_loss_pct", "open_positions"
 1333|                 )
 1334|                 missing_ps = [k for k in required_portfolio_keys if k not in trade_data]
 1335|                 if missing_ps:
 1336|                     raise KeyError(
 1337|                         f"LIVE_HOOK: missing portfolio state keys in trade_data: {missing_ps}. "
 1338|                         "Caller must supply all portfolio state fields."
 1339|                     )
 1340|                 portfolio_state = {
 1341|                     "account_balance":      float(trade_data["account_balance"]),
 1342|                     "total_open_risk_pct":  float(trade_data["total_open_risk_pct"]),
 1343|                     "trades_today":         int(trade_data["trades_today"]),
 1344|                     "daily_loss_pct":       float(trade_data["daily_loss_pct"]),
 1345|                     "open_positions":       int(trade_data["open_positions"]),
 1346|                     # FRAG-2: omit → skip; empty dict → skip; populated → duplicate guard.
 1347|                     "positions":            trade_data.get("positions", {}),
 1348|                 }
 1349|                 _daily_reset_tracker.apply_reset_if_new_day(portfolio_state)  # GAP-006
 1350|                 ultron_cfg = engine_config.get("ultron_risk_gate")
 1351|                 if not isinstance(ultron_cfg, dict):
 1352|                     raise RuntimeError(
 1353|                         "LIVE_HOOK: 'ultron_risk_gate' missing from engine_config. "
 1354|                         "Ensure _load_engine_config() includes it."
 1355|                     )
 1356|                 # Regime-aware risk pre-scaling via UltronRiskGateWrapper (SR-1 compliant:
 1357|                 # wrapper never bypasses UltronRiskGate — it only pre-scales risk_percent
 1358|                 # by regime factor before delegating unconditionally to gate.evaluate()).
 1359|                 # regime is set by EngineRunner.run() Step 6/7 and is always present.
 1360|                 _regime = str(engine_outputs.get("regime", "neutral"))
 1361|                 gate = self._ultron_gate if self._ultron_gate is not None else UltronRiskGate(
 1362|                     ultron_cfg,
 1363|                     instrument_specs=engine_config.get("instrument_specs"),
 1364|                     usd_inr_rate=engine_config.get("usd_to_inr_rate"),
 1365|                 )
 1366|                 wrapper = UltronRiskGateWrapper(
 1367|                     gate,
 1368|                     regime_factors=ultron_cfg.get("regime_factors"),  # from ultron_risk_gate config
 1369|                     # T-16: strict — `debug_mode` is declared in the engine_runner section and
 1370|                     # IS present in the merged engine_config (verified), so the literal fallback
 1371|                     # was dead weight that would have masked a future config regression.
 1372|                     debug_mode=bool(_require_cfg(engine_config, "debug_mode", "engine_runner")),
 1373|                 )
 1374|                 ultron_result = wrapper.evaluate(trade_plan, portfolio_state, regime=_regime)
 1375|                 logger.info(
 1376|                     "UltronRiskGate: %s | reason=%s | size=%s | regime=%s | risk_factor=%s",
 1377|                     ultron_result.get("decision"),
 1378|                     ultron_result.get("risk_reason"),
 1379|                     ultron_result.get("final_position_size"),
 1380|                     _regime,
 1381|                     wrapper._factors.get(_regime, 1.0),
 1382|                 )
 1383| 
 1384|         outcome = {
 1385|             "win": False,
 1386|             "rr": float(trade_plan.get("rr_ratio", 0.0)),
 1387|             "gaussian_rr": float(result.get("expected_rr", 0.0)),
 1388|             "rr_fusion": float((engine_outputs.get("rr") or {}).get("rr", 0.0)),
 1389|             "p_win": float(context["gaussian_p_win"]),
 1390|             "trade_plan": trade_plan,
 1391|             "ultron": ultron_result,
 1392|             "drift_severity": _drift_severity,
 1393|             # ── BitNet adaptive-threshold audit (defaults preserve old shape) ──
 1394|             # Live path does not currently invoke BitNet inference; fields are
 1395|             # populated only if EngineRunner forwards a bitnet_score upstream.
 1396|             "bitnet_score_at_entry":    float(engine_outputs.get("bitnet_score", 0.0)),
 1397|             "bitnet_decision_at_entry": str(engine_outputs.get("bitnet_decision", "")),
 1398|         }
 1399|         collector.collect(trade_id, engine_input, engine_outputs, outcome, context=context)
 1400| 
 1401|         # ── Sprint 6: StrategyOrchestrator + KillSwitch + Telegram + MT5 ───────
 1402| 
 1403|         _pair = _require_symbol(trade_data)
 1404|         _tf   = str(trade_data.get("timeframe", timeframe))
 1405| 
 1406|         result["trade_plan"] = trade_plan
 1407|         result["ultron"] = ultron_result
 1408| 
 1409|         # 1. Kill switch pre-check — block if already tripped
 1410|         _ks = _get_kill_switch()
 1411|         _ks_blocked = False
 1412|         if _ks is not None and _ks.is_tripped():
 1413|             _ks_blocked = True
 1414|             logger.warning(
 1415|                 "LIVE_HOOK: KillSwitch ACTIVE (%s) — blocking execution for %s.",
 1416|                 _ks.trip_reason(), _pair,
 1417|             )
 1418|             result["ks_blocked"]  = True
 1419|             result["ks_reason"]   = _ks.trip_reason()
 1420|             result["drift_severity"] = _drift_severity
 1421|             result["mt5_ticket"] = None
 1422|             return result
 1423| 
 1424|         # StrategyOrchestrator already ran as 5th engine before EngineRunner — see
 1425|         # pre-run block above.  Attach its result to output for callers/logging.
 1426|         if _orch_result is not None:
 1427|             result["orchestrator"] = _orch_result.to_dict()
 1428| 
 1429|         # XOR: default hook_submit_orders=False → no Telegram-as-order, no MT5 send.
 1430|         _mt5_ticket = self._emit_live_io(
 1431|             ultron_result=ultron_result,
 1432|             ks_blocked=_ks_blocked,
 1433|             trade_plan=trade_plan,
 1434|             pair=_pair,
 1435|             timeframe=_tf,
 1436|             close=float(engine_input["close"]),
 1437|             confidence=float(engine_outputs.get("final_score", 0.0)),
 1438|             orch_result=_orch_result,
 1439|         )
 1440| 
 1441|         result["ks_blocked"]   = _ks_blocked
 1442|         result["ks_reason"]    = _ks.trip_reason() if _ks is not None else ""
 1443|         result["mt5_ticket"]   = _mt5_ticket
 1444|         result["drift_severity"] = _drift_severity
 1445| 
 1446|         # §13 item8 / §9 — ledger completeness, additive-only. Mirrors the backtest
 1447|         # path's TradeProvenanceV1 stamping (config version/hash, model pins,
 1448|         # strategy id) without touching trade_id generation or the collector.collect
 1449|         # call above: trade_id/TradeIdentityV1 canonicalization is a separate,
 1450|         # already-tracked initiative (journal.trade_identity_v1_0) and out of scope
 1451|         # for a config-authority change. Best-effort — never blocks the live result.
 1452|         try:
 1453|             from runtime.backtest_v2 import _build_provenance_base
 1454|             result["provenance"] = _build_provenance_base(_pair, "")
 1455|         except Exception as _prov_exc:  # noqa: BLE001
 1456|             logger.debug("LIVE_HOOK: provenance stamping failed: %s", _prov_exc)
 1457|             result["provenance"] = {}
 1458| 
 1459|         return result
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.live_engine_hook:_build_ohlcv_and_auxiliary  src/runtime/live_engine_hook.py:597  `def _build_ohlcv_and_auxiliary(trade_data: dict) -> tuple[dict, dict]:`  - Split trade_data into (ohlcv, auxiliary) for FeatureStore.process().
- runtime.live_engine_hook:_get_regime_classifier  src/runtime/live_engine_hook.py:791  `def _get_regime_classifier() -> "RegimeClassifier | None":`
- runtime.live_engine_hook:_require_symbol  src/runtime/live_engine_hook.py:314  `def _require_symbol(data: dict, *, source: str = "Live trade_data") -> str:`  - Strict accessor for the instrument symbol — no fabricated default (T-11).
- runtime.live_engine_hook:_get_orchestrator  src/runtime/live_engine_hook.py:780  `def _get_orchestrator(pair: str, timeframe: str) -> "StrategyOrchestrator | None":`
- core.engine_runner:EngineRunner.__init__  src/core/engine_runner.py:355  `def __init__(self, config: dict):`
- config_layer.execution_planner:planner_config_from_production  src/config_layer/execution_planner.py:125  `def planner_config_from_production(prod_config: dict, symbol: str) -> dict:`  - The planner config for ``symbol`` from a loaded production config (fail closed).
- config_layer.execution_planner:ExecutionPlannerV1_2.__init__  src/config_layer/execution_planner.py:176  `def __init__(self, config: dict[str, Any]) -> None:`
- runtime.live_engine_hook:_tp_multiplier_reject  src/runtime/live_engine_hook.py:186  `def _tp_multiplier_reject(crt_cfg: dict, intent: str, execution_id: str) -> "dict | None":`  - EPIC-84 D7: the reject result when the TP multipliers for ``intent`` are undeclared.
- runtime.live_engine_hook:_live_sl_anchor_stop  src/runtime/live_engine_hook.py:212  `def _live_sl_anchor_stop(exec_cfg: dict, trade_data: dict,`  - Resolve the live stop's anchor. Returns (sl_override, reject).
- core.gate_intelligence:compute_crt_levels  src/core/gate_intelligence.py:24  `def compute_crt_levels(`  - Compute SL, TP1, TP2 using the CRT engine formula.
- runtime.live_engine_hook:_require_cfg  src/runtime/live_engine_hook.py:168  `def _require_cfg(cfg: dict, key: str, section: str) -> object:`  - Strict CONFIG accessor — raises if the key is absent (T-22, CLAUDE.md Section 6.5).
- runtime.live_engine_hook:_precision  src/runtime/live_engine_hook.py:255  `def _precision(symbol: str, exec_cfg: dict) -> int:`  - Return decimal precision for rounding prices for a given symbol.
TRIVIAL (omitted, <= 4 lines): _safe_float

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4], ?.compute[28], ?.evaluate[10], ?.is_tripped[2], ?.process[4]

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


============================== PACKET A-0292 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0292 (tier A) - root runtime.live_rail_feeder:LiveRailFeeder.push
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LiveRailFeeder.push -> LiveRailFeeder._ensure_features -> LiveRailFeeder._bars_to_frame -> build_features -> CRTShadowEngine.on_bar [i]
- Called from: research.model_runners.substrate:iter_bar_contexts, runtime.live_rail_feeder:LiveRailFeeder.ready
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 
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
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at

CODE (only these functions are under review; STUBS are context only)
### runtime.live_rail_feeder:LiveRailFeeder.push  (src/runtime/live_rail_feeder.py:120-136)
  120|     def push(self, bar: ClosedBar) -> None:
  121|         bar.validate()
  122|         if bar.symbol != self._symbol:
  123|             raise ValueError(
  124|                 f"LiveRailFeeder: symbol {bar.symbol!r} != {self._symbol!r}"
  125|             )
  126|         self._bars.append(bar)
  127|         self._features_for_n = -1
  128|         self._last_features = None
  129|         self._last_bar_features = None
  130|         if self._crt_shadow is not None:
  131|             # Every bar reaches the shadow engine, warmup included (its driver skips warmup
  132|             # itself). Its `bar_features` are this bar's pipeline row read through
  133|             # BarFeatureFrame, the backtest's own per-bar authority; None inside the pipeline
  134|             # warmup, exactly as the backtest's frame has no row there.
  135|             self._ensure_features()
  136|             self._crt_shadow.on_bar(bar.candle, self._last_bar_features)

### runtime.live_rail_feeder:LiveRailFeeder._ensure_features  (src/runtime/live_rail_feeder.py:199-223)
  199|     def _ensure_features(self) -> None:
  200|         if self._features_for_n == len(self._bars):
  201|             return
  202|         self._features_for_n = len(self._bars)
  203|         self._last_features = None
  204|         # finalize() drops the first warmup rows — need strictly more than warmup.
  205|         if len(self._bars) <= self._warmup:
  206|             return
  207|         frame = self._bars_to_frame()
  208|         pipeline = FeaturePipeline(frame, timeframe=self._timeframe)
  209|         enriched, _vectors = pipeline.run()
  210|         if len(enriched) == 0:
  211|             logger.warning(
  212|                 "LIVE_RAIL: FeaturePipeline produced 0 rows after n=%d warmup=%d",
  213|                 len(self._bars), self._warmup,
  214|             )
  215|             return
  216|         last_row = enriched.iloc[-1]
  217|         features = build_features(last_row)
  218|         features[_HOOK_MACD_ALIAS] = float(features["macd_hist_z"])
  219|         self._last_features = features
  220|         if self._crt_shadow is not None:
  221|             from features.bar_feature_frame import BarFeatureFrame
  222|             self._last_bar_features = BarFeatureFrame.from_enriched(
  223|                 enriched, _vectors).for_candle(self._bars[-1].candle)

### runtime.live_rail_feeder:LiveRailFeeder._bars_to_frame  (src/runtime/live_rail_feeder.py:225-237)
  225|     def _bars_to_frame(self) -> pd.DataFrame:
  226|         rows = []
  227|         for bar in self._bars:
  228|             c = bar.candle
  229|             rows.append({
  230|                 "timestamp": c.timestamp,
  231|                 "open": float(c.open),
  232|                 "high": float(c.high),
  233|                 "low": float(c.low),
  234|                 "close": float(c.close),
  235|                 "volume": float(c.volume),
  236|             })
  237|         return pd.DataFrame(rows)

### features.feature_pipeline:build_features  (src/features/feature_pipeline.py:365-405)
  365| def build_features(row: "pd.Series") -> dict:
  366|     """
  367|     Compute every canonical feature from a single enriched DataFrame row.
  368| 
  369|     The row MUST come from a DataFrame that has been processed by
  370|     FeaturePipeline.run() — i.e., all intermediate columns must be present.
  371| 
  372|     CANONICAL_FEATURES is the SINGLE SOURCE OF TRUTH (48 names; dim fixed at v5.0, F-076;
  373|     current schema is v6.0 — two slots renamed in place, F-107, dim unchanged).
  374|     This function returns EXACTLY those keys — no more, no less.
  375| 
  376|     Args:
  377|         row: a single pandas Series from the enriched DataFrame
  378| 
  379|     Returns:
  380|         dict with EXACTLY the CANONICAL_FEATURES keys
  381| 
  382|     Raises:
  383|         ValueError: if any required column is missing from row
  384|         ValueError: if any computed feature is NaN or infinite
  385|     """
  386|     required_cols = list(CANONICAL_FEATURES)
  387|     missing_cols = [c for c in required_cols if c not in row.index]
  388|     if missing_cols:
  389|         raise ValueError(
  390|             f"build_features: row is missing required columns: {missing_cols}. "
  391|             "Ensure FeaturePipeline.run() has been called on the DataFrame first."
  392|         )
  393| 
  394|     # Build dict with every canonical feature — exact keys, float values
  395|     features = {col: float(row[col]) for col in CANONICAL_FEATURES}
  396| 
  397|     # NaN guard — fail fast rather than poisoning the model
  398|     for k, v in features.items():
  399|         if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
  400|             raise ValueError(
  401|                 f"build_features: feature '{k}' = {v} is invalid (NaN/inf/None). "
  402|                 "Check input data quality or warmup period."
  403|             )
  404| 
  405|     return features
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).
- features.bar_feature_frame:BarFeatureFrame.from_enriched  src/features/bar_feature_frame.py:37  `def from_enriched(cls, enriched_df, feature_vectors) -> "BarFeatureFrame":`  - From FeaturePipeline.run()'s (enriched_df, feature_vectors) pair.
TRIVIAL (omitted, <= 4 lines): CRTShadowEngine.on_bar

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.step[5], ?.validate[7]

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

