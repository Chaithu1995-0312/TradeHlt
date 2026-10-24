EPIC-86 TIER D batch 11 (wave D1): 10 flows, ~1316 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0254 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0254 (tier D) - root scripts.data.fetch_candles_alphavantage:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args -> _load_dotenv
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.fetch_candles_alphavantage:main  (scripts/data/fetch_candles_alphavantage.py:113-184)
  113| def main(argv: list[str] | None = None) -> int:
  114|     args = _parse_args(argv or sys.argv[1:])
  115|     _load_dotenv()  # make .env keys (e.g. fetch_candles_alphavantage_apikey) visible
  116| 
  117|     config_path = Path(args.config)
  118|     if not config_path.exists():
  119|         print(f"ERROR: config not found: {config_path}", file=sys.stderr)
  120|         return 1
  121| 
  122|     with open(config_path, encoding="utf-8") as fh:
  123|         prod_cfg = json.load(fh)
  124| 
  125|     # Build alphavantage_data section from config, then apply CLI overrides
  126|     av_section: dict = dict(prod_cfg.get("alphavantage_data", {}))
  127| 
  128|     # Resolve API key: CLI > .env/env var (preferred) > legacy env var > config.
  129|     api_key = (
  130|         args.api_key
  131|         or os.environ.get(_ENV_KEY)
  132|         or os.environ.get("AV_API_KEY")
  133|         or av_section.get("api_key", "")
  134|     )
  135|     if not api_key:
  136|         print(
  137|             "ERROR: Alpha Vantage API key not provided. "
  138|             f"Set {_ENV_KEY} in the repo-root .env (preferred), use --api-key YOUR_KEY, "
  139|             "or add api_key to the alphavantage_data config section.",
  140|             file=sys.stderr,
  141|         )
  142|         return 1
  143|     av_section["api_key"] = api_key
  144| 
  145|     if args.out:
  146|         av_section["output_dir"] = args.out
  147|     if not av_section.get("output_dir"):
  148|         av_section["output_dir"] = "data/alphavantage"
  149| 
  150|     if args.interval:
  151|         av_section["interval"] = args.interval
  152|     if not av_section.get("interval"):
  153|         av_section["interval"] = "15min"
  154| 
  155|     # Parse --pair AUDUSD -> from_symbol=AUD, to_symbol=USD
  156|     if args.pair:
  157|         pair = args.pair.upper().replace("/", "")
  158|         if len(pair) != 6:
  159|             print(
  160|                 f"ERROR: --pair must be a 6-character forex pair (e.g. AUDUSD), got '{args.pair}'",
  161|                 file=sys.stderr,
  162|             )
  163|             return 1
  164|         av_section["from_symbol"] = pair[:3]
  165|         av_section["to_symbol"]   = pair[3:]
  166| 
  167|     # start/end are always required CLI args
  168|     av_section["start_date"] = args.start
  169|     av_section["end_date"]   = args.end
  170| 
  171|     try:
  172|         cfg = AlphaVantageFetcherConfig.from_section(av_section)
  173|         fetcher = AlphaVantageCandleFetcher(cfg)
  174|     except (KeyError, ValueError, RuntimeError) as exc:
  175|         print(f"ERROR: {exc}", file=sys.stderr)
  176|         return 1
  177| 
  178|     try:
  179|         path = fetcher.fetch()
  180|         print(f"  wrote -> {path}")
  181|         return 0
  182|     except Exception as exc:
  183|         print(f"ERROR: fetch failed — {exc}", file=sys.stderr)
  184|         return 1

### scripts.data.fetch_candles_alphavantage:_parse_args  (scripts/data/fetch_candles_alphavantage.py:82-110)
   82| def _parse_args(argv: list[str]) -> argparse.Namespace:
   83|     parser = argparse.ArgumentParser(
   84|         description="Fetch historical FX OHLCV candles from Alpha Vantage -> Tradelatest CSV",
   85|         formatter_class=argparse.RawDescriptionHelpFormatter,
   86|         epilog=__doc__,
   87|     )
   88|     parser.add_argument(
   89|         "--pair", default=None, metavar="PAIR",
   90|         help="6-char forex pair, e.g. AUDUSD, EURUSD (split at pos 3 into from/to symbols)",
   91|     )
   92|     parser.add_argument(
   93|         "--interval", default=None,
   94|         help="Candle interval: 1min 5min 15min 30min 60min (default: 15min)",
   95|     )
   96|     parser.add_argument("--start", required=True, metavar="YYYY-MM-DD", help="Start date (UTC, inclusive)")
   97|     parser.add_argument("--end",   required=True, metavar="YYYY-MM-DD", help="End date (UTC, exclusive)")
   98|     parser.add_argument(
   99|         "--api-key", default=None, dest="api_key",
  100|         help=("Alpha Vantage API key (optional; overrides config/env). Default source is the "
  101|               "fetch_candles_alphavantage_apikey var in repo-root .env."),
  102|     )
  103|     parser.add_argument("--out", default=None, metavar="DIR", help="Output directory (default: data/alphavantage)")
  104|     parser.add_argument(
  105|         "--config",
  106|         default="configs/production/v1_multi_2026_03.json",
  107|         metavar="PATH",
  108|         help="Path to production config JSON",
  109|     )
  110|     return parser.parse_args(argv)

### scripts.data.fetch_candles_alphavantage:_load_dotenv  (scripts/data/fetch_candles_alphavantage.py:57-79)
   57| def _load_dotenv(start: Path = _HERE) -> None:
   58|     """Walk up from *start* until a .env file is found; inject KEY=VALUE pairs
   59|     into os.environ without overwriting vars already set in the process env.
   60|     The file is never echoed — only individual values are read at use sites."""
   61|     for parent in [start, *start.parents]:
   62|         dotenv = parent / ".env"
   63|         if dotenv.is_file():
   64|             try:
   65|                 for raw in dotenv.read_text(encoding="utf-8").splitlines():
   66|                     line = raw.strip()
   67|                     if not line or line.startswith("#"):
   68|                         continue
   69|                     line = line.removeprefix("export").strip()
   70|                     if "=" not in line:
   71|                         continue
   72|                     key, _, val = line.partition("=")
   73|                     key = key.strip()
   74|                     val = val.split("#")[0].strip().strip("\"'")
   75|                     if key and key not in os.environ:
   76|                         os.environ[key] = val
   77|             except Exception as exc:  # pragma: no cover - best-effort bootstrap
   78|                 logger.debug("Could not load .env at %s: %s", dotenv, exc)
   79|             return
STUBS (callees outside this flow - signature + first docstring line only)
- inout.alphavantage_candle_fetcher:AlphaVantageCandleFetcher.__init__  src/inout/alphavantage_candle_fetcher.py:154  `def __init__(self, cfg: AlphaVantageFetcherConfig) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.fetch[4], ?.from_section[6]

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


============================== PACKET D-0255 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0255 (tier D) - root scripts.data.fetch_candles_hummingbot:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.fetch_candles_hummingbot:main  (scripts/data/fetch_candles_hummingbot.py:73-114)
   73| def main(argv: list[str] | None = None) -> int:
   74|     args = _parse_args(argv or sys.argv[1:])
   75| 
   76|     config_path = Path(args.config)
   77|     if not config_path.exists():
   78|         print(f"ERROR: config not found: {config_path}", file=sys.stderr)
   79|         return 1
   80| 
   81|     with open(config_path, encoding="utf-8") as fh:
   82|         prod_cfg = json.load(fh)
   83| 
   84|     # Build hummingbot_data section from config, then apply CLI overrides
   85|     hb_section: dict = dict(prod_cfg.get("hummingbot_data", {}))
   86|     if args.exchange:  hb_section["exchange"]      = args.exchange
   87|     if args.pair:      hb_section["trading_pair"]  = args.pair
   88|     if args.interval:  hb_section["interval"]       = args.interval
   89|     if args.out:       hb_section["output_dir"]     = args.out
   90| 
   91|     # start/end are always required CLI args
   92|     hb_section["start_date"] = args.start
   93|     hb_section["end_date"]   = args.end
   94| 
   95|     try:
   96|         cfg = HummingbotFetcherConfig.from_section(hb_section)
   97|         fetcher = HummingbotCandleFetcher(cfg)
   98|     except (KeyError, ValueError, RuntimeError) as exc:
   99|         print(f"ERROR: {exc}", file=sys.stderr)
  100|         return 1
  101| 
  102|     if args.all_instruments:
  103|         paths = fetcher.fetch_all_instruments()
  104|         for p in paths:
  105|             print(f"  wrote -> {p}")
  106|         return 0
  107| 
  108|     try:
  109|         path = fetcher.fetch()
  110|         print(f"  wrote -> {path}")
  111|         return 0
  112|     except Exception as exc:
  113|         print(f"ERROR: fetch failed — {exc}", file=sys.stderr)
  114|         return 1

### scripts.data.fetch_candles_hummingbot:_parse_args  (scripts/data/fetch_candles_hummingbot.py:51-70)
   51| def _parse_args(argv: list[str]) -> argparse.Namespace:
   52|     parser = argparse.ArgumentParser(
   53|         description="Fetch historical OHLCV candles via hummingbot -> Tradelatest CSV",
   54|         formatter_class=argparse.RawDescriptionHelpFormatter,
   55|         epilog=__doc__,
   56|     )
   57|     parser.add_argument("--exchange", default=None, help="Exchange connector name (e.g. binance, bybit, okx)")
   58|     parser.add_argument("--pair", default=None, metavar="PAIR", help="Trading pair (e.g. BTCUSDT, ETHUSDT)")
   59|     parser.add_argument("--interval", default=None, help="Candle interval: 1m 3m 5m 15m 30m 1h 4h 1d (default: 15m)")
   60|     parser.add_argument("--start", required=True, metavar="YYYY-MM-DD", help="Start date (UTC, inclusive)")
   61|     parser.add_argument("--end", required=True, metavar="YYYY-MM-DD", help="End date (UTC, exclusive)")
   62|     parser.add_argument("--out", default=None, metavar="DIR", help="Output directory (default: data/hummingbot)")
   63|     parser.add_argument("--all-instruments", action="store_true", help="Fetch all instruments listed in config")
   64|     parser.add_argument(
   65|         "--config",
   66|         default="configs/production/v1_multi_2026_03.json",
   67|         metavar="PATH",
   68|         help="Path to production config JSON",
   69|     )
   70|     return parser.parse_args(argv)
STUBS (callees outside this flow - signature + first docstring line only)
- inout.hummingbot_candle_fetcher:HummingbotCandleFetcher.__init__  src/inout/hummingbot_candle_fetcher.py:227  `def __init__(self, cfg: HummingbotFetcherConfig) -> None:`
- inout.hummingbot_candle_fetcher:HummingbotCandleFetcher.fetch_all_instruments  src/inout/hummingbot_candle_fetcher.py:301  `def fetch_all_instruments(self) -> List[Path]:`  - Fetch candles for every instrument listed in config.instruments.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.fetch[4], ?.from_section[6]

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


============================== PACKET D-0257 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0257 (tier D) - root scripts.data.fetch_crypto_ccxt:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> fetch_instrument -> _ms_to_dt -> _to_excel
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.fetch_crypto_ccxt:main  (scripts/data/fetch_crypto_ccxt.py:152-184)
  152| def main() -> int:
  153|     parser = argparse.ArgumentParser(description="Fetch crypto M15 data via CCXT (Binance)")
  154|     parser.add_argument("--instrument", type=str, help="BTCUSDT, ETHUSDT, SOLUSDT")
  155|     parser.add_argument("--all", action="store_true")
  156|     parser.add_argument("--start", type=str, default=None, help="Start YYYY-MM-DD")
  157|     parser.add_argument("--end", type=str, default=None, help="End YYYY-MM-DD")
  158|     parser.add_argument("--out", type=str, default="data/yfinance")
  159|     args = parser.parse_args()
  160| 
  161|     end   = args.end   or datetime.now(timezone.utc).strftime("%Y-%m-%d")
  162|     start = args.start or (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%d")
  163| 
  164|     out_dir = Path(args.out)
  165|     out_dir.mkdir(parents=True, exist_ok=True)
  166| 
  167|     if args.all:
  168|         instruments = list(_INSTRUMENTS.keys())
  169|     elif args.instrument:
  170|         instruments = [args.instrument.upper()]
  171|     else:
  172|         print("Specify --instrument or --all")
  173|         return 1
  174| 
  175|     success = 0
  176|     for instr in instruments:
  177|         path = fetch_instrument(instr, start, end, out_dir)
  178|         if path:
  179|             success += 1
  180| 
  181|     logger.info("Fetch done: %d/%d. Converting to Excel...", success, len(instruments))
  182|     _to_excel()
  183|     logger.info("All done.")
  184|     return 0 if success == len(instruments) else 1

### scripts.data.fetch_crypto_ccxt:fetch_instrument  (scripts/data/fetch_crypto_ccxt.py:46-134)
   46| def fetch_instrument(instrument: str, start_date: str, end_date: str,
   47|                      out_dir: Path) -> Optional[Path]:
   48|     """Fetch full historical M15 data for one crypto pair via CCXT."""
   49|     instrument = instrument.upper()
   50|     if instrument not in _INSTRUMENTS:
   51|         logger.error("Unknown instrument: %s (supported: %s)", instrument, list(_INSTRUMENTS.keys()))
   52|         return None
   53| 
   54|     import ccxt
   55|     exchange = ccxt.binance({
   56|         "enableRateLimit": True,
   57|         "options": {"defaultType": "spot"},
   58|     })
   59| 
   60|     symbol = _INSTRUMENTS[instrument]
   61|     timeframe = "15m"
   62|     limit = 1000  # max candles per request
   63| 
   64|     # Convert dates to ms timestamps
   65|     start_ts = int(datetime.strptime(start_date, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)
   66|     end_ts   = int(datetime.strptime(end_date,   "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)
   67| 
   68|     logger.info("=== %s (%s → %s) ===", instrument, start_date, end_date)
   69| 
   70|     all_ohlcv: list[list] = []
   71|     since = start_ts
   72|     total_calls = 0
   73| 
   74|     while since < end_ts:
   75|         try:
   76|             ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=since, limit=limit)
   77|             total_calls += 1
   78| 
   79|             if not ohlcv:
   80|                 logger.info("  no more data at %s", _ms_to_dt(since))
   81|                 break
   82| 
   83|             all_ohlcv.extend(ohlcv)
   84| 
   85|             # Move `since` to last candle timestamp + 1ms
   86|             last_ts = ohlcv[-1][0]
   87|             since = last_ts + 1
   88| 
   89|             # Log progress every 10 chunks
   90|             if total_calls % 10 == 0:
   91|                 progress = (last_ts - start_ts) / (end_ts - start_ts) * 100
   92|                 logger.info("  %d calls, %.0f%% complete, latest: %s",
   93|                            total_calls, progress, _ms_to_dt(last_ts))
   94| 
   95|             # Rate limit: 1200 calls per minute on Binance, sleep 50ms
   96|             _time.sleep(0.05)
   97| 
   98|         except Exception as e:
   99|             logger.warning("  error at %s: %s — retrying in 5s", _ms_to_dt(since), e)
  100|             _time.sleep(5)
  101| 
  102|     if not all_ohlcv:
  103|         logger.error("No data fetched for %s", instrument)
  104|         return None
  105| 
  106|     # Deduplicate by timestamp and sort
  107|     seen: set[int] = set()
  108|     unique: list[list] = []
  109|     for row in all_ohlcv:
  110|         ts = row[0]
  111|         if ts not in seen:
  112|             seen.add(ts)
  113|             unique.append(row)
  114|     unique.sort(key=lambda r: r[0])
  115| 
  116|     # Filter to exact range
  117|     unique = [r for r in unique if start_ts <= r[0] < end_ts]
  118| 
  119|     # Build DataFrame
  120|     df = pd.DataFrame(unique, columns=["timestamp_ms", "open", "high", "low", "close", "volume"])
  121|     df["timestamp"] = df["timestamp_ms"].apply(_ms_to_dt)
  122|     df = df[["timestamp", "open", "high", "low", "close", "volume"]]
  123|     for col in ["open", "high", "low", "close"]:
  124|         df[col] = df[col].round(2)
  125|     df["volume"] = df["volume"].round(4)
  126| 
  127|     df = df.sort_values("timestamp").reset_index(drop=True)
  128| 
  129|     out_dir.mkdir(parents=True, exist_ok=True)
  130|     csv_path = out_dir / f"{instrument}_M15.csv"
  131|     df.to_csv(csv_path, index=False)
  132|     logger.info("Wrote %d rows → %s (vol sum: %.2f, API calls: %d)",
  133|                len(df), csv_path, df["volume"].sum(), total_calls)
  134|     return csv_path

### scripts.data.fetch_crypto_ccxt:_to_excel  (scripts/data/fetch_crypto_ccxt.py:137-149)
  137| def _to_excel() -> None:
  138|     """Convert all CSVs in data/yfinance to Excel in data/."""
  139|     src_dir = Path("data/yfinance")
  140|     dst_dir = Path("data")
  141|     dst_dir.mkdir(exist_ok=True)
  142|     for csv_path in sorted(src_dir.glob("*_M15.csv")):
  143|         instr = csv_path.stem.replace("_M15", "")
  144|         # Skip forex/yahoo files (already have Excel)
  145|         if instr in _INSTRUMENTS:
  146|             df = pd.read_csv(csv_path)
  147|             xlsx_path = dst_dir / f"{instr}_M15_2year.xlsx"
  148|             df.to_excel(xlsx_path, index=False, sheet_name="M15")
  149|             logger.info("Excel: %s (%d rows, vol=%.2f)", xlsx_path.name, len(df), df["volume"].sum())
STUBS (callees outside this flow - signature + first docstring line only)
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
TRIVIAL (omitted, <= 4 lines): _ms_to_dt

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


============================== PACKET D-0258 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0258 (tier D) - root scripts.data.fetch_forex_yfinance:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> fetch_instrument -> _download_1yr_full -> _generate_chunks -> _download_chunk -> _flatten_cols -> _to_excel
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.fetch_forex_yfinance:main  (scripts/data/fetch_forex_yfinance.py:194-227)
  194| def main() -> int:
  195|     parser = argparse.ArgumentParser(description="Fetch forex M15 with real volume via yfinance CME futures")
  196|     parser.add_argument("--instrument", type=str, help="AUDUSD, EURCAD, GBPUSD, USDJPY, XAUUSD")
  197|     parser.add_argument("--all", action="store_true")
  198|     parser.add_argument("--start", type=str, default=None, help="Start YYYY-MM-DD")
  199|     parser.add_argument("--end", type=str, default=None, help="End YYYY-MM-DD")
  200|     parser.add_argument("--out", type=str, default="data/yfinance")
  201|     parser.add_argument("--append", action="store_true", help="Merge with existing CSVs instead of overwrite")
  202|     args = parser.parse_args()
  203| 
  204|     end   = args.end   or datetime.now(timezone.utc).strftime("%Y-%m-%d")
  205|     start = args.start or (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%d")
  206| 
  207|     out_dir = Path(args.out)
  208|     out_dir.mkdir(parents=True, exist_ok=True)
  209| 
  210|     if args.all:
  211|         instruments = list(_INSTRUMENT_MAP.keys())
  212|     elif args.instrument:
  213|         instruments = [args.instrument.upper()]
  214|     else:
  215|         print("Specify --instrument or --all")
  216|         return 1
  217| 
  218|     success = 0
  219|     for instr in instruments:
  220|         path = fetch_instrument(instr, start, end, out_dir, append=args.append)
  221|         if path:
  222|             success += 1
  223| 
  224|     logger.info("Fetch done: %d/%d. Converting to Excel...", success, len(instruments))
  225|     _to_excel()
  226|     logger.info("All done.")
  227|     return 0 if success == len(instruments) else 1

### scripts.data.fetch_forex_yfinance:fetch_instrument  (scripts/data/fetch_forex_yfinance.py:108-178)
  108| def fetch_instrument(instrument: str, start_date: str, end_date: str, out_dir: Path,
  109|                      append: bool = False) -> Optional[Path]:
  110|     """Fetch one instrument's M15 data across full date range."""
  111|     instrument = instrument.upper()
  112|     if instrument not in _INSTRUMENT_MAP:
  113|         logger.error("Unknown instrument: %s", instrument)
  114|         return None
  115| 
  116|     info = _INSTRUMENT_MAP[instrument]
  117|     ticker_info = info[0]
  118|     is_inverse = info[1]
  119|     is_derived = info[2]
  120| 
  121|     logger.info("=== %s (%s → %s) ===", instrument, start_date, end_date)
  122| 
  123|     if is_derived and isinstance(ticker_info, tuple):
  124|         t1, t2 = ticker_info
  125|         df_eur = _download_1yr_full(t1, start_date, end_date)
  126|         df_cad = _download_1yr_full(t2, start_date, end_date)
  127|         if df_eur.empty or df_cad.empty:
  128|             logger.error("Failed EURCAD source data")
  129|             return None
  130|         out = pd.DataFrame(index=df_eur.index)
  131|         out["Open"]   = df_eur["Open"]   / df_cad["Open"]
  132|         out["High"]   = df_eur["High"]   / df_cad["Low"]
  133|         out["Low"]    = df_eur["Low"]    / df_cad["High"]
  134|         out["Close"]  = df_eur["Close"]  / df_cad["Close"]
  135|         out["Volume"] = df_eur["Volume"].fillna(0)
  136|     else:
  137|         ticker = str(ticker_info)
  138|         df = _download_1yr_full(ticker, start_date, end_date)
  139|         if df.empty:
  140|             logger.error("No data for %s via %s", instrument, ticker)
  141|             return None
  142|         out = df[["Open", "High", "Low", "Close", "Volume"]].copy()
  143| 
  144|     # Inverse pairs
  145|     if is_inverse and not is_derived:
  146|         logger.info("  inverting %s", instrument)
  147|         for col in ["Open", "Close"]:
  148|             out[col] = 1.0 / out[col]
  149|         out["High"], out["Low"] = 1.0 / out["Low"], 1.0 / out["High"]
  150| 
  151|     # Build output DataFrame
  152|     out.rename(columns={
  153|         "Open": "open", "High": "high", "Low": "low",
  154|         "Close": "close", "Volume": "volume",
  155|     }, inplace=True)
  156|     out["timestamp"] = out.index.strftime("%Y-%m-%d %H:%M:%S")
  157|     out["volume"] = out["volume"].fillna(0).astype(int)
  158|     for col in ["open", "high", "low", "close"]:
  159|         out[col] = out[col].round(5)
  160|     out = out[["timestamp", "open", "high", "low", "close", "volume"]]
  161|     out = out.sort_values("timestamp").reset_index(drop=True)
  162| 
  163|     out_dir.mkdir(parents=True, exist_ok=True)
  164|     csv_path = out_dir / f"{instrument}_M15.csv"
  165| 
  166|     # Append mode: merge with existing CSV
  167|     if append and csv_path.exists():
  168|         existing = pd.read_csv(csv_path)
  169|         combined = pd.concat([existing, out], ignore_index=True)
  170|         combined.drop_duplicates(subset=["timestamp"], keep="last", inplace=True)
  171|         combined.sort_values("timestamp", inplace=True)
  172|         combined.reset_index(drop=True)
  173|         out = combined
  174|         logger.info("  merged with existing: %d total rows", len(out))
  175| 
  176|     out.to_csv(csv_path, index=False)
  177|     logger.info("Wrote %d rows → %s (volume sum: %d)", len(out), csv_path, out["volume"].sum())
  178|     return csv_path

### scripts.data.fetch_forex_yfinance:_download_1yr_full  (scripts/data/fetch_forex_yfinance.py:83-105)
   83| def _download_1yr_full(ticker: str, start: str, end: str) -> pd.DataFrame:
   84|     """
   85|     Download full-year 15m data by iterating in overlapping 55-day chunks.
   86|     Concatenates and deduplicates by index.
   87|     """
   88|     all_dfs: list[pd.DataFrame] = []
   89|     for cs, ce in _generate_chunks(start, end):
   90|         logger.info("  chunk %s → %s (%s)", cs, ce, ticker)
   91|         df = _download_chunk(ticker, cs, ce)
   92|         if not df.empty:
   93|             all_dfs.append(df)
   94|             logger.info("    got %d rows", len(df))
   95|         else:
   96|             logger.info("    empty (outside available range)")
   97|         _time.sleep(1.0)
   98| 
   99|     if not all_dfs:
  100|         return pd.DataFrame()
  101| 
  102|     combined = pd.concat(all_dfs)
  103|     combined = combined[~combined.index.duplicated(keep="first")]
  104|     combined.sort_index(inplace=True)
  105|     return combined

### scripts.data.fetch_forex_yfinance:_generate_chunks  (scripts/data/fetch_forex_yfinance.py:72-80)
   72| def _generate_chunks(start: str, end: str, chunk_days: int = 55):
   73|     """Generate overlapping chunk (start, end) date strings."""
   74|     s = datetime.strptime(start, "%Y-%m-%d")
   75|     e = datetime.strptime(end, "%Y-%m-%d")
   76|     cur = s
   77|     while cur < e:
   78|         chunk_end = min(cur + timedelta(days=chunk_days), e)
   79|         yield cur.strftime("%Y-%m-%d"), chunk_end.strftime("%Y-%m-%d")
   80|         cur = chunk_end

### scripts.data.fetch_forex_yfinance:_download_chunk  (scripts/data/fetch_forex_yfinance.py:52-69)
   52| def _download_chunk(ticker: str, chunk_start: str, chunk_end: str) -> pd.DataFrame:
   53|     """Download one chunk of 15m data. Returns empty on failure."""
   54|     for attempt in range(2):
   55|         try:
   56|             df = yf.download(
   57|                 ticker,
   58|                 start=chunk_start,
   59|                 end=chunk_end,
   60|                 interval="15m",
   61|                 progress=False,
   62|                 auto_adjust=False,
   63|             )
   64|             if df is not None and not df.empty:
   65|                 return _flatten_cols(df)
   66|         except Exception as e:
   67|             logger.warning("  chunk %s→%s attempt %d: %s", chunk_start, chunk_end, attempt + 1, e)
   68|         _time.sleep(2)
   69|     return pd.DataFrame()

### scripts.data.fetch_forex_yfinance:_to_excel  (scripts/data/fetch_forex_yfinance.py:181-191)
  181| def _to_excel() -> None:
  182|     """Convert all CSVs in data/yfinance to Excel in data/."""
  183|     src_dir = Path("data/yfinance")
  184|     dst_dir = Path("data")
  185|     dst_dir.mkdir(exist_ok=True)
  186|     for csv_path in sorted(src_dir.glob("*_M15.csv")):
  187|         instr = csv_path.stem.replace("_M15", "")
  188|         df = pd.read_csv(csv_path)
  189|         xlsx_path = dst_dir / f"{instr}_M15_1year.xlsx"
  190|         df.to_excel(xlsx_path, index=False, sheet_name="M15")
  191|         logger.info("Excel: %s (%d rows, vol=%d)", xlsx_path.name, len(df), df["volume"].sum())
STUBS (callees outside this flow - signature + first docstring line only)
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
TRIVIAL (omitted, <= 4 lines): _flatten_cols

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


============================== PACKET D-0260 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0260 (tier D) - root scripts.data.generate_vectors:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> random_record
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.generate_vectors:main  (scripts/data/generate_vectors.py:18-25)
   18| def main(n=200):
   19|     random.seed(42)
   20|     data = [random_record() for _ in range(n)]
   21|     out = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "test_vectors.json"
   22|     out.parent.mkdir(parents=True, exist_ok=True)
   23|     with open(out, "w") as f:
   24|         json.dump(data, f, indent=2)
   25|     print(f"Written {len(data)} vectors -> {out}")

### scripts.data.generate_vectors:random_record  (scripts/data/generate_vectors.py:8-16)
    8| def random_record():
    9|     r = {}
   10|     for f in CANONICAL_FEATURE_ORDER:
   11|         # 10 % chance of zero to exercise clean() paths
   12|         if random.random() < 0.1:
   13|             r[f] = 0.0
   14|         else:
   15|             r[f] = random.uniform(-5.0, 5.0)
   16|     return r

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


============================== PACKET D-0261 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0261 (tier D) - root scripts.data.mt5_history_probe:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_symbol -> symbol_facts -> probe_series -> gap_profile -> _is_weekend_gap -> _print_table
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.mt5_history_probe:main  (scripts/data/mt5_history_probe.py:183-249)
  183| def main(argv: list[str] | None = None) -> int:
  184|     ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
  185|     ap.add_argument("--symbols", nargs="+", default=list(CANDIDATES))
  186|     ap.add_argument("--tf", nargs="+", default=["H1", "H4", "D1"], choices=sorted(TF_SECONDS))
  187|     ap.add_argument("--start", default="1990-01-01", help="earliest date to request (YYYY-MM-DD)")
  188|     ap.add_argument("--out", default="results/mt5_probe/mt5_history_probe.json")
  189|     args = ap.parse_args(argv)
  190| 
  191|     try:
  192|         import MetaTrader5 as mt5  # noqa: N813
  193|     except ImportError:
  194|         safe_print("MetaTrader5 package not installed. Run on the Windows machine: pip install MetaTrader5")
  195|         return 2
  196|     if not mt5.initialize():
  197|         safe_print(f"MT5 initialize() failed: {mt5.last_error()}. Is the terminal running and logged in?")
  198|         return 2
  199| 
  200|     try:
  201|         term = mt5.terminal_info()
  202|         acct = mt5.account_info()
  203|         maxbars = int(getattr(term, "maxbars", 0) or 0)
  204|         now = dt.datetime.now(tz=dt.timezone.utc).replace(microsecond=0)
  205|         start = dt.datetime.strptime(args.start, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
  206|         broker_names = {s.name for s in (mt5.symbols_get() or [])}
  207| 
  208|         rows: list[dict] = []
  209|         facts: dict[str, dict] = {}
  210|         for logical in args.symbols:
  211|             broker, alternatives = resolve_symbol(logical, broker_names)
  212|             if broker is None:
  213|                 rows.append({"logical": logical, "broker": None, "tf": "-", "bars": 0,
  214|                              "error": "symbol not offered by this broker"})
  215|                 continue
  216|             mt5.symbol_select(broker, True)
  217|             facts[logical] = {"broker": broker, "other_matches": alternatives,
  218|                               **symbol_facts(mt5, broker, now)}
  219|             for tf in args.tf:
  220|                 rows.append({"logical": logical, "broker": broker,
  221|                              **probe_series(mt5, broker, tf, start, now, maxbars)})
  222| 
  223|         report = {
  224|             "probe": "mt5_history_probe/1",
  225|             "probed_at_utc": now.isoformat(),
  226|             "terminal": {"company": getattr(term, "company", None), "name": getattr(term, "name", None),
  227|                          "maxbars": maxbars, "build": getattr(term, "build", None)},
  228|             "account_server": getattr(acct, "server", None),
  229|             "timestamp_basis": "broker_server_time (F-066); not UTC",
  230|             "requested_start": args.start,
  231|             "symbols": facts,
  232|             "series": rows,
  233|         }
  234|     finally:
  235|         mt5.shutdown()
  236| 
  237|     _print_table(rows)
  238|     safe_print(f"\nterminal maxbars = {maxbars}  (cap=YES means the count was truncated by this setting;"
  239|                " raise Tools > Options > Charts > Max bars in chart and re-run)")
  240|     for logical, f in facts.items():
  241|         safe_print(f"{logical:<8} broker={f['broker']} spread_now={f['spread_points_now']}pt "
  242|                    f"digits={f['digits']} ticks_3d={f['ticks_last_3d']} "
  243|                    f"server-utc={f['server_minus_utc_h']}h")
  244| 
  245|     out = Path(args.out)
  246|     out.parent.mkdir(parents=True, exist_ok=True)
  247|     out.write_text(json.dumps(report, indent=2), encoding="utf-8")
  248|     safe_print(f"\nreport -> {out}")
  249|     return 0

### scripts.data.mt5_history_probe:resolve_symbol  (scripts/data/mt5_history_probe.py:58-74)
   58| def resolve_symbol(logical: str, broker_names: set[str]) -> tuple[str | None, list[str]]:
   59|     """First exact candidate present; else, for the first candidate (in order) that prefixes
   60|     any broker name, the shortest such name. Returns (chosen, every prefix match seen)."""
   61|     cands = CANDIDATES.get(logical, [logical])
   62|     upper = {n.upper(): n for n in broker_names}
   63|     for cand in cands:
   64|         if cand.upper() in upper:
   65|             return upper[cand.upper()], []
   66|     all_matches: list[str] = []
   67|     chosen = None
   68|     for cand in cands:
   69|         hits = sorted((n for n in broker_names if n.upper().startswith(cand.upper())),
   70|                       key=lambda n: (len(n), n))
   71|         all_matches += [h for h in hits if h not in all_matches]
   72|         if hits and chosen is None:
   73|             chosen = hits[0]
   74|     return chosen, all_matches

### scripts.data.mt5_history_probe:symbol_facts  (scripts/data/mt5_history_probe.py:144-160)
  144| def symbol_facts(mt5, symbol: str, now: dt.datetime) -> dict:
  145|     info = mt5.symbol_info(symbol)
  146|     tick = mt5.symbol_info_tick(symbol)
  147|     ticks = mt5.copy_ticks_range(symbol, now - dt.timedelta(days=3), now, mt5.COPY_TICKS_ALL)
  148|     facts = {
  149|         "digits": getattr(info, "digits", None),
  150|         "point": getattr(info, "point", None),
  151|         "spread_points_now": getattr(info, "spread", None),
  152|         "spread_float": getattr(info, "spread_float", None),
  153|         "contract_size": getattr(info, "trade_contract_size", None),
  154|         "currency_profit": getattr(info, "currency_profit", None),
  155|         "ticks_last_3d": 0 if ticks is None else len(ticks),
  156|         "server_minus_utc_h": None,
  157|     }
  158|     if tick is not None and getattr(tick, "time", 0):
  159|         facts["server_minus_utc_h"] = round((tick.time - now.timestamp()) / 3600 * 2) / 2
  160|     return facts

### scripts.data.mt5_history_probe:probe_series  (scripts/data/mt5_history_probe.py:118-141)
  118| def probe_series(mt5, symbol: str, tf: str, start: dt.datetime, now: dt.datetime, maxbars: int) -> dict:
  119|     tf_const = getattr(mt5, f"TIMEFRAME_{tf}")
  120|     rates = mt5.copy_rates_range(symbol, tf_const, start, now)
  121|     source = "copy_rates_range"
  122|     if rates is None or len(rates) == 0:
  123|         err = mt5.last_error()
  124|         rates = mt5.copy_rates_from_pos(symbol, tf_const, 0, maxbars)
  125|         source = "copy_rates_from_pos"
  126|         if rates is None or len(rates) == 0:
  127|             return {"tf": tf, "bars": 0, "error": str(err), "source": source}
  128|     times = [int(t) for t in rates["time"]]
  129|     first = dt.datetime.fromtimestamp(times[0], tz=dt.timezone.utc)
  130|     last = dt.datetime.fromtimestamp(times[-1], tz=dt.timezone.utc)
  131|     return {
  132|         "tf": tf,
  133|         "bars": len(times),
  134|         "source": source,
  135|         "earliest_server": first.strftime("%Y-%m-%d %H:%M"),
  136|         "latest_server": last.strftime("%Y-%m-%d %H:%M"),
  137|         "years": round((times[-1] - times[0]) / (365.25 * 86400), 2),
  138|         "hit_maxbars_cap": len(times) >= maxbars,
  139|         "duplicate_times": len(times) - len(set(times)),
  140|         "gaps": gap_profile(times, TF_SECONDS[tf]),
  141|     }

### scripts.data.mt5_history_probe:gap_profile  (scripts/data/mt5_history_probe.py:87-115)
   87| def gap_profile(times: list[int], step: int) -> dict:
   88|     """Histogram of missing-bar runs; weekend runs counted separately. Top-5 largest others."""
   89|     buckets = {name: 0 for name, _, _ in GAP_BUCKETS}
   90|     weekend = 0
   91|     largest: list[tuple[int, int, int]] = []
   92|     for a, b in zip(times, times[1:]):
   93|         missing = (b - a) // step - 1
   94|         if missing < 1:
   95|             continue
   96|         if _is_weekend_gap(a, b, step):
   97|             weekend += 1
   98|             continue
   99|         for name, lo, hi in GAP_BUCKETS:
  100|             if missing >= lo and (hi is None or missing <= hi):
  101|                 buckets[name] += 1
  102|                 break
  103|         largest.append((missing, a, b))
  104|     largest.sort(reverse=True)
  105| 
  106|     def _ts(x: int) -> str:
  107|         return dt.datetime.fromtimestamp(x, tz=dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
  108| 
  109|     return {
  110|         "weekend_gaps": weekend,
  111|         "non_weekend_gaps_by_missing_bars": buckets,
  112|         "largest_non_weekend": [
  113|             {"missing_bars": m, "from_server": _ts(a), "to_server": _ts(b)} for m, a, b in largest[:5]
  114|         ],
  115|     }

### scripts.data.mt5_history_probe:_is_weekend_gap  (scripts/data/mt5_history_probe.py:77-84)
   77| def _is_weekend_gap(t0: int, t1: int, step: int) -> bool:
   78|     """True when every missing bar between t0 and t1 falls on Saturday/Sunday (server time)."""
   79|     t = t0 + step
   80|     while t < t1:
   81|         if dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).weekday() < 5:
   82|             return False
   83|         t += step
   84|     return True

### scripts.data.mt5_history_probe:_print_table  (scripts/data/mt5_history_probe.py:163-180)
  163| def _print_table(rows: list[dict]) -> None:
  164|     head = (f"{'symbol':<8} {'broker':<12} {'tf':<4} {'bars':>8} {'years':>6} "
  165|             f"{'earliest(server)':<17} {'latest(server)':<17} {'cap':<4} "
  166|             f"{'gaps 1':>6} {'2-4':>5} {'5-24':>5} {'>24':>5} {'wknd':>5}")
  167|     safe_print(head)
  168|     safe_print("-" * len(head))
  169|     for r in rows:
  170|         if r.get("bars", 0) == 0:
  171|             safe_print(f"{r['logical']:<8} {str(r.get('broker')):<12} {r.get('tf', '-'):<4} "
  172|                        f"{0:>8}  NOT AVAILABLE  {r.get('error', '')}")
  173|             continue
  174|         g = r["gaps"]["non_weekend_gaps_by_missing_bars"]
  175|         safe_print(
  176|             f"{r['logical']:<8} {r['broker']:<12} {r['tf']:<4} {r['bars']:>8} {r['years']:>6} "
  177|             f"{r['earliest_server']:<17} {r['latest_server']:<17} "
  178|             f"{'YES' if r['hit_maxbars_cap'] else 'no':<4} "
  179|             f"{g['1']:>6} {g['2-4']:>5} {g['5-24']:>5} {g['>24']:>5} {r['gaps']['weekend_gaps']:>5}"
  180|         )
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.mt5_cost_calibration:MT5CostReader.symbol_info  src/research/mt5_cost_calibration.py:222  `def symbol_info(self, symbol: str) -> dict:`  - Contract-spec fields for `symbol` (swap, contract size, point, ...)

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_ts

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


============================== PACKET D-0263 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0263 (tier D) - root scripts.data.prepare_data:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> validate_existing -> parse_standard -> validate -> process -> resample_m15 -> write_csv
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.prepare_data:main  (scripts/data/prepare_data.py:449-519)
  449| def main():
  450|     ap = argparse.ArgumentParser(
  451|         description="CRT Engine - Data Preparation (M1 -> M15)",
  452|         formatter_class=argparse.RawDescriptionHelpFormatter,
  453|         epilog="""
  454| Examples:
  455|   # histdata.com GBPUSD (download ASCII M1 ZIPs, extract CSVs)
  456|   python prepare_data.py \\
  457|     --source histdata \\
  458|     --files DAT_ASCII_GBPUSD_M1_2024.csv DAT_ASCII_GBPUSD_M1_2025.csv \\
  459|     --instrument GBPUSD
  460| 
  461|   # Binance BTCUSDT (download monthly 1m ZIP files, extract CSVs)
  462|   python prepare_data.py \\
  463|     --source binance \\
  464|     --files BTCUSDT-1m-2024-01.csv BTCUSDT-1m-2024-02.csv ... \\
  465|     --instrument BTCUSDT
  466| 
  467|   # XAUUSD from histdata
  468|   python prepare_data.py \\
  469|     --source histdata \\
  470|     --files DAT_ASCII_XAUUSD_M1_2024.csv DAT_ASCII_XAUUSD_M1_2025.csv \\
  471|     --instrument XAUUSD
  472| 
  473|   # Validate what you already have
  474|   python prepare_data.py --validate-only
  475| 
  476|   # Check a file that's already M15
  477|   python prepare_data.py \\
  478|     --source standard \\
  479|     --files EURCAD_M15.csv \\
  480|     --instrument EURCAD \\
  481|     --already-m15
  482|         """
  483|     )
  484|     ap.add_argument("--source",      choices=["histdata","binance","standard"],
  485|                     help="Data source format")
  486|     ap.add_argument("--files",       nargs="+", default=[],
  487|                     help="Input CSV files (multiple allowed, will be merged)")
  488|     ap.add_argument("--instrument",  default="UNKNOWN",
  489|                     help="Instrument name (e.g. GBPUSD, XAUUSD, BTCUSDT)")
  490|     ap.add_argument("--output",      default="data",
  491|                     help="Output directory (default: data/)")
  492|     ap.add_argument("--already-m15", action="store_true",
  493|                     help="Skip resampling (input is already M15)")
  494|     ap.add_argument("--validate-only", action="store_true",
  495|                     help="Only validate existing *_real.csv files in data/")
  496| 
  497|     args = ap.parse_args()
  498| 
  499|     if args.validate_only:
  500|         validate_existing("data")
  501|         return
  502| 
  503|     if not args.source:
  504|         ap.error("--source required unless --validate-only")
  505|     if not args.files:
  506|         ap.error("--files required unless --validate-only")
  507| 
  508|     process(
  509|         source      = args.source,
  510|         files       = args.files,
  511|         instrument  = args.instrument,
  512|         output_dir  = args.output,
  513|         already_m15 = args.already_m15,
  514|     )
  515| 
  516|     print(f"\n{'-'*55}")
  517|     print(f"  Run validation check on all datasets:")
  518|     print(f"  python prepare_data.py --validate-only")
  519|     print(f"{'-'*55}\n")

### scripts.data.prepare_data:validate_existing  (scripts/data/prepare_data.py:376-442)
  376| def validate_existing(data_dir: str = "data") -> None:
  377|     """
  378|     Scan data/ directory and validate all *_real.csv files.
  379|     Reports: bars, date range, duplicates, OHLC violations, gap distribution.
  380|     Run before any backtest to confirm data integrity.
  381|     """
  382|     files = sorted(Path(data_dir).glob("*_M15.csv"))
  383|     if not files:
  384|         print(f"No *_real.csv files found in {data_dir}/")
  385|         return
  386| 
  387|     print(f"\n{'='*65}")
  388|     print(f"  DATASET VALIDATION REPORT")
  389|     print(f"{'='*65}")
  390| 
  391|     all_ok = True
  392|     for f in files:
  393|         rows = parse_standard(str(f))
  394|         stats = validate(rows, f.stem.replace("_M15_real","").replace("_real",""))
  395|         instr = f.stem.replace("_M15_real","").replace("_M15","").replace("_real","")
  396| 
  397|         # Gap analysis
  398|         timestamps = [r[0] for r in rows]
  399|         gap_counts: dict[int, int] = {}
  400|         for i in range(1, len(timestamps)):
  401|             g = int((timestamps[i] - timestamps[i-1]).total_seconds() / 60)
  402|             if g != 15:
  403|                 gap_counts[g] = gap_counts.get(g, 0) + 1
  404| 
  405|         # Classify gaps
  406|         expected_gaps   = {g: n for g, n in gap_counts.items() if g in (30, 45, 60, 75)}  # known session breaks
  407|         unexpected_gaps = {g: n for g, n in gap_counts.items()
  408|                           if g not in (30, 45, 60, 75) and g < 4320}  # < 3 days = unexpected
  409|         weekend_gaps    = {g: n for g, n in gap_counts.items() if g >= 4320}
  410| 
  411|         ok = (stats["status"] == "OK"
  412|               and sum(unexpected_gaps.values()) < 20
  413|               and stats.get("duplicates", 0) == 0)
  414|         all_ok = all_ok and ok
  415|         flag = "[OK]" if ok else "[!] "
  416| 
  417|         print(f"\n{flag} {instr}")
  418|         print(f"    Bars:             {stats['total_bars']:>8,}")
  419|         print(f"    Date range:       {stats['date_from'][:10]} -> {stats['date_to'][:10]}  ({stats['calendar_days']} days)")
  420|         print(f"    OHLC violations:  {stats.get('bad_ohlc', 0):>8}")
  421|         print(f"    Duplicate ts:     {stats.get('duplicates', 0):>8}")
  422| 
  423|         if unexpected_gaps:
  424|             items = ", ".join(f"{g}m×{n}" for g,n in sorted(unexpected_gaps.items()))
  425|             print(f"    Unexpected gaps:  {sum(unexpected_gaps.values()):>8}  [{items}]")
  426|         else:
  427|             print(f"    Unexpected gaps:       0  [OK]")
  428| 
  429|         if expected_gaps:
  430|             items = ", ".join(f"{g}m×{n}" for g,n in sorted(expected_gaps.items()))
  431|             print(f"    Session breaks:   {sum(expected_gaps.values()):>8}  [{items}] (normal)")
  432| 
  433|         if weekend_gaps:
  434|             print(f"    Weekend/holiday:  {sum(weekend_gaps.values()):>8}  (normal)")
  435| 
  436|         if stats["issues"]:
  437|             for issue in stats["issues"]:
  438|                 print(f"    [!]  {issue}")
  439| 
  440|     print(f"\n{'='*65}")
  441|     print(f"  Overall: {'[OK] ALL FILES VALID' if all_ok else '[!]  ISSUES FOUND - review above'}")
  442|     print(f"{'='*65}")

### scripts.data.prepare_data:parse_standard  (scripts/data/prepare_data.py:104-160)
  104| def parse_standard(filepath: str) -> list[tuple]:
  105|     """
  106|     Standard CSV format (same as engine output):
  107|       timestamp,open,high,low,close,volume
  108|       2024-01-01 07:00:00,1.10427,1.10433,...
  109|     Also handles Yahoo Finance format with 'Date' header.
  110|     """
  111|     DATE_FORMATS = [
  112|         "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
  113|         "%Y/%m/%d %H:%M:%S", "%d/%m/%Y %H:%M:%S",
  114|         "%Y-%m-%dT%H:%M:%S",
  115|     ]
  116| 
  117|     rows = []
  118|     with open(filepath, newline="", encoding="utf-8-sig") as f:
  119|         reader = csv.reader(f)
  120|         headers = [h.strip().lower() for h in next(reader, [])]
  121| 
  122|         # Detect column indices
  123|         def _find(aliases):
  124|             for alias in aliases:
  125|                 for i, h in enumerate(headers):
  126|                     if h == alias:
  127|                         return i
  128|             return None
  129| 
  130|         ts_col = _find(["timestamp", "datetime", "date", "time"])
  131|         o_col  = _find(["open", "o"])
  132|         h_col  = _find(["high", "h"])
  133|         l_col  = _find(["low", "l"])
  134|         c_col  = _find(["close", "c", "adj close"])
  135|         v_col  = _find(["volume", "vol"])
  136| 
  137|         if any(x is None for x in [ts_col, o_col, h_col, l_col, c_col]):
  138|             raise ValueError(f"Cannot detect OHLC columns. Headers: {headers}")
  139| 
  140|         for row in reader:
  141|             if not row:
  142|                 continue
  143|             try:
  144|                 raw = row[ts_col].strip()
  145|                 dt  = None
  146|                 for fmt in DATE_FORMATS:
  147|                     try:
  148|                         dt = datetime.strptime(raw, fmt)
  149|                         break
  150|                     except ValueError:
  151|                         continue
  152|                 if dt is None:
  153|                     continue
  154| 
  155|                 o, h, l, c = float(row[o_col]), float(row[h_col]), float(row[l_col]), float(row[c_col])
  156|                 v = float(row[v_col]) if v_col is not None else 0.0
  157|                 rows.append((dt, o, h, l, c, v))
  158|             except (ValueError, IndexError):
  159|                 continue
  160|     return rows

### scripts.data.prepare_data:validate  (scripts/data/prepare_data.py:204-260)
  204| def validate(rows: list[tuple], instrument: str) -> dict:
  205|     if not rows:
  206|         return {"status": "EMPTY", "issues": ["No rows"]}
  207| 
  208|     issues = []
  209| 
  210|     # Check time ordering
  211|     for i in range(1, len(rows)):
  212|         if rows[i][0] <= rows[i-1][0]:
  213|             issues.append(f"Out of order at row {i}: {rows[i-1][0]} -> {rows[i][0]}")
  214|             if len(issues) >= 3:
  215|                 break
  216| 
  217|     # Check for OHLC integrity violations
  218|     bad_ohlc = sum(1 for dt,o,h,l,c,v in rows if h < max(o,c) or l > min(o,c))
  219|     if bad_ohlc > 0:
  220|         issues.append(f"{bad_ohlc} candles with OHLC integrity violations")
  221| 
  222|     # Check for zero-range candles
  223|     zero_range = sum(1 for dt,o,h,l,c,v in rows if h == l)
  224|     if zero_range > 0:
  225|         issues.append(f"{zero_range} zero-range candles")
  226| 
  227|     # Check for gaps > 2h during weekdays
  228|     gaps = []
  229|     for i in range(1, len(rows)):
  230|         gap_min = (rows[i][0] - rows[i-1][0]).total_seconds() / 60
  231|         # Skip Friday→Monday gaps
  232|         if rows[i-1][0].weekday() == 4 and rows[i][0].weekday() == 0:
  233|             continue
  234|         # Skip known session breaks (weekend)
  235|         if rows[i-1][0].weekday() >= 5 or rows[i][0].weekday() >= 5:
  236|             continue
  237|         if gap_min > 120:
  238|             gaps.append((rows[i-1][0], rows[i][0], gap_min))
  239| 
  240|     if gaps:
  241|         issues.append(f"{len(gaps)} intra-week gaps > 2h")
  242| 
  243|     # Date range
  244|     start, end = rows[0][0], rows[-1][0]
  245|     cal_days = (end - start).days
  246| 
  247|     stats = {
  248|         "status":      "OK" if not issues else "WARNING",
  249|         "instrument":  instrument,
  250|         "total_bars":  len(rows),
  251|         "date_from":   start.isoformat(),
  252|         "date_to":     end.isoformat(),
  253|         "calendar_days": cal_days,
  254|         "trading_days_approx": int(cal_days * 5 / 7),
  255|         "weekend_gaps": len([r for i,r in enumerate(rows[1:], 1)
  256|                              if rows[i-1][0].weekday() == 4 and rows[i][0].weekday() == 0]),
  257|         "issues": issues,
  258|     }
  259| 
  260|     return stats

### scripts.data.prepare_data:process  (scripts/data/prepare_data.py:289-369)
  289| def process(
  290|     source:     str,
  291|     files:      list[str],
  292|     instrument: str,
  293|     output_dir: str = "data",
  294|     already_m15: bool = False,
  295| ) -> str:
  296|     """
  297|     Full pipeline: load -> merge -> sort -> resample -> validate -> write.
  298|     Returns output filepath.
  299|     """
  300|     parser = PARSERS.get(source)
  301|     if not parser:
  302|         raise ValueError(f"Unknown source: {source}. Choose: {list(PARSERS.keys())}")
  303| 
  304|     print(f"\n{'-'*55}")
  305|     print(f"  {instrument} [{source.upper()}]")
  306|     print(f"{'-'*55}")
  307| 
  308|     # Load and merge all input files
  309|     all_rows = []
  310|     for filepath in files:
  311|         if not Path(filepath).exists():
  312|             print(f"  [!]  File not found: {filepath} - skipping")
  313|             continue
  314|         print(f"  Loading: {filepath}")
  315|         rows = parser(filepath)
  316|         print(f"    Parsed {len(rows):,} M1 bars")
  317|         all_rows.extend(rows)
  318| 
  319|     if not all_rows:
  320|         print(f"  [FAIL] No data loaded for {instrument}")
  321|         return ""
  322| 
  323|     # Sort chronologically and deduplicate
  324|     all_rows.sort(key=lambda x: x[0])
  325|     seen = set()
  326|     deduped = []
  327|     for row in all_rows:
  328|         if row[0] not in seen:
  329|             seen.add(row[0])
  330|             deduped.append(row)
  331|     if len(deduped) < len(all_rows):
  332|         print(f"  Removed {len(all_rows)-len(deduped):,} duplicate timestamps")
  333| 
  334|     all_rows = [
  335|         (dt.replace(tzinfo=timezone.utc), o, h, l, c, v)
  336|         for (dt, o, h, l, c, v) in all_rows
  337|     ]
  338|     print(f"  Total M1 bars: {len(all_rows):,}")
  339|     print(f"  Date range:    {all_rows[0][0]} -> {all_rows[-1][0]}")
  340| 
  341|     # Resample to M15 (skip if data is already M15)
  342|     if already_m15:
  343|         m15_rows = all_rows
  344|         print(f"  Skipping resample (already M15)")
  345|     else:
  346|         print(f"  Resampling M1 -> M15 ...")
  347|         m15_rows = resample_m15(all_rows)
  348|         print(f"  M15 bars: {len(m15_rows):,}  (expected ~{len(all_rows)//15:,})")
  349| 
  350|     # Validate
  351|     stats = validate(m15_rows, instrument)
  352|     print(f"\n  VALIDATION:")
  353|     print(f"    Status:         {stats['status']}")
  354|     print(f"    Bars:           {stats['total_bars']:,}")
  355|     print(f"    Date range:     {stats['date_from'][:10]} -> {stats['date_to'][:10]}")
  356|     print(f"    Calendar days:  {stats['calendar_days']:,}")
  357|     print(f"    Weekend gaps:   {stats['weekend_gaps']}")
  358|     if stats['issues']:
  359|         for issue in stats['issues']:
  360|             print(f"    [!]  {issue}")
  361|     else:
  362|         print(f"    [OK] No issues found")
  363| 
  364|     # Write
  365|     out_path = str(Path(output_dir) / f"{instrument}_M15_real.csv")
  366|     write_csv(m15_rows, out_path)
  367|     print(f"\n  [OK] Written: {out_path}")
  368| 
  369|     return out_path

### scripts.data.prepare_data:resample_m15  (scripts/data/prepare_data.py:167-197)
  167| def resample_m15(m1_rows: list[tuple]) -> list[tuple]:
  168|     """
  169|     Aggregate M1 OHLCV candles into M15 buckets.
  170|     Bucket anchor: floor(minute / 15) * 15 — e.g. :00, :15, :30, :45
  171|     Only outputs complete buckets (all 15 M1 bars present is ideal,
  172|     but partial buckets at session open/close are included if >= 1 bar).
  173|     """
  174|     buckets: dict = defaultdict(list)
  175| 
  176|     for dt, o, h, l, c, v in m1_rows:
  177|         # Floor to 15-minute boundary
  178|         floored_min = (dt.minute // 15) * 15
  179|         bucket_dt   = dt.replace(minute=floored_min, second=0, microsecond=0)
  180|         buckets[bucket_dt].append((dt, o, h, l, c, v))
  181| 
  182|     result = []
  183|     for bucket_dt in sorted(buckets.keys()):
  184|         bars = sorted(buckets[bucket_dt], key=lambda x: x[0])
  185|         o15 = bars[0][1]                    # first bar open
  186|         h15 = max(b[2] for b in bars)       # max high
  187|         l15 = min(b[3] for b in bars)       # min low
  188|         c15 = bars[-1][4]                   # last bar close
  189|         v15 = sum(b[5] for b in bars)       # sum volume
  190| 
  191|         # Basic integrity check
  192|         if h15 < max(o15, c15) or l15 > min(o15, c15) or h15 == l15:
  193|             continue
  194| 
  195|         result.append((bucket_dt, o15, h15, l15, c15, v15))
  196| 
  197|     return result

### scripts.data.prepare_data:write_csv  (scripts/data/prepare_data.py:267-275)
  267| def write_csv(rows: list[tuple], filepath: str) -> None:
  268|     Path(filepath).parent.mkdir(parents=True, exist_ok=True)
  269|     with open(filepath, "w", newline="") as f:
  270|         w = csv.writer(f)
  271|         w.writerow(["timestamp", "open", "high", "low", "close", "volume"])
  272|         for dt, o, h, l, c, v in rows:
  273|             w.writerow([dt.strftime("%Y-%m-%d %H:%M:%S"),
  274|                         round(o, 5), round(h, 5), round(l, 5), round(c, 5),
  275|                         round(v, 2)])

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_find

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


============================== PACKET D-0614 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0614 (tier D) - root scripts.training.auto_tuner:AutoTuner.resume
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.training] (authority: CLAUDE.md 4 (schema hash is load-bearing), 11 Phase 3; F-004, F-050, F-060, F-076, F-118)
  - Any change to CANONICAL_FEATURES/FEATURE_SCHEMA invalidates the baseline; a trainer must read the active feature schema (currently v8.0, 71 dims after F-118) and record its hash, not assume 38/39/48/54 dims (CLAUDE.md 4; F-076, F-118).
  - Label sources must not be the F-022 detection stream without a forward_walk re-derive (F-041B, F-045, F-060).
  - Model registration goes through model_registry.py (GOV-3 atomic promotion, PROMOTION_MARGIN=2%) after the Phase-5 calibration gate (CLAUDE.md 11 Phase 3); a script that writes models/* directly bypasses that gate.
  - A trained artifact earns no runtime authority from existing (F-004 use_bitnet false on active; F-005 TradeNet unwired).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): fitness -> log_event [i] -> AutoTuner._checkpoint -> AutoTuner._params_str -> AutoTuner._run_cross_validation [i] -> AutoTuner._save_final_report [i]
- Called from: scripts.training.auto_tuner:AutoTuner._run_phase, scripts.training.auto_tuner:AutoTuner.run, scripts.training.auto_tuner:MultiInstrumentTuner.run

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner:fitness  (scripts/training/auto_tuner.py:169-200)
  169| def fitness(metrics: dict) -> float:
  170|     """
  171|     Composite fitness score [0, ~1.5].
  172|     Funnel guard: if exp>20 and ret/exp<0.05 -> broken pipeline -> -999.0
  173|     Trade floor:  if trades < TRADE_COUNT_FLOOR -> -999.0
  174|     """
  175|     n   = metrics.get("approved_trades", 0)
  176|     exp = metrics.get("expansions", 0)
  177|     ret = metrics.get("retests",    0)
  178| 
  179|     # Pipeline health: expansions happening but nothing retesting
  180|     # means retest_depth_max / retest_atr_depth_fraction is too tight.
  181|     if exp > 20:
  182|         ret_ratio = ret / exp
  183|         if ret_ratio < 0.05:
  184|             return -999.0
  185| 
  186|     if n < TRADE_COUNT_FLOOR:
  187|         return -999.0
  188| 
  189|     exp_rr  = metrics.get("expectancy_rr", 0.0)
  190|     wr      = metrics.get("win_rate", 0.0)
  191|     dd      = metrics.get("max_drawdown_pct", 1.0)
  192|     tc_norm = min(n / TRADE_COUNT_TARGET, 1.0)
  193| 
  194|     score = (
  195|         0.50 * exp_rr  +
  196|         0.20 * wr      +
  197|         0.20 * tc_norm +
  198|         0.10 * (1.0 - dd)
  199|     )
  200|     return round(score, 6)

### scripts.training.auto_tuner:AutoTuner._run_cross_validation  (scripts/training/auto_tuner.py:613-655)
  613|     def _run_cross_validation(self) -> None:
  614|         """Validate top-5 configs on all non-primary instruments."""
  615|         print(f"\n  Phase 3: CROSS-INSTRUMENT VALIDATION")
  616|         print(f"  {'─'*60}")
  617| 
  618|         top5 = self.store.top_n(5)
  619|         non_primary = {k: v for k, v in self.csv_paths.items()
  620|                        if k != self.primary_instrument}
  621| 
  622|         for result in top5:
  623|             for instrument, csv_path in non_primary.items():
  624|                 self.iteration += 1
  625|                 t0 = time.perf_counter()
  626| 
  627|                 metrics = run_backtest(
  628|                     params      = result.params,
  629|                     csv_path    = csv_path,
  630|                     instrument  = instrument,
  631|                     base_bt_config = self.base_bt_config,
  632|                     output_dir  = str(self.output_dir / "runs"),
  633|                 )
  634| 
  635|                 score   = fitness(metrics)
  636|                 elapsed = time.perf_counter() - t0
  637| 
  638|                 xval_result = TunerResult(
  639|                     iteration  = self.iteration,
  640|                     params     = result.params,
  641|                     metrics    = metrics,
  642|                     score      = score,
  643|                     elapsed_s  = elapsed,
  644|                     instrument = instrument,
  645|                     phase      = "cross_val",
  646|                 )
  647|                 self.store.add(xval_result)
  648| 
  649|                 n = metrics.get("approved_trades", 0)
  650|                 exp = metrics.get("expectancy_rr", 0.0)
  651|                 print(
  652|                     f"  [XVAL] {instrument:<10} iter={self.iteration:>4}  "
  653|                     f"score={score:>+.4f}  exp={exp:>+.3f}R  n={n:>3}  "
  654|                     f"t={elapsed:.1f}s"
  655|                 )

### scripts.training.auto_tuner:AutoTuner._save_final_report  (scripts/training/auto_tuner.py:663-730)
  663|     def _save_final_report(self) -> None:
  664|         """Write checkpoint + full JSON report + print console summary."""
  665|         self._checkpoint()
  666| 
  667|         top10 = self.store.top_n(10)
  668|         dist  = self.store.score_distribution()
  669|         best  = self.store.best()
  670| 
  671|         report = {
  672|             "summary": {
  673|                 "total_iterations":   self.iteration,
  674|                 "valid_results":      len(self.store.valid()),
  675|                 "primary_instrument": self.primary_instrument,
  676|                 "space_size":         SPACE_SIZE,
  677|             },
  678|             "score_distribution": dist,
  679|             "best_config": best.to_dict() if best else None,
  680|             "top_10":      [r.to_dict() for r in top10],
  681|         }
  682| 
  683|         report_path = self.output_dir / "tuner_report.json"
  684|         with open(report_path, "w") as f:
  685|             json.dump(report, f, indent=2)
  686|         tuner_log.info(f"Report saved → {report_path}")
  687| 
  688|         # Console summary
  689|         print(f"\n{'═'*65}")
  690|         print(f"  TUNER RESULTS — {self.primary_instrument}")
  691|         print(f"{'═'*65}")
  692|         print(f"  Total iterations:  {self.iteration}")
  693|         print(f"  Valid results:     {len(self.store.valid())}")
  694| 
  695|         print(f"\n  SCORE DISTRIBUTION")
  696|         print(f"  {'─'*40}")
  697|         for k, v in dist.items():
  698|             print(f"    {k:<12} {v}")
  699| 
  700|         print(f"\n  TOP 10 CONFIGURATIONS")
  701|         print(f"  {'─'*60}")
  702|         header = f"  {'#':<4} {'score':>7}  {'exp_rr':>7}  {'wr':>6}  {'n':>4}  {'dd':>6}  params"
  703|         print(header)
  704|         print(f"  {'─'*60}")
  705|         for rank, r in enumerate(top10, 1):
  706|             m   = r.metrics
  707|             exp = m.get("expectancy_rr", 0.0)
  708|             wr  = m.get("win_rate", 0.0)
  709|             n   = m.get("approved_trades", 0)
  710|             dd  = m.get("max_drawdown_pct", 0.0)
  711|             print(
  712|                 f"  {rank:<4} {r.score:>+7.4f}  "
  713|                 f"{exp:>+7.4f}  {wr:>6.1%}  {n:>4}  {dd:>6.1%}  "
  714|                 f"{self._params_str(r.params)}"
  715|             )
  716| 
  717|         if best:
  718|             print(f"\n  BEST CONFIG (score={best.score:+.4f})")
  719|             print(f"  {'─'*40}")
  720|             for k, v in best.params.items():
  721|                 default = getattr(ConfigBuilder.from_production(instrument), k, "?")
  722|                 changed = " *" if v != default else ""
  723|                 print(f"    {k:<35} = {v}{changed}")
  724|             print(f"\n  Metrics:")
  725|             for k, v in best.metrics.items():
  726|                 if k != "error":
  727|                     print(f"    {k:<35} = {v}")
  728| 
  729|         print(f"\n  Report → {report_path}")
  730|         print(f"{'═'*65}\n")
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner:run_backtest  scripts/training/auto_tuner.py:230  `def run_backtest(`  - Run one backtest with the given CRTConfig parameters.
TRIVIAL (omitted, <= 4 lines): log_event, AutoTuner._checkpoint, AutoTuner._params_str

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.best[3], ?.from_production[2], ?.save[7], ?.score_distribution[2], ?.top_n[3], ?.valid[3]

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


============================== PACKET D-0616 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0616 (tier D) - root scripts.training.auto_tuner:ResultStore.top_20pct_configs
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.training] (authority: CLAUDE.md 4 (schema hash is load-bearing), 11 Phase 3; F-004, F-050, F-060, F-076, F-118)
  - Any change to CANONICAL_FEATURES/FEATURE_SCHEMA invalidates the baseline; a trainer must read the active feature schema (currently v8.0, 71 dims after F-118) and record its hash, not assume 38/39/48/54 dims (CLAUDE.md 4; F-076, F-118).
  - Label sources must not be the F-022 detection stream without a forward_walk re-derive (F-041B, F-045, F-060).
  - Model registration goes through model_registry.py (GOV-3 atomic promotion, PROMOTION_MARGIN=2%) after the Phase-5 calibration gate (CLAUDE.md 11 Phase 3); a script that writes models/* directly bypasses that gate.
  - A trained artifact earns no runtime authority from existing (F-004 use_bitnet false on active; F-005 TradeNet unwired).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ResultStore.top_20pct_configs -> ResultStore.save [i] -> MultiInstrumentTuner.run [i] -> AutoTuner.__init__ -> ResultStore.__init__ -> params_to_key
- Called from: scripts.training.auto_tuner:ResultStore.is_duplicate, scripts.training.auto_tuner:ResultStore.mark_seen, scripts.training.auto_tuner:main

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner:ResultStore.top_20pct_configs  (scripts/training/auto_tuner.py:374-381)
  374|     def top_20pct_configs(self) -> list[dict]:
  375|         """Return param dicts from top 20% of valid results for Phase-2 seeding."""
  376|         v = self.valid()
  377|         if not v:
  378|             return []
  379|         cutoff = max(1, len(v) // 5)
  380|         top = sorted(v, key=lambda r: r.score, reverse=True)[:cutoff]
  381|         return [r.params for r in top]

### scripts.training.auto_tuner:ResultStore.save  (scripts/training/auto_tuner.py:383-390)
  383|     def save(self, path: str) -> None:
  384|         Path(path).parent.mkdir(parents=True, exist_ok=True)
  385|         with open(path, "w") as f:
  386|             json.dump(
  387|                 [r.to_dict() for r in self._results],
  388|                 f, indent=2
  389|             )
  390|         tuner_log.info(f"Checkpoint saved → {path}")

### scripts.training.auto_tuner:MultiInstrumentTuner.run  (scripts/training/auto_tuner.py:767-811)
  767|     def run(self) -> None:
  768|         all_stores: dict[str, ResultStore] = {}
  769|         all_top_keys: list[set[str]] = []
  770| 
  771|         for instrument, csv_path in self.csv_paths.items():
  772|             print(f"\n{'━'*65}")
  773|             print(f"  TUNING: {instrument}")
  774|             print(f"{'━'*65}")
  775|             out = str(self.output_dir / instrument)
  776|             tuner = AutoTuner(
  777|                 csv_paths      = {instrument: csv_path},
  778|                 output_dir     = out,
  779|                 n_iter_phase1  = self.n_iter,
  780|                 n_iter_phase2  = max(self.n_iter // 2, 20),
  781|                 seed           = self.seed,
  782|             )
  783|             tuner.run()
  784|             all_stores[instrument] = tuner.store
  785| 
  786|             # Collect keys of top-20% for this instrument
  787|             top = tuner.store.top_n(max(1, len(tuner.store.valid()) // 5))
  788|             top_keys = {params_to_key(r.params) for r in top}
  789|             all_top_keys.append(top_keys)
  790| 
  791|         # Consensus: configs that appear in top-20% of ALL instruments
  792|         if len(all_top_keys) > 1:
  793|             consensus_keys = all_top_keys[0]
  794|             for ks in all_top_keys[1:]:
  795|                 consensus_keys = consensus_keys & ks
  796| 
  797|             print(f"\n{'═'*65}")
  798|             print(f"  CONSENSUS CONFIGS (top-20% on ALL {len(self.csv_paths)} instruments)")
  799|             print(f"{'═'*65}")
  800|             if consensus_keys:
  801|                 print(f"  Found {len(consensus_keys)} consensus config(s)\n")
  802|                 # Print them from first instrument's store
  803|                 first_store = next(iter(all_stores.values()))
  804|                 consensus = [r for r in first_store.valid()
  805|                              if params_to_key(r.params) in consensus_keys]
  806|                 for r in sorted(consensus, key=lambda x: x.score, reverse=True)[:5]:
  807|                     print(f"  score={r.score:+.4f}  {AutoTuner._params_str(r.params)}")
  808|             else:
  809|                 print("  No consensus configs found across all instruments.")
  810|                 print("  Recommendation: use per-instrument best configs.")
  811|             print(f"{'═'*65}\n")

### scripts.training.auto_tuner:AutoTuner.__init__  (scripts/training/auto_tuner.py:426-459)
  426|     def __init__(
  427|         self,
  428|         csv_paths:      dict[str, str],   # {instrument: csv_path}
  429|         output_dir:     str = "results/tuner",
  430|         n_iter_phase1:  int = 100,
  431|         n_iter_phase2:  int = 50,
  432|         seed:           int = 42,
  433|         base_bt_config: Optional[BacktestConfig] = None,
  434|         checkpoint_every: int = 20,
  435|     ):
  436|         self.csv_paths      = csv_paths
  437|         self.output_dir     = Path(output_dir)
  438|         self.n_iter_phase1  = n_iter_phase1
  439|         self.n_iter_phase2  = n_iter_phase2
  440|         self.rng            = random.Random(seed)
  441|         self.base_bt_config = base_bt_config
  442|         self.checkpoint_every = checkpoint_every
  443| 
  444|         self.store     = ResultStore()
  445|         self.iteration = 0
  446| 
  447|         # Primary instrument = first in dict (used for Phase 1+2)
  448|         self.primary_instrument = next(iter(csv_paths))
  449|         self.primary_csv        = csv_paths[self.primary_instrument]
  450| 
  451|         self.output_dir.mkdir(parents=True, exist_ok=True)
  452|         self.best_score = -999
  453|         self.no_improve_counter = 0
  454| 
  455|         tuner_log.info(
  456|             f"AutoTuner init | primary={self.primary_instrument} "
  457|             f"space_size={SPACE_SIZE:,} "
  458|             f"phase1={n_iter_phase1} phase2={n_iter_phase2}"
  459|         )
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner:ResultStore.valid  scripts/training/auto_tuner.py:346  `def valid(self) -> list[TunerResult]:`  - Only results with score > -999.
- scripts.training.auto_tuner:AutoTuner._params_str  scripts/training/auto_tuner.py:733  `def _params_str(params: dict) -> str:`
TRIVIAL (omitted, <= 4 lines): ResultStore.__init__, params_to_key

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.top_n[3], ?.valid[3]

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


============================== PACKET D-0620 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0620 (tier D) - root scripts.training.auto_tuner_gemini_gate:ResultStore.is_duplicate
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.training] (authority: CLAUDE.md 4 (schema hash is load-bearing), 11 Phase 3; F-004, F-050, F-060, F-076, F-118)
  - Any change to CANONICAL_FEATURES/FEATURE_SCHEMA invalidates the baseline; a trainer must read the active feature schema (currently v8.0, 71 dims after F-118) and record its hash, not assume 38/39/48/54 dims (CLAUDE.md 4; F-076, F-118).
  - Label sources must not be the F-022 detection stream without a forward_walk re-derive (F-041B, F-045, F-060).
  - Model registration goes through model_registry.py (GOV-3 atomic promotion, PROMOTION_MARGIN=2%) after the Phase-5 calibration gate (CLAUDE.md 11 Phase 3); a script that writes models/* directly bypasses that gate.
  - A trained artifact earns no runtime authority from existing (F-004 use_bitnet false on active; F-005 TradeNet unwired).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ResultStore.is_duplicate -> ResultStore.top_n [i] -> ResultStore.best [i] -> ResultStore.valid -> ResultStore.top_20pct_configs [i] -> ResultStore.save [i] -> ResultStore.load [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner_gemini_gate:ResultStore.top_20pct_configs  (scripts/training/auto_tuner_gemini_gate.py:347-352)
  347|     def top_20pct_configs(self) -> list[dict]:
  348|         v = self.valid()
  349|         if not v: return []
  350|         cutoff = max(1, len(v) // 5)
  351|         top = sorted(v, key=lambda r: r.score, reverse=True)[:cutoff]
  352|         return [r.params for r in top]

### scripts.training.auto_tuner_gemini_gate:ResultStore.save  (scripts/training/auto_tuner_gemini_gate.py:354-361)
  354|     def save(self, path: str) -> None:
  355|         Path(path).parent.mkdir(parents=True, exist_ok=True)
  356|         with open(path, "w") as f:
  357|             json.dump(
  358|                 [r.to_dict() for r in self._results],
  359|                 f, indent=2
  360|             )
  361|         tuner_log.info(f"Checkpoint saved → {path}")

### scripts.training.auto_tuner_gemini_gate:ResultStore.load  (scripts/training/auto_tuner_gemini_gate.py:364-370)
  364|     def load(cls, path: str) -> "ResultStore":
  365|         store = cls()
  366|         with open(path) as f:
  367|             data = json.load(f)
  368|         for d in data:
  369|             store.add(TunerResult(**d))
  370|         return store
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner_gemini_gate:params_to_key  scripts/training/auto_tuner_gemini_gate.py:110  `def params_to_key(params: dict) -> str:`  - Deterministic hashable key for deduplication.
TRIVIAL (omitted, <= 4 lines): ResultStore.is_duplicate, ResultStore.top_n, ResultStore.best, ResultStore.valid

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

