
============================== PACKET C-0151 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0151 (tier C) - root replay.timing_reconstructor:load_candles
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_candles -> reconstruct_record [i] -> simulate_with_timing -> _result -> iter_jsonl [i]
- Called from: scripts.analysis.build_pattern_library:build, scripts.analysis.early_invalidation_ab:run, scripts.analysis.early_invalidation_exectrade_ab:run
KNOWN (already recorded - do NOT re-report these):
- F-014: Time-to-first-move is a real, feature-orthogonal POST-ENTRY discriminator

CODE (only these functions are under review; STUBS are context only)
### replay.timing_reconstructor:load_candles  (src/replay/timing_reconstructor.py:175-210)
  175| def load_candles(csv_path: "str | Path") -> Tuple[List[str], List[float],
  176|                                                    List[float], List[float]]:
  177|     """Load an M15 OHLCV CSV the same way the scanner does (lowercased headers,
  178|     timestamp derived from date[/time] if absent). Returns
  179|     (timestamps, highs, lows, closes) as parallel lists, in file order.
  180|     Pure stdlib — no pandas dependency in src/."""
  181|     p = Path(csv_path)
  182|     ts: List[str] = []
  183|     highs: List[float] = []
  184|     lows: List[float] = []
  185|     closes: List[float] = []
  186|     require_reviewed_clock(p)   # Phase 3: declared + reviewed clock (ohlcv_schema)
  187|     with p.open(newline="", encoding="utf-8") as f:
  188|         reader = _csv.reader(f)
  189|         header = [h.strip().lower() for h in next(reader)]
  190|         col = {name: i for i, name in enumerate(header)}
  191|         # Enforce the full six-column dataset contract (this reader consumes only
  192|         # timestamp + high/low/close, but the source must be a complete dataset).
  193|         resolved = resolve_ohlcv_headers(header)
  194|         require_ohlcv_columns(resolved.keys(), source=f"Historical dataset {p}")
  195|         # Prefer an explicit split date+time pair; else the resolved single
  196|         # timestamp column. Never derived from the row index.
  197|         split_dt = "date" in col and "time" in col
  198|         ts_idx = col[resolved["timestamp"]]
  199|         for row in reader:
  200|             if not row:
  201|                 continue
  202|             if split_dt:
  203|                 t = f"{row[col['date']]} {row[col['time']]}"
  204|             else:
  205|                 t = row[ts_idx]
  206|             ts.append(str(t))
  207|             highs.append(float(row[col["high"]]))
  208|             lows.append(float(row[col["low"]]))
  209|             closes.append(float(row[col["close"]]))
  210|     return ts, highs, lows, closes

### replay.timing_reconstructor:reconstruct_record  (src/replay/timing_reconstructor.py:213-240)
  213| def reconstruct_record(record: dict,
  214|                        highs: Sequence[float], lows: Sequence[float],
  215|                        closes: Sequence[float], ts_index: Dict[str, int],
  216|                        *, max_forward_candles: int = 40,
  217|                        trail_mult: float = 0.5,
  218|                        r_levels: Sequence[float] = R_LEVELS) -> Optional[dict]:
  219|     """Recompute the outcome+timing dict for one stored opportunity record by
  220|     re-walking the candle arrays forward from its entry timestamp.
  221| 
  222|     Returns the simulate_with_timing dict, or None if the record's timestamp
  223|     is not found in the candle series (skip). risk_distance is derived from the
  224|     record exactly as the scanner sized it: |entry - sl|.
  225|     """
  226|     t = str(record.get("timestamp", ""))
  227|     i = ts_index.get(t)
  228|     if i is None:
  229|         return None
  230|     entry = float(record["entry"])
  231|     sl = float(record["sl"])
  232|     tp = float(record["tp"])
  233|     direction = record["direction"]
  234|     risk_distance = abs(entry - sl)
  235|     if risk_distance <= 0:
  236|         return None
  237|     end = min(i + 1 + int(max_forward_candles), len(highs))
  238|     bars: List[Bar] = [(highs[k], lows[k], closes[k]) for k in range(i + 1, end)]
  239|     return simulate_with_timing(direction, entry, sl, tp, bars, risk_distance,
  240|                                 trail_mult=trail_mult, r_levels=r_levels)

### replay.timing_reconstructor:simulate_with_timing  (src/replay/timing_reconstructor.py:71-167)
   71| def simulate_with_timing(direction: str, entry: float, sl: float, tp: float,
   72|                          bars: Sequence[Bar], risk_distance: float,
   73|                          trail_mult: float = 0.5,
   74|                          r_levels: Sequence[float] = R_LEVELS) -> dict:
   75|     """Forward-walk a single trade with a trailing stop, returning the legacy
   76|     outcome dict PLUS first-crossing timing for each favorable R-level.
   77| 
   78|     Mirrors scripts/research/opportunity_scanner.py:_simulate exactly for the
   79|     legacy keys; adds time_to_* on top.
   80| 
   81|     Parameters
   82|     ----------
   83|     direction : "long" | "short"
   84|     entry, sl, tp : float          entry / stop / take-profit prices
   85|     bars : sequence of (high, low, close) for forward candles (entry+1, ...)
   86|     risk_distance : float          |entry - sl| in price units (the 1R unit)
   87|     trail_mult : float             trailing distance as a multiple of risk_distance
   88|     """
   89|     trail_dist = trail_mult * risk_distance
   90|     trail_stop = sl          # starts at original SL price
   91|     peak = entry             # most favorable price seen
   92|     mfe = 0.0
   93|     mae = 0.0
   94|     duration = 0
   95|     time_to: Dict[float, Optional[int]] = {lvl: None for lvl in r_levels}
   96| 
   97|     for i, bar in enumerate(bars):
   98|         high = float(bar[0])
   99|         low = float(bar[1])
  100|         step = i + 1
  101| 
  102|         if direction == "long":
  103|             peak = max(peak, high)
  104|             if peak >= entry + trail_dist:                 # trail activated
  105|                 trail_stop = max(trail_stop, peak - trail_dist)
  106|             unrealized_hi = high - entry
  107|             unrealized_lo = low - entry
  108|             sl_hit = low <= trail_stop
  109|             tp_hit = high >= tp
  110|             fav_r = (high - entry) / risk_distance if risk_distance > 0 else 0.0
  111|         else:                                              # short
  112|             peak = min(peak, low)
  113|             if peak <= entry - trail_dist:                 # trail activated
  114|                 trail_stop = min(trail_stop, peak + trail_dist)
  115|             unrealized_hi = entry - low
  116|             unrealized_lo = entry - high
  117|             sl_hit = high >= trail_stop
  118|             tp_hit = low <= tp
  119|             fav_r = (entry - low) / risk_distance if risk_distance > 0 else 0.0
  120| 
  121|         if unrealized_hi > mfe:
  122|             mfe = unrealized_hi
  123|         if unrealized_lo < mae:
  124|             mae = unrealized_lo
  125|         duration = step
  126| 
  127|         # Conservative same-bar tie-break for TIMING credit. We only suppress a
  128|         # favorable level crossing when this bar exits via a stop that is still
  129|         # at a LOSS/breakeven (trail not yet in profit) — there the intra-bar
  130|         # order is genuinely ambiguous, so "stop first" wins (no favorable
  131|         # credit). If the trail has moved into profit, the favorable run
  132|         # demonstrably already happened, so the crossing is credited.
  133|         tp_via_trail = sl_hit and (
  134|             (direction == "long" and trail_stop >= tp) or
  135|             (direction == "short" and trail_stop <= tp)
  136|         )
  137|         losing_stop_exit = sl_hit and not tp_via_trail and (
  138|             (direction == "long" and trail_stop <= entry) or
  139|             (direction == "short" and trail_stop >= entry)
  140|         )
  141|         if not losing_stop_exit:
  142|             for lvl in r_levels:
  143|                 if time_to[lvl] is None and fav_r >= lvl:
  144|                     time_to[lvl] = step
  145| 
  146|         if sl_hit:
  147|             if tp_via_trail:
  148|                 rr = ((tp - entry) / risk_distance if direction == "long"
  149|                       else (entry - tp) / risk_distance)
  150|                 return _result("TP_HIT", rr, duration, mfe, mae, time_to, r_levels)
  151|             rr = ((trail_stop - entry) / risk_distance if direction == "long"
  152|                   else (entry - trail_stop) / risk_distance)
  153|             return _result("SL_HIT", rr, duration, mfe, mae, time_to, r_levels)
  154|         if tp_hit:
  155|             rr = ((tp - entry) / risk_distance if direction == "long"
  156|                   else (entry - tp) / risk_distance)
  157|             return _result("TP_HIT", rr, duration, mfe, mae, time_to, r_levels)
  158| 
  159|     # Forward window exhausted without TP/SL — TIMEOUT, mark-to-last-close.
  160|     if not bars:
  161|         unrealized = 0.0
  162|     else:
  163|         last_close = float(bars[-1][2])
  164|         unrealized = ((last_close - entry) if direction == "long"
  165|                       else (entry - last_close))
  166|     rr = unrealized / risk_distance if risk_distance > 0 else 0.0
  167|     return _result("TIMEOUT", rr, duration, mfe, mae, time_to, r_levels)

### replay.timing_reconstructor:_result  (src/replay/timing_reconstructor.py:51-68)
   51| def _result(outcome: str, rr: float, duration: int, mfe: float, mae: float,
   52|             time_to: Dict[float, Optional[int]],
   53|             r_levels: Sequence[float]) -> dict:
   54|     out = {
   55|         "outcome": outcome,
   56|         "rr_achieved": float(round(rr, 4)),
   57|         "duration_candles": duration,
   58|         "mfe": float(round(mfe, 6)),
   59|         "mae": float(round(mae, 6)),
   60|         # ── ADDITIVE timing fields ───────────────────────────────────────
   61|         "time_to_025R": time_to.get(0.25),
   62|         "time_to_05R":  time_to.get(0.5),
   63|         "time_to_1R":   time_to.get(1.0),
   64|         # time_to_tp / time_to_sl: the exit candle when that exit fired, else None
   65|         "time_to_tp": duration if outcome == "TP_HIT" else None,
   66|         "time_to_sl": duration if outcome == "SL_HIT" else None,
   67|     }
   68|     return out

### replay.timing_reconstructor:iter_jsonl  (src/replay/timing_reconstructor.py:243-253)
  243| def iter_jsonl(path: "str | Path"):
  244|     """Yield parsed records from an opportunities.jsonl, skipping the
  245|     run_header line. Fail-soft on malformed lines (skipped).
  246| 
  247|     Reads through a Parquet projection when a fresh one exists, else straight from the
  248|     JSONL source. The name is kept for its callers; the records are identical either way.
  249|     """
  250|     for rec in iter_records(path):
  251|         if rec.get("type") == "run_header":
  252|             continue
  253|         yield rec
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.ohlcv_schema:require_reviewed_clock  src/data_ingestion/ohlcv_schema.py:195  `def require_reviewed_clock(path, *, dataset: Optional[dict] = None):`  - Phase-3 gate — raise `ClockProvenanceError` unless `path` has a reviewed clock record that
- data_ingestion.ohlcv_schema:resolve_ohlcv_headers  src/data_ingestion/ohlcv_schema.py:223  `def resolve_ohlcv_headers(fieldnames: Iterable[str]) -> dict:`  - Map each canonical OHLCV field to the actual header present in `fieldnames`
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- utils.parquet_store:iter_records  src/utils/parquet_store.py:594  `def iter_records(`  - Stream records from *path*, preferring a FRESH Parquet projection.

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


============================== PACKET C-0111 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0111 (tier C) - root expansion.evaluator:Evaluator.score
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Evaluator.score -> Evaluator.classify_config [i]
- Called from: expansion.expansion_engine:ExpansionEngine.run

CODE (only these functions are under review; STUBS are context only)
### expansion.evaluator:Evaluator.score  (src/expansion/evaluator.py:22-39)
   22|     def score(metrics: dict, baseline: dict) -> float:
   23|         """
   24|         Args:
   25|             metrics: BacktestMetrics dict from current config run
   26|             baseline: BacktestMetrics dict from base config
   27|         Returns:
   28|             float score (higher = better)
   29|         """
   30|         pnl = metrics.get("total_pnl", 0.0)
   31|         drawdown = metrics.get("max_drawdown", 0.0)
   32|         trades = metrics.get("trades", 0)
   33|         baseline_trades = baseline.get("trades", 1)
   34| 
   35|         extra_trades = max(0, trades - baseline_trades)
   36|         trade_bonus = extra_trades * Evaluator.TRADE_BONUS_WEIGHT
   37|         drawdown_penalty = drawdown * Evaluator.DRAWDOWN_WEIGHT
   38| 
   39|         return pnl - drawdown_penalty + trade_bonus

### expansion.evaluator:Evaluator.classify_config  (src/expansion/evaluator.py:63-71)
   63|     def classify_config(score: float, baseline_score: float, trades: int, baseline_trades: int) -> str:
   64|         """Classify a config into SAFE / BALANCED / AGGRESSIVE tier."""
   65|         ratio = trades / max(baseline_trades, 1)
   66|         if ratio < 1.3:
   67|             return "SAFE"
   68|         elif ratio < 1.8:
   69|             return "BALANCED"
   70|         else:
   71|             return "AGGRESSIVE"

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


============================== PACKET C-0112 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0112 (tier C) - root expansion.expansion_engine:ExpansionEngine.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExpansionEngine.__init__ -> save_expansion_configs [i]
- Called from: governance.expansion_integration:ExpansionGovernanceBridge.run

CODE (only these functions are under review; STUBS are context only)
### expansion.expansion_engine:save_expansion_configs  (src/expansion/expansion_engine.py:257-284)
  257| def save_expansion_configs(result: ExpansionResult, output_dir: str = "results/expansion"):
  258|     """
  259|     Persist ranked configs to disk with version suffix.
  260|     E.g.: results/expansion/v1_multi_2026_03_BALANCED.json
  261|     """
  262|     import os
  263|     os.makedirs(output_dir, exist_ok=True)
  264| 
  265|     base_version = require(
  266|         result.baseline["config"], "version",
  267|         section_name="expansion.baseline", consumer="save_expansion_configs",
  268|     )
  269|     saved = []
  270| 
  271|     for slot in result.configs:
  272|         name = slot["name"]
  273|         cfg = deepcopy(slot["config"])
  274|         cfg["version"] = f"{base_version}_{name.lower()}"
  275|         cfg["_expansion_metrics"] = slot["metrics"]
  276| 
  277|         path = Path(output_dir) / f"{cfg['version']}.json"
  278|         with open(path, "w") as f:
  279|             json.dump(cfg, f, indent=2)
  280|         saved.append(str(path))
  281|         log.info("Saved %s config: %s (trades=%d pnl=%.0f)",
  282|                  name, path, slot["trades"], slot["pnl"])
  283| 
  284|     return saved
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): ExpansionEngine.__init__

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


============================== PACKET C-0113 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0113 (tier C) - root expansion.expansion_engine:ExpansionEngine.run
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExpansionEngine.run -> ExpansionEngine._run_backtest -> ExpansionEngine._log_rejection -> ExpansionEngine._log_trace -> ExpansionEngine._build_ranked_configs -> ConfigMutator.get_value [i] -> ConfigMutator.mutate [i] -> Evaluator.passes_guardrails [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### expansion.expansion_engine:ExpansionEngine.run  (src/expansion/expansion_engine.py:42-171)
   42|     def run(
   43|         self,
   44|         base_config: dict,
   45|         expansion_plan: ExpansionPlan,
   46|         csv_paths: list[str],
   47|     ) -> ExpansionResult:
   48|         """
   49|         Args:
   50|             base_config: production config dict (not mutated)
   51|             expansion_plan: LLM-suggested or fallback expansion plan
   52|             csv_paths: list of instrument CSV paths for backtest
   53|         Returns:
   54|             ExpansionResult with ranked configs and full trace
   55|         """
   56|         from src.runtime.backtest_v2 import BacktestRunner
   57| 
   58|         # ── Baseline ──────────────────────────────────────────────────────────
   59|         baseline_metrics = self._run_backtest(BacktestRunner, base_config, csv_paths)
   60|         baseline_score = Evaluator.score(baseline_metrics, baseline_metrics)
   61|         target_trades = int(baseline_metrics.get("trades", 0) * self.target_multiplier)
   62| 
   63|         log.info(
   64|             "ExpansionEngine: baseline trades=%d pnl=%.0f drawdown=%.3f target_trades=%d",
   65|             baseline_metrics.get("trades", 0), baseline_metrics.get("total_pnl", 0),
   66|             baseline_metrics.get("max_drawdown", 0), target_trades,
   67|         )
   68| 
   69|         accepted: list[tuple[dict, dict, float, str]] = []  # (config, metrics, score, tier)
   70|         all_steps: list[ExpansionStep] = []
   71|         current_config = deepcopy(base_config)
   72|         step_counter = 0
   73| 
   74|         # ── Stepwise expansion ────────────────────────────────────────────────
   75|         for candidate in sorted(expansion_plan.candidates, key=lambda c: c.priority):
   76|             baseline_value = ConfigMutator.get_value(base_config, candidate.param)
   77| 
   78|             for _ in range(MAX_STEPS_PER_PARAM):
   79|                 step_counter += 1
   80|                 old_val = ConfigMutator.get_value(current_config, candidate.param)
   81| 
   82|                 try:
   83|                     new_config = ConfigMutator.mutate(
   84|                         current_config,
   85|                         candidate.param,
   86|                         candidate.direction,
   87|                         candidate.step,
   88|                         baseline_value=baseline_value,
   89|                     )
   90|                 except ValueError as e:
   91|                     log.warning("ConfigMutator: %s — skipping", e)
   92|                     break
   93| 
   94|                 new_val = ConfigMutator.get_value(new_config, candidate.param)
   95|                 if abs(new_val - old_val) < 1e-6:
   96|                     log.info("Param %s hit bound — stopping this candidate", candidate.param)
   97|                     break
   98| 
   99|                 metrics = self._run_backtest(BacktestRunner, new_config, csv_paths)
  100|                 score = Evaluator.score(metrics, baseline_metrics)
  101|                 passes, reason = Evaluator.passes_guardrails(metrics, baseline_metrics)
  102| 
  103|                 if not passes:
  104|                     step = ExpansionStep(
  105|                         step=step_counter,
  106|                         param=candidate.param,
  107|                         old_value=old_val,
  108|                         new_value=new_val,
  109|                         trades=metrics.get("trades", 0),
  110|                         pnl=metrics.get("total_pnl", 0.0),
  111|                         drawdown=metrics.get("max_drawdown", 0.0),
  112|                         score=score,
  113|                         status=f"rejected_{reason.split('(')[0].rstrip()}",
  114|                         reason=reason,
  115|                     )
  116|                     all_steps.append(step)
  117|                     self._log_rejection(step, new_config, metrics)
  118|                     log.info("Step %d REJECTED: %s", step_counter, reason)
  119|                     break  # stop expanding this param
  120| 
  121|                 tier = Evaluator.classify_config(
  122|                     score, baseline_score,
  123|                     metrics.get("trades", 0), baseline_metrics.get("trades", 0)
  124|                 )
  125| 
  126|                 step = ExpansionStep(
  127|                     step=step_counter,
  128|                     param=candidate.param,
  129|                     old_value=old_val,
  130|                     new_value=new_val,
  131|                     trades=metrics.get("trades", 0),
  132|                     pnl=metrics.get("total_pnl", 0.0),
  133|                     drawdown=metrics.get("max_drawdown", 0.0),
  134|                     score=score,
  135|                     status="accepted",
  136|                     reason=tier,
  137|                 )
  138|                 all_steps.append(step)
  139|                 self._log_trace(step)
  140|                 accepted.append((new_config, metrics, score, tier))
  141|                 current_config = new_config
  142| 
  143|                 log.info(
  144|                     "Step %d ACCEPTED: param=%s %.4f→%.4f trades=%d pnl=%.0f score=%.2f [%s]",
  145|                     step_counter, candidate.param, old_val, new_val,
  146|                     metrics.get("trades", 0), metrics.get("total_pnl", 0), score, tier
  147|                 )
  148| 
  149|                 if metrics.get("trades", 0) >= target_trades:
  150|                     log.info("Target trades=%d reached — stopping expansion", target_trades)
  151|                     step.status = "target_reached"
  152|                     break
  153| 
  154|         # ── Build output ──────────────────────────────────────────────────────
  155|         ranked_configs = self._build_ranked_configs(
  156|             base_config, baseline_metrics, accepted
  157|         )
  158| 
  159|         best_config = base_config
  160|         best_metrics = baseline_metrics
  161|         if accepted:
  162|             best = max(accepted, key=lambda x: x[2])
  163|             best_config, best_metrics = best[0], best[1]
  164| 
  165|         return ExpansionResult(
  166|             baseline={"config": base_config, "metrics": baseline_metrics},
  167|             configs=ranked_configs,
  168|             steps=all_steps,
  169|             best_config=best_config,
  170|             best_metrics=best_metrics,
  171|         )

### expansion.expansion_engine:ExpansionEngine._run_backtest  (src/expansion/expansion_engine.py:175-193)
  175|     def _run_backtest(self, BacktestRunner, config: dict, csv_paths: list[str]) -> dict:
  176|         """Run BacktestRunner across all csv_paths; aggregate metrics."""
  177|         total = {"trades": 0, "wins": 0, "losses": 0, "total_pnl": 0.0, "max_drawdown": 0.0}
  178|         runner = BacktestRunner(config)
  179|         for csv_path in csv_paths:
  180|             try:
  181|                 m = runner.run(csv_path)
  182|                 total["trades"] += m.trades
  183|                 total["wins"] += m.wins
  184|                 total["losses"] += m.losses
  185|                 total["total_pnl"] += m.total_pnl
  186|                 total["max_drawdown"] = max(total["max_drawdown"], m.max_drawdown)
  187|             except Exception as exc:
  188|                 log.warning("Backtest failed for %s: %s", csv_path, exc)
  189|         if total["trades"] > 0:
  190|             total["win_rate"] = total["wins"] / total["trades"]
  191|             total["expectancy"] = total["total_pnl"] / total["trades"]
  192|             total["fitness"] = total["win_rate"] * total["expectancy"]
  193|         return total

### expansion.expansion_engine:ExpansionEngine._log_rejection  (src/expansion/expansion_engine.py:240-254)
  240|     def _log_rejection(self, step: ExpansionStep, config: dict, metrics: dict):
  241|         _REJECTION_LOG.parent.mkdir(parents=True, exist_ok=True)
  242|         entry = {
  243|             "ts": datetime.now(timezone.utc).isoformat(),
  244|             "step": step.step,
  245|             "param": step.param,
  246|             "reason": step.reason,
  247|             "config": {k: v for k, v in config.items() if isinstance(v, (int, float, str, bool))},
  248|             "metrics": metrics,
  249|         }
  250|         try:
  251|             with open(_REJECTION_LOG, "a") as f:
  252|                 f.write(json.dumps(entry) + "\n")
  253|         except Exception as exc:
  254|             log.warning("Rejection log write failed: %s", exc)

### expansion.expansion_engine:ExpansionEngine._log_trace  (src/expansion/expansion_engine.py:228-238)
  228|     def _log_trace(self, step: ExpansionStep):
  229|         _TRACE_LOG.parent.mkdir(parents=True, exist_ok=True)
  230|         entry = {
  231|             "ts": datetime.now(timezone.utc).isoformat(),
  232|             **step.__dict__,
  233|         }
  234|         try:
  235|             with open(_TRACE_LOG, "a") as f:
  236|                 f.write(json.dumps(entry) + "\n")
  237|         except Exception as exc:
  238|             log.warning("Trace log write failed: %s", exc)

### expansion.expansion_engine:ExpansionEngine._build_ranked_configs  (src/expansion/expansion_engine.py:195-226)
  195|     def _build_ranked_configs(
  196|         self,
  197|         base_config: dict,
  198|         baseline_metrics: dict,
  199|         accepted: list,
  200|     ) -> list[dict]:
  201|         """Build SAFE / BALANCED / AGGRESSIVE config slots."""
  202|         tiers = {"SAFE": None, "BALANCED": None, "AGGRESSIVE": None}
  203| 
  204|         # Always include baseline as SAFE fallback
  205|         tiers["SAFE"] = {
  206|             "name": "SAFE",
  207|             "config": base_config,
  208|             "metrics": baseline_metrics,
  209|             "trades": baseline_metrics.get("trades", 0),
  210|             "pnl": baseline_metrics.get("total_pnl", 0.0),
  211|         }
  212| 
  213|         for cfg, metrics, score, tier in accepted:
  214|             slot = {
  215|                 "name": tier,
  216|                 "config": cfg,
  217|                 "metrics": metrics,
  218|                 "trades": metrics.get("trades", 0),
  219|                 "pnl": metrics.get("total_pnl", 0.0),
  220|             }
  221|             # Keep best score per tier
  222|             if tiers[tier] is None or score > tiers[tier].get("_score", -999):
  223|                 slot["_score"] = score
  224|                 tiers[tier] = slot
  225| 
  226|         return [v for v in tiers.values() if v is not None]

### expansion.config_mutator:ConfigMutator.mutate  (src/expansion/config_mutator.py:15-59)
   15|     def mutate(
   16|         config: dict,
   17|         param: str,
   18|         direction: str,
   19|         step: float,
   20|         baseline_value: float = None,
   21|     ) -> dict:
   22|         """
   23|         Args:
   24|             config: source config dict (not mutated)
   25|             param: config key to change
   26|             direction: "increase" | "decrease"
   27|             step: magnitude of change
   28|             baseline_value: original value for MAX_PARAM_CHANGE guard
   29|         Returns:
   30|             new config dict with single param changed
   31|         Raises:
   32|             ValueError if param not in config or bounds exceeded
   33|         """
   34|         if param not in config:
   35|             raise ValueError(f"ConfigMutator: param {param!r} not in config")
   36| 
   37|         new_config = deepcopy(config)
   38|         current = float(config[param])
   39| 
   40|         delta = step if direction == "increase" else -step
   41|         new_value = current + delta
   42| 
   43|         # Apply PARAM_BOUNDS clip
   44|         if param in PARAM_BOUNDS:
   45|             lo, hi = PARAM_BOUNDS[param]
   46|             new_value = max(lo, min(hi, new_value))
   47| 
   48|         # Apply MAX_PARAM_CHANGE guard from baseline
   49|         if baseline_value is not None:
   50|             total_change = abs(new_value - baseline_value)
   51|             if total_change > MAX_PARAM_CHANGE:
   52|                 # Clip to max allowed change from baseline
   53|                 if new_value < baseline_value:
   54|                     new_value = baseline_value - MAX_PARAM_CHANGE
   55|                 else:
   56|                     new_value = baseline_value + MAX_PARAM_CHANGE
   57| 
   58|         new_config[param] = round(new_value, 4)
   59|         return new_config

### expansion.evaluator:Evaluator.passes_guardrails  (src/expansion/evaluator.py:42-60)
   42|     def passes_guardrails(metrics: dict, baseline: dict) -> tuple[bool, str]:
   43|         """
   44|         Check hard stop conditions.
   45|         Returns (passes, reason_if_failed).
   46|         """
   47|         from src.expansion.policy_schema import MIN_PNL_RATIO, MAX_DRAWDOWN_RATIO
   48| 
   49|         pnl = metrics.get("total_pnl", 0.0)
   50|         drawdown = metrics.get("max_drawdown", 0.0)
   51|         baseline_pnl = baseline.get("total_pnl", 0.0)
   52|         baseline_dd = baseline.get("max_drawdown", 0.0)
   53| 
   54|         if baseline_pnl > 0 and pnl < baseline_pnl * MIN_PNL_RATIO:
   55|             return False, f"pnl_drop ({pnl:.0f} < {baseline_pnl * MIN_PNL_RATIO:.0f})"
   56| 
   57|         if baseline_dd > 0 and drawdown > baseline_dd * MAX_DRAWDOWN_RATIO:
   58|             return False, f"drawdown_exceeded ({drawdown:.3f} > {baseline_dd * MAX_DRAWDOWN_RATIO:.3f})"
   59| 
   60|         return True, ""
STUBS (callees outside this flow - signature + first docstring line only)
- expansion.evaluator:Evaluator.classify_config  src/expansion/evaluator.py:63  `def classify_config(score: float, baseline_score: float, trades: int, baseline_trades: int) -> str:`  - Classify a config into SAFE / BALANCED / AGGRESSIVE tier.
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
TRIVIAL (omitted, <= 4 lines): ConfigMutator.get_value

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
expansion.policy_schema.ExpansionResult, expansion.policy_schema.ExpansionStep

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


============================== PACKET C-0114 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0114 (tier C) - root expansion.llm_pattern_extractor:extract_expansion_plan
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): extract_expansion_plan -> _llm_extract -> _parse_candidates -> _fallback_plan -> save_expansion_plan [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### expansion.llm_pattern_extractor:extract_expansion_plan  (src/expansion/llm_pattern_extractor.py:38-67)
   38| def extract_expansion_plan(
   39|     base_config: dict,
   40|     baseline_metrics: dict,
   41|     trade_log_sample: list = None,
   42|     target_multiplier: float = 2.0,
   43| ) -> ExpansionPlan:
   44|     """
   45|     Call LLM with current config + metrics to get expansion directions.
   46|     Falls back to a deterministic conservative plan if LLM fails.
   47| 
   48|     Args:
   49|         base_config: current production config dict
   50|         baseline_metrics: BacktestMetrics dict from baseline run
   51|         trade_log_sample: optional list of recent trade dicts for context
   52|         target_multiplier: desired trade count multiplier (for context)
   53|     Returns:
   54|         ExpansionPlan with ordered candidates
   55|     """
   56|     try:
   57|         from src.config_layer.llm_inference_client import llm_chat
   58|         candidates = _llm_extract(base_config, baseline_metrics, trade_log_sample, target_multiplier, llm_chat)
   59|     except Exception as exc:
   60|         log.warning("LLM pattern extraction failed: %s — using fallback plan", exc)
   61|         candidates = _fallback_plan(base_config)
   62| 
   63|     return ExpansionPlan(
   64|         base_metrics=baseline_metrics,
   65|         candidates=candidates,
   66|         target_multiplier=target_multiplier,
   67|     )

### expansion.llm_pattern_extractor:_llm_extract  (src/expansion/llm_pattern_extractor.py:70-95)
   70| def _llm_extract(base_config, baseline_metrics, trade_log_sample, target_multiplier, llm_chat) -> list[ExpansionCandidate]:
   71|     """Call LLM and parse expansion candidates."""
   72|     context = {
   73|         "current_config": {k: v for k, v in base_config.items() if isinstance(v, (int, float, str))},
   74|         "baseline_metrics": baseline_metrics,
   75|         "target_multiplier": target_multiplier,
   76|         "trade_sample_count": len(trade_log_sample) if trade_log_sample else 0,
   77|     }
   78|     if trade_log_sample:
   79|         context["trade_sample"] = trade_log_sample[:20]  # cap context size
   80| 
   81|     user_msg = f"Config and metrics:\n{json.dumps(context, indent=2)}\n\nSuggest expansion directions."
   82| 
   83|     resp = llm_chat(
   84|         [
   85|             {"role": "system", "content": _SYSTEM_PROMPT},
   86|             {"role": "user", "content": user_msg},
   87|         ],
   88|         max_tokens=512,
   89|         temperature=0.1,  # low temp for deterministic output
   90|     )
   91| 
   92|     if not resp:
   93|         raise RuntimeError("Empty LLM response")
   94| 
   95|     return _parse_candidates(resp, base_config)

### expansion.llm_pattern_extractor:_parse_candidates  (src/expansion/llm_pattern_extractor.py:98-134)
   98| def _parse_candidates(resp: str, base_config: dict) -> list[ExpansionCandidate]:
   99|     """Extract and validate candidates from LLM JSON response."""
  100|     import re
  101|     m = re.search(r'\{.*\}', resp, re.DOTALL)
  102|     if not m:
  103|         raise ValueError("No JSON in LLM response")
  104| 
  105|     data = json.loads(m.group())
  106|     raw_candidates = data.get("expansion_candidates", [])
  107| 
  108|     candidates = []
  109|     for rc in raw_candidates[:3]:  # max 3
  110|         param = rc.get("param", "")
  111|         if param not in PARAM_BOUNDS:
  112|             log.warning("LLM suggested unknown param %r — skipping", param)
  113|             continue
  114|         if param not in base_config:
  115|             log.warning("Param %r not in base_config — skipping", param)
  116|             continue
  117| 
  118|         direction = rc.get("direction", "decrease")
  119|         step = float(rc.get("step", 0.05))
  120|         step = max(0.01, min(0.10, step))  # clip step to safe range
  121|         priority = int(rc.get("priority", len(candidates) + 1))
  122| 
  123|         lo, hi = PARAM_BOUNDS[param]
  124|         candidates.append(ExpansionCandidate(
  125|             param=param,
  126|             direction=direction,
  127|             step=step,
  128|             priority=priority,
  129|             floor=lo,
  130|             ceiling=hi,
  131|         ))
  132|         log.info("LLM expansion candidate: %s %s by %.3f (priority=%d)", direction, param, step, priority)
  133| 
  134|     return candidates

### expansion.llm_pattern_extractor:_fallback_plan  (src/expansion/llm_pattern_extractor.py:137-163)
  137| def _fallback_plan(base_config: dict) -> list[ExpansionCandidate]:
  138|     """
  139|     Conservative rule-based fallback when LLM is unavailable.
  140|     Always valid — uses minimum step sizes.
  141|     """
  142|     log.info("Using fallback expansion plan (LLM unavailable)")
  143|     candidates = []
  144|     priority = 1
  145| 
  146|     for param, step in [
  147|         ("fusion_min_score", 0.05),
  148|         ("zone_gate_threshold", 0.05),
  149|         ("body_ratio_min", 0.05),
  150|     ]:
  151|         if param in base_config and param in PARAM_BOUNDS:
  152|             lo, hi = PARAM_BOUNDS[param]
  153|             candidates.append(ExpansionCandidate(
  154|                 param=param,
  155|                 direction="decrease",
  156|                 step=step,
  157|                 priority=priority,
  158|                 floor=lo,
  159|                 ceiling=hi,
  160|             ))
  161|             priority += 1
  162| 
  163|     return candidates

### expansion.llm_pattern_extractor:save_expansion_plan  (src/expansion/llm_pattern_extractor.py:166-176)
  166| def save_expansion_plan(plan: ExpansionPlan, path: str = "results/expansion/expansion_plan.json"):
  167|     """Persist the expansion plan for audit + reproducibility."""
  168|     Path(path).parent.mkdir(parents=True, exist_ok=True)
  169|     data = {
  170|         "base_metrics": plan.base_metrics,
  171|         "target_multiplier": plan.target_multiplier,
  172|         "candidates": [c.__dict__ for c in plan.candidates],
  173|     }
  174|     with open(path, "w") as f:
  175|         json.dump(data, f, indent=2)
  176|     log.info("Expansion plan saved: %s", path)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.llm_inference_client:llm_chat  src/config_layer/llm_inference_client.py:185  `def llm_chat(`  - Multi-turn chat with the local inference server, with Groq fallback.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], expansion.policy_schema.ExpansionCandidate, expansion.policy_schema.ExpansionPlan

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


============================== PACKET C-0129 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0129 (tier C) - root monitoring.health_checker:_Handler.do_GET
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _Handler.do_GET -> _Handler.log_message [i] -> HealthChecker.start_background [i] -> HealthChecker.stop [i] -> main [i] -> HealthChecker.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### monitoring.health_checker:_Handler.do_GET  (src/monitoring/health_checker.py:126-140)
  126|     def do_GET(self) -> None:  # noqa: N802
  127|         if self.path in ("/health", "/"):
  128|             body = json.dumps({"status": "ok", "ts": _now_iso()}).encode()
  129|         elif self.path == "/status":
  130|             body = json.dumps(_collect_status(), indent=2).encode()
  131|         else:
  132|             self.send_response(404)
  133|             self.end_headers()
  134|             return
  135| 
  136|         self.send_response(200)
  137|         self.send_header("Content-Type", "application/json")
  138|         self.send_header("Content-Length", str(len(body)))
  139|         self.end_headers()
  140|         self.wfile.write(body)

### monitoring.health_checker:HealthChecker.start_background  (src/monitoring/health_checker.py:156-167)
  156|     def start_background(self) -> None:
  157|         """Start server in a daemon thread (non-blocking)."""
  158|         self._server = HTTPServer(("0.0.0.0", self._port), _Handler)
  159|         self._thread = threading.Thread(
  160|             target=self._server.serve_forever,
  161|             daemon=True,
  162|             name="health-checker",
  163|         )
  164|         self._thread.start()
  165|         logger.info(
  166|             "HealthChecker: listening on port %d (/health /status)", self._port
  167|         )

### monitoring.health_checker:main  (src/monitoring/health_checker.py:179-191)
  179| def main() -> None:
  180|     import argparse
  181|     parser = argparse.ArgumentParser(description="Tradelatest health checker")
  182|     parser.add_argument("--port", type=int, default=_DEFAULT_PORT)
  183|     args = parser.parse_args()
  184| 
  185|     checker = HealthChecker(port=args.port)
  186|     print(f"HealthChecker: starting on port {args.port} — Ctrl-C to stop")
  187|     server = HTTPServer(("0.0.0.0", args.port), _Handler)
  188|     try:
  189|         server.serve_forever()
  190|     except KeyboardInterrupt:
  191|         print("\nHealthChecker: stopped.")
STUBS (callees outside this flow - signature + first docstring line only)
- monitoring.health_checker:_now_iso  src/monitoring/health_checker.py:49  `def _now_iso() -> str:`
- monitoring.health_checker:_collect_status  src/monitoring/health_checker.py:53  `def _collect_status() -> dict:`  - Build the status payload. Never raises — errors are reported in-payload.
TRIVIAL (omitted, <= 4 lines): _Handler.log_message, HealthChecker.stop, HealthChecker.__init__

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

