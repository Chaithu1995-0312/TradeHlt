
============================== PACKET C-0227 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0227 (tier C) - root retrieval.index_store:IndexStore.build
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _rmtree -> _PartitionedWriter.__init__ [i] -> _arrow_schema [i] -> _arrow_type -> _tree_size [i] -> verify_projection [i] -> _canonical -> _normalize
- Called from: scripts.research.emit_bar_structure_snapshots:main, utils.parquet_store:_diff, utils.parquet_store:compact_jsonl

CODE (only these functions are under review; STUBS are context only)
### utils.parquet_store:_rmtree  (src/utils/parquet_store.py:425-431)
  425| def _rmtree(path: Path) -> None:
  426|     import shutil
  427| 
  428|     if path.is_dir():
  429|         shutil.rmtree(path)
  430|     elif path.exists():
  431|         path.unlink()

### utils.parquet_store:_PartitionedWriter.__init__  (src/utils/parquet_store.py:387-393)
  387|     def __init__(self, root: Path, schema, partition_by: "str | None", compression: str) -> None:
  388|         self._root = root
  389|         self._schema = schema
  390|         self._key = partition_by
  391|         self._compression = compression
  392|         self._writers: dict[str, Any] = {}
  393|         self._counts: dict[str, int] = {}

### utils.parquet_store:_arrow_schema  (src/utils/parquet_store.py:298-317)
  298| def _arrow_schema(plan: dict):
  299|     fields = []
  300|     for key, entry in plan.items():
  301|         policy = entry["policy"]
  302|         if policy == _SCALAR:
  303|             fields.append(pa.field(key, _arrow_type(entry.get("type", "string"))))
  304|         elif policy == _JSON:
  305|             fields.append(pa.field(key, pa.string()))
  306|         elif policy == _LIST_F64:
  307|             fields.append(pa.field(key, pa.list_(pa.float64())))
  308|         elif policy == _FLATTEN:
  309|             for child in entry["children"]:
  310|                 fields.append(
  311|                     pa.field(f"{key}.{child}", _arrow_type(entry["child_types"].get(child, "string")))
  312|                 )
  313|         if entry.get("mask"):
  314|             fields.append(pa.field(f"{key}.{_PRESENT_SUFFIX}", pa.bool_()))
  315|         if entry.get("null_mask"):
  316|             fields.append(pa.field(f"{key}.{_NULL_SUFFIX}", pa.bool_()))
  317|     return pa.schema(fields)

### utils.parquet_store:_arrow_type  (src/utils/parquet_store.py:289-295)
  289| def _arrow_type(name: str):
  290|     return {
  291|         "bool": pa.bool_,
  292|         "int64": pa.int64,
  293|         "float64": pa.float64,
  294|         "string": pa.string,
  295|     }.get(name, pa.string)()

### utils.parquet_store:_tree_size  (src/utils/parquet_store.py:434-439)
  434| def _tree_size(path: Path) -> int:
  435|     if path.is_file():
  436|         return path.stat().st_size
  437|     if not path.exists():
  438|         return 0
  439|     return sum(p.stat().st_size for p in path.rglob("*.parquet"))

### utils.parquet_store:verify_projection  (src/utils/parquet_store.py:694-774)
  694| def verify_projection(
  695|     src: "Path | str",
  696|     *,
  697|     skip_predicate: "Callable[[dict], bool] | None" = None,
  698| ) -> dict:
  699|     """Compare the projection record-for-record against the source. The correctness gate.
  700| 
  701|     Returns `{ok, rows, mismatches, first_mismatch}`. `ok=False` means the projection is
  702|     NOT a faithful copy of its source and must not be trusted.
  703|     """
  704|     src = Path(src)
  705|     status = projection_status(src)
  706|     if status != FRESH:
  707|         return {"ok": False, "rows": 0, "mismatches": -1, "reason": status}
  708| 
  709|     manifest = _load_manifest(src)
  710|     plan = manifest["columns"]
  711|     keys = list(plan.keys())
  712|     dataset = ds.dataset(projection_path(src), format="parquet")
  713| 
  714|     def _projected() -> Iterator[dict]:
  715|         for batch in dataset.to_batches():
  716|             for row in batch.to_pylist():
  717|                 yield _decode_row(row, plan, keys)
  718| 
  719|     def _source() -> Iterator[dict]:
  720|         for rec in iter_jsonl(src):
  721|             if not isinstance(rec, dict):
  722|                 continue
  723|             if skip_predicate is not None and skip_predicate(rec):
  724|                 continue
  725|             yield rec
  726| 
  727|     if manifest.get("partition_by") is not None:
  728|         # Partitioning reorders rows, so compare as multisets keyed by canonical form.
  729|         from collections import Counter
  730| 
  731|         want = Counter(_canonical(r) for r in _source())
  732|         got = Counter(_canonical(r) for r in _projected())
  733|         only_source, only_projection = want - got, got - want
  734|         first = None
  735|         if only_source or only_projection:
  736|             # Pair one unmatched record from each side so the diff is readable.
  737|             a = json.loads(next(iter(only_source))) if only_source else {}
  738|             b = json.loads(next(iter(only_projection))) if only_projection else {}
  739|             first = {
  740|                 "unmatched_in_source": sum(only_source.values()),
  741|                 "unmatched_in_projection": sum(only_projection.values()),
  742|                 "diff": _diff(a, b),
  743|             }
  744|         return {
  745|             "ok": not (only_source or only_projection),
  746|             "rows": sum(want.values()),
  747|             "mismatches": sum(only_source.values()) + sum(only_projection.values()),
  748|             "first_mismatch": first,
  749|         }
  750| 
  751|     mismatches = 0
  752|     first: "dict | None" = None
  753|     rows = 0
  754|     for i, (want_rec, got_rec) in enumerate(zip(_source(), _projected())):
  755|         rows += 1
  756|         if _canonical(want_rec) != _canonical(got_rec):
  757|             mismatches += 1
  758|             if first is None:
  759|                 first = {"row": i, "diff": _diff(want_rec, got_rec)}
  760|             continue
  761|         bad = _order_violation(want_rec, got_rec, plan)
  762|         if bad is not None:
  763|             mismatches += 1
  764|             if first is None:
  765|                 first = {
  766|                     "row": i,
  767|                     "reason": f"key order not preserved for flatten group {bad!r}",
  768|                     "source_order": list(want_rec[bad].keys())[:8],
  769|                     "projection_order": list(got_rec[bad].keys())[:8],
  770|                 }
  771|     if rows != manifest["rows"]:
  772|         mismatches += abs(rows - manifest["rows"])
  773|         first = first or {"reason": f"row count {rows} != manifest {manifest['rows']}"}
  774|     return {"ok": mismatches == 0, "rows": rows, "mismatches": mismatches, "first_mismatch": first}

### utils.parquet_store:_canonical  (src/utils/parquet_store.py:643-650)
  643| def _canonical(rec: dict) -> str:
  644|     """Order-insensitive, float-tolerant canonical form for record comparison.
  645| 
  646|     Deliberately order-INSENSITIVE, because a columnar layout cannot reproduce per-record
  647|     key order when records disagree about it. Key ORDER is checked separately by
  648|     `_order_violation`, which is narrower and can therefore be strict.
  649|     """
  650|     return json.dumps(_normalize(rec), sort_keys=True, ensure_ascii=False, default=str)

### utils.parquet_store:_normalize  (src/utils/parquet_store.py:630-640)
  630| def _normalize(v: Any) -> Any:
  631|     if isinstance(v, dict):
  632|         return {k: _normalize(x) for k, x in v.items()}
  633|     if isinstance(v, list):
  634|         return [_normalize(x) for x in v]
  635|     if isinstance(v, bool):
  636|         return v
  637|     if isinstance(v, float):
  638|         # NaN/Inf match the encoder's handling; rounding absorbs float64 text round-tripping.
  639|         return None if not math.isfinite(v) else round(v, 12)
  640|     return v
STUBS (callees outside this flow - signature + first docstring line only)
- utils.parquet_store:projection_status  src/utils/parquet_store.py:121  `def projection_status(src: "Path | str", *, strict: bool = False) -> str:`  - FRESH / STALE / ABSENT / UNAVAILABLE for the projection of *src*.
- utils.parquet_store:_load_manifest  src/utils/parquet_store.py:530  `def _load_manifest(src: Path) -> dict:`
- utils.parquet_store:projection_path  src/utils/parquet_store.py:89  `def projection_path(src: "Path | str") -> Path:`  - Sidecar location for *src*: `foo.jsonl` -> `foo.parquet` (file or dataset dir).
- utils.parquet_store:_decode_row  src/utils/parquet_store.py:553  `def _decode_row(row: dict, plan: dict, keys: Iterable[str]) -> dict:`
- utils.jsonl_writer:iter_jsonl  src/utils/jsonl_writer.py:54  `def iter_jsonl(path: "Path | str") -> Iterator[dict]:`  - Stream well-formed JSON lines (memory-friendly for large ledgers).
- utils.parquet_store:_diff  src/utils/parquet_store.py:671  `def _diff(want: dict, got: dict, *, limit: int = 6) -> dict:`  - Only the keys that differ. Full records are unreadable at 48 columns.
- utils.parquet_store:_order_violation  src/utils/parquet_store.py:653  `def _order_violation(want: dict, got: dict, plan: dict) -> "str | None":`  - Name of the first flatten group whose key ORDER was not preserved, if any.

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


============================== PACKET C-0209 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0209 (tier C) - root utils.config_dumper:_asdict_serializable
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _asdict_serializable -> _make_serializable -> dump_config [i]
- Called from: runtime.backtest_v2:BacktestRunner.run, runtime.live_engine_hook:_load_engine_config

CODE (only these functions are under review; STUBS are context only)
### utils.config_dumper:_make_serializable  (src/utils/config_dumper.py:24-42)
   24| def _make_serializable(obj: Any) -> Any:
   25|     """Recursively convert non-JSON-serializable values to safe equivalents."""
   26|     if isinstance(obj, dict):
   27|         return {k: _make_serializable(v) for k, v in obj.items()}
   28|     if isinstance(obj, (list, tuple)):
   29|         return [_make_serializable(i) for i in obj]
   30|     if isinstance(obj, dt_time):
   31|         return obj.strftime("%H:%M")
   32|     if isinstance(obj, datetime):
   33|         return obj.isoformat()
   34|     if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
   35|         return _make_serializable(dataclasses.asdict(obj))
   36|     # numpy scalars — avoid importing numpy just for the check
   37|     typ = type(obj)
   38|     if typ.__module__ == "numpy":
   39|         if hasattr(obj, "item"):
   40|             return obj.item()
   41|         return str(obj)
   42|     return obj

### utils.config_dumper:dump_config  (src/utils/config_dumper.py:54-117)
   54| def dump_config(
   55|     config_dict: dict,
   56|     instrument: str,
   57|     run_id: str,
   58|     output_dir: str = "logs/config_dumps",
   59| ) -> str:
   60|     """
   61|     Write config_dict to <output_dir>/<instrument>_<run_id>_config.json.
   62| 
   63|     Adds top-level metadata (dumped_at, instrument, run_id, config_version)
   64|     and returns the absolute file path as a string.
   65| 
   66|     Parameters
   67|     ----------
   68|     config_dict : dict
   69|         Assembled config — must be JSON-serializable after _make_serializable().
   70|     instrument : str
   71|         Trading pair / instrument name (e.g. "EURUSD").
   72|     run_id : str
   73|         Unique run identifier (e.g. "20260510_153045").
   74|     output_dir : str
   75|         Directory for dump files.  Created if absent.
   76| 
   77|     Returns
   78|     -------
   79|     str
   80|         Absolute path of the written file.
   81|     """
   82|     out = Path(output_dir)
   83|     out.mkdir(parents=True, exist_ok=True)
   84| 
   85|     filename = f"{instrument}_{run_id}_config.json"
   86|     path = out / filename
   87| 
   88|     # Pull config_version from the dict if it's already there; else try import.
   89|     config_version = config_dict.get("config_version")
   90|     if config_version is None:
   91|         try:
   92|             from config_layer.production_config import PROD_VERSION
   93|             config_version = PROD_VERSION
   94|         except Exception:
   95|             config_version = "UNKNOWN"
   96| 
   97|     metadata = {
   98|         "dumped_at":      datetime.now(timezone.utc).isoformat(),
   99|         "instrument":     instrument,
  100|         "run_id":         run_id,
  101|         "config_version": config_version,
  102|     }
  103| 
  104|     payload = {**metadata, **_make_serializable(config_dict)}
  105|     # Ensure top-level metadata fields are not overwritten by config_dict keys
  106|     # that happen to share the same name.
  107|     payload.update(metadata)
  108| 
  109|     try:
  110|         with open(path, "w", encoding="utf-8") as f:
  111|             json.dump(payload, f, indent=2)
  112|         _log.info("Full config dumped to: %s", path)
  113|     except OSError as exc:
  114|         _log.warning("Config dump failed (%s) — run continues.", exc)
  115|         return str(path)
  116| 
  117|     return str(path)
TRIVIAL (omitted, <= 4 lines): _asdict_serializable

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


============================== PACKET C-0210 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0210 (tier C) - root utils.console_safe:safe_print
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): safe_print -> SafeStreamHandler.emit [i] -> sanitize_for_console
- Called from: data_ingestion.dataset_integrity:_scan, data_ingestion.dataset_integrity:_universe_cli, runtime.analyze_fusion_shadow:main, runtime.backtest_bitnet:run_backtest, runtime.baseline_capture:main

CODE (only these functions are under review; STUBS are context only)
### utils.console_safe:safe_print  (src/utils/console_safe.py:22-33)
   22| def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:
   23|     """
   24|     Print with graceful Unicode fallback for non-UTF console encodings.
   25|     """
   26|     stream = file if file is not None else sys.stdout
   27|     text = sep.join(str(arg) for arg in args) + end
   28|     try:
   29|         stream.write(text)
   30|     except UnicodeEncodeError:
   31|         stream.write(sanitize_for_console(text, encoding=getattr(stream, "encoding", None)))
   32|     if flush:
   33|         stream.flush()

### utils.console_safe:SafeStreamHandler.emit  (src/utils/console_safe.py:41-58)
   41|     def emit(self, record: logging.LogRecord) -> None:
   42|         # NOTE: We cannot rely on catching UnicodeEncodeError from super().emit()
   43|         # because StreamHandler.emit() already swallows all exceptions via
   44|         # handleError().  We own the write path directly so we can intercept at
   45|         # stream.write() before the base-class exception handler hides the error.
   46|         try:
   47|             msg = self.format(record)
   48|             stream = self.stream
   49|             try:
   50|                 stream.write(msg + self.terminator)
   51|             except UnicodeEncodeError:
   52|                 safe_msg = sanitize_for_console(msg, encoding=getattr(stream, "encoding", None))
   53|                 stream.write(safe_msg + self.terminator)
   54|             self.flush()
   55|         except RecursionError:
   56|             raise
   57|         except Exception:
   58|             self.handleError(record)

### utils.console_safe:sanitize_for_console  (src/utils/console_safe.py:11-19)
   11| def sanitize_for_console(text: str, encoding: str | None = None, errors: str = "replace") -> str:
   12|     """
   13|     Return a console-safe representation of text for the target encoding.
   14| 
   15|     Keeps text unchanged for compatible output streams and replaces only
   16|     unsupported characters when needed.
   17|     """
   18|     target_encoding = encoding or getattr(sys.stdout, "encoding", None) or getpreferredencoding(False) or "utf-8"
   19|     return text.encode(target_encoding, errors=errors).decode(target_encoding, errors=errors)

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


============================== PACKET C-0211 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0211 (tier C) - root utils.duckdb_query:_ReadOnlyProxyBase.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ReadOnlyProxyBase.__init__ -> _ReadOnlyProxyBase.__getattr__ [i] -> _wrap -> _refuse_if_write_sql -> _redact_sql_for_keyword_scan -> _ReadOnlyProxyBase.__repr__ [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated

CODE (only these functions are under review; STUBS are context only)
### utils.duckdb_query:_ReadOnlyProxyBase.__getattr__  (src/utils/duckdb_query.py:216-236)
  216|     def __getattr__(self, name: str) -> Any:
  217|         if name in self._denied:
  218|             raise WriteRefusedError(
  219|                 f"refused: {type(self._wrapped).__name__}.{name}() is a write/"
  220|                 "administrative method — this connection is read-only "
  221|                 "(utils.duckdb_query doctrine: additive/read-only, nothing here writes "
  222|                 "JSONL, mutates a source, or deletes anything)."
  223|             )
  224|         attr = getattr(self._wrapped, name)
  225|         if not callable(attr):
  226|             return _wrap(attr)
  227|         is_sql_method = name in self._sql_methods
  228| 
  229|         def _call(*args: Any, **kwargs: Any) -> Any:
  230|             if is_sql_method:
  231|                 sql_text = args[0] if args else kwargs.get("query", kwargs.get("sql"))
  232|                 if isinstance(sql_text, str):
  233|                     _refuse_if_write_sql(sql_text)
  234|             return _wrap(attr(*args, **kwargs))
  235| 
  236|         return _call

### utils.duckdb_query:_wrap  (src/utils/duckdb_query.py:189-200)
  189| def _wrap(value: Any) -> Any:
  190|     """Re-wrap a call's return value BY TYPE, not by method name — this is what lets the
  191|     proxy stay safe across the whole `.filter(...).limit(...).sql(...)` chain vocabulary
  192|     without hand-enumerating it. Anything that isn't a Relation/Connection (a DataFrame, a
  193|     list of rows, a scalar, None, a plain attribute) is already materialized/terminal and
  194|     passes through unwrapped."""
  195|     if _duckdb is not None:
  196|         if isinstance(value, _duckdb.DuckDBPyRelation):
  197|             return _ReadOnlyRelation(value)
  198|         if isinstance(value, _duckdb.DuckDBPyConnection):
  199|             return _ReadOnlyConnection(value)
  200|     return value

### utils.duckdb_query:_refuse_if_write_sql  (src/utils/duckdb_query.py:178-186)
  178| def _refuse_if_write_sql(sql: str) -> None:
  179|     redacted = _redact_sql_for_keyword_scan(sql)
  180|     hit = {w.upper() for w in _WORD_RE.findall(redacted)} & _DENIED_SQL_KEYWORDS
  181|     if hit:
  182|         raise WriteRefusedError(
  183|             f"refused: SQL contains write/administrative keyword(s) {sorted(hit)} — this "
  184|             "connection is read-only (utils.duckdb_query doctrine: additive/read-only, "
  185|             f"nothing here writes JSONL, mutates a source, or deletes anything). SQL: {sql!r}"
  186|         )

### utils.duckdb_query:_redact_sql_for_keyword_scan  (src/utils/duckdb_query.py:166-175)
  166| def _redact_sql_for_keyword_scan(sql: str) -> str:
  167|     """Strip comments and string/identifier literals before keyword-scanning, so a WHERE
  168|     clause literal like `'please copy this'` is never mistaken for the statement COPY, and
  169|     a genuine attempt to smuggle a keyword inside `-- COPY` or a quoted identifier doesn't
  170|     dodge the scan either (both are removed, not preserved as "safe" text)."""
  171|     s = _BLOCK_COMMENT_RE.sub(" ", sql)
  172|     s = _LINE_COMMENT_RE.sub(" ", s)
  173|     s = _STRING_LITERAL_RE.sub(" ", s)
  174|     s = _QUOTED_IDENT_RE.sub(" ", s)
  175|     return s
TRIVIAL (omitted, <= 4 lines): _ReadOnlyProxyBase.__init__, _ReadOnlyProxyBase.__repr__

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


============================== PACKET C-0213 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0213 (tier C) - root utils.engine_telemetry:TelemetrySpan.__enter__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TelemetrySpan.__enter__ -> TelemetrySpan.__exit__ [i] -> EngineTelemetry.__init__ [i] -> TelemetrySpan.__init__ -> EngineTelemetry.record [i] -> EngineTelemetry.emit [i] -> DecisionLineage.__init__ [i] -> DecisionLineage.set_features [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### utils.engine_telemetry:EngineTelemetry.record  (src/utils/engine_telemetry.py:118-126)
  118|     def record(self):  # type: ignore[override]
  119|         """
  120|         Context manager: wrap engine inference and capture latency.
  121|         latency_ms is available via the yielded span after the block exits.
  122|         """
  123|         span = TelemetrySpan()
  124|         self._span = span
  125|         with span:
  126|             yield span

### utils.engine_telemetry:EngineTelemetry.emit  (src/utils/engine_telemetry.py:128-177)
  128|     def emit(
  129|         self,
  130|         result: dict,
  131|         cluster_id: Optional[int] = None,
  132|         input_summary: Optional[dict] = None,
  133|         failure_mode: Optional[str] = None,
  134|         instrument: str = "",
  135|         parent_event_id: str = "",
  136|     ) -> dict:
  137|         """
  138|         Emit a structured ENGINE_TELEMETRY record.
  139| 
  140|         Extracts score and confidence from common result-dict conventions.
  141|         Returns the emitted record dict (useful in tests).
  142|         """
  143|         # Score extraction: try several common keys in priority order
  144|         score = float(
  145|             result.get("score",
  146|             result.get("final_score",
  147|             result.get("capital_quality_score",
  148|             result.get("opportunity_score", 0.0))))
  149|         )
  150|         confidence = float(
  151|             result.get("confidence",
  152|             result.get("allocation_confidence",
  153|             result.get("cluster_confidence", 0.0)))
  154|         )
  155| 
  156|         payload = {
  157|             "engine_name":   self._name,
  158|             "score":         round(score, 4),
  159|             "confidence":    round(confidence, 4),
  160|             "latency_ms":    round(self._span.latency_ms, 2),
  161|             "cluster_id":    cluster_id,
  162|             "failure_mode":  failure_mode or result.get("reason"),
  163|             "input_summary": input_summary or {},
  164|         }
  165| 
  166|         record = _make_envelope(
  167|             event_type="ENGINE_TELEMETRY",
  168|             source=self._name,
  169|             payload=payload,
  170|             instrument=instrument,
  171|             parent_event_id=parent_event_id,
  172|         )
  173| 
  174|         if self._emit:
  175|             _append_jsonl(_ENGINE_TELEMETRY_LOG, record)
  176| 
  177|         return record

### utils.engine_telemetry:DecisionLineage.__init__  (src/utils/engine_telemetry.py:206-220)
  206|     def __init__(
  207|         self,
  208|         decision_id: str,
  209|         instrument: str = "",
  210|         parent_event_id: str = "",
  211|     ) -> None:
  212|         self._id             = decision_id
  213|         self._instrument     = instrument
  214|         self._parent_ev_id   = parent_event_id
  215|         self._ts             = time.strftime("%Y-%m-%dT%H:%M:%SZ")
  216|         self._features: dict = {}
  217|         self._engines:  list = []
  218|         self._decision       = ""
  219|         self._risk_reduction = 0.0
  220|         self._reason         = ""

### utils.engine_telemetry:DecisionLineage.set_features  (src/utils/engine_telemetry.py:222-228)
  222|     def set_features(self, features: dict) -> None:
  223|         """Store a numeric-only snapshot of the feature dict (for lineage audit)."""
  224|         self._features = {
  225|             k: round(float(v), 6)
  226|             for k, v in features.items()
  227|             if isinstance(v, (int, float))
  228|         }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.engine_telemetry:_make_envelope  src/utils/engine_telemetry.py:51  `def _make_envelope(event_type: str, source: str, payload: dict,`  - Wrap payload in canonical event envelope (fail-open on import error).
- utils.engine_telemetry:_append_jsonl  src/utils/engine_telemetry.py:41  `def _append_jsonl(path: Path, record: dict) -> None:`  - Append one JSON record to a JSONL file. Fail-open (debug-log on error).
TRIVIAL (omitted, <= 4 lines): TelemetrySpan.__enter__, TelemetrySpan.__exit__, EngineTelemetry.__init__, TelemetrySpan.__init__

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


============================== PACKET C-0214 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0214 (tier C) - root utils.engine_telemetry:DecisionLineage.add_engine
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): DecisionLineage.add_engine -> DecisionLineage.set_decision [i] -> DecisionLineage.flush [i] -> _make_envelope -> _append_jsonl
- Called from: utils.engine_telemetry:EngineTelemetry.emit

CODE (only these functions are under review; STUBS are context only)
### utils.engine_telemetry:DecisionLineage.add_engine  (src/utils/engine_telemetry.py:230-241)
  230|     def add_engine(self, name: str, result: dict) -> None:
  231|         """Append one engine's output summary to the causal chain."""
  232|         self._engines.append({
  233|             "engine": name,
  234|             "score":  float(
  235|                 result.get("score",
  236|                 result.get("final_score",
  237|                 result.get("capital_quality_score", 0.0)))
  238|             ),
  239|             "passed": bool(result.get("passed", True)),
  240|             "reason": str(result.get("reason", result.get("reject_reason", ""))),
  241|         })

### utils.engine_telemetry:DecisionLineage.set_decision  (src/utils/engine_telemetry.py:243-252)
  243|     def set_decision(
  244|         self,
  245|         decision: str,
  246|         risk_reduction: float = 0.0,
  247|         reason: str = "",
  248|     ) -> None:
  249|         """Record the final decision and any risk reduction applied."""
  250|         self._decision       = decision
  251|         self._risk_reduction = risk_reduction
  252|         self._reason         = reason

### utils.engine_telemetry:DecisionLineage.flush  (src/utils/engine_telemetry.py:254-274)
  254|     def flush(self) -> None:
  255|         """
  256|         Write causal lineage record to logs/decision_lineage.jsonl.
  257|         Fail-open: exceptions are debug-logged and swallowed.
  258|         """
  259|         payload = {
  260|             "decision_id":      self._id,
  261|             "feature_snapshot": self._features,
  262|             "engine_outputs":   self._engines,
  263|             "decision":         self._decision,
  264|             "risk_reduction":   self._risk_reduction,
  265|             "reason":           self._reason,
  266|         }
  267|         record = _make_envelope(
  268|             event_type="DECISION_LINEAGE",
  269|             source="DecisionLineage",
  270|             payload=payload,
  271|             instrument=self._instrument,
  272|             parent_event_id=self._parent_ev_id,
  273|         )
  274|         _append_jsonl(_DECISION_LINEAGE_LOG, record)

### utils.engine_telemetry:_make_envelope  (src/utils/engine_telemetry.py:51-72)
   51| def _make_envelope(event_type: str, source: str, payload: dict,
   52|                    instrument: str = "", parent_event_id: str = "") -> dict:
   53|     """Wrap payload in canonical event envelope (fail-open on import error)."""
   54|     try:
   55|         from events.event_fabric import make_event_envelope  # noqa: PLC0415
   56|         return make_event_envelope(
   57|             event_type=event_type,
   58|             instrument=instrument,
   59|             source=source,
   60|             payload=payload,
   61|             parent_event_id=parent_event_id,
   62|         )
   63|     except Exception:
   64|         # Fallback envelope (no generation counter, no schema hash)
   65|         return {
   66|             "event_type":      event_type,
   67|             "source":          source,
   68|             "instrument":      instrument,
   69|             "timestamp":       time.strftime("%Y-%m-%dT%H:%M:%SZ"),
   70|             "parent_event_id": parent_event_id,
   71|             "payload":         payload,
   72|         }

### utils.engine_telemetry:_append_jsonl  (src/utils/engine_telemetry.py:41-48)
   41| def _append_jsonl(path: Path, record: dict) -> None:
   42|     """Append one JSON record to a JSONL file. Fail-open (debug-log on error)."""
   43|     try:
   44|         path.parent.mkdir(parents=True, exist_ok=True)
   45|         with path.open("a", encoding="utf-8") as fh:
   46|             fh.write(json.dumps(record) + "\n")
   47|     except Exception as exc:
   48|         logger.debug("engine_telemetry: write failed (non-blocking): %s", exc)
STUBS (callees outside this flow - signature + first docstring line only)
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.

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

