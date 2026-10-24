
============================== PACKET B-0118 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0118 (tier B) - root governance.strategy_backtest:StrategyBacktester.run
- Intended behaviour (spec):
  [data_ingestion.ohlcv_schema] (authority: src/data_ingestion/ohlcv_schema.py module docstring)
  - Single source of truth for the historical-data column contract: six mandatory fields, no defaults, no auto-generation, no column substitution, no zero/one-fill.
  - Missing column, or NaN / non-numeric / negative volume / inconsistent high-low values, is a schema violation and must fail fast.
  - Three phases: PRESENCE (six columns exist), INTEGRITY (no NaN, volume >= 0, high/low consistent), PROVENANCE (require_reviewed_clock).
  - parse_ohlcv_timestamp accepts only OHLCV_DATE_FORMATS (the %d/%m/%Y %H:%M entry is day-first); an unparseable timestamp is a schema violation.
  [governance.strategy_backtest] (authority: src/governance/strategy_backtest.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - strategy_backtest.py ================================================================================ StrategyBacktester — per-strategy historical performance measurement.
  - Loads M15 OHLCV CSV data, runs the FeaturePipeline to derive indicators, then simulates each of the 10 strategies candle-by-candle. Trades are forward- simulated: for each BUY/SELL signal the next max_forward_candles bars are scanned to see if price hits TP (win) or SL (loss) first.
  - Returns per-strategy metrics compatible with MultiStrategyValidator and the governance ValidationReport format.
  - Usage ----- from governance.strategy_backtest import StrategyBacktester
  - bt = StrategyBacktester(pair="EURUSD", timeframe="M15") results = bt.run("data/EURUSD_M15.csv") # results: {strategy_id: StrategyMetrics}
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StrategyBacktester.run -> validate_ohlcv_frame -> StrategyBacktester._row_to_features -> StrategyMetrics.finalise [i] -> StrategyMetrics._compute_score
- Called from: features.feature_pipeline:FeaturePipeline._validate_input, research.synthetic.story_builder:build_story, scripts.research.certify_xauusd_corpus:certify, scripts.research.erp_synth_4h_trace:produce_compare
KNOWN (already recorded - do NOT re-report these):
- F-118: Candle-pattern observations (pin / hammer / shooting star / doji variants / engulfing / inside bar / compression / rejection intensity) are 

CODE (only these functions are under review; STUBS are context only)
### governance.strategy_backtest:StrategyBacktester.run  (src/governance/strategy_backtest.py:139-260)
  139|     def run(self, csv_path: str) -> Dict[str, StrategyMetrics]:
  140|         """
  141|         Run all 10 strategies against a CSV file.
  142| 
  143|         Returns {strategy_id: StrategyMetrics} for every strategy class
  144|         registered in _STRATEGY_CLASSES.
  145|         """
  146|         # CH-corpus-ssot (2026-10-08): candles from the authoritative corpus (corpus_store.load),
  147|         # the same admitted, hashed bytes every other consumer of this corpus sees.
  148|         from data_ingestion.corpus_store import load as corpus_load
  149| 
  150|         try:
  151|             self.corpus = corpus_load(csv_path, sequence_check=False)
  152|         except (FileNotFoundError, OSError) as exc:
  153|             logger.warning("StrategyBacktester: cannot open %s: %s", csv_path, exc)
  154|             return {}
  155|         df = self.corpus.frame(parse_dates=["timestamp"])
  156|         if len(df) < self._warmup + self._max_fwd + 10:
  157|             logger.warning(
  158|                 "StrategyBacktester: CSV too short (%d rows) for %s — skipping.",
  159|                 len(df), csv_path,
  160|             )
  161|             return {}
  162| 
  163|         logger.info(
  164|             "StrategyBacktester: loaded %d candles from %s", len(df), csv_path
  165|         )
  166| 
  167|         # Strict schema gate — fail fast on a malformed source (raises, never
  168|         # swallowed by the FeaturePipeline try-block below).
  169|         validate_ohlcv_frame(df, source=f"Historical dataset {csv_path}")
  170| 
  171|         pipeline = FeaturePipeline(df)
  172|         try:
  173|             features_df, _ = pipeline.run()
  174|         except Exception as exc:
  175|             logger.warning("StrategyBacktester: FeaturePipeline failed: %s", exc)
  176|             return {}
  177| 
  178|         # Instantiate all strategy objects
  179|         strategies = {}
  180|         for sid, cls in _STRATEGY_CLASSES.items():
  181|             try:
  182|                 strategies[sid] = cls(pair=self._pair, timeframe=self._tf)
  183|             except Exception as exc:
  184|                 logger.warning("StrategyBacktester: cannot init %s: %s", sid, exc)
  185| 
  186|         metrics: Dict[str, StrategyMetrics] = {
  187|             sid: StrategyMetrics(strategy_id=sid) for sid in strategies
  188|         }
  189| 
  190|         highs  = features_df["high"].values
  191|         lows   = features_df["low"].values
  192|         n      = len(features_df)
  193| 
  194|         for i in range(self._warmup, n - self._max_fwd):
  195|             row = features_df.iloc[i]
  196|             # Build canonical feature dict — identical format to BacktestRunner.
  197|             # This ensures governance validation uses the same feature contract
  198|             # as production.  Strategy-specific extras are merged on top.
  199|             feat = {f: float(row.get(f, 0.0)) for f in CANONICAL_FEATURES}
  200|             feat.update(self._row_to_features(row))
  201|             candle = {
  202|                 "open":   float(row["open"]),
  203|                 "high":   float(row["high"]),
  204|                 "low":    float(row["low"]),
  205|                 "close":  float(row["close"]),
  206|                 "volume": float(row["volume"]),
  207|             }
  208| 
  209|             for sid, strategy in strategies.items():
  210|                 try:
  211|                     result = strategy.compute(feat, candle)
  212|                 except Exception:
  213|                     continue
  214| 
  215|                 if not result.is_actionable():
  216|                     continue
  217|                 if result.entry <= 0.0 or result.sl <= 0.0 or result.tp <= 0.0:
  218|                     continue
  219| 
  220|                 # Forward-scan for SL/TP hit
  221|                 win, loss = False, False
  222|                 for j in range(i + 1, min(i + 1 + self._max_fwd, n)):
  223|                     h, l = highs[j], lows[j]
  224|                     if result.signal == "BUY":
  225|                         if h >= result.tp:
  226|                             win = True; break
  227|                         if l <= result.sl:
  228|                             loss = True; break
  229|                     else:  # SELL
  230|                         if l <= result.tp:
  231|                             win = True; break
  232|                         if h >= result.sl:
  233|                             loss = True; break
  234| 
  235|                 m = metrics[sid]
  236|                 m.trade_count += 1
  237|                 if win:
  238|                     m.win_count    += 1
  239|                     m.gross_profit += result.tp_inr
  240|                     m.total_pnl_inr += result.tp_inr
  241|                 elif loss:
  242|                     m.loss_count   += 1
  243|                     m.gross_loss   += result.sl_inr
  244|                     m.total_pnl_inr -= result.sl_inr
  245|                 else:
  246|                     m.timeout_count += 1
  247| 
  248|                 # Running drawdown tracker (simplified: worst contiguous loss run)
  249|                 if m.total_pnl_inr < 0 and abs(m.total_pnl_inr) > m.max_drawdown:
  250|                     m.max_drawdown = abs(m.total_pnl_inr)
  251| 
  252|         for m in metrics.values():
  253|             m.finalise()
  254|             logger.info(
  255|                 "StrategyBacktester: %s | trades=%d win_rate=%.1f%% PF=%.2f score=%.3f",
  256|                 m.strategy_id, m.trade_count, m.win_rate * 100,
  257|                 m.profit_factor, m.score,
  258|             )
  259| 
  260|         return metrics

### data_ingestion.ohlcv_schema:validate_ohlcv_frame  (src/data_ingestion/ohlcv_schema.py:255-279)
  255| def validate_ohlcv_frame(df, *, source: str = "Historical dataset") -> None:
  256|     """
  257|     Full value-integrity gate for a DataFrame. Assumes the six columns have
  258|     already been numerically coerced by the caller (``pd.to_numeric(...,
  259|     errors="coerce")``) so that any unparseable cell surfaces as NaN and is
  260|     caught here rather than silently masked.
  261|     """
  262|     require_ohlcv_columns(df.columns, source=source)
  263| 
  264|     cols = list(_REQUIRED_ORDER)
  265|     if df[cols].isnull().any().any():
  266|         raise ValueError(
  267|             f"{source} contains NaN/empty values in required OHLCV columns"
  268|         )
  269|     if (df["volume"] < 0).any():
  270|         raise ValueError(f"{source} contains negative volume")
  271| 
  272|     hi, lo, op, cl = df["high"], df["low"], df["open"], df["close"]
  273|     inconsistent = (
  274|         (hi < lo) | (hi < op) | (hi < cl) | (lo > op) | (lo > cl)
  275|     )
  276|     if inconsistent.any():
  277|         raise ValueError(
  278|             f"{source} contains inconsistent candles (high/low vs open/close)"
  279|         )

### governance.strategy_backtest:StrategyBacktester._row_to_features  (src/governance/strategy_backtest.py:263-342)
  263|     def _row_to_features(row: "pd.Series") -> dict:
  264|         """Convert a FeaturePipeline output row to strategy feature dict."""
  265|         def _f(key, default=0.0):
  266|             v = row.get(key, default)
  267|             return float(v) if v is not None and str(v) not in ("nan", "NaN") else default
  268| 
  269|         def _b(key):
  270|             v = row.get(key, 0.0)
  271|             try:
  272|                 return bool(float(v) > 0.5)
  273|             except (TypeError, ValueError):
  274|                 return False
  275| 
  276|         # Map numeric session encoding back to canonical strings. SESSION_UNKNOWN=-1.0
  277|         # must not silently coerce to "london" (which would re-introduce the exact
  278|         # contamination Phase-Integrity Phase 4 removed). Unknown values flow through
  279|         # as "unknown" so downstream gates (e.g. trap_validator allowed_sessions)
  280|         # reject rather than misclassify.
  281|         session_val = row.get("session", "unknown")
  282|         if isinstance(session_val, (int, float)):
  283|             session_map = {0: "asia", 1: "london", 2: "new_york", 3: "overlap"}
  284|             session_val = session_map.get(int(session_val), "unknown")
  285| 
  286|         vol_regime = row.get("volatility_regime", "RANGING")
  287|         if isinstance(vol_regime, (int, float)):
  288|             vol_regime = "RANGING"
  289| 
  290|         return {
  291|             # Six OHLCV fields are guaranteed present + numeric by the upstream
  292|             # validate_ohlcv_frame() gate — strict access, no default.
  293|             "open":   float(row["open"]),   "high":  float(row["high"]),
  294|             "low":    float(row["low"]),    "close": float(row["close"]),
  295|             "volume": float(row["volume"]),
  296|             "atr":    _f("atr"),
  297|             "rsi_14": _f("rsi_14"),
  298|             "trend_bias":   str(
  299|                 {-1: "bearish", 0: "neutral", 1: "bullish"}.get(
  300|                     int(_f("trend_bias", 0)), "neutral"
  301|                 )
  302|             ),
  303|             "sweep_detected":   _b("sweep_detected"),
  304|             "break_of_structure": abs(float(row.get("break_of_structure", 0.0))) > 0.5,
  305|             "higher_high":      _b("higher_high"),
  306|             "lower_low":        _b("lower_low"),
  307|             "swing_high":       _f("last_swing_high_price"),
  308|             "swing_low":        _f("last_swing_low_price"),
  309|             "disp_strength":    _f("disp_strength"),
  310|             "retest_depth":     _f("retest_depth"),
  311|             "candles_since_sweep": int(_f("candles_since_sweep")),
  312|             "body_ratio":       _f("body_ratio"),
  313|             "liquidity_sweep":  _b("liquidity_sweep"),
  314|             "double_sweep":     _b("double_sweep"),
  315|             "volume_ratio":     _f("volume_ratio", 1.0),
  316|             "momentum_score":   _f("momentum_score"),
  317|             "bb_upper":         _f("bb_upper"),
  318|             "bb_lower":         _f("bb_lower"),
  319|             # Schema v8.0 (CH-candle-pattern-observations-v8): real producers replace the old
  320|             # "upper wick non-zero" proxy and the constant False. rejection_wick = any registered
  321|             # wick-rejection observation (FM-105..108); is_inside_bar = FM-114.
  322|             "rejection_wick":   (_b("pin_lower") or _b("pin_upper")
  323|                                  or _b("hammer") or _b("shooting_star")),
  324|             "is_inside_bar":    _b("inside_bar"),
  325|             "ema_fast":         _f("ema_fast"),
  326|             "ema_slow":         _f("ema_slow"),
  327|             "ema_spread":       _f("ema_spread"),
  328|             "body_size":        _f("body_size"),
  329|             "candle_range":     _f("candle_range"),
  330|             "pattern_score":    0.5,
  331|             "session":          session_val,
  332|             "hour_of_day":      _f("hour_of_day"),
  333|             "macd_line":        _f("macd_line"),
  334|             "macd_signal":      _f("macd_signal"),
  335|             "macd_hist_z":      _f("macd_hist_z"),
  336|             "macd_hist_raw":    _f("macd_hist_raw"),
  337|             "zone_strength":    0.5,
  338|             "trend_strength_z":   _f("trend_strength_z"),
  339|             "volatility_ratio": _f("volatility_ratio", 1.0),
  340|             "volatility_regime": str(vol_regime),
  341|             "spread_pct":       0.0001,
  342|         }

### governance.strategy_backtest:StrategyMetrics.finalise  (src/governance/strategy_backtest.py:71-79)
   71|     def finalise(self) -> None:
   72|         decided = self.win_count + self.loss_count
   73|         if decided > 0:
   74|             self.win_rate = round(self.win_count / decided, 4)
   75|         if self.gross_loss > 0:
   76|             self.profit_factor = round(self.gross_profit / self.gross_loss, 3)
   77|         if self.trade_count > 0:
   78|             self.expectancy_inr = round(self.total_pnl_inr / self.trade_count, 2)
   79|         self.score = self._compute_score()

### governance.strategy_backtest:StrategyMetrics._compute_score  (src/governance/strategy_backtest.py:81-89)
   81|     def _compute_score(self) -> float:
   82|         """Composite score in [0, 1] used by MultiStrategyValidator."""
   83|         if self.trade_count < 5:
   84|             return 0.0
   85|         wr_score  = min(1.0, max(0.0, (self.win_rate - 0.30) / 0.40))
   86|         pf_score  = min(1.0, max(0.0, (self.profit_factor - 1.0) / 2.0))
   87|         dd_score  = max(0.0, 1.0 - self.max_drawdown / 50_000.0)
   88|         vol_score = min(1.0, self.trade_count / 30.0)
   89|         return round(0.35 * wr_score + 0.30 * pf_score + 0.20 * dd_score + 0.15 * vol_score, 4)
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28], ?.frame[2], ?.is_actionable[2], _f, cls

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


============================== PACKET B-0409 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0409 (tier B) - root governance.concept_grounding:MeaningPlane.consumers
- Intended behaviour (spec):
  [semantics.consumers] (authority: src/semantics/consumers.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Derived consumers of v2 concepts (I-14, spec §15 G-4). Evidence class HEURISTIC, never PROVEN.
  - A module under src/ (outside src/semantics/) consumes a concept when its AST reads one of the concept's representations:
  - feature slot (producer feature_pipeline) a string constant equal to the slot name `Owner.MEMBER` with an upper-case member the attribute access Owner.MEMBER `Owner.attr` with a capitalised owner an access .attr in a module that also names Owner `lower.KIND` (e.g. events.RESET) a string constant equal to KIND bare `Owner` the name Owner
  - A homonym (another class's .status, a string "atr" meaning something else) can produce a false consumer. That is why the result is HEURISTIC: it lists where to look, not what is proven.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ModuleFacts.__init__ -> _matches [i]
- Called from: semantics.consumers:_facts, semantics.consumers:representation_consumers

CODE (only these functions are under review; STUBS are context only)
### semantics.consumers:_matches  (src/semantics/consumers.py:69-83)
   69| def _matches(producer: str, key: str, facts: _ModuleFacts) -> bool:
   70|     base = key.split("[", 1)[0]
   71|     if producer == "feature_pipeline":
   72|         return base in facts.strings
   73|     if "." not in base:
   74|         return base in facts.names or base in facts.attrs
   75|     owner, attr = base.split(".", 1)
   76|     if "." in attr:
   77|         return False
   78|     if not owner[:1].isupper():
   79|         return attr in facts.strings
   80|     if attr.isupper():
   81|         return (owner, attr) in facts.pairs
   82|     named = owner in facts.names or owner in facts.attrs
   83|     return named and attr in facts.attrs
TRIVIAL (omitted, <= 4 lines): _ModuleFacts.__init__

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


============================== PACKET B-0410 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0410 (tier B) - root semantics.execution.approval:from_crt_reset
- Intended behaviour (spec):
  [semantics.execution.approval] (authority: src/semantics/execution/approval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - DEX-04 approval. A rail's verdict on one plan, supplied by the caller (no rail is run here).
  - The rail is identity-bearing: the CRT engine and planner+Ultron approve different populations (F-103). A FILTERED verdict ends the plan or position only; it never touches the thesis (I-3).
  [semantics.identity] (authority: src/semantics/identity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Identity contract (SEMANTIC_OS_V2_MEANING_PLANE.md §5).
  - SEMANTIC = (concept_id, kind, reference, timeframe, clock, availability_rule) PARAMETERIZATION= identity-bearing parameters only -> parameterization_id SETTINGS = config_hash / config_version (lineage; never identity) REPRESENTATION = SEMANTIC + parameterization_id + producer_id + encoding + schema_version INSTANCE = SEMANTIC + parameterization_id + instance_key (NO producer: engine and resolver describing the same bar are two representations, never one id — L3 §7.2 forbidden equality)
  - `parameterization_id` reuses `crt_identity_schema.derive_constructor_id` (the canonical-JSON sha256 the frozen L3 contract already uses for constructor identity) so both ids share one discipline.
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): from_crt_reset -> match_terminal -> load_terminal_reason_map -> _pid -> parameterization_id
- Called from: semantics.execution.approval:approved, semantics.execution.approval:from_ultron, semantics.execution.carry:carry, semantics.execution.fill:fill, semantics.execution.portfolio:admit

CODE (only these functions are under review; STUBS are context only)
### semantics.execution.approval:from_crt_reset  (src/semantics/execution/approval.py:48-53)
   48| def from_crt_reset(reason: str, bar: int) -> Approval:
   49|     """A CRT-rail filter. The reason must map to class FILTERED; any other class is not a verdict."""
   50|     entry = match_terminal(reason)
   51|     if entry.get("class") != TerminalClass.FILTERED.value:
   52|         raise ValueError(f"DEX-04 reason {reason!r} maps to {entry.get('class')}, not FILTERED")
   53|     return Approval(APPROVAL, _pid(CRT_ENGINE), bar, CRT_ENGINE, FILTERED, str(entry["code"]), bar, reason)

### semantics.registry:match_terminal  (src/semantics/registry.py:118-140)
  118| def match_terminal(reason: str, entries: Optional[Sequence[Mapping[str, Any]]] = None) -> dict:
  119|     """Longest matching entry. Exact wins a tie of equal length. Unmatched raises."""
  120|     table = list(entries) if entries is not None else load_terminal_reason_map()["entries"]
  121|     best = None
  122|     best_rank = (-1, -1)
  123|     for entry in table:
  124|         token = str(entry.get("reason", ""))
  125|         mode = entry.get("match")
  126|         if mode == "exact":
  127|             hit = reason == token
  128|         elif mode == "prefix":
  129|             hit = reason.startswith(token)
  130|         else:
  131|             continue
  132|         if not hit:
  133|             continue
  134|         rank = (len(token), 1 if mode == "exact" else 0)
  135|         if rank > best_rank:
  136|             best = entry
  137|             best_rank = rank
  138|     if best is None:
  139|         raise UnmatchedTerminalReason(reason)
  140|     return dict(best)

### semantics.identity:parameterization_id  (src/semantics/identity.py:44-61)
   44| def parameterization_id(
   45|     concept_id: str,
   46|     params: Mapping[str, Any],
   47|     identity_bearing: Iterable[str],
   48| ) -> str:
   49|     """Hash of the identity-bearing parameter VALUES only.
   50| 
   51|     A settings change that alters an identity-bearing value yields a new id (I-17); a change to
   52|     any other key does not. A missing identity-bearing key is an error, never a default.
   53|     """
   54|     names = sorted(set(identity_bearing))
   55|     missing = [n for n in names if n not in params]
   56|     if missing:
   57|         raise KeyError(f"{concept_id}: identity-bearing parameter(s) missing: {missing}")
   58|     return derive_constructor_id({
   59|         "construction": concept_id,
   60|         "invocation": {n: params[n] for n in names},
   61|     })
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.registry:_load  src/semantics/registry.py:92  `def _load(path: Path) -> dict:`
- config_layer.crt_identity_schema:derive_constructor_id  src/config_layer/crt_identity_schema.py:464  `def derive_constructor_id(parameterization: Mapping[str, Any]) -> str:`  - sha256 over the canonical JSON of {construction, invocation}.
TRIVIAL (omitted, <= 4 lines): load_terminal_reason_map, _pid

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


============================== PACKET B-0411 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0411 (tier B) - root semantics.execution.approval:from_ultron
- Intended behaviour (spec):
  [semantics.execution.approval] (authority: src/semantics/execution/approval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - DEX-04 approval. A rail's verdict on one plan, supplied by the caller (no rail is run here).
  - The rail is identity-bearing: the CRT engine and planner+Ultron approve different populations (F-103). A FILTERED verdict ends the plan or position only; it never touches the thesis (I-3).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): from_ultron -> approved
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.execution.approval:from_ultron  (src/semantics/execution/approval.py:56-66)
   56| def from_ultron(result: Mapping[str, Any], bar: int) -> Approval:
   57|     """UltronRiskGate.evaluate returns decision approve | reject; a reject names risk_reason."""
   58|     decision = result.get("decision")
   59|     if decision == "approve":
   60|         return approved(PLANNER_ULTRON, bar)
   61|     if decision == "reject":
   62|         reason = result.get("risk_reason")
   63|         if not isinstance(reason, str) or not reason:
   64|             raise ValueError("DEX-04 an Ultron reject must carry risk_reason")
   65|         return Approval(APPROVAL, _pid(PLANNER_ULTRON), bar, PLANNER_ULTRON, FILTERED, reason, bar, reason)
   66|     raise ValueError(f"DEX-04 Ultron decision {decision!r} is neither approve nor reject")
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.execution.approval:_pid  src/semantics/execution/approval.py:38  `def _pid(rail: str) -> str:`
TRIVIAL (omitted, <= 4 lines): approved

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


============================== PACKET B-0412 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0412 (tier B) - root semantics.execution.carry:carry
- Intended behaviour (spec):
  [semantics.execution.carry] (authority: src/semantics/execution/carry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - DEX-08 carry. Overnight swap for the broker days a position is held.
  - A night is a broker-server rollover: each broker date that has bars, after the fill bar's date, up to and including the exit bar's date (weekends without bars add none; MT5 bar stamps are server time, F-066). The calibration's triple-swap weekday counts 3. Unmeasured swap or weekday with at least one night is None, never 0; zero nights is a real 0. The price comes from ComponentCostModel.cost_price itself: (with nights) - (without nights).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): carry -> rollover_dates -> _day
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.execution.carry:carry  (src/semantics/execution/carry.py:56-93)
   56| def carry(
   57|     model: ComponentCostModel,
   58|     position: Position,
   59|     *,
   60|     fill_timestamp: object,
   61|     held_bars: Sequence,
   62|     triple_swap_weekday: Optional[int],
   63|     calendar=None,
   64| ) -> Optional[Carry]:
   65|     """`held_bars` are the bars after the fill (each with .index and .timestamp).
   66| 
   67|     None when the position is not CLOSED, or when it crossed a night and the swap or the
   68|     triple-swap weekday (0 = Monday … 6 = Sunday) is unmeasured.
   69|     """
   70|     if position.state != CLOSED or position.exit_bar is None:
   71|         return None
   72|     source = model.source
   73|     if not isinstance(source, str) or not source:
   74|         raise ValueError("DEX-08 cost_source is empty")
   75|     pid = parameterization_id(CARRY, {"cost_source": source}, ("cost_source",))
   76|     days = rollover_dates(fill_timestamp, held_bars, position.exit_bar, calendar)
   77|     if not days:
   78|         return Carry(CARRY, pid, position.exit_bar, 0, 0, 0.0, 0.0, source)
   79|     if triple_swap_weekday is None:
   80|         return None
   81|     if type(triple_swap_weekday) is not int or not 0 <= triple_swap_weekday <= 6:
   82|         raise ValueError(f"DEX-08 triple_swap_weekday {triple_swap_weekday!r} must be an int 0..6")
   83|     weighted = sum(3 if d.weekday() == triple_swap_weekday else 1 for d in days)
   84|     direction = "long" if position.direction.value == "LONG" else "short"
   85|     exit_kind = "SL_HIT" if position.stop_exit else "TP_HIT"
   86|     try:
   87|         with_nights = model.cost_price(exit_kind=exit_kind, direction=direction, nights_held=weighted)
   88|         without = model.cost_price(exit_kind=exit_kind, direction=direction, nights_held=0)
   89|     except UnmeasuredCostError:
   90|         return None
   91|     price = float(with_nights - without)
   92|     return Carry(CARRY, pid, position.exit_bar, len(days), weighted, price,
   93|                  price / position.risk_distance, source)

### semantics.execution.carry:rollover_dates  (src/semantics/execution/carry.py:47-53)
   47| def rollover_dates(fill_timestamp: object, held_bars: Sequence, exit_bar: int, calendar=None) -> list:
   48|     """Market dates crossed: distinct bar dates after the fill date, up to the exit bar
   49|     (bars are canonical UTC; `calendar` supplies the market day, None = UTC dates)."""
   50|     start = _day(fill_timestamp, calendar)
   51|     days = sorted({_day(b.timestamp, calendar) for b in held_bars
   52|                    if b.index <= exit_bar and _day(b.timestamp, calendar) > start})
   53|     return days

### semantics.execution.carry:_day  (src/semantics/execution/carry.py:38-44)
   38| def _day(stamp: object, calendar=None) -> date:
   39|     if isinstance(stamp, datetime):
   40|         # canonical UTC -> the market day (swap rolls at the calendar's day boundary)
   41|         return (calendar.wall(stamp) if calendar is not None else stamp).date()
   42|     if isinstance(stamp, date):
   43|         return stamp
   44|     raise TypeError(f"DEX-08 bar timestamp {stamp!r} is not a datetime")
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- research.costs:ComponentCostModel.cost_price  src/research/costs.py:227  `def cost_price(`  - Round-trip cost in PRICE units per unit traded.
- features.market_calendar:CalendarSpec.wall  src/features/market_calendar.py:52  `def wall(self, utc: datetime) -> datetime:`  - Naive UTC -> naive calendar wall time (day starts at wall 00:00).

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


============================== PACKET B-0414 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0414 (tier B) - root semantics.integration.checks:run_checks
- Intended behaviour (spec):
  [semantics.execution.position] (authority: src/semantics/execution/position.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - DEX-05 position under DEX-06 exit schedule and DEX-07 exit rule.
  - The resting exits (stop, TP1 partial, trailed runner, TP2, stop first on a shared bar) ARE `research.oracle.multi_tp_walk`; nothing here re-walks them. A DEX-07 rule that fires on the k-th bar after the fill closes the position at that bar's close AFTER the bar's resting fills (after_resting_fills). That is exactly a walk truncated to k bars with TIMEOUT_MARK_TO_CLOSE: the walk settles every bar's stop/targets first and marks the remainder at the last close.
  - The thesis invalidation is recorded on the thesis by slice-2 code (mark_failed) whatever the rule says; this module only reads it (D3-1). Closing a position never changes the thesis.
  [semantics.integration.checks] (authority: src/semantics/integration/checks.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Comparators: what the engine did on each bar vs what the v2 concept contracts say.
  - Verdicts (closed): AGREE engine and contract say the same thing EXPECTED_DIVERGENCE they differ, and the difference is a divergence already RECORDED on the concept (named by an explicit (concept_id, surface) attribution that must exist in concept_contracts.yaml, or attribution raises) UNEXPLAINED they differ and no recorded divergence explains it: a candidate semantic defect, in the engine OR in the contract OR in the semantics implementation NOT_CHECKABLE no comparator can decide (missing input, no implementation)
  - Every comparator reads engine facts recorded by observe.py and computes the contract side with the src/semantics implementations; nothing here re-implements engine logic. Not a performance run: no row aggregates P&L.
  [semantics.market.events] (authority: src/semantics/market/events.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Market EVENTS: things that happen on one bar, always with a reference.
  - MKT-E01 sweep GP-04 on a liquidity level (strict tie, founding is a parameter) MKT-E02 structure_break onset of a structural_position change (consumption = "onset"; "once_per_level" is PROPOSED and not implemented) MKT-E06 zone_touch GP-05, first bar strictly after the zone is available MKT-E07 zone_break GP-02 on the zone's far edge (same bar as availability is allowed) MKT-E08 level_pierce GP-01 on a level (today's higher_high / lower_low) MKT-E10 retrace_breach GP-02 against the move, on a MKT-L02 retracement MKT-E11 extension_reach GP-03 with the move, on a MKT-L02 extension MKT-E12 clock_
  - An EVENT never persists (I-1): it is emitted for exactly one bar. This module takes primitives (prices, available_at). It does not import zones.
  [semantics.market.levels] (authority: src/semantics/market/levels.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MKT-L01 liquidity_level and MKT-L02 derived_level.
  - A LEVEL is a price the market defined. It never carries a role (objective / stop): roles are Trading-layer bindings onto a level (I-10).
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _first -> exit_schedule [i] -> check_feature_slots [i] -> _contract_series -> _param -> _is_config_ref -> swing_levels -> level_lifecycle
- Called from: semantics.execution.position:_rule_firings, semantics.integration.checks:check_positions, semantics.integration.checks:run_checks, semantics.market.conditions:two_sided_sweep, semantics.registry:_bound_value
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### semantics.execution.position:_first  (src/semantics/execution/position.py:157-162)
  157| def _first(bars: Sequence, predicate) -> Optional[int]:
  158|     """1-based position of the first bar satisfying the predicate."""
  159|     for k, bar in enumerate(bars, start=1):
  160|         if predicate(bar):
  161|             return k
  162|     return None

### semantics.execution.position:exit_schedule  (src/semantics/execution/position.py:121-132)
  121| def exit_schedule(partial_fraction: float, trail_fraction: float, *, plan_bar: int,
  122|                   tie_break: str = STOP_FIRST) -> ExitSchedule:
  123|     if not 0.0 < float(partial_fraction) <= 1.0:
  124|         raise ValueError(f"DEX-06 partial_fraction {partial_fraction!r} must be in (0, 1]")
  125|     if not 0.0 <= float(trail_fraction) <= 1.0:
  126|         raise ValueError(f"DEX-06 trail_fraction {trail_fraction!r} must be in [0, 1]")
  127|     if tie_break != STOP_FIRST:
  128|         raise ValueError(f"DEX-06 tie_break {tie_break!r} is outside ['{STOP_FIRST}']")
  129|     params = {"partial_fraction": float(partial_fraction), "trail_fraction": float(trail_fraction),
  130|               "tie_break": tie_break}
  131|     pid = parameterization_id(EXIT_SCHEDULE, params, tuple(params))
  132|     return ExitSchedule(EXIT_SCHEDULE, pid, plan_bar, float(partial_fraction), float(trail_fraction), tie_break)

### semantics.integration.checks:check_feature_slots  (src/semantics/integration/checks.py:744-783)
  744| def check_feature_slots(ctx: CheckContext, shards: dict) -> list[Row]:
  745|     from collections import Counter
  746| 
  747|     from semantics.integration.observe import ts_key
  748| 
  749|     rows = []
  750|     for shard in shards.values():
  751|         if shard.get("producer_id") != "feature_pipeline":
  752|             continue
  753|         reps = shard.get("representations") or {}
  754|         if ctx.features is None or ctx.history is None:
  755|             return rows + [Row("C7", rep.get("concept_id"), None, NOT_CHECKABLE, key, None,
  756|                                "the run's feature frame was not observed") for key, rep in reps.items()]
  757|         active = {}
  758|         for key, rep in reps.items():
  759|             spec = _SLOT_COMPARATORS.get(key)
  760|             if spec is None:
  761|                 rows.append(Row("C7", rep.get("concept_id"), None, NOT_CHECKABLE, key, None,
  762|                                 "no src/semantics implementation to compare this slot with"))
  763|             elif spec[0] != rep.get("concept_id"):
  764|                 raise KeyError(f"C7 comparator for {key} is written for {spec[0]}, the shard maps {rep.get('concept_id')}")
  765|             else:
  766|                 active[key] = spec
  767|         cs = _contract_series(ctx.history, shard)
  768|         engine_bar = {ts_key(b["candle"]["timestamp"]): b["bar"] for b in ctx.bars if b.get("candle")}
  769|         agreed: Counter = Counter()
  770|         for i, ts in enumerate(ctx.history["timestamp"]):
  771|             slot = ctx.features.get(ts)
  772|             if slot is None or ts not in engine_bar:
  773|                 continue
  774|             for key, (cid, cmp) in active.items():
  775|                 for out in cmp(ctx, cs, i, engine_bar[ts], key, cid, slot):
  776|                     if isinstance(out, tuple):
  777|                         agreed[out[1:]] += 1
  778|                     else:
  779|                         rows.append(out)
  780|         for (cid, key), n in sorted(agreed.items()):
  781|             rows.append(Row("C7", cid, None, AGREE, {"slot": key, "bars": n}, None,
  782|                             f"{n} bars agree (summary row; disagreeing bars are rows of their own)"))
  783|     return rows

### semantics.integration.checks:_contract_series  (src/semantics/integration/checks.py:516-549)
  516| def _contract_series(history: dict, shard: dict) -> _Contract:
  517|     from semantics.market.conditions import momentum_bias, session, structural_position, two_sided_sweep
  518|     from semantics.market.events import level_lifecycle
  519|     from semantics.market.levels import swing_levels
  520| 
  521|     k, window = int(_param(shard, "k")), int(_param(shard, "window"))
  522|     o, h, l, c = (history[x] for x in ("open", "high", "low", "close"))
  523|     n = len(c)
  524|     bars = [OhlcBar(o[i], h[i], l[i], c[i], i) for i in range(n)]
  525|     levels = swing_levels(h, l, k=k)
  526|     life = level_lifecycle(levels, bars)
  527|     formed = {UPPER: set(), LOWER: set()}
  528|     by_avail: dict = {}
  529|     for j, lvl in enumerate(levels):
  530|         formed[lvl.side.value].add(lvl.available_at)
  531|         by_avail[(lvl.side.value, lvl.available_at)] = j
  532|     latest = {UPPER: [None] * n, LOWER: [None] * n}
  533|     for side in latest:
  534|         cur = None
  535|         for i in range(n):
  536|             latest[side][i] = cur                  # as of i-1
  537|             cur = by_avail.get((side, i), cur)
  538|     windows = active_config_value("feature_pipeline.session_windows_utc")
  539|     if not isinstance(windows, dict):
  540|         raise KeyError("active config has no feature_pipeline.session_windows_utc")
  541|     return _Contract(
  542|         bars=bars,
  543|         position=structural_position(h, l, c, k=k).values,
  544|         momentum=momentum_bias(c, fast=int(_param(shard, "ema_fast_span")),
  545|                                slow=int(_param(shard, "ema_slow_span"))).values,
  546|         two_sided=two_sided_sweep(h, l, c, k=k, window=window).values,
  547|         session=session(history["timestamp"], basis=str(_param(shard, "session_timestamp_basis")),
  548|                         windows=windows).values,
  549|         formed=formed, life=life, latest=latest, window=window)

### semantics.integration.checks:_param  (src/semantics/integration/checks.py:503-513)
  503| def _param(shard: dict, name: str) -> Any:
  504|     """One identity-bearing parameter, resolved from every representation that declares it."""
  505|     refs = {rep["parameterization"][name] for rep in (shard.get("representations") or {}).values()
  506|             if isinstance((rep or {}).get("parameterization"), dict) and name in rep["parameterization"]}
  507|     # a parameter binds to a config reference OR a literal (the clock parameter is the literal
  508|     # `utc_corrected` since CH-corpus-clock-contract-v1 retired its config key)
  509|     from semantics.registry import _is_config_ref
  510|     values = {_cfg(ref) if _is_config_ref(ref) else ref for ref in refs}
  511|     if len(values) != 1:
  512|         raise KeyError(f"{shard.get('producer_id')}: parameter {name!r} resolves to {sorted(map(str, values))}")
  513|     return values.pop()

### semantics.market.levels:swing_levels  (src/semantics/market/levels.py:67-90)
   67| def swing_levels(highs: Sequence[float], lows: Sequence[float], *, k: int,
   68|                  timeframe: str = "M15") -> list[Level]:
   69|     """Confirmed swing pivots as liquidity levels, founding `swing_pivot(k)`.
   70| 
   71|     Reuses `causal_structure_series` (the FC1-A causal binding): a pivot at bar j is published
   72|     at bar j+k, so `available_at = formed_at + k`. Only the swing flags are read; ATR is not an
   73|     input of this concept (unit array passed to satisfy the signature).
   74|     """
   75|     h = np.asarray(highs, dtype=float)
   76|     l = np.asarray(lows, dtype=float)
   77|     n = len(h)
   78|     with np.errstate(all="ignore"):
   79|         s = causal_structure_series(h, l, (h + l) / 2, np.ones(n), k=k, double_sweep_window=1)
   80|     pid = parameterization_id(LIQUIDITY_LEVEL, {"founding": "swing_pivot", "k": int(k)}, ("founding", "k"))
   81|     out: list[Level] = []
   82|     for i in range(n):
   83|         j = i - k
   84|         if s["swing_high"][i]:
   85|             out.append(Level(LIQUIDITY_LEVEL, float(h[j]), Side.UPPER, "swing_pivot", timeframe,
   86|                              "bar_close", j, i, pid))
   87|         if s["swing_low"][i]:
   88|             out.append(Level(LIQUIDITY_LEVEL, float(l[j]), Side.LOWER, "swing_pivot", timeframe,
   89|                              "bar_close", j, i, pid))
   90|     return out

### semantics.market.events:level_lifecycle  (src/semantics/market/events.py:196-222)
  196| def level_lifecycle(levels: Sequence[Level], bars: Sequence[Bar]) -> LevelLifecycle:
  197|     """Apply the MKT-L01 transitions bar by bar. Only ACTIVE, already-available levels are tested;
  198|     a sweep (GP-04) ends a level SWEPT, a close beyond it (GP-02) ends it BROKEN. The contract has no
  199|     EXPIRED rule, so no level expires here. `bars[i].index` must equal i.
  200| 
  201|     The transitions are `features.level_lifecycle.LevelBook` (the one implementation the feature
  202|     producers also run); this wrapper adds the MKT-E01 event objects. A level that is not ACTIVE,
  203|     or has no side, is never tested.
  204|     """
  205|     from features.level_lifecycle import LevelBook
  206| 
  207|     book = LevelBook()
  208|     key_of: dict = {}
  209|     for j, lvl in enumerate(levels):
  210|         if lvl.status is LevelStatus.ACTIVE and lvl.side is not None:
  211|             key_of[book.add(lvl.price, lvl.side.value, formed_at=lvl.formed_at,
  212|                             available_at=lvl.available_at)] = j
  213|     events: list[tuple] = []
  214|     for i, bar in enumerate(bars):
  215|         if bar.index != i:
  216|             raise ValueError(f"level_lifecycle: bar at position {i} has index {bar.index}")
  217|         swept = book.step(i, float(bar.high), float(bar.low), float(bar.close)).swept
  218|         events.append(tuple(sweep(bar, levels[key_of[key]]) for key in swept))
  219|     ended: list = [None] * len(levels)
  220|     for key, (status, i) in book.ended.items():
  221|         ended[key_of[key]] = (LevelStatus(status), i)
  222|     return LevelLifecycle(tuple(levels), tuple(events), tuple(ended))
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- semantics.integration.observe:ts_key  src/semantics/integration/observe.py:69  `def ts_key(value: Any) -> str:`
- semantics.registry:active_config_value  src/semantics/registry.py:160  `def active_config_value(ref: str) -> Any:`  - Value of a dotted `section.key` reference in the ACTIVE_VERSION production config.
- semantics.market.conditions:structural_position  src/semantics/market/conditions.py:74  `def structural_position(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],`  - Close relative to the last CONFIRMED swing high / low (FC1-A causal, references as of i-1).
- semantics.market.conditions:momentum_bias  src/semantics/market/conditions.py:131  `def momentum_bias(closes: Sequence[float], *, fast: int, slow: int) -> ConditionSeries:`  - MKT-C03 = FM-054: sign(ema_fast - ema_slow), EMAs per FM-043/044 (`ewm(span, adjust=False)`).
- semantics.market.conditions:two_sided_sweep  src/semantics/market/conditions.py:93  `def two_sided_sweep(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],`  - MKT-C04 (contract v2): an UPPER and a LOWER MKT-E01{swing_pivot(k)} event within the last
- semantics.market.conditions:session  src/semantics/market/conditions.py:147  `def session(timestamps: Sequence, *, basis: str, windows: dict) -> ConditionSeries:`  - MKT-C06 = FM-052: the session ordinal of each bar on a declared clock.
- semantics.integration.checks:_cfg  src/semantics/integration/checks.py:91  `def _cfg(ref: str) -> Any:`
- features.causal_structure:causal_structure_series  src/features/causal_structure.py:73  `def causal_structure_series(`  - Full-series causal structure matching FeaturePipeline production binding.
- semantics.market.events:sweep  src/semantics/market/events.py:61  `def sweep(bar: Bar, level: Level) -> Optional[MarketEvent]:`  - MKT-E01. `swept_side` = the level's side; implied bias is the opposite direction.
TRIVIAL (omitted, <= 4 lines): _is_config_ref

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.step[5], features.level_lifecycle.LevelBook, semantics.types.LevelStatus, semantics.types.OhlcBar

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

