
============================== PACKET C-0125 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0125 (tier C) - root llm_research.forward_tester:run_forward_test
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_forward_test -> _load_explicit_split -> _read_csv -> _auto_split -> _is_numeric -> _record_trade
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### llm_research.forward_tester:run_forward_test  (src/llm_research/forward_tester.py:86-203)
   86| def run_forward_test(
   87|     data_csv: str,
   88|     config: dict,
   89|     policy,
   90|     forward_csv: str = None,
   91| ) -> ForwardTestReport:
   92|     """
   93|     Run 3-mode forward test.
   94| 
   95|     Args:
   96|         data_csv: main historical data CSV
   97|         config: production config for BacktestRunner
   98|         policy: frozen PolicyEngine instance
   99|         forward_csv: if provided, use as forward set; else auto-split data_csv
  100|     Returns:
  101|         ForwardTestReport with all 3 mode results
  102|     """
  103|     from src.core.engine_runner import EngineRunner
  104|     from src.config_layer.execution_planner import ExecutionPlannerV1_2
  105| 
  106|     # ── Load data ─────────────────────────────────────────────────────────────
  107|     if forward_csv:
  108|         train_rows, forward_rows = _load_explicit_split(data_csv, forward_csv)
  109|     else:
  110|         train_rows, forward_rows = _auto_split(data_csv, TRAIN_SPLIT)
  111| 
  112|     log.info(
  113|         "ForwardTester: train=%d rows, forward=%d rows (source: %s)",
  114|         len(train_rows), len(forward_rows),
  115|         "explicit" if forward_csv else "auto-split"
  116|     )
  117| 
  118|     engine = EngineRunner(config)
  119|     # EPIC-84: the planner section for the CSV's symbol, not the whole config (the old
  120|     # DEFAULT_CONFIG merge silently supplied every planner value from code).
  121|     from pathlib import Path as _P
  122|     from src.config_layer.execution_planner import planner_config_from_production
  123|     from src.config_layer.market_router import _leading_symbol_token
  124|     planner = ExecutionPlannerV1_2(
  125|         planner_config_from_production(config, _leading_symbol_token(_P(data_csv).stem)))
  126| 
  127|     baseline = ModeResult(mode="BASELINE")
  128|     pol = ModeResult(mode="POLICY")
  129|     hybrid = ModeResult(mode="HYBRID")
  130| 
  131|     peak_baseline = peak_policy = peak_hybrid = 0.0
  132| 
  133|     for row in forward_rows:
  134|         features = {k: float(v) for k, v in row.items() if _is_numeric(v)}
  135|         if not features:
  136|             continue
  137| 
  138|         # ── Engine decision ───────────────────────────────────────────────────
  139|         engine_result = engine.run(features, {})
  140|         engine_fires = engine_result.get("event") == "TRADE_OPENED"
  141| 
  142|         # ── Policy decision ───────────────────────────────────────────────────
  143|         pol_decision = policy.evaluate(features)
  144|         policy_fires = pol_decision["action"] == "TRADE"
  145|         policy_tier = pol_decision["tier"]
  146| 
  147|         # ── PnL from planner (both modes use same planner) ────────────────────
  148|         pnl = 0.0
  149|         if engine_fires or policy_fires:
  150|             try:
  151|                 plan = planner.plan(engine_result if engine_fires else {"event": "TRADE_OPENED", **features})
  152|                 pnl = plan.get("expected_pnl", 0.0)
  153|             except Exception:
  154|                 pnl = 0.0
  155| 
  156|         # ── BASELINE: engine only ─────────────────────────────────────────────
  157|         if engine_fires:
  158|             _record_trade(baseline, pnl)
  159|             peak_baseline = max(peak_baseline, baseline.total_pnl)
  160|             if peak_baseline > 0:
  161|                 baseline.max_drawdown = max(baseline.max_drawdown,
  162|                                             (peak_baseline - baseline.total_pnl) / peak_baseline)
  163| 
  164|         # ── POLICY: LLM rules only ────────────────────────────────────────────
  165|         if policy_fires:
  166|             factor = pol_decision.get("factor", 1.0)
  167|             adjusted_pnl = pnl * factor
  168|             _record_trade(pol, adjusted_pnl)
  169|             if policy_tier == "TIER_1":
  170|                 pol.tier1_trades += 1
  171|             elif policy_tier == "TIER_2":
  172|                 pol.tier2_trades += 1
  173|             if factor > 1.0:
  174|                 pol.boosted_trades += 1
  175|             peak_policy = max(peak_policy, pol.total_pnl)
  176|             if peak_policy > 0:
  177|                 pol.max_drawdown = max(pol.max_drawdown,
  178|                                        (peak_policy - pol.total_pnl) / peak_policy)
  179|         else:
  180|             pol.filtered_by_policy += 1
  181| 
  182|         # ── HYBRID: engine AND policy must agree ─────────────────────────────
  183|         if engine_fires and policy_fires:
  184|             factor = pol_decision.get("factor", 1.0)
  185|             adjusted_pnl = pnl * factor
  186|             _record_trade(hybrid, adjusted_pnl)
  187|             if factor > 1.0:
  188|                 hybrid.boosted_trades += 1
  189|             peak_hybrid = max(peak_hybrid, hybrid.total_pnl)
  190|             if peak_hybrid > 0:
  191|                 hybrid.max_drawdown = max(hybrid.max_drawdown,
  192|                                           (peak_hybrid - hybrid.total_pnl) / peak_hybrid)
  193|         elif engine_fires and not policy_fires:
  194|             hybrid.filtered_by_policy += 1
  195| 
  196|     return ForwardTestReport(
  197|         baseline=baseline,
  198|         policy=pol,
  199|         hybrid=hybrid,
  200|         forward_rows=len(forward_rows),
  201|         train_rows=len(train_rows),
  202|         policy_source=policy._source,
  203|     )

### llm_research.forward_tester:_read_csv  (src/llm_research/forward_tester.py:225-234)
  225| def _read_csv(path: str) -> list[dict]:
  226|     rows = []
  227|     try:
  228|         with open(path, newline="") as f:
  229|             reader = csv.DictReader(f)
  230|             for row in reader:
  231|                 rows.append(dict(row))
  232|     except FileNotFoundError:
  233|         log.error("CSV not found: %s", path)
  234|     return rows

### llm_research.forward_tester:_is_numeric  (src/llm_research/forward_tester.py:237-242)
  237| def _is_numeric(v) -> bool:
  238|     try:
  239|         float(v)
  240|         return True
  241|     except (TypeError, ValueError):
  242|         return False

### llm_research.forward_tester:_record_trade  (src/llm_research/forward_tester.py:245-251)
  245| def _record_trade(result: ModeResult, pnl: float):
  246|     result.trades += 1
  247|     result.total_pnl += pnl
  248|     if pnl > 0:
  249|         result.wins += 1
  250|     else:
  251|         result.losses += 1
STUBS (callees outside this flow - signature + first docstring line only)
- core.engine_runner:EngineRunner.__init__  src/core/engine_runner.py:355  `def __init__(self, config: dict):`
- config_layer.execution_planner:ExecutionPlannerV1_2.__init__  src/config_layer/execution_planner.py:176  `def __init__(self, config: dict[str, Any]) -> None:`
- config_layer.execution_planner:planner_config_from_production  src/config_layer/execution_planner.py:125  `def planner_config_from_production(prod_config: dict, symbol: str) -> dict:`  - The planner config for ``symbol`` from a loaded production config (fail closed).
- config_layer.market_router:_leading_symbol_token  src/config_layer/market_router.py:48  `def _leading_symbol_token(instrument: str) -> str:`  - Return the symbol before the first underscore, uppercased.
- config_layer.execution_planner:ExecutionPlannerV1_2.plan  src/config_layer/execution_planner.py:189  `def plan(`  - Build a trade execution plan.
TRIVIAL (omitted, <= 4 lines): _load_explicit_split, _auto_split

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10]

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


============================== PACKET C-0126 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0126 (tier C) - root llm_research.pattern_extractor:extract_patterns
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): extract_patterns -> _load_trades -> _llm_extract -> _summarize_trades -> _parse_policy -> _fallback_policy
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### llm_research.pattern_extractor:extract_patterns  (src/llm_research/pattern_extractor.py:62-87)
   62| def extract_patterns(
   63|     trades_csv: str,
   64|     config: dict = None,
   65|     max_trades: int = 500,
   66| ) -> ExtractedPolicy:
   67|     """
   68|     Load historical trades, call LLM to extract patterns, return policy.
   69| 
   70|     Args:
   71|         trades_csv: path to CSV with historical trades + outcomes
   72|         config: optional config dict (unused but available for context)
   73|         max_trades: max rows to send to LLM (cost/token control)
   74|     Returns:
   75|         ExtractedPolicy
   76|     """
   77|     trades = _load_trades(trades_csv, max_rows=max_trades)
   78|     log.info("PatternExtractor: loaded %d trades from %s", len(trades), trades_csv)
   79| 
   80|     try:
   81|         from src.config_layer.llm_inference_client import llm_chat
   82|         policy = _llm_extract(trades, llm_chat)
   83|         policy.trade_count_analyzed = len(trades)
   84|         return policy
   85|     except Exception as exc:
   86|         log.warning("LLM pattern extraction failed: %s — using fallback policy", exc)
   87|         return _fallback_policy(trades)

### llm_research.pattern_extractor:_load_trades  (src/llm_research/pattern_extractor.py:90-102)
   90| def _load_trades(csv_path: str, max_rows: int = 500) -> list[dict]:
   91|     """Load trade CSV; return list of row dicts (capped at max_rows)."""
   92|     trades = []
   93|     try:
   94|         with open(csv_path, newline="") as f:
   95|             reader = csv.DictReader(f)
   96|             for row in reader:
   97|                 trades.append(dict(row))
   98|                 if len(trades) >= max_rows:
   99|                     break
  100|     except FileNotFoundError:
  101|         log.error("Trades CSV not found: %s", csv_path)
  102|     return trades

### llm_research.pattern_extractor:_llm_extract  (src/llm_research/pattern_extractor.py:105-123)
  105| def _llm_extract(trades: list[dict], llm_chat) -> ExtractedPolicy:
  106|     """Send trades to LLM, parse response into ExtractedPolicy."""
  107|     # Summarize trades for LLM (avoid sending raw CSV rows — too noisy)
  108|     summary = _summarize_trades(trades)
  109|     user_msg = f"Historical trade data summary:\n{json.dumps(summary, indent=2)}\n\nExtract pattern rules."
  110| 
  111|     resp = llm_chat(
  112|         [
  113|             {"role": "system", "content": _SYSTEM_PROMPT},
  114|             {"role": "user", "content": user_msg},
  115|         ],
  116|         max_tokens=1024,
  117|         temperature=0.1,
  118|     )
  119| 
  120|     if not resp:
  121|         raise RuntimeError("Empty LLM response")
  122| 
  123|     return _parse_policy(resp)

### llm_research.pattern_extractor:_summarize_trades  (src/llm_research/pattern_extractor.py:126-147)
  126| def _summarize_trades(trades: list[dict]) -> dict:
  127|     """Compute aggregate stats for LLM context (not raw rows)."""
  128|     wins = [t for t in trades if float(t.get("pnl_rr_net", t.get("pnl", 0))) > 0]
  129|     losses = [t for t in trades if float(t.get("pnl_rr_net", t.get("pnl", 0))) <= 0]
  130| 
  131|     def avg(rows, key):
  132|         vals = [float(r.get(key, 0)) for r in rows if r.get(key) not in (None, "")]
  133|         return sum(vals) / len(vals) if vals else 0.0
  134| 
  135|     numeric_keys = ["fusion_score", "feature_cluster_similarity", "rr", "body_ratio", "retest_depth",
  136|                     "disp_strength", "pnl_rr_net"]
  137| 
  138|     summary = {
  139|         "total_trades": len(trades),
  140|         "win_count": len(wins),
  141|         "loss_count": len(losses),
  142|         "win_rate": len(wins) / len(trades) if trades else 0.0,
  143|         "win_averages": {k: avg(wins, k) for k in numeric_keys},
  144|         "loss_averages": {k: avg(losses, k) for k in numeric_keys},
  145|         "feature_columns": list(trades[0].keys()) if trades else [],
  146|     }
  147|     return summary

### llm_research.pattern_extractor:_parse_policy  (src/llm_research/pattern_extractor.py:150-166)
  150| def _parse_policy(resp: str) -> ExtractedPolicy:
  151|     """Extract JSON from LLM response and build ExtractedPolicy."""
  152|     import re
  153|     m = re.search(r'\{.*\}', resp, re.DOTALL)
  154|     if not m:
  155|         raise ValueError("No JSON block in LLM response")
  156| 
  157|     data = json.loads(m.group())
  158|     return ExtractedPolicy(
  159|         rules=data.get("rules", []),
  160|         filters=data.get("filters", [])[:5],
  161|         boosters=data.get("boosters", [])[:3],
  162|         weights=data.get("weights", {}),
  163|         confidence_formula=data.get("confidence_formula", ""),
  164|         tier_rules=data.get("tier_rules", {}),
  165|         source="llm",
  166|     )

### llm_research.pattern_extractor:_fallback_policy  (src/llm_research/pattern_extractor.py:169-196)
  169| def _fallback_policy(trades: list[dict]) -> ExtractedPolicy:
  170|     """
  171|     Minimal deterministic fallback policy when LLM is unavailable.
  172|     Uses simple threshold rules observed in data.
  173|     """
  174|     log.info("Using fallback policy (LLM unavailable)")
  175|     return ExtractedPolicy(
  176|         rules=[
  177|             "avoid trades when feature_cluster_similarity < 0.6",
  178|             "prefer trades when fusion_score > 0.7",
  179|         ],
  180|         filters=[
  181|             {"condition": "feature_cluster_similarity < 0.5", "action": "BLOCK", "reason": "weak zone"},
  182|         ],
  183|         boosters=[
  184|             {"condition": "fusion_score > 0.75 AND rr > 2.5", "action": "INCREASE_SIZE",
  185|              "factor": 1.2, "reason": "high confidence setup"},
  186|         ],
  187|         weights={"fusion_score": 0.4, "feature_cluster_similarity": 0.35, "rr": 0.25},
  188|         confidence_formula="0.4 * fusion_score + 0.35 * feature_cluster_similarity + 0.25 * rr",
  189|         tier_rules={
  190|             "TIER_1": "fusion_score > 0.70 AND feature_cluster_similarity > 0.65",
  191|             "TIER_2": "fusion_score > 0.55 AND feature_cluster_similarity > 0.50",
  192|             "TIER_3": "everything else",
  193|         },
  194|         source="fallback",
  195|         trade_count_analyzed=len(trades),
  196|     )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.llm_inference_client:llm_chat  src/config_layer/llm_inference_client.py:185  `def llm_chat(`  - Multi-turn chat with the local inference server, with Groq fallback.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET C-0127 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0127 (tier C) - root llm_research.pattern_extractor:save_policy
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): save_policy -> load_policy [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### llm_research.pattern_extractor:save_policy  (src/llm_research/pattern_extractor.py:199-204)
  199| def save_policy(policy: ExtractedPolicy, path: str = "results/llm_research/policy.json"):
  200|     """Persist policy to disk (FREEZE before forward test)."""
  201|     Path(path).parent.mkdir(parents=True, exist_ok=True)
  202|     with open(path, "w") as f:
  203|         json.dump(policy.__dict__, f, indent=2)
  204|     log.info("Policy saved (frozen): %s (source=%s)", path, policy.source)
TRIVIAL (omitted, <= 4 lines): load_policy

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


============================== PACKET C-0128 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0128 (tier C) - root llm_research.policy_builder:PolicyEngine.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PolicyEngine.__init__ -> PolicyEngine.from_policy [i] -> PolicyEngine.evaluate [i] -> PolicyEngine._compute_confidence -> _eval_condition -> PolicyEngine._classify_tier
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### llm_research.policy_builder:PolicyEngine.from_policy  (src/llm_research/policy_builder.py:28-34)
   28|     def from_policy(cls, policy: ExtractedPolicy) -> "PolicyEngine":
   29|         return cls(
   30|             filters=policy.filters,
   31|             boosters=policy.boosters,
   32|             tier_rules=policy.tier_rules,
   33|             confidence_formula=policy.confidence_formula,
   34|         )

### llm_research.policy_builder:PolicyEngine.evaluate  (src/llm_research/policy_builder.py:36-80)
   36|     def evaluate(self, features: dict) -> dict:
   37|         """
   38|         Evaluate a feature dict against the policy.
   39|         Returns:
   40|             {
   41|                 "tier": "TIER_1" | "TIER_2" | "TIER_3",
   42|                 "action": "TRADE" | "BLOCK",
   43|                 "factor": float (1.0 = normal size),
   44|                 "confidence": float,
   45|                 "blocked_by": str (if blocked),
   46|             }
   47|         """
   48|         # ── Compute confidence score ───────────────────────────────────────
   49|         confidence = self._compute_confidence(features)
   50| 
   51|         # ── Apply filters (BLOCK gates) ────────────────────────────────────
   52|         for f in self._filters:
   53|             if _eval_condition(f.get("condition", ""), features):
   54|                 return {
   55|                     "tier": "TIER_3",
   56|                     "action": "BLOCK",
   57|                     "factor": 0.0,
   58|                     "confidence": confidence,
   59|                     "blocked_by": f.get("condition", "unknown"),
   60|                 }
   61| 
   62|         # ── Determine tier ─────────────────────────────────────────────────
   63|         tier = self._classify_tier(features, confidence)
   64| 
   65|         if tier == "TIER_3":
   66|             return {"tier": "TIER_3", "action": "BLOCK", "factor": 0.0, "confidence": confidence, "blocked_by": "tier_3"}
   67| 
   68|         # ── Apply boosters ─────────────────────────────────────────────────
   69|         factor = 1.0
   70|         for b in self._boosters:
   71|             if _eval_condition(b.get("condition", ""), features):
   72|                 factor = max(factor, float(b.get("factor", 1.0)))
   73| 
   74|         return {
   75|             "tier": tier,
   76|             "action": "TRADE",
   77|             "factor": min(factor, 1.5),  # cap at 1.5×
   78|             "confidence": confidence,
   79|             "blocked_by": None,
   80|         }

### llm_research.policy_builder:PolicyEngine._compute_confidence  (src/llm_research/policy_builder.py:82-93)
   82|     def _compute_confidence(self, features: dict) -> float:
   83|         """Evaluate the LLM-provided confidence formula against features."""
   84|         if not self._confidence_formula:
   85|             return 0.5
   86|         try:
   87|             # Simple safe eval: replace feature names with values
   88|             expr = self._confidence_formula
   89|             for k, v in features.items():
   90|                 expr = expr.replace(k, str(float(v)))
   91|             return max(0.0, min(1.0, float(eval(expr))))  # noqa: S307 — sandboxed numeric formula
   92|         except Exception:
   93|             return 0.5

### llm_research.policy_builder:_eval_condition  (src/llm_research/policy_builder.py:114-133)
  114| def _eval_condition(condition: str, features: dict) -> bool:
  115|     """
  116|     Safe evaluation of a simple feature condition string.
  117|     Supports: AND, OR, <, >, <=, >=, ==
  118|     Feature names are replaced with their float values.
  119|     Returns False on parse error (safe default).
  120|     """
  121|     if not condition or condition.lower() in ("everything else", ""):
  122|         return False
  123|     try:
  124|         expr = condition.replace(" AND ", " and ").replace(" OR ", " or ")
  125|         for k in sorted(features.keys(), key=len, reverse=True):
  126|             v = features.get(k, 0)
  127|             try:
  128|                 expr = expr.replace(k, str(float(v)))
  129|             except (TypeError, ValueError):
  130|                 pass
  131|         return bool(eval(expr))  # noqa: S307 — numeric condition only
  132|     except Exception:
  133|         return False

### llm_research.policy_builder:PolicyEngine._classify_tier  (src/llm_research/policy_builder.py:95-111)
   95|     def _classify_tier(self, features: dict, confidence: float) -> str:
   96|         """Classify into TIER_1/TIER_2/TIER_3 based on confidence formula thresholds."""
   97|         # If tier_rules contain conditions, try to evaluate them
   98|         t1 = self._tier_rules.get("TIER_1", "")
   99|         t2 = self._tier_rules.get("TIER_2", "")
  100| 
  101|         if t1 and _eval_condition(t1, features):
  102|             return "TIER_1"
  103|         if t2 and _eval_condition(t2, features):
  104|             return "TIER_2"
  105| 
  106|         # Fallback: confidence-based tiering
  107|         if confidence >= 0.75:
  108|             return "TIER_1"
  109|         elif confidence >= 0.55:
  110|             return "TIER_2"
  111|         return "TIER_3"
TRIVIAL (omitted, <= 4 lines): PolicyEngine.__init__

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


============================== PACKET C-0175 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0175 (tier C) - root scanner.ranker:OpportunityRanker.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): OpportunityRanker.__init__ -> OpportunityRanker.rank [i] -> OpportunityRanker.score_signal
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scanner.ranker:OpportunityRanker.__init__  (src/scanner/ranker.py:42-54)
   42|     def __init__(
   43|         self,
   44|         confidence_weight: float = _DEFAULT_CONFIDENCE_WEIGHT,
   45|         rr_weight: float = _DEFAULT_RR_WEIGHT,
   46|         zone_weight: float = _DEFAULT_ZONE_WEIGHT,
   47|         min_score: float = _DEFAULT_MIN_SCORE,
   48|         rr_normalizer: float = 3.0,  # normalize RR: rr/rr_normalizer (clipped to 0–1)
   49|     ):
   50|         self.confidence_weight = confidence_weight
   51|         self.rr_weight = rr_weight
   52|         self.zone_weight = zone_weight
   53|         self.min_score = min_score
   54|         self.rr_normalizer = rr_normalizer

### scanner.ranker:OpportunityRanker.rank  (src/scanner/ranker.py:75-110)
   75|     def rank(
   76|         self,
   77|         signals: list,
   78|         min_score: Optional[float] = None,
   79|     ) -> list:
   80|         """
   81|         Score, filter by min_score, and return signals sorted best-first.
   82| 
   83|         Args:
   84|             signals: list of signal dicts
   85|             min_score: override instance min_score if provided
   86| 
   87|         Returns:
   88|             Sorted list of signal dicts with '_score' key added.
   89|         """
   90|         threshold = min_score if min_score is not None else self.min_score
   91|         scored = []
   92| 
   93|         for sig in signals:
   94|             s = self.score_signal(sig)
   95|             if s < threshold:
   96|                 log.debug(
   97|                     "OpportunityRanker: discarded symbol=%s score=%.3f < threshold=%.3f",
   98|                     sig.get("symbol", "?"), s, threshold,
   99|                 )
  100|                 continue
  101|             enriched = dict(sig)
  102|             enriched["_score"] = s
  103|             scored.append(enriched)
  104| 
  105|         ranked = sorted(scored, key=lambda x: x["_score"], reverse=True)
  106|         log.info(
  107|             "OpportunityRanker: %d input, %d passed threshold=%.2f",
  108|             len(signals), len(ranked), threshold,
  109|         )
  110|         return ranked

### scanner.ranker:OpportunityRanker.score_signal  (src/scanner/ranker.py:56-73)
   56|     def score_signal(self, signal: dict) -> float:
   57|         """
   58|         Compute opportunity score for a single signal.
   59| 
   60|         RR is normalised: min(rr / rr_normalizer, 1.0) to keep score in [0, 1].
   61|         """
   62|         confidence = float(signal.get("confidence", 0.0))
   63|         rr = float(signal.get("rr", 0.0))
   64|         zone = float(signal.get("zone", 0.0))
   65| 
   66|         # Normalise RR to [0, 1]
   67|         rr_norm = min(rr / self.rr_normalizer, 1.0) if self.rr_normalizer > 0 else 0.0
   68| 
   69|         return (
   70|             confidence * self.confidence_weight
   71|             + rr_norm * self.rr_weight
   72|             + zone * self.zone_weight
   73|         )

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


============================== PACKET C-0176 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0176 (tier C) - root scanner.scanner:MultiSymbolScanner.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MultiSymbolScanner.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scanner.scanner:MultiSymbolScanner.__init__  (src/scanner/scanner.py:39-49)
   39|     def __init__(
   40|         self,
   41|         universe,                          # Universe instance
   42|         engine_runner: Callable,           # (symbol, data) → signal dict
   43|         data_fetcher: Optional[Callable] = None,  # (symbol) → data
   44|         filter_action: str = "BUY",        # only return signals matching this action
   45|     ):
   46|         self.universe = universe
   47|         self.engine_runner = engine_runner
   48|         self.data_fetcher = data_fetcher
   49|         self.filter_action = filter_action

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

