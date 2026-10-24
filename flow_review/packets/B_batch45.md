
============================== PACKET B-0378 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0378 (tier B) - root research.timeframe_ladder.run:execute_timeframe
- Intended behaviour (spec):
  [research.timeframe_ladder.config_clone] (authority: src/research/timeframe_ladder/config_clone.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Research clones of v2_htfcrt_2026_08 for the Program 12 ladder.
  - The params block is copied unchanged, so the stored config_hash still verifies. This module does not write configs/production and does not change ACTIVE_VERSION.
  [research.timeframe_ladder.run] (authority: src/research/timeframe_ladder/run.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Program 12 Slice 2 runner. Research only.
  - The CLI writes ``ladder_bars.csv`` and declares its clock. This module does not call declare_in_process, admit_csv_path, or CandleLoader. It does not edit configs/production. Journal pnl_rr is not ladder y.
  - Below n_clusters 30 the returned report has no mean, no CI, and no expectancy.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): execute_timeframe -> _plumbing -> load_crt_config -> bind_research_config -> _swap_identity -> _read_artifacts -> _read_jsonl -> walk_journal
- Called from: scripts.research.timeframe_ladder:main
KNOWN (already recorded - do NOT re-report these):
- F-121: One-month XAUUSD H1/H4 ladder walked end to end and is INSUFFICIENT (0 clusters on both clocks)

CODE (only these functions are under review; STUBS are context only)
### research.timeframe_ladder.run:execute_timeframe  (src/research/timeframe_ladder/run.py:464-522)
  464| def execute_timeframe(
  465|     timeframe: str,
  466|     candles,
  467|     csv_path: str | Path,
  468|     output_dir: str | Path,
  469|     *,
  470|     parent: dict,
  471| ) -> dict:
  472|     """Run one projected series. Imports the backtest stack only inside this function."""
  473|     if os.environ.get("BACKTEST_ENGINE_GATE") is not None:
  474|         return _plumbing(
  475|             timeframe,
  476|             "BACKTEST_ENGINE_GATE is set; the sealed clone keeps engine_gate_enabled false "
  477|             "and this run does not apply that override.",
  478|         )
  479|     output_dir = Path(output_dir)
  480|     output_dir.mkdir(parents=True, exist_ok=True)
  481|     csv_path = Path(csv_path)
  482|     try:
  483|         from runtime.backtest_v2 import BacktestConfig, BacktestRunner
  484| 
  485|         if os.environ.get("BACKTEST_ENGINE_GATE") is not None:
  486|             return _plumbing(
  487|                 timeframe,
  488|                 "BACKTEST_ENGINE_GATE became set while importing the runner; run refused.",
  489|             )
  490|         clone = build_clone(timeframe)
  491|         ttl = int(dict(knob_specs(timeframe))[("setup", "trade_ttl_candles")])
  492|         crt = load_crt_config(clone, output_dir / "_registry")
  493|         with bind_research_config(clone):
  494|             cfg = BacktestConfig.from_prod_config(
  495|                 "XAUUSD",
  496|                 pip_size=0.01,
  497|                 crt_config=crt,
  498|                 scorer_mode="calibrated",
  499|                 allow_router_crt_config=False,
  500|                 strategy_id="",
  501|             )
  502|             runner = BacktestRunner(cfg, csv_path=str(csv_path))
  503|             admitted = Path(str(runner.csv_path)).name
  504|             if admitted != PROJECTED_CSV_NAME:
  505|                 return _plumbing(
  506|                     timeframe,
  507|                     f"admission kept {admitted!r}; the projected file must stay {PROJECTED_CSV_NAME}",
  508|                 )
  509|             runner.run(iter(candles), len(candles), output_dir=str(output_dir))
  510|         events, trades = _read_artifacts(output_dir)
  511|         walk = walk_journal(candles, events, trades, ttl=ttl)
  512|         funnel = funnel_counts(events, len(trades))
  513|         return assemble_report(
  514|             timeframe=timeframe,
  515|             parent=parent,
  516|             projected_n=len(candles),
  517|             funnel=funnel,
  518|             walk=walk,
  519|             candles=candles,
  520|         )
  521|     except Exception as exc:  # noqa: BLE001 — a failed run is a plumbing result, not a verdict
  522|         return _plumbing(timeframe, f"{type(exc).__name__}: {exc}")

### research.timeframe_ladder.run:_plumbing  (src/research/timeframe_ladder/run.py:433-440)
  433| def _plumbing(timeframe: str, message: str) -> dict:
  434|     return {
  435|         "timeframe": timeframe,
  436|         "status": "PLUMBING_FAILURE",
  437|         "error": message,
  438|         "expectancy_published": False,
  439|         "controls_applicable": False,
  440|     }

### research.timeframe_ladder.config_clone:load_crt_config  (src/research/timeframe_ladder/config_clone.py:135-145)
  135| def load_crt_config(clone: dict, registry_dir: str | Path, instrument: str = "XAUUSD"):
  136|     """Write the clone as `{version}.json` so verify_hash=True accepts it."""
  137|     from config_layer.production_config import load_prod_config_from_registry
  138| 
  139|     version = str(clone["version"])
  140|     dest_dir = Path(registry_dir)
  141|     dest_dir.mkdir(parents=True, exist_ok=True)
  142|     (dest_dir / f"{version}.json").write_text(json.dumps(clone), encoding="utf-8")
  143|     return load_prod_config_from_registry(
  144|         version, instrument, registry_dir=str(dest_dir), verify_hash=True
  145|     )

### research.timeframe_ladder.config_clone:bind_research_config  (src/research/timeframe_ladder/config_clone.py:161-186)
  161| def bind_research_config(clone: dict) -> Iterator[None]:
  162|     """Point get_prod_section / get_full_config_dict at this clone for the block.
  163| 
  164|     Restores every module attribute that still points at the clone callables,
  165|     including imports that happened inside the block.
  166|     """
  167|     import config_layer.production_config as pc
  168| 
  169|     orig_section = pc.get_prod_section
  170|     orig_full = pc.get_full_config_dict
  171| 
  172|     def section(name, version=None):
  173|         if name not in clone:
  174|             raise RuntimeError(f"research clone has no section {name!r}")
  175|         return clone[name]
  176| 
  177|     def full(version=None):
  178|         return clone
  179| 
  180|     _swap_identity(orig_section, section)
  181|     _swap_identity(orig_full, full)
  182|     try:
  183|         yield
  184|     finally:
  185|         _swap_identity(section, orig_section)
  186|         _swap_identity(full, orig_full)

### research.timeframe_ladder.config_clone:_swap_identity  (src/research/timeframe_ladder/config_clone.py:148-157)
  148| def _swap_identity(old, new) -> None:
  149|     for mod in list(sys.modules.values()):
  150|         if mod is None:
  151|             continue
  152|         ns = getattr(mod, "__dict__", None)
  153|         if not isinstance(ns, dict):
  154|             continue
  155|         for attr, val in list(ns.items()):
  156|             if val is old:
  157|                 ns[attr] = new

### research.timeframe_ladder.run:_read_artifacts  (src/research/timeframe_ladder/run.py:453-461)
  453| def _read_artifacts(output_dir: Path) -> tuple[list[dict], list[dict]]:
  454|     events_paths = sorted(output_dir.rglob("*_events.jsonl"), key=lambda p: p.stat().st_mtime)
  455|     trade_paths = sorted(output_dir.rglob("*_trades.csv"), key=lambda p: p.stat().st_mtime)
  456|     events = _read_jsonl(events_paths[-1]) if events_paths else []
  457|     if not trade_paths:
  458|         return events, []
  459|     with trade_paths[-1].open(encoding="utf-8", newline="") as fh:
  460|         trades = list(csv.DictReader(fh))
  461|     return events, trades

### research.timeframe_ladder.run:_read_jsonl  (src/research/timeframe_ladder/run.py:443-450)
  443| def _read_jsonl(path: Path) -> list[dict]:
  444|     rows = []
  445|     with path.open(encoding="utf-8") as fh:
  446|         for line in fh:
  447|             line = line.strip()
  448|             if line:
  449|                 rows.append(json.loads(line))
  450|     return rows

### research.timeframe_ladder.run:walk_journal  (src/research/timeframe_ladder/run.py:170-327)
  170| def walk_journal(candles, events: list[dict], journal_rows: list[dict], *, ttl: int) -> dict:
  171|     """Research walk. Structural prices come from TRADE_OPENED metadata.
  172| 
  173|     Journal ``sl`` is the fill-adjusted engine floor. It is used only when no
  174|     matching event exists. ``live_atr`` <= 0 is counted and not walked.
  175|     ``candle_idx`` on the journal is the 1-based loop counter and is not an
  176|     entry index.
  177|     """
  178|     opened: dict[str, dict] = {}
  179|     for ev in events:
  180|         if ev.get("event") != "TRADE_OPENED":
  181|             continue
  182|         meta = ev.get("metadata") if isinstance(ev.get("metadata"), dict) else {}
  183|         key = meta.get("id")
  184|         if key is None or str(key) in opened:
  185|             continue
  186|         opened[str(key)] = ev
  187| 
  188|     cost = xau_measured_cost_model()
  189|     rows: list[dict] = []
  190|     notes: list[str] = []
  191|     n_floored = 0
  192|     n_atr_unpublished = 0
  193|     n_price_fallback = 0
  194|     n_walk_failed = 0
  195|     n_diagnostic_failed = 0
  196| 
  197|     for row in journal_rows:
  198|         trade_id = str(row.get("trade_id", ""))
  199|         atr = _f(row.get("live_atr"))
  200|         if atr is None or atr <= 0:
  201|             n_atr_unpublished += 1
  202|             notes.append(f"{trade_id}: live_atr missing or not positive; R not published")
  203|             continue
  204|         ev = opened.get(trade_id)
  205|         prices = _event_prices(ev) if ev is not None else None
  206|         if prices is None:
  207|             n_price_fallback += 1
  208|             notes.append(f"{trade_id}: no TRADE_OPENED metadata; journal prices used")
  209|             entry_index = _index_for_timestamp(candles, str(row.get("opened_at", "")))
  210|             if entry_index is None:
  211|                 n_walk_failed += 1
  212|                 notes.append(f"{trade_id}: opened_at did not match a projected bar")
  213|                 continue
  214|             try:
  215|                 direction = _side(row.get("direction"))
  216|             except ValueError as exc:
  217|                 n_walk_failed += 1
  218|                 notes.append(f"{trade_id}: {exc}")
  219|                 continue
  220|             structural = {
  221|                 "entry": _f(row.get("entry_raw")),
  222|                 "sl": _f(row.get("sl")),
  223|                 "tp1": _f(row.get("tp1")),
  224|                 "tp2": _f(row.get("tp2")),
  225|             }
  226|             if any(v is None for v in structural.values()):
  227|                 n_walk_failed += 1
  228|                 notes.append(f"{trade_id}: journal price missing")
  229|                 continue
  230|         else:
  231|             try:
  232|                 direction = _side(prices["direction"] or row.get("direction"))
  233|             except ValueError as exc:
  234|                 n_walk_failed += 1
  235|                 notes.append(f"{trade_id}: {exc}")
  236|                 continue
  237|             entry_index = prices["entry_index"]
  238|             structural = {
  239|                 "entry": prices["entry"],
  240|                 "sl": prices["sl"],
  241|                 "tp1": prices["tp1"],
  242|                 "tp2": prices["tp2"],
  243|             }
  244|         try:
  245|             floored = apply_stop_floor(
  246|                 structural["entry"], structural["sl"], structural["tp1"], structural["tp2"],
  247|                 atr, direction,
  248|             )
  249|         except ValueError as exc:
  250|             n_walk_failed += 1
  251|             notes.append(f"{trade_id}: {exc}")
  252|             continue
  253|         if floored["floored"]:
  254|             n_floored += 1
  255|         future = [c for c in candles if int(c.index) > int(entry_index)]
  256|         try:
  257|             outcome = multi_tp_walk(
  258|                 floored["entry"], floored["direction"], floored["sl"], floored["tp1"], floored["tp2"],
  259|                 future,
  260|                 partial_fraction=0.5,
  261|                 tie_break="production",
  262|                 trail_fraction=0.5,
  263|                 max_forward=int(ttl),
  264|                 adverse_fill=_ADVERSE,
  265|                 entry_index=int(entry_index),
  266|             )
  267|         except ValueError as exc:
  268|             n_walk_failed += 1
  269|             notes.append(f"{trade_id}: walk {exc}")
  270|             continue
  271|         if floored["floored"]:
  272|             try:
  273|                 multi_tp_walk(
  274|                     structural["entry"], direction, structural["sl"], structural["tp1"], structural["tp2"],
  275|                     future,
  276|                     partial_fraction=0.5,
  277|                     tie_break="production",
  278|                     trail_fraction=0.5,
  279|                     max_forward=int(ttl),
  280|                     adverse_fill=_ADVERSE,
  281|                     entry_index=int(entry_index),
  282|                 )
  283|             except ValueError as exc:
  284|                 n_diagnostic_failed += 1
  285|                 notes.append(f"{trade_id}: diagnostic walk {exc}")
  286|         net = cost.net_rr(
  287|             outcome.rr_gross,
  288|             floored["entry"],
  289|             floored["risk"],
  290|             exit_kind=outcome.exit_kind,
  291|             direction=floored["direction"],
  292|             nights_held=0,
  293|         )
  294|         duration = int(outcome.duration_candles)
  295|         exit_idx = int(entry_index) + duration
  296|         mark = next((c.close for c in candles if int(c.index) == exit_idx), None)
  297|         if duration == 0:
  298|             passive = 0.0
  299|         elif mark is None:
  300|             passive = None
  301|             notes.append(f"{trade_id}: exit bar {exit_idx} missing; drift not computed")
  302|         else:
  303|             passive = passive_drift_r(floored["entry"], mark, floored["risk"], floored["direction"])
  304|         rows.append({
  305|             "trade_id": trade_id,
  306|             "entry_idx": int(entry_index),
  307|             "exit_idx": exit_idx,
  308|             "sweep_idx": latest_sweep_index(events, int(entry_index)),
  309|             "direction": floored["direction"],
  310|             "holding": duration,
  311|             "risk": floored["risk"],
  312|             "net_r": float(net),
  313|             "passive_r": passive,
  314|             "floored": bool(floored["floored"]),
  315|             "price_source": "event_metadata" if prices is not None else "journal_fallback",
  316|         })
  317| 
  318|     return {
  319|         "rows": rows,
  320|         "n_journal": len(journal_rows),
  321|         "n_floored": n_floored,
  322|         "n_atr_unpublished": n_atr_unpublished,
  323|         "n_price_fallback": n_price_fallback,
  324|         "n_walk_failed": n_walk_failed,
  325|         "n_diagnostic_failed": n_diagnostic_failed,
  326|         "notes": notes,
  327|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.timeframe_ladder.config_clone:build_clone  src/research/timeframe_ladder/config_clone.py:66  `def build_clone(timeframe: str) -> dict:`
- research.timeframe_ladder.config_clone:knob_specs  src/research/timeframe_ladder/config_clone.py:43  `def knob_specs(timeframe: str) -> list[tuple[tuple[str, ...], object]]:`  - §5 ladder knobs. H1 keeps the active session list. No D1 file.
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- research.timeframe_ladder.run:funnel_counts  src/research/timeframe_ladder/run.py:107  `def funnel_counts(events: list[dict], n_journal: int) -> dict:`  - State entries plus the journal trade count. Counts only.
- research.timeframe_ladder.run:assemble_report  src/research/timeframe_ladder/run.py:373  `def assemble_report(`  - Public report. Omits every R aggregate while expectancy_published is false.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- research.costs:xau_measured_cost_model  src/research/costs.py:347  `def xau_measured_cost_model() -> ComponentCostModel:`  - The F-082 measured XAUUSD broker calibration — the `_XAU_COST` literal that was
- research.timeframe_ladder.run:_f  src/research/timeframe_ladder/run.py:98  `def _f(value: object) -> float | None:`
- research.timeframe_ladder.run:_event_prices  src/research/timeframe_ladder/run.py:150  `def _event_prices(ev: dict) -> dict | None:`
- research.timeframe_ladder.run:_index_for_timestamp  src/research/timeframe_ladder/run.py:142  `def _index_for_timestamp(candles, opened_at: str) -> int | None:`
- research.timeframe_ladder.run:_side  src/research/timeframe_ladder/run.py:89  `def _side(direction: object) -> str:`
- research.timeframe_ladder.stop_floor:apply_stop_floor  src/research/timeframe_ladder/stop_floor.py:21  `def apply_stop_floor(`  - Return the primary-arm prices. `floored` is false when the stop already clears.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.net_rr[3]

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


============================== PACKET B-0379 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0379 (tier B) - root research.visual_crt.driver:_preflight
- Intended behaviour (spec):
  [research.visual_crt.driver] (authority: src/research/visual_crt/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - driver.py — Visual CRT ledger driver. Default bindings = MC-VCRT-XAUUSD-M15-V1.
  - Walks a corpus bar-by-bar, emits SEM-012 v2 entries for BOTH pre-registered arms, and resolves each through ``forward_walk(exit_model="intrabar_fixed")``.
  - CONTRACT BINDINGS. The frozen GEOMETRY below is never changed here — change the contract, with a new MC id. The COST and EXIT models are injected per run (``cost_model`` / ``adverse_fill``) precisely so a new contract can rebind them without editing this module; both default to V1's bindings, so calling ``run_arm`` without them reproduces V1 byte-for-byte (verified against the committed V1 ledgers before MC-VCRT-XAUUSD-M15-V2 was built). * corpus : measurement population only; the visual-audit corpus is a separate run * L3 pre-flight : ``dataset_integrity.validate_dataset`` is BINDING, not the
  - ISOLATION: no runtime import of the live spine from this package (AST-enforced). Note the one measured transitive touch: ``features.parent_candle._aggregate`` lazily imports ``crt_engine_v2.Candle`` when a parent period closes, so the spine's *Candle dataclass* is loaded as an OHLC container. No spine geometry, state machine, config, or decision is imported or called. ``runtime.backtest_v2.CandleLoader`` is deliberately NOT used — it lives behind a forbidden module — so this driver parses the CSV itself.
  - Outputs go only under ``results/visual_crt/``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _preflight -> summarize [i] -> write_ledger [i]
- Called from: research.visual_crt.measure:run_contract
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.visual_crt.driver:_preflight  (src/research/visual_crt/driver.py:141-147)
  141| def _preflight(path: str | Path) -> dict:
  142|     """L3 dataset-integrity gate. BINDING per the sealed contract."""
  143|     from data_ingestion.dataset_integrity import validate_dataset
  144| 
  145|     return validate_dataset(
  146|         str(path), bar_minutes=15, write_report=False, raise_on_fail=True
  147|     )

### research.visual_crt.driver:summarize  (src/research/visual_crt/driver.py:361-382)
  361| def summarize(rows: Sequence[LedgerRow], *, contract_id: str = CONTRACT_ID) -> dict:
  362|     """Diagnostic summary. NOT an economic verdict — economic_claims_allowed is false."""
  363|     n = len(rows)
  364|     if n == 0:
  365|         return {"n": 0, "verdict": "INSUFFICIENT", "note": "no entries produced"}
  366|     wins_net = [r for r in rows if r.rr_net > 0]
  367|     exp_net = sum(r.rr_net for r in rows) / n
  368|     exp_gross = sum(r.rr_gross for r in rows) / n
  369|     gains = sum(r.rr_net for r in wins_net)
  370|     losses = -sum(r.rr_net for r in rows if r.rr_net <= 0)
  371|     return {
  372|         "n": n,
  373|         "wins_net": len(wins_net),
  374|         "win_rate_net": len(wins_net) / n,
  375|         "expectancy_R_gross": exp_gross,
  376|         "expectancy_R_net": exp_net,
  377|         "profit_factor_net": (gains / losses) if losses > 0 else None,
  378|         "outcomes": {o: sum(1 for r in rows if r.outcome == o) for o in
  379|                      sorted({r.outcome for r in rows})},
  380|         "power": "SUFFICIENTLY_POPULATED" if n >= 30 else "INSUFFICIENT",
  381|         "authority": "DIAGNOSTIC_ONLY — economic_claims_allowed=false on " + contract_id,
  382|     }

### research.visual_crt.driver:write_ledger  (src/research/visual_crt/driver.py:385-391)
  385| def write_ledger(out_dir: Path, arm: str, rows: Sequence[LedgerRow]) -> Path:
  386|     out_dir.mkdir(parents=True, exist_ok=True)
  387|     path = out_dir / f"ledger_arm_{arm}.jsonl"
  388|     with open(path, "w", encoding="utf-8", newline="\n") as fh:
  389|         for r in rows:
  390|             fh.write(json.dumps(asdict(r), sort_keys=True) + "\n")
  391|     return path
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.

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


============================== PACKET B-0380 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0380 (tier B) - root research.visual_crt.measure:run_contract
- Intended behaviour (spec):
  [research.visual_crt.controls] (authority: src/research/visual_crt/controls.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - controls.py — the OOS split and control benchmarks MC-VCRT-XAUUSD-M15-V1 declared.
  - WHY THIS EXISTS --------------- V1's sealed contract declared both of these and its run produced neither:
  - * ``splits.scheme = single_holdout_chronologic`` — embargo 96 M15 bars (24h), purge train units whose 40-bar exit horizon overlaps the test start, seed 20260817, "exact dates locked in split_manifest at run time". No ``split_manifest.json`` was ever written. * ``metrics.success_gate`` — "…AND beats the pre-registered controls (random_entry, long_only)". No control was ever run.
  - ``driver.py`` contained no split, embargo, purge, or control code at all. This module is the first execution of those sealed definitions; it does not invent them. Every parameter is read from the contract, never redeclared here.
  - This does NOT reopen F-081. Controls and an OOS split are hurdles a POSITIVE result must clear — an arm rejected at the absolute-expectancy stage never reaches them, so their absence cannot have turned an edge into a null. They bind precisely when something comes back positive.
  [research.visual_crt.measure] (authority: src/research/visual_crt/measure.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - measure.py — run a sealed Visual CRT measurement contract end to end.
  - Reads an ``MC-VCRT-*`` instance, binds the cost and exit models it declares, walks both pre-registered arms, runs the declared controls, applies the declared OOS split, and writes every evidence artifact the contract names.
  - The contract is the authority. Nothing here declares a threshold, a seed, a split fraction, or a cost component — each is read from the sealed JSON, so running V1 and running V2 differ only by which file is passed in.
  - AUTHORITY: diagnostic only. ``economic_claims_allowed`` is false on every instance to date; a calibrated cost model does not change that (MEASUREMENT_CONTRACT.md section 2, E4).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _profit_factor -> single_holdout_chronologic [i] -> rows_for [i] -> long_only_control [i] -> _resolve -> _row -> random_entry_control [i] -> _atr_at
- Called from: research.visual_crt.measure:_arm_block, research.visual_crt.measure:run_contract
KNOWN (already recorded - do NOT re-report these):
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif

CODE (only these functions are under review; STUBS are context only)
### research.visual_crt.controls:single_holdout_chronologic  (src/research/visual_crt/controls.py:47-108)
   47| def single_holdout_chronologic(
   48|     rows: Sequence[LedgerRow],
   49|     *,
   50|     oos_fraction: float = 0.20,
   51|     embargo_bars: int = EMBARGO_BARS,
   52|     horizon_bars: int = HORIZON_BARS,
   53| ) -> dict:
   54|     """Split one arm's entries chronologically, with embargo and purge.
   55| 
   56|     Returns a manifest dict (never writes). Contract wording: "last 20% of entries by entry_ts,
   57|     computed per arm after inclusion; exact dates locked in split_manifest at run time".
   58| 
   59|     Three groups, and the purged/embargoed units belong to NEITHER — dropping them is the point:
   60| 
   61|       OOS     the last `oos_fraction` of entries by entry_ts.
   62|       PURGED  IS entries whose `horizon_bars` exit window reaches into the OOS region. Their
   63|               outcome is partly determined by bars the OOS set also uses, so keeping them would
   64|               leak.
   65|       EMBARGO IS entries inside `embargo_bars` of the OOS start. Purge removes horizon overlap;
   66|               the embargo additionally removes near-boundary serial correlation.
   67|     """
   68|     if not rows:
   69|         return {"n": 0, "is": [], "oos": [], "purged": [], "embargoed": [],
   70|                 "note": "no entries produced"}
   71|     if not 0.0 < oos_fraction < 1.0:
   72|         raise ValueError(f"oos_fraction must be in (0,1), got {oos_fraction}")
   73| 
   74|     ordered = sorted(rows, key=lambda r: (r.entry_ts, r.entry_index))
   75|     n = len(ordered)
   76|     n_oos = max(1, int(round(n * oos_fraction)))
   77|     split_at = n - n_oos
   78| 
   79|     oos = ordered[split_at:]
   80|     candidate_is = ordered[:split_at]
   81|     oos_start_index = min(r.entry_index for r in oos)
   82| 
   83|     is_rows, purged, embargoed = [], [], []
   84|     for r in candidate_is:
   85|         if r.entry_index + horizon_bars >= oos_start_index:
   86|             purged.append(r)
   87|         elif oos_start_index - r.entry_index <= embargo_bars:
   88|             embargoed.append(r)
   89|         else:
   90|             is_rows.append(r)
   91| 
   92|     return {
   93|         "n": n,
   94|         "oos_fraction_declared": oos_fraction,
   95|         "embargo_bars": embargo_bars,
   96|         "purge_horizon_bars": horizon_bars,
   97|         "oos_start_entry_index": oos_start_index,
   98|         "oos_start_entry_ts": min(r.entry_ts for r in oos),
   99|         "is_last_entry_ts": max((r.entry_ts for r in is_rows), default=None),
  100|         "counts": {
  101|             "is": len(is_rows), "oos": len(oos),
  102|             "purged": len(purged), "embargoed": len(embargoed),
  103|         },
  104|         "is": [r.entry_index for r in is_rows],
  105|         "oos": [r.entry_index for r in oos],
  106|         "purged": [r.entry_index for r in purged],
  107|         "embargoed": [r.entry_index for r in embargoed],
  108|     }

### research.visual_crt.controls:rows_for  (src/research/visual_crt/controls.py:111-116)
  111| def rows_for(rows: Sequence[LedgerRow], manifest: dict, group: str) -> list[LedgerRow]:
  112|     """Select the LedgerRows belonging to one split group."""
  113|     if group not in ("is", "oos", "purged", "embargoed"):
  114|         raise ValueError(f"unknown split group {group!r}")
  115|     wanted = set(manifest.get(group) or [])
  116|     return [r for r in rows if r.entry_index in wanted]

### research.visual_crt.controls:long_only_control  (src/research/visual_crt/controls.py:183-208)
  183| def long_only_control(
  184|     bars: Sequence[Bar],
  185|     rows: Sequence[LedgerRow],
  186|     *,
  187|     cost_model=None,
  188|     adverse_fill=None,
  189| ) -> list[LedgerRow]:
  190|     """The arm's own entry bars and geometry, direction forced LONG.
  191| 
  192|     The binding control for this corpus: XAUUSD trended up across 2024-05 -> 2026-05, so an arm
  193|     must beat passive long exposure at the same moments, not merely beat zero. Shorts flip; longs
  194|     are re-resolved unchanged and so reproduce their arm rows exactly.
  195|     """
  196|     out: list[LedgerRow] = []
  197|     for r in rows:
  198|         resolved = _resolve(
  199|             bars, instrument=r.instrument, entry_index=r.entry_index, direction="long",
  200|             entry=r.entry, atr_abs=r.atr_abs, sl_atr_mult=r.sl_atr_mult,
  201|             tp_atr_mult=r.tp_atr_mult, cost_model=cost_model, adverse_fill=adverse_fill,
  202|         )
  203|         if resolved is None:
  204|             continue
  205|         out.append(_row(r, arm_label=f"{r.arm}_long_only", entry_index=r.entry_index,
  206|                         direction="long", entry=r.entry, atr_abs=r.atr_abs,
  207|                         sl_atr_mult=r.sl_atr_mult, resolved=resolved, ts=r.entry_ts))
  208|     return out

### research.visual_crt.controls:_resolve  (src/research/visual_crt/controls.py:123-159)
  123| def _resolve(
  124|     bars: Sequence[Bar],
  125|     *,
  126|     instrument: str,
  127|     entry_index: int,
  128|     direction: str,
  129|     entry: float,
  130|     atr_abs: float,
  131|     sl_atr_mult: float,
  132|     tp_atr_mult: float,
  133|     cost_model,
  134|     adverse_fill,
  135| ) -> tuple[str, float, float, int, float, float] | None:
  136|     """Resolve one synthetic entry through the arm's own exit + cost basis."""
  137|     future = bars[entry_index + 1: entry_index + 1 + HORIZON_BARS]
  138|     if len(future) < HORIZON_BARS:
  139|         return None
  140|     sig = Signal(
  141|         instrument=instrument,
  142|         timestamp=bars[entry_index].timestamp,
  143|         entry_index=entry_index,
  144|         direction=direction,
  145|         entry=entry,
  146|         sl_atr_mult=sl_atr_mult,
  147|         tp_atr_mult=tp_atr_mult,
  148|         atr=atr_abs,
  149|     )
  150|     out = forward_walk(
  151|         sig, future, max_forward=HORIZON_BARS, exit_model="intrabar_fixed",
  152|         adverse_fill=adverse_fill,
  153|     )
  154|     risk_distance = sl_atr_mult * atr_abs
  155|     net = _net_r(
  156|         out.rr_achieved, entry, risk_distance,
  157|         exit_kind=out.outcome, direction=direction, cost_model=cost_model,
  158|     )
  159|     return out.outcome, out.rr_achieved, net, out.duration_candles, out.mfe, out.mae

### research.visual_crt.controls:_row  (src/research/visual_crt/controls.py:162-180)
  162| def _row(base: LedgerRow, *, arm_label: str, entry_index: int, direction: str,
  163|          entry: float, atr_abs: float, sl_atr_mult: float, resolved, ts: str) -> LedgerRow:
  164|     outcome, gross, net, dur, mfe, mae = resolved
  165|     return replace(
  166|         base,
  167|         arm=arm_label,
  168|         entry_ts=ts,
  169|         entry_index=entry_index,
  170|         direction=direction,
  171|         entry=entry,
  172|         atr_abs=atr_abs,
  173|         sl_atr_mult=sl_atr_mult,
  174|         outcome=outcome,
  175|         rr_gross=gross,
  176|         rr_net=net,
  177|         duration_candles=dur,
  178|         mfe=mfe,
  179|         mae=mae,
  180|     )

### research.visual_crt.controls:random_entry_control  (src/research/visual_crt/controls.py:211-256)
  211| def random_entry_control(
  212|     bars: Sequence[Bar],
  213|     rows: Sequence[LedgerRow],
  214|     *,
  215|     seed: int,
  216|     cost_model=None,
  217|     adverse_fill=None,
  218| ) -> list[LedgerRow]:
  219|     """Same n, same direction mix, same SL/TP geometry — entry bars drawn uniformly.
  220| 
  221|     ATR is taken at the DRAWN bar, not carried from the arm's entry: carrying it would import
  222|     the arm's volatility selection into a control meant to have none. `sl_atr_mult` is drawn from
  223|     the arm's own distribution so the risk geometry matches.
  224|     """
  225|     if not rows:
  226|         return []
  227|     rng = random.Random(seed)
  228|     directions = [r.direction for r in rows]
  229|     sl_mults = [r.sl_atr_mult for r in rows]
  230|     rng.shuffle(directions)
  231|     rng.shuffle(sl_mults)
  232| 
  233|     lo, hi = 20, len(bars) - HORIZON_BARS - 1
  234|     if hi <= lo:
  235|         return []
  236|     pool = rng.sample(range(lo, hi), min(len(rows), hi - lo))
  237| 
  238|     template = rows[0]
  239|     out: list[LedgerRow] = []
  240|     for k, idx in enumerate(pool):
  241|         bar = bars[idx]
  242|         atr_abs = _atr_at(bars, idx)
  243|         if atr_abs <= 0:
  244|             continue
  245|         resolved = _resolve(
  246|             bars, instrument=template.instrument, entry_index=idx, direction=directions[k],
  247|             entry=bar.close, atr_abs=atr_abs, sl_atr_mult=sl_mults[k],
  248|             tp_atr_mult=template.tp_atr_mult, cost_model=cost_model, adverse_fill=adverse_fill,
  249|         )
  250|         if resolved is None:
  251|             continue
  252|         out.append(_row(template, arm_label=f"{template.arm}_random_entry", entry_index=idx,
  253|                         direction=directions[k], entry=bar.close, atr_abs=atr_abs,
  254|                         sl_atr_mult=sl_mults[k], resolved=resolved,
  255|                         ts=bar.timestamp.isoformat()))
  256|     return out

### research.visual_crt.controls:_atr_at  (src/research/visual_crt/controls.py:259-264)
  259| def _atr_at(bars: Sequence[Bar], index: int, period: int = 14) -> float:
  260|     """ATR at `index`, computed causally from the same research indicator the driver uses."""
  261|     from research.indicators import atr as research_atr
  262| 
  263|     window = bars[max(0, index - (period + 1)): index + 1]
  264|     return research_atr(window, period)
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.visual_crt.driver:_net_r  src/research/visual_crt/driver.py:150  `def _net_r(`  - Net an outcome's gross R by the bound cost model.
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
TRIVIAL (omitted, <= 4 lines): _profit_factor

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0381 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0381 (tier B) - root research.visual_crt.measure:run_contract
- Intended behaviour (spec):
  [research.visual_crt.measure] (authority: src/research/visual_crt/measure.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - measure.py — run a sealed Visual CRT measurement contract end to end.
  - Reads an ``MC-VCRT-*`` instance, binds the cost and exit models it declares, walks both pre-registered arms, runs the declared controls, applies the declared OOS split, and writes every evidence artifact the contract names.
  - The contract is the authority. Nothing here declares a threshold, a seed, a split fraction, or a cost component — each is read from the sealed JSON, so running V1 and running V2 differ only by which file is passed in.
  - AUTHORITY: diagnostic only. ``economic_claims_allowed`` is false on every instance to date; a calibrated cost model does not change that (MEASUREMENT_CONTRACT.md section 2, E4).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_contract -> _corpus_from_population -> _bind_cost_model -> _bind_adverse_fill -> _cost_fixture -> _write_jsonl -> _arm_block -> _stats
- Called from: scripts.research.vcrt_remeasure_v2:main
KNOWN (already recorded - do NOT re-report these):
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif

CODE (only these functions are under review; STUBS are context only)
### research.visual_crt.measure:run_contract  (src/research/visual_crt/measure.py:191-333)
  191| def run_contract(contract_path: str | Path, out_dir: str | Path) -> dict:
  192|     """Execute a sealed contract. Returns the metrics dict (also written to disk)."""
  193|     contract_path = Path(contract_path)
  194|     contract = json.loads(contract_path.read_text(encoding="utf-8"))
  195|     contract_id = contract["contract_id"]
  196|     out = Path(out_dir)
  197|     out.mkdir(parents=True, exist_ok=True)
  198| 
  199|     corpus, declared_sha = _corpus_from_population(contract["population"])
  200|     # CH-corpus-ssot (2026-10-08): one authoritative corpus — admitted, sequence-checked and
  201|     # hashed once by corpus_store.load; bars and the reported sha come from that same object.
  202|     from data_ingestion.corpus_store import load as corpus_load
  203|     from data_ingestion.dataset_integrity import validate_dataset
  204| 
  205|     admitted = corpus_load(corpus, "XAUUSD")
  206|     actual_sha = admitted.sha256
  207|     if declared_sha and actual_sha != declared_sha:
  208|         raise ValueError(
  209|             f"measure: corpus sha256 mismatch — contract declares {declared_sha}, "
  210|             f"SSOT corpus is {actual_sha}. The population is a frozen dimension."
  211|         )
  212| 
  213|     l3 = validate_dataset(admitted.path, bar_minutes=15, write_report=False, raise_on_fail=True)
  214|     bars = load_bars(admitted)
  215| 
  216|     cost_model, cost_prov = _bind_cost_model(contract)
  217|     adverse_fill, fill_prov = _bind_adverse_fill(contract)
  218|     instrument = "XAUUSD"
  219| 
  220|     (out / "population_fingerprint.json").write_text(json.dumps({
  221|         "contract_id": contract_id,
  222|         "corpus_path": corpus,
  223|         "corpus_sha256": actual_sha,
  224|         "bars": len(bars),
  225|         "first_ts": bars[0].timestamp.isoformat(),
  226|         "last_ts": bars[-1].timestamp.isoformat(),
  227|         "l3_dataset_integrity": {"decision": l3.get("decision") if isinstance(l3, dict) else str(l3)},
  228|         "visual_audit_corpus_EXCLUDED": require(
  229|             contract, "visual_audit_corpus_EXCLUDED", section_name="contract",
  230|             consumer="run_contract"),
  231|     }, indent=2) + "\n", encoding="utf-8")
  232| 
  233|     (out / "cost_exit_fixture.json").write_text(json.dumps({
  234|         "contract_id": contract_id,
  235|         "cost_model": cost_prov,
  236|         "fill_model": fill_prov,
  237|         "worked_example": _cost_fixture(cost_model),
  238|     }, indent=2) + "\n", encoding="utf-8")
  239| 
  240|     entry_rules = {"A": "displacement close", "B": "retest close"}
  241|     metrics: dict = {
  242|         "contract_id": contract_id,
  243|         "sem_012_version": 2,
  244|         "corpus": {"path": corpus, "sha256": actual_sha, "bars": len(bars), "dataset_id": admitted.dataset_id, "provenance": admitted.provenance()},
  245|         "multiplicity": require(contract, "multiplicity", section_name="contract",
  246|                                 consumer="run_contract"),
  247|         "crit_2sided": CRIT_2SIDED,
  248|         "authority": "DIAGNOSTIC_ONLY. economic_claims_allowed="
  249|                      f"{contract['trust_status']['economic_claims_allowed']}.",
  250|         "arms": {}, "controls": {}, "splits": {},
  251|     }
  252| 
  253|     # The FROZEN schema (additionalProperties:false everywhere) has no slot for a control
  254|     # configuration block, so controls are declared in `metrics.success_gate` prose — which BOTH
  255|     # V1 and V2 carry — and seeded from `splits.seed`, the one seed the schema does allow. Running
  256|     # V1 through here therefore also produces the controls V1 declared and never ran.
  257|     metrics_block = require(contract, "metrics", section_name="contract", consumer="run_contract")
  258|     gate_text = str(require(metrics_block, "success_gate", section_name="metrics",
  259|                             consumer="run_contract"))
  260|     ctrl_cfg = ("random_entry" in gate_text) and ("long_only" in gate_text)
  261|     seed = int(contract["splits"]["seed"])
  262| 
  263|     split_manifests: dict = {}
  264|     for arm in ARMS:
  265|         rows = run_arm(bars, arm, instrument=instrument, corpus_path=corpus,
  266|                        corpus_sha256=actual_sha, cost_model=cost_model,
  267|                        adverse_fill=adverse_fill, contract_id=contract_id,
  268|                        calendar=admitted.calendar)
  269|         _write_jsonl(out / f"ledger_arm_{arm}.jsonl", rows)
  270|         metrics["arms"][arm] = _arm_block(rows, entry_rules.get(arm, arm))
  271| 
  272|         sm = single_holdout_chronologic(
  273|             rows,
  274|             oos_fraction=0.20,
  275|             horizon_bars=HORIZON_BARS,
  276|         )
  277|         split_manifests[arm] = sm
  278|         metrics["splits"][arm] = {
  279|             "counts": sm["counts"],
  280|             "oos_start_entry_ts": sm.get("oos_start_entry_ts"),
  281|             "is": _arm_block(rows_for(rows, sm, "is"), "in-sample")["net"],
  282|             "oos": _arm_block(rows_for(rows, sm, "oos"), "out-of-sample")["net"],
  283|         }
  284| 
  285|         if ctrl_cfg:
  286|             lo = long_only_control(bars, rows, cost_model=cost_model, adverse_fill=adverse_fill)
  287|             re_ = random_entry_control(bars, rows, seed=seed, cost_model=cost_model,
  288|                                        adverse_fill=adverse_fill)
  289|             _write_jsonl(out / f"controls_long_only_{arm}.jsonl", lo)
  290|             _write_jsonl(out / f"controls_random_entry_{arm}.jsonl", re_)
  291|             metrics["controls"][arm] = {
  292|                 "long_only": _arm_block(lo, "arm bars, direction forced long"),
  293|                 "random_entry": _arm_block(re_, f"uniform bars, seed {seed}"),
  294|                 "arm_beats_long_only": metrics["arms"][arm]["net"]["mean_R"]
  295|                                        > _arm_block(lo, "")["net"]["mean_R"],
  296|                 "arm_beats_random_entry": metrics["arms"][arm]["net"]["mean_R"]
  297|                                           > _arm_block(re_, "")["net"]["mean_R"],
  298|             }
  299| 
  300|     (out / "split_manifest.json").write_text(
  301|         json.dumps({"contract_id": contract_id,
  302|                     "scheme": contract["splits"]["scheme"],
  303|                     "embargo": contract["splits"]["embargo"],
  304|                     "purge": contract["splits"]["purge"],
  305|                     "seed": contract["splits"]["seed"],
  306|                     "arms": split_manifests}, indent=2) + "\n", encoding="utf-8")
  307| 
  308|     for arm, block in metrics["arms"].items():
  309|         gross_zero = not block["gross"]["excludes_zero"]
  310|         block["verdict"] = (
  311|             "REJECT — gross expectancy indistinguishable from zero" if gross_zero
  312|             else ("REJECT — gross expectancy significantly NEGATIVE"
  313|                   if block["gross"]["mean_R"] < 0 else "GROSS_POSITIVE_INVESTIGATE")
  314|         )
  315|     metrics["conclusion"] = (
  316|         "0 PROMOTE. Both pre-registered arms REJECT."
  317|         if all(a["verdict"].startswith("REJECT") for a in metrics["arms"].values())
  318|         else "AT LEAST ONE ARM DID NOT REJECT — investigate before registering anything."
  319|     )
  320|     # tie_break=TIE_BREAK_PRODUCTION: this driver measures via forward_walk, which
  321|     # hardcodes the SL-first convention (CH-measurement-basis-declaration).
  322|     metrics["provenance"] = provenance_block(
  323|         "intrabar_fixed", 12.0,
  324|         tie_break=TIE_BREAK_PRODUCTION,
  325|         cost_model=cost_prov if isinstance(cost_prov, dict) else None,
  326|         fill_model=fill_prov if isinstance(fill_prov, dict) else None,
  327|     )
  328| 
  329|     (out / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
  330|     (out / "summary.json").write_text(json.dumps(
  331|         {a: summarize([], contract_id=contract_id) | metrics["arms"][a] for a in metrics["arms"]},
  332|         indent=2) + "\n", encoding="utf-8")
  333|     return metrics

### research.visual_crt.measure:_corpus_from_population  (src/research/visual_crt/measure.py:76-91)
   76| def _corpus_from_population(population: dict) -> tuple[str, str | None]:
   77|     """Recover the corpus path + sha256 from the frozen `population` surface.
   78| 
   79|     They are stated inside `inclusion_rule` prose rather than as separate keys. `population` is
   80|     a FROZEN dimension carried byte-identically from V1, so they are parsed out rather than the
   81|     surface being reshaped to be more convenient.
   82|     """
   83|     import re
   84| 
   85|     text = require(population, "inclusion_rule", section_name="population",
   86|                    consumer="_corpus_from_population")
   87|     path_m = re.search(r"((?:data/)[\w./-]+\.csv)", text)
   88|     sha_m = re.search(r"sha256\s+([0-9a-f]{64})", text)
   89|     if not path_m:
   90|         raise ValueError("measure: population.inclusion_rule names no corpus path")
   91|     return path_m.group(1), (sha_m.group(1) if sha_m else None)

### research.visual_crt.measure:_bind_cost_model  (src/research/visual_crt/measure.py:94-134)
   94| def _bind_cost_model(contract: dict):
   95|     """Build the cost model the contract declares. None == the legacy flat 12bps binding."""
   96|     costs = contract["costs"]
   97|     cid = costs["cost_model_id"]
   98|     if cid.startswith("CM-XAUUSD-LEGACY-12BPS"):
   99|         return None, {"cost_model_id": cid, "binding": "legacy_flat_12bps_in_driver"}
  100|     if not cid.startswith("CM-XAUUSD-COMPONENT-MEASURED"):
  101|         raise ValueError(f"measure: unrecognised cost_model_id {cid!r}")
  102|     # The frozen schema has no `source_manifest` field, so provenance is declared inside the
  103|     # components free text. Parse it out and STILL verify the hash — a provenance string nobody
  104|     # recomputes is a comment, not evidence.
  105|     import re
  106| 
  107|     components = require(costs, "components", section_name="costs", consumer="_bind_cost_model")
  108|     blob = " ".join(
  109|         require(c, "bps_or_formula", section_name="costs.components", consumer="_bind_cost_model")
  110|         for c in components
  111|     )
  112|     path_m = re.search(r"((?:results/)[\w./-]+\.json)", blob)
  113|     sha_m = re.search(r"sha256\s+([0-9a-f]{64})", blob)
  114|     if not path_m or not sha_m:
  115|         raise ValueError(
  116|             "measure: cost components declare no source manifest path + sha256; refusing to "
  117|             "measure against unverifiable provenance"
  118|         )
  119|     manifest_path = Path(path_m.group(1))
  120|     actual = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
  121|     declared = sha_m.group(1)
  122|     if actual != declared:
  123|         raise ValueError(
  124|             f"measure: cost manifest sha256 mismatch — contract declares {declared}, "
  125|             f"file is {actual}. Refusing to measure against unverified provenance."
  126|         )
  127|     model = ComponentCostModel.from_manifest(
  128|         json.loads(manifest_path.read_text(encoding="utf-8")),
  129|         instrument=contract["population"]["instruments"][0]
  130|         if isinstance(contract["population"].get("instruments"), list)
  131|         else "XAUUSD",
  132|         source=f"{manifest_path.as_posix()} sha256:{actual}",
  133|     )
  134|     return model, model.provenance()

### research.visual_crt.measure:_bind_adverse_fill  (src/research/visual_crt/measure.py:137-162)
  137| def _bind_adverse_fill(contract: dict):
  138|     """Build the fill model the contract declares. None == V1's perfect stop fill."""
  139|     params = require(contract["exits"], "parameters", section_name="exits",
  140|                      consumer="_bind_adverse_fill")
  141|     if "adverse_fill" not in params:
  142|         return None, "perfect_stop_fill"
  143|     text = str(params["adverse_fill"])
  144|     # The contract states the parameters in prose; parse the two numbers it names rather than
  145|     # hardcoding them here, so the sealed JSON stays the single authority.
  146|     import re
  147| 
  148|     m = re.search(r"stop_slippage\s*=\s*([0-9.]+)", text)
  149|     if not m:
  150|         raise ValueError("measure: exits.parameters.adverse_fill declares no stop_slippage")
  151|     slip = float(m.group(1))
  152|     gaps = "model_gaps=True" in text.replace(" ", "")
  153|     return (
  154|         AdverseFill(stop_slippage=slip, model_gaps=gaps),
  155|         {
  156|             "model": "adverse_fill",
  157|             "ontology_id": require(contract["exits"], "ontology_id", section_name="exits",
  158|                                    consumer="_bind_adverse_fill"),
  159|             "stop_slippage": slip,
  160|             "model_gaps": gaps,
  161|         },
  162|     )

### research.visual_crt.measure:_cost_fixture  (src/research/visual_crt/measure.py:336-348)
  336| def _cost_fixture(cost_model) -> dict:
  337|     """A worked cost example so a reader can check the model without rerunning it."""
  338|     entry, risk = 3300.0, 7.342
  339|     if cost_model is None:
  340|         return {"binding": "legacy_flat_12bps",
  341|                 "cost_R_at_entry_3300_risk_7.342": (12.0 / 10_000.0) * entry / risk}
  342|     return {
  343|         "binding": "component_measured",
  344|         "entry": entry, "risk_distance": risk,
  345|         "cost_R_stop_exit": cost_model.cost_r(entry, risk, exit_kind="SL_HIT"),
  346|         "cost_R_tp_exit": cost_model.cost_r(entry, risk, exit_kind="TP_HIT"),
  347|         "legacy_flat_cost_R_for_comparison": (12.0 / 10_000.0) * entry / risk,
  348|     }

### research.visual_crt.measure:_arm_block  (src/research/visual_crt/measure.py:165-181)
  165| def _arm_block(rows: Sequence[LedgerRow], entry_rule: str) -> dict:
  166|     gross = [r.rr_gross for r in rows]
  167|     net = [r.rr_net for r in rows]
  168|     n = len(rows)
  169|     return {
  170|         "n": n,
  171|         "entry_rule": entry_rule,
  172|         "outcomes": {o: sum(1 for r in rows if r.outcome == o)
  173|                      for o in sorted({r.outcome for r in rows})},
  174|         "win_rate_gross": (sum(1 for v in gross if v > 0) / n) if n else 0.0,
  175|         "win_rate_net": (sum(1 for v in net if v > 0) / n) if n else 0.0,
  176|         "median_risk_in_atr": statistics.median([r.sl_atr_mult for r in rows]) if n else 0.0,
  177|         "gross": _stats(gross),
  178|         "net": _stats(net),
  179|         "profit_factor_net": _profit_factor(net),
  180|         "power": "SUFFICIENTLY_POPULATED" if n >= 30 else "INSUFFICIENT",
  181|     }

### research.visual_crt.measure:_stats  (src/research/visual_crt/measure.py:52-67)
   52| def _stats(values: Sequence[float]) -> dict:
   53|     n = len(values)
   54|     if n == 0:
   55|         return {"mean_R": 0.0, "sd": 0.0, "t": 0.0, "ci975": [0.0, 0.0], "excludes_zero": False}
   56|     mean = statistics.fmean(values)
   57|     sd = statistics.stdev(values) if n > 1 else 0.0
   58|     se = sd / math.sqrt(n) if n > 1 and sd > 0 else 0.0
   59|     half = CRIT_2SIDED * se
   60|     lo, hi = mean - half, mean + half
   61|     return {
   62|         "mean_R": mean,
   63|         "sd": sd,
   64|         "t": (mean / se) if se > 0 else 0.0,
   65|         "ci975": [lo, hi],
   66|         "excludes_zero": (lo > 0.0) or (hi < 0.0),
   67|     }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- research.visual_crt.driver:load_bars  src/research/visual_crt/driver.py:112  `def load_bars(source: "AdmittedCorpus | str | Path") -> list[Bar]:`  - Parse the authoritative corpus into local Bars. Chronological order is asserted.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- research.visual_crt.driver:run_arm  src/research/visual_crt/driver.py:187  `def run_arm(`  - Walk the corpus once for one arm. Pure w.r.t. the filesystem.
- research.visual_crt.controls:single_holdout_chronologic  src/research/visual_crt/controls.py:47  `def single_holdout_chronologic(`  - Split one arm's entries chronologically, with embargo and purge.
- research.visual_crt.controls:rows_for  src/research/visual_crt/controls.py:111  `def rows_for(rows: Sequence[LedgerRow], manifest: dict, group: str) -> list[LedgerRow]:`  - Select the LedgerRows belonging to one split group.
- research.visual_crt.controls:long_only_control  src/research/visual_crt/controls.py:183  `def long_only_control(`  - The arm's own entry bars and geometry, direction forced LONG.
- research.visual_crt.controls:random_entry_control  src/research/visual_crt/controls.py:211  `def random_entry_control(`  - Same n, same direction mix, same SL/TP geometry — entry bars drawn uniformly.
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.visual_crt.driver:summarize  src/research/visual_crt/driver.py:361  `def summarize(rows: Sequence[LedgerRow], *, contract_id: str = CONTRACT_ID) -> dict:`  - Diagnostic summary. NOT an economic verdict — economic_claims_allowed is false.
- research.costs:ComponentCostModel.from_manifest  src/research/costs.py:152  `def from_manifest(cls, manifest: dict, *, instrument: str, source: str) -> "ComponentCostModel":`  - Build from an `mt5_cost_calibration` manifest dict.
TRIVIAL (omitted, <= 4 lines): _write_jsonl

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.cost_r[3], ?.provenance[2], ?.search[4], ?.sha256[2], research.measurement.forward_walk.AdverseFill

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


============================== PACKET B-0383 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0383 (tier B) - root research.evidence.visual_crt_prior:main
- Intended behaviour (spec):
  [research.evidence.visual_crt_prior] (authority: src/research/evidence/visual_crt_prior.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-VCRTPRIOR-XAUUSD-M15-V1 — sparse Visual CRT entries x FM-054 trend prior.
  - Object frozen in docs/research/visual_crt_prior_object.md. Do not retune PRIMARY after seeing y. Sparse independent SIGNAL = SEM-012 Arm A and Arm B entries (visual_crt.driver.run_arm). Prior = SEM-028 agree rule. Not F-081 walk R. Not SEM-030 mother-range.
  [research.visual_crt.driver] (authority: src/research/visual_crt/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - driver.py — Visual CRT ledger driver. Default bindings = MC-VCRT-XAUUSD-M15-V1.
  - Walks a corpus bar-by-bar, emits SEM-012 v2 entries for BOTH pre-registered arms, and resolves each through ``forward_walk(exit_model="intrabar_fixed")``.
  - CONTRACT BINDINGS. The frozen GEOMETRY below is never changed here — change the contract, with a new MC id. The COST and EXIT models are injected per run (``cost_model`` / ``adverse_fill``) precisely so a new contract can rebind them without editing this module; both default to V1's bindings, so calling ``run_arm`` without them reproduces V1 byte-for-byte (verified against the committed V1 ledgers before MC-VCRT-XAUUSD-M15-V2 was built). * corpus : measurement population only; the visual-audit corpus is a separate run * L3 pre-flight : ``dataset_integrity.validate_dataset`` is BINDING, not the
  - ISOLATION: no runtime import of the live spine from this package (AST-enforced). Note the one measured transitive touch: ``features.parent_candle._aggregate`` lazily imports ``crt_engine_v2.Candle`` when a parent period closes, so the spine's *Candle dataclass* is loaded as an OHLC container. No spine geometry, state machine, config, or decision is imported or called. ``runtime.backtest_v2.CandleLoader`` is deliberately NOT used — it lives behind a forbidden module — so this driver parses the CSV itself.
  - Outputs go only under ``results/visual_crt/``.
  [research.visual_crt.geometry] (authority: src/research/visual_crt/geometry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - geometry.py — Visual CRT sweep + directional-displacement geometry (SEM-012).
  - Pure, no-lookahead primitives. Every function inspects only the bar(s) it is handed and returns a value; no config reads, no I/O, no state.
  - Two geometries are re-expressed here against a chart-visible ``LiquidityPool`` instead of the engine's own envelope, following the ``research.weekly_sweep`` isolation precedent (reimplement the small shared arithmetic locally; never import the live spine):
  - * SWEEP — ``crt_engine_v2.RangeDetector.detect_sweep``'s boundary-cross-then-close-back- inside test (``high > ref and close < ref``, symmetric for the low side), and its short-on-high-sweep / long-on-low-sweep convention. * DISPLACEMENT — the F-074 directional contract (``CH-directional-displacement-contract``, user-authorized 2026-08-13) as implemented in ``StateMachine.try_sweep_to_displacement``: the impulse must travel AWAY from the swept side. Unsigned energy-only displacement is not legal.
  - ``body_ratio`` is imported from ``features.candle_math`` — the single source of truth for candle geometry (F-046/F-047). It is never re-derived here; the ownership lint would flag a local re-derivation, and correctly.
  [research.visual_crt.pools] (authority: src/research/visual_crt/pools.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - pools.py — chart-visible liquidity pools for the Visual CRT trade object (SEM-012).
  - A *pool* is a price level a trader could already have drawn on the chart BEFORE the sweep bar printed: the high/low of a prior CLOSED calendar H4, or the prior day's high/low.
  - This is deliberately NOT ``M15StructuralLiquidityRange`` (SEM-011). M15-SLR is the engine's trailing 14-bar (first-seed 16-bar) count-window envelope — a local extreme, not a level anyone marked in advance. The monthly TV↔production comparison measured the divergence: of 84 M15-SLR pierces, only 4/84 sat on a prior closed H4 high/low or PDH/PDL at spread tolerance, and 51/84 touched no SMC level at all. Founding on pools instead of M15-SLR is what makes this a NEW ontology rather than a re-run of F-019…F-042.
  - ISOLATION (Hypothesis Protocol, following the ``research.weekly_sweep`` precedent): this package never imports the live spine at runtime. ``Candle`` is a TYPE_CHECKING-only import. Enforced by ``tests/research/test_visual_crt_trade_object.py``.
  - NO-LOOKAHEAD: pools are derived only from parent candles that have already CLOSED. ``features.parent_candle.ParentCandleBuilder.parent_history`` guarantees this — its in-progress accumulator is never exposed. This module adds no state of its own.
  [research.visual_crt.retest] (authority: src/research/visual_crt/retest.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - retest.py — Arm B retest predicate for the Visual CRT trade object (SEM-012 v2).
  - Pure, no-lookahead. Mirrors ``crt_engine_v2.StateMachine.try_expansion_to_retest``'s adaptive-ceiling shape against a chart-visible pool.
  - DECLARED MODELLING SUBSTITUTION (MC-VCRT-XAUUSD-M15-V1, Arm B) -------------------------------------------------------------- The engine's static ceiling is ``retest_depth_max * rng.size``. A pool is a **level**, not a range, so ``rng.size`` is undefined here. This module substitutes::
  - impulse = abs(displacement.close - sweep.sweep_price)
  - That is a substitution, not a discovery. It must never be restated as "the canonical CRT retest formula". A positive Arm B result validates *this research object under this substitution*; it does not certify ``try_expansion_to_retest`` and grants that engine path no authority. Enforced as ``FC-PIPELINE-SUBSTITUTION-LAUNDERED-AS-CANON`` in the sealed contract.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): visible_pools -> _pools_from_parent -> detect_pool_retest [i] -> detect_directional_displacement [i] -> detect_pool_sweep [i] -> _pool_key [i] -> _net_r [i] -> split_rows [i]
- Called from: research.evidence.visual_crt_prior:measure, research.visual_crt.controls:_resolve, research.visual_crt.driver:run_arm
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 
- F-096: Sparse Visual CRT entries plus trend prior (SEM-032) does not transfer F-092’s magnitude prior; Arm A time-to-MFE keeps sign; Arm B is under

CODE (only these functions are under review; STUBS are context only)
### research.visual_crt.pools:visible_pools  (src/research/visual_crt/pools.py:85-116)
   85| def visible_pools(
   86|     h4_history: Sequence["Candle"],
   87|     d1_history: Sequence["Candle"],
   88|     *,
   89|     n_prior_h4: int = 1,
   90| ) -> tuple[LiquidityPool, ...]:
   91|     """Every pool a trader could have drawn, given the CLOSED parents supplied.
   92| 
   93|     Args:
   94|         h4_history: trailing CLOSED calendar-H4 parents, oldest → newest
   95|             (``ParentCandleBuilder(rule="H4", keep=n).parent_history``).
   96|         d1_history: trailing CLOSED calendar-D1 parents, oldest → newest.
   97|         n_prior_h4: how many most-recent closed H4s contribute edges. 1 = "the prior H4",
   98|             the classic CRT read. Pre-registered per experiment; not tuned in-flight.
   99| 
  100|     Returns pools ordered newest-first within each source. Empty when no parent has closed
  101|     yet — never a partial or in-progress level.
  102|     """
  103|     if n_prior_h4 < 1:
  104|         raise ValueError(f"visible_pools: n_prior_h4 must be >= 1 (got {n_prior_h4})")
  105| 
  106|     pools: list[LiquidityPool] = []
  107| 
  108|     h4 = list(h4_history)
  109|     for parent in reversed(h4[-n_prior_h4:]):
  110|         pools.extend(_pools_from_parent(parent, "H4", "PRIOR_H4_HIGH", "PRIOR_H4_LOW"))
  111| 
  112|     d1 = list(d1_history)
  113|     if d1:
  114|         pools.extend(_pools_from_parent(d1[-1], "D1", "PDH", "PDL"))
  115| 
  116|     return tuple(pools)

### research.visual_crt.pools:_pools_from_parent  (src/research/visual_crt/pools.py:65-82)
   65| def _pools_from_parent(parent: "Candle", rule: str, high_kind: str, low_kind: str) -> list[LiquidityPool]:
   66|     """Both edges of one CLOSED parent candle as pools."""
   67|     return [
   68|         LiquidityPool(
   69|             kind=high_kind,
   70|             side="HIGH",
   71|             price=float(parent.high),
   72|             formed_at_index=int(parent.index),
   73|             source_rule=rule,
   74|         ),
   75|         LiquidityPool(
   76|             kind=low_kind,
   77|             side="LOW",
   78|             price=float(parent.low),
   79|             formed_at_index=int(parent.index),
   80|             source_rule=rule,
   81|         ),
   82|     ]

### research.visual_crt.retest:detect_pool_retest  (src/research/visual_crt/retest.py:49-110)
   49| def detect_pool_retest(
   50|     bar: "Candle",
   51|     displacement: DisplacementEvent,
   52|     atr_abs: float,
   53|     *,
   54|     retest_depth_max: float,
   55|     retest_atr_depth_fraction: float,
   56|     retest_min_depth_atr_fraction: float,
   57| ) -> RetestEvent | None:
   58|     """Evaluate the retest predicate on `bar`.
   59| 
   60|     ``depth_abs`` measures how far the close still sits beyond the swept pool:
   61|     ``close - pool.price`` for LONG, ``pool.price - close`` for SHORT. A retest fires when
   62|     that distance has fallen back inside the adaptive ceiling but is not yet degenerate::
   63| 
   64|         min_depth <= depth_abs <= adaptive_ceiling
   65| 
   66|     Returns None on any miss — including a close that has crossed back through the pool
   67|     (``depth_abs < 0``), which is a failed setup rather than a deep retest.
   68|     """
   69|     if atr_abs <= 0:
   70|         return None
   71| 
   72|     age = int(bar.index) - displacement.bar_index
   73|     if age < 0:
   74|         raise ValueError(
   75|             f"detect_pool_retest: bar {bar.index} precedes displacement {displacement.bar_index}"
   76|         )
   77|     if age == 0:
   78|         return None  # the displacement bar is not its own retest
   79| 
   80|     sweep = displacement.sweep
   81|     pool_price = sweep.pool.price
   82|     close = float(bar.close)
   83| 
   84|     if displacement.direction == "long":
   85|         depth_abs = close - pool_price
   86|     else:
   87|         depth_abs = pool_price - close
   88| 
   89|     if depth_abs < 0:
   90|         return None  # closed back through the pool — setup failed, not a retest
   91| 
   92|     impulse = abs(displacement.close - sweep.sweep_price)
   93|     static_ceiling = retest_depth_max * impulse
   94|     atr_ceiling = retest_atr_depth_fraction * atr_abs
   95|     adaptive_ceiling = max(static_ceiling, atr_ceiling)
   96|     min_depth = retest_min_depth_atr_fraction * atr_abs
   97| 
   98|     if not (min_depth <= depth_abs <= adaptive_ceiling):
   99|         return None
  100| 
  101|     return RetestEvent(
  102|         displacement=displacement,
  103|         direction=displacement.direction,
  104|         bar_index=int(bar.index),
  105|         depth_abs=depth_abs,
  106|         min_depth=min_depth,
  107|         adaptive_ceiling=adaptive_ceiling,
  108|         impulse=impulse,
  109|         bars_since_displacement=age,
  110|     )

### research.visual_crt.geometry:detect_directional_displacement  (src/research/visual_crt/geometry.py:119-194)
  119| def detect_directional_displacement(
  120|     bar: "Candle",
  121|     sweep: PoolSweepEvent,
  122|     atr_abs: float,
  123|     *,
  124|     body_ratio_min: float,
  125|     atr_min_displacement: float,
  126|     atr_multiplier_min: float,
  127|     max_sweep_age_candles: int,
  128| ) -> DisplacementEvent | None:
  129|     """F-074 directional displacement, re-expressed against a `PoolSweepEvent`.
  130| 
  131|     All six gates must pass, in the same order the engine applies them:
  132| 
  133|     1. sweep age — `bar.index - sweep.bar_index <= max_sweep_age_candles`
  134|     2. direction present (guaranteed by `PoolSweepEvent`, asserted defensively)
  135|     3. **direction** — LONG requires a bullish body (close > open); SHORT bearish.
  136|        This is the F-074 contract: energy alone is not displacement.
  137|     4. **displacement past the swept level** — LONG requires close > sweep price;
  138|        SHORT requires close < sweep price.
  139|     5. body quality — `body_ratio >= body_ratio_min`
  140|     6. bar size — `candle_range >= atr_multiplier_min * atr_abs` and
  141|        `|close - open| >= atr_min_displacement * atr_abs`
  142| 
  143|     `atr_abs` is ATR in PRICE units (FM-074 `atr_absolute`), not the close-relative
  144|     canonical `atr` (FM-041). Passing the relative form silently shrinks every threshold —
  145|     the F-072 defect class. The caller owns the conversion.
  146| 
  147|     Returns None on any failed gate (the caller decides whether to keep waiting or drop
  148|     the sweep); never raises on ordinary rejection.
  149|     """
  150|     if atr_abs <= 0:
  151|         return None
  152| 
  153|     age = int(bar.index) - sweep.bar_index
  154|     if age < 0:
  155|         raise ValueError(
  156|             f"detect_directional_displacement: bar {bar.index} precedes sweep {sweep.bar_index}"
  157|         )
  158|     if age > max_sweep_age_candles:
  159|         return None
  160| 
  161|     direction = sweep.direction
  162|     if direction not in ("long", "short"):
  163|         raise ValueError(f"detect_directional_displacement: bad direction {direction!r}")
  164| 
  165|     o, h, l, c = float(bar.open), float(bar.high), float(bar.low), float(bar.close)
  166|     is_long = direction == "long"
  167| 
  168|     # Gates 3+4 — F-074 (SP-002): bodied in the intended direction AND clearing the swept
  169|     # level. One call, one implementation; the six-gate ORDER and every magnitude gate below
  170|     # are unchanged (magnitude is caller-applied, never part of the direction contract).
  171|     if not _directional_impulse(o, c, sweep.sweep_price, is_long=is_long):
  172|         return None
  173| 
  174|     # Gate 5 — body quality (canonical FM-010 identity).
  175|     br = body_ratio(o, h, l, c)
  176|     if br < body_ratio_min:
  177|         return None
  178| 
  179|     # Gate 6 — the bar must actually be large.
  180|     if candle_range(h, l) < atr_multiplier_min * atr_abs:
  181|         return None
  182|     move = abs(c - o)
  183|     if move < atr_min_displacement * atr_abs:
  184|         return None
  185| 
  186|     return DisplacementEvent(
  187|         sweep=sweep,
  188|         direction=direction,
  189|         bar_index=int(bar.index),
  190|         body_ratio=br,
  191|         move=move,
  192|         close=c,
  193|         bars_since_sweep=age,
  194|     )

### research.visual_crt.geometry:detect_pool_sweep  (src/research/visual_crt/geometry.py:70-116)
   70| def detect_pool_sweep(
   71|     bar: "Candle",
   72|     pools: Sequence[LiquidityPool],
   73| ) -> PoolSweepEvent | None:
   74|     """Boundary-cross-then-close-back-inside, evaluated on `bar` against `pools`.
   75| 
   76|     A HIGH pool is swept when the bar trades above it but closes back below; a LOW pool
   77|     when the bar trades below it but closes back above. Sweeping buy-side liquidity (a
   78|     HIGH pool) implies a SHORT; sweeping sell-side (a LOW pool) implies a LONG.
   79| 
   80|     When several pools are swept on one bar the FURTHEST pierced level wins — the deepest
   81|     stop-run is the one a trader would read as the liquidity event. Ties resolve to the
   82|     first pool in the supplied order, so the caller's ordering is the tie-break and the
   83|     result is deterministic.
   84| 
   85|     Pools formed at or after `bar.index` are ignored: a level is only sweepable once it is
   86|     already on the chart.
   87|     """
   88|     high = float(bar.high)
   89|     low = float(bar.low)
   90|     close = float(bar.close)
   91|     idx = int(bar.index)
   92| 
   93|     best: PoolSweepEvent | None = None
   94|     best_depth = 0.0
   95| 
   96|     for pool in pools:
   97|         if pool.formed_at_index >= idx:
   98|             continue  # not yet visible when this bar traded
   99|         if pool.side == "HIGH":
  100|             if _swept_high(high, close, pool.price):
  101|                 depth = high - pool.price
  102|                 if depth > best_depth:
  103|                     best_depth = depth
  104|                     best = PoolSweepEvent(
  105|                         pool=pool, direction="short", sweep_price=high, bar_index=idx
  106|                     )
  107|         else:
  108|             if _swept_low(low, close, pool.price):
  109|                 depth = pool.price - low
  110|                 if depth > best_depth:
  111|                     best_depth = depth
  112|                     best = PoolSweepEvent(
  113|                         pool=pool, direction="long", sweep_price=low, bar_index=idx
  114|                     )
  115| 
  116|     return best

### research.visual_crt.driver:_net_r  (src/research/visual_crt/driver.py:150-178)
  150| def _net_r(
  151|     rr_gross: float,
  152|     entry: float,
  153|     risk_distance: float,
  154|     *,
  155|     exit_kind: str = "SL_HIT",
  156|     direction: str = "long",
  157|     cost_model=None,
  158| ) -> float:
  159|     """Net an outcome's gross R by the bound cost model.
  160| 
  161|     ``cost_model=None`` is the V1 binding: the declared 12bps round-trip constant. Cost is a
  162|     fraction of notional and R is priced in `risk_distance`, so the cost in R is
  163|     (bps/10000 * entry) / risk_distance. 12bps is the LEGACY UNCALIBRATED constant — every net
  164|     figure it produces is DIAGNOSTIC (FC-COST-MODEL-SUBSTITUTION), and F-082 measured it
  165|     over-charging XAUUSD by ~11x.
  166| 
  167|     Any other value must expose `cost_r(entry, risk_distance, exit_kind=..., direction=...)` —
  168|     i.e. `research.costs.ComponentCostModel` (SEM-015), which is exit-aware: stop slippage is
  169|     charged on a stop exit and never on a take-profit.
  170|     """
  171|     if risk_distance <= 0:
  172|         return rr_gross
  173|     if cost_model is None:
  174|         cost_price = (ROUND_TRIP_BPS / 10_000.0) * entry
  175|         return rr_gross - (cost_price / risk_distance)
  176|     return rr_gross - cost_model.cost_r(
  177|         entry, risk_distance, exit_kind=exit_kind, direction=direction
  178|     )

### research.evidence.visual_crt_prior:split_rows  (src/research/evidence/visual_crt_prior.py:104-124)
  104| def split_rows(rows: list[dict[str, Any]]) -> tuple[list[dict], list[dict], dict]:
  105|     embargo = timedelta(minutes=_BAR_MINUTES * EMBARGO_BARS)
  106|     purge = timedelta(minutes=_BAR_MINUTES * HORIZON_BARS)
  107|     train_last = HOLDOUT_START - max(embargo, purge)
  108|     train = [r for r in rows if r["ts"] <= train_last]
  109|     hold = [r for r in rows if r["ts"] >= HOLDOUT_START]
  110|     dropped = [r for r in rows if train_last < r["ts"] < HOLDOUT_START]
  111|     manifest = {
  112|         "holdout_start": HOLDOUT_START.isoformat(sep=" "),
  113|         "train_last_allowed": train_last.isoformat(sep=" "),
  114|         "embargo_bars": EMBARGO_BARS,
  115|         "purge_horizon_bars": HORIZON_BARS,
  116|         "n_train": len(train),
  117|         "n_holdout": len(hold),
  118|         "n_embargo_dropped": len(dropped),
  119|         "f086_stride_spent": False,
  120|         "f081_entry_fraction_oos_spent": False,
  121|         "sparse_signal_is_sem012_entries": True,
  122|         "sem030_not_retuned": True,
  123|     }
  124|     return train, hold, manifest
STUBS (callees outside this flow - signature + first docstring line only)
- structure.predicates:directional_impulse  src/structure/predicates.py:95  `def directional_impulse(`  - The F-074 directional displacement contract (user-authorized 2026-08-13).
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
TRIVIAL (omitted, <= 4 lines): _pool_key

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.cost_r[3]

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


============================== PACKET B-0384 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0384 (tier B) - root research.xau_metals_protocol:protocol_sha256
- Intended behaviour (spec):
  [research.xau_metals_protocol] (authority: src/research/xau_metals_protocol.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - xau_metals_protocol.py ====================== Loader + pure helpers for **xau_metals_protocol_v1** (pre-registered).
  - Frozen BEFORE re-measurement. Changing economics requires a new protocol_id and a new JSON file — do not mutate v1 constants in place after OOS is seen.
  - Authority: research-only. Does not wire live spine.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): protocol_sha256 -> net_rr [i] -> cost_r_fixed_usd -> cost_r_flat_bps -> train_quantiles [i] -> assign_random_match_control [i] -> load_protocol -> seed_u32
- Called from: research.xau_metals_protocol:primary_usd, research.xau_metals_protocol:sensitivity_usd_grid, scripts.research.rerun_xau_metals_m4:main, scripts.research.run_xau_metals_protocol_v1:apply_costs, scripts.research.run_xau_metals_protocol_v1:assign_arms

CODE (only these functions are under review; STUBS are context only)
### research.xau_metals_protocol:net_rr  (src/research/xau_metals_protocol.py:87-115)
   87| def net_rr(
   88|     gross_rr: float,
   89|     entry: float,
   90|     atr_abs: float,
   91|     *,
   92|     sl_atr_mult: float,
   93|     protocol: Optional[dict] = None,
   94|     cost_mode: str = "primary",
   95|     usd_round_trip: Optional[float] = None,
   96| ) -> float:
   97|     """Net gross R under protocol cost (primary or explicit usd override)."""
   98|     proto = protocol or load_protocol()
   99|     exit_g = proto["exit_geometry"]
  100|     sl = float(require(exit_g, "sl_atr_mult", section_name="exit_geometry",
  101|                        consumer="net_rr"))
  102|     cm = proto["cost_model"]
  103|     if cost_mode == "primary" or usd_round_trip is not None:
  104|         usd = (
  105|             float(usd_round_trip)
  106|             if usd_round_trip is not None
  107|             else float(cm["primary"]["usd_round_trip"])
  108|         )
  109|         c = cost_r_fixed_usd(entry, atr_abs, sl_atr_mult=sl, usd_round_trip=usd)
  110|     elif cost_mode == "legacy_bps":
  111|         bps = float(cm["legacy_diagnostic"]["round_trip_bps"])
  112|         c = cost_r_flat_bps(entry, atr_abs, sl_atr_mult=sl, round_trip_bps=bps)
  113|     else:
  114|         raise ProtocolError(f"unknown cost_mode={cost_mode!r}")
  115|     return float(gross_rr) - c

### research.xau_metals_protocol:cost_r_fixed_usd  (src/research/xau_metals_protocol.py:57-70)
   57| def cost_r_fixed_usd(
   58|     entry: float,
   59|     atr_abs: float,
   60|     *,
   61|     sl_atr_mult: float,
   62|     usd_round_trip: float,
   63| ) -> float:
   64|     """Primary XAU_COST_V1: cost_R = usd_rt / risk_distance."""
   65|     risk = sl_atr_mult * atr_abs
   66|     if risk <= 0:
   67|         raise ProtocolError(f"non-positive risk_distance={risk}")
   68|     if usd_round_trip < 0:
   69|         raise ProtocolError("usd_round_trip must be >= 0")
   70|     return float(usd_round_trip) / float(risk)

### research.xau_metals_protocol:cost_r_flat_bps  (src/research/xau_metals_protocol.py:73-84)
   73| def cost_r_flat_bps(
   74|     entry: float,
   75|     atr_abs: float,
   76|     *,
   77|     sl_atr_mult: float,
   78|     round_trip_bps: float,
   79| ) -> float:
   80|     """Legacy diagnostic only under v1."""
   81|     risk = sl_atr_mult * atr_abs
   82|     if risk <= 0:
   83|         raise ProtocolError(f"non-positive risk_distance={risk}")
   84|     return (float(round_trip_bps) / 10_000.0) * float(entry) / float(risk)

### research.xau_metals_protocol:train_quantiles  (src/research/xau_metals_protocol.py:118-132)
  118| def train_quantiles(
  119|     scores: Sequence[float], low_pct: float = 10.0, high_pct: float = 90.0
  120| ) -> dict[str, float]:
  121|     import numpy as np
  122| 
  123|     a = np.asarray(list(scores), dtype=float)
  124|     if a.size < 10:
  125|         raise ProtocolError(f"need >=10 train scores, got {a.size}")
  126|     return {
  127|         "n": int(a.size),
  128|         "p_low": float(np.percentile(a, low_pct)),
  129|         "p_high": float(np.percentile(a, high_pct)),
  130|         "low_pct": float(low_pct),
  131|         "high_pct": float(high_pct),
  132|     }

### research.xau_metals_protocol:assign_random_match_control  (src/research/xau_metals_protocol.py:135-190)
  135| def assign_random_match_control(
  136|     *,
  137|     n_units: int,
  138|     splits: Sequence[str],
  139|     in_top: Sequence[bool],
  140|     protocol: Optional[dict] = None,
  141| ) -> list[bool]:
  142|     """XAU_CTRL_V1: per-split size-match to top decile; single membership vector.
  143| 
  144|     Returns list[bool] membership in random_match_n (length n_units).
  145|     Acceptance: count(random)==count(top) and per-split equality.
  146|     """
  147|     import random
  148| 
  149|     proto = protocol or load_protocol()
  150|     ctrl = proto["control_arm"]
  151|     if ctrl.get("id") != "XAU_CTRL_V1_RANDOM_MATCH":
  152|         raise ProtocolError("control_arm id mismatch")
  153| 
  154|     material = ctrl["seeds"]["material"]
  155|     s_train = seed_u32(material, "train")
  156|     s_oos = seed_u32(material, "oos")
  157| 
  158|     train_idx = [i for i in range(n_units) if splits[i] == "train"]
  159|     oos_idx = [i for i in range(n_units) if splits[i] == "oos"]
  160|     top_train = [i for i in train_idx if in_top[i]]
  161|     top_oos = [i for i in oos_idx if in_top[i]]
  162| 
  163|     def _draw(pool: list[int], k: int, seed: int) -> list[int]:
  164|         if k == 0:
  165|             return []
  166|         if k > len(pool):
  167|             raise ProtocolError(
  168|                 f"cannot size-match k={k} from pool={len(pool)}"
  169|             )
  170|         rng = random.Random(seed)
  171|         return sorted(rng.sample(pool, k))
  172| 
  173|     rand_train = _draw(train_idx, len(top_train), s_train)
  174|     rand_oos = _draw(oos_idx, len(top_oos), s_oos)
  175|     member = [False] * n_units
  176|     for i in rand_train + rand_oos:
  177|         member[i] = True
  178| 
  179|     # acceptance_test
  180|     n_top = sum(1 for x in in_top if x)
  181|     n_rand = sum(1 for x in member if x)
  182|     if n_rand != n_top:
  183|         raise ProtocolError(
  184|             f"control acceptance failed: len(random)={n_rand} != len(top)={n_top}"
  185|         )
  186|     if sum(member[i] for i in train_idx) != len(top_train):
  187|         raise ProtocolError("control train size-match failed")
  188|     if sum(member[i] for i in oos_idx) != len(top_oos):
  189|         raise ProtocolError("control oos size-match failed")
  190|     return member

### research.xau_metals_protocol:load_protocol  (src/research/xau_metals_protocol.py:33-42)
   33| def load_protocol(path: str | None = None) -> dict[str, Any]:
   34|     p = Path(path) if path else DEFAULT_PROTOCOL_PATH
   35|     if not p.exists():
   36|         raise FileNotFoundError(p)
   37|     data = json.loads(p.read_text(encoding="utf-8"))
   38|     if data.get("protocol_id") != PROTOCOL_ID and path is None:
   39|         raise ProtocolError(
   40|             f"default protocol_id mismatch: {data.get('protocol_id')!r}"
   41|         )
   42|     return data
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): protocol_sha256, seed_u32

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

