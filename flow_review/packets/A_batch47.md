
============================== PACKET A-0226 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0226 (tier A) - root inout.live_rail.ohlcv_replay_port:load_corpus_bars
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_corpus_bars -> OhlcvTickReplayPort.__init__ [i] -> OhlcvTickReplayPort.expected_bars [i] -> OhlcvTickReplayPort.start [i] -> read_corpus_rows -> _parse_ts -> OhlcvTickReplayPort.stop [i]
- Called from: scripts.live.run_live_rail:main

CODE (only these functions are under review; STUBS are context only)
### inout.live_rail.ohlcv_replay_port:load_corpus_bars  (src/inout/live_rail/ohlcv_replay_port.py:93-125)
   93| def load_corpus_bars(
   94|     path: Path,
   95|     cfg: LiveRailConfig,
   96|     *,
   97|     limit: int | None = None,
   98| ) -> list[ClosedBar]:
   99|     """Arm A: corpus rows -> ClosedBar, bypassing BarBuilder."""
  100|     tf = int(cfg.timeframe_seconds)
  101|     bars: list[ClosedBar] = []
  102|     for idx, row in enumerate(read_corpus_rows(path, limit)):
  103|         start = row["timestamp"]
  104|         candle = Candle(
  105|             timestamp=start,
  106|             open=row["open"],
  107|             high=row["high"],
  108|             low=row["low"],
  109|             close=row["close"],
  110|             volume=row["volume"],
  111|             index=idx,
  112|         )
  113|         bar = ClosedBar(
  114|             candle=candle,
  115|             extras={},
  116|             symbol=cfg.symbol,
  117|             clock_basis=cfg.clock_basis,
  118|             venue=cfg.data_venue,
  119|             n_ticks=0,          # injected, not aggregated - do not claim tick support
  120|             period_start=start,
  121|             period_end=start + timedelta(seconds=tf),
  122|         )
  123|         bar.validate()
  124|         bars.append(bar)
  125|     return bars

### inout.live_rail.ohlcv_replay_port:OhlcvTickReplayPort.__init__  (src/inout/live_rail/ohlcv_replay_port.py:175-186)
  175|     def __init__(
  176|         self,
  177|         cfg: LiveRailConfig,
  178|         corpus: Path,
  179|         *,
  180|         limit: int | None = None,
  181|     ) -> None:
  182|         self._cfg = cfg
  183|         self._corpus = Path(corpus)
  184|         self._limit = limit
  185|         self._rows: list[dict[str, Any]] = []
  186|         self._running = False

### inout.live_rail.ohlcv_replay_port:OhlcvTickReplayPort.start  (src/inout/live_rail/ohlcv_replay_port.py:193-203)
  193|     async def start(self) -> None:
  194|         self._rows = read_corpus_rows(self._corpus, self._limit)
  195|         if len(self._rows) < 2:
  196|             raise ValueError(
  197|                 "OhlcvTickReplayPort: need >=2 rows (BarBuilder closes on the next period)"
  198|             )
  199|         logger.info(
  200|             "LIVE_RAIL: replay corpus %s rows=%d symbol=%s basis=%s",
  201|             self._corpus, len(self._rows), self._cfg.symbol, self._cfg.clock_basis.value,
  202|         )
  203|         self._running = True

### inout.live_rail.ohlcv_replay_port:read_corpus_rows  (src/inout/live_rail/ohlcv_replay_port.py:52-90)
   52| def read_corpus_rows(path: Path, limit: int | None = None) -> list[dict[str, Any]]:
   53|     """Read a 6-column OHLCV CSV. Strict header, strict chronology, no gap filling."""
   54|     path = Path(path)
   55|     if not path.is_file():
   56|         raise FileNotFoundError(f"replay corpus not found: {path}")
   57|     rows: list[dict[str, Any]] = []
   58|     with path.open("r", encoding="utf-8", newline="") as fh:
   59|         reader = csv.DictReader(fh)
   60|         # EPIC-84 KEPT: csv.DictReader.fieldnames is None only on a fully empty
   61|         # file; normalizing to [] makes every required column correctly report
   62|         # "missing" below and raise — not a config fallback.
   63|         missing = [c for c in _REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
   64|         if missing:
   65|             raise ValueError(
   66|                 f"replay corpus {path} missing required columns: {missing} "
   67|                 f"(header={reader.fieldnames})"
   68|             )
   69|         prev: datetime | None = None
   70|         for line_no, raw in enumerate(reader, start=2):
   71|             ts = _parse_ts(str(raw["timestamp"]))
   72|             if prev is not None and ts <= prev:
   73|                 raise ValueError(
   74|                     f"replay corpus {path} line {line_no}: non-monotonic timestamp "
   75|                     f"{ts} <= {prev} (fail-closed; no reordering)"
   76|                 )
   77|             prev = ts
   78|             rows.append({
   79|                 "timestamp": ts,
   80|                 "open": float(raw["open"]),
   81|                 "high": float(raw["high"]),
   82|                 "low": float(raw["low"]),
   83|                 "close": float(raw["close"]),
   84|                 "volume": float(raw["volume"]),
   85|             })
   86|             if limit is not None and len(rows) >= limit:
   87|                 break
   88|     if not rows:
   89|         raise ValueError(f"replay corpus {path} produced 0 rows")
   90|     return rows

### inout.live_rail.ohlcv_replay_port:_parse_ts  (src/inout/live_rail/ohlcv_replay_port.py:43-49)
   43| def _parse_ts(raw: str) -> datetime:
   44|     ts = datetime.fromisoformat(raw.strip())
   45|     if ts.tzinfo is None:
   46|         # Label only. The corpus is broker-local; attaching +00:00 makes the value
   47|         # tz-aware for NormalizedTick without claiming it is true UTC.
   48|         ts = ts.replace(tzinfo=timezone.utc)
   49|     return ts
TRIVIAL (omitted, <= 4 lines): OhlcvTickReplayPort.expected_bars, OhlcvTickReplayPort.stop

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate[7], config_layer.crt_engine_v2.Candle, inout.live_rail.types.ClosedBar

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


============================== PACKET A-0227 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0227 (tier A) - root inout.live_rail.ohlcv_replay_port:OhlcvTickReplayPort.ticks
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): OhlcvTickReplayPort.ticks -> bar_to_ticks -> assert_round_trip [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### inout.live_rail.ohlcv_replay_port:OhlcvTickReplayPort.ticks  (src/inout/live_rail/ohlcv_replay_port.py:208-221)
  208|     async def ticks(self) -> AsyncIterator[NormalizedTick]:
  209|         seq = 1
  210|         for row in self._rows:
  211|             if not self._running:
  212|                 return
  213|             for tick in bar_to_ticks(
  214|                 row,
  215|                 symbol=self._cfg.symbol,
  216|                 clock_basis=self._cfg.clock_basis,
  217|                 venue=self._cfg.data_venue,
  218|                 seq_start=seq,
  219|             ):
  220|                 yield tick
  221|             seq += 4

### inout.live_rail.ohlcv_replay_port:bar_to_ticks  (src/inout/live_rail/ohlcv_replay_port.py:128-162)
  128| def bar_to_ticks(
  129|     row: dict[str, Any],
  130|     *,
  131|     symbol: str,
  132|     clock_basis: ClockBasis,
  133|     venue: VenueName,
  134|     seq_start: int,
  135| ) -> list[NormalizedTick]:
  136|     """Expand one OHLCV row into four ticks: open, high, low, close - in that order.
  137| 
  138|     ``max`` over the four prices is the bar high and ``min`` is the bar low by
  139|     construction, so ``BarBuilder`` reproduces the source bar exactly. Sizes sum to
  140|     the bar volume under ``volume_mode="sum_size"``; the whole volume rides the last
  141|     tick so the sum is exact with no float-division drift.
  142|     """
  143|     start = row["timestamp"]
  144|     prices = (row["open"], row["high"], row["low"], row["close"])
  145|     sizes = (0.0, 0.0, 0.0, float(row["volume"]))
  146|     ticks: list[NormalizedTick] = []
  147|     for offset, (px, size) in enumerate(zip(prices, sizes)):
  148|         tick = NormalizedTick(
  149|             ts=start + timedelta(seconds=offset),
  150|             symbol=symbol,
  151|             bid=px - _SYNTHETIC_HALF_SPREAD,
  152|             ask=px + _SYNTHETIC_HALF_SPREAD,
  153|             last=px,
  154|             size=size,
  155|             seq=seq_start + offset,
  156|             clock_basis=clock_basis,
  157|             venue=venue,
  158|             raw_kind="replay",
  159|         )
  160|         tick.validate()
  161|         ticks.append(tick)
  162|     return ticks

### inout.live_rail.ohlcv_replay_port:assert_round_trip  (src/inout/live_rail/ohlcv_replay_port.py:224-244)
  224| def assert_round_trip(
  225|     expected: Sequence[dict[str, Any]],
  226|     produced: Sequence[ClosedBar],
  227| ) -> None:
  228|     """Fail-closed: a rebuilt bar differing from its source means Arm B is a fiction."""
  229|     if len(produced) != len(expected):
  230|         raise AssertionError(
  231|             f"replay round-trip: produced {len(produced)} bars, expected {len(expected)}"
  232|         )
  233|     for i, (src, bar) in enumerate(zip(expected, produced)):
  234|         c = bar.candle
  235|         for field in ("open", "high", "low", "close", "volume"):
  236|             if float(getattr(c, field)) != float(src[field]):
  237|                 raise AssertionError(
  238|                     f"replay round-trip bar {i} field {field}: "
  239|                     f"rebuilt {getattr(c, field)!r} != source {src[field]!r}"
  240|                 )
  241|         if c.timestamp != src["timestamp"]:
  242|             raise AssertionError(
  243|                 f"replay round-trip bar {i} timestamp: {c.timestamp} != {src['timestamp']}"
  244|             )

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


============================== PACKET A-0228 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0228 (tier A) - root inout.live_rail.tickdb_adapter:TickDBAdapter.start
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TickDBAdapter.start -> TickDBAdapter.stop [i] -> TickDBAdapter.ticks [i] -> TickDBAdapter._parse
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### inout.live_rail.tickdb_adapter:TickDBAdapter.start  (src/inout/live_rail/tickdb_adapter.py:30-45)
   30|     async def start(self) -> None:
   31|         if not self._path.is_file():
   32|             raise FileNotFoundError(f"TickDB: missing {self._path}")
   33|         if self._require_clock:
   34|             # Phase-3: a file's own 'UTC' claim is not evidence (F-066). CH-corpus-clock-contract-v1:
   35|             # the file must carry a reviewed record naming a configured clock (provider/broker/
   36|             # clock_id exact match); the `basis=` double-conversion guard is retired with
   37|             # `feature_pipeline.session_timestamp_basis`.
   38|             require_reviewed_clock(self._path)
   39|         if self._cfg.clock_basis is ClockBasis.UTC and self._cfg.symbol == "XAUUSD":
   40|             raise RuntimeError(
   41|                 "TickDB: clock_basis=utc on XAUUSD refuses start — "
   42|                 "XAUUSD corpus is broker_local (F-066 / F-080). "
   43|                 "A true-UTC tick file mislabeled broker_local would silently mis-bucket M15."
   44|             )
   45|         self._running = True

### inout.live_rail.tickdb_adapter:TickDBAdapter.ticks  (src/inout/live_rail/tickdb_adapter.py:50-76)
   50|     async def ticks(self) -> AsyncIterator[NormalizedTick]:
   51|         last_ts: datetime | None = None
   52|         last_seq: int | None = None
   53|         with self._path.open("r", encoding="utf-8") as fh:
   54|             for line_no, line in enumerate(fh, start=1):
   55|                 if not self._running:
   56|                     return
   57|                 if not line.strip():
   58|                     continue
   59|                 raw = json.loads(line)
   60|                 tick = self._parse(raw, line_no)
   61|                 tick.validate()
   62|                 if tick.clock_basis is not self._cfg.clock_basis:
   63|                     raise ClockProvenanceError(
   64|                         f"TickDB line {line_no}: clock_basis {tick.clock_basis} "
   65|                         f"!= configured {self._cfg.clock_basis}"
   66|                     )
   67|                 if last_seq is not None and tick.seq is not None and tick.seq != last_seq + 1:
   68|                     raise RuntimeError(f"TickDB SEQ_GAP at line {line_no}")
   69|                 if last_ts is not None and tick.ts < last_ts:
   70|                     raise RuntimeError(f"TickDB time-reversed at line {line_no}")
   71|                 if self._speed > 0.0 and last_ts is not None:
   72|                     dt = (tick.ts - last_ts).total_seconds() / self._speed
   73|                     if dt > 0:
   74|                         await asyncio.sleep(min(dt, 1.0))
   75|                 last_ts, last_seq = tick.ts, tick.seq
   76|                 yield tick

### inout.live_rail.tickdb_adapter:TickDBAdapter._parse  (src/inout/live_rail/tickdb_adapter.py:78-104)
   78|     def _parse(self, raw: dict, line_no: int) -> NormalizedTick:
   79|         try:
   80|             ts = datetime.fromisoformat(str(raw["ts"]).replace("Z", "+00:00"))
   81|             if ts.tzinfo is None:
   82|                 raise ValueError(
   83|                     f"TickDB line {line_no}: naive timestamp refused "
   84|                     "(do not stamp timezone.utc — F-066)"
   85|                 )
   86|             return NormalizedTick(
   87|                 ts=ts,
   88|                 symbol=str(raw["symbol"]),
   89|                 bid=float(raw["bid"]),
   90|                 ask=float(raw["ask"]),
   91|                 last=float(raw["last"]),
   92|                 # EPIC-84 KEPT: size legitimately absent on a quote/book tick
   93|                 # (not every record is a sized trade) — same convention as
   94|                 # binance_ws_adapter's book-tick handling.
   95|                 size=float(raw.get("size", 0.0)),
   96|                 seq=int(raw["seq"]) if raw.get("seq") is not None else None,
   97|                 clock_basis=ClockBasis(str(raw["clock_basis"])),
   98|                 venue=VenueName.TICKDB,
   99|                 # EPIC-84 KEPT: this IS the tickdb replay adapter — a record with
  100|                 # no explicit tag is self-evidently replay data by construction.
  101|                 raw_kind=str(raw.get("raw_kind", "replay")),
  102|             )
  103|         except (KeyError, ValueError) as exc:
  104|             raise ValueError(f"TickDB schema fail line {line_no}: {exc}") from exc
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.ohlcv_schema:require_reviewed_clock  src/data_ingestion/ohlcv_schema.py:195  `def require_reviewed_clock(path, *, dataset: Optional[dict] = None):`  - Phase-3 gate — raise `ClockProvenanceError` unless `path` has a reviewed clock record that
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
TRIVIAL (omitted, <= 4 lines): TickDBAdapter.stop

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate[7], data_ingestion.ohlcv_schema.ClockProvenanceError, inout.live_rail.types.ClockBasis, inout.live_rail.types.NormalizedTick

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


============================== PACKET A-0229 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0229 (tier A) - root inout.live_rail.types:NormalizedTick.spread_bps
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): NormalizedTick.spread_bps -> NormalizedTick.mid -> NormalizedTick.spread_abs -> NormalizedTick.validate [i] -> ClosedBar.validate [i] -> MarketDataPort.start [i] -> MarketDataPort.stop [i] -> MarketDataPort.ticks [i]
- Called from: inout.live_rail.bar_builder:BarBuilder.on_tick

CODE (only these functions are under review; STUBS are context only)
### inout.live_rail.types:NormalizedTick.validate  (src/inout/live_rail/types.py:67-80)
   67|     def validate(self) -> None:
   68|         if self.ts.tzinfo is None:
   69|             raise ValueError(
   70|                 "NormalizedTick.ts must be timezone-aware — refuse naive; "
   71|                 "do NOT replace(tzinfo=timezone.utc) (that is the F-066 lie)"
   72|             )
   73|         if self.bid <= 0 or self.ask <= 0 or self.last <= 0:
   74|             raise ValueError("NormalizedTick: non-positive price")
   75|         if self.ask < self.bid:
   76|             raise ValueError("NormalizedTick: crossed book")
   77|         if self.size < 0:
   78|             raise ValueError("NormalizedTick: negative size")
   79|         if self.symbol.strip() == "":
   80|             raise ValueError("NormalizedTick: empty symbol")

### inout.live_rail.types:ClosedBar.validate  (src/inout/live_rail/types.py:94-100)
   94|     def validate(self) -> None:
   95|         c = self.candle
   96|         validate_ohlcv_row(
   97|             c.open, c.high, c.low, c.close, c.volume, source="BarBuilder",
   98|         )
   99|         if self.period_end <= self.period_start:
  100|             raise ValueError("ClosedBar: empty period")
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.ohlcv_schema:validate_ohlcv_row  src/data_ingestion/ohlcv_schema.py:283  `def validate_ohlcv_row(`  - Value-integrity gate for one already-parsed candle (streaming/CSV loaders).
TRIVIAL (omitted, <= 4 lines): NormalizedTick.spread_bps, NormalizedTick.mid, NormalizedTick.spread_abs, MarketDataPort.start, MarketDataPort.stop, MarketDataPort.ticks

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


============================== PACKET A-0230 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0230 (tier A) - root inout.mt5_candle_fetcher:MT5FetcherConfig.from_section
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MT5FetcherConfig.from_section -> _require -> MT5CandleFetcher.__init__ [i] -> MT5CandleFetcher._tf_map -> MT5CandleFetcher.fetch [i] -> MT5CandleFetcher._px -> MT5CandleFetcher._write_csv
- Called from: inout.mt5_candle_fetcher:MT5CandleFetcher._rows_from_rates, inout.mt5_candle_fetcher:MT5CandleFetcher.fetch_recent, scripts.data.fetch_and_verify_mt5:main, scripts.data.fetch_candles_mt5:main
KNOWN (already recorded - do NOT re-report these):
- F-035: The entry-information null generalizes from crypto to FX majors — first non-crypto asset-class test
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-098: MT5 `rates['time']` is the bar OPEN — proven by execution, not by belief, for the mt5 acquisition family

CODE (only these functions are under review; STUBS are context only)
### inout.mt5_candle_fetcher:MT5FetcherConfig.from_section  (src/inout/mt5_candle_fetcher.py:87-96)
   87|     def from_section(cls, section: dict) -> "MT5FetcherConfig":
   88|         """Build config directly from an mt5_data section dict."""
   89|         return cls(
   90|             symbol=str(_require(section, "symbol")).upper(),
   91|             timeframe=str(_require(section, "timeframe")).upper(),
   92|             start_date=str(_require(section, "start_date")),
   93|             end_date=str(_require(section, "end_date")),
   94|             output_dir=Path(str(_require(section, "output_dir"))),
   95|             out_name=(str(section["out_name"]).upper() if section.get("out_name") else None),
   96|         )

### inout.mt5_candle_fetcher:_require  (src/inout/mt5_candle_fetcher.py:60-67)
   60| def _require(cfg: dict, key: str) -> object:
   61|     """Strict accessor — raises KeyError with a helpful message if key is absent."""
   62|     if key not in cfg:
   63|         raise KeyError(
   64|             f"MT5CandleFetcher: required config key '{key}' missing from the "
   65|             f"'mt5_data' section / CLI args."
   66|         )
   67|     return cfg[key]

### inout.mt5_candle_fetcher:MT5CandleFetcher.__init__  (src/inout/mt5_candle_fetcher.py:122-138)
  122|     def __init__(self, cfg: MT5FetcherConfig) -> None:
  123|         if not _MT5_AVAILABLE or mt5 is None:
  124|             raise RuntimeError(
  125|                 "MetaTrader5 package not installed. Run: pip install MetaTrader5"
  126|             )
  127|         if cfg.timeframe not in self.SUPPORTED_TIMEFRAMES:
  128|             raise ValueError(
  129|                 f"Unsupported timeframe '{cfg.timeframe}'. "
  130|                 f"Supported: {sorted(self.SUPPORTED_TIMEFRAMES)}"
  131|             )
  132|         self._cfg = cfg
  133|         self._cfg.output_dir.mkdir(parents=True, exist_ok=True)
  134|         self._tf_const = self._tf_map()[cfg.timeframe]
  135|         logger.info(
  136|             "MT5CandleFetcher ready | symbol=%s tf=%s out=%s",
  137|             cfg.symbol, cfg.timeframe, cfg.output_dir,
  138|         )

### inout.mt5_candle_fetcher:MT5CandleFetcher._tf_map  (src/inout/mt5_candle_fetcher.py:141-146)
  141|     def _tf_map() -> dict:
  142|         return {
  143|             "M1": mt5.TIMEFRAME_M1, "M5": mt5.TIMEFRAME_M5, "M15": mt5.TIMEFRAME_M15,
  144|             "M30": mt5.TIMEFRAME_M30, "H1": mt5.TIMEFRAME_H1, "H4": mt5.TIMEFRAME_H4,
  145|             "D1": mt5.TIMEFRAME_D1,
  146|         }

### inout.mt5_candle_fetcher:MT5CandleFetcher.fetch  (src/inout/mt5_candle_fetcher.py:148-211)
  148|     def fetch(self) -> Path:
  149|         """Fetch [start_date, end_date) and write a single sorted, de-duped CSV."""
  150|         start_dt = datetime.datetime.strptime(self._cfg.start_date, "%Y-%m-%d").replace(
  151|             tzinfo=datetime.timezone.utc
  152|         )
  153|         end_dt = datetime.datetime.strptime(self._cfg.end_date, "%Y-%m-%d").replace(
  154|             tzinfo=datetime.timezone.utc
  155|         )
  156| 
  157|         if not mt5.initialize():
  158|             raise RuntimeError(
  159|                 f"MT5 initialize() failed: {mt5.last_error()}. "
  160|                 "Is the MetaTrader 5 terminal running and logged into an account?"
  161|             )
  162|         try:
  163|             # Ensure the symbol is selected in Market Watch before requesting rates.
  164|             if not mt5.symbol_select(self._cfg.symbol, True):
  165|                 raise RuntimeError(
  166|                     f"MT5 symbol_select failed for '{self._cfg.symbol}': {mt5.last_error()}. "
  167|                     "Check the broker's symbol name (pass --symbol to override)."
  168|                 )
  169|             # Tick precision for this instrument (EURUSD=5, USDJPY=3, XAUUSD=2) — used to
  170|             # round away float64 representation noise so the CSV matches the canonical files.
  171|             info = mt5.symbol_info(self._cfg.symbol)
  172|             digits = int(info.digits) if info is not None else None
  173|             rates = mt5.copy_rates_range(
  174|                 self._cfg.symbol, self._tf_const, start_dt, end_dt
  175|             )
  176|         finally:
  177|             mt5.shutdown()
  178| 
  179|         if rates is None or len(rates) == 0:
  180|             raise RuntimeError(
  181|                 f"MT5 returned 0 candles for {self._cfg.symbol} {self._cfg.timeframe} "
  182|                 f"({self._cfg.start_date} -> {self._cfg.end_date}). The broker may not "
  183|                 "serve this history — scroll the chart back in the terminal to force a "
  184|                 "download, or try another broker/demo."
  185|             )
  186| 
  187|         rows: List[dict] = []
  188|         for r in rates:
  189|             dt = datetime.datetime.fromtimestamp(int(r["time"]), tz=datetime.timezone.utc)
  190|             if not (start_dt <= dt < end_dt):
  191|                 continue   # match the [start, end) convention of the AV fetcher
  192|             rows.append({
  193|                 "_dt":    dt,
  194|                 "open":   self._px(r["open"], digits),
  195|                 "high":   self._px(r["high"], digits),
  196|                 "low":    self._px(r["low"], digits),
  197|                 "close":  self._px(r["close"], digits),
  198|                 "volume": int(r["tick_volume"]),
  199|             })
  200|         rows.sort(key=lambda x: x["_dt"])
  201| 
  202|         # De-dupe by timestamp (keep first) — defensive; MT5 bars are already unique.
  203|         seen: set = set()
  204|         uniq: List[dict] = []
  205|         for r in rows:
  206|             if r["_dt"] in seen:
  207|                 continue
  208|             seen.add(r["_dt"])
  209|             uniq.append(r)
  210| 
  211|         return self._write_csv(uniq)

### inout.mt5_candle_fetcher:MT5CandleFetcher._write_csv  (src/inout/mt5_candle_fetcher.py:315-328)
  315|     def _write_csv(self, rows: List[dict]) -> Path:
  316|         """Write rows to a canonical `{stem}_{timeframe}.csv` (timestamp,O,H,L,C,volume)."""
  317|         stem = self._cfg.out_name or self._cfg.symbol
  318|         out_path = self._cfg.output_dir / f"{stem}_{self._cfg.timeframe}.csv"
  319|         with open(out_path, "w", newline="", encoding="utf-8") as fh:
  320|             writer = csv.writer(fh)
  321|             writer.writerow(["timestamp", "open", "high", "low", "close", "volume"])
  322|             for r in rows:
  323|                 writer.writerow([
  324|                     r["_dt"].strftime("%Y-%m-%d %H:%M:%S"),
  325|                     r["open"], r["high"], r["low"], r["close"], r["volume"],
  326|                 ])
  327|         logger.info("Wrote %d candles -> %s", len(rows), out_path)
  328|         return out_path.resolve()
STUBS (callees outside this flow - signature + first docstring line only)
- research.mt5_cost_calibration:MT5CostReader.symbol_info  src/research/mt5_cost_calibration.py:222  `def symbol_info(self, symbol: str) -> dict:`  - Contract-spec fields for `symbol` (swap, contract size, point, ...)
TRIVIAL (omitted, <= 4 lines): MT5CandleFetcher._px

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


============================== PACKET A-0231 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0231 (tier A) - root inout.mt5_candle_fetcher:MT5CandleFetcher.fetch_recent
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MT5CandleFetcher.fetch_recent -> MT5CandleFetcher._rows_from_rates -> MT5CandleFetcher.discover_symbols [i]
- Called from: scripts.data.fetch_and_verify_mt5:main
KNOWN (already recorded - do NOT re-report these):
- F-035: The entry-information null generalizes from crypto to FX majors — first non-crypto asset-class test
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-098: MT5 `rates['time']` is the bar OPEN — proven by execution, not by belief, for the mt5 acquisition family

CODE (only these functions are under review; STUBS are context only)
### inout.mt5_candle_fetcher:MT5CandleFetcher.fetch_recent  (src/inout/mt5_candle_fetcher.py:219-258)
  219|     def fetch_recent(self, _count: int | None = None) -> Path:
  220|         """Fetch the DEEPEST recent window the broker serves for this timeframe, via a
  221|         copy_rates_range depth probe (used when the full window returns 0 — typically M5).
  222| 
  223|         `_count` is accepted for call-site compatibility but ignored: depth is the broker's,
  224|         not a bar count. Writes the deepest non-empty window; the result still flows through the
  225|         same strict gate. Raises if even the shallowest probe is empty."""
  226|         now = datetime.datetime.now(tz=datetime.timezone.utc).replace(second=0, microsecond=0)
  227|         if not mt5.initialize():
  228|             raise RuntimeError(
  229|                 f"MT5 initialize() failed: {mt5.last_error()}. Is the terminal running?"
  230|             )
  231|         try:
  232|             if not mt5.symbol_select(self._cfg.symbol, True):
  233|                 raise RuntimeError(
  234|                     f"MT5 symbol_select failed for '{self._cfg.symbol}': {mt5.last_error()}."
  235|                 )
  236|             info = mt5.symbol_info(self._cfg.symbol)
  237|             digits = int(info.digits) if info is not None else None
  238|             best_rates = None
  239|             best_days = 0
  240|             for days in self._PROBE_DAYS:
  241|                 start = now - datetime.timedelta(days=days)
  242|                 rates = mt5.copy_rates_range(self._cfg.symbol, self._tf_const, start, now)
  243|                 if rates is not None and len(rates) > 0:
  244|                     best_rates, best_days = rates, days   # keep going deeper
  245|                 else:
  246|                     break                                  # deeper start won't help
  247|         finally:
  248|             mt5.shutdown()
  249| 
  250|         if best_rates is None or len(best_rates) == 0:
  251|             raise RuntimeError(
  252|                 f"MT5 returned 0 candles for {self._cfg.symbol} {self._cfg.timeframe} at every "
  253|                 f"probe depth {self._PROBE_DAYS}. Open the chart in the terminal to populate it."
  254|             )
  255|         logger.info("max-recent: %s %s served deepest at ~%d days (%d bars)",
  256|                     self._cfg.symbol, self._cfg.timeframe, best_days, len(best_rates))
  257|         rows = self._rows_from_rates(best_rates, digits, window=None)
  258|         return self._write_csv(rows)

### inout.mt5_candle_fetcher:MT5CandleFetcher._rows_from_rates  (src/inout/mt5_candle_fetcher.py:286-307)
  286|     def _rows_from_rates(self, rates, digits: Optional[int], window) -> List[dict]:
  287|         """Convert MT5 rates -> sorted, de-duped row dicts. `window`=(start_dt,end_dt) applies
  288|         the [start,end) filter; None keeps all (max-recent path)."""
  289|         rows: List[dict] = []
  290|         for r in rates:
  291|             dt = datetime.datetime.fromtimestamp(int(r["time"]), tz=datetime.timezone.utc)
  292|             if window is not None and not (window[0] <= dt < window[1]):
  293|                 continue
  294|             rows.append({
  295|                 "_dt": dt, "open": self._px(r["open"], digits), "high": self._px(r["high"], digits),
  296|                 "low": self._px(r["low"], digits), "close": self._px(r["close"], digits),
  297|                 "volume": int(r["tick_volume"]),
  298|             })
  299|         rows.sort(key=lambda x: x["_dt"])
  300|         seen: set = set()
  301|         uniq: List[dict] = []
  302|         for r in rows:
  303|             if r["_dt"] in seen:
  304|                 continue
  305|             seen.add(r["_dt"])
  306|             uniq.append(r)
  307|         return uniq

### inout.mt5_candle_fetcher:MT5CandleFetcher.discover_symbols  (src/inout/mt5_candle_fetcher.py:261-282)
  261|     def discover_symbols(substrings: List[str]) -> List[str]:
  262|         """Broker symbols whose name OR group-path contains any of `substrings` (case-insensitive).
  263|         Used to auto-discover crypto (e.g. group path 'Crypto\\BTCUSD'). Requires the terminal."""
  264|         if not _MT5_AVAILABLE or mt5 is None:
  265|             raise RuntimeError("MetaTrader5 package not installed. Run: pip install MetaTrader5")
  266|         if not mt5.initialize():
  267|             raise RuntimeError(f"MT5 initialize() failed: {mt5.last_error()}.")
  268|         try:
  269|             subs = [s.upper() for s in substrings]
  270|             found: set = set()
  271|             # EPIC-84 KEPT: mt5.symbols_get() is documented to return None on a
  272|             # terminal-level failure (distinct from an empty tuple = no symbols);
  273|             # s.path is an external MT5 SymbolInfo attribute that varies by
  274|             # broker/symbol type. Both are external-API shape, not config.
  275|             for s in (mt5.symbols_get() or []):
  276|                 name = s.name.upper()
  277|                 path = getattr(s, "path", "").upper()
  278|                 if any(sub in name or sub in path for sub in subs):
  279|                     found.add(s.name)
  280|             return sorted(found)
  281|         finally:
  282|             mt5.shutdown()
STUBS (callees outside this flow - signature + first docstring line only)
- inout.mt5_candle_fetcher:MT5CandleFetcher._write_csv  src/inout/mt5_candle_fetcher.py:315  `def _write_csv(self, rows: List[dict]) -> Path:`  - Write rows to a canonical `{stem}_{timeframe}.csv` (timestamp,O,H,L,C,volume).
- research.mt5_cost_calibration:MT5CostReader.symbol_info  src/research/mt5_cost_calibration.py:222  `def symbol_info(self, symbol: str) -> dict:`  - Contract-spec fields for `symbol` (swap, contract size, point, ...)
- inout.mt5_candle_fetcher:MT5CandleFetcher._px  src/inout/mt5_candle_fetcher.py:310  `def _px(value, digits: Optional[int]) -> float:`  - Coerce a price to a clean float at the instrument's tick precision.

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

