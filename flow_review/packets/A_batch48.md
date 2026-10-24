
============================== PACKET A-0232 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0232 (tier A) - root inout.perp_funding_fetcher:PerpFundingFetcher.fetch_all
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ms_to_str -> PerpFundingFetcher._paginate_klines [i] -> PerpFundingFetcher._normalize_basis [i] -> _load_perp_cfg [i] -> PerpFundingFetcher.__init__ [i]
- Called from: inout.perp_funding_fetcher:PerpFundingFetcher._write_csv, inout.perp_funding_fetcher:PerpFundingFetcher.fetch, scripts.data.fetch_perp_funding:main
KNOWN (already recorded - do NOT re-report these):
- F-032: Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is NOT monetizable net of costs

CODE (only these functions are under review; STUBS are context only)
### inout.perp_funding_fetcher:_ms_to_str  (src/inout/perp_funding_fetcher.py:89-94)
   89| def _ms_to_str(ms: int) -> str:
   90|     """Format unix-ms as the spot-CSV UTC string 'YYYY-MM-DD HH:MM:SS'.
   91| 
   92|     Presentation only — called at write time, never mixed into transport/identity.
   93|     """
   94|     return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(_TS_FMT)

### inout.perp_funding_fetcher:PerpFundingFetcher._paginate_klines  (src/inout/perp_funding_fetcher.py:270-278)
  270|     def _paginate_klines(self, symbol: str, start_ms: int, end_ms: int) -> List[list]:
  271|         """Page the premiumIndexKlines endpoint; raise if a page fails to advance."""
  272|         def last_time(page: list) -> int:
  273|             return int(page[-1][0])  # kline openTime (ms)
  274| 
  275|         return self._paginate(
  276|             symbol, start_ms, end_ms, self._cfg.basis_path,
  277|             extra={"interval": self._cfg.interval}, last_time=last_time,
  278|         )

### inout.perp_funding_fetcher:PerpFundingFetcher._normalize_basis  (src/inout/perp_funding_fetcher.py:327-338)
  327|     def _normalize_basis(raw: Iterable[list]) -> List[Tuple[int, float]]:
  328|         """Raw premiumIndexKlines list -> sorted, deduped [(openTime_ms, close)]."""
  329|         seen: set[int] = set()
  330|         out: List[Tuple[int, float]] = []
  331|         for k in raw:
  332|             ts = int(k[0])           # openTime
  333|             if ts in seen:
  334|                 continue
  335|             seen.add(ts)
  336|             out.append((ts, float(k[4])))  # close = premium index
  337|         out.sort(key=lambda x: x[0])
  338|         return out

### inout.perp_funding_fetcher:_load_perp_cfg  (src/inout/perp_funding_fetcher.py:109-123)
  109| def _load_perp_cfg() -> dict:
  110|     """Load the 'perp_funding_data' section from the active production config."""
  111|     try:
  112|         cfg = get_prod_section("perp_funding_data")
  113|     except ImportError as exc:  # pragma: no cover - import wiring
  114|         raise RuntimeError(
  115|             f"Failed to import production_config: {exc}. "
  116|             "Cannot load perp_funding_data settings."
  117|         ) from exc
  118|     if not cfg:
  119|         raise RuntimeError(
  120|             "perp_funding_data section missing from production config JSON. "
  121|             "Add it to the active production config."
  122|         )
  123|     return cfg

### inout.perp_funding_fetcher:PerpFundingFetcher.__init__  (src/inout/perp_funding_fetcher.py:175-181)
  175|     def __init__(self, cfg: PerpFetcherConfig) -> None:
  176|         self._cfg = cfg
  177|         self._cfg.out_dir.mkdir(parents=True, exist_ok=True)
  178|         logger.info(
  179|             "PerpFundingFetcher ready | base=%s interval=%s out=%s instruments=%s",
  180|             cfg.base_url, cfg.interval, cfg.out_dir, ",".join(cfg.instruments),
  181|         )
STUBS (callees outside this flow - signature + first docstring line only)
- inout.perp_funding_fetcher:PerpFundingFetcher._paginate  src/inout/perp_funding_fetcher.py:280  `def _paginate(self, symbol, start_ms, end_ms, path, extra, last_time) -> list:`  - Shared cursor pagination with a strict progress guard.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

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


============================== PACKET A-0233 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0233 (tier A) - root inout.perp_funding_fetcher:PerpFundingFetcher.from_prod_config
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PerpFundingFetcher.from_prod_config -> PerpFetcherConfig.from_prod_config -> _require -> PerpFetcherConfig.from_section
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-032: Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is NOT monetizable net of costs

CODE (only these functions are under review; STUBS are context only)
### inout.perp_funding_fetcher:_require  (src/inout/perp_funding_fetcher.py:99-106)
   99| def _require(cfg: dict, key: str) -> object:
  100|     """Strict accessor — raises KeyError if the key is absent (no silent defaults)."""
  101|     if key not in cfg:
  102|         raise KeyError(
  103|             f"PerpFundingFetcher: required config key '{key}' missing from "
  104|             f"'perp_funding_data' section. Add it to the active production config."
  105|         )
  106|     return cfg[key]

### inout.perp_funding_fetcher:PerpFetcherConfig.from_section  (src/inout/perp_funding_fetcher.py:149-162)
  149|     def from_section(cls, section: dict) -> "PerpFetcherConfig":
  150|         """Build config directly from the perp_funding_data section dict (strict)."""
  151|         instruments = tuple(str(s).upper() for s in _require(section, "instruments"))  # type: ignore[arg-type]
  152|         return cls(
  153|             base_url=str(_require(section, "base_url")).rstrip("/"),
  154|             instruments=instruments,
  155|             funding_path=str(_require(section, "funding_path")),
  156|             basis_path=str(_require(section, "basis_path")),
  157|             interval=str(_require(section, "interval")),
  158|             request_timeout_s=float(_require(section, "request_timeout_s")),
  159|             request_delay_s=float(_require(section, "request_delay_s")),
  160|             max_limit=int(_require(section, "max_limit")),
  161|             out_dir=Path(str(_require(section, "out_dir"))),
  162|         )
TRIVIAL (omitted, <= 4 lines): PerpFundingFetcher.from_prod_config, PerpFetcherConfig.from_prod_config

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


============================== PACKET A-0234 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0234 (tier A) - root inout.perp_funding_fetcher:PerpFundingFetcher.fetch_all
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PerpFundingFetcher.fetch_all -> PerpFundingFetcher.fetch -> _date_to_ms -> PerpFundingFetcher._paginate_funding -> PerpFundingFetcher._paginate -> PerpFundingFetcher._get_json -> PerpFundingFetcher._normalize_funding -> PerpFundingFetcher._write_csv
- Called from: inout.perp_funding_fetcher:PerpFundingFetcher._paginate_klines
KNOWN (already recorded - do NOT re-report these):
- F-032: Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is NOT monetizable net of costs

CODE (only these functions are under review; STUBS are context only)
### inout.perp_funding_fetcher:PerpFundingFetcher.fetch_all  (src/inout/perp_funding_fetcher.py:234-244)
  234|     def fetch_all(
  235|         self,
  236|         start: str,
  237|         end: str,
  238|         signals: Iterable[str] = (SIGNAL_FUNDING, SIGNAL_BASIS),
  239|     ) -> dict[str, dict[str, Path]]:
  240|         """Fetch the requested signals for every configured instrument."""
  241|         out: dict[str, dict[str, Path]] = {}
  242|         for instr in self._cfg.instruments:
  243|             out[instr] = self.fetch(instr, start, end, signals)
  244|         return out

### inout.perp_funding_fetcher:PerpFundingFetcher.fetch  (src/inout/perp_funding_fetcher.py:190-232)
  190|     def fetch(
  191|         self,
  192|         instrument: str,
  193|         start: str,
  194|         end: str,
  195|         signals: Iterable[str] = (SIGNAL_FUNDING, SIGNAL_BASIS),
  196|     ) -> dict[str, Path]:
  197|         """Fetch the requested signals for one instrument over [start, end).
  198| 
  199|         Parameters
  200|         ----------
  201|         instrument : str   e.g. "BNBUSDT"
  202|         start, end : str   'YYYY-MM-DD' UTC (start inclusive, end exclusive)
  203|         signals    : iterable of {"funding", "basis"}
  204| 
  205|         Returns
  206|         -------
  207|         dict[str, Path]   signal name -> written CSV path
  208|         """
  209|         symbol = instrument.upper()
  210|         start_ms, end_ms = _date_to_ms(start), _date_to_ms(end)
  211|         wanted = set(signals)
  212|         written: dict[str, Path] = {}
  213| 
  214|         if SIGNAL_FUNDING in wanted:
  215|             raw = self._paginate_funding(symbol, start_ms, end_ms)
  216|             rows = self._normalize_funding(raw)
  217|             rows = [(ts, v) for ts, v in rows if start_ms <= ts < end_ms]
  218|             path = self._cfg.out_dir / f"{symbol}{_FUNDING_SUFFIX}"
  219|             self._write_csv(path, _FUNDING_COL, rows)
  220|             logger.info("%s funding: %d rows -> %s", symbol, len(rows), path)
  221|             written[SIGNAL_FUNDING] = path
  222| 
  223|         if SIGNAL_BASIS in wanted:
  224|             raw = self._paginate_klines(symbol, start_ms, end_ms)
  225|             rows = self._normalize_basis(raw)
  226|             rows = [(ts, v) for ts, v in rows if start_ms <= ts < end_ms]
  227|             path = self._cfg.out_dir / f"{symbol}{_BASIS_SUFFIX}"
  228|             self._write_csv(path, _BASIS_COL, rows)
  229|             logger.info("%s basis: %d rows -> %s", symbol, len(rows), path)
  230|             written[SIGNAL_BASIS] = path
  231| 
  232|         return written

### inout.perp_funding_fetcher:PerpFundingFetcher._paginate_funding  (src/inout/perp_funding_fetcher.py:260-268)
  260|     def _paginate_funding(self, symbol: str, start_ms: int, end_ms: int) -> List[dict]:
  261|         """Page the fundingRate endpoint; raise if a page fails to advance."""
  262|         def last_time(page: list) -> int:
  263|             return int(page[-1]["fundingTime"])
  264| 
  265|         return self._paginate(
  266|             symbol, start_ms, end_ms, self._cfg.funding_path,
  267|             extra={}, last_time=last_time,
  268|         )

### inout.perp_funding_fetcher:PerpFundingFetcher._paginate  (src/inout/perp_funding_fetcher.py:280-308)
  280|     def _paginate(self, symbol, start_ms, end_ms, path, extra, last_time) -> list:
  281|         """Shared cursor pagination with a strict progress guard.
  282| 
  283|         Advances ``startTime`` past the last event time each page. If a page does
  284|         not strictly advance (API bug / repeated last page), raise rather than
  285|         hang — most pagination failures stall, they do not crash.
  286|         """
  287|         out: list = []
  288|         cursor = start_ms
  289|         prev_last: int | None = None
  290|         while cursor < end_ms:
  291|             params = {"symbol": symbol, "startTime": cursor, "endTime": end_ms,
  292|                       "limit": self._cfg.max_limit, **extra}
  293|             page = self._get_json(path, params)
  294|             if not page:
  295|                 break
  296|             out.extend(page)
  297|             cur_last = last_time(page)
  298|             if prev_last is not None and cur_last <= prev_last:
  299|                 raise RuntimeError(
  300|                     f"{path} pagination not advancing for {symbol}: "
  301|                     f"last={cur_last} <= prev={prev_last}"
  302|                 )
  303|             prev_last = cur_last
  304|             if len(page) < self._cfg.max_limit:
  305|                 break
  306|             cursor = cur_last + 1
  307|             time.sleep(self._cfg.request_delay_s)
  308|         return out

### inout.perp_funding_fetcher:PerpFundingFetcher._get_json  (src/inout/perp_funding_fetcher.py:248-256)
  248|     def _get_json(self, path: str, params: dict) -> list:
  249|         """GET base_url+path?params and parse JSON. The single network call."""
  250|         url = f"{self._cfg.base_url}{path}?{urllib.parse.urlencode(params)}"
  251|         logger.debug("GET %s", url)
  252|         try:
  253|             with urllib.request.urlopen(url, timeout=self._cfg.request_timeout_s) as resp:
  254|                 return json.loads(resp.read().decode("utf-8"))
  255|         except urllib.error.URLError as exc:
  256|             raise RuntimeError(f"Network error fetching {path}: {exc}") from exc

### inout.perp_funding_fetcher:PerpFundingFetcher._normalize_funding  (src/inout/perp_funding_fetcher.py:313-324)
  313|     def _normalize_funding(raw: Iterable[dict]) -> List[Tuple[int, float]]:
  314|         """Raw fundingRate list -> sorted, deduped [(fundingTime_ms, rate)]."""
  315|         seen: set[int] = set()
  316|         out: List[Tuple[int, float]] = []
  317|         for r in raw:
  318|             ts = int(r["fundingTime"])
  319|             if ts in seen:
  320|                 continue
  321|             seen.add(ts)
  322|             out.append((ts, float(r["fundingRate"])))
  323|         out.sort(key=lambda x: x[0])
  324|         return out

### inout.perp_funding_fetcher:PerpFundingFetcher._write_csv  (src/inout/perp_funding_fetcher.py:342-353)
  342|     def _write_csv(self, path: Path, value_col: str, rows: Iterable[Tuple[int, float]]) -> None:
  343|         """Write [(ts_ms, value)] as 'timestamp,<value_col>'.
  344| 
  345|         ``lineterminator="\\n"`` + ``encoding="utf-8"`` + ``newline=""`` pin the
  346|         bytes across platforms so re-runs are byte-identical.
  347|         """
  348|         path.parent.mkdir(parents=True, exist_ok=True)
  349|         with open(path, "w", newline="", encoding="utf-8") as fh:
  350|             writer = csv.writer(fh, lineterminator="\n")
  351|             writer.writerow(["timestamp", value_col])
  352|             for ts, val in rows:
  353|                 writer.writerow([_ms_to_str(ts), val])
STUBS (callees outside this flow - signature + first docstring line only)
- inout.perp_funding_fetcher:PerpFundingFetcher._paginate_klines  src/inout/perp_funding_fetcher.py:270  `def _paginate_klines(self, symbol: str, start_ms: int, end_ms: int) -> List[list]:`  - Page the premiumIndexKlines endpoint; raise if a page fails to advance.
- inout.perp_funding_fetcher:PerpFundingFetcher._normalize_basis  src/inout/perp_funding_fetcher.py:327  `def _normalize_basis(raw: Iterable[list]) -> List[Tuple[int, float]]:`  - Raw premiumIndexKlines list -> sorted, deduped [(openTime_ms, close)].
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
- inout.perp_funding_fetcher:_ms_to_str  src/inout/perp_funding_fetcher.py:89  `def _ms_to_str(ms: int) -> str:`  - Format unix-ms as the spot-CSV UTC string 'YYYY-MM-DD HH:MM:SS'.
TRIVIAL (omitted, <= 4 lines): _date_to_ms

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


============================== PACKET A-0235 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0235 (tier A) - root live.mt5_bridge:_now_iso
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _now_iso -> MT5Bridge.__init__ [i] -> MT5Bridge.from_prod_config [i] -> MT5Bridge.connect [i] -> MT5Bridge.disconnect [i] -> MT5Bridge.is_connected [i] -> MT5Bridge.close_position [i] -> MT5Bridge.get_account_info [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### live.mt5_bridge:MT5Bridge.__init__  (src/live/mt5_bridge.py:87-109)
   87|     def __init__(
   88|         self,
   89|         enabled: bool = True,
   90|         dry_run: bool = True,
   91|         magic: int = 20260501,
   92|         deviation: int = 20,
   93|         slippage: int = 3,
   94|         lot_min: float = 0.01,
   95|         lot_max: float = 5.0,
   96|     ) -> None:
   97|         self._enabled   = enabled
   98|         self._dry_run   = dry_run or not _MT5_AVAILABLE
   99|         self._magic     = magic
  100|         self._deviation = deviation
  101|         self._slippage  = slippage
  102|         self._lot_min   = lot_min
  103|         self._lot_max   = lot_max
  104|         self._connected = False
  105| 
  106|         if not _MT5_AVAILABLE:
  107|             logger.warning(
  108|                 "MT5Bridge: MetaTrader5 package not installed — dry_run enforced."
  109|             )

### live.mt5_bridge:MT5Bridge.from_prod_config  (src/live/mt5_bridge.py:112-131)
  112|     def from_prod_config(cls) -> "MT5Bridge":
  113|         """Build from the DECLARED ``live_integration.mt5`` section.
  114| 
  115|         EPIC-84: all seven keys are required and read exactly once; a missing key
  116|         raises ``ConfigKeyMissingError`` naming every key that is absent (the
  117|         message carries section + consumer). No literal fallback is applied.
  118|         """
  119|         section = get_prod_section("live_integration")
  120|         mt5 = require(section, "mt5", section_name="live_integration", consumer="MT5Bridge")
  121|         cfg = require_all(mt5, cls._CFG_KEYS, section_name=cls._CFG_SECTION,
  122|                           consumer="MT5Bridge")
  123|         return cls(
  124|             enabled   = bool(cfg["enabled"]),
  125|             dry_run   = bool(cfg["dry_run"]),
  126|             magic     = int(cfg["magic"]),
  127|             deviation = int(cfg["deviation"]),
  128|             slippage  = int(cfg["slippage"]),
  129|             lot_min   = float(cfg["lot_min"]),
  130|             lot_max   = float(cfg["lot_max"]),
  131|         )

### live.mt5_bridge:MT5Bridge.connect  (src/live/mt5_bridge.py:135-154)
  135|     def connect(self) -> bool:
  136|         """Initialize MT5 connection. Returns True on success."""
  137|         if not self._enabled:
  138|             self._connected = False
  139|             return False
  140|         if self._dry_run:
  141|             self._connected = True
  142|             return True
  143|         if not _MT5_AVAILABLE:
  144|             return False
  145|         try:
  146|             if _mt5.initialize():
  147|                 self._connected = True
  148|                 logger.info("MT5Bridge: connected to MetaTrader 5 terminal.")
  149|                 return True
  150|             logger.warning("MT5Bridge: mt5.initialize() failed — %s", _mt5.last_error())
  151|             return False
  152|         except Exception as exc:
  153|             logger.warning("MT5Bridge: connection error: %s", exc)
  154|             return False

### live.mt5_bridge:MT5Bridge.disconnect  (src/live/mt5_bridge.py:156-162)
  156|     def disconnect(self) -> None:
  157|         if _MT5_AVAILABLE and not self._dry_run:
  158|             try:
  159|                 _mt5.shutdown()
  160|             except Exception:
  161|                 pass
  162|         self._connected = False

### live.mt5_bridge:MT5Bridge.close_position  (src/live/mt5_bridge.py:246-299)
  246|     def close_position(self, ticket: int, symbol: str, lot_size: float) -> bool:
  247|         """
  248|         Close an open position by ticket.
  249| 
  250|         Returns True on success (or dry-run). False on failure.
  251|         """
  252|         if not self._enabled:
  253|             return False
  254| 
  255|         logger.info(
  256|             "MT5Bridge: %s close ticket=%d symbol=%s lot=%.2f",
  257|             "DRY-RUN" if self._dry_run else "CLOSE",
  258|             ticket, symbol, lot_size,
  259|         )
  260| 
  261|         if self._dry_run or not _MT5_AVAILABLE:
  262|             return True
  263| 
  264|         try:
  265|             pos = _mt5.positions_get(ticket=ticket)
  266|             if not pos:
  267|                 logger.warning("MT5Bridge: position ticket=%d not found.", ticket)
  268|                 return False
  269| 
  270|             p = pos[0]
  271|             close_type = self._ORDER_SELL if p.type == self._ORDER_BUY else self._ORDER_BUY
  272|             tick = _mt5.symbol_info_tick(p.symbol)
  273|             price = tick.bid if close_type == self._ORDER_SELL else tick.ask
  274| 
  275|             request = {
  276|                 "action":    _mt5.TRADE_ACTION_DEAL,
  277|                 "symbol":    p.symbol,
  278|                 "volume":    p.volume,
  279|                 "type":      close_type,
  280|                 "position":  ticket,
  281|                 "price":     price,
  282|                 "deviation": self._deviation,
  283|                 "magic":     self._magic,
  284|                 "comment":   "close:tradelatest",
  285|                 "type_time": _mt5.ORDER_TIME_GTC,
  286|                 "type_filling": _mt5.ORDER_FILLING_IOC,
  287|             }
  288|             result = _mt5.order_send(request)
  289|             if result is None or result.retcode != _mt5.TRADE_RETCODE_DONE:
  290|                 logger.warning(
  291|                     "MT5Bridge: close failed — retcode=%s",
  292|                     getattr(result, "retcode", "None"),
  293|                 )
  294|                 return False
  295|             logger.info("MT5Bridge: position closed — ticket=%d", ticket)
  296|             return True
  297|         except Exception as exc:
  298|             logger.warning("MT5Bridge: close_position error: %s", exc)
  299|             return False

### live.mt5_bridge:MT5Bridge.get_account_info  (src/live/mt5_bridge.py:301-318)
  301|     def get_account_info(self) -> dict:
  302|         """Return account snapshot. Returns empty dict on error."""
  303|         if self._dry_run or not _MT5_AVAILABLE:
  304|             return {"balance": 0.0, "equity": 0.0, "margin": 0.0, "dry_run": True}
  305|         try:
  306|             info = _mt5.account_info()
  307|             if info is None:
  308|                 return {}
  309|             return {
  310|                 "balance": info.balance,
  311|                 "equity":  info.equity,
  312|                 "margin":  info.margin,
  313|                 "profit":  info.profit,
  314|                 "currency": info.currency,
  315|             }
  316|         except Exception as exc:
  317|             logger.warning("MT5Bridge: get_account_info error: %s", exc)
  318|             return {}
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
TRIVIAL (omitted, <= 4 lines): _now_iso, MT5Bridge.is_connected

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


============================== PACKET A-0236 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0236 (tier A) - root live.order_manager:VenueExecutor.send
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): VenueExecutor.send -> VenueExecutor.close [i] -> PaperVenueExecutor.send [i] -> PaperVenueExecutor.close [i] -> OrderManager.submit [i] -> OrderManager._reject
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### live.order_manager:PaperVenueExecutor.send  (src/live/order_manager.py:45-50)
   45|     def send(self, *, symbol: str, side: str, qty: float, sl: float, tp: float, comment: str) -> Optional[int]:
   46|         logger.info(
   47|             "PaperVenue: FILL %s %s qty=%.6f sl=%.5f tp=%.5f %s",
   48|             side, symbol, qty, sl, tp, comment,
   49|         )
   50|         return -1

### live.order_manager:OrderManager.submit  (src/live/order_manager.py:76-124)
   76|     def submit(self, trade_plan: dict[str, Any], ultron_result: dict[str, Any]) -> FillReport:
   77|         # EPIC-84 trade-time rule: a missing per-trade value REJECTS this trade with
   78|         # the keys named; it never takes a code literal. The engine keeps running.
   79|         missing = missing_keys(ultron_result, _ULTRON_KEYS)
   80|         if missing:
   81|             return self._reject(trade_plan, missing_reason("ultron_result", missing))
   82|         if str(ultron_result["decision"]).lower() != "approve":
   83|             return self._reject(trade_plan, "ultron_not_approved")
   84|         raw_size = ultron_result["final_position_size"]
   85|         # None is a declared value ("no size approved") — it is not a default.
   86|         qty = 0.0 if raw_size is None else float(raw_size)
   87|         if qty <= 0:
   88|             return self._reject(trade_plan, "size_not_approved")
   89|         if "execution_id" not in trade_plan:
   90|             return self._reject(trade_plan, missing_reason("trade_plan", ["execution_id"]))
   91|         sl = float(trade_plan["stop_loss"])
   92|         tp = float(trade_plan["take_profit_1"])
   93|         if sl == 0.0 or tp == 0.0:
   94|             return self._reject(trade_plan, "MISSING_SL_TP")
   95|         direction = int(trade_plan["direction"])
   96|         if direction not in (1, -1):
   97|             return self._reject(trade_plan, "direction_none")
   98|         side = "BUY" if direction == 1 else "SELL"
   99|         symbol = str(trade_plan["symbol"])
  100|         t0 = time.monotonic()
  101|         ticket = self._ex.send(
  102|             symbol=symbol, side=side, qty=qty, sl=sl, tp=tp,
  103|             comment=str(trade_plan["execution_id"]),
  104|         )
  105|         elapsed = time.monotonic() - t0
  106|         if ticket is None:
  107|             return self._reject(trade_plan, "venue_reject")
  108|         if elapsed > self._timeout:
  109|             logger.error("OrderManager: venue timeout %.2fs — fail-closed", elapsed)
  110|             return self._reject(trade_plan, "venue_timeout")
  111|         report = FillReport(
  112|             execution_id=str(trade_plan["execution_id"]),
  113|             symbol=symbol,
  114|             side=side,
  115|             requested_qty=qty,
  116|             filled_qty=qty,
  117|             avg_price=float(trade_plan["entry_price"]),
  118|             ticket=int(ticket),
  119|             status="FILLED",
  120|             reason="ok",
  121|             ts=datetime.now(timezone.utc),
  122|         )
  123|         self._working[report.execution_id] = report
  124|         return report

### live.order_manager:OrderManager._reject  (src/live/order_manager.py:141-156)
  141|     def _reject(self, trade_plan: dict[str, Any], reason: str) -> FillReport:
  142|         """REJECT shape. When the payload itself is missing the identity fields (that is
  143|         the condition being reported), they are echoed as empty — never substituted by a
  144|         placeholder, so the report cannot be mistaken for a known trade."""
  145|         return FillReport(
  146|             execution_id=str(trade_plan["execution_id"]) if "execution_id" in trade_plan else "",
  147|             symbol=str(trade_plan["symbol"]) if "symbol" in trade_plan else "",
  148|             side="",
  149|             requested_qty=0.0,
  150|             filled_qty=0.0,
  151|             avg_price=0.0,
  152|             ticket=0,
  153|             status="REJECTED",
  154|             reason=reason,
  155|             ts=datetime.now(timezone.utc),
  156|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:missing_reason  src/config_layer/strict_config.py:155  `def missing_reason(section_name: str, missing: Iterable[str]) -> str:`  - Reject reason for a trade whose payload lacks required values.
TRIVIAL (omitted, <= 4 lines): VenueExecutor.send, VenueExecutor.close, PaperVenueExecutor.close

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.send[3]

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


============================== PACKET A-0237 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0237 (tier A) - root live.telegram_bridge:TelegramBridge.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TelegramBridge.__init__ -> TelegramBridge.from_env [i] -> TelegramBridge.from_prod_config [i] -> TelegramBridge.send_daily_summary [i] -> _now_iso -> TelegramBridge._send -> TelegramBridge.send_research_alert [i] -> TelegramBridge.is_configured [i]
- Called from: live.telegram_bridge:TelegramBridge.send_kill_switch, live.telegram_bridge:TelegramBridge.send_signal_alert, monitoring.health_checker:_collect_status, scripts.research.live_alert_telegram_bridge:build_bridge, scripts.research.live_alert_telegram_bridge:main

CODE (only these functions are under review; STUBS are context only)
### live.telegram_bridge:TelegramBridge.__init__  (src/live/telegram_bridge.py:86-103)
   86|     def __init__(
   87|         self,
   88|         bot_token: str = "",
   89|         chat_id: str = "",
   90|         enabled: bool = True,
   91|         timeout_s: int = 5,
   92|         dry_run: bool = False,
   93|     ) -> None:
   94|         self._token   = bot_token
   95|         self._chat_id = chat_id
   96|         self._enabled = enabled and bool(bot_token) and bool(chat_id)
   97|         self._timeout = timeout_s
   98|         self._dry_run = dry_run
   99| 
  100|         if not _REQUESTS_AVAILABLE:
  101|             logger.warning(
  102|                 "TelegramBridge: 'requests' not installed — all sends are no-ops."
  103|             )

### live.telegram_bridge:TelegramBridge.from_env  (src/live/telegram_bridge.py:106-126)
  106|     def from_env(cls, *, enabled: bool = True, timeout_s: int = 5, dry_run: bool = False) -> "TelegramBridge":
  107|         """Build from TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID (legacy / research path).
  108| 
  109|         EPIC-84: the environment is read through the shared strict primitive. Both
  110|         variables must be DECLARED in the environment — absence fails closed with
  111|         ``ConfigKeyMissingError(section="env")`` instead of substituting ``""``.
  112|         The supported construction path is ``from_prod_config()``.
  113|         """
  114|         import os
  115|         missing = missing_keys(os.environ, _ENV_KEYS)
  116|         if missing:
  117|             raise ConfigKeyMissingError(
  118|                 missing, section="env", consumer="TelegramBridge.from_env",
  119|             )
  120|         return cls(
  121|             bot_token=str(os.environ[_ENV_KEYS[0]]),
  122|             chat_id=str(os.environ[_ENV_KEYS[1]]),
  123|             enabled=enabled,
  124|             timeout_s=timeout_s,
  125|             dry_run=dry_run,
  126|         )

### live.telegram_bridge:TelegramBridge.from_prod_config  (src/live/telegram_bridge.py:129-148)
  129|     def from_prod_config(cls) -> "TelegramBridge":
  130|         """Build from the DECLARED ``live_integration.telegram`` section.
  131| 
  132|         EPIC-84: all five keys are required and read exactly once; a missing key
  133|         raises ``ConfigKeyMissingError`` naming every key that is absent. The
  134|         ``TELEGRAM_*`` environment fallback that used to shadow an empty JSON
  135|         value is gone — the declared value is the only source.
  136|         """
  137|         section = get_prod_section("live_integration")
  138|         tg = require(section, "telegram", section_name="live_integration",
  139|                      consumer="TelegramBridge")
  140|         cfg = require_all(tg, cls._CFG_KEYS, section_name="live_integration.telegram",
  141|                           consumer="TelegramBridge")
  142|         return cls(
  143|             bot_token=str(cfg["bot_token"]),
  144|             chat_id=str(cfg["chat_id"]),
  145|             enabled=bool(cfg["enabled"]),
  146|             timeout_s=int(cfg["timeout_s"]),
  147|             dry_run=bool(cfg["dry_run"]),
  148|         )

### live.telegram_bridge:TelegramBridge.send_daily_summary  (src/live/telegram_bridge.py:200-218)
  200|     def send_daily_summary(
  201|         self,
  202|         trades: int,
  203|         wins: int,
  204|         daily_pnl_inr: float,
  205|         weekly_pnl_inr: float,
  206|     ) -> bool:
  207|         """Send end-of-day P&L summary."""
  208|         win_rate = (wins / trades * 100) if trades else 0.0
  209|         sign = "+" if daily_pnl_inr >= 0 else ""
  210|         lines = [
  211|             "DAILY SUMMARY",
  212|             f"Trades:      {trades}",
  213|             f"Win rate:    {win_rate:.0f}%",
  214|             f"Day P&L:     INR {sign}{daily_pnl_inr:,.0f}",
  215|             f"Week P&L:    INR {weekly_pnl_inr:,.0f}",
  216|             f"Time:        {_now_iso()}",
  217|         ]
  218|         return self._send("\n".join(lines))

### live.telegram_bridge:TelegramBridge._send  (src/live/telegram_bridge.py:233-261)
  233|     def _send(self, text: str) -> bool:
  234|         """POST message to Telegram. Returns True on success, False on any error."""
  235|         if not self._enabled:
  236|             logger.debug("TelegramBridge: disabled — skipping send.")
  237|             return False
  238| 
  239|         if self._dry_run or not _REQUESTS_AVAILABLE:
  240|             logger.info("TelegramBridge [DRY-RUN]: %s", text.replace("\n", " | "))
  241|             return True
  242| 
  243|         url = self._TELEGRAM_API.format(token=self._token)
  244|         payload = {
  245|             "chat_id": self._chat_id,
  246|             "text": text,
  247|             "parse_mode": "HTML",
  248|         }
  249|         try:
  250|             resp = _requests.post(url, json=payload, timeout=self._timeout)
  251|             if resp.status_code == 200:
  252|                 logger.info("TelegramBridge: message sent successfully.")
  253|                 return True
  254|             logger.warning(
  255|                 "TelegramBridge: API error %d — %s",
  256|                 resp.status_code, resp.text[:200],
  257|             )
  258|             return False
  259|         except Exception as exc:
  260|             logger.warning("TelegramBridge: send failed (network/timeout): %s", exc)
  261|             return False

### live.telegram_bridge:TelegramBridge.send_research_alert  (src/live/telegram_bridge.py:220-226)
  220|     def send_research_alert(self, text: str) -> bool:
  221|         """Send a free-form research / live_alert_v1 message (not a BUY/SELL signal).
  222| 
  223|         Same fail-open transport as other sends. Callers that must not hit the
  224|         network should construct the bridge with dry_run=True (REM-TG-01).
  225|         """
  226|         return self._send(text)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
TRIVIAL (omitted, <= 4 lines): _now_iso, TelegramBridge.is_configured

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

