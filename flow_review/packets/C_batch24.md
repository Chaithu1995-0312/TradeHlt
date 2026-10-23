
============================== PACKET C-0221 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0221 (tier C) - root utils.log_identity:build_log_context
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_log_context
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### utils.log_identity:build_log_context  (src/utils/log_identity.py:34-70)
   34| def build_log_context(
   35|     instrument: str,
   36|     run_id: str,
   37|     trade_id: Optional[str] = None,
   38|     strategy: Optional[str] = None,
   39|     phase: Optional[str] = None,
   40| ) -> dict:
   41|     """
   42|     Build a ``_ctx`` envelope for JSONL records.
   43| 
   44|     Parameters
   45|     ----------
   46|     instrument : str
   47|         Canonical symbol, e.g. ``"BTCUSDT"``.
   48|     run_id : str
   49|         Session identity from ``utils.logging_config.RUN_ID``.
   50|     trade_id : str | None
   51|         Present on trade-scoped records (ENTRY / EXIT). ``None`` for
   52|         signal-level records (REJECT) where the trade was never opened.
   53|     strategy : str | None
   54|         Winning strategy ID from the CRT/Fusion pipeline, or ``None``.
   55|     phase : str | None
   56|         ``"ENTRY"`` | ``"EXIT"`` | ``"REJECT"`` | ``"TRADE"`` | ``None``.
   57| 
   58|     Returns
   59|     -------
   60|     dict
   61|         Six-key envelope with ``schema_version="v1"``.
   62|     """
   63|     return {
   64|         "instrument":     instrument,
   65|         "run_id":         run_id,
   66|         "trade_id":       trade_id,
   67|         "strategy":       strategy,
   68|         "phase":          phase,
   69|         "schema_version": "v1",
   70|     }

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


============================== PACKET C-0222 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0222 (tier C) - root utils.log_index_writer:write_run_index
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_run_index -> write_instrument_index [i] -> _append_index -> write_trade_index [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### utils.log_index_writer:write_run_index  (src/utils/log_index_writer.py:60-77)
   60| def write_run_index(run_id: str, instrument: str, log_dir: str) -> None:
   61|     """
   62|     Record a run start in ``logs/index/run_index.jsonl``.
   63| 
   64|     Called once per ``BacktestRunner.__init__`` after the run directory
   65|     is created.
   66| 
   67|     Schema
   68|     ------
   69|     ``{"run_id", "instrument", "start_ts", "log_dir", "offset"}``
   70|     """
   71|     _append_index(_RUN_INDEX_PATH, {
   72|         "run_id":     run_id,
   73|         "instrument": instrument,
   74|         "start_ts":   time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
   75|         "log_dir":    log_dir,
   76|         "offset":     0,
   77|     })

### utils.log_index_writer:write_instrument_index  (src/utils/log_index_writer.py:80-99)
   80| def write_instrument_index(run_id: str, instrument: str, log_dir: str) -> None:
   81|     """
   82|     Record an instrument–run pairing in ``logs/index/instrument_index.jsonl``.
   83| 
   84|     Called alongside ``write_run_index`` from ``BacktestRunner.__init__``.
   85| 
   86|     Schema
   87|     ------
   88|     ``{"instrument", "run_id", "log_dir", "trade_count", "offset"}``
   89| 
   90|     Note: ``trade_count`` starts at 0; it is not updated per trade to avoid
   91|     hot-loop overhead.  Use ``log_query.get_instrument()`` for the full list.
   92|     """
   93|     _append_index(_INSTRUMENT_INDEX_PATH, {
   94|         "instrument":  instrument,
   95|         "run_id":      run_id,
   96|         "log_dir":     log_dir,
   97|         "trade_count": 0,
   98|         "offset":      0,
   99|     })

### utils.log_index_writer:_append_index  (src/utils/log_index_writer.py:46-53)
   46| def _append_index(path: Path, record: dict) -> None:
   47|     """Append one JSON record to *path*. Silent on any error."""
   48|     try:
   49|         path.parent.mkdir(parents=True, exist_ok=True)
   50|         with path.open("a", encoding="utf-8") as fh:
   51|             fh.write(json.dumps(record) + "\n")
   52|     except Exception:  # noqa: BLE001
   53|         pass

### utils.log_index_writer:write_trade_index  (src/utils/log_index_writer.py:102-134)
  102| def write_trade_index(
  103|     instrument: str,
  104|     run_id: str,
  105|     trade_id: str,
  106|     log_path: str,
  107|     offset: int = 0,
  108| ) -> None:
  109|     """
  110|     Record a completed trade in ``logs/index/trade_index.jsonl``.
  111| 
  112|     Called from ``TradeLogger.log_exit()`` so the index entry is written
  113|     only for trades that have a corresponding EXIT record.
  114| 
  115|     Parameters
  116|     ----------
  117|     instrument : str   — canonical symbol, e.g. ``"BTCUSDT"``
  118|     run_id     : str   — matches ``run_index`` entry
  119|     trade_id   : str   — matches ``_ctx.trade_id`` in the fusion JSONL
  120|     log_path   : str   — path to the fusion JSONL file
  121|     offset     : int   — byte offset of the ENTRY record in *log_path*
  122|                          (0 if not tracked; log_query falls back to full scan)
  123| 
  124|     Schema
  125|     ------
  126|     ``{"instrument", "run_id", "trade_id", "log_path", "offset"}``
  127|     """
  128|     _append_index(_TRADE_INDEX_PATH, {
  129|         "instrument": instrument,
  130|         "run_id":     run_id,
  131|         "trade_id":   trade_id,
  132|         "log_path":   log_path,
  133|         "offset":     offset,
  134|     })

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


============================== PACKET C-0223 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0223 (tier C) - root utils.logging_config:get_log_path
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_log_path -> FlowLogFilter.filter [i] -> ColoredFlowFormatter.format [i] -> init_coin_logging [i] -> get_flow_logger -> FlowLogFilter.__init__ -> ColoredFlowFormatter.__init__ -> close_coin_logging [i]
- Called from: runtime.backtest_v2:BacktestRunner.__init__, runtime.backtest_v2:BacktestRunner.run, utils.logging_config:setup_logging
KNOWN (already recorded - do NOT re-report these):
- F-101: One backtest run mints THREE independently-computed run identifiers, via two distinct compounding mechanisms — not joinable by string equali

CODE (only these functions are under review; STUBS are context only)
### utils.logging_config:get_log_path  (src/utils/logging_config.py:48-59)
   48| def get_log_path(name: str, ext: str = "log", symbol: Optional[str] = None) -> Path:
   49|     """
   50|     Return a run-stamped log path.
   51| 
   52|     With symbol → logs/run_{RUN_ID}/{symbol}/{name}.{ext}  (coin-scoped run dir)
   53|     Without     → logs/{name}_{RUN_ID}.{ext}               (legacy flat path)
   54|     """
   55|     if symbol:
   56|         run_dir = LOG_DIR / f"run_{RUN_ID}" / symbol
   57|         run_dir.mkdir(parents=True, exist_ok=True)
   58|         return run_dir / f"{name}.{ext}"
   59|     return LOG_DIR / f"{name}_{RUN_ID}.{ext}"

### utils.logging_config:init_coin_logging  (src/utils/logging_config.py:220-270)
  220| def init_coin_logging(symbol: str) -> None:
  221|     """Attach per-coin file handlers to all flow loggers and engine loggers.
  222| 
  223|     Creates logs/run_{RUN_ID}/{symbol}/ and writes each flow's log there.
  224|     Safe to call multiple times for the same symbol (idempotent).
  225|     For multi-coin sequential runs, call close_coin_logging(prev_symbol) first.
  226|     """
  227|     if symbol in _coin_file_handlers:
  228|         return
  229| 
  230|     run_dir = LOG_DIR / f"run_{RUN_ID}" / symbol
  231|     run_dir.mkdir(parents=True, exist_ok=True)
  232| 
  233|     pairs: list[tuple[logging.Logger, logging.Handler]] = []
  234|     fmt = logging.Formatter(BASE_FORMAT, DATE_FORMAT)
  235| 
  236|     for flow_name, config in FLOWS.items():
  237|         # get_flow_logger ensures FlowLogFilter is on the logger before the
  238|         # FileHandler is attached — without it %(flow_name)s in BASE_FORMAT
  239|         # raises a KeyError that Python's logging swallows silently, producing
  240|         # 0-byte files even when records DO arrive.
  241|         logger = get_flow_logger(flow_name)
  242|         stem = config["file"].replace(f"_{RUN_ID}.log", "")
  243|         # delay=True: file is only created on first actual write — no 0-byte ghosts
  244|         fh = logging.FileHandler(run_dir / f"{stem}.log", encoding="utf-8", delay=True)
  245|         fh.setFormatter(fmt)
  246|         logger.addHandler(fh)
  247|         pairs.append((logger, fh))
  248| 
  249|     # Engine loggers that manage their own named loggers (JSON-only format)
  250|     for eng_name in ("crt_engine", "llm_engine"):
  251|         eng_logger = logging.getLogger(eng_name)
  252|         if not eng_logger.propagate:
  253|             eh = logging.FileHandler(run_dir / f"{eng_name}.log", encoding="utf-8", delay=True)
  254|             eh.setFormatter(logging.Formatter("%(message)s"))
  255|             eng_logger.addHandler(eh)
  256|             pairs.append((eng_logger, eh))
  257| 
  258|     # Aggregated trade_system.log — a single file capturing records from any
  259|     # module that uses logging.getLogger("trade_system").  Populated only when
  260|     # those modules explicitly log; delay=True prevents a 0-byte ghost file.
  261|     ts_logger = logging.getLogger("trade_system")
  262|     ts_logger.setLevel(logging.DEBUG)
  263|     ts_logger.propagate = False
  264|     if not any(isinstance(h, logging.FileHandler) for h in ts_logger.handlers):
  265|         ts_fh = logging.FileHandler(run_dir / "trade_system.log", encoding="utf-8", delay=True)
  266|         ts_fh.setFormatter(fmt)
  267|         ts_logger.addHandler(ts_fh)
  268|         pairs.append((ts_logger, ts_fh))
  269| 
  270|     _coin_file_handlers[symbol] = pairs

### utils.logging_config:get_flow_logger  (src/utils/logging_config.py:181-212)
  181| def get_flow_logger(flow_name: str) -> logging.Logger:
  182|     """
  183|     Get a logger for a specific system flow (console output only).
  184|     File handlers are attached lazily by init_coin_logging(symbol) when a
  185|     BacktestRunner is started, keeping log files coin-scoped under
  186|     logs/run_{RUN_ID}/{symbol}/.
  187| 
  188|     Args:
  189|         flow_name: One of the predefined flow names from FLOWS dict
  190|     Returns:
  191|         Configured logging.Logger instance
  192|     """
  193|     if flow_name not in FLOWS:
  194|         raise ValueError(f"Unknown flow name: {flow_name}. Valid flows: {list(FLOWS.keys())}")
  195| 
  196|     logger = logging.getLogger(f"flow.{flow_name.lower()}")
  197|     logger.propagate = False
  198| 
  199|     # Prevent duplicate handlers on repeated calls
  200|     if logger.handlers:
  201|         return logger
  202| 
  203|     config = FLOWS[flow_name]
  204|     logger.setLevel(config["level"])
  205|     logger.addFilter(FlowLogFilter(flow_name))
  206| 
  207|     # Console handler only — file handlers added by init_coin_logging()
  208|     console_handler = SafeStreamHandler()
  209|     console_handler.setFormatter(ColoredFlowFormatter(flow_name, BASE_FORMAT, DATE_FORMAT))
  210|     logger.addHandler(console_handler)
  211| 
  212|     return logger

### utils.logging_config:close_coin_logging  (src/utils/logging_config.py:273-281)
  273| def close_coin_logging(symbol: str) -> None:
  274|     """Flush and remove per-coin file handlers (call between coins in multi-coin runs)."""
  275|     for logger, handler in _coin_file_handlers.pop(symbol, []):
  276|         try:
  277|             handler.flush()
  278|             handler.close()
  279|             logger.removeHandler(handler)
  280|         except Exception:
  281|             pass
TRIVIAL (omitted, <= 4 lines): FlowLogFilter.filter, ColoredFlowFormatter.format, FlowLogFilter.__init__, ColoredFlowFormatter.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314], utils.console_safe.SafeStreamHandler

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


============================== PACKET C-0224 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0224 (tier C) - root utils.logging_config:setup_logging
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): setup_logging
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-101: One backtest run mints THREE independently-computed run identifiers, via two distinct compounding mechanisms — not joinable by string equali

CODE (only these functions are under review; STUBS are context only)
### utils.logging_config:setup_logging  (src/utils/logging_config.py:284-292)
  284| def setup_logging() -> None:
  285|     """Initialize console logging for all flows (non-backtest entry points).
  286| 
  287|     Backtest runs should call init_coin_logging(symbol) instead to get
  288|     coin-scoped file output under logs/run_{RUN_ID}/{symbol}/.
  289|     """
  290|     logging.basicConfig(level=logging.WARNING, format=BASE_FORMAT, datefmt=DATE_FORMAT)
  291|     for flow_name in FLOWS:
  292|         get_flow_logger(flow_name)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.logging_config:get_flow_logger  src/utils/logging_config.py:181  `def get_flow_logger(flow_name: str) -> logging.Logger:`  - Get a logger for a specific system flow (console output only).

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


============================== PACKET C-0225 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0225 (tier C) - root utils.parquet_store:_ColumnProbe.observe
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ColumnProbe.observe -> _scalar_kind -> _PartitionedWriter.close [i] -> _diff [i] -> _clip -> _order_violation [i]
- Called from: utils.parquet_store:verify_projection

CODE (only these functions are under review; STUBS are context only)
### utils.parquet_store:_ColumnProbe.observe  (src/utils/parquet_store.py:180-200)
  180|     def observe(self, v: Any) -> None:
  181|         self.rows_present += 1
  182|         if v is None:
  183|             self.explicit_null = True
  184|             return
  185|         if isinstance(v, dict):
  186|             self.saw_dict = True
  187|             self.dict_keysets.add(tuple(sorted(v.keys())))
  188|             order = tuple(v.keys())
  189|             self.dict_key_orders.add(order)
  190|             if self.first_key_order is None:
  191|                 self.first_key_order = order
  192|             if any(isinstance(x, (dict, list)) for x in v.values()):
  193|                 self.dict_scalar_only = False
  194|             return
  195|         if isinstance(v, list):
  196|             self.saw_list = True
  197|             if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
  198|                 self.numeric_list_only = False
  199|             return
  200|         self.scalar_kinds.add(_scalar_kind(v))

### utils.parquet_store:_scalar_kind  (src/utils/parquet_store.py:149-158)
  149| def _scalar_kind(v: Any) -> str:
  150|     if isinstance(v, bool):
  151|         return "bool"
  152|     if isinstance(v, int):
  153|         return "int"
  154|     if isinstance(v, float):
  155|         return "float"
  156|     if isinstance(v, str):
  157|         return "str"
  158|     return "other"

### utils.parquet_store:_diff  (src/utils/parquet_store.py:671-686)
  671| def _diff(want: dict, got: dict, *, limit: int = 6) -> dict:
  672|     """Only the keys that differ. Full records are unreadable at 48 columns."""
  673|     keys = set(want) | set(got)
  674|     out: dict[str, Any] = {}
  675|     for k in sorted(keys):
  676|         a, b = _normalize(want.get(k)), _normalize(got.get(k))
  677|         if a == b and (k in want) == (k in got):
  678|             continue
  679|         out[k] = {
  680|             "source": "<absent>" if k not in want else _clip(a),
  681|             "projection": "<absent>" if k not in got else _clip(b),
  682|         }
  683|         if len(out) >= limit:
  684|             out["..."] = f"{len(keys)} keys compared, showing first {limit} differences"
  685|             break
  686|     return out

### utils.parquet_store:_order_violation  (src/utils/parquet_store.py:653-668)
  653| def _order_violation(want: dict, got: dict, plan: dict) -> "str | None":
  654|     """Name of the first flatten group whose key ORDER was not preserved, if any.
  655| 
  656|     This exists because `_canonical` cannot see ordering, and ordering is not cosmetic
  657|     here: `replay_memory_engine._parse_jsonl` builds its feature vector from
  658|     `features_dict.values()`, so a reordered `features` dict yields a scrambled vector
  659|     with no error anywhere. That defect shipped once and was caught only by real-reader
  660|     parity, not by the round-trip gate — hence this check.
  661|     """
  662|     for key, entry in plan.items():
  663|         if entry.get("policy") != _FLATTEN or not entry.get("key_order_stable"):
  664|             continue
  665|         a, b = want.get(key), got.get(key)
  666|         if isinstance(a, dict) and isinstance(b, dict) and list(a.keys()) != list(b.keys()):
  667|             return key
  668|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- utils.parquet_store:_normalize  src/utils/parquet_store.py:630  `def _normalize(v: Any) -> Any:`
TRIVIAL (omitted, <= 4 lines): _PartitionedWriter.close, _clip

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


============================== PACKET C-0226 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0226 (tier C) - root utils.parquet_store:_PartitionedWriter.write
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _PartitionedWriter.write -> _sanitize -> _encode_chunk -> _encode_scalar -> _json_dump -> _PartitionedWriter._writer_for
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### utils.parquet_store:_PartitionedWriter.write  (src/utils/parquet_store.py:407-417)
  407|     def write(self, records: Sequence[dict], plan: dict) -> None:
  408|         if self._key is None:
  409|             groups: dict[str, list] = {"": list(records)}
  410|         else:
  411|             groups = {}
  412|             for rec in records:
  413|                 groups.setdefault(_sanitize(rec.get(self._key)), []).append(rec)
  414|         for part, rows in groups.items():
  415|             table = pa.table(_encode_chunk(rows, plan), schema=self._schema)
  416|             self._writer_for(part).write_table(table)
  417|             self._counts[part] = self._counts.get(part, 0) + len(rows)

### utils.parquet_store:_encode_chunk  (src/utils/parquet_store.py:339-376)
  339| def _encode_chunk(records: Sequence[dict], plan: dict) -> dict:
  340|     cols: dict[str, list] = {}
  341|     for key, entry in plan.items():
  342|         if entry["policy"] == _FLATTEN:
  343|             for child in entry["children"]:
  344|                 cols[f"{key}.{child}"] = []
  345|         else:
  346|             cols[key] = []
  347|         if entry.get("mask"):
  348|             cols[f"{key}.{_PRESENT_SUFFIX}"] = []
  349|         if entry.get("null_mask"):
  350|             cols[f"{key}.{_NULL_SUFFIX}"] = []
  351| 
  352|     for rec in records:
  353|         for key, entry in plan.items():
  354|             policy = entry["policy"]
  355|             present = key in rec
  356|             value = rec.get(key)
  357|             if entry.get("mask"):
  358|                 cols[f"{key}.{_PRESENT_SUFFIX}"].append(present)
  359|             if entry.get("null_mask"):
  360|                 # None when the key is absent -- `__present__` already owns that state, and
  361|                 # claiming False here would assert "present and non-null" about a missing key.
  362|                 cols[f"{key}.{_NULL_SUFFIX}"].append(value is None if present else None)
  363|             if policy == _FLATTEN:
  364|                 d = value if isinstance(value, dict) else {}
  365|                 for child in entry["children"]:
  366|                     ctype = entry["child_types"].get(child, "string")
  367|                     cols[f"{key}.{child}"].append(
  368|                         _encode_scalar(d.get(child), ctype) if present else None
  369|                     )
  370|             elif policy == _JSON:
  371|                 cols[key].append(_json_dump(value) if present and value is not None else None)
  372|             elif policy == _LIST_F64:
  373|                 cols[key].append([float(x) for x in value] if present and value is not None else None)
  374|             else:
  375|                 cols[key].append(_encode_scalar(value, entry.get("type", "string")) if present else None)
  376|     return cols

### utils.parquet_store:_encode_scalar  (src/utils/parquet_store.py:327-336)
  327| def _encode_scalar(v: Any, type_name: str) -> Any:
  328|     if v is None:
  329|         return None
  330|     if type_name == "string" and not isinstance(v, str):
  331|         return _json_dump(v)
  332|     if type_name == "float64":
  333|         f = float(v)
  334|         # NaN/Inf are not representable in JSON text; keep them out of typed columns.
  335|         return f if math.isfinite(f) else None
  336|     return v

### utils.parquet_store:_PartitionedWriter._writer_for  (src/utils/parquet_store.py:395-405)
  395|     def _writer_for(self, part: str):
  396|         w = self._writers.get(part)
  397|         if w is None:
  398|             if self._key is None:
  399|                 target = self._root
  400|             else:
  401|                 target = self._root / f"{self._key}={part}" / "part-0.parquet"
  402|             target.parent.mkdir(parents=True, exist_ok=True)
  403|             w = pq.ParquetWriter(target, self._schema, compression=self._compression)
  404|             self._writers[part] = w
  405|         return w
TRIVIAL (omitted, <= 4 lines): _sanitize, _json_dump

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

