
============================== PACKET B-0015 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0015 (tier B) - root data_ingestion.corpus_store:corpus_sha256
- Intended behaviour (spec):
  [data_ingestion.dataset_integrity] (authority: src/data_ingestion/dataset_integrity.py module docstring; F-039)
  - Whole-dataset SEQUENCE integrity: path consistency ({symbol}_{timeframe}.csv under a canonical root), duplicate timestamps, strictly increasing order, no future timestamps, MODAL inter-bar delta == timeframe (mode, not mean), missing-candle THRESHOLD gate.
  - Small gaps are reported (not raised); large corruption (missing > max_missing_pct, single gap > max_single_gap_candles, gap span > max_gap_span_minutes) raises DatasetIntegrityError.
  - ohlcv_schema owns single-ROW correctness; this module owns whole-SEQUENCE correctness. HARD violations raise DatasetIntegrityError; a fingerprint report is written per file.
  - validate_dataset is a pre-flight gate NOT run by every CandleLoader.stream() consumer (F-039).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _utcnow_naive -> _empty_report [i] -> _parse_symbol_tf [i] -> _require [i] -> _session_calendar -> _parse_known_gaps [i] -> classify_market [i] -> _check_path_consistency [i]
- Called from: data_ingestion.corpus_gate:admit_corpus, data_ingestion.dataset_integrity:_analyze_gaps, data_ingestion.dataset_integrity:validate_dataset, data_ingestion.dataset_integrity:validate_universe, features.market_calendar:calendar_name_for_instrument
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.dataset_integrity:_empty_report  (src/data_ingestion/dataset_integrity.py:278-288)
  278| def _empty_report(filepath: str, instrument: Optional[str]) -> dict:
  279|     return {
  280|         "decision":       "APPROVE",
  281|         "severity":       "INFO",
  282|         "filepath":       str(filepath),
  283|         "instrument":     instrument,
  284|         "validator_version": VALIDATOR_VERSION,
  285|         "evaluated_at":   _utcnow_naive().isoformat() + "Z",
  286|         "hard_failures":  [],
  287|         "warnings":       [],
  288|     }

### data_ingestion.dataset_integrity:_parse_symbol_tf  (src/data_ingestion/dataset_integrity.py:496-505)
  496| def _parse_symbol_tf(path: Path) -> tuple[Optional[str], Optional[str]]:
  497|     """`BTCUSDT_M15.csv` → ("BTCUSDT", "M15"). Last underscore splits symbol/tf.
  498| 
  499|     THE single filename parser — L2 and L3 both call this; no other code path may
  500|     re-derive a symbol/timeframe from a filename (per the L3 single-parser rule)."""
  501|     stem = path.stem
  502|     if "_" in stem:
  503|         symbol, tf = stem.rsplit("_", 1)
  504|         return symbol or None, tf or None
  505|     return stem or None, None

### data_ingestion.dataset_integrity:_require  (src/data_ingestion/dataset_integrity.py:268-274)
  268| def _require(cfg: dict, key: str) -> object:
  269|     if key not in cfg:
  270|         raise KeyError(
  271|             f"Required config key '{key}' missing from dataset_integrity section. "
  272|             f"Add it to the active production config JSON."
  273|         )
  274|     return cfg[key]

### data_ingestion.dataset_integrity:_session_calendar  (src/data_ingestion/dataset_integrity.py:126-139)
  126| def _session_calendar(cfg: dict) -> dict:
  127|     """Required session_calendar block. Missing keys fail closed."""
  128|     if "session_calendar" not in cfg:
  129|         raise ConfigKeyMissingError(
  130|             ["session_calendar"],
  131|             section="dataset_integrity",
  132|             consumer="dataset_integrity",
  133|         )
  134|     return require_all(
  135|         cfg["session_calendar"],
  136|         _SC_KEYS,
  137|         section_name="dataset_integrity.session_calendar",
  138|         consumer="dataset_integrity",
  139|     )

### data_ingestion.dataset_integrity:_parse_known_gaps  (src/data_ingestion/dataset_integrity.py:153-175)
  153| def _parse_known_gaps(entries, symbol: Optional[str]) -> list:
  154|     """Parse `session_calendar.known_gaps` entries applicable to `symbol` into (lo, hi) naive-UTC
  155|     datetime ranges. Each entry: {symbol?(omit=all), from, to, reason?}. Malformed entries are
  156|     skipped (never a hard failure — the gate must not crash on a bad accept-list row)."""
  157|     out: list = []
  158|     sym = (symbol or "").upper()
  159|     for e in entries or []:
  160|         if not isinstance(e, dict):
  161|             continue
  162|         esym = (e.get("symbol") or "").upper()
  163|         if esym and sym and esym != sym:
  164|             continue
  165|         try:
  166|             lo = datetime.fromisoformat(str(e["from"]))
  167|             hi = datetime.fromisoformat(str(e["to"]))
  168|         except (KeyError, ValueError, TypeError):
  169|             continue
  170|         # Compare against naive-UTC candle timestamps.
  171|         lo = lo.replace(tzinfo=None)
  172|         hi = hi.replace(tzinfo=None)
  173|         if hi > lo:
  174|             out.append((lo, hi))
  175|     return out

### data_ingestion.dataset_integrity:classify_market  (src/data_ingestion/dataset_integrity.py:142-150)
  142| def classify_market(symbol: Optional[str], cfg: dict) -> MarketType:
  143|     """Classify by symbol: a stablecoin-quoted pair (…USDT/USDC/BUSD) is 24x7
  144|     crypto; everything else (FX, metals like XAUUSD) follows the weekday session."""
  145|     s = (symbol or "").upper()
  146|     sc = _session_calendar(cfg)
  147|     for suf in sc["crypto_quote_suffixes"]:
  148|         if s.endswith(suf):
  149|             return MarketType.CRYPTO
  150|     return MarketType.WEEKDAY

### data_ingestion.dataset_integrity:_check_path_consistency  (src/data_ingestion/dataset_integrity.py:535-561)
  535| def _check_path_consistency(
  536|     path: Path,
  537|     symbol: Optional[str],
  538|     tf: Optional[str],
  539|     instrument: Optional[str],
  540|     roots: list[str],
  541|     pattern: str,
  542| ) -> list[str]:
  543|     """File must live under a canonical root, match the filename pattern, and (if
  544|     `instrument` is given) carry a matching symbol. Returns hard-failure strings."""
  545|     failures: list[str] = []
  546|     parts = {p.lower() for p in path.parts}
  547|     if not any(r.lower() in parts for r in roots):
  548|         failures.append(
  549|             f"path outside canonical data roots {roots}: {path} "
  550|             f"(prevents data2/ backup/ final_final/ sprawl)"
  551|         )
  552|     if symbol is None or tf is None:
  553|         failures.append(
  554|             f"filename '{path.name}' does not match pattern '{pattern}' "
  555|             f"({{symbol}}_{{timeframe}}.csv)"
  556|         )
  557|     if instrument and symbol and instrument.upper() != symbol.upper():
  558|         failures.append(
  559|             f"symbol in filename '{symbol}' disagrees with instrument '{instrument}'"
  560|         )
  561|     return failures
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
TRIVIAL (omitted, <= 4 lines): _utcnow_naive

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


============================== PACKET B-0016 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0016 (tier B) - root data_ingestion.corpus_store:corpus_sha256
- Intended behaviour (spec):
  [data_ingestion.dataset_integrity] (authority: src/data_ingestion/dataset_integrity.py module docstring; F-039)
  - Whole-dataset SEQUENCE integrity: path consistency ({symbol}_{timeframe}.csv under a canonical root), duplicate timestamps, strictly increasing order, no future timestamps, MODAL inter-bar delta == timeframe (mode, not mean), missing-candle THRESHOLD gate.
  - Small gaps are reported (not raised); large corruption (missing > max_missing_pct, single gap > max_single_gap_candles, gap span > max_gap_span_minutes) raises DatasetIntegrityError.
  - ohlcv_schema owns single-ROW correctness; this module owns whole-SEQUENCE correctness. HARD violations raise DatasetIntegrityError; a fingerprint report is written per file.
  - validate_dataset is a pre-flight gate NOT run by every CandleLoader.stream() consumer (F-039).
  [data_ingestion.clock_contract] (authority: src/data_ingestion/clock_contract.py module docstring; F-066, F-120)
  - A clock is IANA `timezone` + `server_midnight_local`; one uniform rule local = server_wall - ((24h - server_midnight_local) mod 24h); utc = zoneinfo(timezone).localize(local). DST comes only from IANA rules.
  - No seasonal fixed offsets anywhere; the registry schema REJECTS offset-valued fields; observed_utc_offsets is evidence only and never read by the converter.
  - normalize_view() is the only entry that converts source-clock timestamps to canonical UTC and refuses an already-canonical view (DoubleNormalizationError).
  - Nothing is inferred; a dataset with no configured clock identity does not enter the research system.
  [data_ingestion.clock_registry] (authority: src/data_ingestion/clock_registry.py module docstring; F-066)
  - Records, per corpus, WHICH CLOCK the timestamps are on and whether a human REVIEWED the declaration; a provenance gate, not a converter (never relabels timestamps).
  - require_reviewed_clock() raises unless a record exists, its SHA-256 matches the file on disk, and user_reviewed is true. No TTY branch and no environment escape hatch (fail-closed; a re-fetched corpus changes SHA and needs re-review).
  [data_ingestion.ohlcv_schema] (authority: src/data_ingestion/ohlcv_schema.py module docstring)
  - Single source of truth for the historical-data column contract: six mandatory fields, no defaults, no auto-generation, no column substitution, no zero/one-fill.
  - Missing column, or NaN / non-numeric / negative volume / inconsistent high-low values, is a schema violation and must fail fast.
  - Three phases: PRESENCE (six columns exist), INTEGRITY (no NaN, volume >= 0, high/low consistent), PROVENANCE (require_reviewed_clock).
  - parse_ohlcv_timestamp accepts only OHLCV_DATE_FORMATS (the %d/%m/%Y %H:%M entry is day-first); an unparseable timestamp is a schema violation.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _stream_candles -> require_reviewed_clock -> require_reviewed_clock -> resolve_clock -> load_clocks -> parse_clock_defs -> _in_process_decl -> utcnow_iso
- Called from: analytics.sl_tp_comparator:SLTPComparator.load_candles_from_csv, data_ingestion.clock_registry:_inherit_from_parent, data_ingestion.corpus_gate:_plausibility, data_ingestion.corpus_store:build, data_ingestion.corpus_store:load
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.dataset_integrity:_stream_candles  (src/data_ingestion/dataset_integrity.py:564-610)
  564| def _stream_candles(
  565|     path: Path,
  566| ) -> Iterator[tuple[int, datetime, float, float, float, float, float]]:
  567|     """Yield (line, ts, open, high, low, close, volume) for each data row. Resolves
  568|     the timestamp column (single header or split date+time) and the OHLCV columns
  569|     via the shared schema helpers. Raises ValueError on a missing/unparseable
  570|     timestamp or a missing OHLCV column (L1 presence)."""
  571|     # Phase 3 (ohlcv_schema): the corpus's clock must be declared + human-reviewed before its
  572|     # timestamps are interpreted. Ordered ahead of the open so an undeclared corpus never gets
  573|     # partially validated first.
  574|     require_reviewed_clock(path)
  575|     with open(path, newline="", encoding="utf-8-sig") as f:
  576|         reader = csv.reader(f)
  577|         try:
  578|             headers = [h.strip() for h in next(reader)]
  579|         except StopIteration:
  580|             return
  581|         require_unique_ohlcv_headers(headers, source=f"Historical dataset {path}")
  582|         lower = [h.lower() for h in headers]
  583|         resolved = resolve_ohlcv_headers(headers)
  584|         ts_name = resolved.get("timestamp")
  585|         ts_idx = lower.index(ts_name.lower()) if ts_name else None
  586|         date_idx = lower.index("date") if "date" in lower else None
  587|         time_idx = lower.index("time") if "time" in lower else None
  588|         use_split = ts_idx is None and date_idx is not None and time_idx is not None
  589|         if ts_idx is None and not use_split:
  590|             # Presence is the schema layer's job; surface a clear message here.
  591|             require_ohlcv_columns(set(resolved), source=f"Historical dataset {path}")
  592|             raise ValueError(f"no timestamp column resolved in {path}")
  593|         require_ohlcv_columns(set(resolved), source=f"Historical dataset {path}")
  594| 
  595|         def _col(canonical: str) -> int:
  596|             return lower.index(resolved[canonical].lower())
  597| 
  598|         o_i, h_i, l_i, c_i, v_i = (
  599|             _col("open"), _col("high"), _col("low"), _col("close"), _col("volume")
  600|         )
  601|         for line_num, row in enumerate(reader, start=2):
  602|             if not row or all(not cell.strip() for cell in row):
  603|                 continue
  604|             raw = (row[date_idx].strip() + " " + row[time_idx].strip()
  605|                    if use_split else row[ts_idx].strip())
  606|             yield (
  607|                 line_num, parse_ohlcv_timestamp(raw),
  608|                 float(row[o_i]), float(row[h_i]), float(row[l_i]),
  609|                 float(row[c_i]), float(row[v_i]),
  610|             )

### data_ingestion.ohlcv_schema:require_reviewed_clock  (src/data_ingestion/ohlcv_schema.py:195-205)
  195| def require_reviewed_clock(path, *, dataset: Optional[dict] = None):
  196|     """Phase-3 gate — raise `ClockProvenanceError` unless `path` has a reviewed clock record that
  197|     names a configured clock (provider/broker/clock_id exactly matching its definition).
  198| 
  199|     Thin façade over ``data_ingestion.clock_registry`` so every ingestion path can reach all three
  200|     enforcement phases through this one module. The import is function-local because
  201|     ``clock_registry`` imports ``ClockProvenanceError`` from here — a module-level import would
  202|     make that a cycle. Returns the `ResolvedClock` (CH-corpus-clock-contract-v1).
  203|     """
  204|     from data_ingestion.clock_registry import require_reviewed_clock as _gate
  205|     return _gate(path, dataset=dataset)

### data_ingestion.clock_registry:require_reviewed_clock  (src/data_ingestion/clock_registry.py:426-435)
  426| def require_reviewed_clock(
  427|     path: str | os.PathLike,
  428|     *,
  429|     registry: Optional[Path] = None,
  430|     dataset: Optional[dict] = None,
  431| ) -> ResolvedClock:
  432|     """Raise `ClockProvenanceError` unless this corpus has a reviewed, SHA-matching record naming
  433|     a configured clock. (The former `basis=` double-conversion guard is retired: nothing downstream
  434|     converts any more, so there is no second conversion to guard.)"""
  435|     return resolve_clock(path, registry=registry, dataset=dataset)

### data_ingestion.clock_registry:resolve_clock  (src/data_ingestion/clock_registry.py:349-423)
  349| def resolve_clock(
  350|     path: str | os.PathLike,
  351|     *,
  352|     registry: Optional[Path] = None,
  353|     dataset: Optional[dict] = None,
  354|     _depth: int = 0,
  355| ) -> ResolvedClock:
  356|     """Resolve the configured clock a corpus file is declared on, or raise `ClockProvenanceError`.
  357| 
  358|     A dataset without an explicit, configured clock identity cannot enter the research system, and
  359|     the declared provider/broker/clock_id must EXACTLY match the configured definition. Nothing is
  360|     guessed: no detector verdict, no filename, no "same broker, probably same clock".
  361| 
  362|     `dataset` — the bound dataset-identity record when the file is a registered corpus; its own
  363|     (provider, broker, clock_id) declaration must equal the artifact record's.
  364|     """
  365|     key = normalize_key(path)
  366|     if not Path(path).exists():
  367|         raise FileNotFoundError(f"OHLCV corpus not found: {path}")
  368|     clocks = load_clocks(registry)
  369| 
  370|     def _def(cid: str, where: str) -> ClockDef:
  371|         if cid not in clocks:
  372|             raise ClockProvenanceError(
  373|                 f"{where}: clock_id {cid!r} is not a configured clock "
  374|                 f"(configured: {sorted(clocks)}). Add it to {REGISTRY_RELPATH} 'clocks' first.")
  375|         return clocks[cid]
  376| 
  377|     decl = _in_process_decl(path, key)
  378|     if decl is not None:
  379|         cid, reason = decl
  380|         cd = _def(cid, f"in-process declaration for {key}")
  381|         rec = ClockRecord(path=key, sha256="<in-process>", timezone="", user_reviewed=True,
  382|                           reviewed_by="in-process declaration", reviewed_at=utcnow_iso(),
  383|                           notes=reason, provider=cd.provider, broker=cd.broker, clock_id=cd.clock_id)
  384|         return ResolvedClock(cd, rec, "in_process")
  385| 
  386|     rec = load_registry(registry).get(key)
  387|     if rec is None:
  388|         inh = _inherit_from_parent(path, registry, _depth)
  389|         if inh is not None:
  390|             return inh
  391|         raise ClockProvenanceError(_unreviewed_message(key, path, reason="no record"))
  392| 
  393|     actual_sha = sha256_file(path)
  394|     if actual_sha != rec.sha256:
  395|         raise ClockProvenanceError(
  396|             f"Clock provenance STALE for {key}.\n"
  397|             f"  recorded sha256 : {rec.sha256}\n"
  398|             f"  actual   sha256 : {actual_sha}\n"
  399|             f"The file changed since it was reviewed, so its recorded clock no longer applies.\n"
  400|             f"Re-review it:\n"
  401|             f"  python scripts/governance/review_ohlcv_clocks.py --review {key}"
  402|         )
  403| 
  404|     if not rec.user_reviewed:
  405|         raise ClockProvenanceError(_unreviewed_message(key, path, reason="user_reviewed=false",
  406|                                                       detector=rec.detector))
  407| 
  408|     if not rec.clock_id:
  409|         raise ClockProvenanceError(
  410|             f"Clock identity MISSING for {key}: the record is reviewed (legacy label "
  411|             f"{rec.timezone!r}) but declares no clock_id/provider/broker. A dataset without an "
  412|             f"explicit, configured clock identity cannot enter the research system.\n"
  413|             f"Declare it:\n"
  414|             f"  python scripts/governance/review_ohlcv_clocks.py --review {key} --clock-id <id> "
  415|             f"--reviewed-by <you>")
  416|     cd = _def(rec.clock_id, key)
  417|     require_exact_identity(cd, provider=rec.provider, broker=rec.broker, clock_id=rec.clock_id,
  418|                            where=f"{key} (clock registry record)")
  419|     if dataset is not None:
  420|         require_exact_identity(cd, provider=dataset.get("provider"), broker=dataset.get("broker"),
  421|                                clock_id=dataset.get("clock_id"),
  422|                                where=f"dataset {dataset.get('dataset_id')} (dataset identity record)")
  423|     return ResolvedClock(cd, rec, "registry")

### data_ingestion.clock_registry:load_clocks  (src/data_ingestion/clock_registry.py:222-228)
  222| def load_clocks(registry: Optional[Path] = None) -> dict[str, ClockDef]:
  223|     """The configured clock definitions (`clocks` table). Missing table -> no clocks (all corpora
  224|     are then refused at admission). Offset-valued fields are refused by `parse_clock_defs`."""
  225|     reg_path = registry or registry_path()
  226|     if not reg_path.exists():
  227|         return {}
  228|     return parse_clock_defs(_read_raw(reg_path).get("clocks", {}))

### data_ingestion.clock_contract:parse_clock_defs  (src/data_ingestion/clock_contract.py:120-154)
  120| def parse_clock_defs(raw: Mapping[str, Mapping[str, Any]]) -> dict[str, ClockDef]:
  121|     """Validate and parse the registry's `clocks` table. Fail-closed on anything unknown."""
  122|     if not isinstance(raw, Mapping):
  123|         raise ClockProvenanceError("clock registry 'clocks' must be an object {clock_id: definition}")
  124|     out: dict[str, ClockDef] = {}
  125|     for cid, spec in raw.items():
  126|         if not isinstance(spec, Mapping):
  127|             raise ClockProvenanceError(f"clock {cid!r}: definition must be an object")
  128|         bad = sorted(set(spec) & _FORBIDDEN_OFFSET_FIELDS)
  129|         if bad:
  130|             raise ClockProvenanceError(
  131|                 f"clock {cid!r}: stored offset field(s) {bad} are refused. The mapping derives from "
  132|                 f"`timezone` (IANA) + `server_midnight_local` only; offsets may appear as "
  133|                 f"`observed_utc_offsets` evidence, never as conversion inputs."
  134|             )
  135|         unknown = sorted(set(spec) - _ALLOWED_CLOCK_FIELDS)
  136|         if unknown:
  137|             raise ClockProvenanceError(f"clock {cid!r}: unknown field(s) {unknown}")
  138|         missing = [k for k in _REQUIRED_CLOCK_FIELDS if not str(spec.get(k, "")).strip()]
  139|         if missing:
  140|             raise ClockProvenanceError(f"clock {cid!r}: missing required field(s) {missing}")
  141|         tz = str(spec["timezone"])
  142|         try:
  143|             ZoneInfo(tz)
  144|         except (ZoneInfoNotFoundError, ValueError, KeyError) as exc:
  145|             raise ClockProvenanceError(f"clock {cid!r}: timezone {tz!r} is not a valid IANA zone") from exc
  146|         _parse_hhmm(cid, spec["server_midnight_local"])
  147|         out[str(cid)] = ClockDef(
  148|             clock_id=str(cid), provider=str(spec["provider"]), broker=str(spec["broker"]),
  149|             timezone=tz, server_midnight_local=str(spec["server_midnight_local"]),
  150|             server=str(spec.get("server", "")),
  151|             evidence=tuple(spec.get("evidence", ())),
  152|             observed_utc_offsets=tuple(spec.get("observed_utc_offsets", ())),
  153|         )
  154|     return out

### data_ingestion.clock_registry:_in_process_decl  (src/data_ingestion/clock_registry.py:285-296)
  285| def _in_process_decl(path: str | os.PathLike, key: str) -> Optional[tuple[str, str]]:
  286|     hit = _IN_PROCESS.get(key)
  287|     if hit is None:
  288|         try:
  289|             resolved = Path(path).resolve()
  290|         except OSError:
  291|             resolved = Path(path).absolute()
  292|         for root, cid, reason in _IN_PROCESS_TREES:
  293|             if resolved == root or root in resolved.parents:
  294|                 hit = (cid, reason)
  295|                 break
  296|     return hit
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.ohlcv_schema:require_unique_ohlcv_headers  src/data_ingestion/ohlcv_schema.py:208  `def require_unique_ohlcv_headers(`  - Raise ValueError if any header (case-insensitive, after strip) appears
- data_ingestion.ohlcv_schema:resolve_ohlcv_headers  src/data_ingestion/ohlcv_schema.py:223  `def resolve_ohlcv_headers(fieldnames: Iterable[str]) -> dict:`  - Map each canonical OHLCV field to the actual header present in `fieldnames`
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.
- data_ingestion.ohlcv_schema:parse_ohlcv_timestamp  src/data_ingestion/ohlcv_schema.py:182  `def parse_ohlcv_timestamp(raw: str) -> datetime:`  - Parse a raw timestamp string against the canonical formats. Raises
- data_ingestion.clock_registry:normalize_key  src/data_ingestion/clock_registry.py:83  `def normalize_key(path: str | os.PathLike) -> str:`  - Registry key: repo-relative POSIX path, case-preserved.
- data_ingestion.clock_registry:load_registry  src/data_ingestion/clock_registry.py:199  `def load_registry(registry: Optional[Path] = None) -> dict[str, ClockRecord]:`  - Load the registry into {normalized_key: ClockRecord}.
- data_ingestion.clock_registry:_inherit_from_parent  src/data_ingestion/clock_registry.py:313  `def _inherit_from_parent(path: str | os.PathLike, registry: Optional[Path],`  - Derived-window lineage (contract §13): a window written by the replay harness names its
- data_ingestion.clock_registry:_unreviewed_message  src/data_ingestion/clock_registry.py:438  `def _unreviewed_message(key: str, path: Any, *, reason: str,`
- data_ingestion.clock_registry:sha256_file  src/data_ingestion/clock_registry.py:100  `def sha256_file(path: str | os.PathLike) -> str:`  - Streaming SHA-256 — corpora reach hundreds of MB, so never read whole-file.
- data_ingestion.clock_contract:require_exact_identity  src/data_ingestion/clock_contract.py:157  `def require_exact_identity(clock: ClockDef, *, provider: Optional[str], broker: Optional[str],`  - The declared provider/broker/clock_id must EXACTLY match the configured clock.
- data_ingestion.clock_registry:registry_path  src/data_ingestion/clock_registry.py:79  `def registry_path() -> Path:`
- data_ingestion.clock_registry:_read_raw  src/data_ingestion/clock_registry.py:186  `def _read_raw(reg_path: Path) -> dict:`
TRIVIAL (omitted, <= 4 lines): utcnow_iso

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_col, data_ingestion.ohlcv_schema.ClockProvenanceError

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


============================== PACKET B-0017 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0017 (tier B) - root data_ingestion.corpus_store:corpus_sha256
- Intended behaviour (spec):
  [data_ingestion.dataset_integrity] (authority: src/data_ingestion/dataset_integrity.py module docstring; F-039)
  - Whole-dataset SEQUENCE integrity: path consistency ({symbol}_{timeframe}.csv under a canonical root), duplicate timestamps, strictly increasing order, no future timestamps, MODAL inter-bar delta == timeframe (mode, not mean), missing-candle THRESHOLD gate.
  - Small gaps are reported (not raised); large corruption (missing > max_missing_pct, single gap > max_single_gap_candles, gap span > max_gap_span_minutes) raises DatasetIntegrityError.
  - ohlcv_schema owns single-ROW correctness; this module owns whole-SEQUENCE correctness. HARD violations raise DatasetIntegrityError; a fingerprint report is written per file.
  - validate_dataset is a pre-flight gate NOT run by every CandleLoader.stream() consumer (F-039).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _analyze_gaps -> _count_tradable_slots -> _is_tradable -> is_tradable_by_mask -> _build_stats [i] -> _sha256_file [i] -> _active_config_hash [i] -> _schema_hash [i]
- Called from: data_ingestion.dataset_integrity:validate_dataset, research.weekly_sweep.weekly_range:is_week_structurally_valid, scripts.analysis.xauusd_strict_reject_forensic:main, scripts.data.fetch_and_verify_binance:_missing_tradable, scripts.data.fetch_and_verify_mt5:_missing_tradable
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.dataset_integrity:_analyze_gaps  (src/data_ingestion/dataset_integrity.py:613-676)
  613| def _analyze_gaps(
  614|     first_ts: datetime,
  615|     last_ts: datetime,
  616|     rows: int,
  617|     gap_intervals: list[tuple[datetime, datetime]],
  618|     bar_minutes: int,
  619|     market: MarketType,
  620|     sc: dict,
  621|     cfg: dict,
  622| ) -> dict:
  623|     """Session-aware threshold gate over missing candles. Expected candles count
  624|     only TRADABLE grid slots, so legitimate weekend/overnight closes for FX/metals
  625|     are not flagged. Per-gap "missing" and "span" are likewise tradable-only — a
  626|     Fri→Mon weekend gap has ~0 tradable interior. For CRYPTO (24x7) every slot is
  627|     tradable, so this reduces to elapsed-time / timeframe. Small gaps → warnings;
  628|     large corruption → hard failures."""
  629|     expected = _count_tradable_slots(first_ts, last_ts, bar_minutes, market, sc)
  630|     missing = max(expected - rows, 0)
  631|     missing_pct = (missing / expected) if expected > 0 else 0.0
  632| 
  633|     largest_gap_candles = 0
  634|     largest_gap_span = 0   # tradable minutes missing in the worst single gap
  635|     effective_gaps = 0
  636|     for prev, ts in gap_intervals:
  637|         tradable_missing = _count_tradable_slots(
  638|             prev, ts, bar_minutes, market, sc, exclusive=True
  639|         )
  640|         if tradable_missing > 0:
  641|             effective_gaps += 1
  642|             largest_gap_candles = max(largest_gap_candles, tradable_missing)
  643|             largest_gap_span = max(largest_gap_span, tradable_missing * bar_minutes)
  644| 
  645|     max_missing_pct = float(_require(cfg, "max_missing_pct"))
  646|     max_single_gap = int(_require(cfg, "max_single_gap_candles"))
  647|     max_gap_span = int(_require(cfg, "max_gap_span_minutes"))
  648| 
  649|     hard: list[str] = []
  650|     warnings: list[str] = []
  651|     if missing_pct > max_missing_pct:
  652|         hard.append(
  653|             f"missing {missing_pct:.2%} of expected tradable candles "
  654|             f"({missing}/{expected}) exceeds {max_missing_pct:.2%}"
  655|         )
  656|     if largest_gap_candles > max_single_gap:
  657|         hard.append(
  658|             f"single gap of {largest_gap_candles} tradable candles exceeds {max_single_gap}"
  659|         )
  660|     if largest_gap_span > max_gap_span:
  661|         hard.append(
  662|             f"largest tradable gap span {largest_gap_span} min exceeds {max_gap_span} min"
  663|         )
  664|     if not hard and effective_gaps:
  665|         warnings.append(
  666|             f"{effective_gaps} intra-session gap(s); {missing} missing candle(s) "
  667|             f"({missing_pct:.2%}), largest {largest_gap_candles} candle(s) -- "
  668|             f"within thresholds, reported only"
  669|         )
  670|     return {
  671|         "missing_pct": round(missing_pct, 6),
  672|         "largest_gap_candles": largest_gap_candles,
  673|         "largest_gap_span_minutes": largest_gap_span,
  674|         "hard": hard,
  675|         "warnings": warnings,
  676|     }

### data_ingestion.dataset_integrity:_count_tradable_slots  (src/data_ingestion/dataset_integrity.py:234-248)
  234| def _count_tradable_slots(
  235|     start: datetime, end: datetime, bar_minutes: int, market: MarketType, sc: dict,
  236|     *, exclusive: bool = False,
  237| ) -> int:
  238|     """Count grid points (step = bar_minutes) in [start, end] that are tradable.
  239|     `exclusive=True` counts strictly between start and end (for gap interiors)."""
  240|     step = timedelta(minutes=bar_minutes)
  241|     t = start + step if exclusive else start
  242|     stop = end if exclusive else end + step
  243|     count = 0
  244|     while t < stop:
  245|         if _is_tradable(t, market, sc):
  246|             count += 1
  247|         t += step
  248|     return count

### data_ingestion.dataset_integrity:_is_tradable  (src/data_ingestion/dataset_integrity.py:178-231)
  178| def _is_tradable(dt: datetime, market: MarketType, sc: dict) -> bool:
  179|     """Is `dt` inside a tradable session for `market`? CRYPTO → always. WEEKDAY →
  180|     the FX week: open Sun >= open_hour, all of Mon-Thu, Fri < close_hour, Sat never,
  181|     minus a daily rollover break (e.g. 21:00 UTC) every trading day.
  182| 
  183|     Irregular closures are modelled by an explicit, reviewed `session_calendar.holidays`
  184|     list (`YYYY-MM-DD` dates) that is non-tradable for ANY market. The default is empty
  185|     (⇒ identical behavior to before this list existed); dates are added only by a reviewed
  186|     decision after the strict gate surfaces a genuine market-closed gap. This keeps the
  187|     zero-tolerance fetch gate from false-stopping on legitimate holiday closures while still
  188|     hard-stopping on real mid-session corruption.
  189| 
  190|     A reviewed, timestamp-RANGE `sc["_known_gaps"]` accept-list (parsed from
  191|     `session_calendar.known_gaps`) marks specific confirmed broker-outage windows non-tradable for
  192|     ANY mode/market — this is how a genuine intraday micro-gap is accepted without whole-day
  193|     holiday marking (keeps the day's other bars). Empty default ⇒ parity.
  194| 
  195|     If `sc["_weekly_mask"]` is present (autoderive mode — see session_autoderive), tradability is
  196|     the LEARNED provider mask instead of the hardcoded FX hours; this self-calibrates to any
  197|     broker's real session (no Sunday / no daily break / shifted open) so weekend/overnight closures
  198|     aren't false-flagged. Holidays still apply on top."""
  199|     known_gaps = sc.get("_known_gaps")
  200|     if known_gaps:
  201|         for lo, hi in known_gaps:
  202|             if lo <= dt < hi:
  203|                 return False   # reviewed broker-outage window → accepted (non-tradable)
  204|     holidays = sc.get("holidays")
  205|     mask = sc.get("_weekly_mask")
  206|     if mask is not None:
  207|         # Autoderive: tradability is the LEARNED mask + holidays (a provider's crypto CFD may
  208|         # itself close on some holidays — that is captured by the data-derived mask + list).
  209|         from data_ingestion.session_autoderive import is_tradable_by_mask
  210|         return is_tradable_by_mask(dt, mask, holidays)
  211|     if market is MarketType.CRYPTO:
  212|         return True   # 24x7 spot crypto trades through TradFi holidays → holidays do NOT apply
  213|     if holidays and dt.date().isoformat() in holidays:
  214|         return False
  215|     hours = require_all(
  216|         sc,
  217|         ("weekday_open_hour", "weekday_close_hour", "weekday_daily_break_hours"),
  218|         section_name="dataset_integrity.session_calendar",
  219|         consumer="_is_tradable",
  220|     )
  221|     open_h = int(hours["weekday_open_hour"])
  222|     close_h = int(hours["weekday_close_hour"])
  223|     break_hours = set(hours["weekday_daily_break_hours"])
  224|     wd = dt.weekday()  # Mon=0 … Sun=6
  225|     if wd == 5:                     # Saturday — closed
  226|         return False
  227|     if wd == 6:                     # Sunday — opens in the evening
  228|         return dt.hour >= open_h
  229|     if wd == 4 and dt.hour >= close_h:   # Friday — weekly close
  230|         return False
  231|     return dt.hour not in break_hours    # Mon-Fri minus daily rollover break

### data_ingestion.session_autoderive:is_tradable_by_mask  (src/data_ingestion/session_autoderive.py:60-65)
   60| def is_tradable_by_mask(dt: datetime, mask: frozenset[WeeklySlot], holidays) -> bool:
   61|     """A timestamp is tradable iff its weekly slot is in the learned mask AND its date is not a
   62|     reviewed holiday. `holidays` is a set/list of `YYYY-MM-DD` strings (empty ⇒ none)."""
   63|     if holidays and dt.date().isoformat() in holidays:
   64|         return False
   65|     return _slot(dt) in mask

### data_ingestion.dataset_integrity:_build_stats  (src/data_ingestion/dataset_integrity.py:508-532)
  508| def _build_stats(
  509|     volumes: list[float],
  510|     ranges_pct: list[float],
  511|     closes: list[float],
  512|     modal_delta_minutes: Optional[int],
  513| ) -> dict:
  514|     """Dataset statistics baseline — recorded in the fingerprint for future
  515|     observability (feed-change / scaling / volatility anomaly detection). NOT a
  516|     check this pass. `mean_spread` is intentionally absent: OHLCV carries no
  517|     bid/ask, so the high-low range is the documented proxy (median_range_pct,
  518|     largest_candle_pct)."""
  519|     def _median(xs: list[float]) -> Optional[float]:
  520|         return round(statistics.median(xs), 8) if xs else None
  521| 
  522|     return {
  523|         "median_volume":      _median(volumes),
  524|         "zero_volume_pct":    round(sum(1 for v in volumes if v == 0) / len(volumes), 6)
  525|                               if volumes else None,
  526|         "median_range_pct":   _median(ranges_pct),
  527|         "largest_candle_pct": round(max(ranges_pct), 8) if ranges_pct else None,
  528|         "median_close":       _median(closes),
  529|         "min_close":          round(min(closes), 8) if closes else None,
  530|         "max_close":          round(max(closes), 8) if closes else None,
  531|         "modal_delta_minutes": modal_delta_minutes,
  532|     }

### data_ingestion.dataset_integrity:_sha256_file  (src/data_ingestion/dataset_integrity.py:679-687)
  679| def _sha256_file(path: Path) -> str:
  680|     h = hashlib.sha256()
  681|     try:
  682|         with open(path, "rb") as f:
  683|             for chunk in iter(lambda: f.read(65536), b""):
  684|                 h.update(chunk)
  685|     except OSError:
  686|         return ""
  687|     return "sha256:" + h.hexdigest()

### data_ingestion.dataset_integrity:_active_config_hash  (src/data_ingestion/dataset_integrity.py:690-697)
  690| def _active_config_hash() -> Optional[str]:
  691|     """The params SHA the governance layer already stores for the active config."""
  692|     try:
  693|         from config_layer.production_config import get_prod_metadata
  694| 
  695|         return get_prod_metadata().get("config_hash")
  696|     except Exception:
  697|         return None

### data_ingestion.dataset_integrity:_schema_hash  (src/data_ingestion/dataset_integrity.py:700-706)
  700| def _schema_hash() -> Optional[str]:
  701|     try:
  702|         from features.feature_schema import SCHEMA_HASH
  703| 
  704|         return SCHEMA_HASH
  705|     except Exception:
  706|         return None
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.dataset_integrity:_require  src/data_ingestion/dataset_integrity.py:268  `def _require(cfg: dict, key: str) -> object:`
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- data_ingestion.session_autoderive:_slot  src/data_ingestion/session_autoderive.py:31  `def _slot(dt: datetime) -> WeeklySlot:`
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], _median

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


============================== PACKET B-0018 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0018 (tier B) - root data_ingestion.corpus_store:corpus_sha256
- Intended behaviour (spec):
  [data_ingestion.corpus_gate] (authority: src/data_ingestion/corpus_gate.py module docstring; F-039, F-080, docs/governance/CORPUS_AUTHORITY.md)
  - Single corpus admission seam, ordered: (1) IDENTITY via dataset_registry.admit_csv_path (always fail-closed, not softened by `enforce`), (2) whole-SEQUENCE integrity via dataset_integrity.validate_dataset, (3) PLAUSIBILITY checks D-1..D-4 (lattice phase is HARD).
  - Verify WHAT THE FILE IS before spending O(n) on what is in it (a forensic CSV is rejected before any candle is parsed).
  - _preflight_dataset (backtest) delegates here so a research copy cannot drift from the backtest one (one behaviour, one authority).
  [data_ingestion.dataset_integrity] (authority: src/data_ingestion/dataset_integrity.py module docstring; F-039)
  - Whole-dataset SEQUENCE integrity: path consistency ({symbol}_{timeframe}.csv under a canonical root), duplicate timestamps, strictly increasing order, no future timestamps, MODAL inter-bar delta == timeframe (mode, not mean), missing-candle THRESHOLD gate.
  - Small gaps are reported (not raised); large corruption (missing > max_missing_pct, single gap > max_single_gap_candles, gap span > max_gap_span_minutes) raises DatasetIntegrityError.
  - ohlcv_schema owns single-ROW correctness; this module owns whole-SEQUENCE correctness. HARD violations raise DatasetIntegrityError; a fingerprint report is written per file.
  - validate_dataset is a pre-flight gate NOT run by every CandleLoader.stream() consumer (F-039).
  [data_ingestion.corpus_store] (authority: src/data_ingestion/corpus_store.py module docstring; docs/governance/CORPUS_AUTHORITY.md (FROZEN v1.0.0); F-119, F-120)
  - "One admitted artifact, projections are functions": the admitted CSV (via corpus_gate.admit_corpus) is the sole L0 identity anchor; the Parquet payload is a disposable read-cache, never a second admitted corpus.
  - Every read re-verifies the cache manifest against the CSV sha256 (size+mtime+sha256) before serving a single candle; FRESH/STALE/ABSENT/UNAVAILABLE freshness contract; pyarrow import is optional.
  - The CSV is parsed via dataset_integrity._stream_candles (the SAME parser validate_dataset used), so the cache is what was validated.
  - Corpus identity is derived from the bytes consumed (dataset_id / sha256:<hex>); load() -> AdmittedCorpus normalizes the configured clock to canonical UTC exactly once and keeps source_timestamp for audit (F-119, F-120).
  [data_ingestion.clock_contract] (authority: src/data_ingestion/clock_contract.py module docstring; F-066, F-120)
  - A clock is IANA `timezone` + `server_midnight_local`; one uniform rule local = server_wall - ((24h - server_midnight_local) mod 24h); utc = zoneinfo(timezone).localize(local). DST comes only from IANA rules.
  - No seasonal fixed offsets anywhere; the registry schema REJECTS offset-valued fields; observed_utc_offsets is evidence only and never read by the converter.
  - normalize_view() is the only entry that converts source-clock timestamps to canonical UTC and refuses an already-canonical view (DoubleNormalizationError).
  - Nothing is inferred; a dataset with no configured clock identity does not enter the research system.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _write_fingerprint -> admit_corpus [i] -> _plausibility -> _median_true_range -> _bound_record [i] -> _norm_ts [i] -> to_utc_scalar [i]
- Called from: data_ingestion.corpus_store:build, data_ingestion.corpus_store:load, data_ingestion.dataset_integrity:validate_dataset, features.market_calendar:CalendarSpec.to_utc, runtime.backtest_v2:_preflight_dataset
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.dataset_integrity:_write_fingerprint  (src/data_ingestion/dataset_integrity.py:709-717)
  709| def _write_fingerprint(report: dict, symbol: Optional[str], tf: Optional[str]) -> None:
  710|     _REPORT_DIR.mkdir(parents=True, exist_ok=True)
  711|     name = f"{symbol or 'UNKNOWN'}_{tf or 'NA'}.json"
  712|     out = _REPORT_DIR / name
  713|     try:
  714|         with open(out, "w", encoding="utf-8") as f:
  715|             json.dump(report, f, indent=2, sort_keys=True)
  716|     except OSError as exc:
  717|         logger.warning("Could not write fingerprint report %s: %s", out, exc)

### data_ingestion.corpus_gate:admit_corpus  (src/data_ingestion/corpus_gate.py:234-362)
  234| def admit_corpus(
  235|     filepath: str | Path,
  236|     instrument: str = "",
  237|     *,
  238|     enforce: bool = True,
  239|     write_report: bool = True,
  240|     check_plausibility: bool = True,
  241|     log: Optional[logging.Logger] = None,
  242| ) -> CorpusAdmission:
  243|     """Admit one historical OHLCV corpus, or fail closed.
  244| 
  245|     Args:
  246|         filepath: requested path. May be rewritten to a bound record's canonical
  247|             artifact (the legacy XAUUSD_M15* path).
  248|         instrument: symbol hint, used by both the admission heuristics and the
  249|             integrity gate's path/symbol agreement check.
  250|         enforce: True -> a REJECT decision raises DatasetIntegrityError.
  251|             False -> return with decision=REJECT and let the caller skip.
  252|             ONLY affects the SEQUENCE/PLAUSIBILITY decision. IDENTITY failures
  253|             raise either way.
  254|         write_report: forwarded to validate_dataset. Research callers should
  255|             pass False -- see the report-slot collision note below.
  256|         check_plausibility: run D-1..D-4. One extra streaming pass.
  257| 
  258|     Raises:
  259|         DatasetAdmissionError: identity -- unbound guard, forensic path, hash drift.
  260|         DatasetIntegrityError: sequence/plausibility REJECT, when enforce=True.
  261| 
  262|     NOTE on write_report: ``_write_fingerprint`` names reports
  263|     ``{symbol}_{tf}.json``, so ``data/mt5/XAUUSD_M15.csv`` (canonical, 47,275
  264|     rows) and ``data/XAUUSD_M15.csv`` (a declared forensic_paths entry, 2,116
  265|     rows) COLLIDE on one slot. A research caller passing write_report=True would
  266|     overwrite whichever ran last and make the on-disk report unattributable.
  267|     Pass False and persist ``report`` into the run manifest instead.
  268|     """
  269|     log = log or logger
  270|     original = str(filepath)
  271| 
  272|     # -- 1. IDENTITY -- always fail-closed, before any content is read --------
  273|     try:
  274|         adm = admit_csv_path(filepath, instrument)
  275|     except Phase1CandidateError as exc:
  276|         raise DatasetAdmissionError(str(exc)) from exc
  277| 
  278|     if adm.rewritten:
  279|         log.info(
  280|             "[corpus_gate] path rewritten to canonical artifact: %s -> %s (%s)",
  281|             original,
  282|             adm.filepath,
  283|             adm.dataset_id,
  284|         )
  285|     if not adm.bound:
  286|         log.warning(
  287|             "[corpus_gate] %s is UNBOUND (path passthrough) -- no dataset_id, no "
  288|             "hash verification. Provenance for this run is unattributable.",
  289|             adm.filepath,
  290|         )
  291| 
  292|     # -- 2. SEQUENCE ----------------------------------------------------------
  293|     report = validate_dataset(
  294|         adm.filepath,
  295|         instrument=instrument or None,
  296|         raise_on_fail=False,
  297|         write_report=write_report,
  298|     )
  299|     decision = report.get("decision", DatasetDecision.APPROVE.value)
  300|     hard = list(report.get("hard_failures", []))
  301|     warns = list(report.get("warnings", []))
  302| 
  303|     # -- 3. PLAUSIBILITY ------------------------------------------------------
  304|     metrics: dict = {}
  305|     if check_plausibility:
  306|         path = Path(adm.filepath)
  307|         _sym, tf = _parse_symbol_tf(path)
  308|         cfg = _cfg()
  309|         di = require_all(
  310|             cfg, ["default_bar_minutes"],
  311|             section_name="dataset_integrity", consumer="admit_corpus",
  312|         )
  313|         mapped = _TF_MINUTES.get((tf or "").upper())
  314|         bar_minutes = int(mapped) if mapped else int(di["default_bar_minutes"])
  315|         metrics, p_hard, p_warn = _plausibility(path, bar_minutes, cfg)
  316|         hard.extend(p_hard)
  317|         warns.extend(p_warn)
  318|         if p_hard:
  319|             decision = DatasetDecision.REJECT.value
  320|         elif p_warn and decision == DatasetDecision.APPROVE.value:
  321|             decision = DatasetDecision.WARN.value
  322|         # Keep the returned report self-consistent with the returned decision --
  323|         # a caller persisting `report` must not see a stale APPROVE.
  324|         report = {
  325|             **report,
  326|             "decision": decision,
  327|             "hard_failures": hard,
  328|             "warnings": warns,
  329|             "plausibility": metrics,
  330|         }
  331| 
  332|     result = CorpusAdmission(
  333|         filepath=adm.filepath,
  334|         dataset_id=adm.dataset_id,
  335|         bound=adm.bound,
  336|         rewritten=adm.rewritten,
  337|         decision=decision,
  338|         file_hash=report.get("file_hash"),
  339|         plausibility=metrics,
  340|         report=report,
  341|     )
  342| 
  343|     if decision == DatasetDecision.REJECT.value:
  344|         msg = f"{adm.filepath}: " + "; ".join(hard)
  345|         log.error(
  346|             "[corpus_gate] REJECT %s (%s): %s", adm.filepath, instrument, "; ".join(hard)
  347|         )
  348|         if enforce:
  349|             raise DatasetIntegrityError(msg)
  350|     elif decision == DatasetDecision.WARN.value:
  351|         log.warning(
  352|             "[corpus_gate] WARN %s (%s): %s", adm.filepath, instrument, "; ".join(warns)
  353|         )
  354|     else:
  355|         log.info(
  356|             "[corpus_gate] APPROVE %s (dataset_id=%s hash=%s)",
  357|             adm.filepath,
  358|             adm.dataset_id,
  359|             (result.file_hash or "")[:12],
  360|         )
  361| 
  362|     return result

### data_ingestion.corpus_gate:_plausibility  (src/data_ingestion/corpus_gate.py:133-231)
  133| def _plausibility(
  134|     path: Path, bar_minutes: int, cfg: dict
  135| ) -> tuple[dict, list[str], list[str]]:
  136|     """D-1..D-4 over one streaming pass. Returns (metrics, hard, warnings).
  137| 
  138|     A SECOND pass over the file, deliberately. Folding these into
  139|     ``validate_dataset``'s own walk would mean threading a flag through the gate
  140|     every backtest instrument shares, to save one O(n) read of a few-MB CSV.
  141|     The shared surface is worth more than the pass.
  142|     """
  143|     period = bar_minutes * 60
  144|     phases: set[int] = set()
  145|     frozen = 0
  146|     zero_vol = 0
  147|     n = 0
  148|     highs: list[float] = []
  149|     lows: list[float] = []
  150|     closes: list[float] = []
  151|     gaps: list[float] = []
  152|     prev_close: Optional[float] = None
  153| 
  154|     for _line, ts, o, h, l, c, v in _stream_candles(path):
  155|         n += 1
  156|         phases.add(int(ts.timestamp()) % period)
  157|         if o == h == l == c:
  158|             frozen += 1
  159|         if v == 0:
  160|             zero_vol += 1
  161|         if prev_close is not None:
  162|             gaps.append(abs(o - prev_close))
  163|         prev_close = c
  164|         highs.append(h)
  165|         lows.append(l)
  166|         closes.append(c)
  167| 
  168|     hard: list[str] = []
  169|     warnings: list[str] = []
  170|     metrics: dict[str, Any] = {"rows": n}
  171| 
  172|     if n == 0:
  173|         return metrics, hard, warnings
  174| 
  175|     # -- D-1 lattice phase (HARD) ---------------------------------------------
  176|     metrics["lattice_phase_seconds"] = sorted(phases)[:8]
  177|     metrics["lattice_phase_constant"] = len(phases) == 1
  178|     if len(phases) != 1:
  179|         hard.append(
  180|             f"D-1 lattice: timestamps occupy {len(phases)} distinct phases mod "
  181|             f"{period}s (first few: {sorted(phases)[:8]}); expected exactly 1. "
  182|             "An off-phase corpus mis-assigns every htf_id downstream."
  183|         )
  184| 
  185|     # -- D-2 frozen bars ------------------------------------------------------
  186|     metrics["frozen_bars"] = frozen
  187|     metrics["frozen_pct"] = round(frozen / n, 6)
  188| 
  189|     # -- D-3 zero-volume bars -------------------------------------------------
  190|     metrics["zero_volume_bars"] = zero_vol
  191|     metrics["zero_volume_pct"] = round(zero_vol / n, 6)
  192| 
  193|     # -- D-4 price-gap magnitude ----------------------------------------------
  194|     mtr = _median_true_range(highs, lows, closes)
  195|     metrics["median_true_range"] = round(mtr, 8)
  196|     if gaps and mtr > 0:
  197|         ordered = sorted(gaps)
  198|         p99 = ordered[min(len(ordered) - 1, int(0.99 * len(ordered)))]
  199|         metrics["gap_p99_tr"] = round(p99 / mtr, 4)
  200|         metrics["gap_max_tr"] = round(max(gaps) / mtr, 4)
  201|         metrics["gap_over_3tr"] = sum(1 for g in gaps if g > 3 * mtr)
  202|     else:
  203|         metrics["gap_p99_tr"] = None
  204|         metrics["gap_max_tr"] = None
  205|         metrics["gap_over_3tr"] = 0
  206| 
  207|     # -- thresholds are OPT-IN. No block => observation only, never a warning.
  208|     # Absence means no behaviour, not an assumed default (CLAUDE.md 6.5).
  209|     pl = cfg.get("plausibility")
  210|     if isinstance(pl, dict):
  211|         if "max_frozen_pct" in pl and metrics["frozen_pct"] > float(pl["max_frozen_pct"]):
  212|             warnings.append(
  213|                 f"D-2 frozen bars {metrics['frozen_pct']:.2%} ({frozen}/{n}) "
  214|                 f"exceeds {float(pl['max_frozen_pct']):.2%}"
  215|             )
  216|         if "max_zero_volume_pct" in pl and metrics["zero_volume_pct"] > float(
  217|             pl["max_zero_volume_pct"]
  218|         ):
  219|             warnings.append(
  220|                 f"D-3 zero-volume bars {metrics['zero_volume_pct']:.2%} "
  221|                 f"({zero_vol}/{n}) exceeds {float(pl['max_zero_volume_pct']):.2%}"
  222|             )
  223|         if "max_gap_true_ranges" in pl and metrics["gap_max_tr"] is not None:
  224|             lim = float(pl["max_gap_true_ranges"])
  225|             if metrics["gap_max_tr"] > lim:
  226|                 warnings.append(
  227|                     f"D-4 largest price gap {metrics['gap_max_tr']:.2f}x median TR "
  228|                     f"exceeds {lim:.2f}x ({metrics['gap_over_3tr']} bars over 3x)"
  229|                 )
  230| 
  231|     return metrics, hard, warnings

### data_ingestion.corpus_gate:_median_true_range  (src/data_ingestion/corpus_gate.py:118-130)
  118| def _median_true_range(highs, lows, closes) -> float:
  119|     """Median TR over the corpus. Scale reference for D-4, deliberately median
  120|     (not mean) so a handful of gap bars cannot inflate their own yardstick."""
  121|     trs = []
  122|     prev_close = None
  123|     for h, l, c in zip(highs, lows, closes):
  124|         if prev_close is None:
  125|             trs.append(h - l)
  126|         else:
  127|             trs.append(max(h - l, abs(h - prev_close), abs(l - prev_close)))
  128|         prev_close = c
  129|     trs = [t for t in trs if t > 0]
  130|     return statistics.median(trs) if trs else 0.0

### data_ingestion.clock_contract:to_utc_scalar  (src/data_ingestion/clock_contract.py:170-189)
  170| def to_utc_scalar(ts: datetime, clock: ClockDef) -> datetime:
  171|     """Source-clock wall time -> naive UTC wall time. Ambiguous / nonexistent instants raise."""
  172|     if ts.tzinfo is not None:
  173|         raise ClockNormalizationError(f"to_utc_scalar expects a naive source-clock timestamp, got {ts!r}")
  174|     if clock.is_identity:
  175|         return ts
  176|     local = ts - clock.shift
  177|     z = clock.zone
  178|     a = local.replace(tzinfo=z, fold=0)
  179|     b = local.replace(tzinfo=z, fold=1)
  180|     # nonexistent (spring-forward gap): round-trip through UTC does not reproduce the wall time.
  181|     from datetime import timezone as _tz
  182|     rt = a.astimezone(_tz.utc).astimezone(z).replace(tzinfo=None)
  183|     if rt != local:
  184|         raise ClockNormalizationError(
  185|             f"clock {clock.clock_id!r}: local instant {local} does not exist in {clock.timezone} (DST gap)")
  186|     if a.utcoffset() != b.utcoffset():
  187|         raise ClockNormalizationError(
  188|             f"clock {clock.clock_id!r}: local instant {local} is ambiguous in {clock.timezone} (DST overlap)")
  189|     return a.astimezone(_tz.utc).replace(tzinfo=None)
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.dataset_registry:admit_csv_path  src/data_ingestion/dataset_registry.py:320  `def admit_csv_path(`  - R3 admission for CandleLoader (multi-dataset).
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- data_ingestion.dataset_integrity:_parse_symbol_tf  src/data_ingestion/dataset_integrity.py:496  `def _parse_symbol_tf(path: Path) -> tuple[Optional[str], Optional[str]]:`  - `BTCUSDT_M15.csv` → ("BTCUSDT", "M15"). Last underscore splits symbol/tf.
- data_ingestion.dataset_integrity:_cfg  src/data_ingestion/dataset_integrity.py:256  `def _cfg() -> dict:`
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- data_ingestion.dataset_integrity:_stream_candles  src/data_ingestion/dataset_integrity.py:564  `def _stream_candles(`  - Yield (line, ts, open, high, low, close, volume) for each data row. Resolves
- data_ingestion.dataset_registry:load_bound_datasets  src/data_ingestion/dataset_registry.py:238  `def load_bound_datasets(*, repo_root: Optional[Path] = None) -> dict[str, dict]:`
TRIVIAL (omitted, <= 4 lines): _bound_record, _norm_ts

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
data_ingestion.dataset_integrity.DatasetIntegrityError, data_ingestion.dataset_registry.DatasetAdmissionError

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


============================== PACKET B-0020 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0020 (tier B) - root data_ingestion.corpus_store:corpus_sha256
- Intended behaviour (spec):
  [data_ingestion.dataset_registry] (authority: src/data_ingestion/dataset_registry.py module docstring)
  - Dataset Identity is the authority: one canonical admitted artifact per bound dataset; coarser frames are direct ParentCandleBuilder projections.
  - Bound XAUUSD M15 loads reuse xauusd_phase1_candidate for hash/range; unbound instruments are path-passthrough (R3 v1 scope).
  - Native HTF CSVs listed as FORENSIC on a bound dataset cannot enter CandleLoader as a corpus.
  - Grants no APPROVED / AUTHORITATIVE / ECONOMICALLY_ADMISSIBLE status and does not close OHLCV.
  [data_ingestion.xauusd_phase1_candidate] (authority: src/data_ingestion/xauusd_phase1_candidate.py module docstring; docs/governance/xauusd_m15_phase1_frozen_candidate.json)
  - Fail-closed identity verification of the frozen XAUUSD M15 Phase-1 candidate; scope freeze only (not AUTHORITATIVE / VALIDATED / ECONOMICALLY_ADMISSIBLE).
  - Drift of path, hash, row count or time range versus the frozen JSON is a hard failure; Phase-1 validation paths must call require_phase1_frozen_candidate / verify_phase1_frozen_candidate before treating bytes as the candidate.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_schema -> _verify_artifact_hash [i] -> _sha256_file -> _rel_posix [i] -> _posix -> is_xauusd_m15_request -> guard_xauusd_csv_path [i] -> resolve_xauusd_m15_csv
- Called from: data_ingestion.dataset_registry:_is_forensic_request, data_ingestion.dataset_registry:_validate_against_schema, data_ingestion.dataset_registry:_validate_record, data_ingestion.dataset_registry:admit_csv_path, data_ingestion.dataset_registry:resolve_canonical

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.dataset_registry:_load_schema  (src/data_ingestion/dataset_registry.py:100-113)
  100| def _load_schema(schema_path: Optional[Path] = None) -> dict:
  101|     """SCHEMA_PATH was dead code (assigned, never read) until 2026-09-03 -- BC-4a wiring.
  102| 
  103|     docs/governance/dataset_identity.schema.json already defines a closed enum for
  104|     volume_semantic (TICK_VOLUME / BASE_ASSET_VOLUME / ... / UNDECLARED) and clock_basis;
  105|     nothing validated against it. _validate_record below hand-rolled a PRESENCE check
  106|     only -- the declared VALUE was never read. Verified before wiring: the one existing
  107|     record (XAUUSD_MT5_PHASE1_20260521) validates cleanly against this schema as-is, so
  108|     turning this on is additive, not a behavior break.
  109|     """
  110|     p = schema_path or SCHEMA_PATH
  111|     if not p.is_file():
  112|         raise DatasetAdmissionError(f"dataset identity schema missing: {p}")
  113|     return json.loads(p.read_text(encoding="utf-8"))

### data_ingestion.dataset_registry:_verify_artifact_hash  (src/data_ingestion/dataset_registry.py:128-145)
  128| def _verify_artifact_hash(art: dict, *, root: Path, context: str) -> str:
  129|     """Recompute sha256 of a declared canonical_artifact path and compare -- fail-closed.
  130| 
  131|     Generalizes the Phase-1 hardcoded-constant check (kept verbatim for
  132|     XAUUSD_MT5_PHASE1_20260521) to any other bound record: a non-Phase-1 record's
  133|     admitted:true claim is only load-bearing if the declared sha256 matches the bytes
  134|     actually on disk, not a self-declared string. Returns the recomputed hash.
  135|     """
  136|     art_path = root / art["path"]
  137|     if not art_path.is_file():
  138|         raise DatasetAdmissionError(f"{context}: canonical_artifact.path missing on disk: {art['path']}")
  139|     recomputed = _sha256_file(art_path)
  140|     if recomputed != art.get("sha256"):
  141|         raise DatasetAdmissionError(
  142|             f"{context}: declared sha256 {art.get('sha256')} != recomputed {recomputed} "
  143|             f"for {art['path']}"
  144|         )
  145|     return recomputed

### data_ingestion.xauusd_phase1_candidate:_sha256_file  (src/data_ingestion/xauusd_phase1_candidate.py:56-61)
   56| def _sha256_file(path: Path) -> str:
   57|     h = hashlib.sha256()
   58|     with open(path, "rb") as f:
   59|         for chunk in iter(lambda: f.read(1 << 20), b""):
   60|             h.update(chunk)
   61|     return h.hexdigest()

### data_ingestion.dataset_registry:_rel_posix  (src/data_ingestion/dataset_registry.py:68-75)
   68| def _rel_posix(path: Path | str, repo_root: Path) -> str:
   69|     p = Path(path)
   70|     try:
   71|         if p.is_absolute():
   72|             return p.resolve().relative_to(repo_root.resolve()).as_posix()
   73|     except (OSError, ValueError):
   74|         pass
   75|     return Path(_posix(path).replace("\\", "/")).as_posix().lstrip("./")

### data_ingestion.xauusd_phase1_candidate:is_xauusd_m15_request  (src/data_ingestion/xauusd_phase1_candidate.py:200-215)
  200| def is_xauusd_m15_request(filepath: str | Path, instrument: str = "") -> bool:
  201|     """True when the load request is for XAUUSD M15 OHLCV (any physical path)."""
  202|     name = Path(filepath).name.upper()
  203|     inst = (instrument or "").upper().replace("/", "").replace("_", "")
  204|     if name.startswith("XAUUSD_M15") or name == "XAUUSD_M15.CSV":
  205|         return True
  206|     # instrument XAUUSD + M15 in filename (or GOLD broker alias + M15)
  207|     if inst in ("XAUUSD", "XAUUSDM15", "GOLD", "XAUUSD.M15") and "M15" in name:
  208|         return True
  209|     if inst == "XAUUSD" and name.endswith(".CSV"):
  210|         # Reject non-M15 XAUUSD files here only when clearly another TF
  211|         if any(tf in name for tf in ("_M5", "_H1", "_H4", "_M1", "_D1")):
  212|             return False
  213|         if "M15" in name:
  214|             return True
  215|     return False

### data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  (src/data_ingestion/xauusd_phase1_candidate.py:246-262)
  246| def guard_xauusd_csv_path(
  247|     filepath: str | Path,
  248|     instrument: str = "",
  249|     *,
  250|     repo_root: Optional[Path] = None,
  251| ) -> str:
  252|     """For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
  253| 
  254|     For all other loads: return *filepath* unchanged.
  255|     Fail closed if XAUUSD M15 is requested but the frozen candidate drifts.
  256|     """
  257|     if not is_xauusd_m15_request(filepath, instrument):
  258|         return str(filepath)
  259|     resolved = resolve_xauusd_m15_csv(
  260|         filepath, instrument=instrument or "XAUUSD", repo_root=repo_root, verify=True
  261|     )
  262|     return str(resolved)

### data_ingestion.xauusd_phase1_candidate:resolve_xauusd_m15_csv  (src/data_ingestion/xauusd_phase1_candidate.py:218-243)
  218| def resolve_xauusd_m15_csv(
  219|     filepath: str | Path = "",
  220|     *,
  221|     instrument: str = "",
  222|     repo_root: Optional[Path] = None,
  223|     verify: bool = True,
  224| ) -> Path:
  225|     """Return the only allowed XAUUSD M15 path after fail-closed verification.
  226| 
  227|     If *filepath* / *instrument* is not an XAUUSD M15 request, raises
  228|     ``Phase1CandidateError`` when called for forced resolve; use
  229|     ``guard_xauusd_csv_path`` for pass-through of non-XAUUSD loads.
  230| 
  231|     Does **not** grant AUTHORITATIVE / VALIDATED / APPROVED / ECONOMICALLY_ADMISSIBLE.
  232|     """
  233|     root = repo_root or _REPO_ROOT
  234|     if filepath and not is_xauusd_m15_request(filepath, instrument):
  235|         # allow explicit call with empty path + instrument=XAUUSD
  236|         if not (instrument or "").upper().startswith("XAU"):
  237|             raise Phase1CandidateError(
  238|                 f"resolve_xauusd_m15_csv called for non-XAUUSD-M15 request: "
  239|                 f"path={filepath!r} instrument={instrument!r}"
  240|             )
  241|     if verify:
  242|         require_phase1_frozen_candidate(repo_root=root)
  243|     return (root / PHASE1_PHYSICAL_PATH).resolve()
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:require_phase1_frozen_candidate  src/data_ingestion/xauusd_phase1_candidate.py:179  `def require_phase1_frozen_candidate(`  - Load + verify; return binding. Fail closed on any drift.
TRIVIAL (omitted, <= 4 lines): _posix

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


============================== PACKET B-0027 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0027 (tier B) - root data_ingestion.corpus_store:corpus_sha256
- Intended behaviour (spec):
  [data_ingestion.dataset_integrity] (authority: src/data_ingestion/dataset_integrity.py module docstring; F-039)
  - Whole-dataset SEQUENCE integrity: path consistency ({symbol}_{timeframe}.csv under a canonical root), duplicate timestamps, strictly increasing order, no future timestamps, MODAL inter-bar delta == timeframe (mode, not mean), missing-candle THRESHOLD gate.
  - Small gaps are reported (not raised); large corruption (missing > max_missing_pct, single gap > max_single_gap_candles, gap span > max_gap_span_minutes) raises DatasetIntegrityError.
  - ohlcv_schema owns single-ROW correctness; this module owns whole-SEQUENCE correctness. HARD violations raise DatasetIntegrityError; a fingerprint report is written per file.
  - validate_dataset is a pre-flight gate NOT run by every CandleLoader.stream() consumer (F-039).
  [data_ingestion.corpus_store] (authority: src/data_ingestion/corpus_store.py module docstring; docs/governance/CORPUS_AUTHORITY.md (FROZEN v1.0.0); F-119, F-120)
  - "One admitted artifact, projections are functions": the admitted CSV (via corpus_gate.admit_corpus) is the sole L0 identity anchor; the Parquet payload is a disposable read-cache, never a second admitted corpus.
  - Every read re-verifies the cache manifest against the CSV sha256 (size+mtime+sha256) before serving a single candle; FRESH/STALE/ABSENT/UNAVAILABLE freshness contract; pyarrow import is optional.
  - The CSV is parsed via dataset_integrity._stream_candles (the SAME parser validate_dataset used), so the cache is what was validated.
  - Corpus identity is derived from the bytes consumed (dataset_id / sha256:<hex>); load() -> AdmittedCorpus normalizes the configured clock to canonical UTC exactly once and keeps source_timestamp for audit (F-119, F-120).
  [data_ingestion.ohlcv_schema] (authority: src/data_ingestion/ohlcv_schema.py module docstring)
  - Single source of truth for the historical-data column contract: six mandatory fields, no defaults, no auto-generation, no column substitution, no zero/one-fill.
  - Missing column, or NaN / non-numeric / negative volume / inconsistent high-low values, is a schema violation and must fail fast.
  - Three phases: PRESENCE (six columns exist), INTEGRITY (no NaN, volume >= 0, high/low consistent), PROVENANCE (require_reviewed_clock).
  - parse_ohlcv_timestamp accepts only OHLCV_DATE_FORMATS (the %d/%m/%Y %H:%M entry is day-first); an unparseable timestamp is a schema violation.
  [data_ingestion.dataset_registry] (authority: src/data_ingestion/dataset_registry.py module docstring)
  - Dataset Identity is the authority: one canonical admitted artifact per bound dataset; coarser frames are direct ParentCandleBuilder projections.
  - Bound XAUUSD M15 loads reuse xauusd_phase1_candidate for hash/range; unbound instruments are path-passthrough (R3 v1 scope).
  - Native HTF CSVs listed as FORENSIC on a bound dataset cannot enter CandleLoader as a corpus.
  - Grants no APPROVED / AUTHORITATIVE / ECONOMICALLY_ADMISSIBLE status and does not close OHLCV.
  [data_ingestion.xauusd_phase1_candidate] (authority: src/data_ingestion/xauusd_phase1_candidate.py module docstring; docs/governance/xauusd_m15_phase1_frozen_candidate.json)
  - Fail-closed identity verification of the frozen XAUUSD M15 Phase-1 candidate; scope freeze only (not AUTHORITATIVE / VALIDATED / ECONOMICALLY_ADMISSIBLE).
  - Drift of path, hash, row count or time range versus the frozen JSON is a hard failure; Phase-1 validation paths must call require_phase1_frozen_candidate / verify_phase1_frozen_candidate before treating bytes as the candidate.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): require_phase1_frozen_candidate -> load_binding -> verify_phase1_frozen_candidate -> parse_ohlcv_timestamp -> _is_forensic_request [i] -> _declared_aliases [i] -> validate_dataset [i] -> _cfg
- Called from: charts.chart_api:_integrity_cached, data_ingestion.corpus_gate:admit_corpus, data_ingestion.corpus_store:load, data_ingestion.dataset_integrity:_scan, data_ingestion.dataset_integrity:_stream_candles
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.xauusd_phase1_candidate:require_phase1_frozen_candidate  (src/data_ingestion/xauusd_phase1_candidate.py:179-186)
  179| def require_phase1_frozen_candidate(
  180|     *,
  181|     repo_root: Optional[Path] = None,
  182| ) -> Phase1CandidateBinding:
  183|     """Load + verify; return binding. Fail closed on any drift."""
  184|     b = load_binding()
  185|     verify_phase1_frozen_candidate(repo_root=repo_root, binding=b)
  186|     return b

### data_ingestion.xauusd_phase1_candidate:load_binding  (src/data_ingestion/xauusd_phase1_candidate.py:64-83)
   64| def load_binding(path: Optional[Path] = None) -> Phase1CandidateBinding:
   65|     p = path or BINDING_PATH
   66|     if not p.is_file():
   67|         raise Phase1CandidateError(f"Phase-1 binding missing: {p}")
   68|     raw = json.loads(p.read_text(encoding="utf-8"))
   69|     if raw.get("status") != PHASE1_STATUS:
   70|         raise Phase1CandidateError(
   71|             f"binding status {raw.get('status')!r} != {PHASE1_STATUS!r}"
   72|         )
   73|     tr = raw["allowed_time_range"]
   74|     return Phase1CandidateBinding(
   75|         binding_id=str(raw["binding_id"]),
   76|         status=str(raw["status"]),
   77|         physical_path=Path(raw["physical_path"]),
   78|         content_hash_sha256=str(raw["content_hash_sha256"]),
   79|         rows=int(raw["rows"]),
   80|         start=datetime.fromisoformat(tr["start"]),
   81|         end=datetime.fromisoformat(tr["end"]),
   82|         explicitly_not=tuple(raw.get("explicitly_not") or ()),
   83|     )

### data_ingestion.xauusd_phase1_candidate:verify_phase1_frozen_candidate  (src/data_ingestion/xauusd_phase1_candidate.py:86-176)
   86| def verify_phase1_frozen_candidate(
   87|     *,
   88|     repo_root: Optional[Path] = None,
   89|     binding: Optional[Phase1CandidateBinding] = None,
   90| ) -> dict:
   91|     """Verify on-disk bytes match the frozen candidate binding.
   92| 
   93|     Returns a report dict on success. Raises Phase1CandidateError on any mismatch.
   94|     """
   95|     root = repo_root or _REPO_ROOT
   96|     b = binding or load_binding()
   97|     if b.status != PHASE1_STATUS:
   98|         raise Phase1CandidateError(f"illegal status for Phase-1 use: {b.status}")
   99|     required_bans = {"AUTHORITATIVE", "VALIDATED", "ECONOMICALLY_ADMISSIBLE", "APPROVED"}
  100|     missing_bans = required_bans - set(b.explicitly_not)
  101|     if missing_bans:
  102|         raise Phase1CandidateError(
  103|             f"binding must explicitly ban authority labels; missing {sorted(missing_bans)}"
  104|         )
  105|     # constants parity
  106|     if b.content_hash_sha256 != PHASE1_SHA256:
  107|         raise Phase1CandidateError(
  108|             f"binding hash {b.content_hash_sha256[:16]}.. != module constant"
  109|         )
  110|     if b.rows != PHASE1_ROWS or b.start != PHASE1_START or b.end != PHASE1_END:
  111|         raise Phase1CandidateError("binding range/rows disagree with module constants")
  112|     if b.physical_path != PHASE1_PHYSICAL_PATH:
  113|         raise Phase1CandidateError(
  114|             f"binding path {b.physical_path} != {PHASE1_PHYSICAL_PATH}"
  115|         )
  116| 
  117|     path = root / b.physical_path
  118|     if not path.is_file():
  119|         raise Phase1CandidateError(f"candidate file missing: {path}")
  120| 
  121|     digest = _sha256_file(path)
  122|     if digest != b.content_hash_sha256:
  123|         raise Phase1CandidateError(
  124|             f"content hash drift on {b.physical_path}: "
  125|             f"expected {b.content_hash_sha256[:16]}.. got {digest[:16]}.. "
  126|             "(another file/extension silently entered — fail closed)"
  127|         )
  128| 
  129|     n = 0
  130|     first: Optional[datetime] = None
  131|     last: Optional[datetime] = None
  132|     after_end = 0
  133|     before_start = 0
  134|     with open(path, "r", encoding="utf-8", newline="") as f:
  135|         header = f.readline()
  136|         if not header:
  137|             raise Phase1CandidateError("empty candidate file")
  138|         for line in f:
  139|             line = line.strip()
  140|             if not line:
  141|                 continue
  142|             n += 1
  143|             ts = parse_ohlcv_timestamp(line.split(",")[0])
  144|             if first is None:
  145|                 first = ts
  146|             last = ts
  147|             if ts > b.end:
  148|                 after_end += 1
  149|             if ts < b.start:
  150|                 before_start += 1
  151| 
  152|     if n != b.rows:
  153|         raise Phase1CandidateError(f"row count {n} != bound {b.rows}")
  154|     if first != b.start:
  155|         raise Phase1CandidateError(f"first ts {first} != bound start {b.start}")
  156|     if last != b.end:
  157|         raise Phase1CandidateError(f"last ts {last} != bound end {b.end}")
  158|     if after_end:
  159|         raise Phase1CandidateError(
  160|             f"{after_end} timestamps after policy end {b.end.isoformat()} — fail closed"
  161|         )
  162|     if before_start:
  163|         raise Phase1CandidateError(
  164|             f"{before_start} timestamps before policy start {b.start.isoformat()}"
  165|         )
  166| 
  167|     return {
  168|         "ok": True,
  169|         "status": b.status,
  170|         "physical_path": str(b.physical_path).replace("\\", "/"),
  171|         "content_hash_sha256": digest,
  172|         "rows": n,
  173|         "first_timestamp": first.isoformat(sep="T") if first else None,
  174|         "last_timestamp": last.isoformat(sep="T") if last else None,
  175|         "authority_labels_forbidden": list(b.explicitly_not),
  176|     }

### data_ingestion.ohlcv_schema:parse_ohlcv_timestamp  (src/data_ingestion/ohlcv_schema.py:182-191)
  182| def parse_ohlcv_timestamp(raw: str) -> datetime:
  183|     """Parse a raw timestamp string against the canonical formats. Raises
  184|     ValueError if none match (an invalid/unparseable timestamp is a schema
  185|     violation — e.g. ``32-15-2025``)."""
  186|     for fmt in OHLCV_DATE_FORMATS:
  187|         try:
  188|             return datetime.strptime(raw.strip(), fmt)
  189|         except ValueError:
  190|             continue
  191|     raise ValueError(f"Cannot parse timestamp: '{raw}'")

### data_ingestion.dataset_registry:_is_forensic_request  (src/data_ingestion/dataset_registry.py:306-317)
  306| def _is_forensic_request(filepath: str | Path, instrument: str, rec: dict, repo_root: Path) -> bool:
  307|     rel = _rel_posix(filepath, repo_root)
  308|     forensic = {_posix(p) for p in rec.get("forensic_paths") or []}
  309|     if rel in forensic:
  310|         return True
  311|     name = Path(filepath).name.upper()
  312|     inst = (instrument or rec.get("symbol") or "").upper()
  313|     if inst != rec["symbol"].upper():
  314|         return False
  315|     if is_xauusd_m15_request(filepath, instrument):
  316|         return False
  317|     return any(tok in name for tok in _NATIVE_TF_TOKENS)

### data_ingestion.dataset_integrity:validate_dataset  (src/data_ingestion/dataset_integrity.py:291-492)
  291| def validate_dataset(
  292|     filepath: str,
  293|     *,
  294|     instrument: Optional[str] = None,
  295|     bar_minutes: Optional[int] = None,
  296|     now: Optional[datetime] = None,
  297|     write_report: bool = True,
  298|     raise_on_fail: bool = True,
  299|     cfg_override: Optional[dict] = None,
  300| ) -> dict:
  301|     """
  302|     Pre-flight whole-sequence integrity gate for one historical OHLCV file.
  303| 
  304|     Streams the file's timestamps in a single O(n) pass (fail-early on the first
  305|     structural violation), then runs modal-delta + gap analysis. Writes a
  306|     fingerprint report and — unless `raise_on_fail=False` (P0 recon mode) —
  307|     raises `DatasetIntegrityError` on any HARD violation.
  308| 
  309|     `cfg_override` (default None ⇒ byte-identical to the loaded config) shallow-merges over
  310|     the `dataset_integrity` section — used by the STRICT fetch gate to pass the
  311|     zero-tolerance `strict_fetch` thresholds without touching the production defaults the
  312|     backtest path relies on.
  313| 
  314|     Returns the report dict either way.
  315|     """
  316|     cfg = _cfg()
  317|     if cfg_override:
  318|         cfg = {**cfg, **cfg_override}
  319|     path = Path(filepath)
  320|     now = now or _utcnow_naive()
  321| 
  322|     report = _empty_report(filepath, instrument)
  323|     hard: list[str] = []      # structural → severity FATAL
  324|     threshold: list[str] = [] # missing-candle threshold breach → severity ERROR
  325|     warnings: list[str] = []
  326| 
  327|     # ── resolve symbol / timeframe / bar size / market class ───────────────────
  328|     symbol, tf = _parse_symbol_tf(path)
  329|     if bar_minutes is None:
  330|         bar_minutes = _TF_MINUTES.get((tf or "").upper()) or int(
  331|             _require(cfg, "default_bar_minutes")
  332|         )
  333|     sc = _session_calendar(cfg)
  334|     # Normalize the (reviewed) holiday list to a set once → O(1) membership across the
  335|     # whole-grid tradable-slot count (parity: empty list ⇒ empty set ⇒ no behavior change).
  336|     sc = {**sc, "holidays": set(sc["holidays"]),
  337|           "_known_gaps": _parse_known_gaps(sc["known_gaps"], symbol)}
  338|     market = classify_market(symbol, cfg)
  339|     report["timeframe"] = tf
  340|     report["market_type"] = market.value
  341|     report["modal_delta_minutes"] = None
  342| 
  343|     # ── 1. path consistency ────────────────────────────────────────────────────
  344|     if bool(_require(cfg, "enforce_path_consistency")):
  345|         roots = [str(r) for r in _require(cfg, "canonical_data_roots")]
  346|         pattern = str(_require(cfg, "path_pattern"))
  347|         hard.extend(_check_path_consistency(path, symbol, tf, instrument, roots, pattern))
  348| 
  349|     # ── 2-4. single streaming pass (dup / order / future) ──────────────────────
  350|     n = 0
  351|     first_ts: Optional[datetime] = None
  352|     last_ts: Optional[datetime] = None
  353|     duplicates = 0
  354|     deltas: list[int] = []
  355|     gap_intervals: list[tuple[datetime, datetime]] = []
  356|     fut_tol = int(_require(cfg, "future_ts_tolerance_minutes"))
  357|     fut_cutoff = now + timedelta(minutes=fut_tol)
  358|     seen: set = set()
  359|     prev: Optional[datetime] = None
  360|     early_break = False
  361|     volumes: list[float] = []
  362|     ranges_pct: list[float] = []
  363|     closes: list[float] = []
  364|     all_ts: list[datetime] = []   # for autoderive weekly-mask (tradability_mode=autoderive)
  365| 
  366|     try:
  367|         for line_num, ts, o, h, l, c, v in _stream_candles(path):
  368|             n += 1
  369|             if first_ts is None:
  370|                 first_ts = ts
  371|             volumes.append(v)
  372|             closes.append(c)
  373|             ranges_pct.append((h - l) / c if c else 0.0)
  374|             all_ts.append(ts)
  375|             if ts in seen:
  376|                 duplicates += 1
  377|                 hard.append(f"duplicate timestamp {ts.isoformat()} at line {line_num}")
  378|                 early_break = True
  379|                 break
  380|             if prev is not None and ts < prev:
  381|                 hard.append(
  382|                     f"out-of-order timestamp {ts.isoformat()} < {prev.isoformat()} "
  383|                     f"at line {line_num}"
  384|                 )
  385|                 early_break = True
  386|                 break
  387|             if ts > fut_cutoff:
  388|                 hard.append(
  389|                     f"future timestamp {ts.isoformat()} > now {now.isoformat()} "
  390|                     f"at line {line_num}"
  391|                 )
  392|                 early_break = True
  393|                 break
  394|             if prev is not None:
  395|                 delta = int((ts - prev).total_seconds() // 60)
  396|                 deltas.append(delta)
  397|                 if delta > bar_minutes:
  398|                     gap_intervals.append((prev, ts))
  399|             seen.add(ts)
  400|             prev = ts
  401|             last_ts = ts
  402|     except (ValueError, OSError) as exc:
  403|         # Unparseable timestamp / header / IO — structural failure.
  404|         hard.append(f"read error: {exc}")
  405|         early_break = True
  406| 
  407|     report["rows"] = n
  408|     report["first_timestamp"] = first_ts.isoformat() if first_ts else None
  409|     report["last_timestamp"] = last_ts.isoformat() if last_ts else None
  410|     report["duplicates"] = duplicates
  411| 
  412|     # ── 5. timeframe consistency (modal delta) ─────────────────────────────────
  413|     if deltas and not early_break:
  414|         modal = statistics.mode(deltas)
  415|         report["modal_delta_minutes"] = modal
  416|         if modal != bar_minutes:
  417|             hard.append(
  418|                 f"timeframe mismatch: modal inter-bar delta {modal} min "
  419|                 f"!= expected {bar_minutes} min ({tf})"
  420|             )
  421| 
  422|     # ── autoderive: learn the provider's tradable weekly mask from the data itself ─
  423|     if cfg.get("tradability_mode") == "autoderive" and all_ts and not early_break:
  424|         from data_ingestion.session_autoderive import derive_weekly_mask
  425|         mask = derive_weekly_mask(
  426|             all_ts, presence_min=float(require(
  427|                 cfg, "autoderive_presence_min",
  428|                 section_name="dataset_integrity", consumer="validate_dataset",
  429|             )))
  430|         sc = {**sc, "_weekly_mask": mask}
  431|         report["tradability_mode"] = "autoderive"
  432|         report["autoderive_mask_slots"] = len(mask)
  433| 
  434|     # ── 6. missing candles (session-aware THRESHOLD gate) ──────────────────────
  435|     if first_ts and last_ts and not early_break and bar_minutes > 0:
  436|         miss = _analyze_gaps(
  437|             first_ts, last_ts, n, gap_intervals, bar_minutes, market, sc, cfg
  438|         )
  439|         report["missing_pct"] = miss["missing_pct"]
  440|         report["largest_gap_candles"] = miss["largest_gap_candles"]
  441|         report["largest_gap_span_minutes"] = miss["largest_gap_span_minutes"]
  442|         threshold.extend(miss["hard"])
  443|         warnings.extend(miss["warnings"])
  444|     else:
  445|         report["missing_pct"] = 0.0
  446|         report["largest_gap_candles"] = 0
  447|         report["largest_gap_span_minutes"] = 0
  448| 
  449|     # ── stats baseline (observability only — no check reads these this pass) ───
  450|     report["stats"] = _build_stats(
  451|         volumes, ranges_pct, closes, report.get("modal_delta_minutes")
  452|     )
  453| 
  454|     # ── decision / severity ────────────────────────────────────────────────────
  455|     all_hard = hard + threshold
  456|     report["hard_failures"] = all_hard
  457|     report["warnings"] = warnings
  458|     if all_hard:
  459|         report["decision"] = DatasetDecision.REJECT.value
  460|     elif warnings:
  461|         report["decision"] = DatasetDecision.WARN.value
  462|     else:
  463|         report["decision"] = DatasetDecision.APPROVE.value
  464|     if hard:
  465|         report["severity"] = "FATAL"
  466|     elif threshold:
  467|         report["severity"] = "ERROR"
  468|     elif warnings:
  469|         report["severity"] = "WARN"
  470|     else:
  471|         report["severity"] = "INFO"
  472| 
  473|     # ── reproducibility hashes + fingerprint write ─────────────────────────────
  474|     report["file_hash"] = _sha256_file(path)
  475|     report["config_hash"] = _active_config_hash()
  476|     report["schema_hash"] = _schema_hash()
  477|     _write_fp = require_all(
  478|         cfg, ["write_fingerprint_report"],
  479|         section_name="dataset_integrity", consumer="validate_dataset",
  480|     )
  481|     if write_report and bool(_write_fp["write_fingerprint_report"]):
  482|         _write_fingerprint(report, symbol, tf)
  483| 
  484|     if all_hard:
  485|         logger.warning("Dataset integrity REJECT for %s: %s", filepath, "; ".join(all_hard))
  486|         if raise_on_fail:
  487|             raise DatasetIntegrityError(f"{filepath}: " + "; ".join(all_hard))
  488|     elif warnings:
  489|         logger.info("Dataset integrity APPROVE (with warnings) for %s: %s",
  490|                     filepath, "; ".join(warnings))
  491| 
  492|     return report

### data_ingestion.dataset_integrity:_cfg  (src/data_ingestion/dataset_integrity.py:256-265)
  256| def _cfg() -> dict:
  257|     from config_layer.production_config import get_prod_section
  258| 
  259|     cfg = get_prod_section("dataset_integrity")
  260|     if not cfg:
  261|         raise RuntimeError(
  262|             "dataset_integrity section missing from the active production config. "
  263|             "Add it to configs/production/<ACTIVE_VERSION>.json."
  264|         )
  265|     return cfg
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:_sha256_file  src/data_ingestion/xauusd_phase1_candidate.py:56  `def _sha256_file(path: Path) -> str:`
- data_ingestion.dataset_registry:_rel_posix  src/data_ingestion/dataset_registry.py:68  `def _rel_posix(path: Path | str, repo_root: Path) -> str:`
- data_ingestion.dataset_registry:_posix  src/data_ingestion/dataset_registry.py:64  `def _posix(path: Path | str) -> str:`
- data_ingestion.xauusd_phase1_candidate:is_xauusd_m15_request  src/data_ingestion/xauusd_phase1_candidate.py:200  `def is_xauusd_m15_request(filepath: str | Path, instrument: str = "") -> bool:`  - True when the load request is for XAUUSD M15 OHLCV (any physical path).
- data_ingestion.dataset_registry:load_bound_datasets  src/data_ingestion/dataset_registry.py:238  `def load_bound_datasets(*, repo_root: Optional[Path] = None) -> dict[str, dict]:`
- data_ingestion.dataset_integrity:_utcnow_naive  src/data_ingestion/dataset_integrity.py:64  `def _utcnow_naive() -> datetime:`  - Naive UTC 'now' (parsed CSV timestamps are tz-naive, assumed UTC).
- data_ingestion.dataset_integrity:_empty_report  src/data_ingestion/dataset_integrity.py:278  `def _empty_report(filepath: str, instrument: Optional[str]) -> dict:`
- data_ingestion.dataset_integrity:_parse_symbol_tf  src/data_ingestion/dataset_integrity.py:496  `def _parse_symbol_tf(path: Path) -> tuple[Optional[str], Optional[str]]:`  - `BTCUSDT_M15.csv` → ("BTCUSDT", "M15"). Last underscore splits symbol/tf.
- data_ingestion.dataset_integrity:_require  src/data_ingestion/dataset_integrity.py:268  `def _require(cfg: dict, key: str) -> object:`
- data_ingestion.dataset_integrity:_session_calendar  src/data_ingestion/dataset_integrity.py:126  `def _session_calendar(cfg: dict) -> dict:`  - Required session_calendar block. Missing keys fail closed.
- data_ingestion.dataset_integrity:_parse_known_gaps  src/data_ingestion/dataset_integrity.py:153  `def _parse_known_gaps(entries, symbol: Optional[str]) -> list:`  - Parse `session_calendar.known_gaps` entries applicable to `symbol` into (lo, hi) naive-UTC
- data_ingestion.dataset_integrity:classify_market  src/data_ingestion/dataset_integrity.py:142  `def classify_market(symbol: Optional[str], cfg: dict) -> MarketType:`  - Classify by symbol: a stablecoin-quoted pair (…USDT/USDC/BUSD) is 24x7
TRIVIAL (omitted, <= 4 lines): _declared_aliases

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
data_ingestion.ohlcv_schema.DatasetIntegrityError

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

