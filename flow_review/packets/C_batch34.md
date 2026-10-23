
============================== PACKET C-0177 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0177 (tier C) - root scanner.scanner:MultiSymbolScanner.scan
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MultiSymbolScanner.scan -> MultiSymbolScanner._fetch_data -> Universe.symbols [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scanner.scanner:MultiSymbolScanner.scan  (src/scanner/scanner.py:51-97)
   51|     def scan(self, asset_class: Optional[str] = None) -> list:
   52|         """
   53|         Scan all symbols (or filtered by asset_class) and return signals.
   54| 
   55|         Args:
   56|             asset_class: optional filter — "crypto" | "fx" | "stocks" | None (all)
   57| 
   58|         Returns:
   59|             List of signal dicts where action == filter_action.
   60|         """
   61|         symbols = self.universe.symbols(asset_class=asset_class)
   62|         signals = []
   63| 
   64|         log.info("MultiSymbolScanner: scanning %d symbols", len(symbols))
   65| 
   66|         for symbol in symbols:
   67|             try:
   68|                 data = self._fetch_data(symbol)
   69|                 result = self.engine_runner(symbol, data)
   70| 
   71|                 if result is None:
   72|                     continue
   73| 
   74|                 action = result.get("action", "NO_SIGNAL")
   75|                 if action != self.filter_action:
   76|                     log.debug("Scanner: symbol=%s action=%s — skipped", symbol, action)
   77|                     continue
   78| 
   79|                 signal = dict(result)
   80|                 signal["symbol"] = symbol
   81|                 signals.append(signal)
   82|                 log.info(
   83|                     "Scanner: signal symbol=%s action=%s confidence=%.2f rr=%.2f",
   84|                     symbol, action,
   85|                     float(result.get("confidence", 0)),
   86|                     float(result.get("rr", 0)),
   87|                 )
   88| 
   89|             except Exception as exc:
   90|                 log.warning("Scanner: error scanning symbol=%s: %s", symbol, exc)
   91|                 continue
   92| 
   93|         log.info(
   94|             "MultiSymbolScanner: scan complete — %d signals from %d symbols",
   95|             len(signals), len(symbols),
   96|         )
   97|         return signals

### scanner.universe:Universe.symbols  (src/scanner/universe.py:41-62)
   41|     def symbols(self, asset_class: Optional[str] = None) -> list:
   42|         """
   43|         Return list of symbols.
   44| 
   45|         Args:
   46|             asset_class: optional filter — "crypto" | "fx" | "stocks"
   47|                          If None, returns all symbols.
   48| 
   49|         Returns:
   50|             List of symbol strings.
   51|         """
   52|         if asset_class is not None:
   53|             result = list(self._map.get(asset_class, []))
   54|             if not result:
   55|                 log.warning("Universe: unknown asset_class=%s", asset_class)
   56|             return result
   57| 
   58|         # All symbols across all classes
   59|         all_syms = []
   60|         for syms in self._map.values():
   61|             all_syms.extend(syms)
   62|         return all_syms
TRIVIAL (omitted, <= 4 lines): MultiSymbolScanner._fetch_data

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


============================== PACKET C-0178 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0178 (tier C) - root scanner.signal_pool:SignalPool.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SignalPool.__init__ -> SignalPool.top_k [i] -> SignalPool._top_k_deduplicated
- Called from: execution.loop:ExecutionLoop._process_tick

CODE (only these functions are under review; STUBS are context only)
### scanner.signal_pool:SignalPool.__init__  (src/scanner/signal_pool.py:32-38)
   32|     def __init__(
   33|         self,
   34|         correlation_engine=None,   # CorrelationEngine instance (optional)
   35|         corr_threshold: float = 0.7,
   36|     ):
   37|         self.corr_engine = correlation_engine
   38|         self.corr_threshold = corr_threshold

### scanner.signal_pool:SignalPool.top_k  (src/scanner/signal_pool.py:40-61)
   40|     def top_k(self, signals: list, k: int = _DEFAULT_K) -> list:
   41|         """
   42|         Return at most k signals from a ranked (best-first) list.
   43| 
   44|         If correlation_engine is set, skips signals correlated > threshold
   45|         with already-selected signals.
   46| 
   47|         Args:
   48|             signals: ranked list (best-first), each with '_score' key
   49|             k: max number of signals to return (capped at _MAX_K)
   50| 
   51|         Returns:
   52|             List of up to k signal dicts.
   53|         """
   54|         k = min(k, _MAX_K)
   55| 
   56|         if self.corr_engine is not None:
   57|             return self._top_k_deduplicated(signals, k)
   58| 
   59|         result = signals[:k]
   60|         log.info("SignalPool.top_k: selected %d from %d signals", len(result), len(signals))
   61|         return result

### scanner.signal_pool:SignalPool._top_k_deduplicated  (src/scanner/signal_pool.py:65-90)
   65|     def _top_k_deduplicated(self, signals: list, k: int) -> list:
   66|         """Select top-k while skipping signals correlated with already-selected."""
   67|         selected = []
   68|         selected_symbols = []
   69| 
   70|         for sig in signals:
   71|             if len(selected) >= k:
   72|                 break
   73|             symbol = sig.get("symbol", "")
   74|             max_corr = self.corr_engine.max_correlation_with_existing(
   75|                 symbol, selected_symbols
   76|             )
   77|             if max_corr > self.corr_threshold:
   78|                 log.debug(
   79|                     "SignalPool: skipping correlated symbol=%s corr=%.2f",
   80|                     symbol, max_corr,
   81|                 )
   82|                 continue
   83|             selected.append(sig)
   84|             selected_symbols.append(symbol)
   85| 
   86|         log.info(
   87|             "SignalPool.top_k_dedup: selected %d from %d signals (k=%d)",
   88|             len(selected), len(signals), k,
   89|         )
   90|         return selected
STUBS (callees outside this flow - signature + first docstring line only)
- portfolio.correlation_engine:CorrelationEngine.max_correlation_with_existing  src/portfolio/correlation_engine.py:144  `def max_correlation_with_existing(self, symbol: str, existing_symbols: list) -> float:`  - Return max correlation between `symbol` and any existing position.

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


============================== PACKET C-0179 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0179 (tier C) - root scanner.spine_adapter:SpineAdapter.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SpineAdapter.__init__ -> SpineAdapter.evaluate [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scanner.spine_adapter:SpineAdapter.__init__  (src/scanner/spine_adapter.py:42-50)
   42|     def __init__(
   43|         self,
   44|         engine_runner: Any,        # EngineRunner instance
   45|         timeframe: str = "M15",
   46|         session: str = "london",
   47|     ):
   48|         self._runner = engine_runner
   49|         self._timeframe = timeframe
   50|         self._session = session

### scanner.spine_adapter:SpineAdapter.evaluate  (src/scanner/spine_adapter.py:52-107)
   52|     def evaluate(self, symbol: str, data: Dict[str, Any]) -> Dict[str, Any]:
   53|         """
   54|         Adapter callable for MultiSymbolScanner.engine_runner.
   55| 
   56|         Runs the canonical spine (EngineRunner.run) and maps the output to
   57|         the action/confidence/rr format the scanner expects.
   58| 
   59|         Args:
   60|             symbol: instrument identifier, e.g. "EURUSD"
   61|             data:   feature dict — must satisfy CANONICAL_FEATURES schema
   62| 
   63|         Returns:
   64|             dict with at minimum: action, confidence, rr, decision, final_score
   65|         """
   66|         context: Dict[str, Any] = {
   67|             "symbol":    symbol,
   68|             "timeframe": self._timeframe,
   69|             "session":   self._session,
   70|             "candle_idx": data.get("candle_idx", 0),
   71|         }
   72| 
   73|         try:
   74|             result = self._runner.run(input_data=data, context=context)
   75|         except Exception as exc:
   76|             logger.warning("SpineAdapter[%s]: EngineRunner.run failed: %s", symbol, exc)
   77|             return {"action": "NO_SIGNAL", "confidence": 0.0, "rr": 0.0,
   78|                     "decision": "reject", "reason": str(exc)}
   79| 
   80|         decision = str(result.get("decision", "reject")).lower()
   81|         final_score = float(result.get("final_score", 0.0))
   82|         direction = result.get("selected_direction", 0)
   83| 
   84|         if decision != "execute":
   85|             return {
   86|                 "action":     "NO_SIGNAL",
   87|                 "confidence": final_score,
   88|                 "rr":         0.0,
   89|                 "decision":   decision,
   90|                 "reason":     result.get("reason", result.get("reject_stage", "")),
   91|                 **result,
   92|             }
   93| 
   94|         action = "BUY" if direction >= 0 else "SELL"
   95|         rr = float(result.get("engine_scores", {}).get("rr", 0.0))
   96| 
   97|         return {
   98|             "action":     action,
   99|             "confidence": final_score,
  100|             "rr":         rr,
  101|             "decision":   "execute",
  102|             "final_score": final_score,
  103|             "regime":     result.get("regime", ""),
  104|             "engine_scores": result.get("engine_scores", {}),
  105|             "fusion":     result.get("fusion", {}),
  106|             **result,
  107|         }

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


============================== PACKET C-0180 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0180 (tier C) - root scanner.universe:Universe.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Universe.__init__ -> Universe.asset_classes [i] -> Universe.add_symbol [i] -> Universe.remove_symbol [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scanner.universe:Universe.__init__  (src/scanner/universe.py:34-39)
   34|     def __init__(self, symbol_map: Optional[dict] = None):
   35|         """
   36|         Args:
   37|             symbol_map: optional {asset_class: [symbols]} override.
   38|         """
   39|         self._map = symbol_map if symbol_map is not None else copy.deepcopy(self._DEFAULT_SYMBOLS)

### scanner.universe:Universe.add_symbol  (src/scanner/universe.py:68-74)
   68|     def add_symbol(self, symbol: str, asset_class: str = "custom") -> None:
   69|         """Add a symbol to the universe at runtime."""
   70|         if asset_class not in self._map:
   71|             self._map[asset_class] = []
   72|         if symbol not in self._map[asset_class]:
   73|             self._map[asset_class].append(symbol)
   74|             log.info("Universe: added symbol=%s to class=%s", symbol, asset_class)

### scanner.universe:Universe.remove_symbol  (src/scanner/universe.py:76-83)
   76|     def remove_symbol(self, symbol: str) -> bool:
   77|         """Remove a symbol from the universe. Returns True if removed."""
   78|         for syms in self._map.values():
   79|             if symbol in syms:
   80|                 syms.remove(symbol)
   81|                 log.info("Universe: removed symbol=%s", symbol)
   82|                 return True
   83|         return False
TRIVIAL (omitted, <= 4 lines): Universe.asset_classes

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


============================== PACKET C-0078 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0078 (tier C) - root charts.chart_series:ChartSeries.__post_init__
- Intended behaviour (spec):
  [charts.chart_series] (authority: src/charts/chart_series.py module docstring)
  - Pure series builder; the series file is the AUTHORITY for a chart export, the PNG is a view of it.
  - Timeframe ladder is DELEGATED: M15/H1/H4/D1 via research.resample.resample (causal: drops the trailing partial bucket, never fabricates candles across gaps); W1/MN1 via features.calendar_periods.aggregate_calendar.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ChartSeries.__post_init__ -> ChartSeries.start [i] -> sha256_file [i] -> write_export [i] -> build_legend -> crt_aliasing -> ChartSeries.state_changes [i]
- Called from: charts.chart_api:chart_payload, charts.render:_title, scripts.analysis.render_chart:main

CODE (only these functions are under review; STUBS are context only)
### charts.chart_series:ChartSeries.__post_init__  (src/charts/chart_series.py:83-88)
   83|     def __post_init__(self) -> None:
   84|         if len(self.bars) != len(self.crt_state):
   85|             raise ValueError(
   86|                 f"ChartSeries misaligned: {len(self.bars)} bars vs "
   87|                 f"{len(self.crt_state)} states"
   88|             )

### charts.chart_series:sha256_file  (src/charts/chart_series.py:171-176)
  171| def sha256_file(path: str | Path) -> str:
  172|     h = hashlib.sha256()
  173|     with open(path, "rb") as f:
  174|         for chunk in iter(lambda: f.read(1048576), b""):
  175|             h.update(chunk)
  176|     return h.hexdigest()

### charts.chart_series:write_export  (src/charts/chart_series.py:343-396)
  343| def write_export(series: ChartSeries, out_dir: str | Path,
  344|                  chart_files: Sequence[str] = ()) -> Path:
  345|     """Write the §3.3 pack: series.csv + legend.json + config_pin.json + INDEX.md."""
  346|     out = Path(out_dir)
  347|     out.mkdir(parents=True, exist_ok=True)
  348| 
  349|     # series.csv - the authority surface. repr() floats round-trip exactly.
  350|     lines = [",".join(SERIES_HEADER)]
  351|     for c, st in zip(series.bars, series.crt_state):
  352|         lines.append(",".join([
  353|             c.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  354|             repr(float(c.open)), repr(float(c.high)),
  355|             repr(float(c.low)), repr(float(c.close)),
  356|             repr(float(c.volume)), st,
  357|         ]))
  358|     (out / "series.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
  359| 
  360|     (out / "legend.json").write_text(
  361|         json.dumps(build_legend(series), indent=2, sort_keys=True) + "\n",
  362|         encoding="utf-8")
  363|     (out / "config_pin.json").write_text(
  364|         json.dumps(series.config_pin, indent=2, sort_keys=True) + "\n",
  365|         encoding="utf-8")
  366| 
  367|     idx = [
  368|         f"# Chart export - {series.instrument} {series.timeframe}",
  369|         "",
  370|         "Design: `INFRA-CPC-V1` Workstream **A0** (bars + CRTState colour).",
  371|         "",
  372|         f"- Bars: **{len(series.bars)}**",
  373|         f"- Range: `{series.start}` -> `{series.end}`",
  374|         f"- CRT state source: `{series.crt_state_source}`",
  375|         f"- ACTIVE_VERSION (current, may differ from this run): `{series.config_pin.get('active_version')}`",
  376|         f"- Run config_version (governs the states drawn): `{series.config_pin.get('run_config_version')}`",
  377|         f"- Run HTF clock basis: `{series.config_pin.get('run_htf_clock_basis')}` "
  378|         f"({series.config_pin.get('run_htf_candles_per_range')} candles/window)",
  379|         f"- Corpus sha256: `{series.config_pin.get('corpus_sha256')}`",
  380|         f"- Timestamp clock: `{series.config_pin.get('timestamp_clock')}` "
  381|         f"(source clock `{series.config_pin.get('clock_id')}`)",
  382|         "",
  383|         "## Files",
  384|         "- `series.csv` - **authority**; the PNG is a view of this.",
  385|         "- `legend.json` - colour tokens, clock basis, state source.",
  386|         "- `config_pin.json` - ACTIVE_VERSION, config hash, corpus identity.",
  387|     ]
  388|     idx += [f"- `{f}`" for f in chart_files]
  389|     idx += [
  390|         "",
  391|         "## Authority",
  392|         "Descriptive only. This export grants **no** economic claim, **no** G001 claim,",
  393|         "and **no** promotion authority (INFRA-CPC-V1 §8, CLAUDE.md §6.5).",
  394|     ]
  395|     (out / "INDEX.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
  396|     return out

### charts.chart_series:build_legend  (src/charts/chart_series.py:305-340)
  305| def build_legend(series: ChartSeries) -> dict:
  306|     """A-AC3: colour tokens by name + clock basis + the state source."""
  307|     present = sorted(set(series.crt_state))
  308|     return {
  309|         "crt_aliasing": crt_aliasing(series),
  310|         "design_id": "INFRA-CPC-V1",
  311|         "workstream": "A0",
  312|         "layers": {
  313|             "V0_bars": True,
  314|             "V1_crt_state_color": series.crt_state_source != "NONE",
  315|             "V2_story_tags": False,          # A1 - not implemented
  316|             "V3_fm_panel": False,            # A2 - not implemented
  317|         },
  318|         "instrument": series.instrument,
  319|         "timeframe": series.timeframe,
  320|         "bars": len(series.bars),
  321|         "crt_state_source": series.crt_state_source,
  322|         "crt_color_tokens": {st: tok for st, tok in CRT_COLOR_TOKENS.items()
  323|                              if st in present},
  324|         "crt_token_hex": {tok: CRT_TOKEN_HEX[tok] for st, tok in CRT_COLOR_TOKENS.items()
  325|                           if st in present},
  326|         "states_present": present,
  327|         "timestamp_clock": series.config_pin.get("timestamp_clock"),
  328|         "clock_note": (
  329|             "Timestamps are canonical UTC (the corpus SSOT normalized the declared source clock "
  330|             f"{series.config_pin.get('clock_id')} once); the raw broker stamp is "
  331|             "source_timestamp on the SSOT frame."
  332|         ),
  333|         # A-AC3b: these names collide across modules; the legend states the distinction
  334|         # even though A0 draws no EMA, so a later A2 pass cannot quietly conflate them.
  335|         "ema_label_guard": (
  336|             "FM-043/FM-044 (pipeline ema_fast/ema_slow, spans 9/21) are DISTINCT from "
  337|             "crt_live_ema_fast/slow (CRTConfig ema_fast/ema_slow, spans ~2/5). A0 draws "
  338|             "neither."
  339|         ),
  340|     }

### charts.chart_series:crt_aliasing  (src/charts/chart_series.py:244-302)
  244| def crt_aliasing(series: ChartSeries) -> dict:
  245|     """Is the CRT colour layer legible at this timeframe, or is it UNDERSAMPLED?
  246| 
  247|     This is a SAMPLING question, not a busyness question. CRT is an M15 state machine; a
  248|     chart bar that spans more base bars than the state's mean dwell cannot represent it —
  249|     the flips happen *inside* the bar and its close-state is close to a random draw.
  250| 
  251|     Criterion: `bars_per_bucket > mean_dwell`, where
  252|     `mean_dwell = base_bars / base_transitions`.
  253| 
  254|     Measured on XAUUSD under `v2_htfcrt_2026_08` (2,382 transitions / 47,275 M15 bars,
  255|     dwell ~19.8 bars ~= 5 h): D1 spans ~92 base bars -> ALIASED (~5 flips lost per bar,
  256|     and the render is a barcode); H4 spans ~15 -> legible; H1/M15 comfortably legible.
  257| 
  258|     CORRECTED 2026-08-22: the first implementation flagged on state-CHANGE RATE > 0.5.
  259|     That measured the wrong thing and would have passed D1 — the real D1 rate is 0.327
  260|     (168 changes / 514) because one state (SWEEP, 69% of buckets) dominates, so most
  261|     adjacent buckets agree even though ~5 transitions were swallowed inside each one. A
  262|     low change rate is exactly what heavy undersampling of a dominant-state process looks
  263|     like. Change rate is still reported, as description, but no longer decides.
  264| 
  265|     Never suppresses the layer — the operator may still want it. It records the fact next
  266|     to it, so nobody reads aliased colour as structure.
  267|     """
  268|     n = len(series.bars)
  269|     if n < 2 or series.crt_state_source == "NONE":
  270|         return {"change_rate": None, "aliased": False, "mean_dwell_base_bars": None,
  271|                 "bars_per_bucket": None, "note": "no CRT layer on this export"}
  272| 
  273|     rate = len(series.state_changes()) / (n - 1)
  274|     out: dict = {"change_rate": round(rate, 4), "mean_dwell_base_bars": None,
  275|                  "bars_per_bucket": None}
  276| 
  277|     if not series.base_bars or not series.base_transitions:
  278|         out["aliased"] = False
  279|         out["note"] = (
  280|             f"CRT state changes on {rate:.0%} of {series.timeframe} bars. Aliasing "
  281|             "UNDETERMINED: base-series dwell was not supplied, so undersampling could "
  282|             "not be checked. Treat HTF colour with caution."
  283|         )
  284|         return out
  285| 
  286|     dwell = series.base_bars / series.base_transitions
  287|     per_bucket = series.base_bars / n
  288|     aliased = per_bucket > dwell
  289|     out["mean_dwell_base_bars"] = round(dwell, 2)
  290|     out["bars_per_bucket"] = round(per_bucket, 2)
  291|     out["aliased"] = aliased
  292|     out["note"] = (
  293|         f"ALIASED: one {series.timeframe} bar spans ~{per_bucket:.0f} base bars but CRT "
  294|         f"state persists only ~{dwell:.0f} bars, so ~{per_bucket / dwell:.0f} transitions "
  295|         "occur INSIDE each bar and its colour is a near-random sample of a faster "
  296|         "process. Do NOT read this colour as structure - use a finer timeframe."
  297|     ) if aliased else (
  298|         f"Legible: one {series.timeframe} bar spans ~{per_bucket:.0f} base bars, within "
  299|         f"the ~{dwell:.0f}-bar mean CRT state dwell, so states survive sampling "
  300|         f"(colour changes on {rate:.0%} of bars)."
  301|     )
  302|     return out
TRIVIAL (omitted, <= 4 lines): ChartSeries.start, ChartSeries.state_changes

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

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


============================== PACKET C-0080 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0080 (tier C) - root charts.crt_overlay:CRTTrack.resolved
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTTrack.resolved -> index_shift_diagnostic [i]
- Called from: charts.crt_overlay:track_from_events
KNOWN (already recorded - do NOT re-report these):
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 

CODE (only these functions are under review; STUBS are context only)
### charts.crt_overlay:index_shift_diagnostic  (src/charts/crt_overlay.py:153-177)
  153| def index_shift_diagnostic(
  154|     events: Sequence[tuple[int, str, datetime]],
  155|     base_ts: Sequence[datetime],
  156| ) -> dict:
  157|     """Report how `candle_index` relates to bar position. DIAGNOSTIC ONLY - never gates.
  158| 
  159|     Kept because the disagreement it surfaces is a real property of the event stream
  160|     worth recording next to a chart (121 session-gap RESETs use a different index basis
  161|     than everything else), but the render no longer depends on it.
  162|     """
  163|     pos = {ts: i for i, ts in enumerate(base_ts)}
  164|     shifts: dict[int, int] = {}
  165|     for ci, _st, ts in events:
  166|         i = pos.get(ts)
  167|         if i is not None:
  168|             shifts[i - ci] = shifts.get(i - ci, 0) + 1
  169|     if not shifts:
  170|         return {"modal_shift": None, "agreement": None, "distinct_shifts": 0}
  171|     modal = max(shifts, key=lambda k: shifts[k])
  172|     total = sum(shifts.values())
  173|     return {
  174|         "modal_shift": modal,
  175|         "agreement": round(shifts[modal] / total, 4),
  176|         "distinct_shifts": len(shifts),
  177|     }
TRIVIAL (omitted, <= 4 lines): CRTTrack.resolved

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

