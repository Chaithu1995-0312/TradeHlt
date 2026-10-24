EPIC-86 TIER D batch 41 (wave D1): 5 flows, ~1406 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0408 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0408 (tier D) - root scripts.research.crt_occupancy_lib:run_crt_occupancy_feeder
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_crt_occupancy_feeder -> limited_stream -> promote_events -> verify_chart_parseable -> write_sidecar_meta [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_occupancy_lib:run_crt_occupancy_feeder  (scripts/research/crt_occupancy_lib.py:98-236)
   98| def run_crt_occupancy_feeder(
   99|     *,
  100|     out_dir: Path | str,
  101|     limit: int = 3000,
  102|     csv: str = CSV_DEFAULT,
  103|     instrument: str = INSTRUMENT_DEFAULT,
  104|     version: str = VERSION_DEFAULT,
  105|     source: str = "dual_write_smoke",
  106|     verify: bool = True,
  107| ) -> dict[str, Any]:
  108|     """Drive BacktestRunner over a limited CandleLoader stream; write events + meta.
  109| 
  110|     Sets BACKTEST_ENGINE_GATE=0 for this call only (restored in finally).
  111|     Pins PROD_VERSION in-process only — never writes ACTIVE_VERSION.
  112|     """
  113|     out_dir = Path(out_dir)
  114|     out_dir.mkdir(parents=True, exist_ok=True)
  115|     scratch = out_dir / "_runner_scratch"
  116|     if scratch.exists():
  117|         shutil.rmtree(scratch)
  118|     scratch.mkdir(parents=True, exist_ok=True)
  119| 
  120|     gate_prev = os.environ.get("BACKTEST_ENGINE_GATE")
  121|     os.environ["BACKTEST_ENGINE_GATE"] = "0"
  122| 
  123|     import config_layer.production_config as _pc
  124|     import runtime.backtest_v2 as _bt
  125|     from config_layer.production_config import load_prod_config_from_registry
  126|     from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
  127| 
  128|     _pc_prev, _bt_prev = _pc.PROD_VERSION, _bt.PROD_VERSION
  129|     _pc.PROD_VERSION = version
  130|     _bt.PROD_VERSION = version
  131|     n = 0
  132|     total_available = 0
  133|     try:
  134|         crt_cfg = load_prod_config_from_registry(version, instrument)
  135|         pip = _bt.MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.01)
  136|         cfg = BacktestConfig.from_prod_config(
  137|             instrument=instrument,
  138|             pip_size=pip,
  139|             crt_config=crt_cfg,
  140|             scorer_mode="calibrated",
  141|             allow_router_crt_config=False,
  142|             strategy_id="",
  143|         )
  144|         cfg.instrument = instrument
  145|         cfg.pip_size = pip
  146| 
  147|         loader = CandleLoader(csv, instrument)
  148|         total_available = loader.count()
  149|         n = min(int(limit), total_available)
  150|         logger.info(
  151|             "REM-CRT-02 feeder | ver=%s | limit=%d (csv=%d) | gate=%s | out=%s",
  152|             version,
  153|             n,
  154|             total_available,
  155|             os.environ.get("BACKTEST_ENGINE_GATE"),
  156|             out_dir,
  157|         )
  158| 
  159|         runner = BacktestRunner(
  160|             cfg,
  161|             # EPIC-84 A3b: the CRT engine needs each bar's canonical features, so the
  162|             # FeaturePipeline always runs on the CSV (skip_features was removed).
  163|             csv_path=csv,
  164|             overrides={
  165|                 "_research_feeder": REMEDIATION,
  166|                 "_authority": "RESEARCH_ONLY",
  167|             },
  168|         )
  169|         runner.run(limited_stream(loader, n), n, str(scratch))
  170|     finally:
  171|         _pc.PROD_VERSION = _pc_prev
  172|         _bt.PROD_VERSION = _bt_prev
  173|         if gate_prev is None:
  174|             os.environ.pop("BACKTEST_ENGINE_GATE", None)
  175|         else:
  176|             os.environ["BACKTEST_ENGINE_GATE"] = gate_prev
  177| 
  178|     events_path = promote_events(scratch, out_dir, instrument)
  179|     n_lines = sum(1 for _ in open(events_path, encoding="utf-8") if _.strip())
  180|     if n_lines <= 0:
  181|         raise RuntimeError(f"events file empty: {events_path}")
  182| 
  183|     meta = {
  184|         "constructor_id": "engine",
  185|         "remediation": REMEDIATION,
  186|         "authority": "RESEARCH_ONLY",
  187|         "source": source,
  188|         "parent_schema": "live_chart_bind_v1",
  189|         "alert_schema": "live_alert_v1",
  190|         "version": version,
  191|         "instrument": instrument,
  192|         "csv": csv,
  193|         "limit": n,
  194|         "candles_available": total_available,
  195|         "features": "FeaturePipeline (EPIC-84 A3b: always built)",
  196|         "backtest_engine_gate": "0",
  197|         "events_path": str(events_path).replace("\\", "/"),
  198|         "n_events": n_lines,
  199|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  200|         "notes": (
  201|             "BacktestRunner + CandleLoader islice; BACKTEST_ENGINE_GATE=0 during feeder only; "
  202|             "no Ultron live submit; ACTIVE_VERSION file not modified; "
  203|             "no CRT→broker shortcut."
  204|         ),
  205|     }
  206|     meta_path = out_dir / "FEEDER_META.json"
  207|     meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
  208| 
  209|     result: dict[str, Any] = {
  210|         "ok": True,
  211|         "out_dir": str(out_dir).replace("\\", "/"),
  212|         "events_path": str(events_path).replace("\\", "/"),
  213|         "meta_path": str(meta_path).replace("\\", "/"),
  214|         "n_events": n_lines,
  215|         "limit": n,
  216|         "instrument": instrument,
  217|         "version": version,
  218|         "meta": meta,
  219|     }
  220| 
  221|     if verify:
  222|         verify_payload = verify_chart_parseable(events_path)
  223|         verify_payload.update(
  224|             {
  225|                 "events_path": str(events_path).replace("\\", "/"),
  226|                 "events_nonempty": n_lines > 0,
  227|                 "remediation": REMEDIATION,
  228|                 "verified_utc": datetime.now(timezone.utc).isoformat(),
  229|             }
  230|         )
  231|         verify_path = out_dir / "FEEDER_VERIFY.json"
  232|         verify_path.write_text(json.dumps(verify_payload, indent=2), encoding="utf-8")
  233|         result["verify_path"] = str(verify_path).replace("\\", "/")
  234|         result["verify"] = verify_payload
  235| 
  236|     return result

### scripts.research.crt_occupancy_lib:promote_events  (scripts/research/crt_occupancy_lib.py:35-41)
   35| def promote_events(scratch: Path, out_dir: Path, instrument: str) -> Path:
   36|     hits = sorted(scratch.rglob(f"{instrument}_events.jsonl"), key=lambda p: p.stat().st_mtime)
   37|     if not hits:
   38|         raise FileNotFoundError(f"no {instrument}_events.jsonl under {scratch}")
   39|     dest = out_dir / f"{instrument}_events.jsonl"
   40|     shutil.copy2(hits[-1], dest)
   41|     return dest

### scripts.research.crt_occupancy_lib:verify_chart_parseable  (scripts/research/crt_occupancy_lib.py:44-95)
   44| def verify_chart_parseable(events_path: Path, sample_n: int = 64) -> dict[str, Any]:
   45|     """Import crt_overlay parsers; optionally track_from_events on event timestamps."""
   46|     from charts import crt_overlay as co
   47| 
   48|     parsed = co._parse_state_events(events_path)
   49|     state_names = sorted({st for _ci, st, _ts in parsed})
   50|     event_counts: Counter = Counter()
   51|     with open(events_path, encoding="utf-8") as f:
   52|         for line in f:
   53|             line = line.strip()
   54|             if not line:
   55|                 continue
   56|             try:
   57|                 rec = json.loads(line)
   58|             except json.JSONDecodeError:
   59|                 continue
   60|             event_counts[str(rec.get("event", "?"))] += 1
   61| 
   62|     track_ok = False
   63|     track_err = None
   64|     track_source = None
   65|     if parsed:
   66|         # base_ts must cover EVERY state-event timestamp.
   67|         _ = sample_n  # noqa: F841 — kept for signature stability
   68|         seen = []
   69|         seen_set = set()
   70|         for _ci, _st, ts in parsed:
   71|             if ts not in seen_set:
   72|                 seen_set.add(ts)
   73|                 seen.append(ts)
   74|         base_ts = sorted(seen)
   75|         try:
   76|             track = co.track_from_events(events_path, base_ts, VERSION_DEFAULT)
   77|             track_ok = not str(getattr(track, "source", "")).startswith("UNAVAILABLE")
   78|             track_source = getattr(track, "source", None)
   79|             if not track_ok:
   80|                 track_err = track_source
   81|         except Exception as exc:  # noqa: BLE001
   82|             track_err = f"{type(exc).__name__}: {exc}"
   83| 
   84|     return {
   85|         "n_events_total": sum(event_counts.values()),
   86|         "n_stateish": event_counts.get("STATE_TRANSITION", 0)
   87|         + event_counts.get("RESET", 0),
   88|         "event_counts": dict(event_counts),
   89|         "n_parsed_state_events": len(parsed),
   90|         "sample_state_names": state_names[:20],
   91|         "chart_overlay_parseable": len(parsed) > 0,
   92|         "track_from_events_ok": track_ok,
   93|         "track_from_events_source": track_source,
   94|         "track_from_events_error": track_err,
   95|     }

### scripts.research.crt_occupancy_lib:write_sidecar_meta  (scripts/research/crt_occupancy_lib.py:239-283)
  239| def write_sidecar_meta(
  240|     *,
  241|     paper_run_dir: Path | str,
  242|     crt_occupancy_dir: Path | str,
  243|     events_path: Path | str,
  244|     feeder_result: dict[str, Any] | None = None,
  245|     arm: str | None = None,
  246|     corpus: str | None = None,
  247|     limit: int | None = None,
  248| ) -> Path:
  249|     """Link paper rail report-dir to CRT occupancy dual-write artifacts."""
  250|     paper_run_dir = Path(paper_run_dir)
  251|     crt_occupancy_dir = Path(crt_occupancy_dir)
  252|     events_path = Path(events_path)
  253|     n_events = None
  254|     if feeder_result is not None:
  255|         n_events = feeder_result.get("n_events")
  256|     if n_events is None and events_path.is_file():
  257|         n_events = sum(1 for _ in open(events_path, encoding="utf-8") if _.strip())
  258| 
  259|     payload = {
  260|         "remediation": REMEDIATION,
  261|         "authority": "RESEARCH_ONLY",
  262|         "role": "crt_occupancy_sidecar",
  263|         "parent_schema": "live_chart_bind_v1",
  264|         "alert_schema": "live_alert_v1",
  265|         "paper_run_dir": str(paper_run_dir).replace("\\", "/"),
  266|         "crt_occupancy_dir": str(crt_occupancy_dir).replace("\\", "/"),
  267|         "events_path": str(events_path).replace("\\", "/"),
  268|         "n_events": n_events,
  269|         "arm": arm,
  270|         "corpus": corpus,
  271|         "limit": limit,
  272|         "design": (
  273|             "ADDITIVE dual-write beside paper live rail; "
  274|             "orders still via EngineRunner/HookedLiveEngine; "
  275|             "CRT feeder never submits to broker."
  276|         ),
  277|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  278|     }
  279|     if feeder_result and isinstance(feeder_result.get("meta"), dict):
  280|         payload["feeder_meta"] = feeder_result["meta"]
  281|     dest = paper_run_dir / "SIDECAR_META.json"
  282|     dest.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  283|     return dest
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- charts.crt_overlay:_parse_state_events  src/charts/crt_overlay.py:89  `def _parse_state_events(events_path: Path) -> list[tuple[int, str, datetime]]:`  - Extract (candle_index, state_to, timestamp) for every state-moving event.
- charts.crt_overlay:track_from_events  src/charts/crt_overlay.py:262  `def track_from_events(`  - Build a CRTTrack from an ALREADY-PRODUCED `<INSTR>_events.jsonl`.
TRIVIAL (omitted, <= 4 lines): limited_stream

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2]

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


============================== PACKET D-0410 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0410 (tier D) - root scripts.research.crt_parity_report:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_ledger -> load_ledger_b -> select_best_safe -> load_iter -> build_context -> classify_all_cells -> write_report
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_parity_report:main  (scripts/research/crt_parity_report.py:321-367)
  321| def main() -> int:
  322|     parser = argparse.ArgumentParser(description="CRT Semantic Parity report generator (F-069)")
  323|     parser.add_argument("--sweep-dir", default=str(_ROOT / "results" / "analysis" / "crt_parity_sweep"))
  324|     parser.add_argument("--out", default=str(_ROOT / "reports" / "crt_semantic_parity_report.md"))
  325|     parser.add_argument("--json-out", default=str(
  326|         _ROOT / "results" / "analysis" / "crt_semantic_parity.classified.json"
  327|     ))
  328|     args = parser.parse_args()
  329| 
  330|     sweep_dir = Path(args.sweep_dir)
  331|     ledger_rows = load_ledger(sweep_dir)
  332|     stage_b_rows = load_ledger_b(sweep_dir)
  333|     best, baseline = select_best_safe(ledger_rows, sweep_dir)
  334|     ctx = build_context(best)
  335|     classifications = classify_all_cells(best, ctx)
  336|     agg = cpc.aggregate_categories([c for c, _n in classifications])
  337| 
  338|     write_report(
  339|         Path(args.out), ledger_rows=ledger_rows, baseline=baseline, best=best,
  340|         classifications=classifications, agg=agg, stage_b_rows=stage_b_rows,
  341|     )
  342| 
  343|     json_out = {
  344|         "cert_version": CERT_VERSION,
  345|         "authority": "research_only",
  346|         "baseline": {"agreement_rate": baseline["agreement_rate"], "per_state": baseline["per_state"]},
  347|         "best": {"iter": best["iter"], "config_delta": best["config_delta"],
  348|                  "agreement_rate": best["agreement_rate"], "per_state": best["per_state"]},
  349|         "classifications": [
  350|             {"engine_state": c.payload.get("engine_state"), "resolver_state": c.payload.get("resolver_state"),
  351|              "mismatch_n": n, "category": c.category, "code": c.code, "summary": c.summary,
  352|              "rationale": c.rationale, "evidence_ref": c.evidence_ref}
  353|             for c, n in classifications
  354|         ],
  355|         "aggregate": agg,
  356|         "stage_b": {
  357|             "authority": "one_way_sensitivity_diagnostic_ONLY_no_promotion",
  358|             "rows": stage_b_rows,
  359|         } if stage_b_rows else None,
  360|     }
  361|     Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
  362|     Path(args.json_out).write_text(json.dumps(json_out, indent=2), encoding="utf-8")
  363|     print(f"Classified JSON written to {args.json_out}")
  364| 
  365|     print(f"\nDetermination: {agg['determination']}")
  366|     print(f"By category: {agg['by_category']}")
  367|     return 0

### scripts.research.crt_parity_report:load_ledger  (scripts/research/crt_parity_report.py:85-92)
   85| def load_ledger(sweep_dir: Path) -> list[dict]:
   86|     ledger_path = sweep_dir / "ledger.jsonl"
   87|     rows = []
   88|     for line in ledger_path.read_text(encoding="utf-8").splitlines():
   89|         line = line.strip()
   90|         if line:
   91|             rows.append(json.loads(line))
   92|     return rows

### scripts.research.crt_parity_report:load_ledger_b  (scripts/research/crt_parity_report.py:95-107)
   95| def load_ledger_b(sweep_dir: Path) -> list[dict]:
   96|     """Stage B's own ledger — separate file (see write_iteration_b), returns
   97|     [] if Stage B was never run rather than raising.
   98|     """
   99|     ledger_path = sweep_dir / "ledger_b.jsonl"
  100|     if not ledger_path.exists():
  101|         return []
  102|     rows = []
  103|     for line in ledger_path.read_text(encoding="utf-8").splitlines():
  104|         line = line.strip()
  105|         if line:
  106|             rows.append(json.loads(line))
  107|     return rows

### scripts.research.crt_parity_report:select_best_safe  (scripts/research/crt_parity_report.py:114-127)
  114| def select_best_safe(ledger_rows: list[dict], sweep_dir: Path) -> tuple[dict, dict]:
  115|     """Best candidate that PASSES anti-Simpson, by agreement_rate. Falls back
  116|     to the baseline (iter 1) if somehow nothing else qualifies.
  117|     """
  118|     safe_rows = []
  119|     for row in ledger_rows:
  120|         full = load_iter(sweep_dir, row["iter"])
  121|         if full.get("anti_simpson_ok", True):  # baseline row predates the flag; treat missing as True
  122|             safe_rows.append(full)
  123|     if not safe_rows:
  124|         safe_rows = [load_iter(sweep_dir, ledger_rows[0]["iter"])]
  125|     best = max(safe_rows, key=lambda r: r["agreement_rate"])
  126|     baseline = load_iter(sweep_dir, 1)
  127|     return best, baseline

### scripts.research.crt_parity_report:build_context  (scripts/research/crt_parity_report.py:130-140)
  130| def build_context(best: dict) -> cpc.MismatchContext:
  131|     state_marginals = {
  132|         s: (d["engine_n"], d["resolver_n"], d["tp"]) for s, d in best["per_state"].items()
  133|     }
  134|     return cpc.MismatchContext(
  135|         resolver_thresholds={},  # cell-level threshold deltas are not auto-derivable from
  136|         engine_thresholds={},    # the sweep artifact alone; A-THRESHOLD-DELTA is asserted
  137|         state_marginals=state_marginals,          # via known deltas below instead.
  138|         engine_only_threshold_names=ENGINE_ONLY_THRESHOLD_NAMES,
  139|         known_geometry_divergent_pairs=KNOWN_GEOMETRY_DIVERGENT_PAIRS,
  140|     )

### scripts.research.crt_parity_report:classify_all_cells  (scripts/research/crt_parity_report.py:143-156)
  143| def classify_all_cells(best: dict, ctx: cpc.MismatchContext) -> list[tuple[cpc.Classification, int]]:
  144|     """Returns (classification, mismatch_n) pairs, sorted by mismatch_n desc
  145|     so the report leads with the cells that actually matter.
  146|     """
  147|     results = []
  148|     for pair_key, n in best["matrix"].items():
  149|         eng_state, res_state = pair_key.split("|")
  150|         if eng_state == res_state or n == 0:
  151|             continue
  152|         episode = {"engine_transition_reason": ""}
  153|         c = cpc.classify_mismatch(eng_state, res_state, episode, ctx)
  154|         results.append((c, n))
  155|     results.sort(key=lambda t: -t[1])
  156|     return results

### scripts.research.crt_parity_report:write_report  (scripts/research/crt_parity_report.py:159-318)
  159| def write_report(
  160|     out_path: Path, *, ledger_rows: list[dict], baseline: dict, best: dict,
  161|     classifications: list[cpc.Classification], agg: dict,
  162|     stage_b_rows: list[dict] | None = None,
  163| ) -> None:
  164|     lines: list[str] = []
  165|     a = lines.append
  166| 
  167|     a("# CRT Semantic Parity Report")
  168|     a("")
  169|     a("> Research only (§6.5 Authority Ladder). Pre-registration: "
  170|       "[`docs/research/preregistration-crt-semantic-parity.md`]"
  171|       "(../research/preregistration-crt-semantic-parity.md).")
  172|     a(f"> cert_version={CERT_VERSION}")
  173|     a("")
  174|     a("## 1. Baseline agreement")
  175|     a("")
  176|     a(f"Config-only (`injection=none`, `engine_mode=exit`), XAUUSD M15, "
  177|       f"{baseline['total']:,} aligned bars: **{baseline['agreement_rate']:.4%}** "
  178|       f"({baseline['agreement']:,}/{baseline['total']:,}).")
  179|     a("")
  180|     a("| State | Engine n | Resolver n | TP | Recall | Powered |")
  181|     a("|---|---:|---:|---:|---:|---|")
  182|     for s, d in baseline["per_state"].items():
  183|         recall = f"{d['recall']:.2%}" if d["recall"] is not None else "n/a"
  184|         a(f"| {s} | {d['engine_n']:,} | {d['resolver_n']:,} | {d['tp']:,} | {recall} | "
  185|           f"{'yes' if d['powered'] else 'no'} |")
  186|     a("")
  187| 
  188|     a("## 2. Parameter tuning history (Stage A)")
  189|     a("")
  190|     a(f"{len(ledger_rows)} candidates evaluated across 6 parameter groups "
  191|       "(A1 structural switch, A2 funnel timing, A3 EXPANSION TTL, A4 HTF/lifecycle, "
  192|       "A5 RETEST, A6 SHADOW). Full ledger: `results/analysis/crt_parity_sweep/ledger.jsonl`.")
  193|     a("")
  194|     a("| Iter | Config delta | Agreement | Δ vs baseline | Anti-Simpson |")
  195|     a("|---:|---|---:|---:|---|")
  196|     for row in ledger_rows:
  197|         delta_str = json.dumps(row["config_delta"]) if row["config_delta"] else "(baseline)"
  198|         ok = row.get("anti_simpson_ok")
  199|         ok_str = "OK" if ok else ("VIOLATED" if ok is False else "?")
  200|         a(f"| {row['iter']} | `{delta_str}` | {row['agreement_rate']:.4%} | "
  201|           f"{row['delta_vs_baseline_pp']:+.2f}pp | {ok_str} |")
  202|     a("")
  203| 
  204|     a("## 3. Best-performing configuration (anti-Simpson-safe)")
  205|     a("")
  206|     a(f"**Iteration {best['iter']}** — delta: `{json.dumps(best['config_delta'])}`")
  207|     a("")
  208|     a(f"Agreement: **{best['agreement_rate']:.4%}** "
  209|       f"({best['delta_vs_baseline_pp']:+.2f}pp vs baseline).")
  210|     a("")
  211|     a("Several HIGHER-agreement candidates were found and REJECTED by the anti-Simpson "
  212|       "guard (S3) because they achieved that gain by zeroing out EXPANSION recall entirely "
  213|       "(10.77% -> 0.00%) — a Simpson's-paradox trade that would have looked like progress "
  214|       "on the headline number while destroying the one signal the program set out to "
  215|       "recover. See rejected iterations in the ledger (`anti_simpson_ok: false`).")
  216|     a("")
  217|     a("### State-by-state agreement (best candidate)")
  218|     a("")
  219|     a("| State | Engine n | Resolver n | TP | Recall | Precision | Powered |")
  220|     a("|---|---:|---:|---:|---:|---:|---|")
  221|     for s, d in best["per_state"].items():
  222|         recall = f"{d['recall']:.2%}" if d["recall"] is not None else "n/a"
  223|         prec = f"{d['precision']:.2%}" if d.get("precision") is not None else "n/a"
  224|         a(f"| {s} | {d['engine_n']:,} | {d['resolver_n']:,} | {d['tp']:,} | {recall} | "
  225|           f"{prec} | {'yes' if d['powered'] else 'no'} |")
  226|     a("")
  227| 
  228|     a("## 4. Remaining mismatches — every cell classified")
  229|     a("")
  230|     total_mismatch_n = sum(n for _, n in classifications)
  231|     a(f"{len(classifications)} distinct off-diagonal cells, {total_mismatch_n:,} mismatched bars "
  232|       "total. Sorted by magnitude — the top 6 rows account for the overwhelming majority.")
  233|     a("")
  234|     a("| Engine | Resolver | n | % of mismatches | Category | Code | Rationale |")
  235|     a("|---|---|---:|---:|---|---|---|")
  236|     for c, n in classifications:
  237|         eng = c.payload.get("engine_state", "?")
  238|         res = c.payload.get("resolver_state", "?")
  239|         pct = f"{100.0 * n / total_mismatch_n:.1f}%" if total_mismatch_n else "n/a"
  240|         a(f"| {eng} | {res} | {n:,} | {pct} | {c.category} | `{c.code}` | {c.rationale} |")
  241|     a("")
  242|     a(f"**RETEST cascade note:** {RETEST_CASCADE_NOTE}")
  243|     a("")
  244| 
  245|     a("## 5. Determination")
  246|     a("")
  247|     a("Two views, reported separately rather than blended, because 22 cells span 3 orders of "
  248|       "magnitude (1 to 3,374 mismatched bars) — an unweighted cell-count vote would let 8 "
  249|       "one-or-two-bar cells outvote the defect that actually explains the corpus.")
  250|     a("")
  251|     a(f"- **By cell count** (every distinct mismatch pattern weighted equally): "
  252|       f"**{agg['determination']}** — {agg['by_category']}. Honest but not the operative "
  253|       "answer: 14 of 22 cells are genuinely uninvestigated D-UNKNOWN, and E-001E (parent "
  254|       "verdict never exceeds its weakest child) forces Inconclusive whenever even one is "
  255|       "present, regardless of size.")
  256|     vol_by_cat: dict[str, int] = {}
  257|     for c, n in classifications:
  258|         vol_by_cat[c.category] = vol_by_cat.get(c.category, 0) + n
  259|     vol_total = sum(vol_by_cat.values())
  260|     vol_pct = {k: round(100.0 * v / vol_total, 1) for k, v in vol_by_cat.items()} if vol_total else {}
  261|     a(f"- **By mismatch volume** (bars weighted): {vol_by_cat} = {vol_pct}% of {vol_total:,} "
  262|       "mismatched bars. **C-GEOMETRY dominates at >95%** — the 6 EXPANSION-involving cells "
  263|       "(entry-mechanism divergence, see §4) explain nearly the entire residual; the 14 "
  264|       "D-UNKNOWN cells are noise (≤50 bars each, ~5% combined) not pursued further given "
  265|       "that concentration.")
  266|     a("")
  267|     a("Per the pre-registration's stop condition S4: the best safe Stage-A candidate lands "
  268|       f"within {abs(best['delta_vs_baseline_pp']):.2f}pp of baseline (well under the frozen "
  269|       "+0.5pp threshold). Weighted by the evidence that actually explains the corpus (not by "
  270|       "cell count), the residual is dominated by Category C (divergent EXPANSION-entry "
  271|       "construction) plus Category B (3 structurally unreachable states: EXECUTION/"
  272|       "RESOLUTION/EXPIRED). **The residual is declared structurally config-unreachable** — "
  273|       "no threshold value in `market_crt_states.yaml` bridges a different construction; "
  274|       "closing it requires either a resolver code change (out of this program's freeze) or "
  275|       "accepting the gap.")
  276|     a("")
  277| 
  278|     if stage_b_rows:
  279|         a("## 6. Stage B — engine sensitivity (one-way diagnostic, NOT a parity result)")
  280|         a("")
  281|         a("Resolver held fixed at the Stage-A winning config "
  282|           f"(`{best['config_delta']}`); `CRTConfig` varied instead, per candidate re-running "
  283|           "the full `BacktestRunner`. **This does not test config-only reproducibility** — "
  284|           "moving the reference engine to raise agreement would manufacture parity, not "
  285|           "measure it. Reported separately; grants no authority to modify `CRTConfig` or "
  286|           "production config, and no candidate here is eligible for promotion.")
  287|         a("")
  288|         b_baseline_rate = stage_b_rows[0]["agreement_rate"]
  289|         a(f"Stage B baseline (resolver fixed, engine unmodified): **{b_baseline_rate:.4%}** "
  290|           "— higher than the Stage-A baseline because it starts from the Stage-A *winning* "
  291|           "resolver config, not the untouched one.")
  292|         a("")
  293|         a("| Label | Agreement | Δ vs Stage-B baseline | Anti-Simpson |")
  294|         a("|---|---:|---:|---|")
  295|         for row in stage_b_rows:
  296|             ok = "OK" if row.get("anti_simpson_ok") else "VIOLATED"
  297|             a(f"| {row['label']} | {row['agreement_rate']:.4%} | "
  298|               f"{row['delta_vs_baseline_pp']:+.3f}pp | {ok} |")
  299|         a("")
  300|         sensitive = [r for r in stage_b_rows[1:] if abs(r["delta_vs_baseline_pp"]) > 0.5]
  301|         if sensitive:
  302|             names = ", ".join(f"`{r['label']}`" for r in sensitive)
  303|             a(f"**Sensitive to:** {names} — each has NO resolver-side counterpart "
  304|               "(grep-confirmed absent from `market_crt_states.yaml` `thresholds:`), so this "
  305|               "is evidence for Category B/C (an engine-only mechanism), not a config-only "
  306|               "lever. Most notably, `max_displacement_strength=3.0` alone recovers "
  307|               f"{max((r['delta_vs_baseline_pp'] for r in sensitive), default=0):+.2f}pp — "
  308|               "the single largest sensitivity found in either stage — meaning at least part "
  309|               "of the EXPANSION divergence traces to the engine's displacement-strength cap, "
  310|               "which the resolver has no equivalent gate for at all.")
  311|         else:
  312|             a("No parameter moved agreement by more than 0.5pp — the residual is insensitive "
  313|               "to these engine-side thresholds too.")
  314|         a("")
  315| 
  316|     out_path.parent.mkdir(parents=True, exist_ok=True)
  317|     out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
  318|     print(f"Report written to {out_path}")
TRIVIAL (omitted, <= 4 lines): load_iter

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


============================== PACKET D-0412 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0412 (tier D) - root scripts.research.crt_parity_sweep:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): anti_simpson_ok -> write_iteration [i] -> write_latest [i] -> run_stage_b [i] -> run_engine_candidate -> write_iteration_b
- Called from: scripts.research.crt_parity_sweep:main, scripts.research.crt_parity_sweep:run_stage_a

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_parity_sweep:anti_simpson_ok  (scripts/research/crt_parity_sweep.py:191-210)
  191| def anti_simpson_ok(
  192|     baseline_per_state: dict[str, dict[str, Any]],
  193|     candidate_per_state: dict[str, dict[str, Any]],
  194| ) -> tuple[bool, list[str]]:
  195|     """S3: reject a candidate that raises overall agreement while dropping
  196|     any POWERED per-state recall by more than ANTI_SIMPSON_TOLERANCE_PP.
  197|     """
  198|     violations = []
  199|     for s, base in baseline_per_state.items():
  200|         if not base.get("powered") or base.get("recall") is None:
  201|             continue
  202|         cand = candidate_per_state.get(s)
  203|         cand_recall = cand.get("recall") if cand else 0.0
  204|         if cand_recall is None:
  205|             cand_recall = 0.0
  206|         drop_pp = (base["recall"] - cand_recall) * 100.0
  207|         if drop_pp > ANTI_SIMPSON_TOLERANCE_PP:
  208|             violations.append(f"{s}: recall {base['recall']:.2%} -> {cand_recall:.2%} "
  209|                                f"(-{drop_pp:.1f}pp)")
  210|     return (len(violations) == 0), violations

### scripts.research.crt_parity_sweep:write_iteration  (scripts/research/crt_parity_sweep.py:270-287)
  270| def write_iteration(sweep_root: Path, record: dict[str, Any]) -> Path:
  271|     iters_dir = (sweep_root / "iters").resolve()
  272|     iters_dir.mkdir(parents=True, exist_ok=True)
  273|     path = (iters_dir / f"iter_{record['iter']:04d}.json").resolve()
  274|     assert path.is_relative_to(sweep_root.resolve())
  275|     path.write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
  276|     ledger_path = (sweep_root / "ledger.jsonl").resolve()
  277|     assert ledger_path.is_relative_to(sweep_root.resolve())
  278|     with ledger_path.open("a", encoding="utf-8") as fh:
  279|         fh.write(json.dumps({
  280|             "iter": record["iter"], "stage": record["stage"], "cand_sha": record["cand_sha"],
  281|             "config_delta": record["config_delta"], "engine_overrides": record["engine_overrides"],
  282|             "agreement_rate": record["agreement_rate"],
  283|             "delta_vs_baseline_pp": record["delta_vs_baseline_pp"],
  284|             "mismatch_n": record["mismatch_n"], "elapsed_s": record["elapsed_s"],
  285|             "anti_simpson_ok": record.get("anti_simpson_ok"),
  286|         }, default=str) + "\n")
  287|     return path

### scripts.research.crt_parity_sweep:write_latest  (scripts/research/crt_parity_sweep.py:320-334)
  320| def write_latest(sweep_root: Path, best_record: dict[str, Any], all_deltas_so_far: dict) -> None:
  321|     out = {
  322|         "_doc": "Best-so-far CRT Semantic Parity Stage-A candidate. Research only (F-069).",
  323|         "cert_version": CERT_VERSION,
  324|         "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  325|         "best_iter": best_record["iter"],
  326|         "best_cand_sha": best_record["cand_sha"],
  327|         "config_delta": best_record["config_delta"],
  328|         "agreement_rate": best_record["agreement_rate"],
  329|         "delta_vs_baseline_pp": best_record["delta_vs_baseline_pp"],
  330|         "per_state": best_record["per_state"],
  331|     }
  332|     path = (sweep_root / "crt_semantic_parity.LATEST.json").resolve()
  333|     assert path.is_relative_to(sweep_root.resolve())
  334|     path.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")

### scripts.research.crt_parity_sweep:run_stage_b  (scripts/research/crt_parity_sweep.py:493-579)
  493| def run_stage_b(
  494|     *,
  495|     sweep_root: Path,
  496|     ohlcv_path: Path,
  497|     resolver_config_path: Optional[Path],
  498|     instrument: str,
  499|     max_candidates: int,
  500| ) -> dict[str, Any]:
  501|     from config_layer.config_builder import ConfigBuilder
  502| 
  503|     engine_runs_dir = (sweep_root / "engine_runs").resolve()
  504|     engine_runs_dir.mkdir(parents=True, exist_ok=True)
  505|     base_crt_cfg = ConfigBuilder.from_production(instrument)
  506| 
  507|     iter_num = 0
  508|     n_candidates = 0
  509|     baseline: dict[str, Any] = {"agreement": 0, "total": 0, "per_state": {}}
  510| 
  511|     def _eval_b(overrides: dict[str, Any], label: str) -> dict[str, Any]:
  512|         nonlocal iter_num, n_candidates
  513|         t0 = time.time()
  514|         events_path = run_engine_candidate(
  515|             base_crt_cfg, overrides, instrument=instrument, csv_path=ohlcv_path,
  516|             engine_runs_dir=engine_runs_dir, label=label,
  517|         )
  518|         engine_ctx_b = cm.prepare_engine_context(ohlcv_path, events_path)
  519|         report, res_meta = cm.run_once(
  520|             engine_ctx_b, config_path=resolver_config_path, engine_mode="exit",
  521|             injection="none", max_episodes=100_000,
  522|         )
  523|         elapsed = time.time() - t0
  524|         iter_num += 1
  525|         n_candidates += 1
  526|         per_state = per_state_summary(report)
  527|         ok, violations = anti_simpson_ok(baseline["per_state"], per_state) if baseline["total"] else (True, [])
  528|         record = {
  529|             "cert_version": CERT_VERSION,
  530|             "iter": iter_num,
  531|             "stage": "B",
  532|             "label": label,
  533|             "engine_overrides": overrides,
  534|             "config_delta": {},
  535|             "resolver_config": str(resolver_config_path) if resolver_config_path else "(default)",
  536|             "agreement": report.agreement,
  537|             "total": report.total,
  538|             "agreement_rate": report.agreement / report.total if report.total else 0.0,
  539|             "delta_vs_baseline_pp": (
  540|                 (report.agreement / report.total - baseline["agreement"] / baseline["total"]) * 100.0
  541|                 if report.total and baseline["total"] else 0.0
  542|             ),
  543|             "per_state": per_state,
  544|             "mismatch_n": report.total - report.agreement,
  545|             "episode_n": len(report.divergence_episodes),
  546|             "elapsed_s": round(elapsed, 2),
  547|             "anti_simpson_ok": ok,
  548|             "anti_simpson_violations": violations,
  549|             "authority": "one_way_sensitivity_diagnostic_ONLY_no_promotion",
  550|         }
  551|         write_iteration_b(sweep_root, record)
  552|         print(
  553|             f"  iter={iter_num:04d} stage=B label={label} "
  554|             f"agreement={record['agreement_rate']:.4%} "
  555|             f"({record['delta_vs_baseline_pp']:+.2f}pp) elapsed={record['elapsed_s']}s"
  556|         )
  557|         return record
  558| 
  559|     print("Stage B baseline (unmodified CRTConfig)...")
  560|     baseline_record = _eval_b({}, "B_baseline")
  561|     baseline = {
  562|         "agreement": baseline_record["agreement"], "total": baseline_record["total"],
  563|         "per_state": baseline_record["per_state"],
  564|     }
  565|     records = [baseline_record]
  566| 
  567|     for param_name, values in STAGE_B_PARAMS.items():
  568|         if n_candidates >= max_candidates:
  569|             print(f"S2 budget reached ({max_candidates}); stopping Stage B sweep.")
  570|             break
  571|         for value in values:
  572|             if n_candidates >= max_candidates:
  573|                 break
  574|             label = f"B_{param_name}_{value}".replace(".", "p")
  575|             records.append(_eval_b({param_name: value}, label))
  576| 
  577|     best = max(records, key=lambda r: r["agreement_rate"])
  578|     return {"baseline": baseline_record, "records": records, "best": best,
  579|             "n_candidates": n_candidates}

### scripts.research.crt_parity_sweep:run_engine_candidate  (scripts/research/crt_parity_sweep.py:453-490)
  453| def run_engine_candidate(
  454|     base_crt_cfg: Any,
  455|     overrides: dict[str, Any],
  456|     *,
  457|     instrument: str,
  458|     csv_path: Path,
  459|     engine_runs_dir: Path,
  460|     label: str,
  461| ) -> Path:
  462|     """Run one BacktestRunner candidate; return its events.jsonl path.
  463| 
  464|     ``engine_runs_dir / label`` is a unique parent per candidate so the
  465|     auto-timestamped ``run_<ts>_{instrument}`` subdirectory ReportWriter
  466|     creates can be found unambiguously via glob, with no risk of colliding
  467|     with another candidate's output.
  468|     """
  469|     import dataclasses
  470| 
  471|     from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
  472| 
  473|     crt_cfg = dataclasses.replace(base_crt_cfg, **overrides)
  474|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  475|     cfg.instrument = instrument
  476|     loader = CandleLoader(str(csv_path), instrument)
  477|     runner = BacktestRunner(
  478|         cfg, csv_path=str(csv_path), overrides={"diagnostic": label, "instrument": instrument}
  479|     )
  480|     cand_output_dir = (engine_runs_dir / label).resolve()
  481|     assert cand_output_dir.is_relative_to(engine_runs_dir.resolve())
  482|     cand_output_dir.mkdir(parents=True, exist_ok=True)
  483|     runner.run(loader.stream(), loader.count(), str(cand_output_dir))
  484|     matches = list(cand_output_dir.glob(f"run_*_{instrument}/{instrument}_events.jsonl"))
  485|     if len(matches) != 1:
  486|         raise RuntimeError(
  487|             f"Expected exactly 1 events.jsonl under {cand_output_dir}, found {len(matches)}: "
  488|             f"{matches}"
  489|         )
  490|     return matches[0]

### scripts.research.crt_parity_sweep:write_iteration_b  (scripts/research/crt_parity_sweep.py:290-317)
  290| def write_iteration_b(sweep_root: Path, record: dict[str, Any]) -> Path:
  291|     """Stage B's own namespace (iters_b/ + ledger_b.jsonl) — DELIBERATELY
  292|     separate from write_iteration()'s iters/ + ledger.jsonl. Stage A and
  293|     Stage B each restart their own iter counter at 1; sharing a namespace
  294|     would let Stage B silently overwrite Stage A's canonical artifacts
  295|     (iter_0001.json in particular is Stage A's baseline, cited directly in
  296|     F-069 and CLAUDE.md — this collision was caught and fixed during the
  297|     F-069 program itself after Stage B's first run clobbered it).
  298|     """
  299|     iters_dir = (sweep_root / "iters_b").resolve()
  300|     iters_dir.mkdir(parents=True, exist_ok=True)
  301|     path = (iters_dir / f"iter_{record['iter']:04d}.json").resolve()
  302|     assert path.is_relative_to(sweep_root.resolve())
  303|     path.write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
  304|     ledger_path = (sweep_root / "ledger_b.jsonl").resolve()
  305|     assert ledger_path.is_relative_to(sweep_root.resolve())
  306|     with ledger_path.open("a", encoding="utf-8") as fh:
  307|         fh.write(json.dumps({
  308|             "iter": record["iter"], "stage": record["stage"], "label": record["label"],
  309|             "engine_overrides": record["engine_overrides"],
  310|             "resolver_config": record["resolver_config"],
  311|             "agreement_rate": record["agreement_rate"],
  312|             "delta_vs_baseline_pp": record["delta_vs_baseline_pp"],
  313|             "mismatch_n": record["mismatch_n"], "elapsed_s": record["elapsed_s"],
  314|             "anti_simpson_ok": record.get("anti_simpson_ok"),
  315|             "authority": record["authority"],
  316|         }, default=str) + "\n")
  317|     return path
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.crt_parity_sweep:per_state_summary  scripts/research/crt_parity_sweep.py:174  `def per_state_summary(report: "cm.ConfusionReport") -> dict[str, dict[str, Any]]:`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.from_production[2], ?.stream[2]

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


============================== PACKET D-0413 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0413 (tier D) - root scripts.research.crt_parity_sweep:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_stage_a -> materialize_candidate -> apply_delta -> _set_nested -> delta_sha12 -> evaluate_candidate -> per_state_summary
- Called from: scripts.research.crt_parity_sweep:run_stage_b

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_parity_sweep:main  (scripts/research/crt_parity_sweep.py:582-629)
  582| def main() -> int:
  583|     parser = argparse.ArgumentParser(description="CRT Semantic Parity sweep driver (F-069)")
  584|     parser.add_argument("--stage", choices=("A", "B"), default="A")
  585|     parser.add_argument("--ohlcv", default=str(DEFAULT_OHLCV))
  586|     parser.add_argument("--events", default=str(DEFAULT_EVENTS))
  587|     parser.add_argument("--base-config", default=str(DEFAULT_BASE_CONFIG))
  588|     parser.add_argument("--resolver-config", default=None,
  589|                          help="Stage B only: resolver config held fixed while engine varies "
  590|                               "(default: the base/live market_crt_states.yaml).")
  591|     parser.add_argument("--instrument", default="XAUUSD")
  592|     parser.add_argument("--max-candidates", type=int, default=S2_MAX_CANDIDATES_STAGE_A)
  593|     parser.add_argument("--out", default=str(SWEEP_ROOT))
  594|     args = parser.parse_args()
  595| 
  596|     sweep_root = Path(args.out).resolve()
  597|     sweep_root.mkdir(parents=True, exist_ok=True)
  598| 
  599|     ohlcv_path = Path(args.ohlcv)
  600|     events_path = Path(args.events)
  601|     base_config_path = Path(args.base_config)
  602| 
  603|     if args.stage == "A":
  604|         print(f"Preparing engine context ({ohlcv_path}, {events_path})...")
  605|         engine_ctx = cm.prepare_engine_context(ohlcv_path, events_path)
  606|         print(f"  n_bars={engine_ctx.n_bars} transitions={engine_ctx.timeline.n_transitions}")
  607|         max_candidates = min(args.max_candidates, S2_MAX_CANDIDATES_STAGE_A)
  608|         result = run_stage_a(
  609|             engine_ctx, sweep_root=sweep_root, base_config_path=base_config_path,
  610|             max_candidates=max_candidates,
  611|         )
  612|         print(f"\nStage A done: {result['n_candidates']} candidates.")
  613|         print(f"  baseline: {result['baseline']['agreement_rate']:.4%}")
  614|         print(f"  best:     {result['best']['agreement_rate']:.4%} "
  615|               f"({result['best']['delta_vs_baseline_pp']:+.2f}pp)")
  616|         print(f"  best_delta: {result['best_delta']}")
  617|     else:
  618|         resolver_cfg = Path(args.resolver_config) if args.resolver_config else None
  619|         max_candidates = min(args.max_candidates, S2_MAX_CANDIDATES_STAGE_B)
  620|         result = run_stage_b(
  621|             sweep_root=sweep_root, ohlcv_path=ohlcv_path, resolver_config_path=resolver_cfg,
  622|             instrument=args.instrument, max_candidates=max_candidates,
  623|         )
  624|         print(f"\nStage B done: {result['n_candidates']} candidates "
  625|               "(ONE-WAY DIAGNOSTIC — no promotion authority).")
  626|         print(f"  baseline: {result['baseline']['agreement_rate']:.4%}")
  627|         print(f"  best:     {result['best']['agreement_rate']:.4%} (label={result['best']['label']})")
  628| 
  629|     return 0

### scripts.research.crt_parity_sweep:run_stage_a  (scripts/research/crt_parity_sweep.py:339-431)
  339| def run_stage_a(
  340|     engine_ctx: "cm.PreparedEngineContext",
  341|     *,
  342|     sweep_root: Path,
  343|     base_config_path: Path,
  344|     max_candidates: int,
  345| ) -> dict[str, Any]:
  346|     import yaml
  347| 
  348|     base_cfg = yaml.safe_load(base_config_path.read_text(encoding="utf-8"))
  349|     enriched = cm.compute_enriched_frame(engine_ctx.ohlcv_path)
  350| 
  351|     iter_num = 0
  352|     n_candidates = 0
  353|     # Placeholder until the first _eval() call (the baseline itself) fills it in.
  354|     baseline: dict[str, Any] = {"agreement": 0, "total": 0, "per_state": {}}
  355| 
  356|     def _eval(delta: dict[str, Any], best_agreement: int) -> tuple[dict[str, Any], dict[str, Any]]:
  357|         nonlocal iter_num, n_candidates
  358|         cand_path = materialize_candidate(base_cfg, delta, sweep_root) if delta else None
  359|         iter_num += 1
  360|         n_candidates += 1
  361|         record = evaluate_candidate(
  362|             engine_ctx, iter_num=iter_num, stage="A", delta=delta, cand_path=cand_path,
  363|             enriched=enriched,
  364|             baseline_agreement=baseline["agreement"], baseline_total=baseline["total"],
  365|             best_agreement=best_agreement,
  366|         )
  367|         cpc_per_state = {
  368|             s: (d["engine_n"], d["resolver_n"], d["tp"]) for s, d in record["per_state"].items()
  369|         }
  370|         ok, violations = anti_simpson_ok(baseline["per_state"], record["per_state"])
  371|         record["anti_simpson_ok"] = ok
  372|         record["anti_simpson_violations"] = violations
  373|         write_iteration(sweep_root, record)  # written AFTER anti_simpson fields are set
  374|         print(
  375|             f"  iter={iter_num:04d} stage=A delta={delta or '(baseline)'} "
  376|             f"agreement={record['agreement_rate']:.4%} "
  377|             f"({record['delta_vs_baseline_pp']:+.2f}pp) "
  378|             f"anti_simpson={'OK' if ok else 'VIOLATED:' + '; '.join(violations)} "
  379|             f"elapsed={record['elapsed_s']}s"
  380|         )
  381|         return record, cpc_per_state
  382| 
  383|     print("Baseline (empty delta)...")
  384|     baseline_record, _ = _eval({}, best_agreement=0)
  385|     baseline = {
  386|         "agreement": baseline_record["agreement"], "total": baseline_record["total"],
  387|         "per_state": baseline_record["per_state"],
  388|     }
  389|     best_record = baseline_record
  390|     current_best_delta: dict[str, Any] = {}
  391| 
  392|     for group_name, params in STAGE_A_GROUPS:
  393|         if n_candidates >= max_candidates:
  394|             print(f"S2 budget reached ({max_candidates}); stopping before {group_name}.")
  395|             break
  396|         print(f"--- {group_name} ---")
  397|         pass_start_rate = best_record["agreement_rate"]
  398|         for param_name, values in params.items():
  399|             best_for_param = current_best_delta.get(param_name, None)
  400|             best_rate_for_param = best_record["agreement_rate"]
  401|             for value in values:
  402|                 if n_candidates >= max_candidates:
  403|                     break
  404|                 trial_delta = dict(current_best_delta)
  405|                 trial_delta[param_name] = value
  406|                 record, _ = _eval(trial_delta, best_agreement=best_record["agreement"])
  407|                 accept = record["anti_simpson_ok"] and record["agreement_rate"] > best_rate_for_param
  408|                 if accept:
  409|                     best_rate_for_param = record["agreement_rate"]
  410|                     best_for_param = value
  411|                     if record["agreement_rate"] > best_record["agreement_rate"]:
  412|                         best_record = record
  413|             if best_for_param is not None:
  414|                 current_best_delta[param_name] = best_for_param
  415|         pass_gain_pp = (best_record["agreement_rate"] - pass_start_rate) * 100.0
  416|         print(f"  {group_name} pass gain: {pass_gain_pp:+.2f}pp "
  417|               f"(best so far: {best_record['agreement_rate']:.4%})")
  418|         write_latest(sweep_root, best_record, current_best_delta)
  419|         if pass_gain_pp < CONVERGENCE_MIN_GAIN_PP and group_name != "A1":
  420|             print(f"S1 convergence ({pass_gain_pp:.3f}pp < {CONVERGENCE_MIN_GAIN_PP}pp) "
  421|                   f"after {group_name} — continuing to next group anyway "
  422|                   f"(S1 stops a GROUP's internal passes, not the whole sweep; "
  423|                   f"each group is tried once per this budget).")
  424| 
  425|     write_latest(sweep_root, best_record, current_best_delta)
  426|     return {
  427|         "baseline": baseline_record,
  428|         "best": best_record,
  429|         "best_delta": current_best_delta,
  430|         "n_candidates": n_candidates,
  431|     }

### scripts.research.crt_parity_sweep:materialize_candidate  (scripts/research/crt_parity_sweep.py:151-169)
  151| def materialize_candidate(base_cfg: dict, delta: dict[str, Any], sweep_root: Path) -> Path:
  152|     """Write a candidate YAML under sweep_root/candidates/. Content-addressed
  153|     on the delta; never touches any tracked path. Hard path-confinement
  154|     guard — the only thing standing between a driver bug and clobbering the
  155|     live resolver config.
  156|     """
  157|     import yaml
  158| 
  159|     cand_cfg = apply_delta(base_cfg, delta)
  160|     sha = delta_sha12(delta)
  161|     out_dir = (sweep_root / "candidates").resolve()
  162|     out_dir.mkdir(parents=True, exist_ok=True)
  163|     cand_path = (out_dir / f"cand_{sha}.yaml").resolve()
  164|     assert cand_path.is_relative_to(sweep_root.resolve()), (
  165|         f"REFUSING write outside sweep root: {cand_path}"
  166|     )
  167|     if not cand_path.exists():
  168|         cand_path.write_text(yaml.safe_dump(cand_cfg, sort_keys=False), encoding="utf-8")
  169|     return cand_path

### scripts.research.crt_parity_sweep:_set_nested  (scripts/research/crt_parity_sweep.py:131-136)
  131| def _set_nested(d: dict, dotted: str, value: Any) -> None:
  132|     keys = dotted.split(".")
  133|     node = d
  134|     for key in keys[:-1]:
  135|         node = node[key]
  136|     node[keys[-1]] = value

### scripts.research.crt_parity_sweep:evaluate_candidate  (scripts/research/crt_parity_sweep.py:213-267)
  213| def evaluate_candidate(
  214|     engine_ctx: "cm.PreparedEngineContext",
  215|     *,
  216|     iter_num: int,
  217|     stage: str,
  218|     delta: dict[str, Any],
  219|     cand_path: Optional[Path],
  220|     engine_overrides: Optional[dict[str, Any]] = None,
  221|     enriched: Optional[Any] = None,
  222|     baseline_agreement: int,
  223|     baseline_total: int,
  224|     best_agreement: int,
  225| ) -> dict[str, Any]:
  226|     t0 = time.time()
  227|     report, res_meta = cm.run_once(
  228|         engine_ctx, config_path=cand_path, engine_mode="exit", injection="none",
  229|         enriched=enriched, max_episodes=100_000,  # effectively uncapped -> true episode_n
  230|     )
  231|     elapsed = time.time() - t0
  232| 
  233|     per_state = per_state_summary(report)
  234|     eng_aligned_len = report.total
  235|     n_mismatch_episodes = len(report.divergence_episodes)  # true total (uncapped above)
  236|     mismatches = list(report.divergence_episodes[:500])
  237| 
  238|     return {
  239|         "cert_version": CERT_VERSION,
  240|         "iter": iter_num,
  241|         "stage": stage,
  242|         "cand_sha": cand_path.stem if cand_path else "baseline",
  243|         "candidate_path": str(cand_path.relative_to(_ROOT)) if cand_path else None,
  244|         "config_delta": delta,
  245|         "engine_overrides": engine_overrides or {},
  246|         "engine_mode": "exit",
  247|         "injection": "none",
  248|         "agreement": report.agreement,
  249|         "total": report.total,
  250|         "agreement_rate": report.agreement / report.total if report.total else 0.0,
  251|         "delta_vs_baseline_pp": (
  252|             (report.agreement / report.total) - (baseline_agreement / baseline_total)
  253|         ) * 100.0 if report.total and baseline_total else 0.0,
  254|         "delta_vs_best_pp": (
  255|             (report.agreement / eng_aligned_len) - (best_agreement / eng_aligned_len)
  256|         ) * 100.0 if eng_aligned_len else 0.0,
  257|         "per_state": per_state,
  258|         "matrix": {f"{e}|{r}": n for (e, r), n in report.matrix.items()},
  259|         "mismatch_n": report.total - report.agreement,
  260|         "episode_n": n_mismatch_episodes,
  261|         "mismatches": mismatches,
  262|         "mismatches_truncated_at": 500,
  263|         "elapsed_s": round(elapsed, 2),
  264|         "states_sha256": hashlib.sha256(
  265|             json.dumps(res_meta.get("resolver_counts", {}), sort_keys=True).encode()
  266|         ).hexdigest()[:16],
  267|     }

### scripts.research.crt_parity_sweep:per_state_summary  (scripts/research/crt_parity_sweep.py:174-188)
  174| def per_state_summary(report: "cm.ConfusionReport") -> dict[str, dict[str, Any]]:
  175|     out: dict[str, dict[str, Any]] = {}
  176|     for s in cm.ALL_STATES:
  177|         eng_n = report.engine_counts.get(s, 0)
  178|         res_n = report.resolver_counts.get(s, 0)
  179|         tp = report.matrix.get((s, s), 0)
  180|         if not eng_n and not res_n:
  181|             continue
  182|         out[s] = {
  183|             "engine_n": eng_n, "resolver_n": res_n, "tp": tp,
  184|             "recall": (tp / eng_n) if eng_n else None,
  185|             "precision": (tp / res_n) if res_n else None,
  186|             "powered": eng_n >= cpc.MIN_CELL_N,
  187|         }
  188|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.crt_parity_sweep:run_stage_b  scripts/research/crt_parity_sweep.py:493  `def run_stage_b(`
- scripts.research.crt_parity_sweep:anti_simpson_ok  scripts/research/crt_parity_sweep.py:191  `def anti_simpson_ok(`  - S3: reject a candidate that raises overall agreement while dropping
- scripts.research.crt_parity_sweep:write_iteration  scripts/research/crt_parity_sweep.py:270  `def write_iteration(sweep_root: Path, record: dict[str, Any]) -> Path:`
- scripts.research.crt_parity_sweep:write_latest  scripts/research/crt_parity_sweep.py:320  `def write_latest(sweep_root: Path, best_record: dict[str, Any], all_deltas_so_far: dict) -> None:`
TRIVIAL (omitted, <= 4 lines): apply_delta, delta_sha12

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


============================== PACKET D-0415 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0415 (tier D) - root scripts.research.crt_range_rebuild_probe:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_ohlcv -> load_events -> _load_confusion_helpers -> reconstruct_engine_range_timeline -> _detect_sweep -> run_resolver_range_timeline -> _eps_equal
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.crt_range_rebuild_probe:main  (scripts/research/crt_range_rebuild_probe.py:632-778)
  632| def main() -> None:
  633|     parser = argparse.ArgumentParser(description="OBSERVATION_ONLY range-rebuild edge probe")
  634|     parser.add_argument("--ohlcv", default="data/mt5/XAUUSD_M15.csv")
  635|     parser.add_argument(
  636|         "--events",
  637|         default="results/run_20260805_105350_XAUUSD/XAUUSD_events.jsonl",
  638|     )
  639|     parser.add_argument("--config", default=None, help="Optional market_crt_states.yaml")
  640|     parser.add_argument("--instrument", default="XAUUSD")
  641|     parser.add_argument("--atr-period", type=int, default=14)
  642|     parser.add_argument("--htf-candles", type=int, default=4)
  643|     parser.add_argument("--warmup", type=int, default=78)
  644|     parser.add_argument(
  645|         "--output",
  646|         default="reports/parity_experiment/range_rebuild_edge_probe.md",
  647|     )
  648|     parser.add_argument(
  649|         "--json-out",
  650|         default="reports/parity_experiment/range_rebuild_edge_probe.json",
  651|     )
  652|     args = parser.parse_args()
  653| 
  654|     logging.basicConfig(
  655|         level=logging.INFO,
  656|         format="%(asctime)s [%(levelname)s] %(name)s | %(message)s",
  657|     )
  658| 
  659|     ohlcv_path = Path(args.ohlcv)
  660|     events_path = Path(args.events)
  661|     if not ohlcv_path.exists() or not events_path.exists():
  662|         print("ERROR: missing ohlcv or events")
  663|         sys.exit(1)
  664| 
  665|     df = load_ohlcv(ohlcv_path)
  666|     opens = df["open"].astype(float).tolist()
  667|     highs = df["high"].astype(float).tolist()
  668|     lows = df["low"].astype(float).tolist()
  669|     closes = df["close"].astype(float).tolist()
  670|     events = load_events(events_path)
  671|     cm = _load_confusion_helpers()
  672|     events, remap_meta = cm.remap_event_indices_to_ohlcv(events, ohlcv_path)
  673|     logger.info("Remapped event indices: %s", remap_meta)
  674| 
  675|     logger.info("Reconstructing engine-like range timeline…")
  676|     eng_ranges, eng_sig, eng_meta = reconstruct_engine_range_timeline(
  677|         opens,
  678|         highs,
  679|         lows,
  680|         closes,
  681|         events,
  682|         atr_period=args.atr_period,
  683|         htf_candles=args.htf_candles,
  684|         warmup=args.warmup,
  685|         instrument=args.instrument,
  686|     )
  687|     eng_meta["index_remap"] = remap_meta
  688| 
  689|     logger.info("Running resolver range timeline (engine RESET injection)…")
  690|     cfg = Path(args.config) if args.config else None
  691|     res_states, src_idx, res_ranges, res_sig, res_meta = run_resolver_range_timeline(
  692|         ohlcv_path,
  693|         config_path=cfg,
  694|         instrument=args.instrument,
  695|         htf_candles=args.htf_candles,
  696|         events=events,
  697|     )
  698| 
  699|     eng_tl = cm.reconstruct_engine_timeline(events, len(highs))
  700|     enter = eng_tl.enter_states
  701| 
  702|     # RESET set for annotation
  703|     reset_idx = {
  704|         int(e["candle_index"])
  705|         for e in events
  706|         if e.get("event") == "RESET"
  707|     }
  708| 
  709|     diags: list[BarDiag] = []
  710|     for ri, src in enumerate(src_idx):
  711|         if not (0 <= src < len(enter)):
  712|             continue
  713|         er = eng_ranges[src]
  714|         rr = res_ranges[ri]
  715|         range_match = (
  716|             er.ready
  717|             and rr.ready
  718|             and _eps_equal(er.h_ref, rr.h_ref)
  719|             and _eps_equal(er.l_ref, rr.l_ref)
  720|         )
  721|         eng_st = enter[src]
  722|         res_st = res_states[ri]
  723|         tag = classify_bar(
  724|             eng_st,
  725|             res_st,
  726|             eng_sig[src],
  727|             res_sig[ri],
  728|             range_match,
  729|             er.ready,
  730|             rr.ready,
  731|         )
  732|         diags.append(
  733|             BarDiag(
  734|                 idx=src,
  735|                 engine_state=eng_st,
  736|                 resolver_state=res_st,
  737|                 eng_h=er.h_ref,
  738|                 eng_l=er.l_ref,
  739|                 res_h=rr.h_ref,
  740|                 res_l=rr.l_ref,
  741|                 eng_ready=er.ready,
  742|                 res_ready=rr.ready,
  743|                 eng_sweep_sig=eng_sig[src],
  744|                 res_sweep_sig=res_sig[ri],
  745|                 range_match=range_match,
  746|                 high=highs[src],
  747|                 low=lows[src],
  748|                 close=closes[src],
  749|                 htf_id="",
  750|                 reset_this_bar=src in reset_idx,
  751|                 class_tag=tag,
  752|             )
  753|         )
  754| 
  755|     md, payload = build_report(
  756|         diags, eng_meta, res_meta, ohlcv=str(ohlcv_path), events=str(events_path)
  757|     )
  758|     out = Path(args.output)
  759|     out.parent.mkdir(parents=True, exist_ok=True)
  760|     out.write_text(md, encoding="utf-8")
  761|     jout = Path(args.json_out)
  762|     jout.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  763|     print(f"Report: {out}")
  764|     print(f"JSON:   {jout}")
  765|     print(f"agreement={payload['agreement']}/{payload['total']} ({100*payload['agreement_rate']:.2f}%)")
  766|     print("top classes:")
  767|     for k, v in Counter(payload["class_counts"]).most_common(12):
  768|         print(f"  {v:6d}  {k}")
  769|     print(
  770|         f"SWEEP residual: eng→res RANGE={payload['e_sweep_r_range']}  "
  771|         f"eng RANGE→res SWEEP={payload['e_range_r_sweep']}"
  772|     )
  773|     if payload.get("ref_stats"):
  774|         rs = payload["ref_stats"]
  775|         print(
  776|             f"range match frac={rs.get('frac_exact_match', 0):.4f}  "
  777|             f"mean|dh|={rs.get('mean_abs_dh', 0):.6g}  mean|dl|={rs.get('mean_abs_dl', 0):.6g}"
  778|         )

### scripts.research.crt_range_rebuild_probe:load_ohlcv  (scripts/research/crt_range_rebuild_probe.py:93-106)
   93| def load_ohlcv(path: Path):
   94|     import pandas as pd
   95|     import numpy as np
   96| 
   97|     df = pd.read_csv(path)
   98|     rename = {
   99|         c: c.lower()
  100|         for c in df.columns
  101|         if c.lower() in {"open", "high", "low", "close", "volume", "timestamp", "time"}
  102|     }
  103|     df = df.rename(columns=rename)
  104|     df = df.copy()
  105|     df["_src_idx"] = np.arange(len(df), dtype=np.int64)
  106|     return df

### scripts.research.crt_range_rebuild_probe:load_events  (scripts/research/crt_range_rebuild_probe.py:109-119)
  109| def load_events(path: Path) -> list[dict[str, Any]]:
  110|     out: list[dict[str, Any]] = []
  111|     with path.open("r", encoding="utf-8") as fh:
  112|         for i, line in enumerate(fh):
  113|             line = line.strip()
  114|             if not line:
  115|                 continue
  116|             rec = json.loads(line)
  117|             rec["_ord"] = i
  118|             out.append(rec)
  119|     return out

### scripts.research.crt_range_rebuild_probe:reconstruct_engine_range_timeline  (scripts/research/crt_range_rebuild_probe.py:128-242)
  128| def reconstruct_engine_range_timeline(
  129|     opens: list[float],
  130|     highs: list[float],
  131|     lows: list[float],
  132|     closes: list[float],
  133|     events: list[dict[str, Any]],
  134|     *,
  135|     atr_period: int = 14,
  136|     htf_candles: int = 4,
  137|     warmup: int = 78,
  138|     instrument: str = "XAUUSD",
  139| ) -> tuple[list[RangeSnap], list[int], dict[str, Any]]:
  140|     """Replay engine-like range freezes over raw OHLCV indices.
  141| 
  142|     Alignment notes (from crt_engine_v2 + backtest_v2):
  143|       * HTFBuilder pushes every bar; seed_candles = last completed HTF window.
  144|       * After warmup, initialise_range(seed) freezes range from seed (size≈htf_candles).
  145|       * process_candle appends to buffer then on RESET rebuilds from buffer[-atr_period:].
  146|       * Events RESET candle_index is treated as the rebuild bar (state_from-guarded).
  147| 
  148|     Returns per-bar RangeSnap (length n), engine sweep signal per bar, meta.
  149|     """
  150|     cm = _load_confusion_helpers()
  151|     timeline = cm.reconstruct_engine_timeline(events, len(highs))
  152|     n = len(highs)
  153|     enter = timeline.enter_states
  154| 
  155|     # RESET bars (HTF/gap/other) with state_from guard using running state
  156|     resets_by_idx: dict[int, list[dict]] = defaultdict(list)
  157|     for e in events:
  158|         if e.get("event") != "RESET" or not e.get("state_to"):
  159|             continue
  160|         resets_by_idx[int(e["candle_index"])].append(e)
  161| 
  162|     ranges: list[RangeSnap] = [
  163|         RangeSnap(0.0, 0.0, False, "none") for _ in range(n)
  164|     ]
  165|     eng_sig = [0] * n
  166|     buffer: list[tuple[float, float, float, float]] = []
  167|     cap = max(atr_period * 3, 48)
  168|     h_ref = l_ref = 0.0
  169|     ready = False
  170|     source = "none"
  171|     initialised = False
  172|     cur_state = "RANGE"
  173|     n_rebuild_reset = 0
  174|     n_seed = 0
  175| 
  176|     for i in range(n):
  177|         o, h, l, c = opens[i], highs[i], lows[i], closes[i]
  178|         buffer.append((o, h, l, c))
  179|         if len(buffer) > cap:
  180|             del buffer[: len(buffer) - cap]
  181| 
  182|         # Warmup: only fill buffer / HTF (backtest skips process until warmup done)
  183|         if i < warmup:
  184|             ranges[i] = RangeSnap(h_ref, l_ref, ready, "warmup")
  185|             # still track state from timeline for post-warmup continuity
  186|             cur_state = enter[i] if i < len(enter) else cur_state
  187|             continue
  188| 
  189|         # Init once: freeze seed window = last htf_candles of buffer (seed_candles)
  190|         if not initialised:
  191|             if len(buffer) >= htf_candles:
  192|                 window = buffer[-htf_candles:]
  193|                 h_ref = max(b[1] for b in window)
  194|                 l_ref = min(b[2] for b in window)
  195|                 ready = h_ref > l_ref
  196|                 source = "seed"
  197|                 initialised = True
  198|                 n_seed += 1
  199|             ranges[i] = RangeSnap(h_ref, l_ref, ready, source)
  200|             eng_sig[i] = (
  201|                 _detect_sweep(h, l, c, h_ref, l_ref) if ready else 0
  202|             )
  203|             cur_state = enter[i] if i < len(enter) else cur_state
  204|             continue
  205| 
  206|         # Apply RESET rebuilds that match running state (engine state_from)
  207|         rebuilt = False
  208|         if i in resets_by_idx:
  209|             for e in resets_by_idx[i]:
  210|                 sf = e.get("state_from")
  211|                 if sf is not None and sf != cur_state:
  212|                     continue
  213|                 window = buffer[-atr_period:] if len(buffer) >= atr_period else buffer[:]
  214|                 h_ref = max(b[1] for b in window)
  215|                 l_ref = min(b[2] for b in window)
  216|                 ready = h_ref > l_ref
  217|                 source = "reset"
  218|                 rebuilt = True
  219|                 n_rebuild_reset += 1
  220|                 break
  221| 
  222|         if not rebuilt and ready:
  223|             source = "carry"
  224| 
  225|         ranges[i] = RangeSnap(h_ref, l_ref, ready, source)
  226|         eng_sig[i] = _detect_sweep(h, l, c, h_ref, l_ref) if ready else 0
  227|         # Advance running state to exit of this bar via enter[i+1] if available
  228|         # enter[i] is state at bar open; after events, exit is enter of next or
  229|         # reconstruct from timeline.exit_states if we re-run reconstruct.
  230|         cur_state = timeline.exit_states[i] if i < len(timeline.exit_states) else cur_state
  231| 
  232|     meta = {
  233|         "n_bars": n,
  234|         "warmup": warmup,
  235|         "atr_period": atr_period,
  236|         "htf_candles": htf_candles,
  237|         "n_seed": n_seed,
  238|         "n_rebuild_reset": n_rebuild_reset,
  239|         "n_ready": sum(1 for r in ranges if r.ready),
  240|         "timeline_notes": timeline.reconstruction_notes,
  241|     }
  242|     return ranges, eng_sig, meta

### scripts.research.crt_range_rebuild_probe:_detect_sweep  (scripts/research/crt_range_rebuild_probe.py:73-86)
   73| def _detect_sweep(high: float, low: float, close: float, h_ref: float, l_ref: float) -> int:
   74|     """SP-001 swept_boundary via the structural kernel (strict close inequalities).
   75| 
   76|     SK-1 (2026-08-19): was a local re-derivation. This file lives outside src/, so
   77|     feature_math_lint cannot reach it — routed by hand and recorded in SP-001's
   78|     consumers_migrated so the census stays honest.
   79|     """
   80|     swept_high = _swept_high(high, close, h_ref)
   81|     swept_low = _swept_low(low, close, l_ref)
   82|     if not swept_high and not swept_low:
   83|         return 0
   84|     if swept_high:
   85|         return 1
   86|     return -1

### scripts.research.crt_range_rebuild_probe:run_resolver_range_timeline  (scripts/research/crt_range_rebuild_probe.py:245-397)
  245| def run_resolver_range_timeline(
  246|     ohlcv_path: Path,
  247|     *,
  248|     config_path: Optional[Path] = None,
  249|     instrument: str = "XAUUSD",
  250|     htf_candles: int = 4,
  251|     events: Optional[list[dict[str, Any]]] = None,
  252| ) -> tuple[list[str], list[int], list[RangeSnap], list[int], dict[str, Any]]:
  253|     """FeaturePipeline + CRTStateResolver; capture range memory each bar.
  254| 
  255|     When ``events`` is provided, inject engine RESET bars (B1b) so freezes
  256|     follow the engine process_candle rebuild sequence.
  257|     """
  258|     import pandas as pd
  259|     import numpy as np
  260|     from features.feature_pipeline import FeaturePipeline
  261|     from features.crt_state_resolver import CRTStateResolver, build_htf_id_timeline
  262|     from features.feature_schema import CANONICAL_FEATURES
  263| 
  264|     df = load_ohlcv(ohlcv_path)
  265|     n_raw = len(df)
  266|     pipe = FeaturePipeline(df)
  267|     enriched, _ = pipe.run()
  268|     source_indices = [int(v) for v in enriched["_src_idx"].tolist()]
  269| 
  270|     resolver = CRTStateResolver(instrument=instrument, config_path=config_path)
  271|     thr = resolver._config.get("thresholds", {})
  272|     rsi_ob = float(thr.get("rsi_overbought", 70.0))
  273|     rsi_os = float(thr.get("rsi_oversold", 30.0))
  274|     life = thr.get("lifecycle") or {}
  275|     cph = int(life.get("htf_candles_per_range", htf_candles))
  276| 
  277|     engine_htf_ids = build_htf_id_timeline(
  278|         n_raw, candles_per_htf=cph, instrument=instrument
  279|     )
  280| 
  281|     # Engine RESET injection: events should already be remapped to raw rows
  282|     # by the caller (main remaps via confusion-matrix helper).
  283|     engine_reset_by_idx: dict[int, str] = {}
  284|     if events:
  285|         _cur = "RANGE"
  286|         _by_idx: dict[int, list] = defaultdict(list)
  287|         for e in events:
  288|             if e.get("event") in ("STATE_TRANSITION", "RESET") and e.get("state_to"):
  289|                 _by_idx[int(e["candle_index"])].append(e)
  290|         for i in range(n_raw):
  291|             for e in _by_idx.get(i, []):
  292|                 if (
  293|                     e.get("event") == "RESET"
  294|                     and e.get("state_from") is not None
  295|                     and e.get("state_from") != _cur
  296|                 ):
  297|                     continue
  298|                 if e.get("event") == "RESET":
  299|                     engine_reset_by_idx[i] = str(e.get("reason") or "engine_reset")
  300|                 _cur = str(e["state_to"])
  301| 
  302|     first_src = int(source_indices[0]) if source_indices else 0
  303|     if getattr(resolver, "_sweep_geometry", "") == "htf_range" and first_src > 0:
  304|         raw_o = df["open"].astype(float).tolist()
  305|         raw_h = df["high"].astype(float).tolist()
  306|         raw_l = df["low"].astype(float).tolist()
  307|         raw_c = df["close"].astype(float).tolist()
  308|         for i in range(first_src):
  309|             resolver.seed_ohlc(
  310|                 raw_o[i], raw_h[i], raw_l[i], raw_c[i], htf_id=engine_htf_ids[i]
  311|             )
  312|         # Engine: no process_candle (hence no RESET rebuild) during warmup —
  313|         # only initialise_range(seed_candles) once after warmup.
  314|         resolver.finalize_seed_range()
  315| 
  316|     ts_col = None
  317|     for cand in ("timestamp", "time", "datetime"):
  318|         if cand in enriched.columns:
  319|             ts_col = cand
  320|             break
  321|     if ts_col is not None:
  322|         enriched = enriched.copy()
  323|         enriched[ts_col] = pd.to_datetime(enriched[ts_col])
  324| 
  325|     states: list[str] = []
  326|     res_ranges: list[RangeSnap] = []
  327|     res_sig: list[int] = []
  328| 
  329|     for row_i, (_, row) in enumerate(enriched.iterrows()):
  330|         fv: dict[str, float] = {}
  331|         for name in CANONICAL_FEATURES:
  332|             if name in enriched.columns:
  333|                 val = row[name]
  334|                 fv[name] = 0.0 if pd.isna(val) else float(val)
  335|         for name in ("retest_flag", "displacement_flag"):
  336|             if name in enriched.columns:
  337|                 val = row[name]
  338|                 fv[name] = 0.0 if pd.isna(val) else float(val)
  339|             else:
  340|                 fv[name] = 0.0
  341|         rsi = fv.get("rsi_14", 50.0)
  342|         if rsi > rsi_ob:
  343|             fv["rsi_state"] = 1.0
  344|         elif rsi < rsi_os:
  345|             fv["rsi_state"] = -1.0
  346|         else:
  347|             fv["rsi_state"] = 0.0
  348| 
  349|         ts = row[ts_col] if ts_col is not None else None
  350|         if ts is not None and pd.isna(ts):
  351|             ts = None
  352|         src = source_indices[row_i]
  353|         htf_id = engine_htf_ids[src] if 0 <= src < len(engine_htf_ids) else None
  354| 
  355|         eng_rst = src in engine_reset_by_idx
  356|         eng_rsn = engine_reset_by_idx.get(src)
  357| 
  358|         st = resolver.resolve(
  359|             fv,
  360|             timestamp=ts,
  361|             htf_id=htf_id,
  362|             engine_reset=eng_rst,
  363|             reset_reason=eng_rsn,
  364|         )
  365|         mem = resolver.memory
  366|         states.append(st)
  367|         res_ranges.append(
  368|             RangeSnap(
  369|                 mem.range_h_ref,
  370|                 mem.range_l_ref,
  371|                 bool(mem.range_ready),
  372|                 "resolver",
  373|             )
  374|         )
  375|         res_sig.append(
  376|             _detect_sweep(
  377|                 float(fv.get("high", 0.0)),
  378|                 float(fv.get("low", 0.0)),
  379|                 float(fv.get("close", 0.0)),
  380|                 mem.range_h_ref,
  381|                 mem.range_l_ref,
  382|             )
  383|             if mem.range_ready
  384|             else 0
  385|         )
  386| 
  387|     meta = {
  388|         "n_raw": n_raw,
  389|         "n_resolved": len(states),
  390|         "first_src": first_src,
  391|         "sweep_geometry": getattr(resolver, "_sweep_geometry", None),
  392|         "range_atr_period": getattr(resolver, "_range_atr_period", None),
  393|         "resolver_counts": dict(Counter(states)),
  394|         "lifecycle_stats": resolver.lifecycle_stats,
  395|         "engine_reset_injection": len(engine_reset_by_idx),
  396|     }
  397|     return states, source_indices, res_ranges, res_sig, meta
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.crt_range_rebuild_probe:classify_bar  scripts/research/crt_range_rebuild_probe.py:400  `def classify_bar(`  - Label residual mechanism for SWEEP-related disagreement.
- scripts.research.crt_range_rebuild_probe:build_report  scripts/research/crt_range_rebuild_probe.py:449  `def build_report(`
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- features.crt_state_resolver:build_htf_id_timeline  src/features/crt_state_resolver.py:2472  `def build_htf_id_timeline(`  - Build per-bar HTF window ids using the engine's HTFBuilder semantics.
- features.crt_state_resolver:CRTStateResolver.seed_ohlc  src/features/crt_state_resolver.py:611  `def seed_ohlc(`  - Push one pre-resolution OHLC bar into HTF-range memory (no state emit).
- features.crt_state_resolver:CRTStateResolver.finalize_seed_range  src/features/crt_state_resolver.py:652  `def finalize_seed_range(self) -> None:`  - After ``seed_ohlc`` stream, set active_range like engine ``initialise_range``.
TRIVIAL (omitted, <= 4 lines): _load_confusion_helpers, _eps_equal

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

