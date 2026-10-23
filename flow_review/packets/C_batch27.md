
============================== PACKET C-0030 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0030 (tier C) - root analytics.metrics_oracle:recompute
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): recompute -> max_drawdown_pct -> total_return_pct -> win_rate -> profit_factor -> expectancy_mean -> expectancy_classical -> max_drawdown_rr
- Called from: analytics.metrics_oracle:recovery_factor, analytics.metrics_oracle:symbol_attribution, analytics.sl_tp_comparator:_aggregate_variant_results, runtime.exit_model_band:_run_one, scripts.research.qualify_interpreter:_delta_metrics

CODE (only these functions are under review; STUBS are context only)
### analytics.metrics_oracle:recompute  (src/analytics/metrics_oracle.py:179-211)
  179| def recompute(
  180|     rr: list[float],
  181|     *,
  182|     equity_curve: list[float] | None = None,
  183|     initial_capital: float | None = None,
  184|     final_capital: float | None = None,
  185|     total_candles: int = 0,
  186|     bar_minutes: int = _BAR_MINUTES_M15,
  187|     inf_sentinel: float = PF_INF_SENTINEL,
  188| ) -> OracleResult:
  189|     """Recompute every headline metric from the ledger. Capital (%) metrics are
  190|     computed only when `equity_curve` / `initial_capital` / `final_capital` are
  191|     supplied; otherwise they default to 0.0."""
  192|     mdd_pct = max_drawdown_pct(equity_curve) if equity_curve else 0.0
  193|     tr = (
  194|         total_return_pct(final_capital, initial_capital)
  195|         if (final_capital is not None and initial_capital is not None)
  196|         else 0.0
  197|     )
  198|     return OracleResult(
  199|         trades=len(rr),
  200|         win_rate=win_rate(rr),
  201|         profit_factor=profit_factor(rr, inf_sentinel),
  202|         expectancy_mean=expectancy_mean(rr),
  203|         expectancy_classical=expectancy_classical(rr),
  204|         max_drawdown_rr=max_drawdown_rr(rr),
  205|         max_drawdown_pct=mdd_pct,
  206|         total_return_pct=tr,
  207|         cagr=cagr(tr, total_candles, bar_minutes),
  208|         return_to_max_dd=return_to_max_dd(tr, mdd_pct),
  209|         sharpe=sharpe(rr),
  210|         recovery_factor=recovery_factor(rr),
  211|     )

### analytics.metrics_oracle:max_drawdown_pct  (src/analytics/metrics_oracle.py:93-103)
   93| def max_drawdown_pct(equity_curve: list[float]) -> float:
   94|     """Peak-to-trough on a capital equity curve: max((peak - eq) / peak)."""
   95|     if not equity_curve:
   96|         return 0.0
   97|     peak = equity_curve[0]
   98|     max_dd = 0.0
   99|     for eq in equity_curve:
  100|         peak = max(peak, eq)
  101|         dd = (peak - eq) / peak if peak > 0 else 0.0
  102|         max_dd = max(max_dd, dd)
  103|     return max_dd

### analytics.metrics_oracle:win_rate  (src/analytics/metrics_oracle.py:38-44)
   38| def win_rate(rr: list[float]) -> float:
   39|     """wins / total, win := r > 0. Empty ledger → 0.0."""
   40|     n = len(rr)
   41|     if n == 0:
   42|         return 0.0
   43|     wins = sum(1 for r in rr if r > 0)
   44|     return wins / n

### analytics.metrics_oracle:profit_factor  (src/analytics/metrics_oracle.py:47-55)
   47| def profit_factor(rr: list[float], inf_sentinel: float = PF_INF_SENTINEL) -> float:
   48|     """gross_win / |gross_loss| in R. No losses → inf_sentinel. Empty → 0.0."""
   49|     if not rr:
   50|         return 0.0
   51|     gross_win = sum(r for r in rr if r > 0)
   52|     gross_loss = sum(r for r in rr if r <= 0)   # ≤ 0, so this is negative-or-zero
   53|     if gross_loss < 0:
   54|         return gross_win / abs(gross_loss)
   55|     return inf_sentinel

### analytics.metrics_oracle:expectancy_classical  (src/analytics/metrics_oracle.py:64-78)
   64| def expectancy_classical(rr: list[float]) -> float:
   65|     """
   66|     Classical form: WR·avg_win − (1−WR)·avg_loss, with loss magnitude positive and
   67|     the loss partition = {r ≤ 0} (mirrors the win/loss convention). Algebraically
   68|     identical to `expectancy_mean` — the two are cross-checked in WS3.6 invariants.
   69|     """
   70|     n = len(rr)
   71|     if n == 0:
   72|         return 0.0
   73|     wins = [r for r in rr if r > 0]
   74|     losses = [r for r in rr if r <= 0]          # magnitudes are -r
   75|     wr = len(wins) / n
   76|     avg_win = (sum(wins) / len(wins)) if wins else 0.0
   77|     avg_loss_mag = (sum(-r for r in losses) / len(losses)) if losses else 0.0
   78|     return wr * avg_win - (1.0 - wr) * avg_loss_mag

### analytics.metrics_oracle:max_drawdown_rr  (src/analytics/metrics_oracle.py:81-88)
   81| def max_drawdown_rr(rr: list[float]) -> float:
   82|     """Peak-to-trough on the cumulative-R equity walk (absolute R, ≥ 0)."""
   83|     eq = peak = dd = 0.0
   84|     for r in rr:
   85|         eq += r
   86|         peak = max(peak, eq)
   87|         dd = max(dd, peak - eq)
   88|     return dd
STUBS (callees outside this flow - signature + first docstring line only)
- analytics.metrics_oracle:cagr  src/analytics/metrics_oracle.py:111  `def cagr(total_return: float, total_candles: int, bar_minutes: int = _BAR_MINUTES_M15) -> float:`  - Span-aware CAGR: (1+ret)^(1/years) − 1, years from candle span.
- analytics.metrics_oracle:return_to_max_dd  src/analytics/metrics_oracle.py:119  `def return_to_max_dd(total_return: float, max_dd_pct: float) -> float:`  - MAR-style ratio: total_return_pct / max_dd_pct. Zero DD → 0.0.
- analytics.metrics_oracle:sharpe  src/analytics/metrics_oracle.py:136  `def sharpe(rr: list[float]) -> float:`  - Per-trade Sharpe = mean(R) / population_stdev(R). <2 trades or zero variance → 0.0.
- analytics.metrics_oracle:recovery_factor  src/analytics/metrics_oracle.py:150  `def recovery_factor(rr: list[float]) -> float:`  - R-space recovery factor = ΣR / max_drawdown_rr. Zero DD → 0.0.
TRIVIAL (omitted, <= 4 lines): total_return_pct, expectancy_mean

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


============================== PACKET C-0031 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0031 (tier C) - root analytics.metrics_oracle:top_n_contribution
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): top_n_contribution -> capture_ratio [i] -> giveback [i] -> time_efficiency [i] -> adverse_efficiency [i] -> largest_winner [i] -> largest_loser [i] -> symbol_attribution [i]
- Called from: scripts.research.qualify_interpreter:_delta_metrics

CODE (only these functions are under review; STUBS are context only)
### analytics.metrics_oracle:symbol_attribution  (src/analytics/metrics_oracle.py:302-313)
  302| def symbol_attribution(by_symbol_rr: "dict[str, list[float]]") -> dict:
  303|     """Per-symbol expectancy / PF / win-rate / trades from a {symbol: [rr,...]} map.
  304|     Reuses the headline metric fns above so attribution is the same math, per group."""
  305|     out: dict = {}
  306|     for sym, rr in by_symbol_rr.items():
  307|         out[sym] = {
  308|             "trades":        len(rr),
  309|             "expectancy_rr": expectancy_mean(rr),
  310|             "profit_factor": profit_factor(rr),
  311|             "win_rate":      win_rate(rr),
  312|         }
  313|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- analytics.metrics_oracle:expectancy_mean  src/analytics/metrics_oracle.py:58  `def expectancy_mean(rr: list[float]) -> float:`  - Mean R per trade = Σr / N. Empty → 0.0. (Canonical `avg_rr_net` form.)
- analytics.metrics_oracle:profit_factor  src/analytics/metrics_oracle.py:47  `def profit_factor(rr: list[float], inf_sentinel: float = PF_INF_SENTINEL) -> float:`  - gross_win / |gross_loss| in R. No losses → inf_sentinel. Empty → 0.0.
- analytics.metrics_oracle:win_rate  src/analytics/metrics_oracle.py:38  `def win_rate(rr: list[float]) -> float:`  - wins / total, win := r > 0. Empty ledger → 0.0.
TRIVIAL (omitted, <= 4 lines): top_n_contribution, capture_ratio, giveback, time_efficiency, adverse_efficiency, largest_winner, largest_loser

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


============================== PACKET C-0032 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0032 (tier C) - root analytics.performance:PerformanceAnalyzer.by_regime
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PerformanceAnalyzer.by_regime -> PerformanceAnalyzer.by_config [i] -> PerformanceAnalyzer.compute -> PerformanceAnalyzer._empty_metrics -> PerformanceAnalyzer._compute_drawdown
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### analytics.performance:PerformanceAnalyzer.compute  (src/analytics/performance.py:37-65)
   37|     def compute(self, trades: list) -> dict:
   38|         if not trades:
   39|             return self._empty_metrics()
   40| 
   41|         wins = [t for t in trades if t.get("result") == "WIN"]
   42|         losses = [t for t in trades if t.get("result") == "LOSS"]
   43|         total = len(trades)
   44| 
   45|         win_rate = len(wins) / total if total > 0 else 0.0
   46|         avg_win = sum(t.get("pnl", 0.0) for t in wins) / len(wins) if wins else 0.0
   47|         avg_loss = abs(sum(t.get("pnl", 0.0) for t in losses) / len(losses)) if losses else 0.0
   48|         expectancy = (win_rate * avg_win) - ((1 - win_rate) * avg_loss)
   49|         total_pnl = sum(t.get("pnl", 0.0) for t in trades)
   50|         profit_factor = (sum(t.get("pnl", 0.0) for t in wins) /
   51|                          abs(sum(t.get("pnl", 0.0) for t in losses))) if losses else float("inf")
   52|         max_drawdown = self._compute_drawdown(trades)
   53| 
   54|         return {
   55|             "total_trades": total,
   56|             "wins": len(wins),
   57|             "losses": len(losses),
   58|             "win_rate": win_rate,
   59|             "avg_win": avg_win,
   60|             "avg_loss": avg_loss,
   61|             "expectancy": expectancy,
   62|             "total_pnl": total_pnl,
   63|             "profit_factor": profit_factor,
   64|             "max_drawdown": max_drawdown,
   65|         }

### analytics.performance:PerformanceAnalyzer._empty_metrics  (src/analytics/performance.py:92-98)
   92|     def _empty_metrics() -> dict:
   93|         return {
   94|             "total_trades": 0, "wins": 0, "losses": 0,
   95|             "win_rate": 0.0, "avg_win": 0.0, "avg_loss": 0.0,
   96|             "expectancy": 0.0, "total_pnl": 0.0,
   97|             "profit_factor": 0.0, "max_drawdown": 0.0,
   98|         }

### analytics.performance:PerformanceAnalyzer._compute_drawdown  (src/analytics/performance.py:78-89)
   78|     def _compute_drawdown(trades: list) -> float:
   79|         pnl_series = [t.get("pnl", 0.0) for t in trades]
   80|         peak = 0.0
   81|         max_dd = 0.0
   82|         running = 0.0
   83|         for pnl in pnl_series:
   84|             running += pnl
   85|             if running > peak:
   86|                 peak = running
   87|             dd = (peak - running) / abs(peak) if peak > 0 else 0.0
   88|             max_dd = max(max_dd, dd)
   89|         return max_dd
TRIVIAL (omitted, <= 4 lines): PerformanceAnalyzer.by_regime, PerformanceAnalyzer.by_config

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


============================== PACKET C-0033 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0033 (tier C) - root analytics.sl_tp_comparator:_cli
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): derive_intent_from_features -> simulate_exit [i] -> _aggregate_variant_results [i] -> SLTPComparator._determine_winner [i] -> ComparisonReport.save_json [i] -> ComparisonReport.to_dict
- Called from: analytics.sl_tp_comparator:SLTPComparator.compare, analytics.sl_tp_comparator:compute_legacy_levels, analytics.sl_tp_comparator:run_comparison_from_backtest, scripts.research.execution_planner_replay:_simulate_cell, scripts.research.execution_planner_replay:_simulate_cell_pair
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-108: The live-rail planner had no with-trend intent label — 32–41% of bars fell to UNKNOWN and were rejected; three tests had encoded the hole as

CODE (only these functions are under review; STUBS are context only)
### analytics.sl_tp_comparator:derive_intent_from_features  (src/analytics/sl_tp_comparator.py:81-108)
   81| def derive_intent_from_features(features: dict, direction: int) -> str:
   82|     """
   83|     Re-derive trade intent from a TradeRecord's feature snapshot.
   84|     Mirrors ExecutionPlannerV1_2._derive_intent exactly.
   85|     """
   86|     sweep         = bool(features.get("sweep_detected", False))
   87|     double_sweep  = bool(features.get("double_sweep",   False))
   88|     retest_depth  = float(features.get("retest_depth",  0.0))
   89|     csr           = int(  features.get("candles_since_sweep", 99))
   90|     momentum      = float(features.get("momentum_score", 0.0))
   91|     body_ratio    = float(features.get("body_ratio",     0.0))
   92|     disp_strength = float(features.get("disp_strength",  0.0))
   93|     ema_fast      = float(features.get("ema_fast",       0.0))
   94|     ema_slow      = float(features.get("ema_slow",       0.0))
   95| 
   96|     if sweep or double_sweep:
   97|         return _INTENT_LIQ_SWEEP
   98|     if 0.3 <= retest_depth <= 0.7 and csr <= 5 and momentum > 0:
   99|         return _INTENT_PULLBACK
  100|     if body_ratio > 0.6 and disp_strength > 1.5:
  101|         return _INTENT_BREAKOUT
  102|     if (ema_fast > ema_slow and direction == -1) or (ema_fast < ema_slow and direction == 1):
  103|         return _INTENT_REVERSAL
  104|     # Kept in lock-step with ExecutionPlannerV1_2._derive_intent (CH-intent-schema-alignment):
  105|     # without this branch the "mirrors exactly" claim above would silently become false.
  106|     if (ema_fast > ema_slow and direction == 1) or (ema_fast < ema_slow and direction == -1):
  107|         return _INTENT_CONTINUATION
  108|     return _INTENT_UNKNOWN

### analytics.sl_tp_comparator:simulate_exit  (src/analytics/sl_tp_comparator.py:150-206)
  150| def simulate_exit(
  151|     entry_fill: float,
  152|     direction: int,          # 1=LONG, -1=SHORT
  153|     sl: float,
  154|     tp1: float,
  155|     tp2: float,
  156|     forward_candles: list[dict],
  157|     max_candles: int = 100,
  158| ) -> dict[str, Any]:
  159|     """
  160|     Simulate trade exit by walking forward candles.
  161|     Each candle dict must have: {"high": float, "low": float, "close": float}.
  162| 
  163|     Exit priority per candle (matches BacktestRunner): TP2 first, then SL, then TP1.
  164|     This preserves the same optimism characteristic as BacktestRunner for fair comparison.
  165| 
  166|     Returns:
  167|         exit_reason:   "TP2" | "TP1" | "SL" | "TIMEOUT"
  168|         exit_price:    raw exit price (no slippage/spread)
  169|         realized_rr:   R-multiple vs SL distance
  170|         candles_held:  how many candles the trade was open
  171|     """
  172|     risk_dist = abs(entry_fill - sl)
  173| 
  174|     for i, c in enumerate(forward_candles[:max_candles]):
  175|         high  = float(c["high"])
  176|         low   = float(c["low"])
  177|         close = float(c["close"])
  178| 
  179|         if direction == 1:  # LONG
  180|             tp2_hit = high >= tp2
  181|             sl_hit  = low  <= sl
  182|             tp1_hit = high >= tp1
  183|         else:               # SHORT
  184|             tp2_hit = low  <= tp2
  185|             sl_hit  = high >= sl
  186|             tp1_hit = low  <= tp1
  187| 
  188|         # Priority: TP2 > SL > TP1  (same as BacktestRunner)
  189|         if tp2_hit:
  190|             raw_rr = abs(tp2 - entry_fill) / risk_dist if risk_dist > 0 else 2.0
  191|             return {"exit_reason": "TP2", "exit_price": tp2, "realized_rr": raw_rr, "candles_held": i + 1}
  192|         if sl_hit:
  193|             raw_rr = -abs(entry_fill - sl) / risk_dist if risk_dist > 0 else -1.0
  194|             return {"exit_reason": "SL",  "exit_price": sl,  "realized_rr": raw_rr, "candles_held": i + 1}
  195|         if tp1_hit:
  196|             raw_rr = abs(tp1 - entry_fill) / risk_dist if risk_dist > 0 else 1.0
  197|             return {"exit_reason": "TP1", "exit_price": tp1, "realized_rr": raw_rr, "candles_held": i + 1}
  198| 
  199|     # Timeout: close at final candle's close
  200|     if forward_candles:
  201|         last_close = float(forward_candles[min(max_candles, len(forward_candles)) - 1]["close"])
  202|         raw_rr_dir = (last_close - entry_fill) if direction == 1 else (entry_fill - last_close)
  203|         raw_rr = raw_rr_dir / risk_dist if risk_dist > 0 else 0.0
  204|         return {"exit_reason": "TIMEOUT", "exit_price": last_close, "realized_rr": raw_rr,
  205|                 "candles_held": min(max_candles, len(forward_candles))}
  206|     return {"exit_reason": "TIMEOUT", "exit_price": entry_fill, "realized_rr": 0.0, "candles_held": 0}

### analytics.sl_tp_comparator:_aggregate_variant_results  (src/analytics/sl_tp_comparator.py:213-251)
  213| def _aggregate_variant_results(results: list[dict]) -> dict[str, Any]:
  214|     """
  215|     Compute aggregate metrics from a list of simulate_exit() results
  216|     (each augmented with "sl_dist_atr" and "entry" keys by the comparator).
  217|     """
  218|     if not results:
  219|         return {
  220|             "total_trades": 0, "win_rate": 0.0, "expectancy_rr": 0.0,
  221|             "avg_realized_rr": 0.0, "avg_candles_held": 0.0,
  222|             "avg_sl_dist_atr": 0.0, "max_drawdown_r": 0.0,
  223|             "tp2_rate": 0.0, "tp1_rate": 0.0, "sl_rate": 0.0, "timeout_rate": 0.0,
  224|         }
  225| 
  226|     total = len(results)
  227|     # [WS2B] R-metrics via the shared oracle (same win/loss convention: r>0 win).
  228|     # expectancy_mean ≡ the prior classical form win_rate·avg_win + (1−win_rate)·avg_loss
  229|     # (algebraically the signed mean); max_drawdown_rr ≡ the prior R-equity walk.
  230|     rr            = [r["realized_rr"] for r in results]
  231|     win_rate      = mo.win_rate(rr)
  232|     avg_rr        = mo.expectancy_mean(rr)
  233|     expectancy_rr = mo.expectancy_mean(rr)
  234|     max_dd        = mo.max_drawdown_rr(rr)
  235|     avg_candles   = sum(r["candles_held"] for r in results) / total
  236|     avg_sl_atr    = sum(r.get("sl_dist_atr", 0.0) for r in results) / total
  237| 
  238|     reasons = [r["exit_reason"] for r in results]
  239|     return {
  240|         "total_trades":   total,
  241|         "win_rate":       round(win_rate, 4),
  242|         "expectancy_rr":  round(expectancy_rr, 4),
  243|         "avg_realized_rr":round(avg_rr, 4),
  244|         "avg_candles_held":round(avg_candles, 1),
  245|         "avg_sl_dist_atr": round(avg_sl_atr, 4),
  246|         "max_drawdown_r": round(max_dd, 4),
  247|         "tp2_rate":       round(reasons.count("TP2") / total, 4),
  248|         "tp1_rate":       round(reasons.count("TP1") / total, 4),
  249|         "sl_rate":        round(reasons.count("SL")  / total, 4),
  250|         "timeout_rate":   round(reasons.count("TIMEOUT") / total, 4),
  251|     }

### analytics.sl_tp_comparator:SLTPComparator._determine_winner  (src/analytics/sl_tp_comparator.py:447-476)
  447|     def _determine_winner(
  448|         self,
  449|         crt: dict,
  450|         legacy: dict,
  451|     ) -> tuple[str, float, str]:
  452|         m   = self._primary_metric
  453|         a   = crt.get(m, 0.0)
  454|         b   = legacy.get(m, 0.0)
  455|         delta = round(a - b, 6)
  456| 
  457|         if abs(delta) < 1e-4:
  458|             return "tie", delta, (
  459|                 f"Both methods statistically equivalent on {m} "
  460|                 f"(CRT={a:.4f}, Legacy={b:.4f}, delta_<0.0001). Keep CRT (simpler, single formula)."
  461|             )
  462| 
  463|         if a > b:
  464|             return "crt", delta, (
  465|                 f"CRT wins on {m}: CRT={a:.4f} vs Legacy={b:.4f} (delta_={delta:+.4f}). "
  466|                 f"Current production method is optimal. "
  467|                 f"Also note: CRT SL is tighter (avg {crt.get('avg_sl_dist_atr', 0):.2f}R vs "
  468|                 f"{legacy.get('avg_sl_dist_atr', 0):.2f}R ATR), "
  469|                 f"TP2 rate CRT={crt.get('tp2_rate', 0):.1%} vs Legacy={legacy.get('tp2_rate', 0):.1%}."
  470|             )
  471|         else:
  472|             return "legacy", abs(delta), (
  473|                 f"Legacy wins on {m}: Legacy={b:.4f} vs CRT={a:.4f} (delta_={abs(delta):+.4f}). "
  474|                 f"Consider re-introducing legacy SL/TP params. "
  475|                 f"Review per_trade entries where legacy.realized_rr > crt.realized_rr to confirm pattern."
  476|             )
STUBS (callees outside this flow - signature + first docstring line only)
- analytics.metrics_oracle:win_rate  src/analytics/metrics_oracle.py:38  `def win_rate(rr: list[float]) -> float:`  - wins / total, win := r > 0. Empty ledger → 0.0.
- analytics.metrics_oracle:expectancy_mean  src/analytics/metrics_oracle.py:58  `def expectancy_mean(rr: list[float]) -> float:`  - Mean R per trade = Σr / N. Empty → 0.0. (Canonical `avg_rr_net` form.)
- analytics.metrics_oracle:max_drawdown_rr  src/analytics/metrics_oracle.py:81  `def max_drawdown_rr(rr: list[float]) -> float:`  - Peak-to-trough on the cumulative-R equity walk (absolute R, ≥ 0).
TRIVIAL (omitted, <= 4 lines): ComparisonReport.save_json, ComparisonReport.to_dict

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


============================== PACKET C-0034 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0034 (tier C) - root analytics.sl_tp_comparator:ComparisonReport.print_summary
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ComparisonReport.print_summary -> SLTPComparator.from_prod_config [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-108: The live-rail planner had no with-trend intent label — 32–41% of bars fell to UNKNOWN and were rejected; three tests had encoded the hole as

CODE (only these functions are under review; STUBS are context only)
### analytics.sl_tp_comparator:ComparisonReport.print_summary  (src/analytics/sl_tp_comparator.py:274-294)
  274|     def print_summary(self) -> None:
  275|         sep = "-" * 60
  276|         print(f"\n{sep}")
  277|         print(f"  SL/TP METHOD COMPARISON  ({self.trades_compared} trades)")
  278|         print(sep)
  279|         cols = ["win_rate", "expectancy_rr", "avg_realized_rr",
  280|                 "avg_sl_dist_atr", "tp2_rate", "sl_rate", "max_drawdown_r"]
  281|         header = f"{'Metric':<24} {'CRT':>10} {'Legacy':>10} {'Delta':>10}"
  282|         print(header)
  283|         print("-" * len(header))
  284|         for col in cols:
  285|             a = self.crt.get(col, 0.0)
  286|             b = self.legacy.get(col, 0.0)
  287|             delta = a - b
  288|             arrow = "+" if delta > 0 else ("-" if delta < 0 else "=")
  289|             print(f"  {col:<22} {a:>10.4f} {b:>10.4f} {arrow}{abs(delta):>9.4f}")
  290|         print(sep)
  291|         winner_label = self.winner.upper() if self.winner != "tie" else "TIE"
  292|         print(f"  WINNER: {winner_label}  (delta_{self.primary_metric}={self.winner_delta:+.4f})")
  293|         print(f"  {self.recommendation}")
  294|         print(sep)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): SLTPComparator.from_prod_config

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


============================== PACKET C-0035 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0035 (tier C) - root analytics.sl_tp_comparator:_cli
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _cli -> run_comparison_from_backtest -> _load_trades_from_csv -> SLTPComparator.load_candles_from_csv -> SLTPComparator.__init__ -> SLTPComparator.compare [i] -> SLTPComparator._record_to_dict -> compute_legacy_levels
- Called from: scripts.analysis.crt_declare_all_knobs_parity:main, scripts.maintenance.g2_v4_crt_sot_parity:main, scripts.research.execution_planner_replay:main
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-108: The live-rail planner had no with-trend intent label — 32–41% of bars fell to UNKNOWN and were rejected; three tests had encoded the hole as

CODE (only these functions are under review; STUBS are context only)
### analytics.sl_tp_comparator:_cli  (src/analytics/sl_tp_comparator.py:665-687)
  665| def _cli() -> None:
  666|     parser = argparse.ArgumentParser(
  667|         description="Compare CRT vs Legacy SL/TP methods on the same backtest data"
  668|     )
  669|     parser.add_argument("--csv",        required=True, help="Path to OHLCV CSV file")
  670|     parser.add_argument("--instrument", default="UNKNOWN")
  671|     parser.add_argument("--output",     default=None,  help="Output JSON path (overrides config)")
  672|     parser.add_argument("--metric",     default=None,  help="Primary comparison metric override")
  673|     args = parser.parse_args()
  674| 
  675|     logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
  676| 
  677|     overrides: dict = {}
  678|     if args.metric:
  679|         overrides["primary_metric"] = args.metric
  680| 
  681|     report = run_comparison_from_backtest(
  682|         csv_path   = args.csv,
  683|         instrument = args.instrument,
  684|         cfg_override = overrides,
  685|         output_path  = args.output,
  686|     )
  687|     report.print_summary()

### analytics.sl_tp_comparator:run_comparison_from_backtest  (src/analytics/sl_tp_comparator.py:589-658)
  589| def run_comparison_from_backtest(
  590|     csv_path: str,
  591|     instrument: str = "UNKNOWN",
  592|     cfg_override: Optional[dict] = None,
  593|     output_path: Optional[str] = None,
  594| ) -> ComparisonReport:
  595|     """
  596|     Convenience wrapper: runs BacktestRunner, feeds results directly to SLTPComparator.
  597| 
  598|     Parameters
  599|     ----------
  600|     csv_path    : path to OHLCV CSV
  601|     instrument  : instrument label
  602|     cfg_override: optional overrides for sl_tp_comparison config
  603|     output_path : if provided, saves report JSON here
  604| 
  605|     Returns
  606|     -------
  607|     ComparisonReport
  608|     """
  609|     # Import here to avoid circular deps at module level
  610|     from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
  611| 
  612|     bt_cfg     = BacktestConfig.from_prod_config(instrument=instrument, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  613|     tmp_dir    = "results/sl_tp_comparison_tmp"
  614|     loader     = CandleLoader(csv_path, instrument)
  615|     runner     = BacktestRunner(bt_cfg, csv_path=csv_path)
  616| 
  617|     log.info("Running backtest: %s ...", csv_path)
  618|     runner.run(loader.stream(), loader.count(), output_dir=tmp_dir)
  619| 
  620|     # ReportWriter writes to {output_dir}/run_{timestamp}_{instrument}/{instrument}_trades.csv
  621|     # Find the most recently modified trades CSV under tmp_dir
  622|     import glob as _glob
  623|     pattern = str(Path(tmp_dir) / "**" / f"{instrument}_trades.csv")
  624|     matches = sorted(_glob.glob(pattern, recursive=True), key=lambda p: Path(p).stat().st_mtime)
  625|     if not matches:
  626|         log.warning("No trades CSV found under %s — comparison will be empty", tmp_dir)
  627|         trade_records: list[dict] = []
  628|     else:
  629|         trades_csv = matches[-1]   # most recently written
  630|         trade_records = _load_trades_from_csv(trades_csv)
  631|         log.info("Loaded %d trade records from %s", len(trade_records), trades_csv)
  632| 
  633|     if not trade_records:
  634|         log.warning("No trades in backtest — comparison will be empty")
  635| 
  636|     _COMP_DEFAULTS = {
  637|         "legacy_sl_atr_mult": 1.0, "legacy_tp_atr_mult_breakout": 2.0,
  638|         "legacy_tp_atr_mult_pullback": 1.5, "legacy_tp_atr_mult_reversal": 1.0,
  639|         "legacy_tp_atr_mult_sweep": 1.2, "primary_metric": "expectancy_rr",
  640|         "max_candles_per_trade": 100, "output_path": "results/sl_tp_comparison.json",
  641|     }
  642|     try:
  643|         from config_layer.production_config import get_prod_section
  644|         _prod_comp = get_prod_section("sl_tp_comparison")
  645|     except (RuntimeError, KeyError):
  646|         log.warning("'sl_tp_comparison' section not in prod config — using built-in defaults")
  647|         _prod_comp = {}
  648|     comp_cfg = {**_COMP_DEFAULTS, **_prod_comp, **(cfg_override or {})}
  649|     comp_cfg.pop("_comment", None)
  650| 
  651|     candles    = SLTPComparator.load_candles_from_csv(csv_path)
  652|     comparator = SLTPComparator(comp_cfg)
  653|     report     = comparator.compare(trade_records, candles)
  654| 
  655|     if output_path or comp_cfg.get("output_path"):
  656|         report.save_json(output_path or comp_cfg["output_path"])
  657| 
  658|     return report

### analytics.sl_tp_comparator:_load_trades_from_csv  (src/analytics/sl_tp_comparator.py:532-586)
  532| def _load_trades_from_csv(path: str) -> list[dict]:
  533|     """
  534|     Read the trades CSV written by BacktestRunner's ReportWriter and reconstruct
  535|     dicts that compare() can consume.
  536| 
  537|     Remaps CSV column names → TradeRecord field names:
  538|         entry_fill  → entry_price_fill
  539|         entry_raw   → entry_price_raw
  540|         sl          → sl_price
  541|         tp1         → tp1_price
  542|         tp2         → tp2_price
  543|         candle_idx  → candle_open
  544| 
  545|     Any column whose name appears in CANONICAL_FEATURES is grouped under a nested
  546|     "features" dict (so compare()._vol_score / _intent_score etc. find their keys).
  547|     """
  548|     import csv as _csv
  549|     try:
  550|         from features.feature_schema import CANONICAL_FEATURES
  551|         _feat_set: set[str] = set(CANONICAL_FEATURES)
  552|     except Exception:
  553|         _feat_set = set()
  554| 
  555|     _col_map = {
  556|         "entry_fill": "entry_price_fill",
  557|         "entry_raw":  "entry_price_raw",
  558|         "sl":         "sl_price",
  559|         "tp1":        "tp1_price",
  560|         "tp2":        "tp2_price",
  561|         "candle_idx": "candle_open",
  562|     }
  563| 
  564|     result: list[dict] = []
  565|     try:
  566|         with open(path, newline="", encoding="utf-8") as f:
  567|             for row in _csv.DictReader(f):
  568|                 rec: dict      = {}
  569|                 features: dict = {}
  570|                 for k, v in row.items():
  571|                     if k in _feat_set:
  572|                         try:
  573|                             features[k] = float(v)
  574|                         except (ValueError, TypeError):
  575|                             features[k] = 0.0
  576|                     else:
  577|                         mapped_k = _col_map.get(k, k)
  578|                         # Normalise BacktestRunner exit reasons → comparator names
  579|                         if mapped_k == "exit_reason":
  580|                             v = "SL" if v == "STOPPED" else ("TIMEOUT" if v == "RESET_CLOSE" else v)
  581|                         rec[mapped_k] = v
  582|                 rec["features"] = features
  583|                 result.append(rec)
  584|     except FileNotFoundError:
  585|         log.warning("Trades CSV not found at %s — no trade records loaded", path)
  586|     return result

### analytics.sl_tp_comparator:SLTPComparator.load_candles_from_csv  (src/analytics/sl_tp_comparator.py:492-525)
  492|     def load_candles_from_csv(csv_path: str) -> list[dict]:
  493|         """
  494|         Load candle data from CSV into list of dicts.
  495|         Expects columns: timestamp (or datetime), open, high, low, close.
  496|         Same loading logic as BacktestRunner._read_csv.
  497|         """
  498|         import csv as _csv
  499|         import io as _io
  500| 
  501|         from data_ingestion.corpus_store import load as _corpus_load   # CH-corpus-ssot
  502|         candles = []
  503|         require_reviewed_clock(csv_path)   # Phase 3: declared + reviewed clock (ohlcv_schema)
  504|         with _io.StringIO(_corpus_load(csv_path, sequence_check=False).text, newline="") as f:
  505|             reader = _csv.DictReader(f)
  506|             # Enforce the full six-column dataset contract even though this
  507|             # comparator only consumes timestamp + OHLC.
  508|             resolved = resolve_ohlcv_headers(reader.fieldnames or [])
  509|             require_ohlcv_columns(
  510|                 resolved.keys(), source=f"Historical dataset {csv_path}"
  511|             )
  512|             ts_key, o_key, h_key, l_key, c_key = (
  513|                 resolved["timestamp"], resolved["open"], resolved["high"],
  514|                 resolved["low"], resolved["close"],
  515|             )
  516|             for row in reader:
  517|                 candles.append({
  518|                     "timestamp": row[ts_key],
  519|                     "open":  float(row[o_key]),
  520|                     "high":  float(row[h_key]),
  521|                     "low":   float(row[l_key]),
  522|                     "close": float(row[c_key]),
  523|                 })
  524|         log.info("Loaded %d candles from %s", len(candles), csv_path)
  525|         return candles

### analytics.sl_tp_comparator:SLTPComparator.__init__  (src/analytics/sl_tp_comparator.py:322-328)
  322|     def __init__(self, cfg: dict) -> None:
  323|         """
  324|         cfg: contents of the "sl_tp_comparison" config section.
  325|         """
  326|         self._cfg            = cfg
  327|         self._max_candles    = int(require(cfg, "max_candles_per_trade", section_name="analytics", consumer="sl_tp_comparator"))
  328|         self._primary_metric = str(require(cfg, "primary_metric", section_name="analytics", consumer="sl_tp_comparator"))

### analytics.sl_tp_comparator:SLTPComparator.compare  (src/analytics/sl_tp_comparator.py:337-443)
  337|     def compare(
  338|         self,
  339|         trade_records: list,
  340|         candles: list[dict],
  341|     ) -> ComparisonReport:
  342|         """
  343|         Parameters
  344|         ----------
  345|         trade_records : list of TradeRecord (from BacktestRunner or a saved JSON list)
  346|         candles       : full ordered candle list as dicts with keys
  347|                         {"high", "low", "close", "open", "timestamp"}.
  348|                         Must be the same series as the original backtest.
  349| 
  350|         Returns
  351|         -------
  352|         ComparisonReport
  353|         """
  354|         if not trade_records:
  355|             log.warning("SLTPComparator: no trade records provided — empty report")
  356|             return ComparisonReport(trades_compared=0, primary_metric=self._primary_metric)
  357| 
  358|         crt_results:    list[dict] = []
  359|         legacy_results: list[dict] = []
  360|         per_trade:      list[dict] = []
  361| 
  362|         for rec in trade_records:
  363|             # Support both dataclass TradeRecord and plain dict (from saved JSON)
  364|             tr = rec if isinstance(rec, dict) else self._record_to_dict(rec)
  365| 
  366|             entry_fill = float(tr.get("entry_price_fill") or tr.get("entry_price_raw", 0.0))
  367|             direction  = 1 if str(tr.get("direction", "LONG")).upper() == "LONG" else -1
  368|             features   = tr.get("features", {})
  369|             atr        = float(features.get("atr", tr.get("live_atr", 1.0)) or 1.0)
  370| 
  371|             # -- CRT result: directly from TradeRecord (no re-simulation) ------
  372|             crt_exit_rr  = float(tr.get("pnl_rr_net") or tr.get("pnl_rr_raw", 0.0))
  373|             crt_exit_rsn = str(tr.get("exit_reason", "UNKNOWN"))
  374|             crt_candles  = int(tr.get("candle_close", 0)) - int(tr.get("candle_open", 0))
  375|             sl_crt       = float(tr.get("sl_price", tr.get("sl", 0.0)))
  376|             sl_dist_crt_atr = abs(entry_fill - sl_crt) / atr if atr > 0 else 0.0
  377| 
  378|             crt_row = {
  379|                 "exit_reason":   crt_exit_rsn,
  380|                 "realized_rr":   crt_exit_rr,
  381|                 "candles_held":  max(0, crt_candles),
  382|                 "sl_dist_atr":   round(sl_dist_crt_atr, 4),
  383|                 "entry":         entry_fill,
  384|             }
  385| 
  386|             # -- Legacy result: re-compute levels, then simulate forward -------
  387|             legacy_levels = compute_legacy_levels(entry_fill, direction, features, self._cfg)
  388|             sl_leg   = legacy_levels["sl"]
  389|             tp1_leg  = legacy_levels["tp1"]
  390|             tp2_leg  = legacy_levels["tp2"]
  391|             sl_dist_leg_atr = abs(entry_fill - sl_leg) / atr if atr > 0 else 0.0
  392| 
  393|             candle_open = int(tr.get("candle_open", 0))
  394|             forward     = candles[candle_open + 1 : candle_open + 1 + self._max_candles]
  395|             leg_exit    = simulate_exit(
  396|                 entry_fill, direction, sl_leg, tp1_leg, tp2_leg,
  397|                 forward, self._max_candles,
  398|             )
  399|             leg_exit["sl_dist_atr"] = round(sl_dist_leg_atr, 4)
  400|             leg_exit["entry"]       = entry_fill
  401| 
  402|             crt_results.append(crt_row)
  403|             legacy_results.append(leg_exit)
  404| 
  405|             per_trade.append({
  406|                 "trade_id":      tr.get("trade_id", "?"),
  407|                 "direction":     "LONG" if direction == 1 else "SHORT",
  408|                 "intent":        legacy_levels["intent"],
  409|                 "entry_fill":    round(entry_fill, 6),
  410|                 "crt": {
  411|                     "sl":         round(sl_crt, 6),
  412|                     "tp1":        round(float(tr.get("tp1_price") or tr.get("tp1", 0)), 6),
  413|                     "tp2":        round(float(tr.get("tp2_price") or tr.get("tp2", 0)), 6),
  414|                     "sl_dist_atr":round(sl_dist_crt_atr, 4),
  415|                     "exit_reason":crt_exit_rsn,
  416|                     "realized_rr":round(crt_exit_rr, 4),
  417|                 },
  418|                 "legacy": {
  419|                     "sl":          round(sl_leg, 6),
  420|                     "tp1":         round(tp1_leg, 6),
  421|                     "tp2":         round(tp2_leg, 6),
  422|                     "sl_dist_atr": round(sl_dist_leg_atr, 4),
  423|                     "exit_reason": leg_exit["exit_reason"],
  424|                     "realized_rr": round(leg_exit["realized_rr"], 4),
  425|                     "planned_rr":  round(legacy_levels["rr"], 4),
  426|                 },
  427|             })
  428| 
  429|         agg_crt    = _aggregate_variant_results(crt_results)
  430|         agg_legacy = _aggregate_variant_results(legacy_results)
  431| 
  432|         winner, delta, recommendation = self._determine_winner(agg_crt, agg_legacy)
  433| 
  434|         return ComparisonReport(
  435|             trades_compared  = len(trade_records),
  436|             primary_metric   = self._primary_metric,
  437|             crt              = agg_crt,
  438|             legacy           = agg_legacy,
  439|             winner           = winner,
  440|             winner_delta     = delta,
  441|             recommendation   = recommendation,
  442|             per_trade        = per_trade,
  443|         )

### analytics.sl_tp_comparator:SLTPComparator._record_to_dict  (src/analytics/sl_tp_comparator.py:481-487)
  481|     def _record_to_dict(tr: Any) -> dict:
  482|         """Convert a dataclass TradeRecord to a plain dict."""
  483|         try:
  484|             from dataclasses import asdict as _asdict
  485|             return _asdict(tr)
  486|         except Exception:
  487|             return vars(tr) if hasattr(tr, "__dict__") else {}

### analytics.sl_tp_comparator:compute_legacy_levels  (src/analytics/sl_tp_comparator.py:111-147)
  111| def compute_legacy_levels(
  112|     entry: float,
  113|     direction: int,   # 1=LONG, -1=SHORT
  114|     features: dict,
  115|     cfg: dict,
  116| ) -> dict[str, float]:
  117|     """
  118|     Old ExecutionPlanner formula:
  119|         sl  = close ± legacy_sl_atr_mult × ATR
  120|         tp1 = entry ± tp_atr_mult × ATR  (intent-specific)
  121|         tp2 = entry ± tp_atr_mult × 2 × ATR
  122| 
  123|     Returns {"sl", "tp1", "tp2", "risk_dist", "rr"}.
  124|     rr is the PLANNED RR (tp1 distance / sl distance), not always 1.0.
  125|     """
  126|     close        = float(features.get("close", entry))
  127|     atr          = float(features.get("atr", 0.0))
  128|     intent       = derive_intent_from_features(features, direction)
  129|     sl_mult      = float(require(cfg, "legacy_sl_atr_mult", section_name="analytics", consumer="sl_tp_comparator"))
  130|     tp_mult_key  = _DEFAULT_LEGACY_TP_MULTS.get(intent, "legacy_tp_atr_mult_breakout")
  131|     tp_mult      = float(cfg.get(tp_mult_key, 2.0))
  132| 
  133|     sl = close - sl_mult * atr if direction == 1 else close + sl_mult * atr
  134|     tp1 = entry + direction * tp_mult * atr
  135|     tp2 = entry + direction * tp_mult * 2.0 * atr
  136| 
  137|     risk_dist = abs(entry - sl)
  138|     rr = abs(tp1 - entry) / risk_dist if risk_dist > 0 else 0.0
  139| 
  140|     return {
  141|         "sl":        sl,
  142|         "tp1":       tp1,
  143|         "tp2":       tp2,
  144|         "risk_dist": risk_dist,
  145|         "rr":        rr,
  146|         "intent":    intent,
  147|     }
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- analytics.sl_tp_comparator:ComparisonReport.save_json  src/analytics/sl_tp_comparator.py:299  `def save_json(self, path: str) -> None:`
- data_ingestion.ohlcv_schema:require_reviewed_clock  src/data_ingestion/ohlcv_schema.py:195  `def require_reviewed_clock(path, *, dataset: Optional[dict] = None):`  - Phase-3 gate — raise `ClockProvenanceError` unless `path` has a reviewed clock record that
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- data_ingestion.ohlcv_schema:resolve_ohlcv_headers  src/data_ingestion/ohlcv_schema.py:223  `def resolve_ohlcv_headers(fieldnames: Iterable[str]) -> dict:`  - Map each canonical OHLCV field to the actual header present in `fieldnames`
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- analytics.sl_tp_comparator:simulate_exit  src/analytics/sl_tp_comparator.py:150  `def simulate_exit(`  - Simulate trade exit by walking forward candles.
- analytics.sl_tp_comparator:_aggregate_variant_results  src/analytics/sl_tp_comparator.py:213  `def _aggregate_variant_results(results: list[dict]) -> dict[str, Any]:`  - Compute aggregate metrics from a list of simulate_exit() results
- analytics.sl_tp_comparator:SLTPComparator._determine_winner  src/analytics/sl_tp_comparator.py:447  `def _determine_winner(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.print_summary[2], ?.stream[2]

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

