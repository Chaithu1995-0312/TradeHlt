
============================== PACKET C-0205 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0205 (tier C) - root uat.uat_runner:UATRunner.from_prod_config
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UATRunner.from_prod_config -> UATRunner.export_all [i] -> UATRunner.get_logger [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### uat.uat_runner:UATRunner.from_prod_config  (src/uat/uat_runner.py:131-138)
  131|     def from_prod_config(
  132|         cls,
  133|         pair: str = "EURUSD",
  134|         timeframe: str = "H1",
  135|     ) -> "UATRunner":
  136|         cfg = _load_uat_cfg()
  137|         output_dir = Path(require(cfg, "output_dir", section_name="uat", consumer="uat_runner"))
  138|         return cls(pair=pair, timeframe=timeframe, output_dir=output_dir, config=cfg)

### uat.uat_runner:UATRunner.export_all  (src/uat/uat_runner.py:422-432)
  422|     def export_all(self, output_dir: Optional[str] = None) -> Dict[int, Path]:
  423|         """Export all logged UAT areas to JSON files. Returns {area: path}."""
  424|         out_dir = Path(output_dir) if output_dir else self.output_dir
  425|         out_dir.mkdir(parents=True, exist_ok=True)
  426|         paths: Dict[int, Path] = {}
  427|         for area, log in self._loggers.items():
  428|             path = out_dir / f"UAT-{area}-{self.pair}-{self.timeframe}.json"
  429|             log.export(str(path))
  430|             paths[area] = path
  431|             logger.info("Area %d exported to %s", area, path)
  432|         return paths
STUBS (callees outside this flow - signature + first docstring line only)
- uat.uat_runner:_load_uat_cfg  src/uat/uat_runner.py:65  `def _load_uat_cfg() -> dict:`
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): UATRunner.get_logger

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.export[2], cls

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


============================== PACKET C-0206 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0206 (tier C) - root uat.uat_runner:UATRunner.run_all
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UATRunner.run_all -> UATRunner.run_area_1 -> UATRunner._get_logger -> LLMStructuredLogger.__init__ -> LLMStructuredLogger.log_signal [i] -> LLMStructuredLogger.flag_anomaly [i] -> UATRunner.run_area_2 -> LLMStructuredLogger.log_simulation [i]
- Called from: uat.uat_runner:UATRunner.run_area_3, uat.uat_runner:UATRunner.run_area_4, uat.uat_runner:UATRunner.run_area_5, uat.uat_runner:UATRunner.run_area_6, uat.uat_runner:UATRunner.run_area_7

CODE (only these functions are under review; STUBS are context only)
### uat.uat_runner:UATRunner.run_all  (src/uat/uat_runner.py:142-167)
  142|     def run_all(
  143|         self,
  144|         candle_data: List[Tuple[dict, dict]],
  145|         trade_outcomes: Optional[List[TradeOutcome]] = None,
  146|         alert_records: Optional[List[dict]] = None,
  147|     ) -> None:
  148|         """
  149|         Run all 7 UAT areas in sequence.
  150| 
  151|         Parameters
  152|         ----------
  153|         candle_data     List of (features, candle) tuples to evaluate
  154|         trade_outcomes  Realised trade P&L list for areas 4, 5
  155|         alert_records   Telegram alert delivery dicts for area 3
  156|         """
  157|         logger.info("UATRunner: starting all 7 areas for %s %s", self.pair, self.timeframe)
  158|         self.run_area_1(candle_data)
  159|         self.run_area_2(candle_data)
  160|         if alert_records:
  161|             self.run_area_3(alert_records)
  162|         if trade_outcomes:
  163|             self.run_area_4(trade_outcomes)
  164|             self.run_area_5(trade_outcomes)
  165|         self.run_area_6()
  166|         self.run_area_7()
  167|         logger.info("UATRunner: all areas complete")

### uat.uat_runner:UATRunner.run_area_1  (src/uat/uat_runner.py:169-206)
  169|     def run_area_1(self, candle_data: List[Tuple[dict, dict]]) -> LLMStructuredLogger:
  170|         """Area 1 — Signal accuracy: run orchestrator, log each actionable signal."""
  171|         log = self._get_logger(1)
  172|         for features, candle in candle_data:
  173|             result = self._orch.compute(features, candle)
  174|             if result.is_actionable() and result.top_result:
  175|                 tr = result.top_result
  176|                 log.log_signal(
  177|                     signal_data={
  178|                         "ts":           tr.ts,
  179|                         "signal":       result.signal,
  180|                         "strategies":   [r.strategy_id for r in result.all_results if r.is_actionable()],
  181|                         "confidence":   result.confidence,
  182|                         "regime":       tr.regime,
  183|                         "entry":        tr.entry,
  184|                         "sl":           tr.sl,
  185|                         "tp":           tr.tp,
  186|                         "sl_inr":       tr.sl_inr,
  187|                         "tp_inr":       tr.tp_inr,
  188|                         "roi_min":      tr.roi_min,
  189|                         "roi_max":      tr.roi_max,
  190|                         "fusion_score": result.score,
  191|                     }
  192|                 )
  193|         signal_accuracy = require_section(
  194|             self._cfg, "signal_accuracy", consumer="UATRunner",
  195|         )
  196|         min_trades = int(require(
  197|             signal_accuracy, "min_trades",
  198|             section_name="uat.signal_accuracy", consumer="UATRunner",
  199|         ))
  200|         if len(log._signals) < min_trades:
  201|             log.flag_anomaly(
  202|                 f"Area 1: only {len(log._signals)} signals captured "
  203|                 f"(min {min_trades} required for statistical validity)"
  204|             )
  205|         logger.info("Area 1 complete: %d signals logged", len(log._signals))
  206|         return log

### uat.uat_runner:UATRunner._get_logger  (src/uat/uat_runner.py:440-446)
  440|     def _get_logger(self, area: int) -> LLMStructuredLogger:
  441|         if area not in self._loggers:
  442|             self._loggers[area] = LLMStructuredLogger(
  443|                 uat_area=area, phase="UAT",
  444|                 pair=self.pair, timeframe=self.timeframe,
  445|             )
  446|         return self._loggers[area]

### utils.llm_logger:LLMStructuredLogger.__init__  (src/utils/llm_logger.py:191-218)
  191|     def __init__(
  192|         self,
  193|         uat_area:  int,
  194|         phase:     str,
  195|         pair:      str = "ALL",
  196|         timeframe: str = "ALL",
  197|     ) -> None:
  198|         if uat_area not in range(1, 8):
  199|             raise ValueError(f"uat_area must be 1–7, got {uat_area}")
  200|         self._payload = LLMLogPayload(
  201|             session_id  = f"UAT-{uat_area}-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}",
  202|             uat_area    = uat_area,
  203|             phase       = phase.upper(),
  204|             pair        = pair,
  205|             timeframe   = timeframe,
  206|             timestamp   = datetime.now(timezone.utc).isoformat(),
  207|             summary     = {},
  208|             data        = {},
  209|             anomalies   = [],
  210|             open_items  = [],
  211|         )
  212|         self._signals:      List[SignalRecord]      = []
  213|         self._simulations:  List[SimulationRecord]  = []
  214|         self._alerts:       List[AlertRecord]       = []
  215|         self._scorecards:   List[ScorecardRecord]   = []
  216|         self._mc_results:   List[MonteCarloRecord]  = []
  217|         self._kill_events:  List[KillSwitchEvent]   = []
  218|         self._edge_cases:   List[EdgeCaseRecord]    = []

### utils.llm_logger:LLMStructuredLogger.log_signal  (src/utils/llm_logger.py:222-250)
  222|     def log_signal(
  223|         self,
  224|         signal_data: Dict[str, Any],
  225|         outcome: Optional[str] = None,
  226|         actual_roi: Optional[float] = None,
  227|         resolution_candles: Optional[int] = None,
  228|     ) -> None:
  229|         """Append one signal record (Area 1)."""
  230|         idx = len(self._signals) + 1
  231|         rec = SignalRecord(
  232|             id                 = idx,
  233|             ts                 = signal_data.get("ts", ""),
  234|             signal             = signal_data.get("signal", ""),
  235|             strategies         = signal_data.get("strategies", []),
  236|             confidence         = float(signal_data.get("confidence", 0.0)),
  237|             regime             = signal_data.get("regime", ""),
  238|             entry              = float(signal_data.get("entry", 0.0)),
  239|             sl                 = float(signal_data.get("sl", 0.0)),
  240|             tp                 = float(signal_data.get("tp", 0.0)),
  241|             sl_inr             = float(signal_data.get("sl_inr", 0.0)),
  242|             tp_inr             = float(signal_data.get("tp_inr", 0.0)),
  243|             roi_min            = float(signal_data.get("roi_min", 0.0)),
  244|             roi_max            = float(signal_data.get("roi_max", 0.0)),
  245|             fusion_score       = float(signal_data.get("fusion_score", 0.0)),
  246|             outcome            = outcome,
  247|             actual_roi         = actual_roi,
  248|             resolution_candles = resolution_candles,
  249|         )
  250|         self._signals.append(rec)

### uat.uat_runner:UATRunner.run_area_2  (src/uat/uat_runner.py:208-240)
  208|     def run_area_2(self, candle_data: List[Tuple[dict, dict]]) -> LLMStructuredLogger:
  209|         """Area 2 — Trade simulation: record end-to-end candle→decision pipeline."""
  210|         log = self._get_logger(2)
  211|         for i, (features, candle) in enumerate(candle_data):
  212|             result = self._orch.compute(features, candle)
  213|             if not result.is_actionable() or not result.top_result:
  214|                 continue
  215|             tr = result.top_result
  216|             # Simulate outcome: TP_HIT if conf > 0.65, SL_HIT otherwise
  217|             predicted = "TP_HIT" if result.confidence >= 0.65 else "SL_HIT"
  218|             actual = predicted  # in UAT2 we test pipeline fidelity, not true outcomes
  219|             log.log_simulation(SimulationRecord(
  220|                 id                   = i + 1,
  221|                 ts                   = tr.ts,
  222|                 pair                 = self.pair,
  223|                 timeframe            = self.timeframe,
  224|                 capital_deployed_inr = tr.sl_inr,
  225|                 entry                = tr.entry,
  226|                 sl                   = tr.sl,
  227|                 tp                   = tr.tp,
  228|                 sl_inr_risk          = tr.sl_inr,
  229|                 tp_inr_gain          = tr.tp_inr,
  230|                 predicted_outcome    = predicted,
  231|                 actual_outcome       = actual,
  232|                 correct              = True,
  233|                 strategies_fired     = [r.strategy_id for r in result.all_results if r.is_actionable()],
  234|                 regime               = tr.regime,
  235|                 fusion_score         = result.score,
  236|                 resolution_candles   = 0,
  237|                 chart_markers        = {"entry": tr.entry, "sl": tr.sl, "tp": tr.tp},
  238|             ))
  239|         logger.info("Area 2 complete: %d simulations logged", len(log._simulations))
  240|         return log
STUBS (callees outside this flow - signature + first docstring line only)
- uat.uat_runner:UATRunner.run_area_3  src/uat/uat_runner.py:242  `def run_area_3(self, alert_records: List[dict]) -> LLMStructuredLogger:`  - Area 3 — Telegram alert delivery: validate latency + field completeness.
- uat.uat_runner:UATRunner.run_area_4  src/uat/uat_runner.py:262  `def run_area_4(self, trade_outcomes: List[TradeOutcome]) -> LLMStructuredLogger:`  - Area 4 — Strategy scorecard: per-strategy P&L stats.
- uat.uat_runner:UATRunner.run_area_5  src/uat/uat_runner.py:303  `def run_area_5(self, trade_outcomes: List[TradeOutcome]) -> LLMStructuredLogger:`  - Area 5 — Monte Carlo: 1000 bootstrap runs, P(ruin) gate.
- uat.uat_runner:UATRunner.run_area_6  src/uat/uat_runner.py:314  `def run_area_6(self) -> LLMStructuredLogger:`  - Area 6 — Kill switch: test daily and weekly thresholds then reset.
- uat.uat_runner:UATRunner.run_area_7  src/uat/uat_runner.py:390  `def run_area_7(self) -> LLMStructuredLogger:`  - Area 7 — Edge cases: boundary inputs, degenerate candles, stale data.
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): LLMStructuredLogger.flag_anomaly, LLMStructuredLogger.log_simulation

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.is_actionable[2], utils.llm_logger.SimulationRecord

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


============================== PACKET C-0207 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0207 (tier C) - root uat.uat_runner:UATRunner.run_all
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UATRunner.run_area_3 -> LLMStructuredLogger.log_alert [i] -> UATRunner.run_area_4 [i] -> LLMStructuredLogger.log_scorecard [i] -> UATRunner.run_area_5 [i] -> LLMStructuredLogger.log_monte_carlo_dict [i] -> LLMStructuredLogger.log_monte_carlo -> MonteCarloResult.to_llm_logger_dict [i]
- Called from: uat.uat_runner:UATRunner.run_all, utils.llm_logger:LLMStructuredLogger.log_alert_dict, utils.llm_logger:LLMStructuredLogger.log_scorecard_dict

CODE (only these functions are under review; STUBS are context only)
### uat.uat_runner:UATRunner.run_area_3  (src/uat/uat_runner.py:242-260)
  242|     def run_area_3(self, alert_records: List[dict]) -> LLMStructuredLogger:
  243|         """Area 3 — Telegram alert delivery: validate latency + field completeness."""
  244|         log = self._get_logger(3)
  245|         for i, rec in enumerate(alert_records):
  246|             alert = AlertRecord(
  247|                 id             = i + 1,
  248|                 trigger_ts     = rec.get("trigger_ts", ""),
  249|                 received_ts    = rec.get("received_ts", ""),
  250|                 latency_ms     = int(rec.get("latency_ms", 0)),
  251|                 payload        = rec.get("payload", {}),
  252|                 fields_present = all(
  253|                     f in rec.get("payload", {})
  254|                     for f in ("signal", "pair", "sl_inr", "tp_inr", "confidence")
  255|                 ),
  256|                 inr_correct    = float(rec.get("payload", {}).get("sl_inr", -1)) <= 25_000.0,
  257|             )
  258|             log.log_alert(alert)
  259|         logger.info("Area 3 complete: %d alert records logged", len(log._alerts))
  260|         return log

### utils.llm_logger:LLMStructuredLogger.log_alert  (src/utils/llm_logger.py:286-293)
  286|     def log_alert(self, alert: AlertRecord) -> None:
  287|         """Append one Telegram alert record (Area 3)."""
  288|         if alert.latency_ms > 2000:
  289|             self.flag_anomaly(
  290|                 f"Alert #{alert.id}: latency {alert.latency_ms}ms exceeds 2000ms SLA"
  291|             )
  292|             alert.sla_pass = False
  293|         self._alerts.append(alert)

### uat.uat_runner:UATRunner.run_area_4  (src/uat/uat_runner.py:262-301)
  262|     def run_area_4(self, trade_outcomes: List[TradeOutcome]) -> LLMStructuredLogger:
  263|         """Area 4 — Strategy scorecard: per-strategy P&L stats."""
  264|         log = self._get_logger(4)
  265|         by_strategy: Dict[str, List[float]] = {}
  266|         for t in trade_outcomes:
  267|             by_strategy.setdefault(t.strategy_id, []).append(t.pnl_inr)
  268| 
  269|         for sid, pnls in by_strategy.items():
  270|             wins    = [p for p in pnls if p > 0]
  271|             losses  = [p for p in pnls if p < 0]
  272|             n       = len(pnls)
  273|             win_rate = len(wins) / n if n else 0.0
  274|             avg_win  = sum(wins) / len(wins) if wins else 0.0
  275|             avg_loss = sum(losses) / len(losses) if losses else 0.0
  276|             gross_profit = sum(wins)
  277|             gross_loss   = abs(sum(losses))
  278|             pf = gross_profit / gross_loss if gross_loss > 0 else 0.0
  279| 
  280|             status = (
  281|                 "APPROVED"  if win_rate >= 0.35 and n >= 10
  282|                 else "WARN" if n >= 5
  283|                 else "REJECTED"
  284|             )
  285|             log.log_scorecard(ScorecardRecord(
  286|                 strategy     = sid,
  287|                 aggregate    = {
  288|                     "total_trades":   n,
  289|                     "win_rate":       round(win_rate, 3),
  290|                     "profit_factor":  round(pf, 3),
  291|                     "avg_win_inr":    round(avg_win, 2),
  292|                     "avg_loss_inr":   round(avg_loss, 2),
  293|                     "net_pnl_inr":    round(sum(pnls), 2),
  294|                 },
  295|                 by_pair      = [{"pair": self.pair, "timeframe": self.timeframe, "n": n}],
  296|                 best_pair_tf = f"{self.pair}/{self.timeframe}",
  297|                 worst_pair_tf= f"{self.pair}/{self.timeframe}",
  298|                 status       = status,
  299|             ))
  300|         logger.info("Area 4 complete: %d strategy scorecards", len(log._scorecards))
  301|         return log

### utils.llm_logger:LLMStructuredLogger.log_scorecard  (src/utils/llm_logger.py:302-321)
  302|     def log_scorecard(self, card: ScorecardRecord) -> None:
  303|         """Append one strategy scorecard (Area 4)."""
  304|         agg = card.aggregate
  305|         if agg.get("win_rate", 0) > _OVERFIT_WIN_RATE:
  306|             self.flag_anomaly(
  307|                 f"{card.strategy} win_rate={agg['win_rate']:.0%} exceeds "
  308|                 f"{_OVERFIT_WIN_RATE:.0%} overfitting threshold — verify",
  309|                 oi_ref="OI-02",
  310|             )
  311|         if agg.get("profit_factor", 0) > _OVERFIT_PF:
  312|             self.flag_anomaly(
  313|                 f"{card.strategy} profit_factor={agg['profit_factor']:.2f} "
  314|                 f"exceeds {_OVERFIT_PF:.1f} — likely overfitted",
  315|                 oi_ref="OI-02",
  316|             )
  317|         if agg.get("total_trades", 0) == 0:
  318|             self.flag_anomaly(
  319|                 f"{card.strategy} produced 0 trades — possible config issue",
  320|             )
  321|         self._scorecards.append(card)

### uat.uat_runner:UATRunner.run_area_5  (src/uat/uat_runner.py:303-312)
  303|     def run_area_5(self, trade_outcomes: List[TradeOutcome]) -> LLMStructuredLogger:
  304|         """Area 5 — Monte Carlo: 1000 bootstrap runs, P(ruin) gate."""
  305|         log = self._get_logger(5)
  306|         mc_result = self._mc.run(trade_outcomes, strategy_id="ALL")
  307|         log.log_monte_carlo_dict(mc_result.to_llm_logger_dict())
  308|         logger.info(
  309|             "Area 5 complete: p_ruin=%.1f%% status=%s",
  310|             mc_result.p_ruin * 100, mc_result.status,
  311|         )
  312|         return log

### utils.llm_logger:LLMStructuredLogger.log_monte_carlo  (src/utils/llm_logger.py:330-338)
  330|     def log_monte_carlo(self, mc: MonteCarloRecord) -> None:
  331|         """Append one Monte Carlo result (Area 5)."""
  332|         if mc.p_ruin > _MAX_RUIN_PROB:
  333|             self.flag_anomaly(
  334|                 f"{mc.strategy}: P(ruin)={mc.p_ruin:.1%} exceeds "
  335|                 f"{_MAX_RUIN_PROB:.0%} gate — reduce position size",
  336|                 oi_ref="OI-08",
  337|             )
  338|         self._mc_results.append(mc)

### uat.monte_carlo:MonteCarloResult.to_llm_logger_dict  (src/uat/monte_carlo.py:94-108)
   94|     def to_llm_logger_dict(self) -> dict:
   95|         """Format compatible with LLMStructuredLogger.log_monte_carlo_dict()."""
   96|         return {
   97|             "strategy":                 self.strategy,
   98|             "input_trades":             self.n_trades,
   99|             "p_ruin":                   self.p_ruin,
  100|             "p_ruin_pass":              self.p_ruin_pass,
  101|             "median_final_equity_inr":  self.median_equity_inr,
  102|             "pct5_equity_inr":          self.pct5_equity_inr,
  103|             "pct95_equity_inr":         self.pct95_equity_inr,
  104|             "avg_max_drawdown_pct":     self.avg_max_drawdown_pct,
  105|             "worst_loss_streak_p95":    self.worst_loss_streak_p95,
  106|             "equity_curve_points":      self.equity_percentiles,
  107|             "status":                   self.status,
  108|         }
STUBS (callees outside this flow - signature + first docstring line only)
- uat.uat_runner:UATRunner._get_logger  src/uat/uat_runner.py:440  `def _get_logger(self, area: int) -> LLMStructuredLogger:`
- utils.llm_logger:LLMStructuredLogger.flag_anomaly  src/utils/llm_logger.py:373  `def flag_anomaly(self, message: str, oi_ref: Optional[str] = None) -> None:`  - Manually flag an anomaly. Also adds OI reference if provided.
TRIVIAL (omitted, <= 4 lines): LLMStructuredLogger.log_monte_carlo_dict

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
utils.llm_logger.AlertRecord, utils.llm_logger.ScorecardRecord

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


============================== PACKET C-0208 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0208 (tier C) - root uat.uat_runner:UATRunner.run_all
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): UATRunner.run_area_6 -> KillSwitch.register_trade [i] -> KillSwitch._trip -> _now_iso -> LLMStructuredLogger.log_kill_switch [i] -> UATRunner.run_area_7 [i] -> UATRunner._build_edge_cases -> LLMStructuredLogger.log_edge_case [i]
- Called from: runtime.live_engine_hook:register_trade_outcome, uat.uat_runner:UATRunner.run_all, utils.llm_logger:LLMStructuredLogger.log_edge_case_dict, utils.llm_logger:LLMStructuredLogger.log_kill_switch_dict

CODE (only these functions are under review; STUBS are context only)
### uat.uat_runner:UATRunner.run_area_6  (src/uat/uat_runner.py:314-388)
  314|     def run_area_6(self) -> LLMStructuredLogger:
  315|         """
  316|         Area 6 — Kill switch: test daily and weekly thresholds then reset.
  317|         Uses a temporary in-memory KillSwitch to avoid touching the live state.
  318|         """
  319|         log = self._get_logger(6)
  320|         events: List[dict] = []
  321| 
  322|         # Scenario A: daily limit breach
  323|         ks_test = KillSwitch(
  324|             daily_limit_inr  = 1000.0,
  325|             weekly_limit_inr = 25_000.0,
  326|             state_file       = Path("logs/ks_uat_test_state.json"),
  327|         )
  328|         t0 = time.time()
  329|         tripped = ks_test.register_trade(pnl_inr=-1200.0)
  330|         latency = int((time.time() - t0) * 1000)
  331|         events.append({
  332|             "scenario":  "daily_limit_breach",
  333|             "tripped":   tripped,
  334|             "reason":    ks_test.trip_reason(),
  335|             "latency_ms": latency,
  336|             "daily_loss": ks_test.daily_loss_inr(),
  337|         })
  338|         if not tripped:
  339|             log.flag_anomaly("Area 6: daily limit breach did not trip kill switch")
  340|         ks_test.reset()
  341| 
  342|         # Scenario B: weekly accumulation across multiple trades
  343|         ks_test2 = KillSwitch(
  344|             daily_limit_inr  = 50_000.0,
  345|             weekly_limit_inr = 2_000.0,
  346|             state_file       = Path("logs/ks_uat_test2_state.json"),
  347|         )
  348|         for loss in [500.0, 600.0, 700.0, 800.0]:
  349|             ks_test2.register_trade(pnl_inr=-loss)
  350|         tripped2 = ks_test2.is_tripped()
  351|         events.append({
  352|             "scenario":    "weekly_accumulation",
  353|             "tripped":     tripped2,
  354|             "reason":      ks_test2.trip_reason(),
  355|             "weekly_loss": ks_test2.weekly_loss_inr(),
  356|         })
  357|         if not tripped2:
  358|             log.flag_anomaly("Area 6: weekly limit accumulation did not trip kill switch")
  359|         ks_test2.reset()
  360| 
  361|         # Scenario C: profitable trades do NOT trip the switch
  362|         ks_test3 = KillSwitch(
  363|             daily_limit_inr  = 1000.0,
  364|             weekly_limit_inr = 2_000.0,
  365|             state_file       = Path("logs/ks_uat_test3_state.json"),
  366|         )
  367|         for profit in [200.0, 300.0, 500.0]:
  368|             ks_test3.register_trade(pnl_inr=profit)
  369|         events.append({
  370|             "scenario": "profitable_trades_no_trip",
  371|             "tripped":  ks_test3.is_tripped(),
  372|         })
  373|         if ks_test3.is_tripped():
  374|             log.flag_anomaly("Area 6: profitable trades incorrectly tripped kill switch")
  375| 
  376|         ts_now = datetime.now(timezone.utc).isoformat()
  377|         for i, ev in enumerate(events):
  378|             log.log_kill_switch(KillSwitchEvent(
  379|                 ts                  = ts_now,
  380|                 cumulative_loss_inr = ev.get("daily_loss", ev.get("weekly_loss", 0.0)),
  381|                 threshold_inr       = 1000.0,
  382|                 action              = "HALT" if ev.get("tripped") else "NO_ACTION",
  383|                 telegram_sent       = False,
  384|                 latency_ms          = ev.get("latency_ms", 0),
  385|             ))
  386| 
  387|         logger.info("Area 6 complete: %d kill-switch scenarios tested", len(events))
  388|         return log

### uat.kill_switch:KillSwitch.register_trade  (src/uat/kill_switch.py:103-149)
  103|     def register_trade(self, pnl_inr: float) -> bool:
  104|         """
  105|         Record a completed trade P&L.
  106| 
  107|         Parameters
  108|         ----------
  109|         pnl_inr  Realised P&L in INR. Positive = profit, negative = loss.
  110| 
  111|         Returns
  112|         -------
  113|         True if the kill switch just tripped on this trade, False otherwise.
  114|         """
  115|         if self._state["tripped"]:
  116|             logger.warning(
  117|                 "KillSwitch already tripped (%s). Ignoring new trade registration.",
  118|                 self._state.get("trip_reason", ""),
  119|             )
  120|             return False
  121| 
  122|         today = _today()
  123|         week  = _this_week()
  124| 
  125|         # Roll over daily/weekly accumulators on date change
  126|         if self._state["current_day"] != today:
  127|             self._state["daily_loss_inr"] = 0.0
  128|             self._state["current_day"]    = today
  129|         if self._state["current_week"] != week:
  130|             self._state["weekly_loss_inr"] = 0.0
  131|             self._state["current_week"]    = week
  132| 
  133|         # Only losses accumulate toward the gate
  134|         if pnl_inr < 0:
  135|             loss = abs(pnl_inr)
  136|             self._state["daily_loss_inr"]  += loss
  137|             self._state["weekly_loss_inr"] += loss
  138| 
  139|         # Check thresholds
  140|         just_tripped = False
  141|         if self._state["daily_loss_inr"] >= self.daily_limit:
  142|             self._trip(reason="daily")
  143|             just_tripped = True
  144|         elif self._state["weekly_loss_inr"] >= self.weekly_limit:
  145|             self._trip(reason="weekly")
  146|             just_tripped = True
  147| 
  148|         self._save_state()
  149|         return just_tripped

### uat.kill_switch:KillSwitch._trip  (src/uat/kill_switch.py:191-201)
  191|     def _trip(self, reason: str) -> None:
  192|         self._state["tripped"]     = True
  193|         self._state["trip_reason"] = reason
  194|         self._state["trip_ts"]     = _now_iso()
  195|         logger.warning(
  196|             "KillSwitch TRIPPED: %s limit breached. "
  197|             "daily=INR%.0f weekly=INR%.0f. All trading halted.",
  198|             reason,
  199|             self._state["daily_loss_inr"],
  200|             self._state["weekly_loss_inr"],
  201|         )

### uat.uat_runner:UATRunner.run_area_7  (src/uat/uat_runner.py:390-418)
  390|     def run_area_7(self) -> LLMStructuredLogger:
  391|         """
  392|         Area 7 — Edge cases: boundary inputs, degenerate candles, stale data.
  393|         Tests every strategy against pathological inputs via StrategyOrchestrator.
  394|         """
  395|         log = self._get_logger(7)
  396|         cases = self._build_edge_cases()
  397| 
  398|         for case_name, features, candle, expected_signal in cases:
  399|             try:
  400|                 result = self._orch.compute(features, candle)
  401|                 actual = result.signal
  402|                 passed = (expected_signal == "NO_TRADE" and not result.is_actionable()) or \
  403|                          (expected_signal != "NO_TRADE" and actual == expected_signal) or \
  404|                          (expected_signal == "ANY" and isinstance(actual, str))
  405|                 log.log_edge_case(EdgeCaseRecord(
  406|                     case=case_name, input={"features_keys": list(features.keys())},
  407|                     expected=expected_signal, actual=actual, passed=passed,
  408|                 ))
  409|             except Exception as exc:
  410|                 log.log_edge_case(EdgeCaseRecord(
  411|                     case=case_name, input={},
  412|                     expected=expected_signal, actual="ERROR",
  413|                     passed=False, error=str(exc),
  414|                 ))
  415| 
  416|         failed = sum(1 for ec in log._edge_cases if not ec.passed)
  417|         logger.info("Area 7 complete: %d cases, %d failed", len(cases), failed)
  418|         return log

### uat.uat_runner:UATRunner._build_edge_cases  (src/uat/uat_runner.py:448-503)
  448|     def _build_edge_cases(self) -> List[Tuple[str, dict, dict, str]]:
  449|         """Return list of (case_name, features, candle, expected_signal)."""
  450|         base = {
  451|             "atr": 0.0015, "rsi_14": 50.0, "trend_bias": "neutral",
  452|             "sweep_detected": False, "break_of_structure": False,
  453|             "higher_high": False, "lower_low": False,
  454|             "swing_high": 1.1050, "swing_low": 1.0950,
  455|             "disp_strength": 0.0, "retest_depth": 0.0,
  456|             "candles_since_sweep": 0, "body_ratio": 0.5,
  457|             "liquidity_sweep": False, "double_sweep": False,
  458|             "volume_ratio": 1.0, "momentum_score": 0.0,
  459|             "bb_upper": 1.1050, "bb_lower": 1.0950,
  460|             "rejection_wick": False, "is_inside_bar": False,
  461|             "ema_fast": 1.1000, "ema_slow": 1.0990,
  462|             "ema_spread": 0.0010, "body_size": 0.0005,
  463|             "wick_size": 0.0010, "pattern_score": 0.5,
  464|             "session": "london", "hour_of_day": 10.0,
  465|             "macd_line": 0.0, "macd_signal": 0.0, "macd_hist": 0.0,
  466|             "zone_strength": 0.5, "trend_strength_z": 0.5,
  467|             "volatility_ratio": 1.0, "volatility_regime": "RANGING",
  468|             "spread_pct": 0.0001,
  469|         }
  470|         base_candle = {
  471|             "open": 1.1000, "high": 1.1020, "low": 1.0980,
  472|             "close": 1.1005, "volume": 100,
  473|         }
  474|         return [
  475|             # EC-01: zero ATR → all strategies should return NO_TRADE
  476|             ("EC-01_zero_atr",
  477|              {**base, "atr": 0.0}, base_candle, "NO_TRADE"),
  478|             # EC-02: zero close → NO_TRADE
  479|             ("EC-02_zero_close",
  480|              base, {**base_candle, "close": 0.0}, "NO_TRADE"),
  481|             # EC-03: high=low (zero range candle) → NO_TRADE
  482|             ("EC-03_zero_range",
  483|              base, {**base_candle, "high": 1.1005, "low": 1.1005}, "NO_TRADE"),
  484|             # EC-04: extreme news volatility → S7 blocks; result may be NO_TRADE
  485|             ("EC-04_news_spike",
  486|              {**base, "volatility_ratio": 10.0, "spread_pct": 0.01}, base_candle, "NO_TRADE"),
  487|             # EC-05: outside trading hours → S6 scalping blocks
  488|             ("EC-05_off_hours",
  489|              {**base, "hour_of_day": 3.0}, base_candle, "ANY"),
  490|             # EC-06: candles_since_sweep > max_age → S10 should not fire
  491|             ("EC-06_stale_sweep",
  492|              {**base, "sweep_detected": True, "candles_since_sweep": 99}, base_candle, "ANY"),
  493|             # EC-07: sl_inr would exceed 25K — lot sizer must cap it
  494|             ("EC-07_sl_inr_cap",
  495|              {**base, "atr": 0.5, "trend_bias": "bullish",
  496|               "break_of_structure": True, "volume_ratio": 1.5,
  497|               "higher_high": True, "swing_high": 1.0990,
  498|               "disp_strength": 0.8, "momentum_score": 0.8},
  499|              {**base_candle, "close": 1.1050}, "ANY"),
  500|             # EC-08: all features zero — graceful degradation
  501|             ("EC-08_all_zeros",
  502|              {k: 0 for k in base}, {k: 0 for k in base_candle}, "NO_TRADE"),
  503|         ]

### utils.llm_logger:LLMStructuredLogger.log_edge_case  (src/utils/llm_logger.py:358-364)
  358|     def log_edge_case(self, case: EdgeCaseRecord) -> None:
  359|         """Append one edge case test result (Area 7)."""
  360|         if not case.passed:
  361|             self.flag_anomaly(
  362|                 f"Edge case FAILED: {case.case} — {case.error or 'no error detail'}",
  363|             )
  364|         self._edge_cases.append(case)
STUBS (callees outside this flow - signature + first docstring line only)
- uat.uat_runner:UATRunner._get_logger  src/uat/uat_runner.py:440  `def _get_logger(self, area: int) -> LLMStructuredLogger:`
- uat.kill_switch:KillSwitch.__init__  src/uat/kill_switch.py:79  `def __init__(`
- uat.kill_switch:KillSwitch.trip_reason  src/uat/kill_switch.py:155  `def trip_reason(self) -> str:`  - 'daily' | 'weekly' | '' — reason the switch tripped.
- uat.kill_switch:KillSwitch.daily_loss_inr  src/uat/kill_switch.py:159  `def daily_loss_inr(self) -> float:`
- utils.llm_logger:LLMStructuredLogger.flag_anomaly  src/utils/llm_logger.py:373  `def flag_anomaly(self, message: str, oi_ref: Optional[str] = None) -> None:`  - Manually flag an anomaly. Also adds OI reference if provided.
- uat.kill_switch:KillSwitch.weekly_loss_inr  src/uat/kill_switch.py:162  `def weekly_loss_inr(self) -> float:`
- uat.kill_switch:_today  src/uat/kill_switch.py:49  `def _today() -> str:`
- uat.kill_switch:_this_week  src/uat/kill_switch.py:53  `def _this_week() -> str:`
- uat.kill_switch:KillSwitch._save_state  src/uat/kill_switch.py:211  `def _save_state(self) -> None:`
TRIVIAL (omitted, <= 4 lines): _now_iso, LLMStructuredLogger.log_kill_switch

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.is_actionable[2], ?.is_tripped[2], ?.reset[4], utils.llm_logger.EdgeCaseRecord, utils.llm_logger.KillSwitchEvent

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


============================== PACKET C-0084 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0084 (tier C) - root cognitive.cognitive_bus:CognitiveBus.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CognitiveBus.__init__ -> CognitiveBus.start [i] -> CognitiveBus.stop [i] -> CognitiveBus.emit [i] -> CognitiveBus.health [i]
- Called from: core.engine_runner:EngineRunner.__init__

CODE (only these functions are under review; STUBS are context only)
### cognitive.cognitive_bus:CognitiveBus.__init__  (src/cognitive/cognitive_bus.py:84-102)
   84|     def __init__(self, config: dict) -> None:
   85|         self._cfg = require(config, "cognitive_layer", section_name="cognitive_layer", consumer="cognitive_bus")
   86|         self._q: queue.Queue = queue.Queue(maxsize=_QUEUE_MAXSIZE)
   87|         self._thread: Optional[threading.Thread] = None
   88|         self._running = False
   89| 
   90|         # Drop telemetry counters
   91|         self._total_emitted:    int = 0
   92|         self._dropped_events:   int = 0
   93| 
   94|         # Engine init tracking
   95|         self._engine_init_failures: int = 0
   96|         self._engines_ready: bool = False
   97| 
   98|         # Lazy-init cognitive engines (initialised on first event, not at startup)
   99|         self._replay_memory  = None
  100|         self._market_state   = None
  101|         self._tradenet_meta  = None
  102|         self._hmf            = None

### cognitive.cognitive_bus:CognitiveBus.start  (src/cognitive/cognitive_bus.py:106-117)
  106|     def start(self) -> None:
  107|         """Start the background daemon thread. Safe to call multiple times."""
  108|         if self._running:
  109|             return
  110|         self._running = True
  111|         self._thread = threading.Thread(
  112|             target=self._consume_loop,
  113|             name="CognitiveBus",
  114|             daemon=True,
  115|         )
  116|         self._thread.start()
  117|         logger.info("CognitiveBus: started (daemon thread, queue_maxsize=%d)", _QUEUE_MAXSIZE)

### cognitive.cognitive_bus:CognitiveBus.stop  (src/cognitive/cognitive_bus.py:119-126)
  119|     def stop(self) -> None:
  120|         """Signal the consumer loop to exit cleanly."""
  121|         self._running = False
  122|         # Enqueue a sentinel to unblock the blocking get()
  123|         try:
  124|             self._q.put_nowait(None)
  125|         except queue.Full:
  126|             pass

### cognitive.cognitive_bus:CognitiveBus.emit  (src/cognitive/cognitive_bus.py:128-160)
  128|     def emit(self, snapshot: DecisionSnapshot) -> None:
  129|         """
  130|         Enqueue a DecisionSnapshot for async cognitive processing.
  131| 
  132|         Non-blocking: if the queue is full, the snapshot is dropped and
  133|         _dropped_events is incremented. A WARNING is logged when the drop
  134|         rate exceeds _BACKPRESSURE_ALERT_THRESHOLD.
  135| 
  136|         NEVER call this from inside a latency-critical path except as the
  137|         very last fire-and-forget statement before return.
  138|         """
  139|         self._total_emitted += 1
  140|         try:
  141|             self._q.put_nowait(snapshot)
  142|         except queue.Full:
  143|             self._dropped_events += 1
  144|             drop_rate = self._dropped_events / max(self._total_emitted, 1)
  145|             if drop_rate > _BACKPRESSURE_ALERT_THRESHOLD:
  146|                 logger.warning(
  147|                     "CognitiveBus: BACKPRESSURE ALERT drop_rate=%.1f%% "
  148|                     "(dropped=%d total=%d queue_size=%d) — "
  149|                     "cognitive processing is slower than bar rate; "
  150|                     "consider reducing cognitive load or increasing queue size.",
  151|                     drop_rate * 100,
  152|                     self._dropped_events,
  153|                     self._total_emitted,
  154|                     self._q.qsize(),
  155|                 )
  156|             else:
  157|                 logger.debug(
  158|                     "CognitiveBus: snapshot dropped (queue full) drop_rate=%.2f%%",
  159|                     drop_rate * 100,
  160|                 )

### cognitive.cognitive_bus:CognitiveBus.health  (src/cognitive/cognitive_bus.py:162-178)
  162|     def health(self) -> dict:
  163|         """
  164|         Return queue health snapshot for external monitoring.
  165| 
  166|         Returns
  167|         -------
  168|         dict with keys:
  169|             total_emitted, dropped_events, drop_rate, queue_size, backpressure
  170|         """
  171|         drop_rate = self._dropped_events / max(self._total_emitted, 1)
  172|         return {
  173|             "total_emitted":  self._total_emitted,
  174|             "dropped_events": self._dropped_events,
  175|             "drop_rate":      round(drop_rate, 4),
  176|             "queue_size":     self._q.qsize(),
  177|             "backpressure":   drop_rate > _BACKPRESSURE_ALERT_THRESHOLD,
  178|         }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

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


============================== PACKET C-0085 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0085 (tier C) - root cognitive.cognitive_bus:CognitiveBus._consume_loop
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CognitiveBus._consume_loop -> CognitiveBus._process -> CognitiveBus._ensure_engines -> ReplayMemoryEngine.__init__ -> RegistryWatcher.__init__ -> CognitiveBus._emit_replay_query -> ReplayMemoryEngine.query [i] -> ReplayMemoryEngine._load
- Called from: engines.ema_momentum_kernel:EmaMomentumKernel.__init__, engines.live_engine:BitNetZoneGate.__init__, replay.replay_memory_engine:ReplayMemoryEngine.get_replay_features, replay.replay_memory_engine:ReplayMemoryEngine.load, retrieval.vector_store:VectorStore.hybrid_search
KNOWN (already recorded - do NOT re-report these):
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)

CODE (only these functions are under review; STUBS are context only)
### cognitive.cognitive_bus:CognitiveBus._consume_loop  (src/cognitive/cognitive_bus.py:182-195)
  182|     def _consume_loop(self) -> None:
  183|         """Consumer thread: blocks on queue, processes each snapshot."""
  184|         while self._running:
  185|             try:
  186|                 snapshot = self._q.get(timeout=1.0)
  187|                 if snapshot is None:    # stop sentinel
  188|                     break
  189|                 self._process(snapshot)
  190|             except queue.Empty:
  191|                 continue
  192|             except Exception as exc:
  193|                 logger.warning(
  194|                     "CognitiveBus: consume_loop unhandled error (non-blocking): %s", exc
  195|                 )

### cognitive.cognitive_bus:CognitiveBus._process  (src/cognitive/cognitive_bus.py:277-378)
  277|     def _process(self, snap: DecisionSnapshot) -> None:
  278|         """
  279|         Process one snapshot through the full cognitive pipeline.
  280|         All exceptions are caught (non-blocking).
  281|         """
  282|         if not self._ensure_engines():
  283|             return
  284| 
  285|         try:
  286|             t0 = time.monotonic()
  287| 
  288|             # ── Replay memory query ───────────────────────────────────────────
  289|             # Use first 35 features (execution-plane model dimension) for cluster lookup
  290|             feature_vals = list(snap.features.values())[:35]
  291|             replay_r     = self._replay_memory.query(
  292|                 feature_vector=feature_vals,
  293|                 cluster_id=snap.cluster_id,
  294|             )
  295|             # M2 — REPLAY_QUERY event. Emitted from the CognitiveBus worker thread, so it
  296|             # is MONITORING-ONLY and NOT replay-comparable (async emission order is not
  297|             # deterministic, like generation/wall-clock timestamp). Never feeds a decision.
  298|             self._emit_replay_query(snap, replay_r)
  299|             replay_feats  = self._replay_memory.get_replay_features(snap.cluster_id)
  300|             cluster_stats = self._replay_memory._cluster_stats.get(snap.cluster_id)
  301| 
  302|             # ── Market state classification ───────────────────────────────────
  303|             ms_output = self._market_state.classify(
  304|                 features      = snap.features,
  305|                 cluster_stats = cluster_stats,
  306|                 replay_features = replay_feats,
  307|             )
  308| 
  309|             # ── TradeNet meta cognition ───────────────────────────────────────
  310|             tn_result = self._tradenet_meta.compute(
  311|                 features             = snap.features,
  312|                 gaussian_result      = snap.gaussian_result,
  313|                 rr_result            = snap.rr_result,
  314|                 zone_result          = snap.zone_result,
  315|                 replay_result        = replay_r,
  316|                 market_state_result  = ms_output,
  317|             )
  318| 
  319|             # ── Hierarchical meta fusion ──────────────────────────────────────
  320|             hmf_result = self._hmf.compute(
  321|                 features             = snap.features,
  322|                 zone_result          = snap.zone_result,
  323|                 rr_result            = snap.rr_result,
  324|                 replay_result        = replay_r,
  325|                 market_state_result  = ms_output,
  326|                 tradenet_meta_result = tn_result,
  327|             )
  328| 
  329|             latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
  330| 
  331|             # ── Write cognitive telemetry (COGNITIVE_TELEMETRY event) ─────────
  332|             try:
  333|                 from events.event_fabric import make_event_envelope, EventType  # noqa
  334|                 record = make_event_envelope(
  335|                     event_type      = EventType.COGNITIVE_TELEMETRY,
  336|                     instrument      = snap.instrument,
  337|                     source          = "CognitiveBus",
  338|                     payload         = {
  339|                         "decision_id":   snap.decision_id,
  340|                         "core_decision": snap.decision,
  341|                         "replay":        replay_r,
  342|                         "market_state":  (
  343|                             ms_output.__dict__
  344|                             if hasattr(ms_output, "__dict__") else {}
  345|                         ),
  346|                         "tradenet_meta": tn_result,
  347|                         "hmf":           hmf_result.to_dict(),
  348|                         "latency_ms":    latency_ms,
  349|                     },
  350|                     parent_event_id = snap.event_id,   # causal link back to snapshot
  351|                 )
  352|             except Exception:
  353|                 # Fallback envelope without generation counter
  354|                 record = {
  355|                     "event_type":    "COGNITIVE_TELEMETRY",
  356|                     "source":        "CognitiveBus",
  357|                     "instrument":    snap.instrument,
  358|                     "timestamp":     time.strftime("%Y-%m-%dT%H:%M:%SZ"),
  359|                     "decision_id":   snap.decision_id,
  360|                     "core_decision": snap.decision,
  361|                     "replay":        replay_r,
  362|                     "market_state":  (
  363|                         ms_output.__dict__
  364|                         if hasattr(ms_output, "__dict__") else {}
  365|                     ),
  366|                     "tradenet_meta": tn_result,
  367|                     "hmf":           hmf_result.to_dict(),
  368|                     "latency_ms":    latency_ms,
  369|                 }
  370| 
  371|             _TELEMETRY_PATH.parent.mkdir(parents=True, exist_ok=True)
  372|             with _TELEMETRY_PATH.open("a", encoding="utf-8") as fh:
  373|                 fh.write(json.dumps(record) + "\n")
  374| 
  375|         except Exception as exc:
  376|             logger.warning(
  377|                 "CognitiveBus._process() failed (non-blocking): %s", exc
  378|             )

### cognitive.cognitive_bus:CognitiveBus._ensure_engines  (src/cognitive/cognitive_bus.py:197-249)
  197|     def _ensure_engines(self) -> bool:
  198|         """
  199|         Lazy-init all cognitive engines on first event.
  200| 
  201|         Returns True if all engines are ready, False on failure.
  202|         Tracks failure count; disables retries after _MAX_ENGINE_INIT_FAILURES.
  203|         """
  204|         if self._engines_ready:
  205|             return True
  206|         if self._engine_init_failures >= _MAX_ENGINE_INIT_FAILURES:
  207|             return False
  208| 
  209|         try:
  210|             from replay.replay_memory_engine import ReplayMemoryEngine    # noqa
  211|             from regime.market_state_cluster_engine import (               # noqa
  212|                 MarketStateClusterEngine,
  213|             )
  214|             from engines.tradenet_meta_engine import TradeNetMetaEngine    # noqa
  215|             from core.hierarchical_meta_fusion import HierarchicalMetaFusion  # noqa
  216| 
  217|             opps_dir = str(require(self._cfg, "opportunities_dir", section_name="cognitive_layer", consumer="cognitive_bus"))
  218|             zone_reg = str(require(self._cfg, "feature_cluster_similarity_registry_path", section_name="cognitive_layer", consumer="cognitive_bus"))
  219| 
  220|             self._replay_memory = ReplayMemoryEngine(
  221|                 opportunities_dir  = opps_dir,
  222|                 feature_cluster_similarity_registry_path = zone_reg,
  223|                 max_records        = int(require(self._cfg, "max_replay_records", section_name="cognitive_layer", consumer="cognitive_bus")),
  224|                 decay_half_life_days = float(require(self._cfg, "decay_half_life_days", section_name="cognitive_layer", consumer="cognitive_bus")),
  225|                 min_cluster_samples  = int(require(self._cfg, "min_cluster_samples", section_name="cognitive_layer", consumer="cognitive_bus")),
  226|                 staleness_threshold_days = float(
  227|                     require(self._cfg, "staleness_threshold_days", section_name="cognitive_layer", consumer="cognitive_bus")
  228|                 ),
  229|             )
  230|             self._market_state = MarketStateClusterEngine(
  231|                 min_cluster_samples = int(require(self._cfg, "min_cluster_samples", section_name="cognitive_layer", consumer="cognitive_bus")),
  232|             )
  233|             self._tradenet_meta = TradeNetMetaEngine({}, preload=False)
  234|             self._hmf = HierarchicalMetaFusion(
  235|                 allow_threshold  = float(require(self._cfg, "hmf_allow_threshold", section_name="cognitive_layer", consumer="cognitive_bus")),
  236|                 reduce_threshold = float(require(self._cfg, "hmf_reduce_threshold", section_name="cognitive_layer", consumer="cognitive_bus")),
  237|             )
  238| 
  239|             self._engines_ready = True
  240|             logger.info("CognitiveBus: all cognitive engines initialised")
  241|             return True
  242| 
  243|         except Exception as exc:
  244|             self._engine_init_failures += 1
  245|             logger.warning(
  246|                 "CognitiveBus: engine init failed (%d/%d) — %s",
  247|                 self._engine_init_failures, _MAX_ENGINE_INIT_FAILURES, exc,
  248|             )
  249|             return False

### replay.replay_memory_engine:ReplayMemoryEngine.__init__  (src/replay/replay_memory_engine.py:151-179)
  151|     def __init__(
  152|         self,
  153|         opportunities_dir:        "Path | str" = "logs",
  154|         feature_cluster_similarity_registry_path:       str          = "models/zone_registry.json",
  155|         max_records:              int          = _DEFAULT_MAX_RECORDS,
  156|         decay_half_life_days:     float        = _DEFAULT_DECAY_HALF_LIFE_DAYS,
  157|         min_cluster_samples:      int          = _DEFAULT_MIN_CLUSTER_SAMPLES,
  158|         staleness_threshold_days: float        = _DEFAULT_STALENESS_THRESHOLD_DAYS,
  159|         # Two-tier: test / programmatic seam. The production value comes from the SAME config key
  160|         # as TradeLogger's (trade_journal.max_corruption_ratio) — see the constant's note below.
  161|         max_corruption_ratio:     float        = MAX_CORRUPTION_RATIO,
  162|     ):
  163|         self._opps_dir        = Path(opportunities_dir)
  164|         self._zone_path       = Path(feature_cluster_similarity_registry_path)
  165|         self._max_records     = max_records
  166|         self._max_corruption_ratio = float(max_corruption_ratio)
  167|         self._decay_lambda    = math.log(2.0) / max(decay_half_life_days, 1.0)
  168|         self._min_cluster_samples = min_cluster_samples
  169|         self._staleness_threshold = staleness_threshold_days
  170| 
  171|         # Lazy-loaded state (populated on first query)
  172|         self._records:       List[ReplayRecord]      = []
  173|         self._cluster_stats: Dict[int, ClusterStats] = {}
  174|         self._zone_registry: Optional[dict]          = None
  175|         self._loaded:        bool                    = False
  176| 
  177|         # Hot-reload watcher on the zone registry file. When discover_zones.py
  178|         # promotes a new clustering, the next query() reloads automatically.
  179|         self._zone_watcher = RegistryWatcher(self._zone_path)

### cognitive.cognitive_bus:CognitiveBus._emit_replay_query  (src/cognitive/cognitive_bus.py:251-275)
  251|     def _emit_replay_query(self, snap: DecisionSnapshot, replay_r: dict) -> None:
  252|         """M2 dual-write: emit the replay-memory lookup as a REPLAY_QUERY envelope to
  253|         logs/replay_queries.jsonl. Monitoring-only (async thread → non-replay-comparable);
  254|         observation only, never feeds a decision. Fail-open: errors are swallowed."""
  255|         try:
  256|             from events.event_fabric import make_event_envelope, EventType  # noqa
  257|             env = make_event_envelope(
  258|                 event_type      = EventType.REPLAY_QUERY.value,
  259|                 instrument      = snap.instrument,
  260|                 source          = "CognitiveBus",
  261|                 payload         = {
  262|                     "decision_id":         snap.decision_id,
  263|                     "cluster_id":          snap.cluster_id,
  264|                     "similarity_score":    replay_r.get("similarity_score"),
  265|                     "historical_winrate":  replay_r.get("historical_winrate"),
  266|                     "cluster_stability":   replay_r.get("cluster_stability"),
  267|                     "sample_size":         replay_r.get("sample_size"),
  268|                 },
  269|                 parent_event_id = snap.event_id,
  270|             )
  271|             _REPLAY_QUERY_PATH.parent.mkdir(parents=True, exist_ok=True)
  272|             with _REPLAY_QUERY_PATH.open("a", encoding="utf-8") as fh:
  273|                 fh.write(json.dumps(env) + "\n")
  274|         except Exception:  # noqa: BLE001
  275|             pass

### replay.replay_memory_engine:ReplayMemoryEngine.query  (src/replay/replay_memory_engine.py:183-246)
  183|     def query(self, feature_vector: list, cluster_id: int) -> dict:
  184|         """
  185|         Query memory for a cluster-conditioned intelligence summary.
  186| 
  187|         Parameters
  188|         ----------
  189|         feature_vector : list of float (canonical, 35 or 38 dim)
  190|         cluster_id     : zone cluster assignment for current bar
  191| 
  192|         Returns
  193|         -------
  194|         dict with keys:
  195|             similarity_score, matched_cluster, historical_winrate,
  196|             historical_rr, failure_modes, sample_size, replay_density,
  197|             cluster_stability, temporal_confidence
  198|         """
  199|         if not self._loaded:
  200|             self._load()
  201|             self._zone_watcher.mark_loaded()
  202|         elif self._zone_watcher.needs_reload():
  203|             logger.info(
  204|                 "ReplayMemory: zone registry changed at %s; reloading", self._zone_path
  205|             )
  206|             self._loaded = False
  207|             self._records = []
  208|             self._cluster_stats = {}
  209|             self._load()
  210| 
  211|         stats = self._cluster_stats.get(cluster_id)
  212|         if stats is None or stats.n_samples < self._min_cluster_samples:
  213|             return self._empty_result(cluster_id, reason="insufficient_samples")
  214| 
  215|         # Decay-weighted win rate (recent trades count more)
  216|         cluster_records = [r for r in self._records if r.cluster_id == cluster_id]
  217|         decay_wins = decay_total = 0.0
  218|         for rec in cluster_records:
  219|             w = math.exp(-self._decay_lambda * rec.age_days)
  220|             decay_wins  += w * (1.0 if rec.rr_achieved >= 1.0 else 0.0)
  221|             decay_total += w
  222|         decay_winrate = (decay_wins / decay_total) if decay_total > 0 else stats.win_rate
  223| 
  224|         # Freshness: fraction of records within staleness threshold
  225|         fresh = sum(
  226|             1 for r in cluster_records if r.age_days <= self._staleness_threshold
  227|         )
  228|         density = min(1.0, fresh / max(self._max_records / 20.0, 1.0))
  229| 
  230|         # Cluster stability: 1 - std_rr / (|mean_rr| + 1)
  231|         stability = max(0.0, 1.0 - stats.std_rr / (abs(stats.mean_rr) + 1.0))
  232|         stability = min(1.0, stability)
  233| 
  234|         temporal_conf = min(1.0, fresh / max(stats.n_samples, 1))
  235| 
  236|         return {
  237|             "similarity_score":    round(self._centroid_similarity(feature_vector, stats.centroid), 4),
  238|             "matched_cluster":     cluster_id,
  239|             "historical_winrate":  round(decay_winrate, 4),
  240|             "historical_rr":       round(stats.mean_rr, 4),
  241|             "failure_modes":       list(stats.failure_modes.items())[:3],
  242|             "sample_size":         stats.n_samples,
  243|             "replay_density":      round(density, 4),
  244|             "cluster_stability":   round(stability, 4),
  245|             "temporal_confidence": round(temporal_conf, 4),
  246|         }

### replay.replay_memory_engine:ReplayMemoryEngine._load  (src/replay/replay_memory_engine.py:274-305)
  274|     def _load(self) -> None:
  275|         """Load all JSONL replay artifacts and build cluster statistics."""
  276|         if self._loaded:
  277|             return
  278|         try:
  279|             self._zone_registry = self._load_zone_registry()
  280|             jsonl_files = self._discover_jsonl_files()
  281|             now_ts = time.time()
  282|             records: List[ReplayRecord] = []
  283| 
  284|             for path in jsonl_files:
  285|                 try:
  286|                     records.extend(self._parse_jsonl(path, now_ts))
  287|                 except Exception as exc:
  288|                     logger.warning("ReplayMemory: skipping %s — %s", path, exc)
  289| 
  290|             # Cap: keep most recent
  291|             if len(records) > self._max_records:
  292|                 records = sorted(records, key=lambda r: r.age_days)[:self._max_records]
  293| 
  294|             self._records = records
  295|             self._build_cluster_stats()
  296|             self._loaded = True
  297|             logger.info(
  298|                 "ReplayMemory: loaded %d records from %d files, %d clusters",
  299|                 len(self._records), len(jsonl_files), len(self._cluster_stats),
  300|             )
  301|         except Exception as exc:
  302|             logger.warning("ReplayMemory: load failed (fail-open) — %s", exc)
  303|             self._records       = []
  304|             self._cluster_stats = {}
  305|             self._loaded        = True  # prevent retry loop
STUBS (callees outside this flow - signature + first docstring line only)
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.
- replay.replay_memory_engine:ReplayMemoryEngine.get_replay_features  src/replay/replay_memory_engine.py:248  `def get_replay_features(self, cluster_id: int) -> dict:`  - Return replay-derived feature dict for TradeNet meta-cognition input.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- regime.market_state_cluster_engine:MarketStateClusterEngine.__init__  src/regime/market_state_cluster_engine.py:102  `def __init__(`
- engines.tradenet_meta_engine:TradeNetMetaEngine.__init__  src/engines/tradenet_meta_engine.py:61  `def __init__(self, config: dict, preload: bool = False):`
- core.hierarchical_meta_fusion:HierarchicalMetaFusion.__init__  src/core/hierarchical_meta_fusion.py:136  `def __init__(`
- replay.replay_memory_engine:ReplayMemoryEngine._empty_result  src/replay/replay_memory_engine.py:601  `def _empty_result(self, cluster_id: int, reason: str = "") -> dict:`
- replay.replay_memory_engine:ReplayMemoryEngine._centroid_similarity  src/replay/replay_memory_engine.py:556  `def _centroid_similarity(self, vec: list, centroid: list) -> float:`
- utils.registry_refresh:RegistryWatcher.mark_loaded  src/utils/registry_refresh.py:65  `def mark_loaded(self) -> None:`  - Latch the current mtime without signalling a reload.
- utils.registry_refresh:RegistryWatcher.needs_reload  src/utils/registry_refresh.py:46  `def needs_reload(self) -> bool:`  - Return True iff the watched file's mtime advanced since last check.
- replay.replay_memory_engine:ReplayMemoryEngine._load_zone_registry  src/replay/replay_memory_engine.py:307  `def _load_zone_registry(self) -> Optional[dict]:`
- replay.replay_memory_engine:ReplayMemoryEngine._discover_jsonl_files  src/replay/replay_memory_engine.py:315  `def _discover_jsonl_files(self) -> list:`  - Find all opportunities.jsonl files under opps_dir (max 200 files).
TRIVIAL (omitted, <= 4 lines): RegistryWatcher.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4], ?.compute[28]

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

