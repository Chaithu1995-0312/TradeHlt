
============================== PACKET B-0062 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0062 (tier B) - root governance.orchestrator:main
- Intended behaviour (spec):
  [governance.orchestrator] (authority: src/governance/orchestrator.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - governance/orchestrator.py ════════════════════════════════════════════════════════════════════════════ GovernanceOrchestrator — full 4-step governance loop.
  - Replaces the pseudocode outline in the deleted exectue_governance_scripts.py.
  - Pipeline ──────── Step 1 ReflectionBuffer.load_and_merge() Joins collector.jsonl (decisions) with trades CSV (outcomes). Step 2 ReflectionBuffer.generate_prompt_payload() Analyses feature divergence between wins/losses → meta_prompt.txt Step 3 MetaGovernorExecutor.run_inference() Runs BitNet LLM on the prompt → raw config patch JSON. MetaGovernorExecutor.extract_and_validate_config() Parses and validates the patch (requires fusion_min_score key). MetaGovernorExecutor.log_governance_event() Appends event to governance_audit.jsonl. Step 4 ShadowPromotionGate.stage_candidate() Writes candidate.js
  - CLI ─── python src/governance/orchestrator.py \ --collector-log logs/collector.jsonl \ --trades-csv results/AUDUSD_trades.csv \ --baseline-pnl 5.23
  - Optional overrides: --active-config configs/production/v1_multi_2026_03.json --bitnet-bin ./bitnet/bin/main --model-path ./models/bitnet_b1_58_70b.gguf --audit-log logs/governance_audit.jsonl --prompt-path logs/meta_prompt.txt
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args -> GovernanceOrchestrator.__init__ -> MetaGovernorExecutor.__init__
- Called from: agent.modes.governance_mode:_governance_run_loop, agent.modes.governance_mode:_meta_governor_dry_run

CODE (only these functions are under review; STUBS are context only)
### governance.orchestrator:main  (src/governance/orchestrator.py:254-286)
  254| def main(argv=None):
  255|     args = _parse_args(argv)
  256| 
  257|     if args.compressed_summary:
  258|         if args.collector_log or args.trades_csv:
  259|             sys.stderr.write(
  260|                 "orchestrator: --compressed-summary is mutually exclusive with "
  261|                 "--collector-log/--trades-csv.\n"
  262|             )
  263|             sys.exit(2)
  264|     else:
  265|         if not (args.collector_log and args.trades_csv):
  266|             sys.stderr.write(
  267|                 "orchestrator: provide either --compressed-summary OR "
  268|                 "both --collector-log and --trades-csv.\n"
  269|             )
  270|             sys.exit(2)
  271| 
  272|     orchestrator = GovernanceOrchestrator(
  273|         active_config_path=args.active_config,
  274|         bitnet_bin=args.bitnet_bin,
  275|         model_path=args.model_path,
  276|         audit_log_path=args.audit_log,
  277|         prompt_path=args.prompt_path,
  278|     )
  279|     result = orchestrator.run(
  280|         collector_log=args.collector_log,
  281|         trades_csv=args.trades_csv,
  282|         baseline_pnl=args.baseline_pnl,
  283|         compressed_summary_path=args.compressed_summary,
  284|     )
  285|     print(json.dumps(result, indent=2))
  286|     sys.exit(0 if result["promoted"] else 1)

### governance.orchestrator:_parse_args  (src/governance/orchestrator.py:223-251)
  223| def _parse_args(argv=None):
  224|     p = argparse.ArgumentParser(
  225|         description="Run the full CRT governance loop: "
  226|                     "Reflection → MetaGovernor → ShadowGate → Promotion",
  227|     )
  228|     p.add_argument("--collector-log",
  229|                    help="Path to Collector JSONL output (logs/collector.jsonl). "
  230|                         "Mutually exclusive with --compressed-summary.")
  231|     p.add_argument("--trades-csv",
  232|                    help="Path to backtest trades CSV with pnl_rr_net column. "
  233|                         "Mutually exclusive with --compressed-summary.")
  234|     p.add_argument("--compressed-summary",
  235|                    help="Pre-computed summary JSON from "
  236|                         "scripts/analysis/compress_logs_for_llm.py. When set, "
  237|                         "raw-log parsing is bypassed.")
  238|     p.add_argument("--baseline-pnl",   required=True, type=float,
  239|                    help="PnL of active production config (promotion threshold)")
  240|     p.add_argument("--active-config",
  241|                    default="configs/production/v1_multi_2026_03.json",
  242|                    help="Active production config JSON path")
  243|     p.add_argument("--bitnet-bin",     default="./bitnet/bin/main",
  244|                    help="BitNet inference binary path")
  245|     p.add_argument("--model-path",     default="./models/bitnet_b1_58_70b.gguf",
  246|                    help="BitNet model weights path")
  247|     p.add_argument("--audit-log",      default="logs/governance_audit.jsonl",
  248|                    help="Governance audit log path")
  249|     p.add_argument("--prompt-path",    default="logs/meta_prompt.txt",
  250|                    help="Path where meta_prompt.txt is written/read")
  251|     return p.parse_args(argv)

### governance.orchestrator:GovernanceOrchestrator.__init__  (src/governance/orchestrator.py:74-90)
   74|     def __init__(
   75|         self,
   76|         active_config_path: str = "configs/production/v1_multi_2026_03.json",
   77|         bitnet_bin: str = "./bitnet/bin/main",
   78|         model_path: str = "./models/bitnet_b1_58_70b.gguf",
   79|         audit_log_path: str = "logs/governance_audit.jsonl",
   80|         prompt_path: str = "logs/meta_prompt.txt",
   81|     ) -> None:
   82|         self.prompt_path = prompt_path
   83|         self.executor = MetaGovernorExecutor(
   84|             bitnet_bin=bitnet_bin,
   85|             model_path=model_path,
   86|             audit_log_path=audit_log_path,
   87|         )
   88|         self.shadow_gate = ShadowPromotionGate(
   89|             active_config_path=active_config_path,
   90|         )

### governance.bitnet_governance_executor:MetaGovernorExecutor.__init__  (src/governance/bitnet_governance_executor.py:8-16)
    8|     def __init__(
    9|         self,
   10|         bitnet_bin="./bitnet/bin/main",
   11|         model_path="./models/bitnet_b1_58_70b.gguf",
   12|         audit_log_path="logs/governance_audit.jsonl",
   13|     ):
   14|         self.bitnet_bin = bitnet_bin
   15|         self.model_path = model_path
   16|         self.audit_log_path = audit_log_path
STUBS (callees outside this flow - signature + first docstring line only)
- governance.shadow_promotion_gate:ShadowPromotionGate.__init__  src/governance/shadow_promotion_gate.py:55  `def __init__(`  - Parameters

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


============================== PACKET B-0063 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0063 (tier B) - root governance.portfolio_validation:PortfolioAnalytics.score_distribution
- Intended behaviour (spec):
  [governance.portfolio_validation] (authority: src/governance/portfolio_validation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ╔══════════════════════════════════════════════════════════════════════╗ ║ CRT ENGINE — PORTFOLIO VALIDATION v1.0 ║ ║ Multi-market edge universality test ║ ║ ║ ║ Question: Is CRT + Gaussian a pattern or a law of markets? ║ ╚══════════════════════════════════════════════════════════════════════╝
  - Usage: python portfolio_validation.py python portfolio_validation.py --output results/portfolio
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PortfolioAnalytics.score_distribution
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### governance.portfolio_validation:PortfolioAnalytics.score_distribution  (src/governance/portfolio_validation.py:186-211)
  186|     def score_distribution(self) -> dict:
  187|         """Win rate by Gaussian score bucket — the key edge validation metric."""
  188|         buckets = {
  189|             "0.0-0.2": [], "0.2-0.4": [],
  190|             "0.4-0.6": [], "0.6-0.8": [], "0.8-1.0": [],
  191|         }
  192|         thresholds = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.0)]
  193| 
  194|         for t in self.trades:
  195|             s = t.ema_momentum_kernel_score
  196|             for label, (lo, hi) in zip(buckets.keys(), thresholds):
  197|                 if lo <= s < hi:
  198|                     buckets[label].append(t)
  199|                     break
  200| 
  201|         result = {}
  202|         for label, trades in buckets.items():
  203|             if not trades:
  204|                 continue
  205|             wins = sum(1 for t in trades if t.is_winner)
  206|             result[label] = {
  207|                 "trades":   len(trades),
  208|                 "win_rate": round(wins / len(trades), 4),
  209|                 "avg_rr":   round(sum(t.pnl_rr_net for t in trades) / len(trades), 4),
  210|             }
  211|         return result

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


============================== PACKET B-0064 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0064 (tier B) - root governance.portfolio_validation:main
- Intended behaviour (spec):
  [governance.portfolio_validation] (authority: src/governance/portfolio_validation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ╔══════════════════════════════════════════════════════════════════════╗ ║ CRT ENGINE — PORTFOLIO VALIDATION v1.0 ║ ║ Multi-market edge universality test ║ ║ ║ ║ Question: Is CRT + Gaussian a pattern or a law of markets? ║ ╚══════════════════════════════════════════════════════════════════════╝
  - Usage: python portfolio_validation.py python portfolio_validation.py --output results/portfolio
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PortfolioAnalytics.gaussian_correlation -> PortfolioAnalytics.score_outcome_rr_correlation [i] -> PortfolioAnalytics.session_breakdown [i] -> PortfolioAnalytics.rejection_breakdown [i] -> PortfolioAnalytics.universality_verdict [i] -> PortfolioAnalytics.aggregate
- Called from: governance.portfolio_validation:print_portfolio_report
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### governance.portfolio_validation:PortfolioAnalytics.gaussian_correlation  (src/governance/portfolio_validation.py:213-227)
  213|     def gaussian_correlation(self) -> float:
  214|         """Pearson correlation: ema_momentum_kernel_score vs binary win/loss outcome."""
  215|         scored = [(t.ema_momentum_kernel_score, 1.0 if t.is_winner else 0.0)
  216|                   for t in self.trades if t.ema_momentum_kernel_score > 0]
  217|         if len(scored) < 5:
  218|             return float("nan")
  219| 
  220|         scores   = [s for s, _ in scored]
  221|         outcomes = [o for _, o in scored]
  222|         n        = len(scores)
  223|         ms, mo   = sum(scores) / n, sum(outcomes) / n
  224|         cov      = sum((s - ms) * (o - mo) for s, o in zip(scores, outcomes)) / n
  225|         ss       = math.sqrt(sum((s - ms)**2 for s in scores) / n)
  226|         so       = math.sqrt(sum((o - mo)**2 for o in outcomes) / n)
  227|         return round(cov / (ss * so), 4) if ss > 0 and so > 0 else 0.0

### governance.portfolio_validation:PortfolioAnalytics.score_outcome_rr_correlation  (src/governance/portfolio_validation.py:229-243)
  229|     def score_outcome_rr_correlation(self) -> float:
  230|         """Pearson correlation: ema_momentum_kernel_score vs actual RR (continuous, not binary)."""
  231|         scored = [(t.ema_momentum_kernel_score, t.pnl_rr_net)
  232|                   for t in self.trades if t.ema_momentum_kernel_score > 0]
  233|         if len(scored) < 5:
  234|             return float("nan")
  235| 
  236|         scores   = [s for s, _ in scored]
  237|         outcomes = [o for _, o in scored]
  238|         n        = len(scores)
  239|         ms, mo   = sum(scores) / n, sum(outcomes) / n
  240|         cov      = sum((s - ms) * (o - mo) for s, o in zip(scores, outcomes)) / n
  241|         ss       = math.sqrt(sum((s - ms)**2 for s in scores) / n)
  242|         so       = math.sqrt(sum((o - mo)**2 for o in outcomes) / n)
  243|         return round(cov / (ss * so), 4) if ss > 0 and so > 0 else 0.0

### governance.portfolio_validation:PortfolioAnalytics.session_breakdown  (src/governance/portfolio_validation.py:253-266)
  253|     def session_breakdown(self) -> dict:
  254|         groups = defaultdict(list)
  255|         for t in self.trades:
  256|             groups[t.session or "UNKNOWN"].append(t)
  257|         result = {}
  258|         for sess, trades in sorted(groups.items()):
  259|             wins = sum(1 for t in trades if t.is_winner)
  260|             n    = len(trades)
  261|             result[sess] = {
  262|                 "trades":   n,
  263|                 "win_rate": round(wins / n, 4) if n else 0.0,
  264|                 "pnl_rr":  round(sum(t.pnl_rr_net for t in trades), 4),
  265|             }
  266|         return result

### governance.portfolio_validation:PortfolioAnalytics.rejection_breakdown  (src/governance/portfolio_validation.py:245-251)
  245|     def rejection_breakdown(self, all_metrics: list[BacktestMetrics]) -> dict:
  246|         """Aggregate rejection reasons across all instruments."""
  247|         combined = defaultdict(int)
  248|         for m in all_metrics:
  249|             for reason, count in m.rejection_reasons.items():
  250|                 combined[reason] += count
  251|         return dict(sorted(combined.items(), key=lambda x: -x[1]))

### governance.portfolio_validation:PortfolioAnalytics.universality_verdict  (src/governance/portfolio_validation.py:268-305)
  268|     def universality_verdict(self) -> str:
  269|         """
  270|         Applies Jarvis's interpretation framework:
  271|         - Positive EV across ≥2 instruments → Universal candidate
  272|         - Gaussian correlation > +0.15      → Score is predictive
  273|         - Single-instrument dominance        → Curve-fit warning
  274|         """
  275|         instr = self.instrument_breakdown()
  276|         profitable = sum(1 for v in instr.values() if v["total_pnl_rr"] > 0)
  277|         corr       = self.gaussian_correlation()
  278|         agg        = self.aggregate()
  279|         ev         = agg.get("expectancy_rr", 0)
  280| 
  281|         reasons = []
  282| 
  283|         if profitable >= 2 and ev > 0.10:
  284|             reasons.append("✅ Positive EV across ≥2 instruments")
  285|         elif profitable == 1:
  286|             reasons.append("⚠️  Only 1 profitable instrument — possible curve-fit")
  287|         else:
  288|             reasons.append("❌ No profitable instruments")
  289| 
  290|         if isinstance(corr, float) and not math.isnan(corr):
  291|             if corr > 0.15:
  292|                 reasons.append(f"✅ Gaussian correlation = {corr:.3f} — score is predictive")
  293|             elif corr > 0:
  294|                 reasons.append(f"⚠️  Weak correlation = {corr:.3f} — score marginally predictive")
  295|             else:
  296|                 reasons.append(f"❌ Negative correlation = {corr:.3f} — model needs recalibration")
  297|         else:
  298|             reasons.append("⚠️  Insufficient scored trades for correlation (<5)")
  299| 
  300|         if agg.get("total_trades", 0) < 15:
  301|             reasons.append(f"⚠️  Sample too small ({agg['total_trades']} trades) — add more instruments/data")
  302|         else:
  303|             reasons.append(f"✅ Sample size = {agg['total_trades']} trades")
  304| 
  305|         return "\n  ".join(reasons)

### governance.portfolio_validation:PortfolioAnalytics.aggregate  (src/governance/portfolio_validation.py:116-163)
  116|     def aggregate(self) -> dict:
  117|         t = self.trades
  118|         if not t:
  119|             return {"total_trades": 0}
  120| 
  121|         wins   = [x for x in t if x.is_winner]
  122|         losses = [x for x in t if not x.is_winner]
  123|         rr_series = [x.pnl_rr_net for x in t]
  124| 
  125|         total_r    = sum(rr_series)
  126|         avg_rr     = total_r / len(t)
  127|         gross_win  = sum(x.pnl_rr_net for x in wins)
  128|         gross_loss = abs(sum(x.pnl_rr_net for x in losses))
  129|         pf         = gross_win / gross_loss if gross_loss > 0 else float("inf")
  130| 
  131|         avg_win  = gross_win  / len(wins)   if wins   else 0.0
  132|         avg_loss = -gross_loss / len(losses) if losses else 0.0
  133|         wr       = len(wins) / len(t)
  134|         expectancy = avg_win * wr - avg_loss * (1 - wr)
  135| 
  136|         # Per-trade Sharpe
  137|         if len(rr_series) >= 2:
  138|             mean = sum(rr_series) / len(rr_series)
  139|             var  = sum((r - mean)**2 for r in rr_series) / len(rr_series)
  140|             sharpe = mean / math.sqrt(var) if var > 0 else 0.0
  141|         else:
  142|             sharpe = 0.0
  143| 
  144|         # Max drawdown (R-curve)
  145|         eq = peak = dd = 0.0
  146|         for r in rr_series:
  147|             eq += r
  148|             peak = max(peak, eq)
  149|             dd = max(dd, peak - eq)
  150| 
  151|         return {
  152|             "total_trades":   len(t),
  153|             "wins":           len(wins),
  154|             "losses":         len(losses),
  155|             "win_rate":       round(wr, 4),
  156|             "avg_rr_net":     round(avg_rr, 4),
  157|             "expectancy_rr":  round(expectancy, 4),
  158|             "total_pnl_rr":   round(total_r, 4),
  159|             "profit_factor":  round(pf if pf != float("inf") else 999.0, 3),
  160|             "sharpe_per_trade": round(sharpe, 4),
  161|             "max_drawdown_rr":  round(dd, 4),
  162|             "avg_trade_duration": round(sum(x.duration_candles for x in t) / len(t), 1),
  163|         }
STUBS (callees outside this flow - signature + first docstring line only)
- governance.portfolio_validation:PortfolioAnalytics.instrument_breakdown  src/governance/portfolio_validation.py:165  `def instrument_breakdown(self) -> dict:`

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


============================== PACKET B-0065 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0065 (tier B) - root governance.portfolio_validation:main
- Intended behaviour (spec):
  [governance.portfolio_validation] (authority: src/governance/portfolio_validation.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ╔══════════════════════════════════════════════════════════════════════╗ ║ CRT ENGINE — PORTFOLIO VALIDATION v1.0 ║ ║ Multi-market edge universality test ║ ║ ║ ║ Question: Is CRT + Gaussian a pattern or a law of markets? ║ ╚══════════════════════════════════════════════════════════════════════╝
  - Usage: python portfolio_validation.py python portfolio_validation.py --output results/portfolio
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _patch_runner_for_journal_access -> _build_trade_record -> run_portfolio -> make_crt_config -> print_portfolio_report -> PortfolioAnalytics.__init__ -> PortfolioAnalytics.instrument_breakdown [i]
- Called from: governance.portfolio_validation:PortfolioAnalytics.universality_verdict
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### governance.portfolio_validation:main  (src/governance/portfolio_validation.py:588-613)
  588| def main():
  589|     ap = argparse.ArgumentParser(description="CRT Portfolio Validation")
  590|     ap.add_argument("--output", default=_DEFAULT_OUTPUT_DIR)
  591|     ap.add_argument("--capital", type=float, default=_DEFAULT_INITIAL_CAPITAL)
  592|     args = ap.parse_args()
  593| 
  594|     print("╔══════════════════════════════════════════════════════════╗")
  595|     print("║  CRT ENGINE — PORTFOLIO VALIDATION                      ║")
  596|     print("║  Testing edge universality across instruments            ║")
  597|     print("╚══════════════════════════════════════════════════════════╝")
  598| 
  599|     _patch_runner_for_journal_access()
  600| 
  601|     print(f"\nInstruments: {[i.name for i in INSTRUMENTS]}")
  602|     print(f"Capital: ${args.capital:,.0f}  |  Config: SHARED (no per-instrument tuning)\n")
  603| 
  604|     all_trades, all_metrics = run_portfolio(
  605|         INSTRUMENTS, args.output, args.capital
  606|     )
  607| 
  608|     if not all_trades:
  609|         print("\n⚠️  No trades generated across any instrument.")
  610|         print("   Check data files and paths in INSTRUMENTS list.")
  611|         return
  612| 
  613|     print_portfolio_report(all_trades, all_metrics, args.output)

### governance.portfolio_validation:_patch_runner_for_journal_access  (src/governance/portfolio_validation.py:494-520)
  494| def _patch_runner_for_journal_access():
  495|     """
  496|     Monkey-patches BacktestRunner.run() to store closed trades on the runner
  497|     instance after completion. Zero changes to business logic.
  498|     """
  499|     original_run = BacktestRunner.run
  500| 
  501|     def patched_run(self, candle_source, total_candles, output_dir="results"):
  502|         # Create a fresh journal capture by wrapping the original
  503|         from backtest_v2 import TradeJournal, SlippageModel, CapitalCurve
  504|         result = original_run(self, candle_source, total_candles, output_dir)
  505|         # Access the journal via the result metrics (trades are in the CSV)
  506|         # We'll read them back from the written CSV for cleanliness
  507|         import csv as _csv
  508|         trades_csv = Path(output_dir) / f"{self.cfg.instrument}_trades.csv"
  509|         self._last_journal_trades = []
  510|         if trades_csv.exists():
  511|             with open(trades_csv, newline="") as f:
  512|                 reader = _csv.DictReader(f)
  513|                 for row in reader:
  514|                     from datetime import datetime
  515|                     from config_layer.state_identity import Direction
  516|                     tr = _build_trade_record(row)
  517|                     self._last_journal_trades.append(tr)
  518|         return result
  519| 
  520|     BacktestRunner.run = patched_run

### governance.portfolio_validation:_build_trade_record  (src/governance/portfolio_validation.py:523-581)
  523| def _build_trade_record(row: dict) -> TradeRecord:
  524|     """Reconstruct a TradeRecord from a CSV row dict."""
  525|     from datetime import datetime
  526| 
  527|     def _dt(s):
  528|         return datetime.fromisoformat(s) if s else None
  529| 
  530|     def _f(k, default=0.0):
  531|         try: return float(row.get(k, default))
  532|         except: return default
  533| 
  534|     def _i(k, default=0):
  535|         try: return int(row.get(k, default))
  536|         except: return default
  537| 
  538|     return TradeRecord(
  539|         trade_id          = row.get("trade_id", ""),
  540|         instrument        = row.get("instrument", ""),
  541|         direction         = row.get("direction", ""),
  542|         entry_price_raw   = _f("entry_raw"),
  543|         sl_price          = _f("sl"),
  544|         tp1_price         = _f("tp1"),
  545|         tp2_price         = _f("tp2"),
  546|         entry_price_fill  = _f("entry_fill"),
  547|         exit_price_fill   = _f("exit_fill"),
  548|         exit_reason       = row.get("exit_reason", ""),
  549|         opened_at         = _dt(row.get("opened_at", "")),
  550|         closed_at         = _dt(row.get("closed_at", "")),
  551|         candle_open       = _i("candle_open") if "candle_open" in row else 0,
  552|         candle_close      = _i("candle_close") if "candle_close" in row else 0,
  553|         pnl_pips_raw      = _f("pnl_pips_raw"),
  554|         pnl_pips_net      = _f("pnl_pips_net"),
  555|         pnl_rr_raw        = _f("pnl_rr_raw"),
  556|         pnl_rr_net        = _f("pnl_rr_net"),
  557|         slippage_pips     = _f("slippage_pips"),
  558|         spread_pips       = _f("spread_pips"),
  559|         capital_before    = _f("capital_before"),
  560|         capital_after     = _f("capital_after"),
  561|         position_size     = _f("position_size"),
  562|         risk_score        = _f("risk_score"),
  563|         risk_pct          = _f("risk_pct") if "risk_pct" in row else 0.01,
  564|         ema_momentum_kernel_score    = _f("ema_momentum_kernel_score"),
  565|         gaussian_p_win    = _f("gaussian_p_win"),
  566|         score_retest      = _f("score_retest"),
  567|         score_body        = _f("score_body"),
  568|         score_disp        = _f("score_disp"),
  569|         score_time        = _f("score_time"),
  570|         retest_depth      = _f("feat_retest_depth"),
  571|         body_ratio_feat   = _f("feat_body_ratio"),
  572|         disp_str_feat     = _f("feat_disp_str"),
  573|         session           = row.get("session", ""),
  574|         regime            = row.get("regime", ""),
  575|         dynamic_threshold = _f("dynamic_threshold"),
  576|         risk_multiplier   = _f("risk_multiplier"),
  577|         week_of_year      = _i("week_of_year") if "week_of_year" in row else 0,
  578|         day_of_week       = _i("day_of_week"),
  579|         hour_of_day       = _i("hour_of_day"),
  580|         htf_id            = row.get("htf_id", ""),
  581|     )

### governance.portfolio_validation:run_portfolio  (src/governance/portfolio_validation.py:312-386)
  312| def run_portfolio(
  313|     instruments: list[InstrumentConfig],
  314|     output_dir: str = _DEFAULT_OUTPUT_DIR,
  315|     initial_capital: float = _DEFAULT_INITIAL_CAPITAL,
  316| ) -> tuple[list[TradeRecord], list[BacktestMetrics]]:
  317|     """
  318|     Run backtest on each instrument. Returns all trades and metrics.
  319|     No instrument-specific parameter tuning — identical config everywhere.
  320|     """
  321|     Path(output_dir).mkdir(parents=True, exist_ok=True)
  322| 
  323|     all_trades:   list[TradeRecord]   = []
  324|     all_metrics:  list[BacktestMetrics] = []
  325|     for instr in instruments:
  326|         if not Path(instr.csv_path).exists():
  327|             print(f"  ⚠️  {instr.name}: data not found at {instr.csv_path} — skipping")
  328|             continue
  329| 
  330|         print(f"\n  ▶ {instr.name} ({instr.csv_path})")
  331| 
  332|         # Per-instrument config — router selects FOREX or CRYPTO profile automatically
  333|         crt_cfg = make_crt_config(instr.name)
  334| 
  335|         cfg = BacktestConfig(
  336|             instrument            = instr.name,
  337|             pip_size              = instr.pip_size,
  338|             htf_candles_per_range = instr.htf_candles,
  339|             warmup_candles        = instr.warmup,
  340|             initial_capital       = initial_capital,
  341|             risk_pct_per_trade    = _DEFAULT_RISK_PCT,
  342|             use_compounding       = True,
  343|             simulated_spread_pct  = instr.spread_pct,
  344|             slippage_enabled      = True,
  345|             slippage_atr_fraction = _DEFAULT_SLIPPAGE_FRACTION,
  346|             slippage_seed         = 42,
  347|             gap_reset_enabled     = True,
  348|             gap_reset_minutes     = 120,
  349|             event_flush_every     = 100,
  350|             crt_config            = crt_cfg,
  351|             cost_model_id         = "",   # EPIC-84: declared explicitly (was the dataclass default)
  352|             cost_model_params_hash = "",
  353|             allow_router_crt_config = False,
  354|             scorer_mode           = "calibrated",
  355|             strategy_id           = "",
  356|             htf_clock_basis       = "count",
  357|             htf_reset_exempt_sweep = False,
  358|             sl_anchor             = "displacement",
  359|             session_window_basis  = "broker_static",
  360|             exchange_session_windows = None,
  361|             target_policy         = "fixed_r",
  362|             trade_ttl_candles     = None,
  363|             decider               = "engine",
  364|             entry_semantics       = "approval_bar_legacy",
  365|             retest_stop_guard     = False,
  366|             timeframe             = "M15",
  367|         )
  368| 
  369|         loader = CandleLoader(instr.csv_path, instr.name)
  370|         runner = BacktestRunner(cfg, csv_path=instr.csv_path)
  371| 
  372|         try:
  373|             m = runner.run(
  374|                 loader.stream(),
  375|                 loader.count(),
  376|                 f"{output_dir}/{instr.name}",
  377|             )
  378|             all_trades.extend(runner._last_journal_trades)
  379|             all_metrics.append(m)
  380|             print(f"    trades={m.approved_trades}  WR={m.win_rate:.0%}  "
  381|                   f"PnL={m.total_pnl_rr_net:+.2f}R  cap=${m.capital_curve['final_capital']:,.0f}")
  382|         except Exception as e:
  383|             print(f"    ERROR: {e}")
  384|             import traceback; traceback.print_exc()
  385| 
  386|     return all_trades, all_metrics

### governance.portfolio_validation:make_crt_config  (src/governance/portfolio_validation.py:79-102)
   79| def make_crt_config(instrument: str) -> "CRTConfig":
   80|     """
   81|     Instrument-aware config factory.
   82| 
   83|     F-057 fix (2026-07-29): bases on the governed production-JSON load
   84|     (load_prod_config_from_registry) instead of the bare router profile, so
   85|     this programmatic path matches what the CLI would build for the same
   86|     instrument. The 5 explicit overrides below are this script's deliberate
   87|     "no instrument-specific tuning — that would be curve-fitting" universality
   88|     test and are still applied last, on top of the governed base.
   89|     """
   90|     from config_layer.production_config import load_prod_config_from_registry, PROD_VERSION
   91|     base = load_prod_config_from_registry(PROD_VERSION, instrument)
   92|     return ConfigBuilder.from_existing(
   93|         instrument,
   94|         base,
   95|         extra_overrides={
   96|             "score_threshold":        0.70,
   97|             "max_sweep_age_candles":  30,
   98|             "score_decay_lambda":     0.05,
   99|             "atr_multiplier_min":     1.2,
  100|             "confirmation_body_min":  0.5,
  101|         },
  102|     )

### governance.portfolio_validation:print_portfolio_report  (src/governance/portfolio_validation.py:393-487)
  393| def print_portfolio_report(
  394|     all_trades: list[TradeRecord],
  395|     all_metrics: list[BacktestMetrics],
  396|     output_dir: str = "results/portfolio",
  397| ) -> dict:
  398|     pa = PortfolioAnalytics(all_trades)
  399| 
  400|     agg    = pa.aggregate()
  401|     instr  = pa.instrument_breakdown()
  402|     sdist  = pa.score_distribution()
  403|     corr   = pa.gaussian_correlation()
  404|     corr_rr= pa.score_outcome_rr_correlation()
  405|     sess   = pa.session_breakdown()
  406|     rejections = pa.rejection_breakdown(all_metrics)
  407|     verdict = pa.universality_verdict()
  408| 
  409|     W = 65
  410|     print()
  411|     print("═" * W)
  412|     print("  CRT ENGINE — PORTFOLIO VALIDATION REPORT")
  413|     print("═" * W)
  414| 
  415|     print(f"""
  416| ── GLOBAL AGGREGATE ──────────────────────────────────────────
  417|   Total instruments run:      {len(all_metrics):>8}
  418|   Total trades:               {agg.get('total_trades', 0):>8}
  419|   Win rate:                   {agg.get('win_rate', 0):>8.1%}
  420|   Avg RR (net):               {agg.get('avg_rr_net', 0):>+8.3f}R
  421|   Expectancy per trade:       {agg.get('expectancy_rr', 0):>+8.3f}R
  422|   Total PnL:                  {agg.get('total_pnl_rr', 0):>+8.2f}R
  423|   Profit factor:              {agg.get('profit_factor', 0):>8.2f}
  424|   Sharpe (per-trade):         {agg.get('sharpe_per_trade', 0):>8.3f}
  425|   Max drawdown:               {agg.get('max_drawdown_rr', 0):>8.2f}R
  426|   Avg trade duration:         {agg.get('avg_trade_duration', 0):>8.1f} candles""")
  427| 
  428|     print("\n── INSTRUMENT BREAKDOWN ──────────────────────────────────────")
  429|     print(f"  {'Instrument':<12} {'Trades':>6}  {'WinRate':>8}  {'TotalPnL':>10}  {'AvgRR':>8}  {'Scored':>6}")
  430|     print(f"  {'-'*12}  {'-'*5}  {'-'*7}  {'-'*9}  {'-'*7}  {'-'*5}")
  431|     for name, stats in instr.items():
  432|         print(f"  {name:<12} {stats['trades']:>6}  {stats['win_rate']:>8.1%}  "
  433|               f"{stats['total_pnl_rr']:>+10.2f}R  {stats['avg_rr']:>+8.3f}R  "
  434|               f"{stats['scored_trades']:>6}")
  435| 
  436|     print("\n── GAUSSIAN SCORE DISTRIBUTION (GLOBAL) ─────────────────────")
  437|     print(f"  {'Bucket':<10} {'Trades':>6}  {'WinRate':>8}  {'AvgRR':>8}")
  438|     print(f"  {'-'*10}  {'-'*5}  {'-'*7}  {'-'*7}")
  439|     for bucket, stats in sorted(sdist.items()):
  440|         wr_flag = " ←" if stats["win_rate"] > 0.55 else ""
  441|         print(f"  {bucket:<10} {stats['trades']:>6}  {stats['win_rate']:>8.1%}  "
  442|               f"{stats['avg_rr']:>+8.3f}R{wr_flag}")
  443| 
  444|     print(f"""
  445| ── GAUSSIAN SCORE PREDICTIVENESS ────────────────────────────
  446|   Score vs win/loss correlation:  {corr:>8.4f}  (>+0.15 = predictive)
  447|   Score vs RR correlation:        {corr_rr:>8.4f}  (continuous outcome)
  448|   Interpretation: {'PREDICTIVE' if isinstance(corr,float) and corr > 0.15 else 'WEAK' if isinstance(corr,float) and corr > 0 else 'INSUFFICIENT DATA'}""")
  449| 
  450|     print("\n── SESSION BREAKDOWN ────────────────────────────────────────")
  451|     for sess_name, stats in sess.items():
  452|         print(f"  {sess_name:<12} {stats['trades']:>4} trades  "
  453|               f"WR={stats['win_rate']:.0%}  PnL={stats['pnl_rr']:>+.2f}R")
  454| 
  455|     if rejections:
  456|         print("\n── REJECTION REASONS (all instruments) ──────────────────────")
  457|         total_rej = sum(rejections.values())
  458|         for reason, count in list(rejections.items())[:6]:
  459|             pct = count / total_rej if total_rej > 0 else 0
  460|             print(f"  {reason:<40} {count:>5}  ({pct:.1%})")
  461| 
  462|     print("\n── UNIVERSALITY VERDICT ──────────────────────────────────────")
  463|     print(f"  {verdict}")
  464|     print()
  465|     print("═" * W)
  466| 
  467|     # Build full results dict
  468|     results = {
  469|         "aggregate":           agg,
  470|         "instrument_breakdown": instr,
  471|         "score_distribution":  sdist,
  472|         "gaussian_correlation": corr,
  473|         "gaussian_corr_rr":    corr_rr,
  474|         "session_breakdown":   sess,
  475|         "rejection_reasons":   rejections,
  476|         "universality_verdict": verdict,
  477|     }
  478| 
  479|     # Write JSON
  480|     out = Path(output_dir) / "portfolio_report.json"
  481|     with open(out, "w") as f:
  482|         # corr may be float nan — convert to None for JSON
  483|         safe = json.dumps(results, default=lambda x: None if (isinstance(x, float) and math.isnan(x)) else x, indent=2)
  484|         f.write(safe)
  485|     print(f"  Report → {out}")
  486| 
  487|     return results

### governance.portfolio_validation:PortfolioAnalytics.instrument_breakdown  (src/governance/portfolio_validation.py:165-184)
  165|     def instrument_breakdown(self) -> dict:
  166|         groups = defaultdict(list)
  167|         for t in self.trades:
  168|             groups[t.instrument].append(t)
  169| 
  170|         result = {}
  171|         for instr, trades in sorted(groups.items()):
  172|             wins   = sum(1 for t in trades if t.is_winner)
  173|             total  = len(trades)
  174|             rr     = sum(t.pnl_rr_net for t in trades)
  175|             scored = [t for t in trades if t.ema_momentum_kernel_score > 0]
  176|             result[instr] = {
  177|                 "trades":        total,
  178|                 "win_rate":      round(wins / total, 4) if total else 0.0,
  179|                 "total_pnl_rr":  round(rr, 4),
  180|                 "avg_rr":        round(rr / total, 4) if total else 0.0,
  181|                 "scored_trades": len(scored),
  182|                 "avg_score":     round(sum(t.ema_momentum_kernel_score for t in scored) / len(scored), 4) if scored else 0.0,
  183|             }
  184|         return result
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- config_layer.config_builder:ConfigBuilder.from_existing  src/config_layer/config_builder.py:129  `def from_existing(`  - Build a config starting from the router base, then layering in all
- governance.portfolio_validation:PortfolioAnalytics.gaussian_correlation  src/governance/portfolio_validation.py:213  `def gaussian_correlation(self) -> float:`  - Pearson correlation: ema_momentum_kernel_score vs binary win/loss outcome.
- governance.portfolio_validation:PortfolioAnalytics.score_outcome_rr_correlation  src/governance/portfolio_validation.py:229  `def score_outcome_rr_correlation(self) -> float:`  - Pearson correlation: ema_momentum_kernel_score vs actual RR (continuous, not binary).
- governance.portfolio_validation:PortfolioAnalytics.session_breakdown  src/governance/portfolio_validation.py:253  `def session_breakdown(self) -> dict:`
- governance.portfolio_validation:PortfolioAnalytics.rejection_breakdown  src/governance/portfolio_validation.py:245  `def rejection_breakdown(self, all_metrics: list[BacktestMetrics]) -> dict:`  - Aggregate rejection reasons across all instruments.
- governance.portfolio_validation:PortfolioAnalytics.universality_verdict  src/governance/portfolio_validation.py:268  `def universality_verdict(self) -> str:`  - Applies Jarvis's interpretation framework:
TRIVIAL (omitted, <= 4 lines): PortfolioAnalytics.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.score_distribution[2], ?.stream[2], _f, runtime.backtest_v2.BacktestConfig, runtime.backtest_v2.TradeRecord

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


============================== PACKET B-0066 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0066 (tier B) - root governance.promotion_manager:PromotionManager.promote_from_report
- Intended behaviour (spec):
  [governance.promotion_manager] (authority: src/governance/promotion_manager.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - promotion_manager.py ═══════════════════════════════════════════════════════════════════════════════ PROMOTION GATE — Human-aware, logged, auditable.
  - Purpose: Moves a validated config from research → production registry. Every promotion (and rejection) is logged. Nothing happens silently.
  - Architecture contract: - ONLY approved ValidationReports (decision == "APPROVE") can be promoted. - Promoted configs are written to production_configs/{version}.json. - promotion_manager.py NEVER directly calls ConfigBuilder or CRTEngine. It only moves approved JSON files and updates the registry index. - Rejected configs are logged with full reasons — user is always informed. - Every registry entry includes a SHA-256 config_hash (Fix 2). - validation_summary includes score_std_dev for drift detection (Fix 5).
  - Workflow: 1. Auto-tuner produces checkpoint_multi.json 2. config_validator.py validates top config → ValidationReport 3. promotion_manager.py promotes approved config to production_configs/
  - Usage: # Promote from a tuner checkpoint (full automated workflow) from promotion_manager import PromotionManager
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PromotionManager.promote_from_report -> PromotionManager._fail -> PromotionManager._execute_promotion -> PromotionManager.promote_from_tuner_checkpoint [i] -> PromotionManager.list_versions [i] -> PromotionManager.load_version [i] -> PromotionManager._compute_config_hash
- Called from: agent.modes.pipeline_mode:_promotion_promote, governance.promotion_manager:PromotionManager._build_registry_entry, scripts.governance.promote_v2:main, scripts.maintenance._promote_v4_bnb_cutover:main, scripts.research.promotion_dryrun:main
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### governance.promotion_manager:PromotionManager.promote_from_report  (src/governance/promotion_manager.py:102-168)
  102|     def promote_from_report(
  103|         report_path: str,
  104|         version: str,
  105|         csv_paths: dict,
  106|         notes: str = "",
  107|     ) -> dict:
  108|         """
  109|         Promote an already-validated config to the production registry.
  110| 
  111|         Parameters
  112|         ----------
  113|         report_path : str
  114|             Path to an approved ValidationReport JSON file.
  115|         version : str
  116|             Production version label, e.g. 'v1_multi_2026_03'.
  117|         csv_paths : dict
  118|             {instrument: csv_path} dict. Re-runs ConfigValidator on the report's
  119|             params before promoting to guard against stale or tampered reports.
  120|         notes : str
  121|             Optional human notes attached to this promotion.
  122| 
  123|         Returns
  124|         -------
  125|         dict
  126|             Promotion result with status and paths.
  127|         """
  128|         report_path = Path(report_path)
  129|         if not report_path.exists():
  130|             return PromotionManager._fail(f"Report not found: {report_path}")
  131| 
  132|         with open(report_path) as f:
  133|             report = json.load(f)
  134| 
  135|         # GAP-4 fix: enforce decision gate — never promote a non-APPROVE report.
  136|         # The original code trusted the JSON on disk without checking this field.
  137|         if report.get("decision") != "APPROVE":
  138|             return PromotionManager._fail(
  139|                 f"Report decision is '{report.get('decision', 'MISSING')}' "
  140|                 f"(path: {report_path}) — only APPROVE reports can be promoted. "
  141|                 f"Re-run validation and check rejection reasons."
  142|             )
  143| 
  144|         # GAP-4 fix: when csv_paths provided, re-run ConfigValidator to confirm
  145|         # the report is still current (not stale from a previous config version).
  146|         params = report.get("params", {})
  147|         if not params:
  148|             return PromotionManager._fail(
  149|                 "Report has no 'params' key — cannot re-validate. "
  150|                 "Promote from tuner checkpoint instead."
  151|             )
  152|         print(f"\n  Re-running ConfigValidator to verify report is current…")
  153|         fresh_report = ConfigValidator.validate(
  154|             params=params,
  155|             csv_paths=csv_paths,
  156|             config_id=f"{version}_re_validate",
  157|         )
  158|         if fresh_report.get("decision") != "APPROVE":
  159|             return PromotionManager._fail(
  160|                 f"Re-validation FAILED — report may be stale or tampered. "
  161|                 f"Original decision: APPROVE. Fresh decision: {fresh_report.get('decision')}. "
  162|                 f"Warnings: {fresh_report.get('warnings', [])}. "
  163|                 f"Re-tune and re-validate before promoting."
  164|             )
  165|         print(f"  Re-validation passed — using fresh metrics for promotion.")
  166|         report = fresh_report  # use freshly validated metrics
  167| 
  168|         return PromotionManager._execute_promotion(report, version, notes)

### governance.promotion_manager:PromotionManager._fail  (src/governance/promotion_manager.py:587-601)
  587|     def _fail(reason: str) -> dict:
  588|         """Log and return a failure result."""
  589|         W = 60
  590|         print(f"\n{'═'*W}")
  591|         print(f"  ❌ PROMOTION FAILED")
  592|         print(f"  Reason: {reason}")
  593|         print(f"{'═'*W}\n")
  594| 
  595|         PromotionManager._log_event({
  596|             "event":     "PROMOTION_FAILED",
  597|             "reason":    reason,
  598|             "timestamp": datetime.now(timezone.utc).isoformat(),
  599|         })
  600| 
  601|         return {"status": "FAILED", "reason": reason}

### governance.promotion_manager:PromotionManager._execute_promotion  (src/governance/promotion_manager.py:353-408)
  353|     def _execute_promotion(report: dict, version: str, notes: str) -> dict:
  354|         """Core promotion logic — writes to registry, logs event."""
  355|         # GAP-4 safety backstop: _execute_promotion should only ever receive
  356|         # APPROVE reports.  promote_from_tuner_checkpoint checks this before
  357|         # calling; promote_from_report now also checks.  This guard catches any
  358|         # direct callers that bypass those entry points.
  359|         if report.get("decision") is not None and report.get("decision") != "APPROVE":
  360|             return PromotionManager._fail(
  361|                 f"_execute_promotion safety gate: report decision='"
  362|                 f"{report.get('decision')}' is not APPROVE — promotion rejected."
  363|             )
  364|         params = report.get("params", {})
  365|         if not params:
  366|             return PromotionManager._fail("Report has no params.")
  367| 
  368|         metrics = report.get("metrics", {})
  369| 
  370|         # ── Fix 5: Compute score_std_dev from per-instrument scores ────────
  371|         per_inst = report.get("per_instrument", {})
  372|         inst_scores = [
  373|             v.get("score", -999.0) for v in per_inst.values()
  374|             if v.get("score", -999.0) > -999.0
  375|         ]
  376|         # [trust-layer F5, 2026-06-10] This is the FULL std-dev of cross-instrument
  377|         # fitness scores, logged as promotion telemetry (`validation_summary`). It is
  378|         # distinct from ConfigValidator's `consistency_penalty` (= half this std, folded
  379|         # into final_score as a penalty) — different role, not a duplicate computation.
  380|         # Field name kept as-is: promotion_log.jsonl schema is load-bearing.
  381|         if len(inst_scores) > 1:
  382|             mean_s = sum(inst_scores) / len(inst_scores)
  383|             variance = sum((s - mean_s) ** 2 for s in inst_scores) / len(inst_scores)
  384|             score_std_dev = round(math.sqrt(variance), 4)
  385|         else:
  386|             score_std_dev = 0.0
  387| 
  388|         validation_summary = {
  389|             "config_id":           report.get("config_id"),
  390|             "final_score":         metrics.get("final_score", 0.0),
  391|             "mean_score":          metrics.get("mean_score", 0.0),
  392|             "consistency_penalty": metrics.get("consistency_penalty", 0.0),
  393|             "score_std_dev":       score_std_dev,
  394|             "total_trades":        metrics.get("total_trades", 0),
  395|             "max_drawdown":        metrics.get("max_drawdown_across", 0.0),
  396|             "instruments":         report.get("instruments_tested", []),
  397|             "per_instrument":      per_inst,
  398|             "warnings":            report.get("warnings", []),
  399|         }
  400| 
  401|         registry_entry = PromotionManager._build_registry_entry(
  402|             params=params,
  403|             version=version,
  404|             validation_summary=validation_summary,
  405|             notes=notes,
  406|             config_id=report.get("config_id", ""),
  407|         )
  408|         return PromotionManager._write_to_registry(registry_entry, version)

### governance.promotion_manager:PromotionManager.promote_from_tuner_checkpoint  (src/governance/promotion_manager.py:171-258)
  171|     def promote_from_tuner_checkpoint(
  172|         checkpoint_path: str,
  173|         version: str,
  174|         csv_paths: dict,
  175|         notes: str = "",
  176|         use_llm: bool = False,
  177|         top_n: int = 1,
  178|     ) -> dict:
  179|         """
  180|         Full automated workflow:
  181|           1. Load best config from tuner checkpoint.
  182|           2. Run validation via ConfigValidator.
  183|           3. Promote if approved; log rejection if not.
  184| 
  185|         Parameters
  186|         ----------
  187|         checkpoint_path : str
  188|             Path to auto_tuner_multi checkpoint JSON
  189|             (e.g. 'results/tuner/checkpoint_multi.json').
  190|         version : str
  191|             Production version label for the promoted config.
  192|         csv_paths : dict
  193|             {instrument: csv_path} for validation backtest.
  194|         notes : str
  195|             Human notes attached to this promotion attempt.
  196|         use_llm : bool
  197|             Whether to use LLM gate in validation scoring.
  198|         top_n : int
  199|             How many top configs to validate (promotes the first that passes).
  200| 
  201|         Returns
  202|         -------
  203|         dict
  204|             Promotion result dict.
  205|         """
  206|         checkpoint_path = Path(checkpoint_path)
  207|         if not checkpoint_path.exists():
  208|             return PromotionManager._fail(f"Checkpoint not found: {checkpoint_path}")
  209| 
  210|         with open(checkpoint_path) as f:
  211|             results = json.load(f)
  212| 
  213|         if not results:
  214|             return PromotionManager._fail("Checkpoint is empty.")
  215| 
  216|         # Sort by score descending, filter valid
  217|         valid = [r for r in results if r.get("score", -999) > -999.0]
  218|         if not valid:
  219|             return PromotionManager._fail("No valid results in checkpoint.")
  220| 
  221|         top_configs = sorted(valid, key=lambda r: r["score"], reverse=True)[:top_n]
  222| 
  223|         print(f"\n{'═'*60}")
  224|         print(f"  PROMOTION MANAGER — Tuner → Production")
  225|         print(f"  Checkpoint: {checkpoint_path}")
  226|         print(f"  Target version: {version}")
  227|         print(f"  Top {top_n} config(s) will be validated.")
  228|         print(f"{'═'*60}")
  229| 
  230|         for i, result in enumerate(top_configs):
  231|             params = result.get("params", {})
  232|             if not params:
  233|                 print(f"  ⚠️  Result #{i+1} has no params — skipping.")
  234|                 continue
  235| 
  236|             print(f"\n  Candidate #{i+1} (tuner score={result['score']:+.4f}):")
  237|             for k, v in params.items():
  238|                 print(f"    {k:<35} = {v}")
  239| 
  240|             # Run validation
  241|             report = ConfigValidator.validate(
  242|                 params=params,
  243|                 csv_paths=csv_paths,
  244|                 config_id=f"{version}_candidate_{i+1}",
  245|                 use_llm=use_llm,
  246|             )
  247| 
  248|             if report.get("decision") == "APPROVE":
  249|                 print(f"\n  ✅ Candidate #{i+1} passed validation — promoting...")
  250|                 result = PromotionManager._execute_promotion(report, version, notes)
  251|                 return result
  252|             else:
  253|                 print(f"\n  ❌ Candidate #{i+1} rejected — trying next...")
  254| 
  255|         return PromotionManager._fail(
  256|             f"None of the top {top_n} configs passed validation. "
  257|             "Review rejection reports in results/validation/rejected/."
  258|         )

### governance.promotion_manager:PromotionManager.list_versions  (src/governance/promotion_manager.py:288-313)
  288|     def list_versions(registry_dir: str = PRODUCTION_REGISTRY_DIR) -> list:
  289|         """List all versions in the production registry."""
  290|         reg = Path(registry_dir)
  291|         if not reg.exists():
  292|             print(f"  Registry dir does not exist: {registry_dir}")
  293|             return []
  294| 
  295|         versions = sorted(reg.glob("*.json"))
  296|         versions = [v for v in versions if v.name != "promotion_log.jsonl"
  297|                     and not v.name.startswith("promotion_log")]
  298| 
  299|         if not versions:
  300|             print(f"  No production configs found in {registry_dir}")
  301|             return []
  302| 
  303|         print(f"\n  Production Registry — {len(versions)} version(s):")
  304|         print(f"  {'─'*50}")
  305|         for vf in versions:
  306|             with open(vf) as f:
  307|                 data = json.load(f)
  308|             h = data.get("config_hash", "⚠️ no-hash")[:12]
  309|             print(f"  {data.get('version','?'):<30}  created={data.get('created_at','?')[:10]}  "
  310|                   f"score={data.get('validation_summary', {}).get('final_score', '?')}  "
  311|                   f"hash={h}...")
  312| 
  313|         return [v.stem for v in versions]

### governance.promotion_manager:PromotionManager.load_version  (src/governance/promotion_manager.py:316-348)
  316|     def load_version(version: str, registry_dir: str = PRODUCTION_REGISTRY_DIR) -> dict:
  317|         """
  318|         Load a production registry entry by version string.
  319| 
  320|         GAP-5 fix: validates the stored SHA-256 config_hash against the
  321|         params dict on every load.  Raises RuntimeError on mismatch — the
  322|         file may have been tampered with after promotion.
  323|         """
  324|         path = Path(registry_dir) / f"{version}.json"
  325|         if not path.exists():
  326|             raise FileNotFoundError(f"Version not found: {path}")
  327|         with open(path) as f:
  328|             data = json.load(f)
  329| 
  330|         # GAP-5 fix: integrity check — recompute hash and compare to stored value
  331|         stored_hash = data.get("config_hash")
  332|         params      = data.get("params")
  333|         if stored_hash and params:
  334|             actual_hash = PromotionManager._compute_config_hash(params)
  335|             if actual_hash != stored_hash:
  336|                 raise RuntimeError(
  337|                     f"Config integrity check FAILED for version '{version}': "
  338|                     f"stored={stored_hash[:16]}… actual={actual_hash[:16]}…. "
  339|                     f"The config file may have been modified after promotion. "
  340|                     f"Re-promote from a validated checkpoint to restore integrity."
  341|                 )
  342|         elif stored_hash and not params:
  343|             print(
  344|                 f"  ⚠️  load_version: version '{version}' has a config_hash but no "
  345|                 f"'params' key — hash not validated (sparse config)."
  346|             )
  347| 
  348|         return data
STUBS (callees outside this flow - signature + first docstring line only)
- governance.promotion_manager:PromotionManager._log_event  src/governance/promotion_manager.py:604  `def _log_event(event: dict) -> None:`  - Append a structured event to the promotion log.
- governance.promotion_manager:PromotionManager._build_registry_entry  src/governance/promotion_manager.py:417  `def _build_registry_entry(`  - Build the JSON structure stored in production_configs/.
- governance.promotion_manager:PromotionManager._write_to_registry  src/governance/promotion_manager.py:484  `def _write_to_registry(entry: dict, version: str) -> dict:`  - Write the promoted config to disk and log the promotion event.
TRIVIAL (omitted, <= 4 lines): PromotionManager._compute_config_hash

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], ?.validate[7]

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


============================== PACKET B-0067 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0067 (tier B) - root governance.promotion_manager:PromotionManager.promote_direct
- Intended behaviour (spec):
  [governance.promotion_manager] (authority: src/governance/promotion_manager.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - promotion_manager.py ═══════════════════════════════════════════════════════════════════════════════ PROMOTION GATE — Human-aware, logged, auditable.
  - Purpose: Moves a validated config from research → production registry. Every promotion (and rejection) is logged. Nothing happens silently.
  - Architecture contract: - ONLY approved ValidationReports (decision == "APPROVE") can be promoted. - Promoted configs are written to production_configs/{version}.json. - promotion_manager.py NEVER directly calls ConfigBuilder or CRTEngine. It only moves approved JSON files and updates the registry index. - Rejected configs are logged with full reasons — user is always informed. - Every registry entry includes a SHA-256 config_hash (Fix 2). - validation_summary includes score_std_dev for drift detection (Fix 5).
  - Workflow: 1. Auto-tuner produces checkpoint_multi.json 2. config_validator.py validates top config → ValidationReport 3. promotion_manager.py promotes approved config to production_configs/
  - Usage: # Promote from a tuner checkpoint (full automated workflow) from promotion_manager import PromotionManager
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PromotionManager.promote_direct -> PromotionManager._build_registry_entry -> PromotionManager._write_to_registry -> PromotionManager._load_full_base_config -> PromotionManager._log_event
- Called from: governance.promotion_manager:PromotionManager._execute_promotion, governance.promotion_manager:PromotionManager._fail, scripts.research.promotion_dryrun:main
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### governance.promotion_manager:PromotionManager.promote_direct  (src/governance/promotion_manager.py:261-285)
  261|     def promote_direct(
  262|         params: dict,
  263|         version: str,
  264|         validation_summary: Optional[dict] = None,
  265|         notes: str = "",
  266|     ) -> dict:
  267|         """
  268|         Directly promote a manually-specified params dict to the registry.
  269|         Use this when you have already validated params externally.
  270| 
  271|         WARNING: This bypasses ConfigValidator. Use promote_from_tuner_checkpoint
  272|         or promote_from_report for the safe path.
  273|         """
  274|         print(f"\n  ⚠️  DIRECT PROMOTION — bypassing validation gate.")
  275|         print(f"  Version: {version}")
  276|         print(f"  This should only be used for manually verified configs.\n")
  277| 
  278|         registry_entry = PromotionManager._build_registry_entry(
  279|             params=params,
  280|             version=version,
  281|             validation_summary=validation_summary or {},
  282|             notes=notes + " [DIRECT_PROMOTION — validation bypassed]",
  283|             config_id=f"{version}_direct",
  284|         )
  285|         return PromotionManager._write_to_registry(registry_entry, version)

### governance.promotion_manager:PromotionManager._build_registry_entry  (src/governance/promotion_manager.py:417-438)
  417|     def _build_registry_entry(
  418|         params: dict,
  419|         version: str,
  420|         validation_summary: dict,
  421|         notes: str,
  422|         config_id: str,
  423|     ) -> dict:
  424|         """Build the JSON structure stored in production_configs/."""
  425|         # Fix 2: compute and embed SHA-256 hash of params
  426|         config_hash = PromotionManager._compute_config_hash(params)
  427|         return {
  428|             "version":            version,
  429|             "promoted_version":   version,
  430|             "config_id":          config_id,
  431|             "created_at":         datetime.now(timezone.utc).isoformat(),
  432|             "promoted_at":        datetime.now(timezone.utc).isoformat(),
  433|             "params":             params,
  434|             "config_hash":        config_hash,
  435|             "validation_summary": validation_summary,
  436|             "notes":              notes,
  437|             "schema_version":     "1.0",
  438|         }

### governance.promotion_manager:PromotionManager._write_to_registry  (src/governance/promotion_manager.py:484-584)
  484|     def _write_to_registry(entry: dict, version: str) -> dict:
  485|         """
  486|         Write the promoted config to disk and log the promotion event.
  487| 
  488|         MERGE STRATEGY (governance gap fix)
  489|         ────────────────────────────────────
  490|         Tuner checkpoints only contain the 5 ``params`` keys.
  491|         ``_build_registry_entry()`` produces a sparse dict (no engine sections).
  492|         Writing that sparse dict as the new ACTIVE_VERSION would break
  493|         ``get_prod_section()`` for every engine on next import.
  494| 
  495|         Fix: load the full base config (``_load_full_base_config()``), clone it,
  496|         then overlay only the metadata + params keys from ``entry``.  This
  497|         guarantees every promoted file is a fully-specified config.
  498| 
  499|         Fallback: if no full base is available (first-ever run, corrupted
  500|         registry), log a WARNING and write the sparse entry as before.
  501|         """
  502|         registry_dir = Path(PRODUCTION_REGISTRY_DIR)
  503|         registry_dir.mkdir(parents=True, exist_ok=True)
  504| 
  505|         out_path = registry_dir / f"{version}.json"
  506| 
  507|         # ── Merge-into-base ───────────────────────────────────────────────
  508|         # schema_version is intentionally excluded: _build_registry_entry()
  509|         # hardcodes "1.0" but the full base config carries the correct value
  510|         # ("1.3").  Inheriting it from the base avoids a silent downgrade.
  511|         _METADATA_KEYS = (
  512|             "version", "promoted_version", "config_id", "created_at", "promoted_at",
  513|             "params", "config_hash", "validation_summary", "notes",
  514|         )
  515| 
  516|         base_cfg = PromotionManager._load_full_base_config(registry_dir)
  517|         # Deep clone base so we never mutate the loaded dict.
  518|         merged = json.loads(json.dumps(base_cfg))
  519|         # Overlay only the promotion metadata — all engine sections are
  520|         # inherited from base and remain intact.
  521|         for key in _METADATA_KEYS:
  522|             if key in entry:
  523|                 merged[key] = entry[key]
  524|         payload = merged
  525|         print("  ℹ️  Merged promotion metadata into the declared base config "
  526|               "— all engine sections preserved.")
  527| 
  528|         if out_path.exists():
  529|             # Archive the old version before overwriting
  530|             ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
  531|             archive_path = registry_dir / f"{version}_archived_{ts}.json"
  532|             shutil.copy2(out_path, archive_path)
  533|             print(f"  ℹ️  Existing version archived → {archive_path}")
  534| 
  535|         with open(out_path, "w") as f:
  536|             json.dump(payload, f, indent=2)
  537| 
  538|         # Write ACTIVE_VERSION pointer — production_config.py resolves PROD_VERSION
  539|         # from this file at import time so no manual code edit is required.
  540|         active_version_path = registry_dir / "ACTIVE_VERSION"
  541|         active_version_path.write_text(version + "\n", encoding="utf-8")
  542| 
  543|         # Log the promotion event
  544|         PromotionManager._log_event({
  545|             "event":      "PROMOTED",
  546|             "version":    version,
  547|             "config_id":  entry.get("config_id", ""),
  548|             "params":     entry["params"],
  549|             "config_hash": entry.get("config_hash", ""),
  550|             "score":      entry.get("validation_summary", {}).get("final_score", 0.0),
  551|             "score_std_dev": entry.get("validation_summary", {}).get("score_std_dev", 0.0),
  552|             "timestamp":  entry["promoted_at"],
  553|             "notes":      entry.get("notes", ""),
  554|         })
  555| 
  556|         W = 60
  557|         print(f"\n{'═'*W}")
  558|         print(f"  🚀 PROMOTED TO PRODUCTION")
  559|         print(f"  Version:  {version}")
  560|         print(f"  Registry: {out_path}")
  561|         print(f"  Hash:     {entry.get('config_hash', '')[:24]}...")
  562|         print(f"\n  Params promoted:")
  563|         for k, v in entry["params"].items():
  564|             print(f"    {k:<35} = {v}")
  565| 
  566|         vs = entry.get("validation_summary", {})
  567|         if vs:
  568|             print(f"\n  Validation summary:")
  569|             print(f"    Final score:    {vs.get('final_score', '?')}")
  570|             print(f"    Score std_dev:  {vs.get('score_std_dev', '?')}  (cross-instrument stability)")
  571|             print(f"    Total trades:   {vs.get('total_trades', '?')}")
  572|             print(f"    Max drawdown:   {vs.get('max_drawdown', '?')}")
  573| 
  574|         print(f"\n  ✅ ACTIVE_VERSION pointer updated — PROD_VERSION auto-resolves on next import.")
  575|         print(f"     configs/production/ACTIVE_VERSION → \"{version}\"")
  576|         print(f"{'═'*W}\n")
  577| 
  578|         return {
  579|             "status":   "PROMOTED",
  580|             "version":  version,
  581|             "path":     str(out_path),
  582|             "params":   entry["params"],
  583|             "score":    vs.get("final_score", 0.0),
  584|         }

### governance.promotion_manager:PromotionManager._load_full_base_config  (src/governance/promotion_manager.py:441-481)
  441|     def _load_full_base_config(
  442|         registry_dir: Path | None = None,
  443|         governance: dict | None = None,
  444|     ) -> dict:
  445|         """
  446|         Load the one declared full production config used as a merge base.
  447| 
  448|         The version file name is ``governance.promotion_base_version``. The
  449|         file must exist in ``registry_dir`` and contain ``engine_runner``.
  450|         There is no scan and no hardcoded version.
  451|         """
  452|         from config_layer.production_config import get_prod_section
  453|         from config_layer.strict_config import ConfigKeyMissingError, require_all
  454| 
  455|         if registry_dir is None:
  456|             registry_dir = Path(PRODUCTION_REGISTRY_DIR)
  457|         if governance is None:
  458|             governance = get_prod_section("governance")
  459|         version = str(require_all(
  460|             governance,
  461|             [_PROMOTION_BASE_KEY],
  462|             section_name="governance",
  463|             consumer="PromotionManager",
  464|         )[_PROMOTION_BASE_KEY])
  465|         path = registry_dir / f"{version}.json"
  466|         if not path.is_file():
  467|             raise ConfigKeyMissingError(
  468|                 [_PROMOTION_BASE_KEY],
  469|                 section="governance",
  470|                 consumer="PromotionManager",
  471|             )
  472|         # utf-8 explicit: production configs carry glyphs that break cp1252.
  473|         with open(path, encoding="utf-8") as f:
  474|             cfg = json.load(f)
  475|         if _FULL_CONFIG_SENTINEL not in cfg:
  476|             raise ConfigKeyMissingError(
  477|                 [_FULL_CONFIG_SENTINEL],
  478|                 section="governance.promotion_base_version",
  479|                 consumer="PromotionManager",
  480|             )
  481|         return cfg

### governance.promotion_manager:PromotionManager._log_event  (src/governance/promotion_manager.py:604-609)
  604|     def _log_event(event: dict) -> None:
  605|         """Append a structured event to the promotion log."""
  606|         log_path = Path(PROMOTION_LOG_FILE)
  607|         log_path.parent.mkdir(parents=True, exist_ok=True)
  608|         with open(log_path, "a") as f:
  609|             f.write(json.dumps(event) + "\n")
STUBS (callees outside this flow - signature + first docstring line only)
- governance.promotion_manager:PromotionManager._compute_config_hash  src/governance/promotion_manager.py:411  `def _compute_config_hash(params: dict) -> str:`  - SHA-256 of params dict (sort_keys for determinism).
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`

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

