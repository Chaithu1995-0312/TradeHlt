
============================== PACKET A-0134 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0134 (tier A) - root execution.loop:SystemState.pause
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SystemState.pause -> SystemState.resume [i] -> SystemState.stop [i] -> ExecutionLoop.__init__ [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-013: The multi-signal scan→allocate→ExecutionLoop path is BUILT but ORPHANED (live runs the single-candle spine)
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla

CODE (only these functions are under review; STUBS are context only)
### execution.loop:ExecutionLoop.__init__  (src/execution/loop.py:60-88)
   60|     def __init__(
   61|         self,
   62|         scanner,
   63|         ranker,
   64|         pool,
   65|         regime_classifier,
   66|         config_router,
   67|         allocator,
   68|         risk_gate: Optional[Callable] = None,    # callable(signal) → {allow: bool}
   69|         alert_manager=None,
   70|         override_handler=None,
   71|         trade_executor: Optional[Callable] = None,  # callable(signal, config, allocation)
   72|         tick_seconds: int = 60,
   73|         top_k: int = 3,
   74|         max_ticks: Optional[int] = None,           # for testing only
   75|     ):
   76|         self.scanner = scanner
   77|         self.ranker = ranker
   78|         self.pool = pool
   79|         self.regime_clf = regime_classifier
   80|         self.config_router = config_router
   81|         self.allocator = allocator
   82|         self.risk_gate = risk_gate
   83|         self.alert_manager = alert_manager
   84|         self.override_handler = override_handler
   85|         self.trade_executor = trade_executor
   86|         self.tick_seconds = tick_seconds
   87|         self.top_k = top_k
   88|         self.max_ticks = max_ticks
TRIVIAL (omitted, <= 4 lines): SystemState.pause, SystemState.resume, SystemState.stop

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


============================== PACKET A-0135 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0135 (tier A) - root execution.loop:ExecutionLoop.run
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExecutionLoop.run -> SystemState.__init__ -> ExecutionLoop._sleep -> ExecutionLoop._process_tick -> ExecutionLoop._process_signal -> ConfigRouter.select_profile [i] -> PortfolioAllocator.allocate [i] -> ExposureTracker.total_risk [i]
- Called from: portfolio.allocator:PortfolioAllocator.current_exposure, portfolio.replay:replay_allocator, regime.config_router:ConfigRouter.select_config
KNOWN (already recorded - do NOT re-report these):
- F-013: The multi-signal scan→allocate→ExecutionLoop path is BUILT but ORPHANED (live runs the single-candle spine)
- F-073: There is no live execution rail — `HookedLiveEngine` is never instantiated anywhere in the repository; its one would-be caller imports a cla

CODE (only these functions are under review; STUBS are context only)
### execution.loop:ExecutionLoop.run  (src/execution/loop.py:90-127)
   90|     def run(self, state: Optional[SystemState] = None) -> list:
   91|         """
   92|         Run execution loop. Blocks until state.running=False or max_ticks reached.
   93| 
   94|         Returns list of executed signal dicts (for audit/testing).
   95|         """
   96|         if state is None:
   97|             state = SystemState()
   98| 
   99|         executed = []
  100|         tick = 0
  101| 
  102|         while state.running:
  103|             if self.max_ticks is not None and tick >= self.max_ticks:
  104|                 log.info("ExecutionLoop: max_ticks=%d reached — stopping", self.max_ticks)
  105|                 break
  106| 
  107|             tick += 1
  108| 
  109|             # Kill switch
  110|             if state.paused:
  111|                 log.debug("ExecutionLoop: paused — skipping tick %d", tick)
  112|                 self._sleep(1)
  113|                 continue
  114| 
  115|             log.info("ExecutionLoop: tick %d", tick)
  116| 
  117|             try:
  118|                 tick_executed = self._process_tick(state)
  119|                 executed.extend(tick_executed)
  120|                 state.signals = [s for s in executed[-20:]]  # keep last 20
  121|             except Exception as exc:
  122|                 log.error("ExecutionLoop: tick %d error: %s", tick, exc)
  123| 
  124|             if self.max_ticks is None:
  125|                 self._sleep(self.tick_seconds)
  126| 
  127|         return executed

### execution.loop:ExecutionLoop._process_tick  (src/execution/loop.py:129-150)
  129|     def _process_tick(self, state: SystemState) -> list:
  130|         """One tick: scan → rank → top_k → route → allocate → gate → alert → override."""
  131|         executed = []
  132| 
  133|         # 1. Scan
  134|         signals = self.scanner.scan()
  135|         if not signals:
  136|             return []
  137| 
  138|         # 2. Rank
  139|         ranked = self.ranker.rank(signals)
  140| 
  141|         # 3. Top-K
  142|         top = self.pool.top_k(ranked, k=self.top_k)
  143| 
  144|         for signal in top:
  145|             result = self._process_signal(signal)
  146|             if result:
  147|                 executed.append(result)
  148|                 state.positions.append(result)
  149| 
  150|         return executed

### execution.loop:ExecutionLoop._process_signal  (src/execution/loop.py:152-212)
  152|     def _process_signal(self, signal: dict) -> Optional[dict]:
  153|         """Process a single signal through the full pipeline.
  154| 
  155|         EPIC-84 trade-time rule: a scanner signal missing its identity key is
  156|         REJECTED here (never given a placeholder symbol and carried into the
  157|         risk gate / alert / execution steps below). The loop keeps running.
  158|         """
  159|         absent = missing_keys(signal, ("symbol",))
  160|         if absent:
  161|             log.info("ExecutionLoop: signal REJECTED — %s", missing_reason("signal", absent))
  162|             return None
  163|         symbol = signal["symbol"]
  164| 
  165|         # 4. Regime → config
  166|         regime = self.regime_clf.classify(signal)
  167|         config = self.config_router.select_profile(regime)
  168| 
  169|         # 5. Allocate
  170|         allocation = self.allocator.allocate(signal)
  171|         if allocation["action"] == "REJECT":
  172|             log.info("ExecutionLoop: %s REJECTED by allocator: %s", symbol, allocation["reason"])
  173|             return None
  174| 
  175|         signal["risk"] = allocation["risk"]
  176|         signal["regime"] = regime
  177|         signal["config_profile"] = config
  178| 
  179|         # 6. Risk gate (Ultron)
  180|         if self.risk_gate is not None:
  181|             gate_result = self.risk_gate(signal)
  182|             # EPIC-84 KEPT: this is the gate's own return value, not a per-trade
  183|             # payload field — absence already fails CLOSED (blocks the trade), so
  184|             # there is no unsafe silent default to remove here.
  185|             if not gate_result.get("allow", False):
  186|                 log.info("ExecutionLoop: %s BLOCKED by risk gate: %s", symbol, gate_result.get("reason"))
  187|                 return None
  188| 
  189|         # 7. Alert
  190|         if self.alert_manager is not None:
  191|             self.alert_manager.send(signal)
  192| 
  193|         # 8. Override (human decision)
  194|         if self.override_handler is not None:
  195|             decision = self.override_handler.wait_for_decision(signal)
  196|             action = decision.get("action")
  197|             if action in ("SKIP", "TIMEOUT_SKIP"):
  198|                 log.info("ExecutionLoop: %s SKIPPED by override", symbol)
  199|                 return None
  200|             if action == "REDUCE":
  201|                 # EPIC-84 KEPT: OverrideHandler.wait_for_decision() sets "factor" on
  202|                 # every return path — this default is unreachable, not a live fallback.
  203|                 signal["risk"] *= decision.get("factor", 0.5)
  204| 
  205|         # 9. Execute
  206|         if self.trade_executor is not None:
  207|             self.trade_executor(signal, config, allocation)
  208| 
  209|         # EPIC-84 KEPT: signal["risk"] is set unconditionally at step 5 above and
  210|         # every earlier return happens before that assignment — unreachable default.
  211|         log.info("ExecutionLoop: EXECUTED %s risk=%.5f", symbol, signal.get("risk", 0))
  212|         return signal

### regime.config_router:ConfigRouter.select_profile  (src/regime/config_router.py:83-95)
   83|     def select_profile(self, regime: str) -> str:
   84|         """
   85|         Map regime to config profile name.
   86| 
   87|         Args:
   88|             regime: e.g. "TRENDING", "RANGING", "HIGH_VOLATILITY"
   89| 
   90|         Returns:
   91|             Profile name string: "SAFE" | "BALANCED" | "AGGRESSIVE"
   92|         """
   93|         profile = self._map[regime] if regime in self._map else self._map["DEFAULT"]
   94|         log.debug("ConfigRouter: regime=%s → profile=%s", regime, profile)
   95|         return profile

### portfolio.allocator:PortfolioAllocator.allocate  (src/portfolio/allocator.py:49-115)
   49|     def allocate(self, signal: dict) -> dict:
   50|         """
   51|         Decide whether to allocate capital to this signal and how much.
   52| 
   53|         Args:
   54|             signal: dict with at minimum:
   55|                     - 'symbol': str
   56|                     - 'confidence': float (0–1)
   57|                     Optional: 'rr', 'regime', etc.
   58| 
   59|         Returns:
   60|             {
   61|                 "action": "ALLOCATE" | "REJECT",
   62|                 "risk": float,          ← only present when ALLOCATE
   63|                 "reason": str,
   64|             }
   65|         """
   66|         symbol = signal.get("symbol", "UNKNOWN")
   67|         current_exposure = self.tracker.total_risk()
   68| 
   69|         # Gate 1: portfolio risk capacity
   70|         if self.policy.portfolio_at_capacity(current_exposure):
   71|             reason = (
   72|                 "REJECT: portfolio at max risk capacity "
   73|                 "(current={:.4f} >= max={:.4f})".format(
   74|                     current_exposure, self.policy.max_portfolio_risk
   75|                 )
   76|             )
   77|             log.info("PortfolioAllocator: %s", reason)
   78|             return {"action": "REJECT", "risk": 0.0, "reason": reason}
   79| 
   80|         # Compute correlation with existing positions
   81|         existing_symbols = [p["symbol"] for p in self.tracker.positions()]
   82|         max_corr = self.corr.max_correlation_with_existing(symbol, existing_symbols)
   83| 
   84|         # Compute risk size
   85|         risk = self.policy.compute_risk(
   86|             signal=signal,
   87|             current_exposure=current_exposure,
   88|             max_correlation=max_corr,
   89|         )
   90| 
   91|         # Gate 2: ensure allocation doesn't breach portfolio cap
   92|         if current_exposure + risk > self.policy.max_portfolio_risk:
   93|             # Trim risk to fit within cap
   94|             trimmed = max(0.0, self.policy.max_portfolio_risk - current_exposure)
   95|             log.info(
   96|                 "PortfolioAllocator: trimming risk from %.5f to %.5f to fit cap",
   97|                 risk, trimmed,
   98|             )
   99|             risk = trimmed
  100| 
  101|         if risk <= 0:
  102|             return {
  103|                 "action": "REJECT",
  104|                 "risk": 0.0,
  105|                 "reason": "REJECT: trimmed risk is zero (portfolio cap fully consumed)",
  106|             }
  107| 
  108|         reason = (
  109|             "ALLOCATE: symbol={} risk={:.5f} "
  110|             "exposure_before={:.4f} max_corr={:.2f}".format(
  111|                 symbol, risk, current_exposure, max_corr
  112|             )
  113|         )
  114|         log.info("PortfolioAllocator: %s", reason)
  115|         return {"action": "ALLOCATE", "risk": risk, "reason": reason}
STUBS (callees outside this flow - signature + first docstring line only)
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
- scanner.signal_pool:SignalPool.top_k  src/scanner/signal_pool.py:40  `def top_k(self, signals: list, k: int = _DEFAULT_K) -> list:`  - Return at most k signals from a ranked (best-first) list.
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:missing_reason  src/config_layer/strict_config.py:155  `def missing_reason(section_name: str, missing: Iterable[str]) -> str:`  - Reject reason for a trade whose payload lacks required values.
- execution.override_handler:OverrideHandler.wait_for_decision  src/execution/override_handler.py:49  `def wait_for_decision(self, signal: dict) -> dict:`  - Present signal and wait for human decision.
- portfolio.capital_policy:CapitalPolicy.portfolio_at_capacity  src/portfolio/capital_policy.py:109  `def portfolio_at_capacity(self, current_exposure: float) -> bool:`  - Return True if portfolio risk cap is reached or exceeded.
- portfolio.exposure_tracker:ExposureTracker.positions  src/portfolio/exposure_tracker.py:60  `def positions(self) -> list:`  - Return list of all open position dicts (copies).
- portfolio.correlation_engine:CorrelationEngine.max_correlation_with_existing  src/portfolio/correlation_engine.py:144  `def max_correlation_with_existing(self, symbol: str, existing_symbols: list) -> float:`  - Return max correlation between `symbol` and any existing position.
- portfolio.capital_policy:CapitalPolicy.compute_risk  src/portfolio/capital_policy.py:60  `def compute_risk(`  - Compute risk fraction for this trade.
TRIVIAL (omitted, <= 4 lines): SystemState.__init__, ExecutionLoop._sleep, ExposureTracker.total_risk

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4], ?.rank[2], ?.scan[2], ?.send[3]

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


============================== PACKET A-0136 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0136 (tier A) - root execution.override_handler:OverrideHandler.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): OverrideHandler.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### execution.override_handler:OverrideHandler.__init__  (src/execution/override_handler.py:39-47)
   39|     def __init__(
   40|         self,
   41|         timeout: int = _DEFAULT_TIMEOUT,
   42|         reduce_factor: float = _DEFAULT_REDUCE_FACTOR,
   43|         input_fn: Optional[callable] = None,  # inject for testing
   44|     ):
   45|         self.timeout = timeout
   46|         self.reduce_factor = reduce_factor
   47|         self._input_fn = input_fn or input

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


============================== PACKET A-0240 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0240 (tier A) - root execution.loop:ExecutionLoop.run
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CapitalPolicy.portfolio_at_capacity -> ExposureTracker.positions [i] -> CorrelationEngine.max_correlation_with_existing [i] -> CorrelationEngine.correlation -> CorrelationEngine._compute_matrix -> CorrelationEngine._get_tracked_instruments -> CorrelationEngine._load_closes -> CorrelationEngine._pearson
- Called from: portfolio.allocator:PortfolioAllocator.allocate, scanner.signal_pool:SignalPool._top_k_deduplicated

CODE (only these functions are under review; STUBS are context only)
### portfolio.correlation_engine:CorrelationEngine.correlation  (src/portfolio/correlation_engine.py:109-142)
  109|     def correlation(self, sym1: str, sym2: str) -> float:
  110|         """Return estimated correlation in [0, 1]. Magnitude only."""
  111|         if not sym1 or not sym2:
  112|             return 0.0
  113|         if sym1 == sym2:
  114|             return 1.0
  115| 
  116|         s1, s2 = sym1.upper(), sym2.upper()
  117|         key    = tuple(sorted([s1, s2]))
  118| 
  119|         now = time.time()
  120|         if self._cache is not None and (now - self._cache.computed_at) < self._cache_ttl:
  121|             val = self._cache.matrix.get(key)
  122|             if val is not None:
  123|                 return val
  124|         else:
  125|             try:
  126|                 self._cache = self._compute_matrix()
  127|                 val = self._cache.matrix.get(key)
  128|                 if val is not None:
  129|                     return val
  130|             except Exception as exc:
  131|                 emit_integrity_event(
  132|                     "CORRELATION_COMPUTE_FAILED", "WARNING", _SOURCE,
  133|                     {"inst_a": s1, "inst_b": s2, "error": str(exc)},
  134|                 )
  135| 
  136|         static_val = self._heuristic_correlation(s1, s2)
  137|         emit_integrity_event(
  138|             "CORRELATION_STATIC_FALLBACK", "WARNING", _SOURCE,
  139|             {"inst_a": s1, "inst_b": s2, "static_value": static_val,
  140|              "reason": "pair missing from rolling matrix"},
  141|         )
  142|         return static_val

### portfolio.correlation_engine:CorrelationEngine._compute_matrix  (src/portfolio/correlation_engine.py:241-265)
  241|     def _compute_matrix(self) -> _CorrMatrix:
  242|         instruments = self._get_tracked_instruments()
  243|         closes: dict = {}
  244|         for inst in instruments:
  245|             arr = self._load_closes(inst)
  246|             if arr is not None:
  247|                 closes[inst] = arr
  248| 
  249|         matrix:  dict = {}
  250|         sources: dict = {k: len(v) for k, v in closes.items()}
  251|         insts = sorted(closes.keys())
  252|         for i, a in enumerate(insts):
  253|             for b in insts[i + 1:]:
  254|                 arr_a, arr_b = closes[a], closes[b]
  255|                 n = min(len(arr_a), len(arr_b))
  256|                 r = self._pearson(arr_a[-n:], arr_b[-n:])
  257|                 if r is not None:
  258|                     matrix[tuple(sorted([a, b]))] = r
  259| 
  260|         return _CorrMatrix(
  261|             matrix=matrix,
  262|             computed_at=time.time(),
  263|             n_days=self._lookback_days,
  264|             sources=sources,
  265|         )

### portfolio.correlation_engine:CorrelationEngine._get_tracked_instruments  (src/portfolio/correlation_engine.py:152-178)
  152|     def _get_tracked_instruments(self) -> list:
  153|         """Union of data_ingestion.pairs ∪ inout.scanner.allowed_symbols.
  154|         No hardcoded list — automatic coverage of whatever the system trades."""
  155|         try:
  156|             from src.config_layer.production_config import get_prod_section
  157|             di    = get_prod_section("data_ingestion")
  158|             inout = get_prod_section("inout")
  159|         except Exception as exc:
  160|             emit_integrity_event(
  161|                 "CORRELATION_CONFIG_UNAVAILABLE", "WARNING", _SOURCE,
  162|                 {"error": str(exc)},
  163|             )
  164|             return []
  165| 
  166|         instruments = set()
  167|         for pair in di.get("pairs", []):
  168|             instruments.add(str(pair).upper())
  169|         for sym in inout.get("scanner", {}).get("allowed_symbols", []):
  170|             instruments.add(str(sym).upper())
  171| 
  172|         if not instruments:
  173|             emit_integrity_event(
  174|                 "CORRELATION_NO_INSTRUMENTS", "WARNING", _SOURCE,
  175|                 {"config_keys_checked": ["data_ingestion.pairs",
  176|                                          "inout.scanner.allowed_symbols"]},
  177|             )
  178|         return sorted(instruments)

### portfolio.correlation_engine:CorrelationEngine._load_closes  (src/portfolio/correlation_engine.py:180-223)
  180|     def _load_closes(self, instrument: str) -> Optional[np.ndarray]:
  181|         """Load up to `lookback_days + buffer` daily closes. Returns None if
  182|         unavailable, insufficient, or stale."""
  183|         if self._fetcher is None:
  184|             return None
  185| 
  186|         end_dt   = datetime.now(timezone.utc)
  187|         start_dt = end_dt - timedelta(days=self._lookback_days + _FETCH_BUFFER_DAYS)
  188|         try:
  189|             rows = self._fetcher.load(
  190|                 pair=instrument,
  191|                 timeframe="D1",
  192|                 start=start_dt.strftime("%Y-%m-%d"),
  193|                 end=end_dt.strftime("%Y-%m-%d"),
  194|             )
  195|         except Exception as exc:
  196|             emit_integrity_event(
  197|                 "CORRELATION_DATA_INSUFFICIENT", "WARNING", _SOURCE,
  198|                 {"instrument": instrument, "error": str(exc)},
  199|             )
  200|             return None
  201| 
  202|         if not rows or len(rows) < self._min_obs:
  203|             emit_integrity_event(
  204|                 "CORRELATION_DATA_INSUFFICIENT", "WARNING", _SOURCE,
  205|                 {"instrument": instrument,
  206|                  "rows_loaded": len(rows) if rows else 0,
  207|                  "min_required": self._min_obs},
  208|             )
  209|             return None
  210| 
  211|         newest_ts = rows[-1].ts
  212|         if newest_ts.tzinfo is None:
  213|             newest_ts = newest_ts.replace(tzinfo=timezone.utc)
  214|         if (end_dt - newest_ts) > timedelta(days=self._max_stale_days):
  215|             emit_integrity_event(
  216|                 "CORRELATION_STALE_DATA", "WARNING", _SOURCE,
  217|                 {"instrument": instrument,
  218|                  "newest_ts": newest_ts.isoformat(),
  219|                  "max_staleness_days": self._max_stale_days},
  220|             )
  221|             return None
  222| 
  223|         return np.array([r.close for r in rows[-self._lookback_days:]], dtype=np.float64)

### portfolio.correlation_engine:CorrelationEngine._pearson  (src/portfolio/correlation_engine.py:225-239)
  225|     def _pearson(self, a: np.ndarray, b: np.ndarray) -> Optional[float]:
  226|         """Return abs(Pearson r) in [0, 1].
  227| 
  228|         Magnitude only — direction is irrelevant for co-movement risk.
  229|         Highly anti-correlated pairs (r ≈ -1) co-move under shocks and must be
  230|         treated as correlated for dedup / risk-concentration purposes."""
  231|         if len(a) < self._min_obs or len(b) < self._min_obs:
  232|             return None
  233|         a = a - a.mean()
  234|         b = b - b.mean()
  235|         denom = float(np.std(a) * np.std(b))
  236|         if denom < 1e-10:
  237|             return None
  238|         r = float(np.dot(a, b) / (len(a) * denom))
  239|         return float(np.clip(abs(r), 0.0, 1.0))
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- portfolio.correlation_engine:CorrelationEngine._heuristic_correlation  src/portfolio/correlation_engine.py:269  `def _heuristic_correlation(self, s1: str, s2: str) -> float:`  - Group-based heuristic correlation. Used as fallback when rolling
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): CapitalPolicy.portfolio_at_capacity, ExposureTracker.positions, CorrelationEngine.max_correlation_with_existing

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


============================== PACKET A-0241 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0241 (tier A) - root execution.loop:ExecutionLoop.run
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CorrelationEngine._heuristic_correlation -> CapitalPolicy.compute_risk [i] -> OverrideHandler.wait_for_decision [i]
- Called from: execution.loop:ExecutionLoop._process_signal, portfolio.allocator:PortfolioAllocator.allocate, portfolio.correlation_engine:CorrelationEngine.correlation

CODE (only these functions are under review; STUBS are context only)
### portfolio.correlation_engine:CorrelationEngine._heuristic_correlation  (src/portfolio/correlation_engine.py:269-283)
  269|     def _heuristic_correlation(self, s1: str, s2: str) -> float:
  270|         """Group-based heuristic correlation. Used as fallback when rolling
  271|         data is missing, stale, or compute fails. DO NOT REMOVE."""
  272|         if len(s1) >= 3 and len(s2) >= 3 and s1[:3] == s2[:3]:
  273|             return _HIGH_CORR
  274|         if s1 in _CRYPTO_SYMBOLS and s2 in _CRYPTO_SYMBOLS:
  275|             return _HIGH_CORR
  276|         if s1 in _FX_MAJORS and s2 in _FX_MAJORS:
  277|             return _HIGH_CORR
  278|         if s1 in _USD_SHORTS and s2 in _USD_SHORTS:
  279|             return _HIGH_CORR
  280|         if (s1 in _FX_MAJORS and s2 in _USD_SHORTS) or \
  281|            (s1 in _USD_SHORTS and s2 in _FX_MAJORS):
  282|             return _MED_CORR
  283|         return _LOW_CORR

### portfolio.capital_policy:CapitalPolicy.compute_risk  (src/portfolio/capital_policy.py:60-107)
   60|     def compute_risk(
   61|         self,
   62|         signal: dict,
   63|         current_exposure: float,
   64|         max_correlation: float,
   65|     ) -> float:
   66|         """
   67|         Compute risk fraction for this trade.
   68| 
   69|         Args:
   70|             signal: dict with at least 'confidence' key (float 0–1)
   71|             current_exposure: current total portfolio risk (fraction)
   72|             max_correlation: highest correlation with existing positions (0–1)
   73| 
   74|         Returns:
   75|             float: risk fraction (e.g. 0.005 = 0.5%)
   76|         """
   77|         risk = self.base_risk
   78| 
   79|         # Reduce risk if portfolio is already heavily exposed
   80|         if current_exposure > self.high_exposure_threshold:
   81|             risk *= self.high_exposure_factor
   82|             log.debug(
   83|                 "CapitalPolicy: high exposure=%.4f → risk ×%.1f",
   84|                 current_exposure, self.high_exposure_factor,
   85|             )
   86| 
   87|         # Reduce risk if new trade is correlated with open positions
   88|         if max_correlation > self.high_correlation_threshold:
   89|             risk *= self.high_correlation_factor
   90|             log.debug(
   91|                 "CapitalPolicy: high correlation=%.2f → risk ×%.1f",
   92|                 max_correlation, self.high_correlation_factor,
   93|             )
   94| 
   95|         # Boost risk on strong signal
   96|         confidence = float(signal.get("confidence", 0.0))
   97|         if confidence > self.confidence_boost_threshold:
   98|             risk *= self.confidence_boost_factor
   99|             log.debug(
  100|                 "CapitalPolicy: high confidence=%.2f → risk ×%.1f",
  101|                 confidence, self.confidence_boost_factor,
  102|             )
  103| 
  104|         # Hard cap at max_per_trade
  105|         final_risk = min(risk, self.max_per_trade)
  106|         log.debug("CapitalPolicy: computed risk=%.5f", final_risk)
  107|         return final_risk

### execution.override_handler:OverrideHandler.wait_for_decision  (src/execution/override_handler.py:49-90)
   49|     def wait_for_decision(self, signal: dict) -> dict:
   50|         """
   51|         Present signal and wait for human decision.
   52| 
   53|         Returns:
   54|             {"action": "EXECUTE"|"SKIP"|"REDUCE"|"TIMEOUT_SKIP", "factor": float}
   55|         """
   56|         if self.AUTO_EXECUTE:
   57|             log.warning("OverrideHandler: AUTO_EXECUTE=True — bypassing human gate")
   58|             return {"action": "EXECUTE", "factor": 1.0}
   59| 
   60|         # EPIC-84 trade-time rule: a signal missing its identity key is skipped, not
   61|         # prompted on with a placeholder — never risk a human approving a "?" trade.
   62|         absent = missing_keys(signal, ("symbol",))
   63|         if absent:
   64|             log.warning("OverrideHandler: %s", missing_reason("signal", absent))
   65|             return {"action": "TIMEOUT_SKIP", "factor": 1.0}
   66|         symbol = signal["symbol"]
   67|         log.info(
   68|             "OverrideHandler: awaiting decision for %s (timeout=%ds)",
   69|             symbol, self.timeout,
   70|         )
   71| 
   72|         deadline = time.time() + self.timeout
   73| 
   74|         while time.time() < deadline:
   75|             try:
   76|                 user_input = self._input_fn(
   77|                     f"[{symbol}] Decision (y=execute / n=skip / r=reduce, {int(deadline - time.time())}s left): "
   78|                 ).strip().lower()
   79|             except (EOFError, KeyboardInterrupt):
   80|                 log.info("OverrideHandler: input interrupted — SKIP")
   81|                 return {"action": "TIMEOUT_SKIP", "factor": 1.0}
   82| 
   83|             if user_input in _ACTIONS:
   84|                 action = _ACTIONS[user_input]
   85|                 factor = self.reduce_factor if action == "REDUCE" else 1.0
   86|                 log.info("OverrideHandler: %s decision=%s", symbol, action)
   87|                 return {"action": action, "factor": factor}
   88| 
   89|         log.info("OverrideHandler: timeout — SKIP %s", symbol)
   90|         return {"action": "TIMEOUT_SKIP", "factor": 1.0}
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


============================== PACKET A-0303 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0303 (tier A) - root strategies.base_strategy:_load_capital_cfg
- Intended behaviour (spec):
  [strategies] (authority: CLAUDE.md F-115, F-116)
  - Stop/target distances are PRICE distances: use BaseStrategy._atr_price (= atr*close), never the raw close-relative `atr`.
  - Lot sizes are capped (floor, not nearest rounding) and instrument-spec aware.
  - Strategies must read the columns/vocabulary their producers actually emit (a consumer reading a different vocabulary or scale than its producer is the F-116 defect class).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_capital_cfg -> _require [i] -> BaseStrategy.__init__ [i] -> BaseStrategy._resolve_pip_value -> BaseStrategy.compute [i] -> BaseStrategy.strategy_id [i] -> BaseStrategy._calc_roi [i]
- Called from: strategies.s01_crt_wrapper:S01CRTWrapper.compute, strategies.s02_mean_reversion:S02MeanReversion.compute, strategies.s03_breakout:S03Breakout.compute, strategies.s04_stat_arb:S04StatArb.compute, strategies.s05_grid:S05Grid.compute

CODE (only these functions are under review; STUBS are context only)
### strategies.base_strategy:_load_capital_cfg  (src/strategies/base_strategy.py:46-53)
   46| def _load_capital_cfg() -> dict:
   47|     cfg = get_prod_section("capital_management")
   48|     if not cfg:
   49|         raise RuntimeError(
   50|             "capital_management section missing from production config. "
   51|             "Add it to configs/production/v1_multi_2026_03.json."
   52|         )
   53|     return cfg

### strategies.base_strategy:_require  (src/strategies/base_strategy.py:59-64)
   59| def _require(cfg: dict, key: str) -> object:
   60|     if key not in cfg:
   61|         raise KeyError(
   62|             f"Required key '{key}' missing from capital_management config section."
   63|         )
   64|     return cfg[key]

### strategies.base_strategy:BaseStrategy.__init__  (src/strategies/base_strategy.py:92-109)
   92|     def __init__(
   93|         self,
   94|         pair: str,
   95|         timeframe: str,
   96|         config: Optional[dict] = None,
   97|         capital_inr: float = _TOTAL_CAPITAL_INR,
   98|     ) -> None:
   99|         self.pair        = pair.upper().replace("/", "")  # normalise EUR/USD → EURUSD
  100|         self.timeframe   = timeframe.upper()
  101|         self.capital_inr = capital_inr
  102|         self._cfg        = config or _CAPITAL_CFG
  103|         self._pip_value  = self._resolve_pip_value(self.pair)
  104|         # F-115: a declared broker spec sizes through core.position_sizing (the one
  105|         # INR->lots bridge Ultron and CapitalCurve already use); None keeps legacy FX pip math.
  106|         self._spec = (
  107|             instrument_spec(_INSTRUMENT_SPECS, self.pair, consumer="BaseStrategy")
  108|             if has_instrument_spec(_INSTRUMENT_SPECS, self.pair) else None
  109|         )

### strategies.base_strategy:BaseStrategy._resolve_pip_value  (src/strategies/base_strategy.py:201-209)
  201|     def _resolve_pip_value(self, pair: str) -> float:
  202|         """USD pip value per standard lot for the given pair."""
  203|         value = _PIP_VALUE_PER_LOT.get(pair)
  204|         if value is None:
  205|             return float(_strict_require(
  206|                 _CAPITAL_CFG, "unknown_pair_pip_value",
  207|                 section_name="capital_management", consumer="BaseStrategy",
  208|             ))
  209|         return float(value)

### strategies.base_strategy:BaseStrategy.compute  (src/strategies/base_strategy.py:114-126)
  114|     def compute(self, features: dict, candle: dict) -> StrategyResult:
  115|         """
  116|         Evaluate the current candle + feature vector and return a StrategyResult.
  117| 
  118|         Parameters
  119|         ----------
  120|         features  35-dim canonical feature dict from FeaturePipeline.
  121|         candle    Raw OHLCV dict: {open, high, low, close, volume, timestamp}.
  122| 
  123|         Returns
  124|         -------
  125|         StrategyResult — always (use self._no_trade() when conditions not met).
  126|         """

### strategies.base_strategy:BaseStrategy._calc_roi  (src/strategies/base_strategy.py:179-188)
  179|     def _calc_roi(self, entry: float, tp: float, fill_fraction: float = 1.0) -> float:
  180|         """
  181|         Expected ROI as a percentage of capital deployed.
  182| 
  183|         fill_fraction: 0.4 = conservative (40% of TP distance), 1.0 = full TP.
  184|         """
  185|         if entry <= 0.0:
  186|             return 0.0
  187|         move = abs(tp - entry) * fill_fraction
  188|         return round((move / entry) * 100.0, 2)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- core.position_sizing:instrument_spec  src/core/position_sizing.py:143  `def instrument_spec(`  - STRICT: the declared broker spec for ``instrument``.
- core.position_sizing:has_instrument_spec  src/core/position_sizing.py:175  `def has_instrument_spec(instrument_specs: Mapping | None, instrument: str) -> bool:`  - True when a COMPLETE spec is declared for ``instrument``.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): BaseStrategy.strategy_id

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

