
============================== PACKET A-0219 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0219 (tier A) - root inout.hummingbot_candle_fetcher:HummingbotCandleFetcher.fetch_all_instruments
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HummingbotCandleFetcher.fetch_all_instruments -> HummingbotCandleFetcher.fetch -> HummingbotCandleFetcher.fetch_async -> _date_to_s -> HummingbotCandleFetcher._write_csv
- Called from: scripts.data.fetch_candles_hummingbot:main

CODE (only these functions are under review; STUBS are context only)
### inout.hummingbot_candle_fetcher:HummingbotCandleFetcher.fetch_all_instruments  (src/inout/hummingbot_candle_fetcher.py:301-316)
  301|     def fetch_all_instruments(self) -> List[Path]:
  302|         """Fetch candles for every instrument listed in config.instruments."""
  303|         # EPIC-84 KEPT: not a config read (instruments/trading_pair are already
  304|         # DECLARED-and-required by HummingbotFetcherConfig) — this composes two
  305|         # already-validated fields; an empty declared `instruments` list means
  306|         # "single-instrument mode", which is the documented behaviour, not a
  307|         # config-authoring omission.
  308|         targets = self._cfg.instruments or [self._cfg.trading_pair]
  309|         paths: List[Path] = []
  310|         for instr in targets:
  311|             try:
  312|                 path = self.fetch(instrument=instr)
  313|                 paths.append(path)
  314|             except Exception as exc:
  315|                 logger.error("Failed to fetch %s: %s", instr, exc)
  316|         return paths

### inout.hummingbot_candle_fetcher:HummingbotCandleFetcher.fetch_async  (src/inout/hummingbot_candle_fetcher.py:255-299)
  255|     async def fetch_async(self, instrument: Optional[str] = None) -> Path:
  256|         """
  257|         Fetch historical candles for `instrument` (or config trading_pair) and
  258|         write a CSV compatible with Tradelatest's CandleLoader.
  259| 
  260|         Returns
  261|         -------
  262|         Path
  263|             Absolute path to the written CSV file.
  264|         """
  265|         pair = instrument or self._cfg.trading_pair
  266|         logger.info(
  267|             "Fetching %s | %s -> %s on %s",
  268|             pair, self._cfg.start_date, self._cfg.end_date, self._cfg.exchange,
  269|         )
  270| 
  271|         # Step 1: create candle connector via CandlesConfig
  272|         spot_cfg = CandlesConfig(
  273|             connector=self._cfg.exchange,
  274|             trading_pair=pair,
  275|             interval=self._cfg.interval,
  276|             max_records=self._cfg.max_records_per_request,
  277|         )
  278|         candle = CandlesFactory.get_candle(spot_cfg)
  279| 
  280|         # Step 2: fetch paginated historical data (start/end in seconds)
  281|         hist_cfg = HistoricalCandlesConfig(
  282|             connector_name=self._cfg.exchange,
  283|             trading_pair=pair,
  284|             interval=self._cfg.interval,
  285|             start_time=_date_to_s(self._cfg.start_date),
  286|             end_time=_date_to_s(self._cfg.end_date),
  287|         )
  288|         df = await candle.get_historical_candles(hist_cfg)
  289| 
  290|         if df is None or df.empty:
  291|             raise RuntimeError(
  292|                 f"No candles returned for {pair} on {self._cfg.exchange} "
  293|                 f"({self._cfg.start_date} -> {self._cfg.end_date}). "
  294|                 "Check the trading pair name and exchange connector."
  295|             )
  296| 
  297|         out_path = self._write_csv(df, pair)
  298|         logger.info("Wrote %d candles -> %s", len(df), out_path)
  299|         return out_path

### inout.hummingbot_candle_fetcher:_date_to_s  (src/inout/hummingbot_candle_fetcher.py:340-351)
  340| def _date_to_s(date_str: str) -> int:
  341|     """Convert 'YYYY-MM-DD' to UTC Unix timestamp in seconds.
  342| 
  343|     HistoricalCandlesConfig.start_time / end_time use seconds internally
  344|     (see CandlesBase._round_timestamp_to_interval_multiple which does
  345|     timestamp % interval_in_seconds, and ensure_timestamp_in_seconds which
  346|     converts raw candle timestamps to seconds before pagination math).
  347|     """
  348|     dt = datetime.datetime.strptime(date_str, "%Y-%m-%d").replace(
  349|         tzinfo=datetime.timezone.utc
  350|     )
  351|     return int(dt.timestamp())

### inout.hummingbot_candle_fetcher:HummingbotCandleFetcher._write_csv  (src/inout/hummingbot_candle_fetcher.py:318-335)
  318|     def _write_csv(self, df, pair: str) -> Path:
  319|         """
  320|         Select and rename hummingbot columns to Tradelatest-compatible CSV.
  321| 
  322|         Columns written:
  323|           datetime   - YYYY.MM.DD HH:MM  (CandleLoader format)
  324|           timestamp  - YYYY-MM-DD HH:MM:SS UTC (FeaturePipeline: pd.to_datetime)
  325|           open/high/low/close/volume
  326|         """
  327|         out = df[["timestamp", "open", "high", "low", "close", "volume"]].copy()
  328|         out["datetime"] = out["timestamp"].apply(_s_to_datetime_str)
  329|         out["timestamp"] = out["timestamp"].apply(_s_to_iso_str)
  330|         out = out[["datetime", "timestamp", "open", "high", "low", "close", "volume"]]
  331| 
  332|         filename = f"{pair.replace('/', '')}_{self._cfg.interval}.csv"
  333|         out_path = self._cfg.output_dir / filename
  334|         out.to_csv(out_path, index=False)
  335|         return out_path.resolve()
TRIVIAL (omitted, <= 4 lines): HummingbotCandleFetcher.fetch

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


============================== PACKET A-0220 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0220 (tier A) - root inout.hummingbot_candle_fetcher:_s_to_iso_str
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _s_to_iso_str
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### inout.hummingbot_candle_fetcher:_s_to_iso_str  (src/inout/hummingbot_candle_fetcher.py:360-367)
  360| def _s_to_iso_str(ts: float) -> str:
  361|     """Convert a seconds-based candle timestamp to ISO-8601 UTC string.
  362| 
  363|     Used for the 'timestamp' column consumed by FeaturePipeline.compute_context
  364|     via pd.to_datetime().
  365|     """
  366|     dt = datetime.datetime.fromtimestamp(float(ts), tz=datetime.timezone.utc)
  367|     return dt.strftime("%Y-%m-%d %H:%M:%S")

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


============================== PACKET A-0221 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0221 (tier A) - root inout.live_rail.binance_ws_adapter:BinanceWsAdapter.start
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BinanceWsAdapter.start -> BinanceWsAdapter.stop [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### inout.live_rail.binance_ws_adapter:BinanceWsAdapter.start  (src/inout/live_rail/binance_ws_adapter.py:49-63)
   49|     async def start(self) -> None:
   50|         if not _WS_AVAILABLE:
   51|             raise RuntimeError(
   52|                 "BinanceWsAdapter: 'websockets' extra is not installed. "
   53|                 "Install optional extra live_rail (websockets>=12) or use venue=tickdb."
   54|             )
   55|         if self._cfg.clock_basis is not ClockBasis.UTC:
   56|             raise RuntimeError(
   57|                 "BinanceWsAdapter: Binance timestamps are UTC — refuse other clock_basis"
   58|             )
   59|         if self._cfg.symbol.upper() == "XAUUSD":
   60|             raise RuntimeError(
   61|                 "BinanceWsAdapter: refuse XAUUSD (wrong venue for ACTIVE_VERSION)"
   62|             )
   63|         self._running = True
TRIVIAL (omitted, <= 4 lines): BinanceWsAdapter.stop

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


============================== PACKET A-0222 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0222 (tier A) - root inout.live_rail.binance_ws_adapter:BinanceWsAdapter.ticks
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BinanceWsAdapter.ticks -> BinanceWsAdapter._session -> BinanceWsAdapter._url -> BinanceWsAdapter._coerce -> BinanceWsAdapter._event_ts -> CircuitBreaker.record_failure [i] -> CircuitBreaker.is_open [i] -> CircuitBreaker.record_success [i]
- Called from: runtime.live_rail_orchestrator:LiveRailOrchestrator._pump_ticks

CODE (only these functions are under review; STUBS are context only)
### inout.live_rail.binance_ws_adapter:BinanceWsAdapter.ticks  (src/inout/live_rail/binance_ws_adapter.py:71-87)
   71|     async def ticks(self) -> AsyncIterator[NormalizedTick]:
   72|         attempt = 0
   73|         while self._running:
   74|             if self._breaker.is_open():
   75|                 raise RuntimeError("BinanceWsAdapter: circuit open — fail-closed")
   76|             try:
   77|                 async for tick in self._session():
   78|                     attempt = 0
   79|                     self._breaker.record_success()
   80|                     yield tick
   81|             except Exception as exc:
   82|                 logger.warning("BinanceWsAdapter: session ended: %s", exc)
   83|                 self._breaker.record_failure()
   84|                 if not self._running:
   85|                     return
   86|                 await self._policy.sleep(attempt)
   87|                 attempt += 1

### inout.live_rail.binance_ws_adapter:BinanceWsAdapter._session  (src/inout/live_rail/binance_ws_adapter.py:89-112)
   89|     async def _session(self) -> AsyncIterator[NormalizedTick]:
   90|         if websockets is None:
   91|             raise RuntimeError("BinanceWsAdapter: websockets missing")
   92|         async with websockets.connect(
   93|             self._url(),
   94|             ping_interval=self._heartbeat_s,
   95|             ping_timeout=self._heartbeat_s,
   96|         ) as ws:
   97|             async for raw in ws:
   98|                 if not self._running:
   99|                     return
  100|                 msg = json.loads(raw)
  101|                 tick = self._coerce(msg)
  102|                 if tick is None:
  103|                     continue
  104|                 tick.validate()
  105|                 age_ms = (datetime.now(timezone.utc) - tick.ts).total_seconds() * 1000.0
  106|                 if age_ms > self._max_age_ms:
  107|                     logger.warning(
  108|                         "BinanceWsAdapter: stale quote age_ms=%.0f — drop", age_ms
  109|                     )
  110|                     self._breaker.record_failure()
  111|                     continue
  112|                 yield tick

### inout.live_rail.binance_ws_adapter:BinanceWsAdapter._coerce  (src/inout/live_rail/binance_ws_adapter.py:121-160)
  121|     def _coerce(self, msg: dict) -> Optional[NormalizedTick]:
  122|         # EPIC-84 KEPT: Binance's combined-stream envelope wraps the event under
  123|         # "data" with a "stream" tag; a single-stream connection sends the raw
  124|         # event unwrapped. Both are legitimate exchange protocol shapes, not a
  125|         # config fallback.
  126|         data = msg.get("data", msg)
  127|         stream = str(msg.get("stream", ""))
  128|         ts = self._event_ts(data)
  129|         if ts is None:
  130|             return None
  131|         if "bookTicker" in stream or ("b" in data and "a" in data):
  132|             self._last_bid = float(data["b"])
  133|             self._last_ask = float(data["a"])
  134|             last = (self._last_bid + self._last_ask) / 2.0
  135|             size = 0.0
  136|             kind = "book"
  137|         elif "trade" in stream or "p" in data:
  138|             last = float(data["p"])
  139|             # EPIC-84 KEPT: exchange trade-event quantity; 0.0 is a legitimate
  140|             # degenerate size, matching the book-tick branch above.
  141|             size = float(data.get("q", 0.0))
  142|             kind = "trade"
  143|             if self._last_bid is None or self._last_ask is None:
  144|                 return None
  145|         else:
  146|             return None
  147|         if self._last_bid is None or self._last_ask is None:
  148|             return None
  149|         return NormalizedTick(
  150|             ts=ts,
  151|             symbol=self._cfg.symbol,
  152|             bid=self._last_bid,
  153|             ask=self._last_ask,
  154|             last=last,
  155|             size=size,
  156|             seq=None,
  157|             clock_basis=ClockBasis.UTC,
  158|             venue=VenueName.BINANCE,
  159|             raw_kind=kind,
  160|         )

### inout.live_rail.binance_ws_adapter:BinanceWsAdapter._event_ts  (src/inout/live_rail/binance_ws_adapter.py:114-119)
  114|     def _event_ts(self, data: dict) -> Optional[datetime]:
  115|         """Exchange event time only. Do not stamp wall clock."""
  116|         ms = data.get("E") if data.get("E") is not None else data.get("T")
  117|         if ms is None:
  118|             return None
  119|         return datetime.fromtimestamp(int(ms) / 1000.0, tz=timezone.utc)

### inout.live_rail.resilience:CircuitBreaker.record_failure  (src/inout/live_rail/resilience.py:50-56)
   50|     def record_failure(self) -> None:
   51|         self._fails += 1
   52|         if self._fails > self._fail_count_disable and not self._open:
   53|             self._open = True
   54|             logger.error(
   55|                 "LIVE_RAIL: circuit OPEN after %d failures — fail-closed", self._fails
   56|             )
STUBS (callees outside this flow - signature + first docstring line only)
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
TRIVIAL (omitted, <= 4 lines): BinanceWsAdapter._url, CircuitBreaker.is_open, CircuitBreaker.record_success

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate[7], inout.live_rail.types.NormalizedTick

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


============================== PACKET A-0223 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0223 (tier A) - root inout.live_rail.config:LiveRailConfig.from_prod_config
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PortfolioCfg.from_dict -> QueuesCfg.from_dict [i]
- Called from: inout.live_rail.config:LiveRailConfig.from_prod_config

CODE (only these functions are under review; STUBS are context only)
### inout.live_rail.config:QueuesCfg.from_dict  (src/inout/live_rail/config.py:152-159)
  152|     def from_dict(cls, d: dict) -> "QueuesCfg":
  153|         w = "live_rail.queues"
  154|         if "report_maxsize" in d:
  155|             raise KeyError("live_rail.queues.report_maxsize removed — no report_queue")
  156|         return cls(
  157|             tick_maxsize=int(_require(d, "tick_maxsize", where=w)),
  158|             bar_maxsize=int(_require(d, "bar_maxsize", where=w)),
  159|         )
STUBS (callees outside this flow - signature + first docstring line only)
- inout.live_rail.config:_require  src/inout/live_rail/config.py:23  `def _require(cfg: dict, key: str, *, where: str = "live_rail") -> Any:`
TRIVIAL (omitted, <= 4 lines): PortfolioCfg.from_dict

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


============================== PACKET A-0224 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0224 (tier A) - root inout.live_rail.config:LiveRailConfig.from_prod_config
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): LiveRailConfig.from_prod_config -> _require -> _tf_seconds -> TickDBCfg.from_dict -> BinanceCfg.from_dict -> BarBuilderCfg.from_dict -> ReconnectCfg.from_dict -> OrderManagerCfg.from_dict
- Called from: inout.live_rail.config:PortfolioCfg.from_dict, inout.live_rail.config:QueuesCfg.from_dict

CODE (only these functions are under review; STUBS are context only)
### inout.live_rail.config:LiveRailConfig.from_prod_config  (src/inout/live_rail/config.py:185-216)
  185|     def from_prod_config(cls, prod_cfg: dict | None = None) -> "LiveRailConfig":
  186|         section = prod_cfg if prod_cfg is not None else get_prod_section("live_rail")
  187|         if not isinstance(section, dict) or not section:
  188|             raise RuntimeError("live_rail section missing — refuse to start (fail-fast).")
  189|         tf = str(_require(section, "timeframe"))
  190|         return cls(
  191|             enabled=bool(_require(section, "enabled")),
  192|             dry_run=bool(_require(section, "dry_run")),
  193|             auto_execute=bool(_require(section, "auto_execute")),
  194|             data_venue=DataVenue(str(_require(section, "data_venue"))),
  195|             order_venue=OrderVenue(str(_require(section, "order_venue"))),
  196|             symbol=str(_require(section, "symbol")),
  197|             timeframe=tf,
  198|             timeframe_seconds=_tf_seconds(tf),
  199|             clock_basis=ClockBasis(str(_require(section, "clock_basis"))),
  200|             hook_submit_orders=bool(_require(section, "hook_submit_orders")),
  201|             account_balance_source=str(_require(section, "account_balance_source")),
  202|             tickdb=TickDBCfg.from_dict(dict(_require(section, "tickdb"))),
  203|             binance=BinanceCfg.from_dict(dict(_require(section, "binance"))),
  204|             bar_builder=BarBuilderCfg.from_dict(dict(_require(section, "bar_builder"))),
  205|             reconnect=ReconnectCfg.from_dict(dict(_require(section, "reconnect"))),
  206|             order_manager=OrderManagerCfg.from_dict(dict(_require(section, "order_manager"))),
  207|             portfolio=PortfolioCfg.from_dict(dict(_require(section, "portfolio"))),
  208|             queues=QueuesCfg.from_dict(dict(_require(section, "queues"))),
  209|             longport_enabled=bool(
  210|                 _require(
  211|                     dict(_require(section, "longport")),
  212|                     "enabled",
  213|                     where="live_rail.longport",
  214|                 )
  215|             ),
  216|         )

### inout.live_rail.config:_require  (src/inout/live_rail/config.py:23-29)
   23| def _require(cfg: dict, key: str, *, where: str = "live_rail") -> Any:
   24|     if key not in cfg:
   25|         raise KeyError(
   26|             f"Required config key '{key}' missing from {where}. "
   27|             "Add it to the production JSON live_rail section (no silent default)."
   28|         )
   29|     return cfg[key]

### inout.live_rail.config:_tf_seconds  (src/inout/live_rail/config.py:32-40)
   32| def _tf_seconds(timeframe: str) -> int:
   33|     if timeframe not in _TF_SECONDS:
   34|         raise KeyError(f"live_rail.timeframe={timeframe!r} is not in {_TF_SECONDS}")
   35|     if timeframe not in _SUPPORTED_TIMEFRAMES:
   36|         raise ValueError(
   37|             f"live_rail.timeframe={timeframe!r} is not supported: only {sorted(_SUPPORTED_TIMEFRAMES)} until the "
   38|             f"rail's bar builder and feature windows are calendar- and timeframe-aware (CH-timeframe-ssot-v1)."
   39|         )
   40|     return _TF_SECONDS[timeframe]

### inout.live_rail.config:TickDBCfg.from_dict  (src/inout/live_rail/config.py:50-56)
   50|     def from_dict(cls, d: dict) -> "TickDBCfg":
   51|         w = "live_rail.tickdb"
   52|         return cls(
   53|             path=str(_require(d, "path", where=w)),
   54|             speed_mult=float(_require(d, "speed_mult", where=w)),
   55|             require_clock_record=bool(_require(d, "require_clock_record", where=w)),
   56|         )

### inout.live_rail.config:BinanceCfg.from_dict  (src/inout/live_rail/config.py:67-74)
   67|     def from_dict(cls, d: dict) -> "BinanceCfg":
   68|         w = "live_rail.binance"
   69|         return cls(
   70|             ws_base=str(_require(d, "ws_base", where=w)),
   71|             streams=list(_require(d, "streams", where=w)),
   72|             max_quote_age_ms=int(_require(d, "max_quote_age_ms", where=w)),
   73|             heartbeat_s=float(_require(d, "heartbeat_s", where=w)),
   74|         )

### inout.live_rail.config:BarBuilderCfg.from_dict  (src/inout/live_rail/config.py:83-96)
   83|     def from_dict(cls, d: dict) -> "BarBuilderCfg":
   84|         w = "live_rail.bar_builder"
   85|         flag = bool(_require(d, "emit_incomplete_on_stop", where=w))
   86|         if flag:
   87|             raise ValueError("bar_builder.emit_incomplete_on_stop must be false")
   88|         if "timeframe_seconds" in d:
   89|             raise KeyError(
   90|                 "live_rail.bar_builder.timeframe_seconds is derived from live_rail.timeframe "
   91|                 "— do not declare it independently (disagreement is a split-brain)."
   92|             )
   93|         mode = str(_require(d, "volume_mode", where=w))
   94|         if mode not in _VOLUME_MODES:
   95|             raise ValueError(f"live_rail.bar_builder.volume_mode={mode!r} not in {_VOLUME_MODES}")
   96|         return cls(emit_incomplete_on_stop=flag, volume_mode=mode)

### inout.live_rail.config:ReconnectCfg.from_dict  (src/inout/live_rail/config.py:107-114)
  107|     def from_dict(cls, d: dict) -> "ReconnectCfg":
  108|         w = "live_rail.reconnect"
  109|         return cls(
  110|             base_delay_s=float(_require(d, "base_delay_s", where=w)),
  111|             max_delay_s=float(_require(d, "max_delay_s", where=w)),
  112|             max_attempts=int(_require(d, "max_attempts", where=w)),
  113|             fail_count_disable=int(_require(d, "fail_count_disable", where=w)),
  114|         )

### inout.live_rail.config:OrderManagerCfg.from_dict  (src/inout/live_rail/config.py:126-134)
  126|     def from_dict(cls, d: dict) -> "OrderManagerCfg":
  127|         w = "live_rail.order_manager"
  128|         return cls(
  129|             enabled=bool(_require(d, "enabled", where=w)),
  130|             default_order_type=str(_require(d, "default_order_type", where=w)),
  131|             fill_timeout_s=float(_require(d, "fill_timeout_s", where=w)),
  132|             allow_partial=bool(_require(d, "allow_partial", where=w)),
  133|             allow_lot_clamp=bool(_require(d, "allow_lot_clamp", where=w)),
  134|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- inout.live_rail.config:PortfolioCfg.from_dict  src/inout/live_rail/config.py:142  `def from_dict(cls, d: dict) -> "PortfolioCfg":`
- inout.live_rail.config:QueuesCfg.from_dict  src/inout/live_rail/config.py:152  `def from_dict(cls, d: dict) -> "QueuesCfg":`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cls, inout.live_rail.types.ClockBasis, inout.live_rail.types.DataVenue, inout.live_rail.types.OrderVenue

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

