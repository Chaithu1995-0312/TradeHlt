EPIC-86 TIER D batch 71 (wave D2): 9 flows, ~1196 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0176 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0176 (tier D) - root scripts.analysis.query_trace:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _bar_matrix_lineage -> _default_report [i]
- Called from: scripts.analysis.query_trace:assert_view_lineage, scripts.analysis.query_trace:main
KNOWN (already recorded - do NOT re-report these):
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.query_trace:_bar_matrix_lineage  (scripts/analysis/query_trace.py:268-286)
  268| def _bar_matrix_lineage(projection: Path) -> dict:
  269|     """corpus_sha256 for a bar_matrix view, read from its sibling run manifest.
  270| 
  271|     `bar_matrix.parquet` carries no run_id/corpus_sha256 COLUMNS (confirmed: its header
  272|     has neither) -- its lineage lives in `manifest.json` beside it, written by
  273|     `build_bar_matrix.py`. Treated as attributable-by-corpus, not by run: bar_matrix has
  274|     no run_id concept at all, it is a per-corpus artifact.
  275|     """
  276|     manifest = projection.parent / "manifest.json"
  277|     try:
  278|         data = json.loads(manifest.read_text(encoding="utf-8"))
  279|     except (OSError, json.JSONDecodeError):
  280|         return {"run_ids": [], "corpus_shas": [], "attributable": False}
  281|     sha = data.get("corpus_sha256")
  282|     return {
  283|         "run_ids": [],
  284|         "corpus_shas": [sha] if sha else [],
  285|         "attributable": bool(sha),
  286|     }

### scripts.analysis.query_trace:_default_report  (scripts/analysis/query_trace.py:333-376)
  333| def _default_report(con, families: list[str]) -> None:
  334|     print("=== projection presence (row counts) ===")
  335|     for fam in families:
  336|         try:
  337|             n = con.execute(f"select count(*) as n from {fam}").fetchone()[0]
  338|             cols = [r[0] for r in con.execute(f"describe {fam}").fetchall()]
  339|             print(f"  {fam}: rows={n:,}  cols={len(cols)}")
  340|         except Exception as exc:  # noqa: BLE001 - descriptive surface, keep going
  341|             print(f"  {fam}: ERROR — {exc}")
  342| 
  343|     if "crt_construction" in families:
  344|         print("\n=== crt_construction by engine_state_after (stratum) ===")
  345|         print(
  346|             con.execute(
  347|                 """
  348|                 select engine_state_after, phase, count(*) as n
  349|                 from crt_construction
  350|                 group by 1, 2
  351|                 order by n desc
  352|                 """
  353|             )
  354|             .df()
  355|             .to_string(index=False)
  356|         )
  357| 
  358|     if "bar_structure" in families:
  359|         print("\n=== bar_structure by crt_state_after (stratum) ===")
  360|         try:
  361|             print(
  362|                 con.execute(
  363|                     """
  364|                     select crt_state_after, count(*) as n
  365|                     from bar_structure
  366|                     group by 1
  367|                     order by n desc
  368|                     """
  369|                 )
  370|                 .df()
  371|                 .to_string(index=False)
  372|             )
  373|         except Exception as exc:  # noqa: BLE001
  374|             print(f"  (skipped: {exc})")
  375| 
  376|     print("\nDESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")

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


============================== PACKET D-0179 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0179 (tier D) - root scripts.analysis.render_chart:_ts
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ts -> main [i] -> build_parser
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.render_chart:_ts  (scripts/analysis/render_chart.py:40-48)
   40| def _ts(raw: str | None) -> datetime | None:
   41|     if not raw:
   42|         return None
   43|     for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
   44|         try:
   45|             return datetime.strptime(raw, fmt)
   46|         except ValueError:
   47|             continue
   48|     raise argparse.ArgumentTypeError(f"unparseable timestamp: {raw!r}")

### scripts.analysis.render_chart:main  (scripts/analysis/render_chart.py:71-159)
   71| def main(argv: list[str] | None = None) -> int:
   72|     args = build_parser().parse_args(argv)
   73|     logging.basicConfig(
   74|         level=logging.INFO if args.verbose else logging.WARNING,
   75|         format="%(levelname)s %(name)s: %(message)s",
   76|     )
   77| 
   78|     inst = args.instrument.upper()
   79|     csv_path = args.csv or f"data/mt5/{inst}_M15.csv"
   80|     run_id = args.run_id or f"run_{datetime.now():%Y%m%d_%H%M%S}"
   81|     out_dir = Path(args.out_dir or f"results/charts/{inst.lower()}_m15/{run_id}")
   82| 
   83|     print(f"[1/5] loading base M15 corpus: {csv_path}")
   84|     base = cs.load_base_candles(csv_path, inst)
   85|     print(f"      {len(base):,} bars  {base[0].timestamp} -> {base[-1].timestamp}")
   86| 
   87|     # CRT states are resolved on the M15 BASE (the engine runs on M15), then projected
   88|     # onto the requested timeframe at bucket close.
   89|     if args.overlay == "crt":
   90|         print(f"[2/5] resolving CRT states under ACTIVE_VERSION "
   91|               f"(runs the spine; first call is slow)")
   92|         track = co.resolve_states(inst, csv_path, [b.timestamp for b in base])
   93|         print(f"      {track.source}  transitions={track.transitions} "
   94|               f"offset={track.offset}")
   95|         if not track.resolved:
   96|             print("      NOTE: bars will render uncoloured; the legend records why.")
   97|         base_states, source = track.states, track.source
   98|         base_transitions = track.transitions or None
   99|     else:
  100|         base_states = [cs.CRT_UNAVAILABLE] * len(base)
  101|         source = "NONE"
  102|         base_transitions = None
  103| 
  104|     print(f"[3/5] aggregating to {args.timeframe}")
  105|     from features.market_calendar import calendar_for_instrument
  106|     _cal = calendar_for_instrument(inst)     # market calendar of the INSTRUMENT, not the broker
  107|     htf = cs.to_timeframe(base, args.timeframe, _cal)
  108|     htf_states = cs.downsample_states(base, base_states, htf, args.timeframe, _cal)
  109| 
  110|     # `base_span` must track the SAME window as `htf`, otherwise the aliasing check
  111|     # divides a full-corpus base count by a windowed bucket count and reports nonsense
  112|     # (measured: H1 over a 3-month window claimed 32.3 base bars per bucket, vs 4).
  113|     # BOTH sides of the dwell ratio must cover the same window: base bar count AND the
  114|     # transition count. Windowing only one of them is what produced nonsense figures
  115|     # (H1/3-month: 32.3 base bars per bucket vs the true 4; then a 1.11-bar dwell from a
  116|     # full-corpus transition count over a windowed base).
  117|     base_win = base
  118|     base_states_win = base_states
  119|     if args.start or args.end:
  120|         htf, keep = cs.slice_window(htf, args.start, args.end)
  121|         htf_states = [htf_states[i] for i in keep]
  122|         base_win, keep_b = cs.slice_window(base, args.start, args.end)
  123|         base_states_win = [base_states[i] for i in keep_b]
  124|     base_span = len(base_win)
  125|     if base_transitions is not None:
  126|         base_transitions = sum(
  127|             1 for i in range(1, len(base_states_win))
  128|             if base_states_win[i] != base_states_win[i - 1]
  129|         ) or None
  130|     if not htf:
  131|         print("ERROR: window selected zero bars", file=sys.stderr)
  132|         return 2
  133|     print(f"      {len(htf):,} {args.timeframe} bars")
  134| 
  135|     series = cs.ChartSeries(
  136|         instrument=inst,
  137|         timeframe=args.timeframe,
  138|         bars=htf,
  139|         crt_state=htf_states,
  140|         crt_state_source=source,
  141|         config_pin=cs.build_config_pin(inst, csv_path),
  142|         # Base-series facts so the export can judge whether this timeframe undersamples
  143|         # the CRT state process (see chart_series.crt_aliasing).
  144|         base_bars=base_span,
  145|         base_transitions=base_transitions,
  146|     )
  147| 
  148|     print(f"[4/5] rendering ({args.fmt})")
  149|     files = rd.render_tiles(series, out_dir, bars_per_tile=args.bars_per_tile,
  150|                             fmt=args.fmt, show_volume=not args.no_volume)
  151| 
  152|     print(f"[5/5] writing export pack")
  153|     cs.write_export(series, out_dir, chart_files=files)
  154| 
  155|     print(f"\nOK  {out_dir}")
  156|     for f in files:
  157|         print(f"    {f}")
  158|     print("    series.csv  legend.json  config_pin.json  INDEX.md")
  159|     return 0

### scripts.analysis.render_chart:build_parser  (scripts/analysis/render_chart.py:51-68)
   51| def build_parser() -> argparse.ArgumentParser:
   52|     p = argparse.ArgumentParser(
   53|         description="Render own-corpus OHLC charts (INFRA-CPC-V1 A0).")
   54|     p.add_argument("--instrument", default="XAUUSD")
   55|     p.add_argument("--timeframe", default="D1", choices=list(cs.TIMEFRAMES))
   56|     p.add_argument("--csv", default=None,
   57|                    help="base M15 corpus (default data/mt5/<INSTRUMENT>_M15.csv)")
   58|     p.add_argument("--from", dest="start", type=_ts, default=None)
   59|     p.add_argument("--to", dest="end", type=_ts, default=None)
   60|     p.add_argument("--bars-per-tile", type=int, default=None,
   61|                    help="split into tiles of N bars (default: one tile)")
   62|     p.add_argument("--overlay", choices=("crt", "none"), default="crt")
   63|     p.add_argument("--format", dest="fmt", choices=("png", "svg"), default="png")
   64|     p.add_argument("--no-volume", action="store_true")
   65|     p.add_argument("--out-dir", default=None)
   66|     p.add_argument("--run-id", default=None)
   67|     p.add_argument("-v", "--verbose", action="store_true")
   68|     return p
STUBS (callees outside this flow - signature + first docstring line only)
- charts.chart_series:load_base_candles  src/charts/chart_series.py:105  `def load_base_candles(csv_path: str | Path, instrument: str) -> list[Candle]:`  - Stream the M15 base corpus through the governed loader.
- charts.crt_overlay:resolve_states  src/charts/crt_overlay.py:293  `def resolve_states(`  - Resolve the per-base-bar CRT track, degrading honestly on any failure.
- features.market_calendar:calendar_for_instrument  src/features/market_calendar.py:107  `def calendar_for_instrument(symbol: Optional[str]) -> CalendarSpec:`
- charts.chart_series:to_timeframe  src/charts/chart_series.py:115  `def to_timeframe(base: Sequence[Candle], timeframe: str, calendar=None) -> list[Candle]:`  - Aggregate M15 `base` (canonical UTC) to `timeframe`. M15 is a pass-through copy.
- charts.chart_series:downsample_states  src/charts/chart_series.py:128  `def downsample_states(`  - Project per-M15 CRT states onto `htf` bars: state as of each bucket's LAST child.
- charts.chart_series:slice_window  src/charts/chart_series.py:158  `def slice_window(`  - Inclusive [start, end] window. Returns (bars, original indices).
- charts.chart_series:build_config_pin  src/charts/chart_series.py:179  `def build_config_pin(`  - ACTIVE_VERSION + config hash + corpus identity, PLUS (G4, 2026-09-10) the
- charts.render:render_tiles  src/charts/render.py:240  `def render_tiles(`  - Render `series` as one or more tiles. Returns the filenames written.
- charts.chart_series:write_export  src/charts/chart_series.py:343  `def write_export(series: ChartSeries, out_dir: str | Path,`  - Write the §3.3 pack: series.csv + legend.json + config_pin.json + INDEX.md.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
charts.chart_series.ChartSeries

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


============================== PACKET D-0180 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0180 (tier D) - root scripts.analysis.research_dag_provenance:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): parse_session_entries -> era_of [i] -> classify [i] -> _clean_path -> rollup [i] -> _pct
- Called from: scripts.analysis.research_dag_provenance:build_decisions, scripts.analysis.research_dag_provenance:build_payload

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.research_dag_provenance:parse_session_entries  (scripts/analysis/research_dag_provenance.py:127-156)
  127| def parse_session_entries(text: str, source: str) -> list[dict]:
  128|     """Split a SESSION LOG file into entries.
  129| 
  130|     Mirrors rotate_session_log.parse_log's shape (marker -> next `---` / marker / EOF) with the
  131|     widened marker regex.
  132|     """
  133|     lines = text.splitlines()
  134|     out: list[dict] = []
  135|     i, n = 0, len(lines)
  136|     while i < n:
  137|         if _MARKER_RE.match(lines[i]):
  138|             start = i + 1
  139|             body: list[str] = []
  140|             i += 1
  141|             while i < n and not _HR_RE.match(lines[i]) and not _MARKER_RE.match(lines[i]):
  142|                 body.append(lines[i])
  143|                 i += 1
  144|             if i < n and _HR_RE.match(lines[i]):
  145|                 i += 1
  146|             b = "\n".join(body).rstrip()
  147|             dm, tm = _DATE_RE.search(b), _TOPIC_RE.search(b)
  148|             out.append({
  149|                 "source": source, "line": start,
  150|                 "date": "-".join(dm.groups()) if dm else None,
  151|                 "topic": (tm.group(1).strip() if tm else "")[:240],
  152|                 "body": b,
  153|             })
  154|         else:
  155|             i += 1
  156|     return out

### scripts.analysis.research_dag_provenance:era_of  (scripts/analysis/research_dag_provenance.py:159-168)
  159| def era_of(d: str | None) -> str:
  160|     if not d:
  161|         return "UNDATED"
  162|     if d < ERAS[0][0]:
  163|         return "PRE_TIMELINE"
  164|     label = ERAS[0][1]
  165|     for start, lab in ERAS:
  166|         if d >= start:
  167|             label = lab
  168|     return label

### scripts.analysis.research_dag_provenance:classify  (scripts/analysis/research_dag_provenance.py:355-509)
  355| def classify(node: dict, gt: dict, tracked: set[str]) -> list[dict]:
  356|     """Return one edge record per slot.
  357| 
  358|     Ordered rules; within a slot the BEST resolvable link wins and unresolvable citations are
  359|     recorded separately - a dangling cite never scores EXPLICIT, but it also does not erase a
  360|     resolvable one cited alongside it.
  361|     """
  362|     text, st = node["_text"], node["_structured"]
  363|     edges: list[dict] = []
  364| 
  365|     cited_f = sorted(set(ID_RE["F"].findall(text)))
  366|     cited_h = sorted(set(ID_RE["H"].findall(text)))
  367|     cited_mc = sorted(set(ID_RE["MC"].findall(text)) | set(ID_RE["MP"].findall(text)))
  368|     live_f = [f for f in cited_f if f in gt["findings"]]
  369|     dead_f = [f for f in cited_f if f not in gt["findings"]]
  370|     live_h = [h for h in cited_h if h in gt["hypotheses"]]
  371|     dead_h = [h for h in cited_h if h not in gt["hypotheses"]]
  372|     live_mc = [c for c in cited_mc if c in gt["contracts"]]
  373|     dead_mc = [c for c in cited_mc if c not in gt["contracts"]]
  374| 
  375|     def emit(slot, rule, dst, witness, extra=None):
  376|         e = {"src": node["node_id"], "slot": slot, "dst": dst,
  377|              "class": RULE_CLASS[rule], "rule_id": rule, "witness": witness}
  378|         if extra:
  379|             e.update(extra)
  380|         edges.append(e)
  381| 
  382|     # ---- slot 1: originating hypothesis
  383|     if live_h:
  384|         emit("originating_hypothesis", "E2_INLINE_CITATION", live_h,
  385|              "H-id cited in %s: %s" % (node["source_locator"], ",".join(live_h)))
  386|     elif dead_h:
  387|         emit("originating_hypothesis", "U3_DANGLING_CITATION", [],
  388|              "H-id cited but not in hypothesis registry: " + ",".join(dead_h))
  389|     else:
  390|         via = sorted({h for f in live_f for h in gt["finding_to_hyp"].get(f, [])})
  391|         fams = sorted({fa for f in live_f for fa in gt["finding_to_family"].get(f, [])})
  392|         if via:
  393|             emit("originating_hypothesis", "I1_HYPOTHESIS_BACKSEED", via,
  394|                  "hypothesis_registry.findings[] binds %s -> %s; registry cites the finding, "
  395|                  "no finding cites an H-*" % (",".join(live_f), ",".join(via)))
  396|         elif fams:
  397|             emit("originating_hypothesis", "I2_FAMILY_JUDGEMENT", fams,
  398|                  "research_family_registry cell claims[] binds %s -> %s (self-declared AUTHORED "
  399|                  "JUDGEMENT, verified_against_filesystem=false)" % (",".join(live_f), ",".join(fams)))
  400|         else:
  401|             emit("originating_hypothesis", "U2_NO_CANDIDATE", [], "no H-* reachable by any rule")
  402| 
  403|     # ---- slot 2: originating finding
  404|     if live_f:
  405|         structured_blob = st.get("objective", "") + st.get("authority_granted", "")
  406|         rule = ("E1_STRUCTURED_FIELD"
  407|                 if node["type"] == "DECISION_CH" and any(f in structured_blob for f in live_f)
  408|                 else "E2_INLINE_CITATION")
  409|         emit("originating_finding", rule, live_f,
  410|              "F-id cited in %s: %s" % (node["source_locator"], ",".join(live_f)),
  411|              {"dangling_also_cited": dead_f} if dead_f else None)
  412|     elif dead_f:
  413|         emit("originating_finding", "U3_DANGLING_CITATION", [],
  414|              "F-id cited but absent from data/findings.jsonl: " + ",".join(dead_f))
  415|     else:
  416|         same_day = sorted([f for f, r in gt["findings"].items()
  417|                            if node.get("date") and r.get("validated") == node["date"]])
  418|         if same_day:
  419|             emit("originating_finding", "I3_DATE_COLOCATION", same_day,
  420|                  "finding Validated: == decision date %s; neither cites the other" % node["date"])
  421|         else:
  422|             emit("originating_finding", "U2_NO_CANDIDATE", [], "no F-* reachable by any rule")
  423| 
  424|     # ---- slot 3: originating evidence
  425|     def _is_evidence(p: str) -> bool:
  426|         return (p.startswith(EVIDENCE_PREFIXES)
  427|                 and not p.startswith(EVIDENCE_EXCLUDE_PREFIXES)
  428|                 and p != node["source_path"])
  429| 
  430|     declared = [p for p in st.get("affected_files", []) if _is_evidence(p)]
  431|     inline = sorted({_clean_path(t) for t in PATH_RE.findall(text)
  432|                      if _is_evidence(_clean_path(t))})
  433|     via_finding = sorted({p for f in live_f
  434|                           for p in (gt["findings"][f].get("evidence_paths") or [])})
  435|     if declared:
  436|         live = [p for p in declared if p in tracked]
  437|         dead = [p for p in declared if p not in tracked]
  438|         if live:
  439|             emit("originating_evidence", "E1_STRUCTURED_FIELD", live,
  440|                  "manifest affected_files[] evidence-class entries, git-tracked: %d" % len(live),
  441|                  {"dangling_also_cited": dead} if dead else None)
  442|         else:
  443|             emit("originating_evidence", "U3_DANGLING_CITATION", [],
  444|                  "manifest affected_files[] evidence entries none git-tracked: "
  445|                  + ",".join(dead[:5]))
  446|     elif inline:
  447|         live = [p for p in inline if p in tracked]
  448|         dead = [p for p in inline if p not in tracked]
  449|         if live:
  450|             more = (" (+%d more)" % (len(live) - 1)) if len(live) > 1 else ""
  451|             emit("originating_evidence", "E2_INLINE_CITATION", live,
  452|                  "evidence-class path cited in body and git-tracked: %s%s" % (live[0], more),
  453|                  {"dangling_also_cited": dead} if dead else None)
  454|         else:
  455|             emit("originating_evidence", "U3_DANGLING_CITATION", [],
  456|                  "evidence-class path cited but not git-tracked: " + ",".join(dead[:5]))
  457|     elif via_finding:
  458|         live = [p for p in via_finding if p in tracked]
  459|         if live:
  460|             emit("originating_evidence", "I5_VIA_CITED_FINDING", live,
  461|                  "reached one hop through cited finding(s) %s; the decision itself names no "
  462|                  "evidence artifact" % ",".join(live_f))
  463|         else:
  464|             emit("originating_evidence", "U3_DANGLING_CITATION", [],
  465|                  "cited finding's evidence_paths none git-tracked: " + ",".join(via_finding[:5]))
  466|     elif node["type"] == "DECISION_CLOSURE" and st.get("authoritative_artifact"):
  467|         a = st["authoritative_artifact"]
  468|         if a in tracked:
  469|             emit("originating_evidence", "E1_STRUCTURED_FIELD", [a],
  470|                  "closure_authority_index.authoritative_artifact = " + a)
  471|         else:
  472|             emit("originating_evidence", "U3_DANGLING_CITATION", [],
  473|                  "authoritative_artifact not git-tracked: " + a)
  474|     else:
  475|         overlap = sorted({p for p in st.get("affected_files", []) if p in tracked})
  476|         if overlap:
  477|             emit("originating_evidence", "I4_FILE_OVERLAP", overlap[:20],
  478|                  "manifest affected_files[] carries %d tracked non-evidence-class paths only "
  479|                  "(change targets, not evidence)" % len(overlap))
  480|         else:
  481|             emit("originating_evidence", "U2_NO_CANDIDATE", [], "no evidence artifact reachable")
  482| 
  483|     # ---- slot 4: originating measurement basis
  484|     #  U-rules dominate this slot: a basis that is named but never executed is not a basis.
  485|     contracts_via_finding = (sorted({(gt["findings"][f].get("contract") or "UNKNOWN")
  486|                                      for f in live_f}) if live_f else [])
  487|     named = live_mc or [c for c in contracts_via_finding if c and c != "UNKNOWN"]
  488|     if named:
  489|         unexecuted = [c for c in named if c not in gt["executed_contracts"]]
  490|         if unexecuted:
  491|             emit("originating_measurement_basis", "U4_DECLARED_NOT_EXECUTED", named,
  492|                  "basis named (%s) but measurement_result_log.jsonl proves no run "
  493|                  "(sealed_pass_bound=%s)" % (",".join(named[:4]), gt["sealed_pass_bound"]),
  494|                  {"declared_basis": named})
  495|         else:
  496|             emit("originating_measurement_basis", "E1_STRUCTURED_FIELD", named,
  497|                  "basis named and execution proven in measurement_result_log.jsonl: "
  498|                  + ",".join(named))
  499|     elif dead_mc:
  500|         emit("originating_measurement_basis", "U3_DANGLING_CITATION", [],
  501|              "MC/MP id cited but no contract file resolves: " + ",".join(dead_mc))
  502|     elif contracts_via_finding and all(c == "UNKNOWN" for c in contracts_via_finding):
  503|         emit("originating_measurement_basis", "U1_DECLARED_UNKNOWN", [],
  504|              "cited finding(s) %s carry Contract: UNKNOWN" % ",".join(live_f))
  505|     else:
  506|         emit("originating_measurement_basis", "U2_NO_CANDIDATE", [],
  507|              "no measurement contract reachable by any rule")
  508| 
  509|     return edges

### scripts.analysis.research_dag_provenance:rollup  (scripts/analysis/research_dag_provenance.py:518-640)
  518| def rollup(nodes: list[dict], edges: list[dict], gt: dict, tracked: set[str]) -> dict:
  519|     idx = {n["node_id"]: n for n in nodes}
  520| 
  521|     def cls(pred) -> Counter:
  522|         return Counter(e["class"] for e in edges if pred(e))
  523| 
  524|     overall = Counter(e["class"] for e in edges)
  525|     total = sum(overall.values())
  526| 
  527|     per_slot = {}
  528|     for s in SLOTS:
  529|         c = cls(lambda e, s=s: e["slot"] == s)
  530|         per_slot[s] = {"counts": dict(c), "pct": _pct(c, sum(c.values()))}
  531| 
  532|     per_type = {}
  533|     for t in sorted({n["type"] for n in nodes}):
  534|         c = cls(lambda e, t=t: idx[e["src"]]["type"] == t)
  535|         per_type[t] = {"decisions": sum(1 for n in nodes if n["type"] == t),
  536|                        "counts": dict(c), "pct": _pct(c, sum(c.values()))}
  537| 
  538|     per_era = {}
  539|     for lab in [l for _, l in ERAS] + ["PRE_TIMELINE", "UNDATED"]:
  540|         c = cls(lambda e, lab=lab: idx[e["src"]]["era"] == lab)
  541|         if sum(c.values()):
  542|             per_era[lab] = {"decisions": sum(1 for n in nodes if n["era"] == lab),
  543|                             "counts": dict(c), "pct": _pct(c, sum(c.values()))}
  544| 
  545|     gate6 = {}
  546|     for lab, test in (("pre_gate6", lambda d: bool(d) and d < GATE6_DATE),
  547|                       ("post_gate6", lambda d: bool(d) and d >= GATE6_DATE)):
  548|         c = cls(lambda e, test=test: test(idx[e["src"]].get("date")))
  549|         gate6[lab] = {"decisions": sum(1 for n in nodes if test(n.get("date"))),
  550|                       "counts": dict(c), "pct": _pct(c, sum(c.values()))}
  551| 
  552|     hyp_edges = {e["src"]: e for e in edges if e["slot"] == "originating_hypothesis"}
  553|     reach = Counter()
  554|     for n in nodes:
  555|         e = hyp_edges.get(n["node_id"])
  556|         if not e:
  557|             continue
  558|         if e["class"] == "EXPLICIT":
  559|             reach["explicit_H"] += 1
  560|         if e["rule_id"] == "I1_HYPOTHESIS_BACKSEED":
  561|             reach["inferred_H_via_backseed"] += 1
  562|         if e["rule_id"] == "I2_FAMILY_JUDGEMENT":
  563|             reach["family_question_only"] += 1
  564|         if e["class"] == "UNKNOWN":
  565|             reach["no_hypothesis_reachable"] += 1
  566| 
  567|     first_h = min((h.get("created", "")[:10] for h in gt["hypotheses"].values()), default=None)
  568|     pre_reg = [n for n in nodes if n.get("date") and first_h and n["date"] < first_h
  569|                and hyp_edges.get(n["node_id"], {}).get("class") == "UNKNOWN"]
  570|     tokens: Counter = Counter()
  571|     for n in pre_reg:
  572|         for t in PRE_REGISTRY_TOKEN_RE.findall(n["_text"]):
  573|             tokens[re.sub(r"\s+", " ", t).strip()] += 1
  574| 
  575|     fired = Counter(e["rule_id"] for e in edges)
  576|     dangling: Counter = Counter()
  577|     for e in edges:
  578|         if e["rule_id"] == "U3_DANGLING_CITATION":
  579|             dangling[e["slot"]] += 1
  580|         if e.get("dangling_also_cited"):
  581|             dangling[e["slot"] + "::alongside_resolvable"] += 1
  582| 
  583|     return {
  584|         "totals": {"decisions": len(nodes), "edges": total, "slots_per_decision": len(SLOTS),
  585|                    "conservation_ok": total == len(nodes) * len(SLOTS),
  586|                    "counts": dict(overall), "pct": _pct(overall, total)},
  587|         "per_slot": per_slot, "per_decision_type": per_type, "per_era": per_era,
  588|         "gate6_split": gate6,
  589|         "rule_firings": {r: fired.get(r, 0) for r in sorted(RULE_CLASS)},
  590|         "backward_reachability_to_hypothesis": dict(reach),
  591|         "terminus_census": {
  592|             "first_hypothesis_created": first_h,
  593|             "decisions_before_first_hypothesis_with_no_H_reachable": len(pre_reg),
  594|             "observed_pre_registry_origin_tokens": dict(tokens.most_common(30)),
  595|             "note": "Tokens are EXTRACTED from the decision text, never invented. They name the "
  596|                     "programme a pre-registry decision belongs to; no H-* exists for them.",
  597|         },
  598|         "dangling_citations": dict(sorted(dangling.items())),
  599|         "measurement_layer": {
  600|             "sealed_pass_bound": gt["sealed_pass_bound"],
  601|             "contracts_on_disk": len(gt["contracts"]),
  602|             "contracts_with_proven_execution": len(gt["executed_contracts"]),
  603|             "findings_contract_declared_unknown": sum(
  604|                 1 for r in gt["findings"].values()
  605|                 if r.get("contract_present") and r.get("contract") == "UNKNOWN"),
  606|             "findings_contract_field_absent": sorted(
  607|                 f for f, r in gt["findings"].items() if not r.get("contract_present")),
  608|             "findings_contract_named": sorted(
  609|                 [f, r.get("contract")] for f, r in gt["findings"].items()
  610|                 if r.get("contract_present") and r.get("contract") != "UNKNOWN"),
  611|             "findings_contract_named_sha_only": sorted(
  612|                 f for f, r in gt["findings"].items()
  613|                 if isinstance(r.get("contract"), str)
  614|                 and r["contract"] not in ("UNKNOWN",)
  615|                 and not r["contract"].startswith(("MC-", "MP-"))),
  616|             "findings_contract_resolved_by_content_hash": sorted(
  617|                 [f, r["contract"], r["contract_sha256_cited"]]
  618|                 for f, r in gt["findings"].items() if r.get("contract_sha256_cited")),
  619|             "note": "A sha-only Contract that matches no sealed instance's CONTENT resolves to "
  620|                     "nothing and is counted as named, never as executed. One that DOES match is "
  621|                     "resolved to the id it names (recorded in findings_contract_resolved_by_"
  622|                     "content_hash); resolution is still not execution.",
  623|         },
  624|         "corpus_integrity": {
  625|             "manifests_impact": len(gt["manifests"]),
  626|             "manifests_with_completion": sum(1 for c in gt["manifests"] if c in gt["completions"]),
  627|             "findings": len(gt["findings"]), "hypotheses": len(gt["hypotheses"]),
  628|             "findings_export_missing_fields": gt["export_missing_fields"],
  629|             "findings_export_missing_fields_note":
  630|                 "governance.findings_export._FIELDS omits these, so data/findings.jsonl - the "
  631|                 "GENERATED machine-readable findings view - cannot answer them at all. This "
  632|                 "extractor reads them from the authoritative doc instead.",
  633|             "findings_bound_to_any_hypothesis": len(gt["finding_to_hyp"]),
  634|             "finding_evidence_path_refs": sum(
  635|                 len(r.get("evidence_paths") or []) for r in gt["findings"].values()),
  636|             "finding_evidence_path_refs_untracked": sum(
  637|                 1 for r in gt["findings"].values()
  638|                 for p in (r.get("evidence_paths") or []) if p not in tracked),
  639|         },
  640|     }
TRIVIAL (omitted, <= 4 lines): _clean_path, _pct

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], _is_evidence, cls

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


============================== PACKET D-0182 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0182 (tier D) - root scripts.analysis.rr_confidence_probe:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _target_calibration_table -> _render_md [i]
- Called from: scripts.analysis.rr_confidence_probe:main
KNOWN (already recorded - do NOT re-report these):
- F-044: The RR-fusion confidence gate is MIS-SPECIFIED for its dimensionality — it bypasses to Gaussian on 100% of inputs including in-sample (refin

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.rr_confidence_probe:_target_calibration_table  (scripts/analysis/rr_confidence_probe.py:101-115)
  101| def _target_calibration_table(d: np.ndarray, dof: int, targets) -> list:
  102|     """CANONICAL mechanism: target_bypass_fraction -> empirical cut -> express as (chi2_p, dof_scaled_max,
  103|     percentile_cut). All three parameterize the SAME empirical cut = quantile(1 - target)."""
  104|     out = []
  105|     for t in targets:
  106|         cut = float(np.quantile(d, 1.0 - t))              # the empirical cut that yields `t` bypass
  107|         out.append({
  108|             "target_bypass_pct": round(t * 100, 4),
  109|             "empirical_d_sq_cut": round(cut, 4),
  110|             "achieved_bypass_pct": round(float(np.mean(d > cut)) * 100, 4),
  111|             "as_chi2_p": float(f"{_chi2_sf(cut, dof):.6g}"),
  112|             "as_dof_scaled_max": round(cut / dof, 4) if dof > 0 else None,
  113|             "as_percentile_cut": round(cut, 4),
  114|         })
  115|     return out

### scripts.analysis.rr_confidence_probe:_render_md  (scripts/analysis/rr_confidence_probe.py:318-363)
  318| def _render_md(r: dict) -> str:
  319|     fv = r["full_vector_path_1A"]
  320|     st = r["static_dof_validation_1B"]
  321|     gc = r["gate_constants"]
  322|     xc = r["faithfulness_crosscheck"]
  323|     lines = [
  324|         "# RR Confidence-Gate Probe (Track 1)",
  325|         "",
  326|         f"**Model:** `{r['model_path']}`  **Dataset:** `{r['dataset']}`  **n={r['n_samples']}×{r['n_features']}**",
  327|         "",
  328|         "## Gate constants",
  329|         f"- confidence_bypass_threshold = {gc['confidence_bypass_threshold']} → needs **d_sq < {gc['d_sq_needed_to_pass']}** to pass",
  330|         f"- mahal_clip = {gc['mahal_clip']};  effective dof = **{gc['effective_dof']}**;  theory E[d_sq] ≈ dof",
  331|         "",
  332|         "## 1B — static dof validation",
  333|         f"- len(conf_mu)={st['len_conf_mu']}, conf_P rows={st['len_conf_P_rows']}, col widths={st['conf_P_col_widths']}",
  334|         f"- zero_indices (n={st['n_zero_indices']}) = {st['zero_indices']}",
  335|         f"- constant-zero columns = {st['constant_zero_columns']}",
  336|         f"- PASS_dims_38={st['PASS_dims_38']}  PASS_zeroed_cols_match={st['PASS_zeroed_cols_match']}",
  337|         "",
  338|         "## 1A — full-vector in-sample result (DECISIVE)",
  339|         f"- **in-sample bypass fraction = {fv['in_sample_bypass_fraction']:.4%}**",
  340|         f"- d_sq (unclipped): {fv['d_sq_unclipped_percentiles']}",
  341|         f"- confidence: {fv['confidence_percentiles']}",
  342|         "",
  343|         "## Legacy 3-feature stub (contrast)",
  344|         f"- bypass fraction = {r['legacy_3feature_stub_path']['bypass_fraction']:.4%} "
  345|         f"(n={r['legacy_3feature_stub_path']['n_evaluated']})",
  346|         "",
  347|         "## Empirical calibration (CANONICAL: target bypass → empirical cut)",
  348|         "empirical d_sq CDF vs theory χ²(dof): "
  349|         + ", ".join(f"{k}={v}" for k, v in r["empirical_calibration"]["empirical_d_sq_cdf"].items()),
  350|         "",
  351|         "| target bypass | empirical d_sq cut | achieved | as chi2_p | as dof_scaled_max |",
  352|         "|---|---|---|---|---|",
  353|         *[f"| {row['target_bypass_pct']}% | {row['empirical_d_sq_cut']} | {row['achieved_bypass_pct']}% "
  354|           f"| {row['as_chi2_p']} | {row['as_dof_scaled_max']} |"
  355|           for row in r["empirical_calibration"]["CANONICAL_target_to_threshold"]],
  356|         "",
  357|         "## Faithfulness cross-check vs engine.predict()",
  358|         f"- max |Δconfidence| = {xc['max_confidence_abs_err_vs_predict']:.2e}; status agreement = {xc['status_agreement']}",
  359|         "",
  360|         f"## GATE — {r['GATE']['criterion']}",
  361|         f"- **PASS = {r['GATE']['PASS']}**",
  362|     ]
  363|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.rr.rr_trained:_chi2_sf  src/config_layer/rr/rr_trained.py:112  `def _chi2_sf(x: float, dof: int) -> float:`  - Survival function P(χ²_dof > x) = Q(dof/2, x/2), regularized upper incomplete gamma.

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


============================== PACKET D-0191 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0191 (tier D) - root scripts.analysis.script_census:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.script_census:main  (scripts/analysis/script_census.py:30-67)
   30| def main(argv: Optional[list[str]] = None) -> int:
   31|     ap = argparse.ArgumentParser(description="SITS script census (observe + write-stubs)")
   32|     ap.add_argument("--repo-root", default=str(_ROOT), help="Repository root")
   33|     ap.add_argument(
   34|         "--write-stubs",
   35|         metavar="PATH",
   36|         help="Merge path-stable stubs JSONL",
   37|     )
   38|     ap.add_argument("--json", metavar="PATH", help="Write census summary JSON")
   39|     ap.add_argument(
   40|         "--include-src-cli",
   41|         action="store_true",
   42|         help="Also inventory src/**/*.py with __main__",
   43|     )
   44|     ap.add_argument(
   45|         "--timestamp",
   46|         default=DEFAULT_STUB_TS,
   47|         help="Pinned timestamp for NEW stub rows only",
   48|     )
   49|     args = ap.parse_args(argv)
   50| 
   51|     root = Path(args.repo_root).resolve()
   52|     discovered = discover_paths(root, include_src_cli=args.include_src_cli)
   53|     report = census_report(discovered)
   54|     print(json.dumps(report, indent=2))
   55| 
   56|     if args.write_stubs:
   57|         stubs = write_stubs(Path(args.write_stubs), discovered, timestamp=args.timestamp)
   58|         print(f"Wrote {len(stubs)} stub records → {args.write_stubs}", file=sys.stderr)
   59| 
   60|     if args.json:
   61|         outp = Path(args.json)
   62|         outp.parent.mkdir(parents=True, exist_ok=True)
   63|         payload = {**report, "files": [asdict(f) for f in discovered]}
   64|         outp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
   65|         print(f"Wrote census JSON → {args.json}", file=sys.stderr)
   66| 
   67|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- governance.script_census:discover_paths  src/governance/script_census.py:124  `def discover_paths(`  - Walk scripts/** + root *.py; optional src/** with __main__.
- governance.script_census:census_report  src/governance/script_census.py:246  `def census_report(discovered: list[DiscoveredFile]) -> dict:`
- governance.script_census:write_stubs  src/governance/script_census.py:188  `def write_stubs(`  - Path-stable merge (K14/K19). Preserve SCR ids; max+1 only for new paths.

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


============================== PACKET D-0194 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0194 (tier D) - root scripts.analysis.semantic_layer_validation:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _native -> _verify_geometry -> _feature_stats -> _distribution -> _transition_matrix -> _run_lengths -> _contradiction_scan
- Called from: scripts.analysis.semantic_layer_validation:_bar_evidence, scripts.analysis.semantic_layer_validation:_cooccurrence, scripts.analysis.semantic_layer_validation:_latching_analysis, scripts.analysis.semantic_layer_validation:_wick_analysis
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.semantic_layer_validation:main  (scripts/analysis/semantic_layer_validation.py:380-491)
  380| def main() -> int:
  381|     ap = argparse.ArgumentParser(description=__doc__,
  382|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  383|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
  384|     ap.add_argument("--start", default="2024-05-23",
  385|                     help="First trading day of the window (YYYY-MM-DD). Default 2024-05-23 "
  386|                          "(first FULL trading day after the 78-row warmup).")
  387|     ap.add_argument("--trading-days", type=int, default=7)
  388|     ap.add_argument("--output-dir", default="results/feature_trace")
  389|     args = ap.parse_args()
  390| 
  391|     csv_path = Path(args.csv) if Path(args.csv).is_absolute() else ROOT / args.csv
  392|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  393|     raw = _corpus_load(csv_path, sequence_check=False).frame()
  394|     csv_sha = _sha256(csv_path)
  395| 
  396|     from config_layer.production_config import get_active_version, get_prod_section
  397|     prod_version = get_active_version()
  398|     fp_cfg = get_prod_section("feature_pipeline")
  399| 
  400|     # ── STANDARD production path ──
  401|     pipe = FeaturePipeline(raw.copy(), cfg=fp_cfg)
  402|     df, _vectors = pipe.run()
  403|     df = df.copy()
  404|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  405|     df["ref_high"] = df["last_swing_high_price"].shift(1)
  406|     df["ref_low"] = df["last_swing_low_price"].shift(1)
  407| 
  408|     # Select exactly N consecutive TRADING days (days present in the data) from --start.
  409|     all_days = sorted({d for d in df["timestamp"].dt.date})
  410|     start_date = pd.to_datetime(args.start).date()
  411|     later = [d for d in all_days if d >= start_date]
  412|     if len(later) < args.trading_days:
  413|         print(f"ERROR: only {len(later)} trading days available from {start_date}", file=sys.stderr)
  414|         return 1
  415|     chosen_days = later[:args.trading_days]
  416|     w = df[df["timestamp"].dt.date.isin(chosen_days)].copy().reset_index(drop=True)
  417| 
  418|     if len(set(w["timestamp"].dt.date)) != args.trading_days:
  419|         print(f"ERROR: window does not contain exactly {args.trading_days} trading days",
  420|               file=sys.stderr)
  421|         return 1
  422| 
  423|     bars_per_day = {str(d): int(n) for d, n in w.groupby(w["timestamp"].dt.date).size().items()}
  424| 
  425|     payload = {
  426|         "generator": "scripts/analysis/semantic_layer_validation.py",
  427|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  428|         "source_csv": str(csv_path), "source_csv_sha256": csv_sha,
  429|         "prod_config_version": prod_version,
  430|         "production_path": "FeaturePipeline.run() INCLUDING finalize()",
  431|         "raw_rows": int(len(raw)), "finalized_rows": int(len(df)),
  432|         "warmup_rows_dropped": int(len(raw) - len(df)),
  433|         "window": {
  434|             "start_timestamp": _native(w["timestamp"].min()),
  435|             "end_timestamp": _native(w["timestamp"].max()),
  436|             "total_bars": int(len(w)),
  437|             "trading_days": args.trading_days,
  438|             "bars_per_day": bars_per_day,
  439|         },
  440|         "canonical_feature_count": len(CANONICAL_FEATURES),
  441|         "geometry_verification": _verify_geometry(w),
  442|         "feature_statistics": {n: _feature_stats(w, n) for n in CANONICAL_FEATURES},
  443|         "non_canonical_evidence_statistics": {
  444|             n: _distribution(w[n]) for n in NON_CANONICAL_EVIDENCE if n in w.columns},
  445|         "contradiction_scan": _contradiction_scan(w, fp_cfg),
  446|         "latching_analysis": {c: _latching_analysis(w, c)
  447|                               for c in ("break_of_structure", "liquidity_sweep", "trend_bias",
  448|                                         "higher_high", "lower_low", "retest_flag")},
  449|         "cooccurrence": _cooccurrence(w),
  450|         "wick_analysis": _wick_analysis(w),
  451|         "semantic_families": SEMANTIC_FAMILIES,
  452|         "rule_selected_examples": {n: _rule_selected_examples(w, n, fp_cfg)
  453|                                    for n in CANONICAL_FEATURES},
  454|         "config_thresholds_cited": {
  455|             k: _native(fp_cfg[k]) for k in
  456|             ("displacement_strong_body_mult", "retest_lookback", "retest_atr_band_mult",
  457|              "double_sweep_window", "swing_window", "volatility_percentile_window",
  458|              "volatility_tercile_low", "volatility_tercile_high", "zscore_window",
  459|              "volume_spike_percentile", "volume_spike_fixed_fallback",
  460|              "volume_spike_adaptive_window", "volume_spike_min_samples",
  461|              "rsi_period", "atr_period", "ema_fast_span", "ema_slow_span")
  462|             if k in fp_cfg},
  463|     }
  464| 
  465|     out_dir = Path(args.output_dir) if Path(args.output_dir).is_absolute() else ROOT / args.output_dir
  466|     out_dir.mkdir(parents=True, exist_ok=True)
  467|     stem = f"semantic_layer_validation_{args.trading_days}day_stats"
  468|     json_path = out_dir / f"{stem}.json"
  469|     json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  470| 
  471|     # Flat per-bar CSV of the window for independent inspection.
  472|     keep = ["timestamp"] + list(CANONICAL_FEATURES) + \
  473|            [c for c in NON_CANONICAL_EVIDENCE if c in w.columns] + ["ref_high", "ref_low"]
  474|     w[keep].to_csv(out_dir / f"semantic_layer_validation_{args.trading_days}day_bars.csv",
  475|                    index=False)
  476| 
  477|     geo = payload["geometry_verification"]
  478|     inv_bad = [i for i in payload["contradiction_scan"]["definitional_invariants"] if not i["clean"]]
  479|     print(f"Wrote {json_path}")
  480|     print(f"Window: {payload['window']['start_timestamp']} -> {payload['window']['end_timestamp']}")
  481|     print(f"Bars: {payload['window']['total_bars']} across {args.trading_days} trading days "
  482|           f"{list(bars_per_day.values())}")
  483|     geo_status = "ALL MATCH" if geo["all_match"] else f"{len(geo['mismatches'])} MISMATCHES"
  484|     print(f"Geometry verification: {geo['total_checks']} checks, {geo_status}")
  485|     print(f"Definitional invariants: {len(payload['contradiction_scan']['definitional_invariants']) - len(inv_bad)}"
  486|           f"/{len(payload['contradiction_scan']['definitional_invariants'])} clean")
  487|     for i in inv_bad:
  488|         print(f"   FIRES ({i['violations']}): {i['invariant']}")
  489|     for p in payload["contradiction_scan"]["semantic_mismatch_predicates"]:
  490|         print(f"   {p['occurrences']:>4} ({p['pct_of_window']:5.2f}%)  {p['predicate']}")
  491|     return 0

### scripts.analysis.semantic_layer_validation:_native  (scripts/analysis/semantic_layer_validation.py:82-94)
   82| def _native(v):
   83|     if v is None:
   84|         return None
   85|     if isinstance(v, (np.floating, float)):
   86|         v = float(v)
   87|         return None if (v != v or np.isinf(v)) else v
   88|     if isinstance(v, (np.integer, int)):
   89|         return int(v)
   90|     if isinstance(v, (np.bool_, bool)):
   91|         return bool(v)
   92|     if isinstance(v, pd.Timestamp):
   93|         return v.isoformat()
   94|     return str(v)

### scripts.analysis.semantic_layer_validation:_verify_geometry  (scripts/analysis/semantic_layer_validation.py:164-182)
  164| def _verify_geometry(w: pd.DataFrame) -> dict:
  165|     """Re-derive every geometry identity from raw OHLCV via the immutable candle_math scalars."""
  166|     mismatches = []
  167|     for idx, r in w.iterrows():
  168|         o, h, l, c = float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])
  169|         for qty, scalar_val, col in (
  170|             ("body_size", candle_math.body_size(o, c), "body_size"),
  171|             ("candle_range", candle_math.candle_range(h, l), "candle_range"),
  172|             ("body_ratio", candle_math.body_ratio(o, h, l, c), "body_ratio"),
  173|             ("upper_wick", candle_math.upper_wick(o, h, c), "upper_wick"),
  174|             ("lower_wick", candle_math.lower_wick(o, l, c), "lower_wick"),
  175|         ):
  176|             pv = float(r[col])
  177|             if abs(float(scalar_val) - pv) > max(1e-6, 1e-6 * abs(pv)):
  178|                 mismatches.append({"timestamp": _native(r["timestamp"]), "quantity": qty,
  179|                                    "scalar": _native(scalar_val), "production": _native(pv)})
  180|     return {"bars_checked": int(len(w)), "identities_per_bar": 5,
  181|             "total_checks": int(len(w) * 5), "mismatches": mismatches,
  182|             "all_match": len(mismatches) == 0}

### scripts.analysis.semantic_layer_validation:_feature_stats  (scripts/analysis/semantic_layer_validation.py:141-159)
  141| def _feature_stats(w: pd.DataFrame, name: str) -> dict:
  142|     s = w[name]
  143|     entry = {"feature": name, "total_observations": int(len(s)),
  144|              "distribution": _distribution(s)}
  145|     if name in BINARY_FEATURES or name in ("volume_spike",):
  146|         act = int((pd.to_numeric(s, errors="coerce") != 0).sum())
  147|         entry["activations"] = act
  148|         entry["active_pct"] = _native(100.0 * act / len(s))
  149|     if name in CATEGORICAL_FEATURES:
  150|         vc = s.value_counts().sort_index()
  151|         entry["state_frequency"] = {
  152|             str(_native(k)): {"label": CATEGORICAL_FEATURES[name].get(k, str(k)),
  153|                               "count": int(v), "pct": _native(100.0 * v / len(s))}
  154|             for k, v in vc.items()}
  155|         entry["transition_matrix"] = _transition_matrix(s)
  156|         entry["run_lengths"] = _run_lengths(s)
  157|     if name in BINARY_FEATURES:
  158|         entry["run_lengths"] = _run_lengths(s)
  159|     return entry

### scripts.analysis.semantic_layer_validation:_distribution  (scripts/analysis/semantic_layer_validation.py:99-111)
   99| def _distribution(s: pd.Series) -> dict:
  100|     clean = pd.to_numeric(s, errors="coerce").dropna()
  101|     if clean.empty:
  102|         return {"n": 0}
  103|     return {
  104|         "n": int(len(clean)),
  105|         "min": _native(clean.min()), "max": _native(clean.max()),
  106|         "mean": _native(clean.mean()), "median": _native(clean.median()),
  107|         "std": _native(clean.std(ddof=1)),
  108|         "deciles": {f"p{p}": _native(clean.quantile(p / 100.0))
  109|                     for p in (10, 20, 30, 40, 50, 60, 70, 80, 90)},
  110|         "zero_rate_pct": _native(100.0 * (clean.abs() < 1e-12).mean()),
  111|     }

### scripts.analysis.semantic_layer_validation:_transition_matrix  (scripts/analysis/semantic_layer_validation.py:132-138)
  132| def _transition_matrix(s: pd.Series) -> dict:
  133|     prev, cur = s.iloc[:-1].values, s.iloc[1:].values
  134|     out: dict = {}
  135|     for a, b in zip(prev, cur):
  136|         out.setdefault(str(_native(a)), {}).setdefault(str(_native(b)), 0)
  137|         out[str(_native(a))][str(_native(b))] += 1
  138|     return out

### scripts.analysis.semantic_layer_validation:_run_lengths  (scripts/analysis/semantic_layer_validation.py:114-129)
  114| def _run_lengths(s: pd.Series) -> dict:
  115|     """Consecutive run lengths per state value."""
  116|     runs: dict = {}
  117|     if len(s) == 0:
  118|         return runs
  119|     cur_val, cur_len = s.iloc[0], 1
  120|     for v in s.iloc[1:]:
  121|         if v == cur_val:
  122|             cur_len += 1
  123|         else:
  124|             runs.setdefault(_native(cur_val), []).append(cur_len)
  125|             cur_val, cur_len = v, 1
  126|     runs.setdefault(_native(cur_val), []).append(cur_len)
  127|     return {str(k): {"count": len(v), "mean": _native(float(np.mean(v))),
  128|                      "median": _native(float(np.median(v))), "max": int(max(v))}
  129|             for k, v in runs.items()}

### scripts.analysis.semantic_layer_validation:_contradiction_scan  (scripts/analysis/semantic_layer_validation.py:199-277)
  199| def _contradiction_scan(w: pd.DataFrame, cfg: dict) -> dict:
  200|     """Definitional invariants (expect 0) + semantic-mismatch predicates (firing = finding).
  201| 
  202|     Every predicate is re-derived from RAW OHLCV + reference columns wherever possible, i.e.
  203|     independently of the pipeline's own emitted flag column, so a flag bug cannot hide itself.
  204|     """
  205|     ref_high, ref_low = w["ref_high"], w["ref_low"]
  206|     disp_mult = cfg["displacement_strong_body_mult"]
  207| 
  208|     # Independent re-derivation straight from OHLCV + references (feature_pipeline.py:746-757)
  209|     d_sweep_high = (w["high"] > ref_high) & (w["close"] <= ref_high)
  210|     d_sweep_low = (w["low"] < ref_low) & (w["close"] >= ref_low)
  211|     d_sweep = np.where(d_sweep_high, 1, np.where(d_sweep_low, -1, 0))
  212|     d_bos = np.where(w["close"] > ref_high, 1, np.where(w["close"] < ref_low, -1, 0))
  213|     d_trend_bias = np.sign(w["ema_fast"] - w["ema_slow"])
  214|     d_displacement = ((w["body_ratio"] > disp_mult) & (w["atr"] > 0)).astype(int)
  215| 
  216|     invariants = [
  217|         ("trend_bias == sign(ema_fast - ema_slow)",
  218|          w["trend_bias"] != d_trend_bias, "feature_pipeline.py:909-915"),
  219|         ("sweep_detected == (liquidity_sweep != 0)",
  220|          w["sweep_detected"] != (w["liquidity_sweep"] != 0).astype(int),
  221|          "feature_pipeline.py:921"),
  222|         ("retest_depth > 0 implies retest_flag == 1",
  223|          (w["retest_depth"] > 0) & (w["retest_flag"] == 0), "feature_pipeline.py:997-1006"),
  224|         ("body_ratio within [0, 1]",
  225|          (w["body_ratio"] < 0) | (w["body_ratio"] > 1), "candle_math.py:50-61"),
  226|         ("displacement_flag == (body_ratio > mult AND atr > 0)",
  227|          w["displacement_flag"] != d_displacement, "feature_pipeline.py:923-932"),
  228|         ("liquidity_sweep matches independent OHLCV re-derivation",
  229|          w["liquidity_sweep"] != d_sweep, "feature_pipeline.py:751-757"),
  230|         ("break_of_structure matches independent OHLCV re-derivation",
  231|          w["break_of_structure"] != d_bos, "feature_pipeline.py:746-749"),
  232|     ]
  233|     inv_out = []
  234|     for desc, mask, ref in invariants:
  235|         mask = mask.fillna(False) if hasattr(mask, "fillna") else mask
  236|         n = int(np.sum(mask))
  237|         inv_out.append({
  238|             "invariant": desc, "source": ref, "violations": n, "clean": n == 0,
  239|             "examples": [_bar_evidence(r, ("liquidity_sweep", "break_of_structure",
  240|                                            "trend_bias", "retest_flag", "retest_depth",
  241|                                            "displacement_flag", "ref_high", "ref_low"))
  242|                          for _, r in w[mask].head(5).iterrows()] if n else [],
  243|         })
  244| 
  245|     rng_p90 = w["candle_range"].quantile(0.90)
  246|     rng_p10 = w["candle_range"].quantile(0.10)
  247|     disp_med = w["disp_strength"].median()
  248| 
  249|     predicates = [
  250|         (f"volatility_regime==LOW while candle_range in top decile (>{rng_p90:.2f})",
  251|          (w["volatility_regime"] == 0) & (w["candle_range"] > rng_p90)),
  252|         (f"volatility_regime==HIGH while candle_range in bottom decile (<{rng_p10:.2f})",
  253|          (w["volatility_regime"] == 2) & (w["candle_range"] < rng_p10)),
  254|         (f"strong bullish body (body_ratio>0.6) but disp_strength below median ({disp_med:.3f})",
  255|          (w["body_ratio"] > 0.6) & (w["close"] > w["open"]) & (w["disp_strength"] < disp_med)),
  256|         ("trend_bias==Bullish while break_of_structure==BearishBreak",
  257|          (w["trend_bias"] == 1) & (w["break_of_structure"] == -1)),
  258|         ("trend_bias==Bearish while break_of_structure==BullishBreak",
  259|          (w["trend_bias"] == -1) & (w["break_of_structure"] == 1)),
  260|         ("doji (body_ratio<0.1) carrying break_of_structure != 0",
  261|          (w["body_ratio"] < 0.1) & (w["break_of_structure"] != 0)),
  262|         ("liquidity_sweep != 0 AND break_of_structure != 0 on the same bar",
  263|          (w["liquidity_sweep"] != 0) & (w["break_of_structure"] != 0)),
  264|     ]
  265|     pred_out = []
  266|     for desc, mask in predicates:
  267|         mask = mask.fillna(False)
  268|         n = int(mask.sum())
  269|         pred_out.append({
  270|             "predicate": desc, "occurrences": n,
  271|             "pct_of_window": _native(100.0 * n / len(w)),
  272|             "examples": [_bar_evidence(r, ("volatility_regime", "trend_bias",
  273|                                            "break_of_structure", "liquidity_sweep",
  274|                                            "disp_strength", "atr", "ref_high", "ref_low"))
  275|                          for _, r in w[mask].head(6).iterrows()],
  276|         })
  277|     return {"definitional_invariants": inv_out, "semantic_mismatch_predicates": pred_out}
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- scripts.analysis.semantic_layer_validation:_latching_analysis  scripts/analysis/semantic_layer_validation.py:280  `def _latching_analysis(w: pd.DataFrame, col: str) -> dict:`  - Is this feature an EVENT (fires once) or a LEVEL STATE (re-fires while a condition holds)?
- scripts.analysis.semantic_layer_validation:_cooccurrence  scripts/analysis/semantic_layer_validation.py:311  `def _cooccurrence(w: pd.DataFrame) -> dict:`
- scripts.analysis.semantic_layer_validation:_wick_analysis  scripts/analysis/semantic_layer_validation.py:340  `def _wick_analysis(w: pd.DataFrame) -> dict:`
- scripts.analysis.semantic_layer_validation:_rule_selected_examples  scripts/analysis/semantic_layer_validation.py:356  `def _rule_selected_examples(w: pd.DataFrame, name: str, cfg: dict) -> dict:`  - Examples chosen by EXPLICIT RULE, never hand-picked.
- config_layer.m15_structural_range:M15StructuralLiquidityRange.size  src/config_layer/m15_structural_range.py:58  `def size(self) -> float:`
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2]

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


============================== PACKET D-0207 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0207 (tier D) - root scripts.analysis.sweep_conditional_magnitude_probe:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> summarize -> pct
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.sweep_conditional_magnitude_probe:main  (scripts/analysis/sweep_conditional_magnitude_probe.py:70-166)
   70| def main() -> int:
   71|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
   72|     ap.add_argument("--atlas", default="results/decision_atlas_full")
   73|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
   74|     ap.add_argument("--out", default="results/decision_atlas_full/sweep_conditional_magnitude_probe.json")
   75|     args = ap.parse_args()
   76| 
   77|     import pyarrow.parquet as pq
   78|     atlas = Path(ROOT / args.atlas)
   79|     lf = pq.read_table(atlas / "sweep_liquidity_fact.parquet").to_pylist()
   80|     dec = {d["decision_id"]: d for d in pq.read_table(atlas / "transition_decision.parquet").to_pylist()}
   81|     episodes = pq.read_table(atlas / "episode.parquet").to_pylist()
   82|     episodes.sort(key=lambda e: e["episode_id"])
   83|     ep_index = {e["episode_id"]: k for k, e in enumerate(episodes)}
   84|     atr_by_bar = {b["bar_index"]: b["live_atr"] for b in pq.read_table(atlas / "envelope_bar.parquet").to_pylist()}
   85|     exc_by_dh = {(e["decision_id"], e["horizon"]): e
   86|                  for e in pq.read_table(atlas / "excursion.parquet").to_pylist()}
   87|     corpus = load_corpus(ROOT / args.csv)
   88|     cost_model = load_cost_model()
   89| 
   90|     def cell(r: dict) -> str:
   91|         return ("T" if r["breaker_present"] else "F") + ("T" if r["ob_present"] else "F")
   92| 
   93|     rows = []
   94|     for r in lf:
   95|         d = dec[r["decision_id"]]
   96|         eid = d["episode_id"]
   97|         k = ep_index.get(eid)
   98|         if k is None or episodes[k]["state"] != "SWEEP":
   99|             continue
  100|         walk = walk_episode_chain(episodes, k, HORIZON)
  101|         atr = atr_by_bar.get(r["bar_index"])
  102|         exc = exc_by_dh.get((r["decision_id"], HORIZON)) or {}
  103|         if not atr or exc.get("truncated"):
  104|             continue
  105|         gross = close_at_horizon(corpus, r["bar_index"], d["direction"], atr, HORIZON)
  106|         if gross is None:
  107|             continue
  108|         direction = "long" if d["direction"] == "LONG" else "short"
  109|         cost_r = cost_model.cost_price(exit_kind="TIMEOUT", direction=direction, nights_held=0) / atr
  110|         rows.append({
  111|             "cell": cell(r), "episode_id": eid,
  112|             "reached_displacement": walk["reached_displacement"],
  113|             "reached_expansion": walk["reached_expansion"],
  114|             "fav_exc": exc.get("fav_exc"), "adv_exc": exc.get("adv_exc"),
  115|             "net_R": gross - cost_r,
  116|         })
  117| 
  118|     results: dict[str, dict] = {}
  119|     for cond_name, cond_field in (("reached_displacement", "reached_displacement"),
  120|                                   ("reached_expansion", "reached_expansion")):
  121|         cond_rows = [r for r in rows if r[cond_field]]
  122|         by_cell = {}
  123|         for cname in ("FF", "TF", "FT", "TT"):
  124|             crows = [r for r in cond_rows if r["cell"] == cname]
  125|             by_cell[cname] = {
  126|                 "fav_exc": summarize(crows, "fav_exc"),
  127|                 "adv_exc": summarize(crows, "adv_exc"),
  128|                 "net_R": summarize(crows, "net_R"),
  129|             }
  130|         results[cond_name] = by_cell
  131| 
  132|     artifact = {
  133|         "probe_id": "SWEEP-CONDITIONAL-MAGNITUDE-01",
  134|         "claim_class": "DESCRIPTIVE_ONLY",
  135|         "economic_claims_allowed": False,
  136|         "authority": "none",
  137|         "horizon": HORIZON,
  138|         "object_note": (
  139|             "Conditions on PATH (reached_displacement / reached_expansion, from the same "
  140|             "contamination-safe episode-chain walk as sweep_state_persistence_probe.py) and "
  141|             "compares MAGNITUDE (fav_exc/adv_exc uncapped excursion; net_R realized cost-net "
  142|             "outcome) by breaker/OB cell WITHIN that conditioning."
  143|         ),
  144|         "results": results,
  145|     }
  146|     out = ROOT / args.out
  147|     out.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  148| 
  149|     for cond in ("reached_displacement", "reached_expansion"):
  150|         print(f"\n=== conditional on {cond}=True, H={HORIZON} ===")
  151|         print(f"{'cell':6s} {'n':>5s} {'eps':>5s} {'fav_med':>8s} {'adv_med':>8s} "
  152|               f"{'net_med':>8s} {'net_p75':>8s} {'net_p90':>8s}")
  153|         for cname in ("FF", "TF", "FT", "TT"):
  154|             c = results[cond][cname]
  155|             n = c["net_R"]["n"]
  156|             if n == 0:
  157|                 print(f"{cname:6s} {'0':>5s}  (no decisions in this cell reached {cond})")
  158|                 continue
  159|             print(f"{cname:6s} {n:5d} {c['net_R']['distinct_episodes']:5d} "
  160|                   f"{c['fav_exc']['median'] or 0:8.3f} {c['adv_exc']['median'] or 0:8.3f} "
  161|                   f"{c['net_R']['median'] or 0:8.3f} {c['net_R']['p75'] or 0:8.3f} "
  162|                   f"{c['net_R']['p90'] or 0:8.3f}")
  163| 
  164|     print(f"\nartifact: {out}")
  165|     print("DESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")
  166|     return 0

### scripts.analysis.sweep_conditional_magnitude_probe:summarize  (scripts/analysis/sweep_conditional_magnitude_probe.py:58-67)
   58| def summarize(rows: list[dict], field: str) -> dict:
   59|     vals = [r[field] for r in rows if r.get(field) is not None]
   60|     eps = {r["episode_id"] for r in rows}
   61|     return {
   62|         "n": len(rows), "distinct_episodes": len(eps),
   63|         "median": round(st.median(vals), 4) if vals else None,
   64|         "p75": round(pct(vals, 75), 4) if vals else None,
   65|         "p90": round(pct(vals, 90), 4) if vals else None,
   66|         "mean": round(st.mean(vals), 4) if vals else None,
   67|     }

### scripts.analysis.sweep_conditional_magnitude_probe:pct  (scripts/analysis/sweep_conditional_magnitude_probe.py:49-55)
   49| def pct(xs: list[float], p: float) -> Optional[float]:
   50|     if not xs:
   51|         return None
   52|     s = sorted(xs)
   53|     k = (len(s) - 1) * p / 100.0
   54|     lo, hi = int(k), min(int(k) + 1, len(s) - 1)
   55|     return s[lo] + (s[hi] - s[lo]) * (k - lo)
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- research.probes.costs_path:load_cost_model  src/research/probes/costs_path.py:18  `def load_cost_model(`
- research.probes.persistence:walk_episode_chain  src/research/probes/persistence.py:5  `def walk_episode_chain(episodes: list[dict], start_k: int, horizon: int) -> dict:`  - episodes[start_k] is the SWEEP episode itself. Walk forward summing `bars`.
- research.probes.horizon:close_at_horizon  src/research/probes/horizon.py:7  `def close_at_horizon(`  - gross_R for a hold-to-horizon, no-TP/SL object. None if the window is truncated.
- research.costs:ComponentCostModel.cost_price  src/research/costs.py:227  `def cost_price(`  - Round-trip cost in PRICE units per unit traded.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cell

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


============================== PACKET D-0208 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0208 (tier D) - root scripts.analysis.sweep_state_persistence_probe:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> cell
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.sweep_state_persistence_probe:main  (scripts/analysis/sweep_state_persistence_probe.py:79-173)
   79| def main() -> int:
   80|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
   81|     ap.add_argument("--atlas", default="results/decision_atlas_full")
   82|     ap.add_argument("--out", default="results/decision_atlas_full/sweep_state_persistence_probe.json")
   83|     args = ap.parse_args()
   84| 
   85|     import pyarrow.parquet as pq
   86|     atlas = Path(ROOT / args.atlas)
   87|     lf = pq.read_table(atlas / "sweep_liquidity_fact.parquet").to_pylist()
   88|     dec = {d["decision_id"]: d for d in pq.read_table(atlas / "transition_decision.parquet").to_pylist()}
   89|     episodes = pq.read_table(atlas / "episode.parquet").to_pylist()
   90|     episodes.sort(key=lambda e: e["episode_id"])
   91|     # Structural invariant: episode_id order must equal chronological order (by construction in
   92|     # build_decision_atlas.py), or "index+1 = next episode" is unsafe. Verify before trusting it.
   93|     ts_order = [e["entry_ts"] for e in episodes]
   94|     if ts_order != sorted(ts_order):
   95|         print("FATAL: episode.parquet is not chronologically ordered by episode_id -- "
   96|               "the chain-walk assumption is unsafe. Nothing measured.")
   97|         return 1
   98|     ep_index = {e["episode_id"]: k for k, e in enumerate(episodes)}
   99| 
  100|     for r in lf:
  101|         r["cell"] = cell(r)
  102| 
  103|     results: dict[str, dict] = {}
  104|     for H in HORIZONS:
  105|         by_cell: dict[str, list[dict]] = {}
  106|         skipped_no_episode = 0
  107|         for r in lf:
  108|             d = dec[r["decision_id"]]
  109|             eid = d["episode_id"]
  110|             k = ep_index.get(eid)
  111|             if k is None or episodes[k]["state"] != "SWEEP":
  112|                 skipped_no_episode += 1
  113|                 continue
  114|             sc = walk_episode_chain(episodes, k, H)
  115|             by_cell.setdefault(r["cell"], []).append(sc)
  116|         if skipped_no_episode:
  117|             print(f"H{H}: {skipped_no_episode} decisions had no matching SWEEP episode (unexpected)")
  118| 
  119|         cellsum = {}
  120|         for cname, rows in by_cell.items():
  121|             n = len(rows)
  122|             disp_lags = [x["lag_to_displacement"] for x in rows if x["lag_to_displacement"]]
  123|             exp_lags = [x["lag_to_expansion"] for x in rows if x["lag_to_expansion"]]
  124|             rev_lags = [x["lag_to_reversion"] for x in rows if x["lag_to_reversion"]]
  125|             still_dwelling = sum(
  126|                 1 for x in rows
  127|                 if not x["reached_displacement"] and not x["reverted_never_progressed"]
  128|             )
  129|             cellsum[cname] = {
  130|                 "n": n,
  131|                 "reached_displacement_rate": round(sum(x["reached_displacement"] for x in rows) / n, 4),
  132|                 "reached_expansion_rate": round(sum(x["reached_expansion"] for x in rows) / n, 4),
  133|                 "reverted_never_progressed_rate": round(sum(x["reverted_never_progressed"] for x in rows) / n, 4),
  134|                 "still_dwelling_rate": round(still_dwelling / n, 4),
  135|                 "median_lag_to_displacement": round(st.median(disp_lags), 2) if disp_lags else None,
  136|                 "median_lag_to_expansion": round(st.median(exp_lags), 2) if exp_lags else None,
  137|                 "median_lag_to_reversion": round(st.median(rev_lags), 2) if rev_lags else None,
  138|             }
  139|         results[f"H{H}"] = cellsum
  140| 
  141|     artifact = {
  142|         "probe_id": "SWEEP-STATE-PERSISTENCE-01",
  143|         "claim_class": "DESCRIPTIVE_ONLY",
  144|         "economic_claims_allowed": False,
  145|         "authority": "none",
  146|         "object_note": (
  147|             "Walks the EPISODE CHAIN (not a raw bar-window scan) to avoid crediting a SWEEP "
  148|             "with progress made by a later, unrelated cycle. Stops at the first RANGE episode "
  149|             "encountered -- that boundary is where a new cycle could begin."
  150|         ),
  151|         "results": results,
  152|     }
  153|     out = ROOT / args.out
  154|     out.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  155| 
  156|     for H in HORIZONS:
  157|         print(f"\n=== H={H} (bar-budget walked along the episode chain) ===")
  158|         print(f"{'cell':6s} {'n':>5s} {'->DISP%':>8s} {'->EXP%':>7s} {'reverted%':>10s} "
  159|               f"{'dwelling%':>10s} {'med_lag_disp':>13s} {'med_lag_rev':>12s}")
  160|         for cname in ("FF", "TF", "FT", "TT"):
  161|             c = results[f"H{H}"].get(cname)
  162|             if not c:
  163|                 continue
  164|             print(f"{cname:6s} {c['n']:5d} {100*c['reached_displacement_rate']:8.1f} "
  165|                   f"{100*c['reached_expansion_rate']:7.1f} "
  166|                   f"{100*c['reverted_never_progressed_rate']:10.1f} "
  167|                   f"{100*c['still_dwelling_rate']:10.1f} "
  168|                   f"{c['median_lag_to_displacement'] or 0:13.1f} "
  169|                   f"{c['median_lag_to_reversion'] or 0:12.1f}")
  170| 
  171|     print(f"\nartifact: {out}")
  172|     print("DESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")
  173|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.persistence:walk_episode_chain  src/research/probes/persistence.py:5  `def walk_episode_chain(episodes: list[dict], start_k: int, horizon: int) -> dict:`  - episodes[start_k] is the SWEEP episode itself. Walk forward summing `bars`.
TRIVIAL (omitted, <= 4 lines): cell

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


============================== PACKET D-0209 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0209 (tier D) - root scripts.analysis.sweep_structure_economic_probe:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_cost_model -> cell -> pct
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.sweep_structure_economic_probe:main  (scripts/analysis/sweep_structure_economic_probe.py:104-209)
  104| def main() -> int:
  105|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  106|     ap.add_argument("--atlas", default="results/decision_atlas_full")
  107|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
  108|     ap.add_argument("--out", default="results/decision_atlas_full/sweep_structure_economic_probe.json")
  109|     args = ap.parse_args()
  110| 
  111|     try:
  112|         cost_model = load_cost_model()
  113|     except UnmeasuredCostError as exc:
  114|         print(f"FATAL: cost calibration not usable -- {exc}")
  115|         return 1
  116|     print(f"cost model provenance: {json.dumps(cost_model.provenance(), indent=2)}")
  117| 
  118|     import pyarrow.parquet as pq
  119|     atlas = Path(ROOT / args.atlas)
  120|     lf = pq.read_table(atlas / "sweep_liquidity_fact.parquet").to_pylist()
  121|     dec_by_id = {d["decision_id"]: d for d in pq.read_table(atlas / "transition_decision.parquet").to_pylist()}
  122|     atr_by_bar = {b["bar_index"]: b["live_atr"] for b in pq.read_table(atlas / "envelope_bar.parquet").to_pylist()}
  123|     exc_by_dh = {(e["decision_id"], e["horizon"]): e
  124|                  for e in pq.read_table(atlas / "excursion.parquet").to_pylist()}
  125|     corpus = p001.load_corpus(ROOT / args.csv)
  126| 
  127|     for r in lf:
  128|         r["cell"] = cell(r)
  129|         r["direction"] = dec_by_id[r["decision_id"]]["direction"]
  130| 
  131|     results: dict[str, dict] = {}
  132|     for H in HORIZONS:
  133|         by_cell: dict[str, list[dict]] = {}
  134|         for r in lf:
  135|             atr = atr_by_bar.get(r["bar_index"])
  136|             if not atr:
  137|                 continue
  138|             gross = close_at_horizon(corpus, r["bar_index"], r["direction"], atr, H)
  139|             if gross is None:
  140|                 continue
  141|             direction = "long" if r["direction"] == "LONG" else "short"
  142|             cost_price = cost_model.cost_price(exit_kind="TIMEOUT", direction=direction, nights_held=0)
  143|             cost_r = cost_price / atr
  144|             net = gross - cost_r
  145|             exc = exc_by_dh.get((r["decision_id"], H)) or {}
  146|             by_cell.setdefault(r["cell"], []).append({
  147|                 "gross_R": gross, "cost_R": cost_r, "net_R": net,
  148|                 "mfe_R": exc.get("fav_exc"), "mae_R": exc.get("adv_exc"),
  149|                 "cost_over_atr": cost_r,  # same value; ATR is the normalizer, named for clarity
  150|             })
  151|         cellsum = {}
  152|         for cname, rows in by_cell.items():
  153|             gross = [x["gross_R"] for x in rows]
  154|             net = [x["net_R"] for x in rows]
  155|             costr = [x["cost_R"] for x in rows]
  156|             mfe = [x["mfe_R"] for x in rows if x["mfe_R"] is not None]
  157|             mae = [x["mae_R"] for x in rows if x["mae_R"] is not None]
  158|             cellsum[cname] = {
  159|                 "n": len(rows),
  160|                 "gross_mean": round(st.mean(gross), 4), "gross_median": round(st.median(gross), 4),
  161|                 "gross_p75": round(pct(gross, 75), 4), "gross_p90": round(pct(gross, 90), 4),
  162|                 "net_mean": round(st.mean(net), 4), "net_median": round(st.median(net), 4),
  163|                 "net_p75": round(pct(net, 75), 4), "net_p90": round(pct(net, 90), 4),
  164|                 "cost_R_mean": round(st.mean(costr), 4), "cost_R_median": round(st.median(costr), 4),
  165|                 "mfe_R_median": round(st.median(mfe), 4) if mfe else None,
  166|                 "mae_R_median": round(st.median(mae), 4) if mae else None,
  167|                 "win_rate_net": round(sum(1 for x in net if x > 0) / len(net), 4),
  168|             }
  169|         results[f"H{H}"] = cellsum
  170| 
  171|     artifact = {
  172|         "probe_id": "SWEEP-STRUCTURE-ECON-01",
  173|         "claim_class": "DESCRIPTIVE_ONLY",
  174|         "economic_claims_allowed": False,
  175|         "authority": "none",
  176|         "cost_model_provenance": cost_model.provenance(),
  177|         "swap_excluded_note": (
  178|             "nights_held=0 always -- swap/carry excluded by design per F-034 (separate payoff "
  179|             "from directional edge), not by omission. May understate cost for LONG positions "
  180|             "whose horizon crosses a rollover boundary."
  181|         ),
  182|         "object_note": (
  183|             "Hold from next-bar open to fixed horizon close, no SL/TP. gross_R/net_R are NOT "
  184|             "the same object as mfe_R/adv_R (uncapped max excursion) -- reported side by side, "
  185|             "never conflated."
  186|         ),
  187|         "results": results,
  188|     }
  189|     p001.assert_no_claim_keys(artifact)
  190| 
  191|     out = ROOT / args.out
  192|     out.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  193| 
  194|     for H in HORIZONS:
  195|         print(f"\n=== H={H} ===")
  196|         print(f"{'cell':6s} {'n':>5s} {'gross_med':>10s} {'net_med':>9s} {'net_p75':>8s} "
  197|               f"{'net_p90':>8s} {'cost_R':>8s} {'win%':>6s} {'mfe_med':>8s} {'mae_med':>8s}")
  198|         for cname in ("FF", "TF", "FT", "TT"):
  199|             c = results[f"H{H}"].get(cname)
  200|             if not c:
  201|                 continue
  202|             print(f"{cname:6s} {c['n']:5d} {c['gross_median']:10.4f} {c['net_median']:9.4f} "
  203|                   f"{c['net_p75']:8.4f} {c['net_p90']:8.4f} {c['cost_R_median']:8.4f} "
  204|                   f"{100*c['win_rate_net']:6.1f} {c['mfe_R_median'] or 0:8.4f} "
  205|                   f"{c['mae_R_median'] or 0:8.4f}")
  206| 
  207|     print(f"\nartifact: {out}")
  208|     print("DESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")
  209|     return 0

### scripts.analysis.sweep_structure_economic_probe:pct  (scripts/analysis/sweep_structure_economic_probe.py:95-101)
   95| def pct(xs: list[float], p: float) -> Optional[float]:
   96|     if not xs:
   97|         return None
   98|     s = sorted(xs)
   99|     k = (len(s) - 1) * p / 100.0
  100|     lo, hi = int(k), min(int(k) + 1, len(s) - 1)
  101|     return s[lo] + (s[hi] - s[lo]) * (k - lo)
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- research.probes.horizon:close_at_horizon  src/research/probes/horizon.py:7  `def close_at_horizon(`  - gross_R for a hold-to-horizon, no-TP/SL object. None if the window is truncated.
- research.costs:ComponentCostModel.cost_price  src/research/costs.py:227  `def cost_price(`  - Round-trip cost in PRICE units per unit traded.
- research.probes.costs_path:load_cost_model  src/research/probes/costs_path.py:18  `def load_cost_model(`
TRIVIAL (omitted, <= 4 lines): load_cost_model, cell

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.provenance[2], research.probes.corpus.assert_no_claim_keys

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

