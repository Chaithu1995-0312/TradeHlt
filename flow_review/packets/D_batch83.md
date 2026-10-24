EPIC-86 TIER D batch 83 (wave D3): 11 flows, ~1491 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0264 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0264 (tier D) - root scripts.data.split_bnb_excel:split_csv_to_excel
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): split_csv_to_excel
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.split_bnb_excel:split_csv_to_excel  (scripts/data/split_bnb_excel.py:5-36)
    5| def split_csv_to_excel(file_path, num_sheets=5):
    6|     # 1. Read Data
    7|     df = pd.read_csv(file_path)
    8|     
    9|     # 2. Determine start and end dates for filename
   10|     # Assuming 'timestamp' column exists based on previous check
   11|     start_date = pd.to_datetime(df['timestamp'].iloc[0]).strftime('%Y%m%d')
   12|     end_date = pd.to_datetime(df['timestamp'].iloc[-1]).strftime('%Y%m%d')
   13|     coin_name = os.path.basename(file_path).split('_')[0]
   14|     
   15|     output_filename = f"{coin_name}_{start_date}_{end_date}.xlsx"
   16|     output_path = os.path.join(os.path.dirname(file_path), output_filename)
   17|     
   18|     # 3. Split data into chunks
   19|     rows_per_sheet = math.ceil(len(df) / num_sheets)
   20|     
   21|     print(f"Total rows: {len(df)}")
   22|     print(f"Rows per sheet: {rows_per_sheet}")
   23|     print(f"Exporting to: {output_path}")
   24|     
   25|     # 4. Create Excel file with 5 sheets
   26|     with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
   27|         for i in range(num_sheets):
   28|             start_idx = i * rows_per_sheet
   29|             end_idx = min((i + 1) * rows_per_sheet, len(df))
   30|             
   31|             chunk = df.iloc[start_idx:end_idx]
   32|             sheet_name = f"Part_{i+1}"
   33|             chunk.to_excel(writer, sheet_name=sheet_name, index=False)
   34|             print(f"Wrote {len(chunk)} rows to {sheet_name}")
   35| 
   36|     print("Successfully completed split.")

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


============================== PACKET D-0265 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0265 (tier D) - root scripts.data.unified_data_builder:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> setup_logging -> validate_existing -> run_batch -> build_instrument -> detect_source
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.unified_data_builder:main  (scripts/data/unified_data_builder.py:531-605)
  531| def main() -> None:
  532|     ap = argparse.ArgumentParser(
  533|         description="CRT Engine — Unified Batch M1->M15 Data Builder",
  534|         formatter_class=argparse.RawDescriptionHelpFormatter,
  535|         epilog="""
  536| Examples:
  537|   python unified_data_builder.py                      # build all configured instruments
  538|   python unified_data_builder.py GBPUSD BTCUSDT       # build specific instruments
  539|   python unified_data_builder.py --validate-only      # validate existing M15 files
  540|   python unified_data_builder.py --dry-run            # preview without writing
  541|   python unified_data_builder.py BTCUSDT -v           # verbose (debug) logging
  542| 
  543| Configured instruments:
  544| """
  545|         + "\n".join(
  546|             f"  {k:<12} {v.get('source','auto'):<10} {v.get('pattern','')}"
  547|             for k, v in INSTRUMENT_CONFIG.items()
  548|         )
  549|     )
  550| 
  551|     ap.add_argument(
  552|         "instruments", nargs="*",
  553|         help="Instruments to build (default: all in INSTRUMENT_CONFIG)",
  554|     )
  555|     ap.add_argument(
  556|         "--data-dir", default="data",
  557|         help="Directory where raw M1 CSVs live (default: data/)",
  558|     )
  559|     ap.add_argument(
  560|         "--output-dir", default="data",
  561|         help="Directory to write M15 CSVs (default: data/)",
  562|     )
  563|     ap.add_argument(
  564|         "--validate-only", action="store_true",
  565|         help="Only validate existing *_M15*.csv files, no building",
  566|     )
  567|     ap.add_argument(
  568|         "--dry-run", action="store_true",
  569|         help="Resolve patterns and report counts, do not write output",
  570|     )
  571|     ap.add_argument(
  572|         "--verbose", "-v", action="store_true",
  573|         help="Enable DEBUG-level logging",
  574|     )
  575| 
  576|     args = ap.parse_args()
  577|     log  = setup_logging(verbose=args.verbose)
  578| 
  579|     if args.validate_only:
  580|         validate_existing(args.data_dir, log=log)
  581|         return
  582| 
  583|     instruments = args.instruments if args.instruments else list(INSTRUMENT_CONFIG.keys())
  584| 
  585|     unknown = [i for i in instruments if i not in INSTRUMENT_CONFIG]
  586|     if unknown:
  587|         log.warning("Unknown instruments (not in INSTRUMENT_CONFIG): %s — skipping", unknown)
  588|         instruments = [i for i in instruments if i in INSTRUMENT_CONFIG]
  589| 
  590|     if not instruments:
  591|         log.error("No valid instruments to process. Exiting.")
  592|         sys.exit(1)
  593| 
  594|     results = run_batch(
  595|         instruments=instruments,
  596|         data_dir=args.data_dir,
  597|         output_dir=args.output_dir,
  598|         dry_run=args.dry_run,
  599|         log=log,
  600|     )
  601| 
  602|     # Non-zero exit if any instrument errored
  603|     errors = [r for r in results if r["status"] == "ERROR"]
  604|     if errors:
  605|         sys.exit(1)

### scripts.data.unified_data_builder:setup_logging  (scripts/data/unified_data_builder.py:141-148)
  141| def setup_logging(verbose: bool = False) -> logging.Logger:
  142|     level = logging.DEBUG if verbose else logging.INFO
  143|     logging.basicConfig(
  144|         format="%(asctime)s  %(levelname)-8s  %(message)s",
  145|         datefmt="%H:%M:%S",
  146|         level=level,
  147|     )
  148|     return logging.getLogger("unified_builder")

### scripts.data.unified_data_builder:validate_existing  (scripts/data/unified_data_builder.py:406-439)
  406| def validate_existing(data_dir: str = "data", log: Optional[logging.Logger] = None) -> None:
  407|     """Scan data dir for *_M15*.csv files and print a validation report."""
  408|     if log is None:
  409|         log = logging.getLogger("unified_builder")
  410| 
  411|     files = sorted(Path(data_dir).glob("*_M15*.csv"))
  412|     if not files:
  413|         log.warning("No *_M15*.csv files found in %s/", data_dir)
  414|         return
  415| 
  416|     print(f"\n{'='*65}")
  417|     print(f"  EXISTING M15 DATASET VALIDATION REPORT")
  418|     print(f"{'='*65}")
  419| 
  420|     for f in files:
  421|         try:
  422|             rows = parse_standard(str(f))
  423|         except Exception as exc:
  424|             print(f"\n  ERROR  {f.name}  ->  {exc}")
  425|             continue
  426|         instr = f.stem.replace("_M15_real", "").replace("_M15", "").replace("_real", "")
  427|         stats = validate(rows, instr)
  428|         flag = "OK " if stats["status"] == "OK" else "WRN"
  429|         print(f"\n  [{flag}] {instr}  ({f.name})")
  430|         print(f"    Bars:          {stats['total_bars']:>8,}")
  431|         print(f"    Date range:    {stats['date_from'][:10]} -> {stats['date_to'][:10]}")
  432|         print(f"    Calendar days: {stats['calendar_days']:>8,}")
  433|         if stats["issues"]:
  434|             for issue in stats["issues"]:
  435|                 print(f"    WARN  {issue}")
  436|         else:
  437|             print(f"    Issues:        None")
  438| 
  439|     print(f"\n{'='*65}\n")

### scripts.data.unified_data_builder:run_batch  (scripts/data/unified_data_builder.py:446-524)
  446| def run_batch(
  447|     instruments: list[str],
  448|     data_dir:    str  = "data",
  449|     output_dir:  str  = "data",
  450|     dry_run:     bool = False,
  451|     log:         Optional[logging.Logger] = None,
  452| ) -> list[dict]:
  453|     """Run the full pipeline for the given list of instruments."""
  454|     if log is None:
  455|         log = logging.getLogger("unified_builder")
  456| 
  457|     results: list[dict] = []
  458| 
  459|     print(f"\n{'='*65}")
  460|     print(f"  UNIFIED DATA BUILDER  {'[DRY RUN]' if dry_run else ''}")
  461|     print(f"  Instruments: {', '.join(instruments)}")
  462|     print(f"  Output dir:  {output_dir}/")
  463|     print(f"{'='*65}\n")
  464| 
  465|     for instrument in instruments:
  466|         config = INSTRUMENT_CONFIG.get(instrument)
  467|         if config is None:
  468|             log.error("%-10s  Not found in INSTRUMENT_CONFIG — skipping", instrument)
  469|             results.append({
  470|                 "instrument": instrument, "status": "ERROR",
  471|                 "m1_rows_parsed": 0, "m15_candles": 0,
  472|                 "output_path": None,
  473|                 "errors": ["Not in INSTRUMENT_CONFIG"],
  474|                 "elapsed_s": 0,
  475|             })
  476|             continue
  477| 
  478|         print(f"  -- {instrument}  ({config.get('note','')})")
  479|         result = build_instrument(
  480|             instrument=instrument,
  481|             config=config,
  482|             data_dir=data_dir,
  483|             output_dir=output_dir,
  484|             dry_run=dry_run,
  485|             log=log,
  486|         )
  487|         results.append(result)
  488|         print()
  489| 
  490|     # ── Summary table ────────────────────────────────────────────────────────
  491|     print(f"{'='*65}")
  492|     print(f"  BUILD SUMMARY")
  493|     print(f"{'='*65}")
  494|     header = f"  {'Instrument':<12} {'Status':<10} {'M1 Bars':>10} {'M15 Bars':>10} {'Secs':>6}  Output"
  495|     print(header)
  496|     print(f"  {'-'*61}")
  497| 
  498|     ok_count  = 0
  499|     err_count = 0
  500| 
  501|     for r in results:
  502|         instr  = r["instrument"]
  503|         status = r["status"]
  504|         m1     = r.get("m1_rows_parsed", 0)
  505|         m15    = r.get("m15_candles", 0)
  506|         secs   = r.get("elapsed_s", 0)
  507|         out    = Path(r["output_path"]).name if r.get("output_path") else "—"
  508|         flag   = "OK " if status == "OK" else ("WRN" if status == "WARNING" else "ERR")
  509| 
  510|         print(f"  [{flag}] {instr:<10} {status:<10} {m1:>10,} {m15:>10,} {secs:>5.1f}s  {out}")
  511| 
  512|         if status in ("OK", "WARNING"):
  513|             ok_count += 1
  514|         else:
  515|             err_count += 1
  516| 
  517|         for e in r.get("errors", []):
  518|             print(f"         -> {e}")
  519| 
  520|     print(f"  {'-'*61}")
  521|     print(f"  Built: {ok_count}   Errors: {err_count}   Total: {len(results)}")
  522|     print(f"{'='*65}\n")
  523| 
  524|     return results

### scripts.data.unified_data_builder:build_instrument  (scripts/data/unified_data_builder.py:208-399)
  208| def build_instrument(
  209|     instrument: str,
  210|     config:     dict,
  211|     data_dir:   str  = "data",
  212|     output_dir: str  = "data",
  213|     dry_run:    bool = False,
  214|     log:        Optional[logging.Logger] = None,
  215| ) -> dict:
  216|     """
  217|     Build M15 CSV for a single instrument.
  218| 
  219|     Returns result dict with keys:
  220|       instrument, status, files_found, files_loaded, files_skipped,
  221|       m1_rows_parsed, m1_rows_dropped, m15_candles,
  222|       output_path, validation, errors, elapsed_s
  223|     """
  224|     if log is None:
  225|         log = logging.getLogger("unified_builder")
  226| 
  227|     result: dict = {
  228|         "instrument":      instrument,
  229|         "status":          "ERROR",
  230|         "files_found":     0,
  231|         "files_loaded":    0,
  232|         "files_skipped":   0,
  233|         "m1_rows_parsed":  0,
  234|         "m1_rows_dropped": 0,
  235|         "m15_candles":     0,
  236|         "output_path":     None,
  237|         "validation":      None,
  238|         "errors":          [],
  239|     }
  240| 
  241|     t0 = time.perf_counter()
  242| 
  243|     # ── 1. Resolve glob pattern ──────────────────────────────────────────────
  244|     raw_pattern = config.get("pattern", "")
  245|     matched = sorted(glob.glob(raw_pattern))
  246|     if not matched:
  247|         # Try relative to data_dir
  248|         matched = sorted(glob.glob(str(Path(data_dir) / Path(raw_pattern).name)))
  249| 
  250|     result["files_found"] = len(matched)
  251| 
  252|     if not matched:
  253|         msg = f"No files found for pattern: {raw_pattern}"
  254|         log.error("%-10s  NO FILES   %s", instrument, msg)
  255|         result["errors"].append(msg)
  256|         result["status"] = "ERROR"
  257|         result["elapsed_s"] = round(time.perf_counter() - t0, 2)
  258|         return result
  259| 
  260|     log.info("%-10s  Found %d file(s)", instrument, len(matched))
  261|     for f in matched:
  262|         log.debug("           -> %s", f)
  263| 
  264|     if dry_run:
  265|         log.info("%-10s  DRY RUN — would process %d file(s)", instrument, len(matched))
  266|         result["status"] = "SKIP"
  267|         result["elapsed_s"] = round(time.perf_counter() - t0, 2)
  268|         return result
  269| 
  270|     # ── 2. Load and parse each file ──────────────────────────────────────────
  271|     all_rows: list[tuple] = []
  272|     config_source = config.get("source", "auto")
  273| 
  274|     for filepath in matched:
  275|         if config_source == "auto":
  276|             source = detect_source(filepath)
  277|             log.debug("           auto-detected source=%s for %s", source, Path(filepath).name)
  278|         else:
  279|             source = config_source
  280| 
  281|         parser = PARSERS.get(source)
  282|         if parser is None:
  283|             msg = f"Unknown source '{source}' for {filepath}"
  284|             log.warning("%-10s  SKIP       %s", instrument, msg)
  285|             result["files_skipped"] += 1
  286|             result["errors"].append(msg)
  287|             continue
  288| 
  289|         try:
  290|             rows = parser(filepath)
  291|         except Exception as exc:
  292|             msg = f"Parse error in {Path(filepath).name}: {exc}"
  293|             log.warning("%-10s  SKIP       %s", instrument, msg)
  294|             result["files_skipped"] += 1
  295|             result["errors"].append(msg)
  296|             continue
  297| 
  298|         if not rows:
  299|             log.warning("%-10s  SKIP       Empty file (0 rows): %s", instrument, Path(filepath).name)
  300|             result["files_skipped"] += 1
  301|             continue
  302| 
  303|         log.info(
  304|             "%-10s  Loaded     %s  [%s]  ->  %d M1 bars",
  305|             instrument, Path(filepath).name, source, len(rows)
  306|         )
  307|         all_rows.extend(rows)
  308|         result["files_loaded"] += 1
  309|         result["m1_rows_parsed"] += len(rows)
  310| 
  311|     if not all_rows:
  312|         msg = "All files were empty or failed to parse"
  313|         log.error("%-10s  ERROR      %s", instrument, msg)
  314|         result["errors"].append(msg)
  315|         result["elapsed_s"] = round(time.perf_counter() - t0, 2)
  316|         return result
  317| 
  318|     # ── 3. Sort + deduplicate ────────────────────────────────────────────────
  319|     before_dedup = len(all_rows)
  320|     all_rows.sort(key=lambda x: x[0])
  321|     seen: set = set()
  322|     deduped: list[tuple] = []
  323|     for row in all_rows:
  324|         if row[0] not in seen:
  325|             seen.add(row[0])
  326|             deduped.append(row)
  327| 
  328|     dropped = before_dedup - len(deduped)
  329|     result["m1_rows_dropped"] = dropped
  330|     if dropped:
  331|         log.info("%-10s  Dedup      Removed %d duplicate timestamps", instrument, dropped)
  332| 
  333|     all_rows = deduped
  334| 
  335|     log.info(
  336|         "%-10s  M1 Total   %d bars  |  %s -> %s",
  337|         instrument,
  338|         len(all_rows),
  339|         all_rows[0][0].strftime("%Y-%m-%d"),
  340|         all_rows[-1][0].strftime("%Y-%m-%d"),
  341|     )
  342| 
  343|     # ── 4. Schema sanity check (spot-check 10 rows) ──────────────────────────
  344|     sample = all_rows[:10]
  345|     bad_schema = sum(1 for row in sample if len(row) != 6)
  346|     if bad_schema:
  347|         msg = f"Schema warning: {bad_schema}/10 sample rows have unexpected column count"
  348|         log.warning("%-10s  SCHEMA     %s", instrument, msg)
  349|         result["errors"].append(msg)
  350| 
  351|     # ── 5. Resample M1 -> M15 ────────────────────────────────────────────────
  352|     log.info("%-10s  Resample   M1 -> M15 ...", instrument)
  353|     m15_rows = resample_m15(all_rows)
  354|     result["m15_candles"] = len(m15_rows)
  355| 
  356|     log.info(
  357|         "%-10s  M15 Total  %d candles  (expected ~%d)",
  358|         instrument, len(m15_rows), len(all_rows) // 15
  359|     )
  360| 
  361|     if not m15_rows:
  362|         msg = "Resampling produced 0 M15 candles — check M1 data integrity"
  363|         log.error("%-10s  ERROR      %s", instrument, msg)
  364|         result["errors"].append(msg)
  365|         result["elapsed_s"] = round(time.perf_counter() - t0, 2)
  366|         return result
  367| 
  368|     # ── 6. Validate M15 output ───────────────────────────────────────────────
  369|     stats = validate(m15_rows, instrument)
  370|     result["validation"] = stats
  371| 
  372|     if stats["status"] == "OK":
  373|         log.info(
  374|             "%-10s  Validate   OK  |  bars=%d  |  %s -> %s",
  375|             instrument, stats["total_bars"],
  376|             stats["date_from"][:10], stats["date_to"][:10],
  377|         )
  378|     else:
  379|         log.warning("%-10s  Validate   %s", instrument, stats["status"])
  380|         for issue in stats.get("issues", []):
  381|             log.warning("%-10s             * %s", instrument, issue)
  382| 
  383|     # ── 7. Write output CSV ──────────────────────────────────────────────────
  384|     Path(output_dir).mkdir(parents=True, exist_ok=True)
  385|     out_path = str(Path(output_dir) / f"{instrument}{OUTPUT_SUFFIX}")
  386|     try:
  387|         write_csv(m15_rows, out_path)
  388|         result["output_path"] = out_path
  389|         log.info("%-10s  Written    %s", instrument, out_path)
  390|     except Exception as exc:
  391|         msg = f"Write failed to {out_path}: {exc}"
  392|         log.error("%-10s  ERROR      %s", instrument, msg)
  393|         result["errors"].append(msg)
  394|         result["elapsed_s"] = round(time.perf_counter() - t0, 2)
  395|         return result
  396| 
  397|     result["status"] = stats["status"]   # "OK" or "WARNING"
  398|     result["elapsed_s"] = round(time.perf_counter() - t0, 2)
  399|     return result

### scripts.data.unified_data_builder:detect_source  (scripts/data/unified_data_builder.py:155-190)
  155| def detect_source(filepath: str) -> str:
  156|     """
  157|     Sniff first non-empty line to determine data source format.
  158| 
  159|     Rules:
  160|       binance  -> first field is a 13-digit integer (Unix ms timestamp > 1e12)
  161|       histdata -> first field matches YYYYMMDD HHMMSS pattern (8-digit date block)
  162|       standard -> fallback (has named headers like 'timestamp','open',...)
  163| 
  164|     Returns: "histdata" | "binance" | "standard"
  165|     """
  166|     try:
  167|         with open(filepath, "r", encoding="utf-8-sig") as f:
  168|             for line in f:
  169|                 line = line.strip()
  170|                 if not line:
  171|                     continue
  172| 
  173|                 sep = ";" if ";" in line else ","
  174|                 parts = line.split(sep)
  175|                 first = parts[0].strip()
  176| 
  177|                 # Binance unix ms: exactly 13-digit integer
  178|                 if first.isdigit() and len(first) == 13:
  179|                     return "binance"
  180| 
  181|                 # histdata: "YYYYMMDD HHMMSS" — first 8 chars are digits, space at pos 8
  182|                 if len(first) >= 8 and first[:8].isdigit():
  183|                     return "histdata"
  184| 
  185|                 # Standard: alphabetic header
  186|                 return "standard"
  187|     except (OSError, UnicodeDecodeError):
  188|         pass
  189| 
  190|     return "standard"  # safe fallback

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
parse_standard, resample_m15, validate, write_csv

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


============================== PACKET D-0615 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0615 (tier D) - root scripts.training.auto_tuner:TunerResult.to_dict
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TunerResult.to_dict -> ResultStore.add [i] -> ResultStore.is_duplicate [i] -> ResultStore.mark_seen [i] -> ResultStore.top_n [i] -> ResultStore.best [i] -> ResultStore.valid -> ResultStore.score_distribution [i]
- Called from: scripts.training.auto_tuner:ResultStore.top_20pct_configs

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner:TunerResult.to_dict  (scripts/training/auto_tuner.py:320-329)
  320|     def to_dict(self) -> dict:
  321|         return {
  322|             "iteration":  self.iteration,
  323|             "phase":      self.phase,
  324|             "instrument": self.instrument,
  325|             "score":      self.score,
  326|             "params":     self.params,
  327|             "metrics":    self.metrics,
  328|             "elapsed_s":  round(self.elapsed_s, 2),
  329|         }

### scripts.training.auto_tuner:ResultStore.score_distribution  (scripts/training/auto_tuner.py:357-372)
  357|     def score_distribution(self) -> dict:
  358|         scores = [r.score for r in self.valid()]
  359|         if not scores:
  360|             return {}
  361|         scores_sorted = sorted(scores)
  362|         n = len(scores_sorted)
  363|         return {
  364|             "count":    n,
  365|             "min":      round(min(scores), 4),
  366|             "max":      round(max(scores), 4),
  367|             "mean":     round(sum(scores) / n, 4),
  368|             "p25":      round(scores_sorted[n // 4], 4),
  369|             "p50":      round(scores_sorted[n // 2], 4),
  370|             "p75":      round(scores_sorted[3 * n // 4], 4),
  371|             "negative": sum(1 for s in scores if s < 0),
  372|         }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner:params_to_key  scripts/training/auto_tuner.py:156  `def params_to_key(params: dict) -> str:`  - Deterministic hashable key for deduplication.
TRIVIAL (omitted, <= 4 lines): ResultStore.add, ResultStore.is_duplicate, ResultStore.mark_seen, ResultStore.top_n, ResultStore.best, ResultStore.valid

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


============================== PACKET D-0617 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0617 (tier D) - root scripts.training.auto_tuner:AutoTuner.resume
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AutoTuner.resume -> ResultStore.load -> AutoTuner.run -> AutoTuner._run_phase -> sample_neighbourhood -> sample_random -> run_backtest -> _prebuilt_features
- Called from: scripts.training.auto_tuner:AutoTuner._run_cross_validation

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner:AutoTuner.resume  (scripts/training/auto_tuner.py:498-503)
  498|     def resume(self, checkpoint_path: str) -> TunerResult:
  499|         """Load checkpoint and continue from where it left off."""
  500|         self.store     = ResultStore.load(checkpoint_path)
  501|         self.iteration = len(self.store._results)
  502|         tuner_log.info(f"Resuming from iteration {self.iteration}")
  503|         return self.run()

### scripts.training.auto_tuner:ResultStore.load  (scripts/training/auto_tuner.py:393-410)
  393|     def load(cls, path: str) -> "ResultStore":
  394|         store = cls()
  395|         with open(path) as f:
  396|             data = json.load(f)
  397|         for d in data:
  398|             r = TunerResult(
  399|                 iteration  = d["iteration"],
  400|                 params     = d["params"],
  401|                 metrics    = d["metrics"],
  402|                 score      = d["score"],
  403|                 elapsed_s  = d.get("elapsed_s", 0.0),
  404|                 instrument = d.get("instrument", "UNKNOWN"),
  405|                 phase      = d.get("phase", "random"),
  406|             )
  407|             store.add(r)
  408|             store.mark_seen(r.params)
  409|         tuner_log.info(f"Loaded {len(store._results)} results from {path}")
  410|         return store

### scripts.training.auto_tuner:AutoTuner.run  (scripts/training/auto_tuner.py:463-496)
  463|     def run(self) -> TunerResult:
  464|         """Run full tuning pipeline. Returns best result."""
  465|         print(f"\n{'═'*65}")
  466|         print(f"  CRT AUTO-TUNER")
  467|         print(f"  Primary instrument: {self.primary_instrument}")
  468|         print(f"  Parameter space:    {SPACE_SIZE:,} combinations")
  469|         print(f"  Phase 1 (random):   {self.n_iter_phase1} iterations")
  470|         print(f"  Phase 2 (focused):  {self.n_iter_phase2} iterations")
  471|         print(f"{'═'*65}\n")
  472| 
  473|         # Phase 1 — Random Search
  474|         self._run_phase("random", self.n_iter_phase1)
  475| 
  476|         # Phase 2 — Focused Search on top-20%
  477|         top_configs = self.store.top_20pct_configs()
  478|         if top_configs:
  479|             tuner_log.info(f"Phase 2 seeded from {len(top_configs)} top configs")
  480|             self._run_phase("focused", self.n_iter_phase2, seed_configs=top_configs)
  481|         else:
  482|             tuner_log.warning("No valid configs from Phase 1 — skipping Phase 2")
  483| 
  484|         # Phase 3 — Cross-instrument validation
  485|         if len(self.csv_paths) > 1:
  486|             self._run_cross_validation()
  487| 
  488|         # Final save + report
  489|         self._save_final_report()
  490| 
  491|         best = self.store.best()
  492|         if best is None:
  493|             tuner_log.error("No valid results found — check data and parameters")
  494|             sys.exit(1)
  495| 
  496|         return best

### scripts.training.auto_tuner:AutoTuner._run_phase  (scripts/training/auto_tuner.py:507-611)
  507|     def _run_phase(
  508|         self,
  509|         phase: str,
  510|         n_iter: int,
  511|         seed_configs: Optional[list[dict]] = None,
  512|     ) -> None:
  513|         print(f"\n  Phase {1 if phase == 'random' else 2}: {phase.upper()} SEARCH")
  514|         print(f"  {'─'*60}")
  515| 
  516|         for i in range(n_iter):
  517|             # Sample params
  518|             if phase == "focused" and seed_configs:
  519|                 base = self.rng.choice(seed_configs)
  520|                 params = sample_neighbourhood(base, self.rng)
  521|             else:
  522|                 params = sample_random(self.rng)
  523| 
  524|             # Skip exact duplicates
  525|             if self.store.is_duplicate(params):
  526|                 continue
  527|             self.store.mark_seen(params)
  528| 
  529|             self.iteration += 1
  530|             t0 = time.perf_counter()
  531| 
  532|             metrics = run_backtest(
  533|                 params      = params,
  534|                 csv_path    = self.primary_csv,
  535|                 instrument  = self.primary_instrument,
  536|                 base_bt_config = self.base_bt_config,
  537|                 output_dir  = str(self.output_dir / "runs"),
  538|             )
  539| 
  540|             score     = fitness(metrics)
  541|             elapsed   = time.perf_counter() - t0
  542| 
  543|             result = TunerResult(
  544|                 iteration  = self.iteration,
  545|                 params     = params,
  546|                 metrics    = metrics,
  547|                 score      = score,
  548|                 elapsed_s  = elapsed,
  549|                 instrument = self.primary_instrument,
  550|                 phase      = phase,
  551|             )
  552|             self.store.add(result)
  553| 
  554|             # Progress line
  555|             n_trades = metrics.get("approved_trades", 0)
  556|             exp_rr   = metrics.get("expectancy_rr", 0.0)
  557|             wr       = metrics.get("win_rate", 0.0)
  558|             n_swp    = metrics.get("sweeps",      0)
  559|             n_exp    = metrics.get("expansions",  0)
  560|             n_ret    = metrics.get("retests",     0)
  561|             if score > -999:
  562|                 status = "OK "
  563|             elif n_exp > 20 and n_ret == 0:
  564|                 status = "BCK"   # broken at expansion->retest
  565|             else:
  566|                 status = "LOW"
  567|             print(
  568|                 f"  [{status}] iter={self.iteration:>4}  "
  569|                 f"score={score:>+.4f}  "
  570|                 f"exp={exp_rr:>+.3f}R  wr={wr:.0%}  "
  571|                 f"n={n_trades:>3}  "
  572|                 f"S={n_swp} E={n_exp} R={n_ret}  "
  573|                 f"t={elapsed:.1f}s"
  574|             )
  575|             log_event({
  576|                 "iteration":     self.iteration,
  577|                 "phase":         phase,
  578|                 "score":         score,
  579|                 "exp_rr":        exp_rr,
  580|                 "win_rate":      wr,
  581|                 "trades":        n_trades,
  582|                 "time":          round(elapsed, 2),
  583|                 "params":        params,
  584|                 "sweeps":        metrics.get("sweeps",        0),
  585|                 "displacements": metrics.get("displacements", 0),
  586|                 "expansions":    metrics.get("expansions",    0),
  587|                 "retests":       metrics.get("retests",       0),
  588|                 "confirmations": metrics.get("confirmations", 0),
  589|             })
  590| 
  591|             # ── Early stopping ────────────────────────────────────
  592|             if score > self.best_score:
  593|                 self.best_score = score
  594|                 self.no_improve_counter = 0
  595|             else:
  596|                 self.no_improve_counter += 1
  597| 
  598|             if self.no_improve_counter >= 25:
  599|                 print(
  600|                     f"\n  Early stopping: no improvement for 25 iterations "
  601|                     f"(best={self.best_score:+.4f})"
  602|                 )
  603|                 break
  604| 
  605|             # Checkpoint
  606|             if self.iteration % self.checkpoint_every == 0:
  607|                 self._checkpoint()
  608| 
  609|         best = self.store.best()
  610|         if best:
  611|             print(f"\n  Phase best: score={best.score:+.4f} | {self._params_str(best.params)}")

### scripts.training.auto_tuner:sample_neighbourhood  (scripts/training/auto_tuner.py:136-153)
  136| def sample_neighbourhood(base: dict, rng: random.Random, perturbation: float = 0.3) -> dict:
  137|     """
  138|     Focused search: start from a good config, randomly perturb each param
  139|     with probability = perturbation. Implements Phase-2 exploitation.
  140|     """
  141|     result = {}
  142|     for k, choices in PARAM_SPACE.items():
  143|         if rng.random() < perturbation:
  144|             result[k] = rng.choice(choices)
  145|         else:
  146|             # Stay at current value, or nearest available
  147|             current = base.get(k, rng.choice(choices))
  148|             if current in choices:
  149|                 result[k] = current
  150|             else:
  151|                 # Snap to nearest
  152|                 result[k] = min(choices, key=lambda x: abs(x - current))
  153|     return result

### scripts.training.auto_tuner:run_backtest  (scripts/training/auto_tuner.py:230-303)
  230| def run_backtest(
  231|     params: dict,
  232|     csv_path: str,
  233|     instrument: str,
  234|     base_bt_config: Optional[BacktestConfig] = None,
  235|     output_dir: str = "results/tuner/runs",
  236| ) -> dict:
  237|     """
  238|     Run one backtest with the given CRTConfig parameters.
  239|     Returns metrics dict. On exception returns error dict with score=-999.
  240|     """
  241|     try:
  242|         # ConfigBuilder.from_production() is the ONLY valid config source.
  243|         crt_cfg = ConfigBuilder.from_production(instrument, overrides=params)
  244| 
  245|         if base_bt_config is not None:
  246|             bt_cfg = deepcopy(base_bt_config)
  247|             bt_cfg.crt_config  = crt_cfg
  248|             bt_cfg.instrument  = instrument
  249|             bt_cfg.pip_size    = INSTRUMENT_PIP.get(instrument, 0.0001)
  250|             bt_cfg.debug_mode  = False   # suppress verbose logs during tuning
  251|         else:
  252|             bt_cfg = BacktestConfig(
  253|                 instrument  = instrument,
  254|                 pip_size    = INSTRUMENT_PIP.get(instrument, 0.0001),
  255|                 crt_config  = crt_cfg,
  256|                 debug_mode  = False,   # suppress verbose per-trade logs during tuning
  257|             )
  258| 
  259|         loader = CandleLoader(csv_path, instrument)
  260|         # EPIC-84 A3b: the pipeline is param-invariant for a CSV -> built once, reused.
  261|         runner = BacktestRunner(bt_cfg, csv_path=csv_path,
  262|                                 prebuilt_features=_prebuilt_features(bt_cfg, csv_path))
  263| 
  264|         # ── Partial data mode (set MAX_CANDLES > 0 to cap; 0 = full dataset) ──
  265|         # Useful for fast debugging iterations. Set to 0 for production runs.
  266|         MAX_CANDLES = 0   # 0 = full dataset (production default)
  267| 
  268|         if MAX_CANDLES > 0:
  269|             stream     = (c for i, c in enumerate(loader.stream()) if i < MAX_CANDLES)
  270|             candle_cnt = min(MAX_CANDLES, loader.count())
  271|         else:
  272|             stream     = loader.stream()
  273|             candle_cnt = loader.count()
  274| 
  275|         # Suppress per-run output directory writes during tuning
  276|         m = runner.run(stream, candle_cnt, output_dir=output_dir)
  277| 
  278|         fc = m.funnel_counts if hasattr(m, "funnel_counts") else {}
  279|         return {
  280|             "approved_trades":  m.approved_trades,
  281|             "win_rate":         round(m.win_rate, 4),
  282|             "expectancy_rr":    round(m.expectancy_rr, 4),
  283|             "total_pnl_rr_net": round(m.total_pnl_rr_net, 4),
  284|             "max_drawdown_pct": round(m.max_drawdown_pct, 4),
  285|             "avg_rr_net":       round(m.avg_rr_net, 4),
  286|             "expansions":    fc.get("expansion_success",    0),
  287|             "retests":       fc.get("retest_success",       0),
  288|             "sweeps":        fc.get("sweeps_detected",      0),
  289|             "displacements": fc.get("displacement_success", 0),
  290|             "confirmations": fc.get("confirmation_passed",  0),
  291|             "error":         None,
  292|         }
  293| 
  294|     except Exception as exc:
  295|         tuner_log.warning(f"Backtest failed: {exc}")
  296|         return {
  297|             "approved_trades": 0, "win_rate": 0.0,
  298|             "expectancy_rr": 0.0, "total_pnl_rr_net": 0.0,
  299|             "max_drawdown_pct": 1.0, "avg_rr_net": 0.0,
  300|             "expansions": 0, "retests": 0,
  301|             "sweeps": 0, "displacements": 0, "confirmations": 0,
  302|             "error": str(exc),
  303|         }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner:AutoTuner._run_cross_validation  scripts/training/auto_tuner.py:613  `def _run_cross_validation(self) -> None:`  - Validate top-5 configs on all non-primary instruments.
- scripts.training.auto_tuner:AutoTuner._save_final_report  scripts/training/auto_tuner.py:663  `def _save_final_report(self) -> None:`  - Write checkpoint + full JSON report + print console summary.
- scripts.training.auto_tuner:fitness  scripts/training/auto_tuner.py:169  `def fitness(metrics: dict) -> float:`  - Composite fitness score [0, ~1.5].
- scripts.training.auto_tuner:log_event  scripts/training/auto_tuner.py:103  `def log_event(data: dict):`
- scripts.training.auto_tuner:AutoTuner._checkpoint  scripts/training/auto_tuner.py:659  `def _checkpoint(self) -> None:`
- scripts.training.auto_tuner:AutoTuner._params_str  scripts/training/auto_tuner.py:733  `def _params_str(params: dict) -> str:`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- runtime.backtest_v2:BacktestRunner.export_features  src/runtime/backtest_v2.py:2998  `def export_features(self) -> tuple:`  - The built feature frame, for reuse by other runners on the SAME csv_path
TRIVIAL (omitted, <= 4 lines): sample_random, _prebuilt_features

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.best[3], ?.from_production[2], ?.is_duplicate[3], ?.mark_seen[3], ?.stream[2], ?.top_20pct_configs[3], cls, runtime.backtest_v2.BacktestConfig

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


============================== PACKET D-0618 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0618 (tier D) - root scripts.training.auto_tuner:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _find_csv -> MultiInstrumentTuner.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner:main  (scripts/training/auto_tuner.py:830-912)
  830| def main() -> None:
  831|     ap = argparse.ArgumentParser(
  832|         description="CRT Auto-Tuner — self-calibrating parameter optimizer",
  833|         formatter_class=argparse.RawDescriptionHelpFormatter,
  834|         epilog="""
  835| Examples:
  836|   # Single instrument
  837|   python auto_tuner.py --csv data/GBPUSD_M15_real.csv --instrument GBPUSD
  838| 
  839|   # Multiple instruments (cross-validation)
  840|   python auto_tuner.py --data-dir data/ --instruments GBPUSD XAUUSD EURCAD
  841| 
  842|   # More iterations
  843|   python auto_tuner.py --csv data/GBPUSD_M15_real.csv --n-iter 200
  844| 
  845|   # Resume from checkpoint
  846|   python auto_tuner.py --csv data/GBPUSD_M15_real.csv --resume results/tuner/checkpoint.json
  847| 
  848|   # Multi-instrument consensus
  849|   python auto_tuner.py --data-dir data/ --instruments GBPUSD XAUUSD --multi
  850| """
  851|     )
  852|     ap.add_argument("--csv",         help="Single M15 CSV path")
  853|     ap.add_argument("--instrument",  help="Instrument name (e.g. GBPUSD)")
  854|     ap.add_argument("--data-dir",    default="data", help="Directory with M15 CSVs")
  855|     ap.add_argument("--instruments", nargs="+",      help="Instruments to tune (multi mode)")
  856|     ap.add_argument("--output-dir",  default="results/tuner")
  857|     ap.add_argument("--n-iter",      type=int, default=100)
  858|     ap.add_argument("--seed",        type=int, default=42)
  859|     ap.add_argument("--resume",      help="Resume from checkpoint JSON path")
  860|     ap.add_argument("--multi",       action="store_true",
  861|                     help="Multi-instrument consensus mode")
  862|     ap.add_argument("--verbose", "-v", action="store_true")
  863| 
  864|     args = ap.parse_args()
  865| 
  866|     if args.verbose:
  867|         logging.getLogger().setLevel(logging.DEBUG)
  868|         tuner_log.setLevel(logging.DEBUG)
  869| 
  870|     # ── Build csv_paths dict ─────────────────────────────────────────────
  871|     csv_paths: dict[str, str] = {}
  872| 
  873|     if args.csv and args.instrument:
  874|         csv_paths[args.instrument.upper()] = args.csv
  875| 
  876|     elif args.instruments:
  877|         for instr in args.instruments:
  878|             p = _find_csv(args.data_dir, instr.upper())
  879|             if p:
  880|                 csv_paths[instr.upper()] = p
  881|             else:
  882|                 print(f"  WARNING: No M15 CSV found for {instr} in {args.data_dir}")
  883| 
  884|     else:
  885|         ap.error("Provide either --csv + --instrument, or --instruments")
  886| 
  887|     if not csv_paths:
  888|         print("  ERROR: No valid CSV paths resolved. Exiting.")
  889|         sys.exit(1)
  890| 
  891|     # ── Run ─────────────────────────────────────────────────────────────
  892|     if args.multi and len(csv_paths) > 1:
  893|         tuner = MultiInstrumentTuner(
  894|             csv_paths  = csv_paths,
  895|             output_dir = args.output_dir,
  896|             n_iter     = args.n_iter,
  897|             seed       = args.seed,
  898|         )
  899|         tuner.run()
  900| 
  901|     else:
  902|         tuner = AutoTuner(
  903|             csv_paths     = csv_paths,
  904|             output_dir    = args.output_dir,
  905|             n_iter_phase1 = args.n_iter,
  906|             n_iter_phase2 = max(args.n_iter // 2, 20),
  907|             seed          = args.seed,
  908|         )
  909|         if args.resume:
  910|             tuner.resume(args.resume)
  911|         else:
  912|             tuner.run()

### scripts.training.auto_tuner:_find_csv  (scripts/training/auto_tuner.py:818-827)
  818| def _find_csv(data_dir: str, instrument: str) -> Optional[str]:
  819|     """Find M15 CSV for instrument in data_dir."""
  820|     base = Path(data_dir)
  821|     for suffix in ("_M15_real.csv", "_M15.csv", "_m15_real.csv", "_m15.csv"):
  822|         p = base / f"{instrument}{suffix}"
  823|         if p.exists():
  824|             return str(p)
  825|     # Glob fallback
  826|     matches = list(base.glob(f"{instrument}*M15*.csv"))
  827|     return str(matches[0]) if matches else None

### scripts.training.auto_tuner:MultiInstrumentTuner.__init__  (scripts/training/auto_tuner.py:755-765)
  755|     def __init__(
  756|         self,
  757|         csv_paths:     dict[str, str],
  758|         output_dir:    str = "results/tuner",
  759|         n_iter:        int = 100,
  760|         seed:          int = 42,
  761|     ):
  762|         self.csv_paths  = csv_paths
  763|         self.output_dir = Path(output_dir)
  764|         self.n_iter     = n_iter
  765|         self.seed       = seed
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner:AutoTuner.__init__  scripts/training/auto_tuner.py:426  `def __init__(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.resume[2]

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


============================== PACKET D-0619 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0619 (tier D) - root scripts.training.auto_tuner_gemini_gate:log_event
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): log_event -> fitnessbeforellm [i] -> run_backtest [i] -> _prebuilt_features -> TunerResult.to_dict [i] -> ResultStore.add [i] -> ResultStore.mark_seen -> params_to_key
- Called from: scripts.training.auto_tuner_gemini_gate:ResultStore.is_duplicate

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner_gemini_gate:fitnessbeforellm  (scripts/training/auto_tuner_gemini_gate.py:173-196)
  173| def fitnessbeforellm(metrics: dict) -> float:
  174|     n   = metrics.get("approved_trades", 0)
  175|     exp = metrics.get("expansions", 0)
  176|     ret = metrics.get("retests",    0)
  177|     _exp_floor = _TUNER_CFG.get("expansion_quality_min_count", 20)
  178|     _ret_ratio = _TUNER_CFG.get("expansion_quality_min_ratio", 0.05)
  179|     if exp > _exp_floor and (ret / exp) < _ret_ratio:
  180|         return -999.0
  181| 
  182|     if n < TRADE_COUNT_FLOOR:
  183|         return -999.0
  184| 
  185|     exp_rr  = metrics.get("expectancy_rr", 0.0)
  186|     wr      = metrics.get("win_rate", 0.0)
  187|     dd      = metrics.get("max_drawdown_pct", 1.0)
  188|     tc_norm = min(n / TRADE_COUNT_TARGET, 1.0)
  189| 
  190|     score = (
  191|         _FW.get("expectancy_rr",    0.50) * exp_rr +
  192|         _FW.get("win_rate",         0.20) * wr +
  193|         _FW.get("trade_count_norm", 0.20) * tc_norm +
  194|         _FW.get("drawdown",         0.10) * (1.0 - dd)
  195|     )
  196|     return round(score, 6)

### scripts.training.auto_tuner_gemini_gate:run_backtest  (scripts/training/auto_tuner_gemini_gate.py:222-295)
  222| def run_backtest(
  223|     params: dict,
  224|     csv_path: str,
  225|     instrument: str,
  226|     base_bt_config: Optional[BacktestConfig] = None,
  227|     output_dir: str = "results/tuner/runs_gemini_pro",
  228|     start_idx: int = 0,
  229|     end_idx: int = 0,
  230| ) -> dict:
  231|     """Isolated worker function. Safe for multiprocessing multiprocessing."""
  232|     try:
  233| 
  234|         # ConfigBuilder.from_production() is the ONLY valid config source.
  235|         # Overrides are passed directly — frozen dataclass cannot use setattr.
  236|         crt_cfg = ConfigBuilder.from_production(instrument, overrides=params)
  237| 
  238|         if base_bt_config is not None:
  239|             bt_cfg = deepcopy(base_bt_config)
  240|             bt_cfg.crt_config  = crt_cfg
  241|             bt_cfg.instrument  = instrument
  242|             bt_cfg.pip_size    = INSTRUMENT_PIP.get(instrument, 0.0001)
  243|         else:
  244|             bt_cfg = BacktestConfig(
  245|                 instrument  = instrument,
  246|                 pip_size    = INSTRUMENT_PIP.get(instrument, 0.0001),
  247|                 crt_config  = crt_cfg,
  248|             )
  249| 
  250|         loader = CandleLoader(csv_path, instrument)
  251|         # EPIC-84 A3b: the pipeline is param-invariant for a CSV -> built once, reused.
  252|         runner = BacktestRunner(bt_cfg, csv_path=csv_path,
  253|                                 prebuilt_features=_prebuilt_features(bt_cfg, csv_path))
  254| 
  255|         stream = loader.stream()
  256|         total_candles = loader.count()
  257|         
  258|         # OOS Slicing logic
  259|         if start_idx > 0 or end_idx > 0:
  260|             _base_stream = stream  # capture value before rebinding (avoids late-binding closure bug)
  261|             def slice_stream():
  262|                 for i, c in enumerate(_base_stream):
  263|                     if i < start_idx: continue
  264|                     if end_idx > 0 and i >= end_idx: break
  265|                     yield c
  266|             stream = slice_stream()
  267|             candle_cnt = (end_idx if end_idx > 0 else total_candles) - start_idx
  268|         else:
  269|             candle_cnt = total_candles
  270| 
  271|         m = runner.run(stream, candle_cnt, output_dir=output_dir)
  272| 
  273|         fc = m.funnel_counts if hasattr(m, "funnel_counts") else {}
  274|         return {
  275|             "approved_trades":  m.approved_trades,
  276|             "win_rate":         round(m.win_rate, 4),
  277|             "expectancy_rr":    round(m.avg_rr_net, 4),
  278|             "total_pnl_rr_net": round(m.total_pnl_rr_net, 4),
  279|             "max_drawdown_pct": round(m.max_drawdown_pct, 4),
  280|             "avg_rr_net":       round(m.avg_rr_net, 4),
  281|             "expansions":       fc.get("expansion_success", 0),
  282|             "retests":          fc.get("retest_success", 0),
  283|             "sweeps":           fc.get("sweeps_detected", 0),
  284|             "error":            None,
  285|         }
  286| 
  287|     except Exception as exc:
  288|         tuner_log.warning(f"Backtest failed: {exc}")
  289|         return {
  290|             "approved_trades": 0, "win_rate": 0.0,
  291|             "expectancy_rr": 0.0, "total_pnl_rr_net": 0.0,
  292|             "max_drawdown_pct": 1.0, "avg_rr_net": 0.0,
  293|             "expansions": 0, "retests": 0, "sweeps": 0,
  294|             "error": str(exc),
  295|         }

### scripts.training.auto_tuner_gemini_gate:TunerResult.to_dict  (scripts/training/auto_tuner_gemini_gate.py:311-320)
  311|     def to_dict(self) -> dict:
  312|         return {
  313|             "iteration":  self.iteration,
  314|             "phase":      self.phase,
  315|             "instrument": self.instrument,
  316|             "score":      self.score,
  317|             "params":     self.params,
  318|             "metrics":    self.metrics,
  319|             "elapsed_s":  round(self.elapsed_s, 2),
  320|         }
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- runtime.backtest_v2:BacktestRunner.export_features  src/runtime/backtest_v2.py:2998  `def export_features(self) -> tuple:`  - The built feature frame, for reuse by other runners on the SAME csv_path
TRIVIAL (omitted, <= 4 lines): log_event, _prebuilt_features, ResultStore.add, ResultStore.mark_seen, params_to_key

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_production[2], ?.stream[2], runtime.backtest_v2.BacktestConfig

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


============================== PACKET D-0621 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0621 (tier D) - root scripts.training.auto_tuner_gemini_gate:AutoTuner.run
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AutoTuner.run -> AutoTuner._run_phase -> sample_neighbourhood -> sample_random -> fitness -> _compute_base_score -> AutoTuner._print_progress -> AutoTuner._checkpoint
- Called from: scripts.training.auto_tuner_gemini_gate:AutoTuner._run_oos_validation, scripts.training.auto_tuner_gemini_gate:AutoTuner._save_final_report

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner_gemini_gate:AutoTuner.run  (scripts/training/auto_tuner_gemini_gate.py:412-442)
  412|     def run(self) -> TunerResult:
  413|         print(f"\n{'═'*65}")
  414|         print(f"  CRT AUTO-TUNER [ROBUST V2]")
  415|         print(f"  Primary instrument: {self.primary_instrument}")
  416|         print(f"  Total candles:      {self.total_candles:,}")
  417|         if self.train_split < 1.0:
  418|             print(f"  Data split:         IS: 0→{self.train_end_idx} | OOS: {self.train_end_idx}→{self.total_candles}")
  419|         print(f"  Workers:            {self.max_workers} processes")
  420|         print(f"{'═'*65}\n")
  421| 
  422|         try:
  423|             self._run_phase("random", self.n_iter_phase1)
  424|             
  425|             top_configs = self.store.top_20pct_configs()
  426|             if top_configs:
  427|                 self._run_phase("focused", self.n_iter_phase2, seed_configs=top_configs)
  428| 
  429|             if self.train_split < 1.0:
  430|                 self._run_oos_validation()
  431| 
  432|             if len(self.csv_paths) > 1:
  433|                 self._run_cross_validation()
  434| 
  435|         except KeyboardInterrupt:
  436|             print("\n\n  [!] INTERRUPTED BY USER — Saving state safely before exit...\n")
  437|         finally:
  438|             self._save_final_report()
  439| 
  440|         best = self.store.best()
  441|         if not best: sys.exit(1)
  442|         return best

### scripts.training.auto_tuner_gemini_gate:AutoTuner._run_phase  (scripts/training/auto_tuner_gemini_gate.py:444-478)
  444|     def _run_phase(self, phase: str, n_iter: int, seed_configs: Optional[list[dict]] = None) -> None:
  445|         print(f"\n  Phase {1 if phase == 'random' else 2}: {phase.upper()} SEARCH (In-Sample)")
  446|         print(f"  {'─'*60}")
  447| 
  448|         # Pre-generate unique parameters
  449|         tasks = []
  450|         while len(tasks) < n_iter:
  451|             params = sample_neighbourhood(self.rng.choice(seed_configs), self.rng) if phase == "focused" and seed_configs else sample_random(self.rng)
  452|             if not self.store.is_duplicate(params):
  453|                 tasks.append(params)
  454|                 self.store.mark_seen(params)
  455| 
  456|         with concurrent.futures.ProcessPoolExecutor(max_workers=self.max_workers) as executor:
  457|             future_to_params = {
  458|                 executor.submit(
  459|                     run_backtest, p, self.primary_csv, self.primary_instrument,
  460|                     self.base_bt_config, str(self.output_dir / "runs_gemini_pro"), 0, self.train_end_idx
  461|                 ): p for p in tasks
  462|             }
  463| 
  464|             for future in concurrent.futures.as_completed(future_to_params):
  465|                 params = future_to_params[future]
  466|                 self.iteration += 1
  467|                 t0 = time.perf_counter()
  468|                 
  469|                 metrics = future.result()
  470|                 score   = fitness(metrics)
  471|                 elapsed = time.perf_counter() - t0
  472| 
  473|                 res = TunerResult(self.iteration, params, metrics, score, elapsed, self.primary_instrument, phase)
  474|                 self.store.add(res)
  475|                 self._print_progress(res, elapsed)
  476| 
  477|                 if self.iteration % self.checkpoint_every == 0:
  478|                     self._checkpoint()

### scripts.training.auto_tuner_gemini_gate:sample_neighbourhood  (scripts/training/auto_tuner_gemini_gate.py:96-108)
   96| def sample_neighbourhood(base: dict, rng: random.Random, perturbation: float = 0.3) -> dict:
   97|     """
   98|     Focused search: start from a good config, randomly perturb each param
   99|     with probability = perturbation. Implements Phase-2 exploitation.
  100|     """
  101|     result = {}
  102|     for k, choices in PARAM_SPACE.items():
  103|         if rng.random() < perturbation:
  104|             result[k] = rng.choice(choices)
  105|         else:
  106|             current = base.get(k, rng.choice(choices))
  107|             result[k] = current if current in choices else min(choices, key=lambda x: abs(x - current))
  108|     return result

### scripts.training.auto_tuner_gemini_gate:fitness  (scripts/training/auto_tuner_gemini_gate.py:153-171)
  153| def fitness(metrics: dict) -> float:
  154|     """Composite score with LLM semantic gating."""
  155|     base_score = _compute_base_score(metrics)
  156| 
  157|     _llm_trigger = _LLM_GATE.get("base_score_trigger",    0.1)
  158|     _llm_reject  = _LLM_GATE.get("hard_reject_threshold", 0.2)
  159|     _llm_blend   = _LLM_GATE.get("blend_weights",         [0.7, 0.3])
  160| 
  161|     if base_score <= _llm_trigger:
  162|         return round(base_score, 6) if base_score != -999.0 else -999.0
  163| 
  164|     llm_weight = llm_score(metrics)
  165| 
  166|     if llm_weight < _llm_reject:
  167|         tuner_log.info(f"LLM hard-rejected config (base_score={base_score:.3f}).")
  168|         return -999.0
  169| 
  170|     final_score = base_score * (_llm_blend[0] + _llm_blend[1] * llm_weight)
  171|     return round(final_score, 6)

### scripts.training.auto_tuner_gemini_gate:_compute_base_score  (scripts/training/auto_tuner_gemini_gate.py:126-151)
  126| def _compute_base_score(metrics: dict) -> float:
  127|     """Original quantitative fitness logic."""
  128|     n   = metrics.get("approved_trades", 0)
  129|     exp = metrics.get("expansions", 0)
  130|     ret = metrics.get("retests",    0)
  131| 
  132|     _exp_floor = _TUNER_CFG.get("expansion_quality_min_count", 20)
  133|     _ret_ratio = _TUNER_CFG.get("expansion_quality_min_ratio", 0.05)
  134|     if exp > _exp_floor and (ret / exp) < _ret_ratio:
  135|         return -999.0
  136| 
  137|     if n < TRADE_COUNT_FLOOR:
  138|         return -999.0
  139| 
  140|     exp_rr  = metrics.get("expectancy_rr", 0.0)
  141|     wr      = metrics.get("win_rate", 0.0)
  142|     dd      = metrics.get("max_drawdown_pct", 1.0)
  143|     tc_norm = min(n / TRADE_COUNT_TARGET, 1.0)
  144| 
  145|     score = (
  146|         _FW.get("expectancy_rr",    0.50) * exp_rr +
  147|         _FW.get("win_rate",         0.20) * wr +
  148|         _FW.get("trade_count_norm", 0.20) * tc_norm +
  149|         _FW.get("drawdown",         0.10) * (1.0 - dd)
  150|     )
  151|     return score

### scripts.training.auto_tuner_gemini_gate:AutoTuner._print_progress  (scripts/training/auto_tuner_gemini_gate.py:509-514)
  509|     def _print_progress(self, r: TunerResult, elapsed: float):
  510|         m = r.metrics
  511|         status = "OK " if r.score > -999 else ("BCK" if m.get("expansions",0)>20 and m.get("retests",0)==0 else "LOW")
  512|         print(f"  [{status}] iter={r.iteration:>4}  score={r.score:>+.4f}  "
  513|               f"exp={m.get('expectancy_rr',0):>+.3f}R  wr={m.get('win_rate',0):.0%}  "
  514|               f"n={m.get('approved_trades',0):>3}  t={elapsed:.1f}s")
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner_gemini_gate:AutoTuner._run_oos_validation  scripts/training/auto_tuner_gemini_gate.py:480  `def _run_oos_validation(self) -> None:`  - Phase 4: Test top 10 configs on the held-out OOS data split.
- scripts.training.auto_tuner_gemini_gate:AutoTuner._run_cross_validation  scripts/training/auto_tuner_gemini_gate.py:503  `def _run_cross_validation(self) -> None:`
- scripts.training.auto_tuner_gemini_gate:AutoTuner._save_final_report  scripts/training/auto_tuner_gemini_gate.py:519  `def _save_final_report(self):`
- config_layer.llm_scorer:llm_score  src/config_layer/llm_scorer.py:112  `def llm_score(metrics: dict, endpoint: str = SERVER_URL) -> float:`  - Score a metrics dict via the local inference server with Groq fallback.
TRIVIAL (omitted, <= 4 lines): sample_random, AutoTuner._checkpoint

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.best[3], ?.is_duplicate[3], ?.mark_seen[3], ?.save[7], ?.top_20pct_configs[3]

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


============================== PACKET D-0622 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0622 (tier D) - root scripts.training.auto_tuner_gemini_gate:AutoTuner.run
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AutoTuner._run_oos_validation -> AutoTuner._params_str -> AutoTuner._run_cross_validation [i] -> AutoTuner._save_final_report [i] -> main [i] -> AutoTuner.__init__ -> ResultStore.__init__
- Called from: scripts.training.auto_tuner_gemini_gate:AutoTuner.run

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner_gemini_gate:AutoTuner._run_oos_validation  (scripts/training/auto_tuner_gemini_gate.py:480-501)
  480|     def _run_oos_validation(self) -> None:
  481|         """Phase 4: Test top 10 configs on the held-out OOS data split."""
  482|         print(f"\n  Phase 4: OUT-OF-SAMPLE VALIDATION (OOS)")
  483|         print(f"  {'─'*60}")
  484| 
  485|         top10 = self.store.top_n(10)
  486|         with concurrent.futures.ProcessPoolExecutor(max_workers=self.max_workers) as executor:
  487|             future_to_res = {
  488|                 executor.submit(
  489|                     run_backtest, r.params, self.primary_csv, self.primary_instrument,
  490|                     self.base_bt_config, str(self.output_dir / "runs_gemini_pro"), self.train_end_idx, self.total_candles
  491|                 ): r for r in top10
  492|             }
  493| 
  494|             for future in concurrent.futures.as_completed(future_to_res):
  495|                 orig_res = future_to_res[future]
  496|                 metrics = future.result()
  497|                 score   = fitness(metrics)
  498|                 
  499|                 oos_res = TunerResult(self.iteration, orig_res.params, metrics, score, 0.0, self.primary_instrument, "oos_validation")
  500|                 self.store.add(oos_res)
  501|                 print(f"  [OOS ] score={score:>+.4f}  exp={metrics.get('expectancy_rr',0):>+.3f}R  n={metrics.get('approved_trades',0):>3}  {self._params_str(orig_res.params)}")

### scripts.training.auto_tuner_gemini_gate:AutoTuner._save_final_report  (scripts/training/auto_tuner_gemini_gate.py:519-525)
  519|     def _save_final_report(self):
  520|         self._checkpoint()
  521|         best = self.store.best()
  522|         if best:
  523|             print(f"\n{'═'*65}\n  BEST CONFIG (score={best.score:+.4f})")
  524|             for k, v in best.params.items(): print(f"    {k:<35} = {v}")
  525|             print(f"{'═'*65}\n")

### scripts.training.auto_tuner_gemini_gate:main  (scripts/training/auto_tuner_gemini_gate.py:535-562)
  535| def main() -> None:
  536|     ap = argparse.ArgumentParser(description="CRT Auto-Tuner [ROBUST V2]")
  537|     ap.add_argument("--csv",         help="Single M15 CSV path")
  538|     ap.add_argument("--instrument",  help="Instrument name (e.g. GBPUSD)")
  539|     ap.add_argument("--data-dir",    default="data", help="Directory with M15 CSVs")
  540|     ap.add_argument("--instruments", nargs="+", help="Instruments to tune (multi mode)")
  541|     ap.add_argument("--output-dir",  default="results/tuner")
  542|     ap.add_argument("--n-iter",      type=int, default=100)
  543|     ap.add_argument("--seed",        type=int, default=42)
  544|     ap.add_argument("--workers",     type=int, default=os.cpu_count() or 4, help="Number of CPU cores to use")
  545|     ap.add_argument("--train-split", type=float, default=1.0, help="Fraction of data for In-Sample (e.g. 0.8)")
  546|     
  547|     args = ap.parse_args()
  548| 
  549|     csv_paths: dict[str, str] = {}
  550|     if args.csv and args.instrument:
  551|         csv_paths[args.instrument.upper()] = args.csv
  552| 
  553|     tuner = AutoTuner(
  554|         csv_paths     = csv_paths,
  555|         output_dir    = args.output_dir,
  556|         n_iter_phase1 = args.n_iter,
  557|         n_iter_phase2 = max(args.n_iter // 2, 20),
  558|         seed          = args.seed,
  559|         max_workers   = args.workers,
  560|         train_split   = args.train_split
  561|     )
  562|     tuner.run()

### scripts.training.auto_tuner_gemini_gate:AutoTuner.__init__  (scripts/training/auto_tuner_gemini_gate.py:377-410)
  377|     def __init__(
  378|         self,
  379|         csv_paths:      dict[str, str],
  380|         output_dir:     str = "results/tuner",
  381|         n_iter_phase1:  int = 100,
  382|         n_iter_phase2:  int = 50,
  383|         seed:           int = 42,
  384|         base_bt_config: Optional[BacktestConfig] = None,
  385|         checkpoint_every: int = 20,
  386|         max_workers:    int = 4,
  387|         train_split:    float = 1.0,  # 1.0 = use all data for training
  388|     ):
  389|         self.csv_paths      = csv_paths
  390|         self.output_dir     = Path(output_dir)
  391|         self.n_iter_phase1  = n_iter_phase1
  392|         self.n_iter_phase2  = n_iter_phase2
  393|         self.rng            = random.Random(seed)
  394|         self.base_bt_config = base_bt_config
  395|         self.checkpoint_every = checkpoint_every
  396|         self.max_workers    = max_workers
  397|         self.train_split    = train_split
  398| 
  399|         self.store     = ResultStore()
  400|         self.iteration = 0
  401| 
  402|         self.primary_instrument = next(iter(csv_paths))
  403|         self.primary_csv        = csv_paths[self.primary_instrument]
  404| 
  405|         # Pre-calculate data splits for Out-Of-Sample validation
  406|         self.total_candles = CandleLoader(self.primary_csv, self.primary_instrument).count()
  407|         self.train_end_idx = int(self.total_candles * self.train_split)
  408| 
  409|         self.output_dir.mkdir(parents=True, exist_ok=True)
  410|         self.best_score = -999
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner_gemini_gate:fitness  scripts/training/auto_tuner_gemini_gate.py:153  `def fitness(metrics: dict) -> float:`  - Composite score with LLM semantic gating.
- scripts.training.auto_tuner_gemini_gate:AutoTuner._checkpoint  scripts/training/auto_tuner_gemini_gate.py:516  `def _checkpoint(self):`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
TRIVIAL (omitted, <= 4 lines): AutoTuner._params_str, AutoTuner._run_cross_validation, ResultStore.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.best[3], ?.top_n[3]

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


============================== PACKET D-0623 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0623 (tier D) - root scripts.training.auto_tuner_multi:log_event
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): log_event -> TunerResult.to_dict [i] -> _TunerJSONEncoder.default [i] -> ResultStore.add [i] -> ResultStore.mark_seen -> params_to_key -> ResultStore.is_duplicate [i] -> ResultStore.top_n [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner_multi:TunerResult.to_dict  (scripts/training/auto_tuner_multi.py:492-504)
  492|     def to_dict(self) -> dict:
  493|         return {
  494|             "iteration":           self.iteration,
  495|             "phase":               self.phase,
  496|             "instrument":          self.instrument,
  497|             "score":               self.score,
  498|             "consistency_penalty": self.consistency_penalty,
  499|             "params":              self.params,
  500|             "metrics":             self.metrics,
  501|             "instrument_results":  self.instrument_results,
  502|             "config_snapshot":     self.config_snapshot,
  503|             "elapsed_s":           round(self.elapsed_s, 2),
  504|         }

### scripts.training.auto_tuner_multi:_TunerJSONEncoder.default  (scripts/training/auto_tuner_multi.py:509-516)
  509|     def default(self, o):
  510|         if isinstance(o, _dt.time):
  511|             return o.strftime("%H:%M:%S")
  512|         if isinstance(o, _dt.datetime):
  513|             return o.isoformat()
  514|         if isinstance(o, _dt.date):
  515|             return o.isoformat()
  516|         return super().default(o)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner_multi:ResultStore.valid  scripts/training/auto_tuner_multi.py:534  `def valid(self) -> list[TunerResult]:`
TRIVIAL (omitted, <= 4 lines): log_event, ResultStore.add, ResultStore.mark_seen, params_to_key, ResultStore.is_duplicate, ResultStore.top_n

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


============================== PACKET D-0624 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0624 (tier D) - root scripts.training.auto_tuner_multi:evaluate_params_multi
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): evaluate_params_multi -> _run_single_instrument -> _prebuilt_features -> fitness_single -> _compute_base_score -> fitness_multi
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner_multi:evaluate_params_multi  (scripts/training/auto_tuner_multi.py:418-472)
  418| def evaluate_params_multi(
  419|     params:        dict,
  420|     csv_paths:     dict[str, str],          # {instrument: csv_path}
  421|     base_bt_config: Optional[BacktestConfig],
  422|     output_dir:    str,
  423|     start_indices: dict[str, int],          # per-instrument train start idx
  424|     end_indices:   dict[str, int],          # per-instrument train end idx
  425|     weights:       Optional[dict[str, float]] = None,
  426|     use_llm:       bool = True,
  427| ) -> dict:
  428|     """
  429|     Top-level worker executed in a child process.
  430| 
  431|     Evaluates params across ALL instruments, then combines scores.
  432| 
  433|     Returns a replay-safe result dict.
  434|     """
  435|     instrument_metrics:   dict[str, dict]  = {}
  436|     instrument_scores:    dict[str, float] = {}
  437|     config_snapshots:     dict[str, dict]  = {}
  438| 
  439|     for instrument, csv_path in csv_paths.items():
  440|         if not csv_path or not Path(csv_path).exists():
  441|             tuner_log.warning(f"[{instrument}] CSV not found: {csv_path} — skipping.")
  442|             instrument_scores[instrument]   = -999.0
  443|             instrument_metrics[instrument]  = {"error": "csv_not_found"}
  444|             config_snapshots[instrument]    = {}
  445|             continue
  446| 
  447|         metrics, snapshot = _run_single_instrument(
  448|             params, csv_path, instrument, base_bt_config, output_dir,
  449|             start_indices.get(instrument, 0),
  450|             end_indices.get(instrument, 0),
  451|         )
  452|         score = fitness_single(metrics, use_llm=use_llm)
  453| 
  454|         instrument_metrics[instrument]  = metrics
  455|         instrument_scores[instrument]   = score
  456|         config_snapshots[instrument]    = snapshot
  457| 
  458|     final_score, consistency = fitness_multi(instrument_scores, weights=weights)
  459| 
  460|     return {
  461|         "params":              params,
  462|         "instrument_results":  {
  463|             inst: {
  464|                 "score":   instrument_scores.get(inst, -999.0),
  465|                 "metrics": instrument_metrics.get(inst, {}),
  466|             }
  467|             for inst in csv_paths
  468|         },
  469|         "final_score":         final_score,
  470|         "consistency_penalty": consistency,
  471|         "config_snapshot":     config_snapshots,   # per-instrument CRTConfig snapshot
  472|     }

### scripts.training.auto_tuner_multi:_run_single_instrument  (scripts/training/auto_tuner_multi.py:293-411)
  293| def _run_single_instrument(
  294|     params:        dict,
  295|     csv_path:      str,
  296|     instrument:    str,
  297|     base_bt_config: Optional[BacktestConfig],
  298|     output_dir:    str,
  299|     start_idx:     int = 0,
  300|     end_idx:       int = 0,
  301| ) -> tuple[dict, dict]:
  302|     """
  303|     Run backtest for ONE instrument with params applied via ConfigBuilder.
  304| 
  305|     Returns
  306|     -------
  307|     (metrics_dict, config_snapshot_dict)
  308|         config_snapshot is a serialisable dict of the CRTConfig used.
  309|     """
  310|     try:
  311|         # Build base config to get valid keys
  312|         base_cfg = ConfigBuilder.from_production(instrument)
  313| 
  314|         # Filter only valid override keys
  315|         valid_params = {
  316|             k: v for k, v in params.items()
  317|             if hasattr(base_cfg, k)
  318|         }
  319| 
  320|         # Optional: warn if anything was dropped
  321|         if len(valid_params) != len(params):
  322|             invalid = set(params) - set(valid_params)
  323|             tuner_log.warning(f"[{instrument}] Invalid params filtered: {invalid}")
  324|         # ── Config via ConfigBuilder ONLY — no crt_config_for_test(), no get_crt_config() ──
  325|         cfg: CRTConfig = ConfigBuilder.from_production(instrument, overrides=valid_params)
  326|         config_snapshot: dict = dataclasses.asdict(cfg)
  327| 
  328|         pip_size = INSTRUMENT_PIP.get(instrument, 0.0001)
  329| 
  330|         if base_bt_config is not None:
  331|             bt_cfg = deepcopy(base_bt_config)
  332|             bt_cfg.crt_config = cfg
  333|             bt_cfg.instrument = instrument
  334|             bt_cfg.pip_size   = pip_size
  335|             if hasattr(bt_cfg, "debug_mode"):
  336|                 bt_cfg.debug_mode = False
  337|         else:
  338|             bt_cfg = BacktestConfig(
  339|                 # Required parameters
  340|                 htf_candles_per_range = 16,
  341|                 slippage_enabled = True,
  342|                 slippage_atr_fraction = 0.08,
  343|                 slippage_seed = 0,
  344|                 simulated_spread_pct = 0.0002,
  345|                 initial_capital = 100000.0,
  346|                 risk_pct_per_trade = 0.01,
  347|                 use_compounding = True,
  348|                 gap_reset_enabled = True,
  349|                 gap_reset_minutes = 120,
  350|                 event_flush_every = 1000,
  351|                 warmup_candles = 100,
  352|                 # Instance parameters
  353|                 instrument = instrument,
  354|                 pip_size = pip_size,
  355|                 crt_config = cfg,
  356|             )
  357|             if "debug_mode" in getattr(BacktestConfig, "__annotations__", {}):
  358|                 bt_cfg.debug_mode = False
  359| 
  360|         loader = CandleLoader(csv_path, instrument)
  361|         # EPIC-84 A3b: the pipeline is param-invariant for a CSV -> built once, reused.
  362|         runner = BacktestRunner(bt_cfg, csv_path=csv_path,
  363|                                 prebuilt_features=_prebuilt_features(bt_cfg, csv_path))
  364|         stream = loader.stream()
  365|         total_candles = loader.count()
  366| 
  367|         if start_idx > 0 or end_idx > 0:
  368|             def _slice(stream_in):
  369|                 for i, c in enumerate(stream_in):
  370|                     if i < start_idx:
  371|                         continue
  372|                     if end_idx > 0 and i >= end_idx:
  373|                         break
  374|                     yield c
  375|             stream      = _slice(stream)
  376|             candle_cnt  = (end_idx if end_idx > 0 else total_candles) - start_idx
  377|         else:
  378|             candle_cnt = total_candles
  379| 
  380|         m  = runner.run(stream, candle_cnt, output_dir=output_dir)
  381|         fc = m.funnel_counts if hasattr(m, "funnel_counts") else {}
  382| 
  383|         expectancy_rr = getattr(m, "expectancy_rr", getattr(m, "avg_rr_net", 0.0))
  384|         total_pnl_rr_net = getattr(m, "total_pnl_rr_net", getattr(m, "total_pnl_rr", 0.0))
  385|         max_drawdown_pct = getattr(m, "max_drawdown_pct", getattr(m, "max_drawdown", 0.0))
  386|         avg_rr_net = getattr(m, "avg_rr_net", expectancy_rr)
  387| 
  388|         metrics = {
  389|             "approved_trades":  getattr(m, "approved_trades", 0),
  390|             "win_rate":         round(getattr(m, "win_rate", 0.0), 4),
  391|             "expectancy_rr":    round(expectancy_rr, 4),
  392|             "total_pnl_rr_net": round(total_pnl_rr_net, 4),
  393|             "max_drawdown_pct": round(max_drawdown_pct, 4),
  394|             "avg_rr_net":       round(avg_rr_net, 4),
  395|             "expansions":       fc.get("expansion_success", 0),
  396|             "retests":          fc.get("retest_success", 0),
  397|             "sweeps":           fc.get("sweeps_detected", 0),
  398|             "error":            None,
  399|         }
  400|         return metrics, config_snapshot
  401| 
  402|     except Exception as exc:
  403|         tuner_log.warning(f"[{instrument}] backtest failed: {exc}")
  404|         empty_metrics = {
  405|             "approved_trades": 0, "win_rate": 0.0,
  406|             "expectancy_rr": 0.0, "total_pnl_rr_net": 0.0,
  407|             "max_drawdown_pct": 1.0, "avg_rr_net": 0.0,
  408|             "expansions": 0, "retests": 0, "sweeps": 0,
  409|             "error": str(exc),
  410|         }
  411|         return empty_metrics, {}

### scripts.training.auto_tuner_multi:fitness_single  (scripts/training/auto_tuner_multi.py:195-231)
  195| def fitness_single(metrics: dict, use_llm: bool = True) -> float:
  196|     """Composite score for one instrument (base + optional LLM gate)."""
  197|     base_score = _compute_base_score(metrics)
  198| 
  199|     _llm_trigger = _LLM_GATE.get("base_score_trigger",     0.1)
  200|     _llm_reject  = _LLM_GATE.get("hard_reject_threshold",  0.2)
  201|     _llm_blend   = _LLM_GATE.get("blend_weights",          [0.7, 0.3])
  202| 
  203|     if base_score <= _llm_trigger or not use_llm:
  204|         reason = "use_llm=False" if not use_llm else f"base_score={base_score:.4f} ≤ trigger={_llm_trigger}"
  205|         tuner_log.debug("LLM skipped — %s", reason)
  206|         return round(base_score, 6) if base_score != -999.0 else -999.0
  207| 
  208|     tuner_log.info(
  209|         "LLM triggered — base_score=%.4f  metrics: trades=%s wr=%.0f%% exp_rr=%.3fR dd=%.1f%%",
  210|         base_score,
  211|         metrics.get("approved_trades", "?"),
  212|         metrics.get("win_rate", 0) * 100,
  213|         metrics.get("expectancy_rr", 0),
  214|         metrics.get("max_drawdown_pct", 0) * 100,
  215|     )
  216| 
  217|     try:
  218|         llm_weight = llm_score(metrics)
  219|     except Exception:
  220|         llm_weight = 1.0   # fail-open: don't discard a good config on LLM error
  221| 
  222|     if llm_weight < _llm_reject:
  223|         tuner_log.info(f"LLM hard-rejected config (base={base_score:.3f}, llm_weight={llm_weight:.4f}).")
  224|         return -999.0
  225| 
  226|     blended = round(base_score * (_llm_blend[0] + _llm_blend[1] * llm_weight), 6)
  227|     tuner_log.info(
  228|         "LLM accepted — weight=%.4f  base=%.4f → blended=%.4f",
  229|         llm_weight, base_score, blended,
  230|     )
  231|     return blended

### scripts.training.auto_tuner_multi:_compute_base_score  (scripts/training/auto_tuner_multi.py:168-192)
  168| def _compute_base_score(metrics: dict) -> float:
  169|     """Quantitative fitness for a single instrument run."""
  170|     n   = metrics.get("approved_trades", 0)
  171|     exp = metrics.get("expansions", 0)
  172|     ret = metrics.get("retests", 0)
  173| 
  174|     _exp_floor = _TUNER_CFG.get("expansion_quality_min_count", 20)
  175|     _ret_ratio = _TUNER_CFG.get("expansion_quality_min_ratio", 0.05)
  176|     if exp > _exp_floor and ret > 0 and (ret / exp) < _ret_ratio:
  177|         return -999.0
  178|     if n < TRADE_COUNT_FLOOR:
  179|         return -999.0
  180| 
  181|     exp_rr  = metrics.get("expectancy_rr", 0.0)
  182|     wr      = metrics.get("win_rate", 0.0)
  183|     dd      = metrics.get("max_drawdown_pct", 1.0)
  184|     tc_norm = min(n / TRADE_COUNT_TARGET, 1.0)
  185| 
  186|     score = (
  187|         _FW.get("expectancy_rr",    0.50) * exp_rr +
  188|         _FW.get("win_rate",         0.20) * wr +
  189|         _FW.get("trade_count_norm", 0.20) * tc_norm +
  190|         _FW.get("drawdown",         0.10) * (1.0 - dd)
  191|     )
  192|     return score

### scripts.training.auto_tuner_multi:fitness_multi  (scripts/training/auto_tuner_multi.py:234-273)
  234| def fitness_multi(
  235|     per_instrument_scores: dict[str, float],
  236|     weights: Optional[dict[str, float]] = None,
  237| ) -> tuple[float, float]:
  238|     """
  239|     Combine per-instrument scores into one final score with consistency penalty.
  240| 
  241|     Returns
  242|     -------
  243|     (final_score, consistency_penalty)
  244|         final_score = weighted_mean - alpha * std_dev
  245|     """
  246|     valid = {k: v for k, v in per_instrument_scores.items() if v > -999.0}
  247| 
  248|     if not valid:
  249|         return -999.0, 0.0
  250| 
  251|     instruments = list(valid.keys())
  252|     scores      = list(valid.values())
  253| 
  254|     if weights:
  255|         w = [weights.get(inst, INSTRUMENT_WEIGHT_DEFAULT) for inst in instruments]
  256|         total_w = sum(w)
  257|         w = [wi / total_w for wi in w]
  258|     else:
  259|         w = [1.0 / len(scores)] * len(scores)
  260| 
  261|     mean_score = sum(s * wi for s, wi in zip(scores, w))
  262| 
  263|     # Consistency penalty: penalise high variance across markets
  264|     if len(scores) > 1:
  265|         variance   = sum(wi * (s - mean_score) ** 2 for s, wi in zip(scores, w))
  266|         std_dev    = math.sqrt(variance)
  267|     else:
  268|         std_dev = 0.0
  269| 
  270|     consistency_penalty = std_dev
  271|     final_score = mean_score - CONSISTENCY_ALPHA * consistency_penalty
  272| 
  273|     return round(final_score, 6), round(consistency_penalty, 6)
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:BacktestRunner.export_features  src/runtime/backtest_v2.py:2998  `def export_features(self) -> tuple:`  - The built feature frame, for reuse by other runners on the SAME csv_path
- config_layer.llm_scorer:llm_score  src/config_layer/llm_scorer.py:112  `def llm_score(metrics: dict, endpoint: str = SERVER_URL) -> float:`  - Score a metrics dict via the local inference server with Groq fallback.
TRIVIAL (omitted, <= 4 lines): _prebuilt_features

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_production[2], ?.stream[2]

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


============================== PACKET D-0625 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0625 (tier D) - root scripts.training.auto_tuner_multi:ResultStore.best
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ResultStore.best -> ResultStore.valid -> ResultStore.top_20pct_configs [i] -> ResultStore.save [i] -> ResultStore.load [i] -> AutoTuner._params_str [i] -> AutoTuner._save_final_report [i]
- Called from: scripts.training.auto_tuner_multi:AutoTuner._run_oos_validation, scripts.training.auto_tuner_multi:AutoTuner.run, scripts.training.auto_tuner_multi:ResultStore.top_n

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner_multi:ResultStore.top_20pct_configs  (scripts/training/auto_tuner_multi.py:544-549)
  544|     def top_20pct_configs(self) -> list[dict]:
  545|         v = self.valid()
  546|         if not v:
  547|             return []
  548|         cutoff = max(1, len(v) // 5)
  549|         return [r.params for r in sorted(v, key=lambda r: r.score, reverse=True)[:cutoff]]

### scripts.training.auto_tuner_multi:ResultStore.load  (scripts/training/auto_tuner_multi.py:558-564)
  558|     def load(cls, path: str) -> "ResultStore":
  559|         store = cls()
  560|         with open(path) as f:
  561|             data = json.load(f)
  562|         for d in data:
  563|             store.add(TunerResult(**d))
  564|         return store

### scripts.training.auto_tuner_multi:AutoTuner._save_final_report  (scripts/training/auto_tuner_multi.py:822-832)
  822|     def _save_final_report(self) -> None:
  823|         self._checkpoint()
  824|         best = self.store.best()
  825|         if best:
  826|             safe_print(f"\n{'='*65}\n  BEST CONFIG (score={best.score:+.4f}  consistency_penalty={best.consistency_penalty:.4f})")
  827|             for k, v in best.params.items():
  828|                 safe_print(f"    {k:<35} = {v}")
  829|             safe_print(f"\n  Per-instrument breakdown:")
  830|             for inst, data in best.instrument_results.items():
  831|                 safe_print(f"    {inst:<12} score={data.get('score', -999):>+.4f}")
  832|             safe_print(f"{'='*65}\n")
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.training.auto_tuner_multi:AutoTuner._checkpoint  scripts/training/auto_tuner_multi.py:819  `def _checkpoint(self) -> None:`
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
TRIVIAL (omitted, <= 4 lines): ResultStore.best, ResultStore.valid, ResultStore.save, AutoTuner._params_str

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.best[3], cls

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

