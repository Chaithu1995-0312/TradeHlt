EPIC-86 TIER D batch 55 (wave D1): 3 flows, ~1251 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0545 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0545 (tier D) - root scripts.research.run_h_g001_001_sweep_veto:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> _corpus_span_months -> _load_ohlcv -> _liquidity_sweep_series -> FilteringSpineSource.__init__ -> _register -> _NamedSpineHypothesis.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_h_g001_001_sweep_veto:main  (scripts/research/run_h_g001_001_sweep_veto.py:673-705)
  673| def main() -> int:
  674|     ap = argparse.ArgumentParser(description=__doc__)
  675|     ap.add_argument(
  676|         "--permutations",
  677|         type=int,
  678|         default=None,
  679|         help="override M4 permutation count (default: research_config_spine_xauusd)",
  680|     )
  681|     ap.add_argument(
  682|         "--research-id",
  683|         default="H-G001-001",
  684|         help="research id / output folder under research/ (e.g. H-G001-001b)",
  685|     )
  686|     ap.add_argument(
  687|         "--engine-gate",
  688|         default=None,
  689|         help="set BACKTEST_ENGINE_GATE for this run (0=CRT-only, 1=fusion). "
  690|         "Omit to leave process env unchanged.",
  691|     )
  692|     ap.add_argument(
  693|         "--out-dir",
  694|         default=None,
  695|         help="optional override output directory (default research/<research-id>)",
  696|     )
  697|     args = ap.parse_args()
  698|     out = Path(args.out_dir) if args.out_dir else None
  699|     run(
  700|         permutations=args.permutations,
  701|         research_id=args.research_id,
  702|         engine_gate=args.engine_gate,
  703|         out_dir=out,
  704|     )
  705|     return 0

### scripts.research.run_h_g001_001_sweep_veto:run  (scripts/research/run_h_g001_001_sweep_veto.py:245-490)
  245| def run(
  246|     *,
  247|     permutations: int | None = None,
  248|     research_id: str = "H-G001-001",
  249|     engine_gate: str | None = None,
  250|     out_dir: Path | None = None,
  251| ) -> dict:
  252|     global OUT_DIR, RESEARCH_ID
  253|     RESEARCH_ID = research_id
  254|     OUT_DIR = Path(out_dir) if out_dir is not None else (_ROOT / "research" / research_id)
  255|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  256|     os.environ["RESEARCH_SPINE_CONFIG"] = SPINE_CONFIG
  257|     if engine_gate is not None:
  258|         os.environ["BACKTEST_ENGINE_GATE"] = str(engine_gate)
  259|         safe_print(f"[{RESEARCH_ID}] BACKTEST_ENGINE_GATE={engine_gate!r} (forced)")
  260| 
  261|     csv_path = guard_xauusd_csv_path("data/XAUUSD_M15.csv", INSTRUMENT)
  262|     csv_map = {INSTRUMENT: csv_path}
  263|     months = _corpus_span_months(csv_path)
  264| 
  265|     safe_print(f"[{RESEARCH_ID}] corpus={csv_path}")
  266|     safe_print(f"[{RESEARCH_ID}] computing FM-058 liquidity_sweep series…")
  267|     sweep = _liquidity_sweep_series(csv_path)
  268|     n_bars = len(sweep)
  269|     n_sweep_bars = sum(1 for v in sweep if v != 0)
  270| 
  271|     spine_out = (
  272|         _ROOT
  273|         / "results"
  274|         / "research"
  275|         / f"_spine_entries_{research_id.replace('-', '_').lower()}"
  276|     )
  277|     safe_print(f"[{RESEARCH_ID}] running production spine harvest (baseline)…")
  278|     base_source = ProductionSpineSource(
  279|         config_path=SPINE_CONFIG,
  280|         out_root=str(spine_out),
  281|     )
  282|     base_entries = base_source.entries(INSTRUMENT)
  283|     n_base = len(base_entries)
  284| 
  285|     # Veto: drop entries where entry bar has non-zero liquidity_sweep
  286|     keep_indices: set[int] = set()
  287|     vetoed: list[dict] = []
  288|     for idx, ent in base_entries.items():
  289|         if idx < 0 or idx >= n_bars:
  290|             # index out of sweep series — keep (fail-open would bias; record)
  291|             keep_indices.add(idx)
  292|             continue
  293|         if sweep[idx] != 0:
  294|             vetoed.append(
  295|                 {
  296|                     "entry_index": idx,
  297|                     "liquidity_sweep": sweep[idx],
  298|                     "timestamp": ent.timestamp,
  299|                     "direction": ent.direction,
  300|                 }
  301|             )
  302|         else:
  303|             keep_indices.add(idx)
  304| 
  305|     treat_source = FilteringSpineSource(
  306|         base_source, keep_indices, label="liquidity_sweep_veto"
  307|     )
  308|     n_treat = len(treat_source.entries(INSTRUMENT))
  309| 
  310|     safe_print(
  311|         f"[{RESEARCH_ID}] entries baseline={n_base} treatment={n_treat} "
  312|         f"vetoed={len(vetoed)} sweep_bars={n_sweep_bars}/{n_bars}"
  313|     )
  314| 
  315|     cfg = ResearchConfig.from_file(SPINE_CONFIG)
  316|     runner = HypothesisRunner(cfg)
  317|     cost = CostModel(cfg.round_trip_bps)
  318|     qcfg = QualConfig.from_research_config(cfg)
  319|     if permutations is not None:
  320|         qcfg = dataclasses.replace(qcfg, n_permutations=permutations)
  321| 
  322|     control_names = sorted(
  323|         n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control"
  324|     )
  325| 
  326|     slug = research_id.lower().replace("-", "_")
  327|     base_name = f"{slug}_baseline"
  328|     treat_name = f"{slug}_treatment"
  329|     _register(
  330|         base_name,
  331|         base_source,
  332|         f"{research_id} baseline: production CRT spine unfiltered",
  333|     )
  334|     _register(
  335|         treat_name,
  336|         treat_source,
  337|         f"{research_id} treatment: production CRT spine + liquidity_sweep veto",
  338|     )
  339| 
  340|     safe_print(f"[{RESEARCH_ID}] M4 collect+qualify baseline (perms={qcfg.n_permutations})…")
  341|     base_q = _qualify_one(runner, base_name, csv_map, qcfg, cost, control_names)
  342|     safe_print(f"[{RESEARCH_ID}] M4 collect+qualify treatment…")
  343|     treat_q = _qualify_one(runner, treat_name, csv_map, qcfg, cost, control_names)
  344| 
  345|     base_rep = base_q["edge_report"]
  346|     treat_rep = treat_q["edge_report"]
  347|     # rebuild EdgeReport-like metrics via aggregate fields already in dict
  348|     base_m = {
  349|         "n": base_rep["n"],
  350|         "wins": base_rep["wins"],
  351|         "losses": base_rep["losses"],
  352|         "win_rate": base_rep["win_rate"],
  353|         "profit_factor": base_rep["profit_factor"],
  354|         "expectancy_rr": base_rep["expectancy_rr"],
  355|         "max_drawdown_rr": base_rep["max_drawdown_rr"],
  356|         "trades_per_month": round(base_rep["n"] / months, 4) if months else 0.0,
  357|         "continuation_prob": base_rep["continuation_prob"],
  358|     }
  359|     treat_m = {
  360|         "n": treat_rep["n"],
  361|         "wins": treat_rep["wins"],
  362|         "losses": treat_rep["losses"],
  363|         "win_rate": treat_rep["win_rate"],
  364|         "profit_factor": treat_rep["profit_factor"],
  365|         "expectancy_rr": treat_rep["expectancy_rr"],
  366|         "max_drawdown_rr": treat_rep["max_drawdown_rr"],
  367|         "trades_per_month": round(treat_rep["n"] / months, 4) if months else 0.0,
  368|         "continuation_prob": treat_rep["continuation_prob"],
  369|     }
  370| 
  371|     delta = {
  372|         "n": treat_m["n"] - base_m["n"],
  373|         "win_rate": round(treat_m["win_rate"] - base_m["win_rate"], 6),
  374|         "profit_factor": (
  375|             None
  376|             if base_m["profit_factor"] in (None, float("inf"))
  377|             or treat_m["profit_factor"] in (None, float("inf"))
  378|             else round(float(treat_m["profit_factor"]) - float(base_m["profit_factor"]), 6)
  379|         ),
  380|         "expectancy_rr": round(treat_m["expectancy_rr"] - base_m["expectancy_rr"], 6),
  381|         "max_drawdown_rr": round(
  382|             treat_m["max_drawdown_rr"] - base_m["max_drawdown_rr"], 6
  383|         ),
  384|         "trades_per_month": round(
  385|             treat_m["trades_per_month"] - base_m["trades_per_month"], 6
  386|         ),
  387|     }
  388| 
  389|     # Goal reports
  390|     from config_layer.goal_schema import load_goal_spec
  391|     from config_layer.goal_validator import GoalValidator
  392| 
  393|     gspec = load_goal_spec()
  394|     gv = GoalValidator()
  395|     base_goal = gv.evaluate(_goal_metrics_for_validator(base_m), gspec).to_dict()
  396|     treat_goal = gv.evaluate(_goal_metrics_for_validator(treat_m), gspec).to_dict()
  397| 
  398|     # Decision
  399|     decision, reason = _decide(base_m, treat_m, delta, base_q, treat_q)
  400| 
  401|     gate = os.environ.get("BACKTEST_ENGINE_GATE")
  402|     lens = (
  403|         "crt_only_gate_off"
  404|         if gate == "0"
  405|         else "fusion_gate_on"
  406|         if gate in ("1", "true", "True")
  407|         else f"gate_{gate}"
  408|     )
  409| 
  410|     common_meta = {
  411|         "research_id": RESEARCH_ID,
  412|         "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  413|         "instrument": INSTRUMENT,
  414|         "prod_version": PROD_VERSION,
  415|         "spine_config": SPINE_CONFIG,
  416|         "corpus_path": str(csv_path).replace("\\", "/"),
  417|         "corpus_status": PHASE1_STATUS,
  418|         "authority_note": authority_status_note(),
  419|         "validation_lens": lens,
  420|         "backtest_engine_gate": gate,
  421|         "corpus_span_months": round(months, 4),
  422|         "qualification_version": QUALIFICATION_VERSION,
  423|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  424|         "bh_method_version": BH_METHOD_VERSION,
  425|         "n_permutations": qcfg.n_permutations,
  426|         "exit_model": cfg.exit_model,
  427|         "round_trip_bps": cfg.round_trip_bps,
  428|         **provenance_block(cfg.exit_model, cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  429|         "non_promotable": True,
  430|         "ontology_edits": False,
  431|         "fm_math_edits": False,
  432|     }
  433| 
  434|     baseline_doc = {
  435|         **common_meta,
  436|         "arm": "baseline",
  437|         "description": "Production CRT spine entries unfiltered",
  438|         "n_entries_harvested": n_base,
  439|         "metrics": base_m,
  440|         "qualification": base_q["qualification"],
  441|         "winning_control": base_q["winning_control"],
  442|         "goal_report": base_goal,
  443|     }
  444|     treatment_doc = {
  445|         **common_meta,
  446|         "arm": "treatment",
  447|         "description": "Production CRT spine + liquidity_sweep veto (FM-058 != 0 discarded)",
  448|         "n_entries_harvested": n_base,
  449|         "n_entries_after_veto": n_treat,
  450|         "n_vetoed": len(vetoed),
  451|         "veto_rate": round(len(vetoed) / n_base, 6) if n_base else 0.0,
  452|         "sweep_bars_in_corpus": n_sweep_bars,
  453|         "metrics": treat_m,
  454|         "qualification": treat_q["qualification"],
  455|         "winning_control": treat_q["winning_control"],
  456|         "goal_report": treat_goal,
  457|         "vetoed_sample": vetoed[:20],
  458|     }
  459| 
  460|     delta_doc = {
  461|         **common_meta,
  462|         "delta_treatment_minus_baseline": delta,
  463|         "decision": decision,
  464|         "decision_reason": reason,
  465|     }
  466| 
  467|     # Write JSON
  468|     (OUT_DIR / "baseline_results.json").write_text(
  469|         json.dumps(baseline_doc, indent=2, default=str) + "\n", encoding="utf-8"
  470|     )
  471|     (OUT_DIR / "treatment_results.json").write_text(
  472|         json.dumps(treatment_doc, indent=2, default=str) + "\n", encoding="utf-8"
  473|     )
  474|     (OUT_DIR / "delta_summary.json").write_text(
  475|         json.dumps(delta_doc, indent=2, default=str) + "\n", encoding="utf-8"
  476|     )
  477| 
  478|     _write_goal_report_md(OUT_DIR / "goal_report.md", baseline_doc, treatment_doc, delta)
  479|     _write_promotion_decision(
  480|         OUT_DIR / "promotion_decision.md",
  481|         decision,
  482|         reason,
  483|         baseline_doc,
  484|         treatment_doc,
  485|         delta,
  486|     )
  487| 
  488|     safe_print(f"[{RESEARCH_ID}] decision={decision}")
  489|     safe_print(f"[{RESEARCH_ID}] wrote {OUT_DIR}")
  490|     return delta_doc

### scripts.research.run_h_g001_001_sweep_veto:_corpus_span_months  (scripts/research/run_h_g001_001_sweep_veto.py:153-160)
  153| def _corpus_span_months(csv_path: str) -> float:
  154|     df = _load_ohlcv(csv_path)
  155|     ts = df["timestamp"]
  156|     if len(ts) < 2:
  157|         return 1.0
  158|     delta = ts.iloc[-1] - ts.iloc[0]
  159|     days = max(delta.total_seconds() / 86400.0, 1.0)
  160|     return max(days / 30.437, 1.0 / 30.437)

### scripts.research.run_h_g001_001_sweep_veto:_load_ohlcv  (scripts/research/run_h_g001_001_sweep_veto.py:113-137)
  113| def _load_ohlcv(csv_path: str):
  114|     import pandas as pd
  115| 
  116|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  117|     df = _corpus_load(csv_path, sequence_check=False).frame()
  118|     df.columns = [c.strip().lower() for c in df.columns]
  119|     # standard OHLCV names
  120|     rename = {}
  121|     for a, b in (
  122|         ("time", "timestamp"),
  123|         ("date", "timestamp"),
  124|         ("datetime", "timestamp"),
  125|     ):
  126|         if a in df.columns and "timestamp" not in df.columns:
  127|             rename[a] = "timestamp"
  128|     df = df.rename(columns=rename)
  129|     for col in ("open", "high", "low", "close", "volume"):
  130|         if col not in df.columns:
  131|             raise KeyError(f"OHLCV missing {col} in {csv_path}")
  132|     if "timestamp" not in df.columns:
  133|         # synthetic index timestamps for alignment-only
  134|         df["timestamp"] = pd.date_range("2000-01-01", periods=len(df), freq="15min")
  135|     else:
  136|         df["timestamp"] = pd.to_datetime(df["timestamp"])
  137|     return df.reset_index(drop=True)

### scripts.research.run_h_g001_001_sweep_veto:_liquidity_sweep_series  (scripts/research/run_h_g001_001_sweep_veto.py:140-150)
  140| def _liquidity_sweep_series(csv_path: str) -> list[int]:
  141|     """Row-preserving structure stage: length == candle stream length."""
  142|     from features.feature_pipeline import FeaturePipeline
  143| 
  144|     df = _load_ohlcv(csv_path)
  145|     fp = FeaturePipeline(df)
  146|     fp.compute_price_features()
  147|     fp.compute_volume_features()
  148|     fp.compute_indicators()
  149|     fp.compute_structure_liquidity()
  150|     return [int(v) for v in fp.df["liquidity_sweep"].tolist()]

### scripts.research.run_h_g001_001_sweep_veto:FilteringSpineSource.__init__  (scripts/research/run_h_g001_001_sweep_veto.py:78-88)
   78|     def __init__(
   79|         self,
   80|         base: ProductionSpineSource,
   81|         keep_indices: set[int],
   82|         *,
   83|         label: str,
   84|     ) -> None:
   85|         self._base = base
   86|         self._keep = keep_indices
   87|         self.label = label
   88|         self._cache: dict[str, dict[int, SpineEntry]] = {}

### scripts.research.run_h_g001_001_sweep_veto:_register  (scripts/research/run_h_g001_001_sweep_veto.py:197-202)
  197| def _register(name: str, source, rationale: str):
  198|     # Replace if re-running in same process
  199|     HYPOTHESIS_REGISTRY.pop(name, None)
  200|     h = _NamedSpineHypothesis(name, source, rationale)
  201|     register_hypothesis(h)
  202|     return h
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.adapters.spine_signal_source:ProductionSpineSource.__init__  src/research/adapters/spine_signal_source.py:109  `def __init__(self, config_path: str | None = None, *,`
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- scripts.research.run_h_g001_001_sweep_veto:_qualify_one  scripts/research/run_h_g001_001_sweep_veto.py:205  `def _qualify_one(`
- config_layer.goal_schema:load_goal_spec  src/config_layer/goal_schema.py:139  `def load_goal_spec(version: Optional[str] = None) -> GoalSpec:`  - Load the active `goal` spec. FAIL-SOFT: a missing section returns a
- scripts.research.run_h_g001_001_sweep_veto:_goal_metrics_for_validator  scripts/research/run_h_g001_001_sweep_veto.py:186  `def _goal_metrics_for_validator(m: dict) -> dict:`
- scripts.research.run_h_g001_001_sweep_veto:_decide  scripts/research/run_h_g001_001_sweep_veto.py:493  `def _decide(base_m, treat_m, delta, base_q, treat_q) -> tuple[str, str]:`  - Apply pre-registered decision rule (economic, not semantic).
- data_ingestion.xauusd_phase1_candidate:authority_status_note  src/data_ingestion/xauusd_phase1_candidate.py:265  `def authority_status_note() -> str:`  - Machine/human note: frozen candidate is not production-authoritative.
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- scripts.research.run_h_g001_001_sweep_veto:_write_goal_report_md  scripts/research/run_h_g001_001_sweep_veto.py:552  `def _write_goal_report_md(path: Path, base: dict, treat: dict, delta: dict) -> None:`
- scripts.research.run_h_g001_001_sweep_veto:_write_promotion_decision  scripts/research/run_h_g001_001_sweep_veto.py:622  `def _write_promotion_decision(`
TRIVIAL (omitted, <= 4 lines): _NamedSpineHypothesis.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.entries[4], ?.evaluate[10], ?.frame[2], ?.from_file[3], config_layer.goal_validator.GoalValidator, research.costs.CostModel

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


============================== PACKET D-0546 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0546 (tier D) - root scripts.research.run_h_msip_001:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _level_key -> _bh [i] -> write_artifacts [i] -> write_critique [i] -> write_decision_ledger [i] -> update_findings_doc [i] -> update_hypothesis_seed_status [i]
- Called from: scripts.research.run_h_msip_001:analyze, scripts.research.run_h_msip_001:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_h_msip_001:_level_key  (scripts/research/run_h_msip_001.py:114-121)
  114| def _level_key(level: Any) -> str:
  115|     if isinstance(level, (list, tuple)):
  116|         return ",".join(str(int(x) if isinstance(x, (int, float, np.integer)) else x) for x in level)
  117|     if isinstance(level, (float, np.floating)):
  118|         if float(level).is_integer():
  119|             return str(int(level))
  120|         return str(float(level))
  121|     return str(int(level) if isinstance(level, (int, np.integer)) else level)

### scripts.research.run_h_msip_001:_bh  (scripts/research/run_h_msip_001.py:97-111)
   97| def _bh(pvals: list[float], q: float = BH_Q) -> list[bool]:
   98|     """Benjamini–Hochberg: return reject mask for p-values (same order)."""
   99|     m = len(pvals)
  100|     if m == 0:
  101|         return []
  102|     order = np.argsort(pvals)
  103|     ranked = np.array(pvals)[order]
  104|     thresh = q * (np.arange(1, m + 1) / m)
  105|     below = ranked <= thresh
  106|     if not below.any():
  107|         return [False] * m
  108|     max_k = np.max(np.where(below)[0])
  109|     reject = np.zeros(m, dtype=bool)
  110|     reject[order[: max_k + 1]] = True
  111|     return reject.tolist()

### scripts.research.run_h_msip_001:write_artifacts  (scripts/research/run_h_msip_001.py:707-789)
  707| def write_artifacts(
  708|     bars: list[BarRec],
  709|     meta: dict,
  710|     match_info: dict,
  711|     analysis: dict,
  712|     out_dir: Path,
  713| ) -> dict[str, Any]:
  714|     out_dir.mkdir(parents=True, exist_ok=True)
  715|     git = _git_meta(_ROOT)
  716|     prereg_hash = _sha256_file(PREREG_JSON)
  717|     prereg_md_hash = _sha256_file(PREREG_MD)
  718| 
  719|     # strip matches from machine copy for size - store summary + path to full matches
  720|     match_summary = {k: v for k, v in match_info.items() if k != "matches"}
  721|     matches_path = out_dir / "matches.json"
  722|     matches_path.write_text(
  723|         json.dumps({str(k): v for k, v in match_info["matches"].items()}, sort_keys=True) + "\n",
  724|         encoding="utf-8",
  725|     )
  726| 
  727|     evidence = {
  728|         "schema_id": "H_017_EXPERIMENT_EVIDENCE_V1",
  729|         "program_alias": PROGRAM_ALIAS,
  730|         "registry_id": REGISTRY_ID,
  731|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  732|         "task_class": "EXPLORATORY_RESEARCH",
  733|         "authority": "RESEARCH_ONLY",
  734|         "status": "COMPLETE",
  735|         "hard_flags": {
  736|             "CRT_BEHAVIOR_CHANGE": False,
  737|             "MSIP_SHADOW_AUTHORITY_CHANGE": False,
  738|             "THRESHOLD_TUNING": False,
  739|             "MIGRATION_AUTHORIZED": False,
  740|             "PRODUCTION_AUTHORITY": False,
  741|         },
  742|         "frozen_protocol": {
  743|             "experiment_definition_sha256": prereg_hash,
  744|             "preregistration_md_sha256": prereg_md_hash,
  745|             "partitions": "UNCHANGED",
  746|             "primary_outcome": f"R_h@h={PRIMARY_H}",
  747|             "permutation_count": N_PERM,
  748|             "permutation_seed": PERM_SEED,
  749|             "support_threshold": MIN_N,
  750|             "oos": "4_CALENDAR_FOLDS + HELD_OUT_LAST_FOLD",
  751|         },
  752|         "repository": git,
  753|         "population_meta": meta,
  754|         "matching": match_summary,
  755|         "analysis": analysis,
  756|         "verdict": analysis["verdict"],
  757|         "candidate_occupancy_note": (
  758|             "Occupancy requires ACTIVE_STATES AND non-null candidate_episode_id; "
  759|             "episode id increments on entry to active set and clears on exit — "
  760|             "distinct from crt_state label alone."
  761|         ),
  762|     }
  763|     evidence_path = out_dir / "H_017_EXPERIMENT_EVIDENCE_V1.json"
  764|     evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
  765| 
  766|     # compact cell table
  767|     rows = []
  768|     for fam in analysis["family_results"]:
  769|         for c in fam["cells"]:
  770|             rows.append(
  771|                 {
  772|                     "partition_id": c["partition_id"],
  773|                     "level_key": c["level_key"],
  774|                     "support": c["support"],
  775|                     "n_treatment": c["n_treatment"],
  776|                     "n_control": c["n_matched_control"],
  777|                     "delta_match": c.get("delta_match"),
  778|                     "p_perm": c.get("p_perm"),
  779|                     "bh_reject": c.get("bh_reject"),
  780|                     "walk_forward_stable": c.get("walk_forward_stable"),
  781|                     "calendar_spike": c.get("calendar_spike"),
  782|                     "crt_state_only": c.get("crt_state_only"),
  783|                 }
  784|             )
  785|     (out_dir / "cell_summary.json").write_text(
  786|         json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8"
  787|     )
  788| 
  789|     return evidence

### scripts.research.run_h_msip_001:write_critique  (scripts/research/run_h_msip_001.py:792-863)
  792| def write_critique(evidence: dict, out_dir: Path) -> Path:
  793|     v = evidence["verdict"]
  794|     analysis = evidence["analysis"]
  795|     n_ok = sum(f["n_ok_cells"] for f in analysis["family_results"])
  796|     n_ins = sum(f["n_insufficient"] for f in analysis["family_results"])
  797|     n_bh = sum(f["n_bh_reject"] for f in analysis["family_results"])
  798|     lines = [
  799|         f"# H-017 / H-MSIP-001 Critique",
  800|         "",
  801|         f"**Verdict:** `{v}`",
  802|         f"**Authority:** RESEARCH_ONLY — no CRT/MSIP/production authority granted.",
  803|         "",
  804|         "## Protocol fidelity",
  805|         "",
  806|         "- Partitions unchanged from pre-registration (no drop/merge).",
  807|         f"- Primary outcome R_h@h={PRIMARY_H}.",
  808|         f"- Permutations N={N_PERM} seed={PERM_SEED}.",
  809|         f"- Support threshold n≥{MIN_N}; insufficient cells reported as INSUFFICIENT_SUPPORT.",
  810|         "- Occupancy uses candidate_episode_id × ACTIVE_STATES (not state label alone).",
  811|         "",
  812|         "## Support census",
  813|         "",
  814|         f"- Support-OK cells: **{n_ok}**",
  815|         f"- INSUFFICIENT_SUPPORT cells: **{n_ins}**",
  816|         f"- BH reject (primary family FDR): **{n_bh}**",
  817|         "",
  818|         "## Population",
  819|         "",
  820|         f"- Eligible bars: {evidence['population_meta']['n_eligible']}",
  821|         f"- Active occupancy bars: {evidence['population_meta']['active_occupancy_bars']}",
  822|         f"- Matched treatments: {evidence['matching']['n_matched']} / "
  823|         f"{evidence['matching']['n_treatment']} (unmatched={evidence['matching']['n_unmatched']})",
  824|         "",
  825|         "## Interpretation",
  826|         "",
  827|     ]
  828|     if v == "RESEARCH_SUPPORTIVE":
  829|         lines.append(
  830|             "At least one pre-registered cell cleared support, permutation+BH, walk-forward, "
  831|             "calendar-spike, and CRT_STATE_ONLY guards on primary R_8. This is **research information "
  832|             "only** — not a promotion or fusion authority claim."
  833|         )
  834|     elif v == "RESEARCH_NOT_SUPPORTIVE":
  835|         lines.append(
  836|             "Support-OK cells existed but none cleared the full success conjunction on primary R_8. "
  837|             "Under the frozen null, MarketStateVector partitions do not demonstrate reproducible "
  838|             "incremental forward-return separation during CRT occupancy beyond matched controls "
  839|             "after multiple-testing and OOS guards."
  840|         )
  841|     elif v == "INCONCLUSIVE_INSUFFICIENT_SUPPORT":
  842|         lines.append(
  843|             "No cell met n≥80 on both treatment and matched control. Result is power/support limited, "
  844|             "not a decisive null on the scientific claim."
  845|         )
  846|     else:
  847|         lines.append("Protocol failure or unclassified — see evidence.")
  848| 
  849|     lines += [
  850|         "",
  851|         "## Explicit non-claims",
  852|         "",
  853|         "- No threshold tuning",
  854|         "- No CRT migration / G-MIG-01",
  855|         "- No MSIP shadow trading authority",
  856|         "- No production cutover",
  857|         "",
  858|         f"Generated: {evidence['generated_at_utc']}",
  859|         "",
  860|     ]
  861|     path = out_dir / "H_017_CRITIQUE.md"
  862|     path.write_text("\n".join(lines), encoding="utf-8")
  863|     return path

### scripts.research.run_h_msip_001:write_decision_ledger  (scripts/research/run_h_msip_001.py:866-903)
  866| def write_decision_ledger(evidence: dict, out_dir: Path) -> Path:
  867|     entry = {
  868|         "schema_id": "RESEARCH_DECISION_LEDGER_ENTRY_V1",
  869|         "id": "DLE-H017-001",
  870|         "registry_id": REGISTRY_ID,
  871|         "program_alias": PROGRAM_ALIAS,
  872|         "timestamp_utc": evidence["generated_at_utc"],
  873|         "task_class": "EXPLORATORY_RESEARCH",
  874|         "authority": "RESEARCH_ONLY",
  875|         "verdict": evidence["verdict"],
  876|         "hypothesis_status_recommended": (
  877|             "validated"
  878|             if evidence["verdict"] == "RESEARCH_SUPPORTIVE"
  879|             else (
  880|                 "open"
  881|                 if evidence["verdict"] == "INCONCLUSIVE_INSUFFICIENT_SUPPORT"
  882|                 else "falsified"
  883|             )
  884|         ),
  885|         "grants": {
  886|             "crt_behavior_change": False,
  887|             "msip_shadow_authority_change": False,
  888|             "threshold_tuning": False,
  889|             "migration": False,
  890|             "production": False,
  891|         },
  892|         "evidence_ref": str(out_dir / "H_017_EXPERIMENT_EVIDENCE_V1.json"),
  893|         "critique_ref": str(out_dir / "H_017_CRITIQUE.md"),
  894|         "stop_boundary": "OWNER_REVIEW",
  895|     }
  896|     path = out_dir / "H_017_DECISION_LEDGER_ENTRY.json"
  897|     path.write_text(json.dumps(entry, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  898|     # append to research decision ledger if present
  899|     ledger = _ROOT / "results" / "research" / "decision_ledger.jsonl"
  900|     ledger.parent.mkdir(parents=True, exist_ok=True)
  901|     with ledger.open("a", encoding="utf-8") as fh:
  902|         fh.write(json.dumps(entry, sort_keys=True) + "\n")
  903|     return path

### scripts.research.run_h_msip_001:update_findings_doc  (scripts/research/run_h_msip_001.py:949-996)
  949| def update_findings_doc(evidence: dict) -> None:
  950|     """Append a maintained findings note (not a full F-id unless supportive long-lived)."""
  951|     path = _ROOT / "docs" / "research-readiness" / "h-msip-001-run-findings.md"
  952|     v = evidence["verdict"]
  953|     body = f"""# H-MSIP-001 / H-017 Run Findings (maintained)
  954| 
  955| **Date:** {evidence['generated_at_utc'][:10]}  
  956| **Verdict:** `{v}`  
  957| **Authority:** RESEARCH_ONLY  
  958| 
  959| ## Population
  960| 
  961| - Corpus sha: `{evidence['population_meta']['corpus_sha256'][:16]}…`
  962| - Eligible bars: {evidence['population_meta']['n_eligible']}
  963| - Active occupancy bars: {evidence['population_meta']['active_occupancy_bars']}
  964| - Candidate episodes: {evidence['population_meta']['n_candidate_episodes']}
  965| - Matched: {evidence['matching']['n_matched']} / {evidence['matching']['n_treatment']} (unmatched {evidence['matching']['n_unmatched']})
  966| 
  967| ## Exclusion census
  968| 
  969| ```json
  970| {json.dumps(evidence['population_meta']['census'], indent=2, sort_keys=True)}
  971| ```
  972| 
  973| ## Primary result (R_h @ h=8)
  974| 
  975| See `results/research/h_msip_001/cell_summary.json` for every pre-registered cell including
  976| `INSUFFICIENT_SUPPORT`.
  977| 
  978| ## Verdict meaning
  979| 
  980| | Class | Meaning |
  981| |-------|---------|
  982| | RESEARCH_SUPPORTIVE | ≥1 cell cleared full success conjunction — research info only |
  983| | RESEARCH_NOT_SUPPORTIVE | Support-OK cells exist; none cleared full conjunction |
  984| | INCONCLUSIVE_INSUFFICIENT_SUPPORT | No cell met n≥80 |
  985| 
  986| ## Non-authority
  987| 
  988| CRT behavior, MSIP trading authority, thresholds, migration, production: **unchanged / not granted**.
  989| 
  990| ## Artifacts
  991| 
  992| - Evidence: `results/research/h_msip_001/H_017_EXPERIMENT_EVIDENCE_V1.json`
  993| - Critique: `results/research/h_msip_001/H_017_CRITIQUE.md`
  994| - Decision ledger: `results/research/h_msip_001/H_017_DECISION_LEDGER_ENTRY.json`
  995| """
  996|     path.write_text(body, encoding="utf-8")

### scripts.research.run_h_msip_001:update_hypothesis_seed_status  (scripts/research/run_h_msip_001.py:906-946)
  906| def update_hypothesis_seed_status(verdict: str) -> None:
  907|     """Append status note via re-seed: update H-017 notes/status in seed then dump.
  908| 
  909|     Map verdict → registry status without inventing promotion authority.
  910|     """
  911|     # Status mapping per authorization REQUIRED_RESULT_CLASSIFICATION
  912|     if verdict == "RESEARCH_SUPPORTIVE":
  913|         status = "validated"  # research validated only
  914|     elif verdict == "RESEARCH_NOT_SUPPORTIVE":
  915|         status = "falsified"
  916|     elif verdict == "INCONCLUSIVE_INSUFFICIENT_SUPPORT":
  917|         status = "open"
  918|     else:
  919|         status = "open"
  920| 
  921|     seed_path = _ROOT / "scripts" / "governance" / "seed_hypothesis_registry.py"
  922|     text = seed_path.read_text(encoding="utf-8")
  923|     # lightweight: append a status flip via running python that patches build_records result
  924|     # Prefer post-hoc append to JSONL after seed dump with updated status field
  925|     from governance.hypothesis_registry import HypothesisRegistry
  926| 
  927|     reg_path = _ROOT / "data" / "hypothesis_registry.jsonl"
  928|     # reseed first to ensure H-017 exists
  929|     subprocess.run([sys.executable, str(seed_path)], cwd=_ROOT, check=True)
  930|     reg = HypothesisRegistry(reg_path)
  931|     reg.load()
  932|     rec = dict(reg.get("H-017"))
  933|     rec["status"] = status
  934|     rec["last_validated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
  935|     rec["notes"] = (
  936|         rec.get("notes", "")
  937|         + f" | RUN complete verdict={verdict}; status→{status}; RESEARCH_ONLY."
  938|     )
  939|     # rewrite all records with updated H-017
  940|     all_recs = []
  941|     for r in reg.records:
  942|         if r["id"] == "H-017":
  943|             all_recs.append(rec)
  944|         else:
  945|             all_recs.append(r)
  946|     HypothesisRegistry.dump(reg_path, all_recs)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.run_h_msip_001:_git_meta  scripts/research/run_h_msip_001.py:77  `def _git_meta(root: Path) -> dict[str, Any]:`
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- governance.hypothesis_registry:HypothesisRegistry.__init__  src/governance/hypothesis_registry.py:47  `def __init__(self, path: "Path | str | None" = None) -> None:`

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


============================== PACKET D-0547 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0547 (tier D) - root scripts.research.run_h_msip_001:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_panel -> _git_meta -> _block_key -> _parse_ts -> match_controls -> analyze -> _get_partition_value
- Called from: scripts.research.run_h_msip_001:write_artifacts

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_h_msip_001:main  (scripts/research/run_h_msip_001.py:999-1036)
  999| def main() -> int:
 1000|     out_dir = _ROOT / "results" / "research" / "h_msip_001"
 1001|     print("Building panel (FeaturePipeline + CRT co-run + MSV)...", flush=True)
 1002|     bars, meta, _ohlcv = build_panel()
 1003|     print(f"Eligible bars: {len(bars)}; occupancy={meta['active_occupancy_bars']}", flush=True)
 1004|     print("Matching controls...", flush=True)
 1005|     match_info = match_controls(bars)
 1006|     print(
 1007|         f"Matched {match_info['n_matched']}/{match_info['n_treatment']} "
 1008|         f"unmatched={match_info['n_unmatched']}",
 1009|         flush=True,
 1010|     )
 1011|     print("Analyzing partitions (permutations)...", flush=True)
 1012|     analysis = analyze(bars, match_info)
 1013|     print(f"Verdict: {analysis['verdict']}", flush=True)
 1014|     evidence = write_artifacts(bars, meta, match_info, analysis, out_dir)
 1015|     write_critique(evidence, out_dir)
 1016|     write_decision_ledger(evidence, out_dir)
 1017|     update_findings_doc(evidence)
 1018|     try:
 1019|         update_hypothesis_seed_status(analysis["verdict"])
 1020|     except Exception as exc:
 1021|         print(f"WARN: hypothesis status update failed: {exc}", flush=True)
 1022|     # status file
 1023|     (out_dir / "RUN_STATUS.json").write_text(
 1024|         json.dumps(
 1025|             {
 1026|                 "H-017_STATUS": "COMPLETE_AWAITING_OWNER_REVIEW",
 1027|                 "verdict": analysis["verdict"],
 1028|                 "STOP_BOUNDARY": "OWNER_REVIEW",
 1029|             },
 1030|             indent=2,
 1031|         )
 1032|         + "\n",
 1033|         encoding="utf-8",
 1034|     )
 1035|     print(json.dumps({"out_dir": str(out_dir), "verdict": analysis["verdict"]}, indent=2))
 1036|     return 0

### scripts.research.run_h_msip_001:build_panel  (scripts/research/run_h_msip_001.py:174-377)
  174| def build_panel() -> tuple[list[BarRec], dict[str, Any], dict[str, Any]]:
  175|     corpus = _ROOT / CORPUS_REL
  176|     sha = _sha256_file(corpus)
  177|     if sha != CORPUS_SHA:
  178|         raise SystemExit(f"corpus sha mismatch: {sha} != {CORPUS_SHA}")
  179| 
  180|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  181|     df = _corpus_load(corpus, sequence_check=False).frame()
  182|     df.columns = [c.lower() for c in df.columns]
  183|     if "timestamp" not in df.columns:
  184|         df = df.rename(columns={df.columns[0]: "timestamp"})
  185|     n_raw = len(df)
  186|     opens = df["open"].astype(float).values
  187|     highs = df["high"].astype(float).values
  188|     lows = df["low"].astype(float).values
  189|     closes = df["close"].astype(float).values
  190|     volumes = df["volume"].astype(float).values if "volume" in df.columns else np.zeros(n_raw)
  191|     timestamps = df["timestamp"].astype(str).values
  192| 
  193|     # Feature pipeline (WHAT)
  194|     pipe = FeaturePipeline(df.copy())
  195|     enriched, _ = pipe.run()
  196|     enriched = enriched.copy()
  197|     enriched["_ts_str"] = enriched["timestamp"].astype(str)
  198|     feat_by_ts = {str(r["_ts_str"]): r for _, r in enriched.iterrows()}
  199| 
  200|     # CRT co-run
  201|     crt_cfg: CRTConfig = get_prod_config("XAUUSD")
  202|     engine = CRTEngine.from_production(crt_cfg)
  203|     htf = HTFBuilder(HTF_CANDLES, "XAUUSD")
  204|     _prev_htf = ""
  205|     _htf_remaining = HTF_CANDLES
  206|     initialised = False
  207|     warmup_done = False
  208| 
  209|     crt_state = [""] * n_raw
  210|     episode_ids: list[int | None] = [None] * n_raw
  211|     ep_counter = 0
  212|     cur_ep: int | None = None
  213| 
  214|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  215|     _bar_frame = BarFeatureFrame.from_ohlcv_df(df)
  216|     for i in range(n_raw):
  217|         ts = timestamps[i]
  218|         try:
  219|             ts_dt = pd.Timestamp(ts).to_pydatetime()
  220|         except Exception:
  221|             ts_dt = timestamps[i]
  222|         candle = Candle(
  223|             timestamp=ts_dt,
  224|             open=float(opens[i]),
  225|             high=float(highs[i]),
  226|             low=float(lows[i]),
  227|             close=float(closes[i]),
  228|             volume=float(volumes[i]),
  229|             index=i,
  230|         )
  231|         htf.push(candle)
  232|         if htf.current_htf_id != _prev_htf:
  233|             _prev_htf = htf.current_htf_id
  234|             _htf_remaining = HTF_CANDLES - 1
  235|         else:
  236|             _htf_remaining = max(0, _htf_remaining - 1)
  237|         engine.state.htf_remaining_candles = _htf_remaining
  238| 
  239|         if not warmup_done:
  240|             if i + 1 < WARMUP:
  241|                 crt_state[i] = "WARMUP"
  242|                 continue
  243|             warmup_done = True
  244| 
  245|         if not initialised:
  246|             seeds = htf.seed_candles()
  247|             if seeds:
  248|                 engine.initialise_range(seeds, htf.current_htf_id, session="UNKNOWN")
  249|                 initialised = True
  250|             else:
  251|                 crt_state[i] = "UNINIT"
  252|                 continue
  253| 
  254|         engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  255|         name = engine.state.current_state.name
  256|         crt_state[i] = name
  257|         if name in ACTIVE_STATES:
  258|             if cur_ep is None:
  259|                 ep_counter += 1
  260|                 cur_ep = ep_counter
  261|             episode_ids[i] = cur_ep
  262|         else:
  263|             cur_ep = None
  264|             episode_ids[i] = None
  265| 
  266|     # MSIP config
  267|     section = default_experimental_section(config_id="msip_shadow_h017_v1")
  268|     mcfg = load_msip_shadow_config({"msip_shadow": section})
  269|     assert mcfg.enabled
  270|     prov = ProvenanceContext(
  271|         config_id=mcfg.config_id,
  272|         config_sha256=mcfg.config_sha256,
  273|         repository_commit=_git_meta(_ROOT).get("repository_commit"),
  274|         corpus_path=CORPUS_REL,
  275|         corpus_sha256=sha,
  276|         feature_schema_hash=SCHEMA_HASH,
  277|         feature_order_hash=FEATURE_ORDER_HASH,
  278|     )
  279| 
  280|     census = defaultdict(int)
  281|     bars: list[BarRec] = []
  282| 
  283|     for i in range(n_raw):
  284|         ts = str(timestamps[i])
  285|         # exclusions (mutually exclusive priority order)
  286|         if i + MAX_H >= n_raw:
  287|             census["excl_no_forward_horizon"] += 1
  288|             continue
  289|         st = crt_state[i]
  290|         if st in ("WARMUP", "UNINIT", ""):
  291|             census["excl_crt_not_observed"] += 1
  292|             continue
  293|         row = feat_by_ts.get(ts)
  294|         if row is None:
  295|             census["excl_no_complete_msv_features"] += 1
  296|             continue
  297|         crt_obs = observe_crt_state(
  298|             {
  299|                 "crt_state": st,
  300|                 "observed": True,
  301|                 "bar_index": i,
  302|             }
  303|         )
  304|         vec = build_market_state(
  305|             row.to_dict(),
  306|             mcfg,
  307|             prov,
  308|             crt_obs=crt_obs,
  309|             symbol="XAUUSD",
  310|             timeframe="M15",
  311|             bar_timestamp=ts,
  312|             bar_index=i,
  313|         )
  314|         if vec is None or vec.status != "COMPLETE":
  315|             census["excl_msv_not_complete"] += 1
  316|             continue
  317| 
  318|         # inject episode into dims provenance-adjacent (observation only)
  319|         dims = dict(vec.dimensions)
  320|         dims["crt_phase_observation"] = {
  321|             **dims.get("crt_phase_observation", {}),
  322|             "crt_state": st,
  323|             "observed": True,
  324|             "candidate_episode_id": episode_ids[i],
  325|             "occupancy_active": bool(episode_ids[i] is not None and st in ACTIVE_STATES),
  326|         }
  327|         r8 = float(closes[i + PRIMARY_H] / closes[i] - 1.0)
  328|         block = _block_key(dims)
  329|         if block is None:
  330|             census["excl_block_keys_missing"] += 1
  331|             continue
  332| 
  333|         census["eligible"] += 1
  334|         bars.append(
  335|             BarRec(
  336|                 bar_index=i,
  337|                 timestamp=ts,
  338|                 ts=_parse_ts(ts),
  339|                 close=float(closes[i]),
  340|                 open=float(opens[i]),
  341|                 high=float(highs[i]),
  342|                 low=float(lows[i]),
  343|                 crt_state=st,
  344|                 candidate_episode_id=episode_ids[i],
  345|                 occupancy_active=bool(episode_ids[i] is not None and st in ACTIVE_STATES),
  346|                 msv_status="COMPLETE",
  347|                 dims=dims,
  348|                 block=block,
  349|                 r8=r8,
  350|                 fold=-1,
  351|             )
  352|         )
  353| 
  354|     # assign 4 calendar folds by eligible bar order (equal count)
  355|     n_el = len(bars)
  356|     fold_size = max(1, n_el // N_FOLDS)
  357|     for j, b in enumerate(bars):
  358|         f = min(N_FOLDS - 1, j // fold_size)
  359|         b.fold = int(f)
  360| 
  361|     meta = {
  362|         "n_raw_bars": n_raw,
  363|         "n_enriched_pipeline": int(len(enriched)),
  364|         "n_eligible": n_el,
  365|         "census": dict(census),
  366|         "corpus_sha256": sha,
  367|         "msip_config_id": mcfg.config_id,
  368|         "msip_config_sha256": mcfg.config_sha256,
  369|         "feature_schema_hash": SCHEMA_HASH,
  370|         "feature_order_hash": FEATURE_ORDER_HASH,
  371|         "crt_config_source": "get_prod_config('XAUUSD') / ACTIVE_VERSION",
  372|         "crt_observation_source": "CRTEngine.process_candle after HTFBuilder+initialise_range (read-only)",
  373|         "n_candidate_episodes": ep_counter,
  374|         "active_occupancy_bars": sum(1 for b in bars if b.occupancy_active),
  375|         "range_bars": sum(1 for b in bars if b.crt_state == "RANGE"),
  376|     }
  377|     return bars, meta, {"opens": opens, "highs": highs, "lows": lows, "closes": closes}

### scripts.research.run_h_msip_001:_git_meta  (scripts/research/run_h_msip_001.py:77-90)
   77| def _git_meta(root: Path) -> dict[str, Any]:
   78|     commit = None
   79|     dirty = None
   80|     try:
   81|         commit = subprocess.check_output(
   82|             ["git", "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL
   83|         ).strip()
   84|         st = subprocess.check_output(
   85|             ["git", "status", "--porcelain"], cwd=root, text=True, stderr=subprocess.DEVNULL
   86|         )
   87|         dirty = bool(st.strip())
   88|     except Exception:
   89|         pass
   90|     return {"repository_commit": commit, "dirty_worktree": dirty}

### scripts.research.run_h_msip_001:_block_key  (scripts/research/run_h_msip_001.py:143-152)
  143| def _block_key(dims: dict) -> tuple | None:
  144|     try:
  145|         s = dims["session_state"]["session"]
  146|         v = dims["volatility_state"]["volatility_regime"]
  147|         t = dims["trend_state"]["trend_bias"]
  148|         if s is None or v is None or t is None:
  149|             return None
  150|         return (int(s), int(v), int(t))
  151|     except Exception:
  152|         return None

### scripts.research.run_h_msip_001:match_controls  (scripts/research/run_h_msip_001.py:380-428)
  380| def match_controls(bars: list[BarRec]) -> dict[str, Any]:
  381|     """Exact block match + nearest bar index within MATCH_MAX_DIST for RANGE controls."""
  382|     range_by_block: dict[tuple, list[BarRec]] = defaultdict(list)
  383|     for b in bars:
  384|         if b.crt_state == "RANGE" and b.block is not None:
  385|             range_by_block[b.block].append(b)
  386|     for blk in range_by_block:
  387|         range_by_block[blk].sort(key=lambda x: x.bar_index)
  388| 
  389|     # treatment bars = occupancy active (episode + active state)
  390|     treatments = [b for b in bars if b.occupancy_active]
  391|     matches: dict[int, int] = {}  # treatment bar_index -> control bar_index
  392|     unmatched = 0
  393|     dist_hist: list[int] = []
  394| 
  395|     for t in treatments:
  396|         pool = range_by_block.get(t.block or (), [])
  397|         if not pool:
  398|             unmatched += 1
  399|             continue
  400|         # binary search nearest
  401|         idxs = [p.bar_index for p in pool]
  402|         pos = np.searchsorted(idxs, t.bar_index)
  403|         candidates = []
  404|         if pos < len(pool):
  405|             candidates.append(pool[pos])
  406|         if pos > 0:
  407|             candidates.append(pool[pos - 1])
  408|         best = None
  409|         best_d = None
  410|         for c in candidates:
  411|             d = abs(c.bar_index - t.bar_index)
  412|             if d <= MATCH_MAX_DIST and (best_d is None or d < best_d):
  413|                 best = c
  414|                 best_d = d
  415|         if best is None:
  416|             unmatched += 1
  417|             continue
  418|         matches[t.bar_index] = best.bar_index
  419|         dist_hist.append(int(best_d))
  420| 
  421|     return {
  422|         "n_treatment": len(treatments),
  423|         "n_matched": len(matches),
  424|         "n_unmatched": unmatched,
  425|         "match_distance_mean": float(np.mean(dist_hist)) if dist_hist else None,
  426|         "match_distance_p95": float(np.percentile(dist_hist, 95)) if dist_hist else None,
  427|         "matches": matches,
  428|     }

### scripts.research.run_h_msip_001:analyze  (scripts/research/run_h_msip_001.py:431-704)
  431| def analyze(bars: list[BarRec], match_info: dict) -> dict[str, Any]:
  432|     by_idx = {b.bar_index: b for b in bars}
  433|     matches: dict[int, int] = match_info["matches"]
  434|     treatments = [b for b in bars if b.occupancy_active and b.bar_index in matches]
  435| 
  436|     rng = np.random.default_rng(PERM_SEED)
  437|     family_results = []
  438| 
  439|     for part in PARTITIONS:
  440|         levels = part["levels"]
  441|         level_stats = []
  442|         pvals = []
  443|         for level in levels:
  444|             # treatment subset for this level
  445|             t_idx = []
  446|             t_y = []
  447|             c_y = []
  448|             for b in treatments:
  449|                 pv = _get_partition_value(b.dims, part)
  450|                 if pv is None:
  451|                     continue
  452|                 if part["kind"] == "pair":
  453|                     ok = tuple(pv) == tuple(level)
  454|                 else:
  455|                     ok = int(pv) == int(level)
  456|                 if not ok:
  457|                     continue
  458|                 ctrl = by_idx.get(matches[b.bar_index])
  459|                 if ctrl is None or ctrl.r8 is None or b.r8 is None:
  460|                     continue
  461|                 t_idx.append(b.bar_index)
  462|                 t_y.append(b.r8)
  463|                 c_y.append(ctrl.r8)
  464| 
  465|             n_t, n_c = len(t_y), len(c_y)
  466|             support_ok = n_t >= MIN_N and n_c >= MIN_N
  467|             cell: dict[str, Any] = {
  468|                 "partition_id": part["id"],
  469|                 "level": level if not isinstance(level, tuple) else list(level),
  470|                 "level_key": _level_key(level),
  471|                 "n_treatment": n_t,
  472|                 "n_matched_control": n_c,
  473|                 "support": "OK" if support_ok else "INSUFFICIENT_SUPPORT",
  474|             }
  475|             if not support_ok:
  476|                 cell.update(
  477|                     {
  478|                         "delta_match": None,
  479|                         "p_perm": None,
  480|                         "bh_reject": False,
  481|                         "walk_forward": None,
  482|                         "calendar_spike": None,
  483|                         "crt_state_only": None,
  484|                     }
  485|                 )
  486|                 level_stats.append(cell)
  487|                 pvals.append(1.0)
  488|                 continue
  489| 
  490|             t_y_a = np.asarray(t_y, dtype=float)
  491|             c_y_a = np.asarray(c_y, dtype=float)
  492|             delta = float(t_y_a.mean() - c_y_a.mean())
  493|             # SE of difference (independent approx)
  494|             se = float(
  495|                 math.sqrt(t_y_a.var(ddof=1) / n_t + c_y_a.var(ddof=1) / n_c)
  496|             ) if n_t > 1 and n_c > 1 else float("nan")
  497| 
  498|             # permutation within blocks: shuffle treatment labels among active-matched bars in same block
  499|             # Build block-grouped treatment pool for this partition's assigned labels
  500|             # Protocol: within active-candidate universe, shuffle partition labels within blocks
  501|             active_matched = treatments
  502|             labels = []
  503|             outcomes = []
  504|             blocks = []
  505|             for b in active_matched:
  506|                 pv = _get_partition_value(b.dims, part)
  507|                 if pv is None or b.r8 is None:
  508|                     continue
  509|                 if part["kind"] == "pair":
  510|                     lab = tuple(pv)
  511|                 else:
  512|                     lab = int(pv)
  513|                 labels.append(lab)
  514|                 outcomes.append(b.r8)
  515|                 blocks.append(b.block)
  516| 
  517|             labels_a = np.array(labels, dtype=object)
  518|             outcomes_a = np.array(outcomes, dtype=float)
  519|             # normalize blocks to hashable tuples
  520|             blocks_t = [tuple(b) if not isinstance(b, tuple) else b for b in blocks]
  521|             blocks_a = np.array(blocks_t, dtype=object)
  522|             target_level = tuple(level) if part["kind"] == "pair" else int(level)
  523| 
  524|             def _delta_for_labels(labs: np.ndarray) -> float:
  525|                 mask = np.array(
  526|                     [
  527|                         (lab == target_level)
  528|                         if not isinstance(lab, (list, np.ndarray))
  529|                         else tuple(lab) == target_level
  530|                         for lab in labs
  531|                     ],
  532|                     dtype=bool,
  533|                 )
  534|                 if mask.sum() < 2 or (~mask).sum() < 2:
  535|                     return 0.0
  536|                 return float(outcomes_a[mask].mean() - outcomes_a[~mask].mean())
  537| 
  538|             real_assoc = _delta_for_labels(labels_a)
  539|             nulls = np.empty(N_PERM, dtype=float)
  540|             # group indices by block once
  541|             block_groups: dict[tuple, np.ndarray] = {}
  542|             for bi, blk in enumerate(blocks_t):
  543|                 block_groups.setdefault(blk, []).append(bi)
  544|             block_groups = {k: np.asarray(v, dtype=int) for k, v in block_groups.items()}
  545|             for p in range(N_PERM):
  546|                 labs_shuf = labels_a.copy()
  547|                 for idx in block_groups.values():
  548|                     if len(idx) > 1:
  549|                         labs_shuf[idx] = rng.permutation(labs_shuf[idx])
  550|                 nulls[p] = _delta_for_labels(labs_shuf)
  551|             # two-sided p
  552|             p_perm = float((np.abs(nulls) >= abs(real_assoc)).mean())
  553| 
  554|             # walk-forward folds (equal eligible-bar folds assigned on panel build)
  555|             fold_deltas: list[float | None] = []
  556|             for f in range(N_FOLDS):
  557|                 ty, cy = [], []
  558|                 for bi, y_t, y_c in zip(t_idx, t_y, c_y):
  559|                     if by_idx[bi].fold == f:
  560|                         ty.append(y_t)
  561|                         cy.append(y_c)
  562|                 if len(ty) >= 5 and len(cy) >= 5:
  563|                     fold_deltas.append(float(np.mean(ty) - np.mean(cy)))
  564|                 else:
  565|                     fold_deltas.append(None)
  566| 
  567|             sign_target = float(np.sign(delta)) if delta != 0 else 0.0
  568|             n_defined = sum(1 for d in fold_deltas if d is not None)
  569|             n_agree = sum(
  570|                 1
  571|                 for d in fold_deltas
  572|                 if d is not None and d != 0 and float(np.sign(d)) == sign_target
  573|             )
  574|             held_out = fold_deltas[-1] if fold_deltas else None
  575|             held_out_ok = (
  576|                 held_out is not None
  577|                 and held_out != 0
  578|                 and float(np.sign(held_out)) == sign_target
  579|             )
  580|             # pre-reg: sign stable in ≥3/4 folds AND held-out last fold
  581|             wf_stable = bool(n_defined >= 3 and n_agree >= 3 and held_out_ok)
  582| 
  583|             # calendar spike: month share of absolute contributions
  584|             month_contrib = defaultdict(float)
  585|             for bi, yt, yc in zip(t_idx, t_y, c_y):
  586|                 mkey = by_idx[bi].ts.strftime("%Y-%m")
  587|                 month_contrib[mkey] += abs(yt - yc)
  588|             total_c = sum(month_contrib.values()) or 1.0
  589|             max_share = max(month_contrib.values()) / total_c
  590|             calendar_spike = max_share > CALENDAR_SPIKE_MAX
  591| 
  592|             # CRT_STATE_ONLY guard: residual delta after stratifying by CRT state
  593|             # If within each CRT state, partition levels have no residual, fail
  594|             by_state = defaultdict(list)
  595|             for bi, yt, yc in zip(t_idx, t_y, c_y):
  596|                 by_state[by_idx[bi].crt_state].append((yt, yc))
  597|             residual_exists = False
  598|             for st, pairs in by_state.items():
  599|                 if len(pairs) < 20:
  600|                     continue
  601|                 d = float(np.mean([p[0] for p in pairs]) - np.mean([p[1] for p in pairs]))
  602|                 # residual vs overall: if any state-specific delta has same sign and |d|>0.25*|delta|
  603|                 if delta != 0 and abs(d) > 0.25 * abs(delta) and np.sign(d) == np.sign(delta):
  604|                     residual_exists = True
  605|             # stronger: recompute within-state partition association
  606|             residual_assoc = False
  607|             for st in ACTIVE_STATES:
  608|                 st_bars = [b for b in treatments if b.crt_state == st]
  609|                 if len(st_bars) < MIN_N:
  610|                     continue
  611|                 y_l, y_o = [], []
  612|                 for b in st_bars:
  613|                     pv = _get_partition_value(b.dims, part)
  614|                     if pv is None or b.r8 is None:
  615|                         continue
  616|                     lab = tuple(pv) if part["kind"] == "pair" else int(pv)
  617|                     if lab == target_level:
  618|                         y_l.append(b.r8)
  619|                     else:
  620|                         y_o.append(b.r8)
  621|                 if len(y_l) >= 20 and len(y_o) >= 20:
  622|                     d_in = float(np.mean(y_l) - np.mean(y_o))
  623|                     if abs(d_in) > 1e-12:
  624|                         residual_assoc = True
  625|             crt_state_only = not residual_assoc
  626| 
  627|             cell.update(
  628|                 {
  629|                     "delta_match": delta,
  630|                     "se_delta": se,
  631|                     "mean_r8_treatment": float(t_y_a.mean()),
  632|                     "mean_r8_control": float(c_y_a.mean()),
  633|                     "assoc_within_active": real_assoc,
  634|                     "p_perm": p_perm,
  635|                     "fold_deltas": fold_deltas,
  636|                     "walk_forward_stable": bool(wf_stable),
  637|                     "held_out_last_fold_delta": fold_deltas[-1] if fold_deltas else None,
  638|                     "calendar_max_month_share": float(max_share),
  639|                     "calendar_spike": bool(calendar_spike),
  640|                     "crt_state_only": bool(crt_state_only),
  641|                     "bh_reject": False,  # filled later
  642|                 }
  643|             )
  644|             level_stats.append(cell)
  645|             pvals.append(p_perm)
  646| 
  647|         # BH within family among support-OK cells only
  648|         ok_idx = [i for i, c in enumerate(level_stats) if c["support"] == "OK"]
  649|         ok_p = [pvals[i] for i in ok_idx]
  650|         rejects = _bh(ok_p, BH_Q) if ok_p else []
  651|         for j, i in enumerate(ok_idx):
  652|             level_stats[i]["bh_reject"] = bool(rejects[j]) if j < len(rejects) else False
  653| 
  654|         family_results.append(
  655|             {
  656|                 "partition_id": part["id"],
  657|                 "cells": level_stats,
  658|                 "n_ok_cells": sum(1 for c in level_stats if c["support"] == "OK"),
  659|                 "n_insufficient": sum(1 for c in level_stats if c["support"] != "OK"),
  660|                 "n_bh_reject": sum(1 for c in level_stats if c.get("bh_reject")),
  661|             }
  662|         )
  663| 
  664|     # global POSTHOC guard: no continuous cutpoints introduced in this run
  665|     posthoc_guard = {
  666|         "result": "PASS",
  667|         "note": "Harness used only pre-registered discrete partition fields/levels; no adaptive cutpoints",
  668|     }
  669| 
  670|     # decision classification
  671|     any_supportive = False
  672|     any_ok = False
  673|     for fam in family_results:
  674|         for c in fam["cells"]:
  675|             if c["support"] != "OK":
  676|                 continue
  677|             any_ok = True
  678|             if (
  679|                 c.get("bh_reject")
  680|                 and c.get("walk_forward_stable")
  681|                 and not c.get("calendar_spike")
  682|                 and not c.get("crt_state_only")
  683|                 and c.get("p_perm") is not None
  684|                 and c["p_perm"] <= 0.05
  685|             ):
  686|                 any_supportive = True
  687| 
  688|     if not any_ok:
  689|         verdict = "INCONCLUSIVE_INSUFFICIENT_SUPPORT"
  690|     elif any_supportive:
  691|         verdict = "RESEARCH_SUPPORTIVE"
  692|     else:
  693|         verdict = "RESEARCH_NOT_SUPPORTIVE"
  694| 
  695|     return {
  696|         "family_results": family_results,
  697|         "posthoc_guard": posthoc_guard,
  698|         "verdict": verdict,
  699|         "primary_outcome": f"R_h@h={PRIMARY_H}",
  700|         "min_n": MIN_N,
  701|         "n_perm": N_PERM,
  702|         "perm_seed": PERM_SEED,
  703|         "bh_q": BH_Q,
  704|     }

### scripts.research.run_h_msip_001:_get_partition_value  (scripts/research/run_h_msip_001.py:124-140)
  124| def _get_partition_value(dims: dict, part: dict) -> Any | None:
  125|     try:
  126|         if part["kind"] == "single":
  127|             d, f = part["field"]
  128|             v = dims.get(d, {}).get(f)
  129|             if v is None:
  130|                 return None
  131|             return int(v) if not isinstance(v, (list, tuple)) else v
  132|         vals = []
  133|         for d, f in part["fields"]:
  134|             v = dims.get(d, {}).get(f)
  135|             if v is None:
  136|                 return None
  137|             vals.append(int(v))
  138|         return tuple(vals)
  139|     except Exception:
  140|         return None
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.run_h_msip_001:write_artifacts  scripts/research/run_h_msip_001.py:707  `def write_artifacts(`
- scripts.research.run_h_msip_001:write_critique  scripts/research/run_h_msip_001.py:792  `def write_critique(evidence: dict, out_dir: Path) -> Path:`
- scripts.research.run_h_msip_001:write_decision_ledger  scripts/research/run_h_msip_001.py:866  `def write_decision_ledger(evidence: dict, out_dir: Path) -> Path:`
- scripts.research.run_h_msip_001:update_findings_doc  scripts/research/run_h_msip_001.py:949  `def update_findings_doc(evidence: dict) -> None:`  - Append a maintained findings note (not a full F-id unless supportive long-lived).
- scripts.research.run_h_msip_001:update_hypothesis_seed_status  scripts/research/run_h_msip_001.py:906  `def update_hypothesis_seed_status(verdict: str) -> None:`  - Append status note via re-seed: update H-017 notes/status in seed then dump.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_config  src/config_layer/production_config.py:272  `def get_prod_config(instrument: str) -> CRTConfig:`  - Build the production CRTConfig for the given instrument.
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- msip.interpretation_config:default_experimental_section  src/msip/interpretation_config.py:291  `def default_experimental_section(`  - Build a minimal experimental msip_shadow section (not production CRT config).
- msip.interpretation_config:load_msip_shadow_config  src/msip/interpretation_config.py:229  `def load_msip_shadow_config(prod_cfg: Mapping[str, Any]) -> MsipShadowConfig | Disabled:`  - Load msip_shadow from a production-like config dict.
TRIVIAL (omitted, <= 4 lines): _parse_ts

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_production[2], ?.push[6], config_layer.crt_engine_v2.Candle, msip.shadow_emitter.ProvenanceContext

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

