EPIC-86 TIER D batch 52 (wave D1): 12 flows, ~1388 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0517 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0517 (tier D) - root scripts.research.qualify_cross_sectional:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _print_table
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-032: Cross-sectional dispersion (relative-value, market-neutral) on crypto majors is NOT monetizable net of costs

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_cross_sectional:main  (scripts/research/qualify_cross_sectional.py:66-127)
   66| def main(argv: list[str] | None = None) -> int:
   67|     parser = argparse.ArgumentParser(
   68|         prog="qualify_cross_sectional",
   69|         description="Program 5: cross-sectional relative-value (dispersion) qualification")
   70|     parser.add_argument("--out", default="results/research")
   71|     parser.add_argument("--config", default=CONFIG)
   72|     args = parser.parse_args(argv)
   73| 
   74|     raw = json.loads(Path(args.config).read_text(encoding="utf-8"))
   75|     cfg = ResearchConfig.from_file(args.config)
   76|     xs = raw["cross_sectional"]
   77|     instruments = list(cfg.instruments)
   78| 
   79|     csv_map = _csv_map(cfg, instruments)
   80|     missing = sorted(set(instruments) - set(csv_map))
   81|     if missing:
   82|         raise SystemExit(f"Missing data for {missing} (pattern {cfg.pattern} in {cfg.data_dir})")
   83| 
   84|     panel = load_panel(csv_map)
   85|     interpreters = [Interpreter(i["name"], i["kind"], int(i["L"]), int(i["H"]))
   86|                     for i in xs["interpreters"]]
   87|     qcfg = XSQualConfig(
   88|         k=int(xs["k"]),
   89|         min_samples=cfg.q_min_samples,
   90|         expectancy_min=cfg.q_expectancy_min,
   91|         pf_min=cfg.q_pf_min,
   92|         oos_split=cfg.q_oos_split,
   93|         oos_retention_min=cfg.q_oos_retention_min,
   94|         n_permutations=cfg.q_n_permutations,
   95|         significance_alpha=cfg.q_significance_alpha,
   96|         round_trip_bps=cfg.round_trip_bps,
   97|         warmup=cfg.warmup,
   98|     )
   99| 
  100|     result = qualify(panel, interpreters, qcfg)
  101| 
  102|     # Deterministic body — NO wall-clock; safe to byte-compare across runs.
  103|     report = {
  104|         "program": "program-5-cross-sectional",
  105|         "cross_sectional_version": CROSS_SECTIONAL_VERSION,
  106|         "config_path": args.config,
  107|         "config_sha256": cfg.sha256(),
  108|         **provenance_block(cfg.exit_model, cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  109|         **result,
  110|     }
  111| 
  112|     out_dir = Path(args.out)
  113|     out_dir.mkdir(parents=True, exist_ok=True)
  114|     (out_dir / "cross_sectional_report.json").write_text(
  115|         json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
  116|     manifest = {
  117|         "generated_at": datetime.now(timezone.utc).isoformat(),
  118|         "git_commit": _git_commit(),
  119|         "config_sha256": cfg.sha256(),
  120|         "n_rebalances_total": result["n_rebalances_total"],
  121|     }
  122|     (out_dir / "cross_sectional_manifest.json").write_text(
  123|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  124| 
  125|     _print_table(report)
  126|     safe_print(f"\n-> {out_dir / 'cross_sectional_report.json'}")
  127|     return 0

### scripts.research.qualify_cross_sectional:_print_table  (scripts/research/qualify_cross_sectional.py:50-63)
   50| def _print_table(report: dict) -> None:
   51|     safe_print("\nQUALIFY-CROSS-SECTIONAL — dispersion (6 crypto majors, "
   52|                "intrabar close-to-close, 12bps; alpha=%.2f)\n" % report["alpha"])
   53|     header = (f"| {'Interpreter':14s} | {'kind':9s} | {'L':>5s} | {'H':>4s} | {'n':>6s} | "
   54|               f"{'E(net)':>10s} | {'PF':>7s} | {'win_ctrl':19s} | {'p':>7s} | {'Verdict':11s} |")
   55|     safe_print(header)
   56|     safe_print("|" + "-" * (len(header) - 2) + "|")
   57|     for name in sorted(report["interpreters"]):
   58|         r = report["interpreters"][name]
   59|         safe_print(
   60|             f"| {name:14s} | {r['kind']:9s} | {r['L']:5d} | {r['H']:4d} | {r['n']:6d} | "
   61|             f"{r['expectancy']:+10.6f} | {r['profit_factor']:7.3f} | {r['winning_control']:19s} | "
   62|             f"{r['p_value']:7.4f} | {r['verdict']:11s} |")
   63|     safe_print(f"\nPROMOTE: {report['promoted'] or 'none'}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualify_matrix:csv_map  src/research/qualify_matrix.py:28  `def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:`  - {instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
- research.cross_sectional:load_panel  src/research/cross_sectional.py:102  `def load_panel(csv_map: dict[str, str], perp_dir: str | None = None) -> Panel:`  - Inner-join the given symbols' M15 closes on common timestamps (fail-fast on empties).
- research.cross_sectional:qualify  src/research/cross_sectional.py:487  `def qualify(panel: Panel, interpreters: list[Interpreter], qcfg: XSQualConfig) -> dict:`  - Run the full cohort: gates 1–6 per interpreter, then cohort BH (gate 7), then finalize.
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_file[3], ?.sha256[2], research.cross_sectional.Interpreter, research.cross_sectional.XSQualConfig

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


============================== PACKET D-0518 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0518 (tier D) - root scripts.research.qualify_fx_metals:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_family -> _print_table
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-035: The entry-information null generalizes from crypto to FX majors — first non-crypto asset-class test

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_fx_metals:main  (scripts/research/qualify_fx_metals.py:155-206)
  155| def main(argv: list[str] | None = None) -> int:
  156|     parser = argparse.ArgumentParser(
  157|         prog="qualify_fx_metals",
  158|         description="Cross-instrument M4 qualification of the existing hypothesis pool (FX majors)")
  159|     parser.add_argument("--out", default="results/research/qualification_fx_metals")
  160|     args = parser.parse_args(argv)
  161| 
  162|     toy_cfg, toy_family = _run_family(TOY_CONFIG, TOY_CANDIDATES)
  163|     spine_cfg, spine_family = _run_family(SPINE_CONFIG, SPINE_CANDIDATES)
  164| 
  165|     # Deterministic body — NO wall-clock; safe to byte-compare across runs.
  166|     report_doc = {
  167|         "qualification_version": QUALIFICATION_VERSION,
  168|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  169|         "permutation_count": toy_cfg.q_n_permutations,
  170|         "bh_method_version": BH_METHOD_VERSION,
  171|         "alpha": toy_cfg.q_significance_alpha,
  172|         "scope_order": SCOPES,
  173|         "universe": FX,
  174|         **provenance_block(toy_cfg.exit_model, toy_cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  175|         "families": {
  176|             "toy": {
  177|                 "config_path": TOY_CONFIG,
  178|                 "config_sha256": toy_cfg.sha256(),
  179|                 **toy_family,
  180|             },
  181|             "spine": {
  182|                 "config_path": SPINE_CONFIG,
  183|                 "config_sha256": spine_cfg.sha256(),
  184|                 "prod_version": "v2_multi_2026_04",
  185|                 **spine_family,
  186|             },
  187|         },
  188|     }
  189| 
  190|     out_dir = Path(args.out)
  191|     out_dir.mkdir(parents=True, exist_ok=True)
  192|     (out_dir / "qualify_fx_metals.json").write_text(
  193|         json.dumps(report_doc, sort_keys=True, indent=2), encoding="utf-8")
  194|     # Wall-clock / environment provenance lives separately (keeps the body byte-comparable).
  195|     manifest = {
  196|         "generated_at": datetime.now(timezone.utc).isoformat(),
  197|         "git_commit": _git_commit(),
  198|         "toy_config_sha256": toy_cfg.sha256(),
  199|         "spine_config_sha256": spine_cfg.sha256(),
  200|     }
  201|     (out_dir / "qualify_fx_metals_manifest.json").write_text(
  202|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  203| 
  204|     _print_table(report_doc)
  205|     safe_print(f"\n-> {out_dir / 'qualify_fx_metals.json'}")
  206|     return 0

### scripts.research.qualify_fx_metals:_run_family  (scripts/research/qualify_fx_metals.py:79-122)
   79| def _run_family(cfg_path: str, candidate_names: list[str]) -> tuple[ResearchConfig, dict]:
   80|     # The spine source reads prod_version/universe from THIS config (via RESEARCH_SPINE_CONFIG);
   81|     # pin it so the spine family measures v2_multi_2026_04 (no-op for the toy family).
   82|     os.environ["RESEARCH_SPINE_CONFIG"] = cfg_path
   83|     cfg = ResearchConfig.from_file(cfg_path)
   84|     runner = HypothesisRunner(cfg)
   85|     cost = CostModel(cfg.round_trip_bps)
   86|     agg = EdgeAggregator()
   87|     qcfg = QualConfig.from_research_config(cfg)
   88| 
   89|     csv_map = _csv_map(cfg, FX)
   90|     if not csv_map:
   91|         raise SystemExit(f"No CSVs matched {cfg.pattern} in {cfg.data_dir} for {FX}")
   92|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
   93| 
   94|     # Compute per-instrument outcomes ONCE per hypothesis (spine backtest runs once/instrument).
   95|     per_by_hyp: dict[str, dict] = {}
   96|     for name in list(candidate_names) + control_names:
   97|         per_by_hyp[name] = runner.collect(name, csv_map)
   98| 
   99|     family: dict[str, dict] = {}
  100|     for scope in SCOPES:
  101|         wanted = FX if scope == "POOLED" else [scope]
  102|         scope_instruments = [i for i in wanted if i in csv_map]
  103|         win_name, win_rrs, win_exp = _winning_control(
  104|             per_by_hyp, control_names, scope_instruments, agg, cost)
  105| 
  106|         states = {}
  107|         for name in candidate_names:
  108|             per = {i: per_by_hyp[name][i] for i in scope_instruments}
  109|             report = agg.aggregate(name, sorted(scope_instruments),
  110|                                    [o for outs in per.values() for o in outs], cost_model=cost)
  111|             states[name] = evaluate_pre_bh(report, per, win_name, win_rrs, win_exp, qcfg, cost)
  112| 
  113|         bh_inputs = {n: st.p_value for n, st in states.items() if st.passed_1_to_6}
  114|         bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  115|         finals = {n: finalize(st, bh_survivors, qcfg) for n, st in states.items()}
  116| 
  117|         family[scope] = {
  118|             "winning_control": win_name,
  119|             "winning_control_exp": round(win_exp, 6),
  120|             "hypotheses": {n: dataclasses.asdict(finals[n]) for n in sorted(finals)},
  121|         }
  122|     return cfg, family

### scripts.research.qualify_fx_metals:_print_table  (scripts/research/qualify_fx_metals.py:128-152)
  128| def _print_table(report_doc: dict) -> None:
  129|     safe_print("\nQUALIFY-FX — per-instrument first, pooled last "
  130|                "(intrabar_fixed, 12bps; alpha=0.05)\n")
  131|     header = f"| {'Hypothesis':18s} | {'Instrument':10s} | {'n':>7s} | {'PF':>8s} | {'E(net)':>9s} | {'p':>8s} | {'Verdict':12s} |"
  132|     sep = "|" + "-" * 20 + "|" + "-" * 12 + "|" + "-" * 9 + "|" + "-" * 10 + "|" + "-" * 11 + "|" + "-" * 10 + "|" + "-" * 14 + "|"
  133|     safe_print(header)
  134|     safe_print(sep)
  135|     for fam_key in ("toy", "spine"):
  136|         fam = report_doc["families"][fam_key]
  137|         cand_names = sorted({n for sc in SCOPES for n in fam[sc]["hypotheses"]})
  138|         for name in cand_names:
  139|             for scope in SCOPES:
  140|                 r = fam[scope]["hypotheses"][name]
  141|                 safe_print(
  142|                     f"| {name:18s} | {scope:10s} | {r['n']:7d} | {r['profit_factor']:8.3f} | "
  143|                     f"{r['expectancy_rr']:+9.4f} | {r['p_value']:8.4f} | {r['verdict']:12s} |")
  144|         safe_print(sep)
  145|     promoted = [
  146|         f"{fam_key}:{name}@{scope}"
  147|         for fam_key in ("toy", "spine")
  148|         for scope in SCOPES
  149|         for name, r in report_doc["families"][fam_key][scope]["hypotheses"].items()
  150|         if r["verdict"] == "PROMOTE"
  151|     ]
  152|     safe_print(f"\nPROMOTE: {promoted or 'none'}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.qualify_matrix:csv_map  src/research/qualify_matrix.py:28  `def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:`  - {instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
- research.qualify_matrix:winning_control  src/research/qualify_matrix.py:41  `def winning_control(`  - Highest pooled NET-expectancy control over the scope (== cli.cmd_qualify semantics).
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.from_file[3], ?.sha256[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0519 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0519 (tier D) - root scripts.research.qualify_harvest:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _print_tables -> _row
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-034: Carry HARVEST does not clear costs on crypto majors — funding income is real but economically negligible vs turnover

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_harvest:main  (scripts/research/qualify_harvest.py:79-141)
   79| def main(argv: list[str] | None = None) -> int:
   80|     parser = argparse.ArgumentParser(
   81|         prog="qualify_harvest",
   82|         description="Program 6b: carry HARVEST (funding cashflow + price/basis)")
   83|     parser.add_argument("--out", default="results/research")
   84|     parser.add_argument("--config", default=CONFIG)
   85|     args = parser.parse_args(argv)
   86| 
   87|     raw = json.loads(Path(args.config).read_text(encoding="utf-8"))
   88|     cfg = ResearchConfig.from_file(args.config)
   89|     hv = raw["harvest"]
   90|     perp_dir = raw["universe"]["perp_dir"]
   91|     instruments = list(cfg.instruments)
   92| 
   93|     csv_map = _csv_map(cfg, instruments)
   94|     missing = sorted(set(instruments) - set(csv_map))
   95|     if missing:
   96|         raise SystemExit(f"Missing data for {missing} (pattern {cfg.pattern} in {cfg.data_dir})")
   97| 
   98|     panel = load_panel(csv_map, perp_dir=perp_dir)
   99|     specs = [HarvestSpec(s["name"], int(s["L"]), int(s["H"]), bool(s["include_price"]))
  100|              for s in hv["specs"]]
  101|     qcfg = XSQualConfig(
  102|         k=int(hv["k"]),
  103|         min_samples=cfg.q_min_samples,
  104|         expectancy_min=cfg.q_expectancy_min,
  105|         pf_min=cfg.q_pf_min,
  106|         oos_split=cfg.q_oos_split,
  107|         oos_retention_min=cfg.q_oos_retention_min,
  108|         n_permutations=cfg.q_n_permutations,
  109|         significance_alpha=cfg.q_significance_alpha,
  110|         round_trip_bps=cfg.round_trip_bps,
  111|         warmup=cfg.warmup,
  112|     )
  113| 
  114|     result = qualify_harvest(panel, specs, qcfg)
  115| 
  116|     report = {
  117|         "program": "program-6b-carry-harvest",
  118|         "cross_sectional_version": CROSS_SECTIONAL_VERSION,
  119|         "config_path": args.config,
  120|         "config_sha256": cfg.sha256(),
  121|         "perp_dir": perp_dir,
  122|         **provenance_block(cfg.exit_model, cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  123|         **result,
  124|     }
  125| 
  126|     out_dir = Path(args.out)
  127|     out_dir.mkdir(parents=True, exist_ok=True)
  128|     (out_dir / "harvest_report.json").write_text(
  129|         json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
  130|     manifest = {
  131|         "generated_at": datetime.now(timezone.utc).isoformat(),
  132|         "git_commit": _git_commit(),
  133|         "config_sha256": cfg.sha256(),
  134|         "n_rebalances_total": result["n_rebalances_total"],
  135|     }
  136|     (out_dir / "harvest_manifest.json").write_text(
  137|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  138| 
  139|     _print_tables(report)
  140|     safe_print(f"\n-> {out_dir / 'harvest_report.json'}")
  141|     return 0

### scripts.research.qualify_harvest:_print_tables  (scripts/research/qualify_harvest.py:59-76)
   59| def _print_tables(report: dict) -> None:
   60|     safe_print("\nQUALIFY-HARVEST — carry cashflow harvest (6 crypto majors, 12bps; alpha=%.2f)\n"
   61|                % report["alpha"])
   62|     head = (f"| {'Interpreter':20s} | {'L':>5s} | {'H':>5s} | {'n':>6s} | {'E(net)':>11s} | "
   63|             f"{'fund_inc':>11s} | {'PF':>7s} | {'win_ctrl':19s} | {'p':>7s} | {'Verdict':19s} |")
   64| 
   65|     safe_print("== TRADEABLE (harvest_full — the only promotion surface) ==")
   66|     safe_print(head)
   67|     safe_print("|" + "-" * (len(head) - 2) + "|")
   68|     for name in sorted(report["interpreters"]):
   69|         safe_print(_row(name, report["interpreters"][name]))
   70|     safe_print(f"\nPROMOTE: {report['promoted'] or 'none'}")
   71| 
   72|     safe_print("\n== DIAGNOSTIC APPENDIX (funding-only — NOT tradeable, cannot promote) ==")
   73|     safe_print(head)
   74|     safe_print("|" + "-" * (len(head) - 2) + "|")
   75|     for name in sorted(report["diagnostics"]):
   76|         safe_print(_row(name, report["diagnostics"][name]))
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualify_matrix:csv_map  src/research/qualify_matrix.py:28  `def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:`  - {instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
- research.cross_sectional:load_panel  src/research/cross_sectional.py:102  `def load_panel(csv_map: dict[str, str], perp_dir: str | None = None) -> Panel:`  - Inner-join the given symbols' M15 closes on common timestamps (fail-fast on empties).
- research.cross_sectional:qualify_harvest  src/research/cross_sectional.py:607  `def qualify_harvest(panel: Panel, specs: list[HarvestSpec], qcfg: XSQualConfig) -> dict:`  - Program 6b cohort. Tradeable `harvest_full` specs run the full ladder + BH and feed `promoted`;
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
TRIVIAL (omitted, <= 4 lines): _row

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_file[3], ?.sha256[2], research.cross_sectional.HarvestSpec, research.cross_sectional.XSQualConfig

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


============================== PACKET D-0520 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0520 (tier D) - root scripts.research.qualify_htf:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_family -> _resolve_config -> _csv_map -> _print_table
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-027: Coarser timeframes (H1/H4) do NOT rescue the directional edge — the M15 null replicates

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_htf:main  (scripts/research/qualify_htf.py:184-264)
  184| def main(argv: list[str] | None = None) -> int:
  185|     parser = argparse.ArgumentParser(
  186|         prog="qualify_htf",
  187|         description="Program 3: higher-timeframe M4 qualification of the existing hypothesis pool")
  188|     parser.add_argument("--tf", required=True, choices=["H1", "H4"], help="resampled timeframe")
  189|     parser.add_argument("--out", default="results/research/qualification_htf")
  190|     parser.add_argument("--spine-config", default=SPINE_CONFIG,
  191|                         help="spine research config (CH-timeframe-ssot-v2: select the ACTIVE composite to re-measure; "
  192|                              "default = the standing legacy-composite config)")
  193|     args = parser.parse_args(argv)
  194| 
  195|     out_dir = Path(args.out)
  196|     out_dir.mkdir(parents=True, exist_ok=True)
  197|     toy_cfg, toy_family = _run_family(TOY_CONFIG, TOY_CANDIDATES, args.tf, out_dir)
  198| 
  199|     # Spine arm: throughput-starved at HTF (fewer CRT events on coarser bars) AND its adapter's
  200|     # INDEX CONTRACT (`candle_idx-1 == research stream position`, spine_signal_source.py) assumes
  201|     # M15-native `candle_open` indexing that does NOT hold for RESAMPLED candles. Rather than hack
  202|     # the production spine adapter from a research driver, record the arm as NOT_MEASURABLE with the
  203|     # reason when the contract breaks — the decisive TOY arm (n=2k-22k) is unaffected and a spine
  204|     # PROMOTE is impossible at HTF n<30 regardless. Surfaced, never hidden.
  205|     spine_status, spine_err = "MEASURED", ""
  206|     try:
  207|         spine_cfg, spine_family = _run_family(args.spine_config, SPINE_CANDIDATES, args.tf, out_dir)
  208|     except Exception as ex:   # noqa: BLE001 — record any spine-adapter failure as a measurement caveat
  209|         spine_status, spine_err = "NOT_MEASURABLE", f"{type(ex).__name__}: {ex}"
  210|         spine_cfg = ResearchConfig.from_dict(_resolve_config(args.spine_config, args.tf, out_dir)[0])
  211|         spine_family = {
  212|             sc: {"winning_control": "n/a", "winning_control_exp": 0.0,
  213|                  "hypotheses": {n: {"n": 0, "profit_factor": 0.0, "expectancy_rr": 0.0,
  214|                                     "p_value": 1.0, "verdict": "NOT_MEASURABLE",
  215|                                     "reject_reasons": [spine_err]} for n in SPINE_CANDIDATES}}
  216|             for sc in SCOPES
  217|         }
  218| 
  219|     # Deterministic body — NO wall-clock; safe to byte-compare across runs.
  220|     report_doc = {
  221|         "program": "Program 3 — Higher-Timeframe Directional Ontology",
  222|         "timeframe": args.tf,
  223|         "horizon_mode": HORIZON_MODE,
  224|         "qualification_version": QUALIFICATION_VERSION,
  225|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  226|         "permutation_count": toy_cfg.q_n_permutations,
  227|         "bh_method_version": BH_METHOD_VERSION,
  228|         "alpha": toy_cfg.q_significance_alpha,
  229|         "scope_order": SCOPES,
  230|         "majors": MAJORS,
  231|         **provenance_block(toy_cfg.exit_model, toy_cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  232|         "families": {
  233|             "toy": {
  234|                 "config_path": TOY_CONFIG,
  235|                 "config_sha256": toy_cfg.sha256(),
  236|                 **toy_family,
  237|             },
  238|             "spine": {
  239|                 "config_path": args.spine_config,
  240|                 "config_sha256": spine_cfg.sha256(),
  241|                 "prod_version": "v2_multi_2026_04",
  242|                 "status": spine_status,
  243|                 "status_reason": spine_err,
  244|                 **spine_family,
  245|             },
  246|         },
  247|     }
  248| 
  249|     body_path = out_dir / f"qualify_htf_{args.tf}.json"
  250|     body_path.write_text(json.dumps(report_doc, sort_keys=True, indent=2), encoding="utf-8")
  251|     # Wall-clock / environment provenance lives separately (keeps the body byte-comparable).
  252|     manifest = {
  253|         "generated_at": datetime.now(timezone.utc).isoformat(),
  254|         "git_commit": _git_commit(),
  255|         "timeframe": args.tf,
  256|         "toy_config_sha256": toy_cfg.sha256(),
  257|         "spine_config_sha256": spine_cfg.sha256(),
  258|     }
  259|     (out_dir / f"qualify_htf_{args.tf}_manifest.json").write_text(
  260|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  261| 
  262|     _print_table(report_doc)
  263|     safe_print(f"\n-> {body_path}")
  264|     return 0

### scripts.research.qualify_htf:_run_family  (scripts/research/qualify_htf.py:104-150)
  104| def _run_family(cfg_path: str, candidate_names: list[str], tf: str, out_dir: Path) -> tuple[ResearchConfig, dict]:
  105|     # Resolve {TF} -> concrete pattern and pin RESEARCH_SPINE_CONFIG at the resolved file so the
  106|     # spine source (which self-globs universe.pattern) and ResearchConfig agree on the universe.
  107|     resolved_dict, resolved_path = _resolve_config(cfg_path, tf, out_dir)
  108|     os.environ["RESEARCH_SPINE_CONFIG"] = resolved_path
  109|     cfg = ResearchConfig.from_dict(resolved_dict)
  110|     runner = HypothesisRunner(cfg)
  111|     cost = CostModel(cfg.round_trip_bps)
  112|     agg = EdgeAggregator()
  113|     qcfg = QualConfig.from_research_config(cfg)
  114| 
  115|     csv_map = _csv_map(cfg, MAJORS, tf)
  116|     if not csv_map:
  117|         raise SystemExit(
  118|             f"No CSVs matched {cfg.pattern.replace('{TF}', tf)} in {cfg.data_dir} for {MAJORS}. "
  119|             f"Run scripts/research/build_resampled_data.py first.")
  120|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
  121| 
  122|     # Compute per-instrument outcomes ONCE per hypothesis (spine backtest runs once/instrument).
  123|     per_by_hyp: dict[str, dict] = {}
  124|     for name in list(candidate_names) + control_names:
  125|         per_by_hyp[name] = runner.collect(name, csv_map)
  126| 
  127|     family: dict[str, dict] = {}
  128|     for scope in SCOPES:
  129|         wanted = MAJORS if scope == "POOLED" else [scope]
  130|         scope_instruments = [i for i in wanted if i in csv_map]
  131|         win_name, win_rrs, win_exp = _winning_control(
  132|             per_by_hyp, control_names, scope_instruments, agg, cost)
  133| 
  134|         states = {}
  135|         for name in candidate_names:
  136|             per = {i: per_by_hyp[name][i] for i in scope_instruments}
  137|             report = agg.aggregate(name, sorted(scope_instruments),
  138|                                    [o for outs in per.values() for o in outs], cost_model=cost)
  139|             states[name] = evaluate_pre_bh(report, per, win_name, win_rrs, win_exp, qcfg, cost)
  140| 
  141|         bh_inputs = {n: st.p_value for n, st in states.items() if st.passed_1_to_6}
  142|         bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  143|         finals = {n: finalize(st, bh_survivors, qcfg) for n, st in states.items()}
  144| 
  145|         family[scope] = {
  146|             "winning_control": win_name,
  147|             "winning_control_exp": round(win_exp, 6),
  148|             "hypotheses": {n: dataclasses.asdict(finals[n]) for n in sorted(finals)},
  149|         }
  150|     return cfg, family

### scripts.research.qualify_htf:_resolve_config  (scripts/research/qualify_htf.py:86-101)
   86| def _resolve_config(cfg_path: str, tf: str, out_dir: Path) -> tuple[dict, str]:
   87|     """Substitute {TF} in universe.pattern and write a resolved config to disk.
   88| 
   89|     Both the runner's _csv_map AND the spine source (ProductionSpineSource, which globs
   90|     universe.pattern itself) consume a concrete pattern this way, and the resolved config's
   91|     sha256 honestly reflects the per-TF universe. Deterministic location, inspectable."""
   92|     d = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
   93|     d["universe"]["pattern"] = d["universe"]["pattern"].replace("{TF}", tf)
   94|     sp = d.get("spine")
   95|     if isinstance(sp, dict) and isinstance(sp.get("timeframe"), str):   # CH-timeframe-ssot-v2
   96|         sp["timeframe"] = sp["timeframe"].replace("{TF}", tf)
   97|     resolved_dir = out_dir / "_resolved"
   98|     resolved_dir.mkdir(parents=True, exist_ok=True)
   99|     resolved_path = resolved_dir / f"{Path(cfg_path).stem}__{tf}.json"
  100|     resolved_path.write_text(json.dumps(d, indent=2, sort_keys=True), encoding="utf-8")
  101|     return d, str(resolved_path)

### scripts.research.qualify_htf:_csv_map  (scripts/research/qualify_htf.py:70-80)
   70| def _csv_map(cfg: ResearchConfig, instruments: list[str], tf: str) -> dict[str, str]:
   71|     """Build {instrument: csv} from the resampled universe, substituting {TF} in pattern."""
   72|     data_dir = Path(cfg.data_dir)
   73|     pattern = cfg.pattern.replace("{TF}", tf)
   74|     keep = set(instruments)
   75|     out: dict[str, str] = {}
   76|     for p in sorted(data_dir.glob(pattern)):
   77|         inst = p.stem.split("_")[0]
   78|         if inst in keep:
   79|             out[inst] = str(p)
   80|     return out

### scripts.research.qualify_htf:_print_table  (scripts/research/qualify_htf.py:156-181)
  156| def _print_table(report_doc: dict) -> None:
  157|     tf = report_doc["timeframe"]
  158|     safe_print(f"\nQUALIFY-HTF [{tf}, {report_doc['horizon_mode']}] — per-instrument first, pooled last "
  159|                "(intrabar_fixed, 12bps; alpha=0.05)\n")
  160|     header = f"| {'Hypothesis':18s} | {'Instrument':10s} | {'n':>7s} | {'PF':>8s} | {'E(net)':>9s} | {'p':>8s} | {'Verdict':12s} |"
  161|     sep = "|" + "-" * 20 + "|" + "-" * 12 + "|" + "-" * 9 + "|" + "-" * 10 + "|" + "-" * 11 + "|" + "-" * 10 + "|" + "-" * 14 + "|"
  162|     safe_print(header)
  163|     safe_print(sep)
  164|     for fam_key in ("toy", "spine"):
  165|         fam = report_doc["families"][fam_key]
  166|         cand_names = sorted({n for sc in SCOPES for n in fam[sc]["hypotheses"]})
  167|         for name in cand_names:
  168|             for scope in SCOPES:
  169|                 r = fam[scope]["hypotheses"][name]
  170|                 safe_print(
  171|                     f"| {name:18s} | {scope:10s} | {r['n']:7d} | {r['profit_factor']:8.3f} | "
  172|                     f"{r['expectancy_rr']:+9.4f} | {r['p_value']:8.4f} | {r['verdict']:12s} |")
  173|         safe_print(sep)
  174|     promoted = [
  175|         f"{fam_key}:{name}@{scope}"
  176|         for fam_key in ("toy", "spine")
  177|         for scope in SCOPES
  178|         for name, r in report_doc["families"][fam_key][scope]["hypotheses"].items()
  179|         if r["verdict"] == "PROMOTE"
  180|     ]
  181|     safe_print(f"\nPROMOTE: {promoted or 'none'}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.qualify_matrix:winning_control  src/research/qualify_matrix.py:41  `def winning_control(`  - Highest pooled NET-expectancy control over the scope (== cli.cmd_qualify semantics).
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.sha256[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0522 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0522 (tier D) - root scripts.research.qualify_m5_straddle:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_group -> _fill_telemetry
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_m5_straddle:main  (scripts/research/qualify_m5_straddle.py:156-211)
  156| def main(argv=None) -> int:
  157|     ap = argparse.ArgumentParser(prog="qualify_m5_straddle",
  158|                                  description="Stage-2 economic gate for compression_box_straddle (Program 9)")
  159|     ap.add_argument("--out", default="results/research/m5_mtf")
  160|     args = ap.parse_args(argv)
  161| 
  162|     groups: dict[str, dict] = {}
  163|     cfg_ref = None
  164|     for gname, (cfg_path, instruments) in GROUPS.items():
  165|         cfg, res, fills, exclusions = _run_group(cfg_path, instruments)
  166|         cfg_ref = cfg_ref or cfg
  167|         groups[gname] = {"config_path": cfg_path, "config_sha256": cfg.sha256(),
  168|                          "fill_telemetry": fills, "scopes": res,
  169|                          "universe_exclusions": exclusions}
  170| 
  171|     body = {
  172|         "candidate": CANDIDATE,
  173|         "preregistration": "docs/research/preregistration-program-9.md",
  174|         "qualification_version": QUALIFICATION_VERSION,
  175|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  176|         "bh_method_version": BH_METHOD_VERSION,
  177|         **provenance_block(cfg_ref.exit_model, cfg_ref.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  178|         "groups": groups,
  179|     }
  180| 
  181|     out_dir = Path(args.out)
  182|     out_dir.mkdir(parents=True, exist_ok=True)
  183|     (out_dir / "qualify_m5_straddle.json").write_text(
  184|         json.dumps(body, sort_keys=True, indent=2), encoding="utf-8")
  185|     (out_dir / "qualify_m5_straddle_manifest.json").write_text(
  186|         json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
  187|                     "git_commit": _git_commit()}, sort_keys=True, indent=2), encoding="utf-8")
  188| 
  189|     safe_print("\nSTAGE-2 ECONOMIC GATE — compression_box_straddle (OCO, intrabar_fixed, 12bps; expectancy-first)\n")
  190|     safe_print(f"| {'group':6s} | {'scope':10s} | {'n':>6s} | {'PF':>7s} | {'E(net)':>9s} | "
  191|                f"{'WR':>6s} | {'fill%':>6s} | {'verdict':12s} |")
  192|     promoted = []
  193|     for gname, g in groups.items():
  194|         pooled_armed = sum(f["straddles_armed"] for f in g["fill_telemetry"].values())
  195|         pooled_meas = sum(f["outcomes_measured"] for f in g["fill_telemetry"].values())
  196|         for scope, r in g["scopes"].items():
  197|             v = r["verdict"]
  198|             rep = r["reporting"]
  199|             if scope == "POOLED":
  200|                 fr = pooled_meas / pooled_armed if pooled_armed else 0.0
  201|             else:
  202|                 fr = g["fill_telemetry"].get(scope, {}).get("fill_rate", 0.0)
  203|             safe_print(f"| {gname:6s} | {scope:10s} | {v['n']:6d} | {v['profit_factor']:7.3f} | "
  204|                        f"{v['expectancy_rr']:+9.4f} | {rep['win_rate']:6.3f} | "
  205|                        f"{fr:6.3f} | {v['verdict']:12s} |")
  206|             if v["verdict"] == "PROMOTE":
  207|                 promoted.append(f"{gname}:{scope}")
  208|     safe_print(f"\nPROMOTE: {promoted or 'none'}")
  209|     safe_print("Program 9 closes on this verdict (pre-reg D7 — no consumer variants).")
  210|     safe_print(f"-> {out_dir / 'qualify_m5_straddle.json'}")
  211|     return 0

### scripts.research.qualify_m5_straddle:_run_group  (scripts/research/qualify_m5_straddle.py:88-150)
   88| def _run_group(cfg_path: str, instruments: list[str]) -> tuple[ResearchConfig, dict, dict]:
   89|     cfg = ResearchConfig.from_file(cfg_path)
   90|     runner = HypothesisRunner(cfg)
   91|     cost = CostModel(cfg.round_trip_bps)
   92|     agg = EdgeAggregator()
   93|     qcfg = QualConfig.from_research_config(cfg)
   94| 
   95|     csv_map = _csv_map(cfg, instruments)
   96|     if not csv_map:
   97|         raise SystemExit(f"No CSVs matched {cfg.pattern} in {cfg.data_dir} for {instruments}")
   98|     from runtime.backtest_v2 import CandleLoader
   99|     from data_ingestion.ohlcv_schema import ClockProvenanceError, DatasetIntegrityError
  100|     exclusions: dict[str, str] = {}
  101|     admitted: dict[str, str] = {}
  102|     for inst, path in csv_map.items():
  103|         try:
  104|             CandleLoader(path, inst)
  105|             admitted[inst] = path
  106|         except (DatasetIntegrityError, ClockProvenanceError) as exc:
  107|             exclusions[inst] = f"{type(exc).__name__}: {exc}"
  108|     csv_map = admitted
  109|     if not csv_map:
  110|         raise SystemExit(f"All CSVs excluded by corpus admission for {instruments}: {exclusions}")
  111|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
  112| 
  113|     per_by_hyp: dict[str, dict] = {}
  114|     for name in [CANDIDATE] + control_names:
  115|         per_by_hyp[name] = runner.collect(name, csv_map)
  116| 
  117|     fills = _fill_telemetry(cfg, csv_map)
  118|     for inst in fills:
  119|         measured = len(per_by_hyp[CANDIDATE].get(inst, []))
  120|         fills[inst]["outcomes_measured"] = measured
  121|         armed = fills[inst]["straddles_armed"]
  122|         fills[inst]["cancelled"] = armed - measured
  123|         fills[inst]["fill_rate"] = round(measured / armed, 6) if armed else 0.0
  124| 
  125|     present = [i for i in instruments if i in csv_map]
  126|     scopes = present + ["POOLED"]
  127|     result: dict[str, dict] = {}
  128|     for scope in scopes:
  129|         scope_instruments = present if scope == "POOLED" else [scope]
  130|         win_name, win_rrs, win_exp = _winning_control(
  131|             per_by_hyp, control_names, scope_instruments, agg, cost)
  132|         per = {i: per_by_hyp[CANDIDATE][i] for i in scope_instruments}
  133|         outs = [o for lst in per.values() for o in lst]
  134|         report = agg.aggregate(CANDIDATE, sorted(scope_instruments), outs, cost_model=cost)
  135|         state = evaluate_pre_bh(report, per, win_name, win_rrs, win_exp, qcfg, cost)
  136|         bh_survivors = benjamini_hochberg(
  137|             {CANDIDATE: state.p_value} if state.passed_1_to_6 else {}, qcfg.significance_alpha)
  138|         final = finalize(state, bh_survivors, qcfg)
  139| 
  140|         net = _net_rrs(outs, cost)            # reporting-only metrics on the NET-R sequence
  141|         result[scope] = {
  142|             "verdict": dataclasses.asdict(final),
  143|             "winning_control": win_name,
  144|             "reporting": {
  145|                 **reporting.report(net),
  146|                 "profit_factor": round(final.profit_factor, 6),
  147|                 "pf_ge_1_3": bool(final.profit_factor >= 1.3),   # reporting flag only
  148|             },
  149|         }
  150|     return cfg, result, fills, exclusions

### scripts.research.qualify_m5_straddle:_fill_telemetry  (scripts/research/qualify_m5_straddle.py:70-85)
   70| def _fill_telemetry(cfg: ResearchConfig, csv_map: dict[str, str]) -> dict:
   71|     """Reporting-only: straddles ARMED per instrument (detect events) vs outcomes MEASURED.
   72|     The difference = D1 reject-bar + D3 TTL cancels (excluded from n by construction)."""
   73|     import dataclasses as _dc
   74|     hyp = get_hypothesis(CANDIDATE)
   75|     runner = HypothesisRunner(cfg)
   76|     out: dict[str, dict] = {}
   77|     for inst in sorted(csv_map):
   78|         candles, _in_window = runner._load_candles(csv_map[inst], inst)
   79|         armed = 0
   80|         ctx = {"instrument": inst}
   81|         for i in range(cfg.warmup, len(candles)):
   82|             lo = max(0, i - cfg.window_size + 1)
   83|             armed += len(hyp.detect(candles[lo:i + 1], {}, ctx))
   84|         out[inst] = {"straddles_armed": armed}
   85|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.qualify_matrix:csv_map  src/research/qualify_matrix.py:28  `def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:`  - {instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.qualify_matrix:winning_control  src/research/qualify_matrix.py:41  `def winning_control(`  - Highest pooled NET-expectancy control over the scope (== cli.cmd_qualify semantics).
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.qualification:_net_rrs  src/research/qualification.py:69  `def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:`  - Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a
- research.candle_state.reporting:report  src/research/candle_state/reporting.py:69  `def report(net_rrs: Sequence[float]) -> dict:`  - Convenience rollup of all reporting-only metrics for one trade sequence.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.detect[13], ?.from_file[3], ?.sha256[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0523 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0523 (tier D) - root scripts.research.qualify_majors:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_family -> _print_table
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_majors:main  (scripts/research/qualify_majors.py:155-206)
  155| def main(argv: list[str] | None = None) -> int:
  156|     parser = argparse.ArgumentParser(
  157|         prog="qualify_majors",
  158|         description="Cross-instrument M4 qualification of the existing hypothesis pool (crypto majors)")
  159|     parser.add_argument("--out", default="results/research/qualification")
  160|     args = parser.parse_args(argv)
  161| 
  162|     toy_cfg, toy_family = _run_family(TOY_CONFIG, TOY_CANDIDATES)
  163|     spine_cfg, spine_family = _run_family(SPINE_CONFIG, SPINE_CANDIDATES)
  164| 
  165|     # Deterministic body — NO wall-clock; safe to byte-compare across runs.
  166|     report_doc = {
  167|         "qualification_version": QUALIFICATION_VERSION,
  168|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  169|         "permutation_count": toy_cfg.q_n_permutations,
  170|         "bh_method_version": BH_METHOD_VERSION,
  171|         "alpha": toy_cfg.q_significance_alpha,
  172|         "scope_order": SCOPES,
  173|         "majors": MAJORS,
  174|         **provenance_block(toy_cfg.exit_model, toy_cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  175|         "families": {
  176|             "toy": {
  177|                 "config_path": TOY_CONFIG,
  178|                 "config_sha256": toy_cfg.sha256(),
  179|                 **toy_family,
  180|             },
  181|             "spine": {
  182|                 "config_path": SPINE_CONFIG,
  183|                 "config_sha256": spine_cfg.sha256(),
  184|                 "prod_version": "v2_multi_2026_04",
  185|                 **spine_family,
  186|             },
  187|         },
  188|     }
  189| 
  190|     out_dir = Path(args.out)
  191|     out_dir.mkdir(parents=True, exist_ok=True)
  192|     (out_dir / "qualify_majors.json").write_text(
  193|         json.dumps(report_doc, sort_keys=True, indent=2), encoding="utf-8")
  194|     # Wall-clock / environment provenance lives separately (keeps the body byte-comparable).
  195|     manifest = {
  196|         "generated_at": datetime.now(timezone.utc).isoformat(),
  197|         "git_commit": _git_commit(),
  198|         "toy_config_sha256": toy_cfg.sha256(),
  199|         "spine_config_sha256": spine_cfg.sha256(),
  200|     }
  201|     (out_dir / "qualify_majors_manifest.json").write_text(
  202|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  203| 
  204|     _print_table(report_doc)
  205|     safe_print(f"\n-> {out_dir / 'qualify_majors.json'}")
  206|     return 0

### scripts.research.qualify_majors:_run_family  (scripts/research/qualify_majors.py:79-122)
   79| def _run_family(cfg_path: str, candidate_names: list[str]) -> tuple[ResearchConfig, dict]:
   80|     # The spine source reads prod_version/universe from THIS config (via RESEARCH_SPINE_CONFIG);
   81|     # pin it so the spine family measures v2_multi_2026_04 (no-op for the toy family).
   82|     os.environ["RESEARCH_SPINE_CONFIG"] = cfg_path
   83|     cfg = ResearchConfig.from_file(cfg_path)
   84|     runner = HypothesisRunner(cfg)
   85|     cost = CostModel(cfg.round_trip_bps)
   86|     agg = EdgeAggregator()
   87|     qcfg = QualConfig.from_research_config(cfg)
   88| 
   89|     csv_map = _csv_map(cfg, MAJORS)
   90|     if not csv_map:
   91|         raise SystemExit(f"No CSVs matched {cfg.pattern} in {cfg.data_dir} for {MAJORS}")
   92|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
   93| 
   94|     # Compute per-instrument outcomes ONCE per hypothesis (spine backtest runs once/instrument).
   95|     per_by_hyp: dict[str, dict] = {}
   96|     for name in list(candidate_names) + control_names:
   97|         per_by_hyp[name] = runner.collect(name, csv_map)
   98| 
   99|     family: dict[str, dict] = {}
  100|     for scope in SCOPES:
  101|         wanted = MAJORS if scope == "POOLED" else [scope]
  102|         scope_instruments = [i for i in wanted if i in csv_map]
  103|         win_name, win_rrs, win_exp = _winning_control(
  104|             per_by_hyp, control_names, scope_instruments, agg, cost)
  105| 
  106|         states = {}
  107|         for name in candidate_names:
  108|             per = {i: per_by_hyp[name][i] for i in scope_instruments}
  109|             report = agg.aggregate(name, sorted(scope_instruments),
  110|                                    [o for outs in per.values() for o in outs], cost_model=cost)
  111|             states[name] = evaluate_pre_bh(report, per, win_name, win_rrs, win_exp, qcfg, cost)
  112| 
  113|         bh_inputs = {n: st.p_value for n, st in states.items() if st.passed_1_to_6}
  114|         bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  115|         finals = {n: finalize(st, bh_survivors, qcfg) for n, st in states.items()}
  116| 
  117|         family[scope] = {
  118|             "winning_control": win_name,
  119|             "winning_control_exp": round(win_exp, 6),
  120|             "hypotheses": {n: dataclasses.asdict(finals[n]) for n in sorted(finals)},
  121|         }
  122|     return cfg, family

### scripts.research.qualify_majors:_print_table  (scripts/research/qualify_majors.py:128-152)
  128| def _print_table(report_doc: dict) -> None:
  129|     safe_print("\nQUALIFY-MAJORS — per-instrument first, pooled last "
  130|                "(intrabar_fixed, 12bps; alpha=0.05)\n")
  131|     header = f"| {'Hypothesis':18s} | {'Instrument':10s} | {'n':>7s} | {'PF':>8s} | {'E(net)':>9s} | {'p':>8s} | {'Verdict':12s} |"
  132|     sep = "|" + "-" * 20 + "|" + "-" * 12 + "|" + "-" * 9 + "|" + "-" * 10 + "|" + "-" * 11 + "|" + "-" * 10 + "|" + "-" * 14 + "|"
  133|     safe_print(header)
  134|     safe_print(sep)
  135|     for fam_key in ("toy", "spine"):
  136|         fam = report_doc["families"][fam_key]
  137|         cand_names = sorted({n for sc in SCOPES for n in fam[sc]["hypotheses"]})
  138|         for name in cand_names:
  139|             for scope in SCOPES:
  140|                 r = fam[scope]["hypotheses"][name]
  141|                 safe_print(
  142|                     f"| {name:18s} | {scope:10s} | {r['n']:7d} | {r['profit_factor']:8.3f} | "
  143|                     f"{r['expectancy_rr']:+9.4f} | {r['p_value']:8.4f} | {r['verdict']:12s} |")
  144|         safe_print(sep)
  145|     promoted = [
  146|         f"{fam_key}:{name}@{scope}"
  147|         for fam_key in ("toy", "spine")
  148|         for scope in SCOPES
  149|         for name, r in report_doc["families"][fam_key][scope]["hypotheses"].items()
  150|         if r["verdict"] == "PROMOTE"
  151|     ]
  152|     safe_print(f"\nPROMOTE: {promoted or 'none'}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.qualify_matrix:csv_map  src/research/qualify_matrix.py:28  `def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:`  - {instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
- research.qualify_matrix:winning_control  src/research/qualify_matrix.py:41  `def winning_control(`  - Highest pooled NET-expectancy control over the scope (== cli.cmd_qualify semantics).
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.from_file[3], ?.sha256[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0525 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0525 (tier D) - root scripts.research.qualify_regime_transition:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _calibration -> _load_candles -> _current_level_series -> _predicted_series -> _run_family -> _print_table
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-043: A forward Markov P^H regime-transition forecast is REDUNDANT with the current vol level and persistence — Program 4b CLOSED

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_regime_transition:main  (scripts/research/qualify_regime_transition.py:185-251)
  185| def main(argv: list[str] | None = None) -> int:
  186|     parser = argparse.ArgumentParser(
  187|         prog="qualify_regime_transition",
  188|         description="Program 4b — forward Markov regime-transition forecast across crypto majors")
  189|     parser.add_argument("--out", default="results/research/regime_transition")
  190|     parser.add_argument("--regime-config", default=TOY_CONFIG,
  191|                         help="source of the 'regime'/'markov' blocks (labeler + forecast + control params)")
  192|     args = parser.parse_args(argv)
  193| 
  194|     rcfg = RegimeConfig.from_file(args.regime_config)
  195|     mcfg = json.loads(Path(args.regime_config).read_text(encoding="utf-8"))["markov"]
  196|     base_cfg = ResearchConfig.from_file(TOY_CONFIG)
  197|     csv_map_majors = _csv_map(base_cfg, MAJORS)
  198|     if not csv_map_majors:
  199|         raise SystemExit(f"No CSVs matched {base_cfg.pattern} in {base_cfg.data_dir}")
  200| 
  201|     calibration = _calibration(csv_map_majors, mcfg)   # raises on failure -- runs FIRST
  202|     current_level_series = _current_level_series(csv_map_majors, rcfg)
  203|     predicted_series = _predicted_series(csv_map_majors, rcfg, mcfg)
  204| 
  205|     families_out: dict[str, dict] = {}
  206|     cfgs: dict[str, ResearchConfig] = {}
  207|     for fam_key, cfg_path, consumers in FAMILIES:
  208|         cfg, fam = _run_family(cfg_path, consumers, csv_map_majors,
  209|                                predicted_series, current_level_series, rcfg)
  210|         families_out[fam_key] = fam
  211|         cfgs[fam_key] = cfg
  212| 
  213|     doc = {
  214|         "qualification_version": QUALIFICATION_VERSION,
  215|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  216|         "bh_method_version": BH_METHOD_VERSION,
  217|         "alpha": cfgs["toy"].q_significance_alpha,
  218|         "scope_order": SCOPES,
  219|         "majors": MAJORS,
  220|         "regime_params": {
  221|             "atr_period": rcfg.atr_period, "tercile_window": rcfg.tercile_window,
  222|             "lag_k": rcfg.lag_k, "harmful_margin": rcfg.harmful_margin,
  223|             "redundant_tol": rcfg.redundant_tol,
  224|         },
  225|         "markov_params": mcfg,
  226|         **provenance_block(cfgs["toy"].exit_model, cfgs["toy"].round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  227|         "calibration": calibration,
  228|         "families": {
  229|             "toy": {"config_path": TOY_CONFIG, "config_sha256": cfgs["toy"].sha256(),
  230|                     **families_out["toy"]},
  231|             "spine": {"config_path": SPINE_CONFIG, "config_sha256": cfgs["spine"].sha256(),
  232|                       "prod_version": "v2_multi_2026_04", **families_out["spine"]},
  233|         },
  234|     }
  235| 
  236|     out_dir = Path(args.out)
  237|     out_dir.mkdir(parents=True, exist_ok=True)
  238|     (out_dir / "regime_transition.json").write_text(
  239|         json.dumps(doc, sort_keys=True, indent=2), encoding="utf-8")
  240|     manifest = {
  241|         "generated_at": datetime.now(timezone.utc).isoformat(),
  242|         "git_commit": _git_commit(),
  243|         "toy_config_sha256": cfgs["toy"].sha256(),
  244|         "spine_config_sha256": cfgs["spine"].sha256(),
  245|     }
  246|     (out_dir / "regime_transition_manifest.json").write_text(
  247|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  248| 
  249|     _print_table(doc)
  250|     safe_print(f"\n-> {out_dir / 'regime_transition.json'}")
  251|     return 0

### scripts.research.qualify_regime_transition:_calibration  (scripts/research/qualify_regime_transition.py:101-125)
  101| def _calibration(csv_map: dict[str, str], mcfg: dict) -> dict:
  102|     """HARD gate (raises CalibrationError on failure) — per the pre-registration, no economic
  103|     claim runs on an instrument whose volatility-memory prior isn't reproduced."""
  104|     inst = "BNBUSDT" if "BNBUSDT" in csv_map else sorted(csv_map)[0]
  105|     pm = characterize(_load_candles(csv_map[inst], inst), instrument=inst)
  106|     lo = mcfg["hurst_atr_center"] - mcfg["hurst_atr_tolerance"]
  107|     hi = mcfg["hurst_atr_center"] + mcfg["hurst_atr_tolerance"]
  108|     persistent = bool(pm.thesis_flags.get("volatility_persistent"))
  109|     in_band = lo <= pm.hurst_atr <= hi
  110|     result = {
  111|         "instrument": inst,
  112|         "hurst_atr": pm.hurst_atr,
  113|         "hurst_returns": pm.hurst_returns,
  114|         "volatility_persistent": persistent,
  115|         "hurst_atr_band": [round(lo, 6), round(hi, 6)],
  116|         "valid": bool(persistent and in_band),
  117|     }
  118|     if not result["valid"]:
  119|         raise CalibrationError(
  120|             f"Program 4b hard calibration gate FAILED for {inst}: "
  121|             f"hurst_atr={pm.hurst_atr} not in [{lo},{hi}] or volatility_persistent={persistent}. "
  122|             "No economic claim may run — the labeler's substrate does not reproduce the "
  123|             "pre-registered volatility-memory prior."
  124|         )
  125|     return result

### scripts.research.qualify_regime_transition:_load_candles  (scripts/research/qualify_regime_transition.py:76-83)
   76| def _load_candles(csv_path: str, instrument: str) -> list:
   77|     """Same deterministic loader the runner uses, so candle indices align 1:1 with
   78|     `signal.entry_index` produced during runner.collect()."""
   79|     from runtime.backtest_v2 import CandleLoader
   80|     candles = list(CandleLoader(csv_path, instrument).stream())
   81|     for i, c in enumerate(candles):
   82|         c.index = i
   83|     return candles

### scripts.research.qualify_regime_transition:_predicted_series  (scripts/research/qualify_regime_transition.py:92-98)
   92| def _predicted_series(csv_map: dict[str, str], rcfg: RegimeConfig, mcfg: dict) -> dict[str, list]:
   93|     forecaster = MarkovRegimeForecaster(
   94|         atr_period=rcfg.atr_period, tercile_window=rcfg.tercile_window,
   95|         w_markov=mcfg["w_markov"], h=mcfg["h"],
   96|     )
   97|     return {inst: forecaster.forecast_series(_load_candles(path, inst))
   98|             for inst, path in sorted(csv_map.items())}

### scripts.research.qualify_regime_transition:_run_family  (scripts/research/qualify_regime_transition.py:128-154)
  128| def _run_family(cfg_path: str, consumer_names: list[str], csv_map_majors,
  129|                 predicted_series, current_level_series, rcfg: RegimeConfig
  130|                 ) -> tuple[ResearchConfig, dict]:
  131|     os.environ["RESEARCH_SPINE_CONFIG"] = cfg_path     # no-op for toy family
  132|     cfg = ResearchConfig.from_file(cfg_path)
  133|     runner = HypothesisRunner(cfg)
  134|     cost = CostModel(cfg.round_trip_bps)
  135|     qcfg = QualConfig.from_research_config(cfg)
  136|     csv_map = _csv_map(cfg, MAJORS)
  137|     if not csv_map:
  138|         raise SystemExit(f"No CSVs matched {cfg.pattern} in {cfg.data_dir} for {MAJORS}")
  139|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
  140| 
  141|     per_by_hyp: dict[str, dict] = {}
  142|     for name in list(consumer_names) + control_names:
  143|         per_by_hyp[name] = runner.collect(name, csv_map)
  144|     consumers = {n: per_by_hyp[n] for n in consumer_names}
  145|     controls = {n: per_by_hyp[n] for n in control_names}
  146| 
  147|     family: dict[str, dict] = {}
  148|     for scope in SCOPES:
  149|         wanted = MAJORS if scope == "POOLED" else [scope]
  150|         scope_instruments = [i for i in wanted if i in csv_map]
  151|         family[scope] = evaluate_scope(
  152|             consumers, controls, predicted_series, qcfg, cost, rcfg, scope_instruments,
  153|             current_level_series=current_level_series)
  154|     return cfg, family

### scripts.research.qualify_regime_transition:_print_table  (scripts/research/qualify_regime_transition.py:160-182)
  160| def _print_table(doc: dict) -> None:
  161|     safe_print("\nQUALIFY-REGIME-TRANSITION — Program 4b (intrabar_fixed, 12bps; alpha=0.05)")
  162|     cal = doc["calibration"]
  163|     safe_print(f"calibration[{cal['instrument']}]: H_atr={cal['hurst_atr']} "
  164|                f"band={cal['hurst_atr_band']} valid={cal['valid']}\n")
  165|     header = (f"| {'Family':6s} | {'Consumer':18s} | {'Scope':10s} | {'Verdict':22s} |")
  166|     safe_print(header)
  167|     safe_print("|" + "-" * 8 + "|" + "-" * 20 + "|" + "-" * 12 + "|" + "-" * 24 + "|")
  168|     for fam_key, _cfg, consumers in FAMILIES:
  169|         for consumer in consumers:
  170|             for scope in SCOPES:
  171|                 cons = doc["families"][fam_key][scope]["consumers"].get(consumer)
  172|                 if cons is None:
  173|                     continue
  174|                 safe_print(f"| {fam_key:6s} | {consumer:18s} | {scope:10s} | {cons['verdict']:22s} |")
  175|     exploitable = [
  176|         f"{fam}:{c}@{sc}"
  177|         for fam, _cfg, cons in FAMILIES
  178|         for sc in SCOPES
  179|         for c, r in doc["families"][fam][sc]["consumers"].items()
  180|         if r["verdict"] == "REGIME_EXPLOITABLE"
  181|     ]
  182|     safe_print(f"\nREGIME_EXPLOITABLE: {exploitable or 'none'}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualify_matrix:csv_map  src/research/qualify_matrix.py:28  `def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:`  - {instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.process_characterization:characterize  src/research/process_characterization.py:238  `def characterize(`  - Run measurements A/B/C over an ordered candle sequence and assemble a
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- interpreters.regime_observer:RegimeLabeler.label_series  src/interpreters/regime_observer.py:73  `def label_series(self, candles: Sequence) -> list[str | None]:`  - Label every bar by absolute index. `None` where the trailing window is not yet
- interpreters.regime_observer:MarkovRegimeForecaster.forecast_series  src/interpreters/regime_observer.py:176  `def forecast_series(self, candles: Sequence) -> list[str | None]:`  - `Ŝ_{t+h}` at every bar `t` — see class docstring for the no-lookahead contract.
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.regime_conditioning:evaluate_scope  src/research/regime_conditioning.py:296  `def evaluate_scope(`  - Run the full 3×3 cross-matrix (consumers × regimes) for one scope, single pass.
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).
TRIVIAL (omitted, <= 4 lines): _current_level_series

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_file[3], ?.sha256[2], ?.stream[2], interpreters.regime_observer.MarkovRegimeForecaster, interpreters.regime_observer.RegimeLabeler, research.costs.CostModel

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


============================== PACKET D-0526 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0526 (tier D) - root scripts.research.qualify_shape_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run -> _csv_map -> _winning_control
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_shape_xauusd:main  (scripts/research/qualify_shape_xauusd.py:82-107)
   82| def main(argv=None) -> int:
   83|     ap = argparse.ArgumentParser(prog="qualify_shape_xauusd")
   84|     ap.add_argument("--permutations", type=int, default=None)
   85|     ap.add_argument("--out", default="results/research/qualify_shape_xauusd.json")
   86|     args = ap.parse_args(argv)
   87| 
   88|     doc = {"program": "P11_shape_context_edge_xauusd", "instrument": INSTRUMENT,
   89|            "non_promotable": True, "authority": "RESEARCH_ONLY",
   90|            "runs": {"bps_12": _run(12.0, args.permutations),
   91|                     "bps_0_twin": _run(0.0, args.permutations)}}
   92| 
   93|     out = Path(args.out)
   94|     out.parent.mkdir(parents=True, exist_ok=True)
   95|     out.write_text(json.dumps(doc, sort_keys=True, indent=2), encoding="utf-8")
   96| 
   97|     print(f"\nQUALIFY-SHAPE-XAUUSD (Program 11, NON-PROMOTABLE) — intrabar_fixed")
   98|     print(f"| {'run':10s} | {'n':>7s} | {'PF':>8s} | {'E(net)':>9s} | {'p':>8s} | "
   99|           f"{'win_ctrl':16s} | {'verdict':10s} |")
  100|     for label, r in doc["runs"].items():
  101|         c = r["candidate"]
  102|         print(f"| {label:10s} | {c['n']:7d} | {c['profit_factor']:8.3f} | {c['expectancy_rr']:+9.4f} "
  103|               f"| {c['p_value']:8.4f} | {r['winning_control']:16s} | {c['verdict']:10s} |")
  104|         if c["reject_reasons"]:
  105|             print(f"    reject_reasons: {c['reject_reasons']}")
  106|     print(f"\n-> {out}   (research-only; updates F-023/F-041B on clean XAUUSD, no edge claim)")
  107|     return 0

### scripts.research.qualify_shape_xauusd:_run  (scripts/research/qualify_shape_xauusd.py:55-79)
   55| def _run(bps: float, perms: int | None) -> dict:
   56|     d = json.loads(Path(CONFIG).read_text(encoding="utf-8"))
   57|     d["costs"]["round_trip_bps"] = float(bps)
   58|     cfg = ResearchConfig.from_dict(d)
   59|     runner = HypothesisRunner(cfg)
   60|     cost = CostModel(cfg.round_trip_bps)
   61|     agg = EdgeAggregator()
   62|     qcfg = QualConfig.from_research_config(cfg)
   63|     if perms is not None:
   64|         qcfg = dataclasses.replace(qcfg, n_permutations=perms)
   65| 
   66|     controls = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
   67|     csv_map = _csv_map()
   68|     per = {name: runner.collect(name, csv_map) for name in [CANDIDATE] + controls}
   69|     win_name, win_rrs, win_exp = _winning_control(per, controls, agg, cost)
   70| 
   71|     outs = per[CANDIDATE].get(INSTRUMENT, [])
   72|     report = agg.aggregate(CANDIDATE, [INSTRUMENT], outs, cost_model=cost)
   73|     st = evaluate_pre_bh(report, {INSTRUMENT: outs}, win_name, win_rrs, win_exp, qcfg, cost)
   74|     bh = benjamini_hochberg({CANDIDATE: st.p_value} if st.passed_1_to_6 else {},
   75|                             qcfg.significance_alpha)
   76|     final = dataclasses.asdict(finalize(st, bh, qcfg))
   77|     return {"round_trip_bps": cfg.round_trip_bps, "n_permutations": qcfg.n_permutations,
   78|             "winning_control": win_name, "winning_control_exp": round(win_exp, 6),
   79|             "controls": controls, "candidate": final}

### scripts.research.qualify_shape_xauusd:_winning_control  (scripts/research/qualify_shape_xauusd.py:45-52)
   45| def _winning_control(per, controls, agg, cost):
   46|     win = ("none", [], float("-inf"))
   47|     for name in sorted(controls):
   48|         outs = per[name].get(INSTRUMENT, [])
   49|         rep = agg.aggregate(name, [INSTRUMENT], outs, cost_model=cost)
   50|         if rep.expectancy_rr > win[2]:
   51|             win = (name, _net_rrs(outs, cost), rep.expectancy_rr)
   52|     return win if win[2] != float("-inf") else ("none", [], 0.0)
STUBS (callees outside this flow - signature + first docstring line only)
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.qualification:_net_rrs  src/research/qualification.py:69  `def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:`  - Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a
TRIVIAL (omitted, <= 4 lines): _csv_map

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0527 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0527 (tier D) - root scripts.research.qualify_transitions:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_group
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-040: The volatility-EXPANSION / compression→expansion TRANSITION channel (F-030's untested successor) is INFORMATIVE but NOT economically consuma

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_transitions:main  (scripts/research/qualify_transitions.py:113-158)
  113| def main(argv=None) -> int:
  114|     ap = argparse.ArgumentParser(prog="qualify_transitions",
  115|                                  description="Stage-2 economic gate for compression_breakout")
  116|     ap.add_argument("--out", default="results/research/candle_state")
  117|     args = ap.parse_args(argv)
  118| 
  119|     groups: dict[str, dict] = {}
  120|     cfg_ref = None
  121|     for gname, (cfg_path, instruments) in GROUPS.items():
  122|         cfg, res = _run_group(cfg_path, instruments)
  123|         cfg_ref = cfg_ref or cfg
  124|         groups[gname] = {"config_path": cfg_path, "config_sha256": cfg.sha256(), "scopes": res}
  125| 
  126|     body = {
  127|         "candidate": CANDIDATE,
  128|         "qualification_version": QUALIFICATION_VERSION,
  129|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  130|         "bh_method_version": BH_METHOD_VERSION,
  131|         **provenance_block(cfg_ref.exit_model, cfg_ref.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  132|         "groups": groups,
  133|     }
  134| 
  135|     out_dir = Path(args.out)
  136|     out_dir.mkdir(parents=True, exist_ok=True)
  137|     (out_dir / "qualify_transitions.json").write_text(
  138|         json.dumps(body, sort_keys=True, indent=2), encoding="utf-8")
  139|     (out_dir / "qualify_transitions_manifest.json").write_text(
  140|         json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
  141|                     "git_commit": _git_commit()}, sort_keys=True, indent=2), encoding="utf-8")
  142| 
  143|     safe_print("\nSTAGE-2 ECONOMIC GATE — compression_breakout (intrabar_fixed, 12bps; expectancy-first)\n")
  144|     safe_print(f"| {'group':6s} | {'scope':10s} | {'n':>6s} | {'PF':>7s} | {'E(net)':>9s} | "
  145|                f"{'WR':>6s} | {'maxLoseStreak':>13s} | {'verdict':12s} |")
  146|     promoted = []
  147|     for gname, g in groups.items():
  148|         for scope, r in g["scopes"].items():
  149|             v = r["verdict"]
  150|             rep = r["reporting"]
  151|             safe_print(f"| {gname:6s} | {scope:10s} | {v['n']:6d} | {v['profit_factor']:7.3f} | "
  152|                        f"{v['expectancy_rr']:+9.4f} | {rep['win_rate']:6.3f} | "
  153|                        f"{rep['max_losing_streak']:13d} | {v['verdict']:12s} |")
  154|             if v["verdict"] == "PROMOTE":
  155|                 promoted.append(f"{gname}:{scope}")
  156|     safe_print(f"\nPROMOTE: {promoted or 'none'}")
  157|     safe_print(f"-> {out_dir / 'qualify_transitions.json'}")
  158|     return 0

### scripts.research.qualify_transitions:_run_group  (scripts/research/qualify_transitions.py:66-107)
   66| def _run_group(cfg_path: str, instruments: list[str]) -> tuple[ResearchConfig, dict]:
   67|     cfg = ResearchConfig.from_file(cfg_path)
   68|     runner = HypothesisRunner(cfg)
   69|     cost = CostModel(cfg.round_trip_bps)
   70|     agg = EdgeAggregator()
   71|     qcfg = QualConfig.from_research_config(cfg)
   72| 
   73|     csv_map = _csv_map(cfg, instruments)
   74|     if not csv_map:
   75|         raise SystemExit(f"No CSVs matched {cfg.pattern} in {cfg.data_dir} for {instruments}")
   76|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
   77| 
   78|     per_by_hyp: dict[str, dict] = {}
   79|     for name in [CANDIDATE] + control_names:
   80|         per_by_hyp[name] = runner.collect(name, csv_map)
   81| 
   82|     present = [i for i in instruments if i in csv_map]
   83|     scopes = present + ["POOLED"]
   84|     result: dict[str, dict] = {}
   85|     for scope in scopes:
   86|         scope_instruments = present if scope == "POOLED" else [scope]
   87|         win_name, win_rrs, win_exp = _winning_control(
   88|             per_by_hyp, control_names, scope_instruments, agg, cost)
   89|         per = {i: per_by_hyp[CANDIDATE][i] for i in scope_instruments}
   90|         outs = [o for o in (o for lst in per.values() for o in lst)]
   91|         report = agg.aggregate(CANDIDATE, sorted(scope_instruments), outs, cost_model=cost)
   92|         state = evaluate_pre_bh(report, per, win_name, win_rrs, win_exp, qcfg, cost)
   93|         bh_survivors = benjamini_hochberg(
   94|             {CANDIDATE: state.p_value} if state.passed_1_to_6 else {}, qcfg.significance_alpha)
   95|         final = finalize(state, bh_survivors, qcfg)
   96| 
   97|         net = _net_rrs(outs, cost)            # reporting-only metrics on the NET-R sequence
   98|         result[scope] = {
   99|             "verdict": dataclasses.asdict(final),
  100|             "winning_control": win_name,
  101|             "reporting": {
  102|                 **reporting.report(net),
  103|                 "profit_factor": round(final.profit_factor, 6),
  104|                 "pf_ge_1_3": bool(final.profit_factor >= 1.3),   # reporting flag only
  105|             },
  106|         }
  107|     return cfg, result
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.qualify_matrix:csv_map  src/research/qualify_matrix.py:28  `def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:`  - {instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
- research.qualify_matrix:winning_control  src/research/qualify_matrix.py:41  `def winning_control(`  - Highest pooled NET-expectancy control over the scope (== cli.cmd_qualify semantics).
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.qualification:_net_rrs  src/research/qualification.py:69  `def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:`  - Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a
- research.candle_state.reporting:report  src/research/candle_state/reporting.py:69  `def report(net_rrs: Sequence[float]) -> dict:`  - Convenience rollup of all reporting-only metrics for one trade sequence.
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.from_file[3], ?.sha256[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0528 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0528 (tier D) - root scripts.research.qualify_weekly_sweep:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run -> _weekly_sweep_per_instrument -> _regime_breakdown -> _collapse_direction -> _print_table
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-042: The weekly liquidity-sweep ontology (ICT/CRT Mon+Tue accumulation -> Wed-Fri sweep -> reversal) does NOT clear the M4 gate on FX majors — Pr

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_weekly_sweep:main  (scripts/research/qualify_weekly_sweep.py:229-273)
  229| def main(argv: list[str] | None = None) -> int:
  230|     parser = argparse.ArgumentParser(
  231|         prog="qualify_weekly_sweep",
  232|         description="Program 8: M4 qualification of the weekly CRT-sweep ontology (FX majors)")
  233|     parser.add_argument("--out", default="results/research/weekly_sweep")
  234|     args = parser.parse_args(argv)
  235| 
  236|     cfg_dict = json.loads(Path(CONFIG_PATH).read_text(encoding="utf-8"))
  237|     ws_cfg = cfg_dict["weekly_sweep"]   # _require semantics: KeyError if absent, no soft default
  238| 
  239|     cfg, family = _run(CONFIG_PATH, ws_cfg)
  240| 
  241|     # Deterministic body — NO wall-clock; safe to byte-compare across runs.
  242|     report_doc = {
  243|         "qualification_version": QUALIFICATION_VERSION,
  244|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  245|         "permutation_count": cfg.q_n_permutations,
  246|         "bh_method_version": BH_METHOD_VERSION,
  247|         "alpha": cfg.q_significance_alpha,
  248|         "scope_order": SCOPES,
  249|         "universe": FX,
  250|         "candidate": CANDIDATE,
  251|         **provenance_block(cfg.exit_model, cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  252|         "config_path": CONFIG_PATH,
  253|         "config_sha256": cfg.sha256(),
  254|         "weekly_sweep_params": {k: v for k, v in ws_cfg.items() if k != "_doc"},
  255|         "scopes": family,
  256|     }
  257| 
  258|     out_dir = Path(args.out)
  259|     out_dir.mkdir(parents=True, exist_ok=True)
  260|     (out_dir / "qualify_weekly_sweep.json").write_text(
  261|         json.dumps(report_doc, sort_keys=True, indent=2), encoding="utf-8")
  262|     # Wall-clock / environment provenance lives separately (keeps the body byte-comparable).
  263|     manifest = {
  264|         "generated_at": datetime.now(timezone.utc).isoformat(),
  265|         "git_commit": _git_commit(),
  266|         "config_sha256": cfg.sha256(),
  267|     }
  268|     (out_dir / "qualify_weekly_sweep_manifest.json").write_text(
  269|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  270| 
  271|     _print_table(report_doc)
  272|     safe_print(f"\n-> {out_dir / 'qualify_weekly_sweep.json'}")
  273|     return 0

### scripts.research.qualify_weekly_sweep:_run  (scripts/research/qualify_weekly_sweep.py:152-190)
  152| def _run(cfg_path: str, ws_cfg: dict) -> tuple[ResearchConfig, dict]:
  153|     cfg = ResearchConfig.from_file(cfg_path)
  154|     runner = HypothesisRunner(cfg)
  155|     cost = CostModel(cfg.round_trip_bps)
  156|     agg = EdgeAggregator()
  157|     qcfg = QualConfig.from_research_config(cfg)
  158| 
  159|     csv_map = _csv_map(cfg, FX)
  160|     if not csv_map:
  161|         raise SystemExit(f"No CSVs matched {cfg.pattern} in {cfg.data_dir} for {FX}")
  162|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
  163| 
  164|     per_by_hyp: dict[str, dict] = {CANDIDATE: _weekly_sweep_per_instrument(cfg, ws_cfg, csv_map)}
  165|     for name in control_names:
  166|         per_by_hyp[name] = runner.collect(name, csv_map)
  167| 
  168|     family: dict[str, dict] = {}
  169|     for scope in SCOPES:
  170|         wanted = FX if scope == "POOLED" else [scope]
  171|         scope_instruments = [i for i in wanted if i in csv_map]
  172|         win_name, win_rrs, win_exp = _winning_control(
  173|             per_by_hyp, control_names, scope_instruments, agg, cost)
  174| 
  175|         per = {i: per_by_hyp[CANDIDATE][i] for i in scope_instruments}
  176|         outs = [o for v in per.values() for o in v]
  177|         report = agg.aggregate(CANDIDATE, sorted(scope_instruments), outs, cost_model=cost)
  178|         state = evaluate_pre_bh(report, per, win_name, win_rrs, win_exp, qcfg, cost)
  179| 
  180|         bh_inputs = {CANDIDATE: state.p_value} if state.passed_1_to_6 else {}
  181|         bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  182|         final = finalize(state, bh_survivors, qcfg)
  183| 
  184|         family[scope] = {
  185|             "winning_control": win_name,
  186|             "winning_control_exp": round(win_exp, 6),
  187|             "hypotheses": {CANDIDATE: dataclasses.asdict(final)},
  188|             "regime_breakdown": _regime_breakdown(outs, agg, cost),
  189|         }
  190|     return cfg, family

### scripts.research.qualify_weekly_sweep:_weekly_sweep_per_instrument  (scripts/research/qualify_weekly_sweep.py:99-123)
   99| def _weekly_sweep_per_instrument(
  100|     cfg: ResearchConfig, ws_cfg: dict, csv_map: dict[str, str]
  101| ) -> dict[str, list]:
  102|     """Per-instrument Outcomes for `weekly_sweep_reversal`, one freshly-configured hypothesis
  103|     instance per instrument (carries that instrument's own derived weekly mask) -- see the
  104|     module docstring for why `HypothesisRunner.collect()` cannot be used here directly."""
  105|     runner = HypothesisRunner(cfg)
  106|     per_instrument: dict[str, list] = {}
  107|     for instrument in sorted(csv_map):
  108|         candles = runner._load_candles(csv_map[instrument], instrument)
  109|         mask = derive_weekly_mask((c.timestamp for c in candles), presence_min=0.5)
  110|         from features.market_calendar import calendar_for_instrument
  111|         hyp = WeeklySweepReversal(
  112|             min_accumulation_bars=ws_cfg["min_accumulation_bars"],
  113|             sl_range_frac=ws_cfg["sl_range_frac"],
  114|             atr_period=ws_cfg["atr_period"],
  115|             max_intraweek_gap_minutes=ws_cfg["max_intraweek_gap_minutes"],
  116|             regime_tercile_window=ws_cfg["regime_tercile_window"],
  117|             check_week_validity=ws_cfg["check_week_validity"],
  118|             weekly_mask=mask,
  119|             calendar=calendar_for_instrument(instrument),   # clock contract: instrument's market calendar
  120|         )
  121|         _, outs = runner.run_instrument(hyp, csv_map[instrument], instrument)
  122|         per_instrument[instrument] = outs
  123|     return per_instrument

### scripts.research.qualify_weekly_sweep:_regime_breakdown  (scripts/research/qualify_weekly_sweep.py:129-149)
  129| def _regime_breakdown(outcomes: list, agg: EdgeAggregator, cost: CostModel) -> dict:
  130|     """Diagnostic-only Direction x Vol 3x3 breakdown of `outcomes` -- NOT a gate: no
  131|     permutation test, no BH correction, no OOS split per cell (small-N would make per-cell
  132|     significance meaningless). Mirrors Program 6b's diagnostics-appendix discipline
  133|     (information is not authority, CLAUDE.md section 6.5)."""
  134|     cells: dict[str, list] = {}
  135|     for o in outcomes:
  136|         raw = o.signal.meta.get("direction_vol_cell", "UNKNOWN/UNKNOWN")
  137|         direction_raw, _, vol = raw.partition("/")
  138|         cell = f"{_collapse_direction(direction_raw)}/{vol or 'UNKNOWN'}"
  139|         cells.setdefault(cell, []).append(o)
  140| 
  141|     breakdown: dict[str, dict] = {}
  142|     for cell, outs in sorted(cells.items()):
  143|         rep = agg.aggregate(CANDIDATE, [], outs, cost_model=cost)
  144|         breakdown[cell] = {
  145|             "n": rep.n, "wins": rep.wins,
  146|             "profit_factor": rep.profit_factor,
  147|             "expectancy_rr": rep.expectancy_rr,
  148|         }
  149|     return breakdown

### scripts.research.qualify_weekly_sweep:_print_table  (scripts/research/qualify_weekly_sweep.py:196-226)
  196| def _print_table(report_doc: dict) -> None:
  197|     safe_print("\nQUALIFY-WEEKLY-SWEEP (Program 8) — per-instrument first, pooled last "
  198|                "(intrabar_fixed, 12bps; alpha=0.05)\n")
  199|     header = f"| {'Scope':10s} | {'n':>7s} | {'PF':>8s} | {'E(net)':>9s} | {'p':>8s} | {'Verdict':12s} |"
  200|     sep = "|" + "-" * 12 + "|" + "-" * 9 + "|" + "-" * 10 + "|" + "-" * 11 + "|" + "-" * 10 + "|" + "-" * 14 + "|"
  201|     safe_print(header)
  202|     safe_print(sep)
  203|     for scope in report_doc["scope_order"]:
  204|         r = report_doc["scopes"][scope]["hypotheses"][report_doc["candidate"]]
  205|         safe_print(
  206|             f"| {scope:10s} | {r['n']:7d} | {r['profit_factor']:8.3f} | "
  207|             f"{r['expectancy_rr']:+9.4f} | {r['p_value']:8.4f} | {r['verdict']:12s} |")
  208|     safe_print(sep)
  209| 
  210|     promoted = [
  211|         scope for scope in report_doc["scope_order"]
  212|         if report_doc["scopes"][scope]["hypotheses"][report_doc["candidate"]]["verdict"] == "PROMOTE"
  213|     ]
  214|     safe_print(f"\nPROMOTE: {promoted or 'none'}")
  215| 
  216|     safe_print("\nDirection x Vol regime breakdown (POOLED scope, diagnostic only — not a gate):\n")
  217|     rb = report_doc["scopes"]["POOLED"]["regime_breakdown"]
  218|     header2 = f"| {'Cell':16s} | {'n':>6s} | {'wins':>6s} | {'PF':>8s} | {'E(net)':>9s} |"
  219|     sep2 = "|" + "-" * 18 + "|" + "-" * 8 + "|" + "-" * 8 + "|" + "-" * 10 + "|" + "-" * 11 + "|"
  220|     safe_print(header2)
  221|     safe_print(sep2)
  222|     for cell, stats in sorted(rb.items()):
  223|         safe_print(
  224|             f"| {cell:16s} | {stats['n']:6d} | {stats['wins']:6d} | "
  225|             f"{stats['profit_factor']:8.3f} | {stats['expectancy_rr']:+9.4f} |")
  226|     safe_print(sep2)
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.qualify_matrix:csv_map  src/research/qualify_matrix.py:28  `def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:`  - {instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
- research.qualify_matrix:winning_control  src/research/qualify_matrix.py:41  `def winning_control(`  - Highest pooled NET-expectancy control over the scope (== cli.cmd_qualify semantics).
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).
- data_ingestion.session_autoderive:derive_weekly_mask  src/data_ingestion/session_autoderive.py:35  `def derive_weekly_mask(`  - Set of (weekday, minute_of_day) slots the provider NORMALLY trades.
TRIVIAL (omitted, <= 4 lines): _collapse_direction

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.from_file[3], ?.sha256[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0529 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0529 (tier D) - root scripts.research.qualify_xauusd:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> _run_family -> _guarded_csv_map -> _winning_control -> _print_table
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_xauusd:main  (scripts/research/qualify_xauusd.py:183-227)
  183| def main(argv: list[str] | None = None) -> int:
  184|     ap = argparse.ArgumentParser(prog="qualify_xauusd",
  185|                                  description="Non-promotable M4 research pass on the XAUUSD frozen candidate")
  186|     ap.add_argument("--family", choices=["toy", "spine", "both"], default="both")
  187|     ap.add_argument("--permutations", type=int, default=None, help="override permutation budget")
  188|     ap.add_argument("--out", default="results/research/qualification_xauusd")
  189|     args = ap.parse_args(argv)
  190| 
  191|     doc = run(permutations=args.permutations, family=args.family)
  192| 
  193|     out_dir = Path(args.out)
  194|     out_dir.mkdir(parents=True, exist_ok=True)
  195|     (out_dir / "qualify_xauusd.json").write_text(json.dumps(doc, sort_keys=True, indent=2), encoding="utf-8")
  196| 
  197|     verdicts = {fam: {n: r["verdict"] for n, r in doc["families"][fam]["hypotheses"].items()}
  198|                 for fam in doc["families"]}
  199|     assertions = {
  200|         "non_promotable": True,
  201|         "corpus_status": doc["corpus_status"],
  202|         "validation_lens": doc["validation_lens"],
  203|         "backtest_engine_gate": doc["backtest_engine_gate"],
  204|         "prod_version": PROD_VERSION if "spine" in doc["families"] else None,
  205|         "verdicts": verdicts,
  206|         "note": "UNTRUSTED_RAW research pass on a FROZEN_CANDIDATE corpus; no edge/economic claim (D-04, §6.5)",
  207|     }
  208|     manifest = build_manifest(
  209|         command="python scripts/research/qualify_xauusd.py",
  210|         argv=sys.argv,
  211|         validation_lens=doc["validation_lens"],
  212|         exit_model="intrabar_fixed",
  213|         cost_model_bps=int(doc.get("round_trip_bps", 12)),
  214|         label_source="forward_walk_intrabar_fixed",
  215|         instruments=[INSTRUMENT],
  216|         timeframe="M15",
  217|         data_source="local_csv_mt5",
  218|         network="none",
  219|         dry_run=True,
  220|         intended_work_item_id="WI-004",
  221|     )
  222|     run_dir = RUNS_DIR / manifest["run_id"]
  223|     write_run(run_dir, manifest, assertions)
  224| 
  225|     _print_table(doc)
  226|     safe_print(f"\n-> {out_dir / 'qualify_xauusd.json'}  | manifest -> {run_dir}")
  227|     return 0

### scripts.research.qualify_xauusd:run  (scripts/research/qualify_xauusd.py:131-164)
  131| def run(permutations: int | None = None, csv_map: dict[str, str] | None = None,
  132|         family: str = "both") -> dict:
  133|     """Run the XAUUSD toy and/or spine family M4 pass. Returns the deterministic report doc.
  134| 
  135|     `csv_map` (toy only) may be a truncated slice of the guarded corpus for a fast plumbing SMOKE; the
  136|     spine family ALWAYS uses the full guarded corpus (index alignment with ProductionSpineSource).
  137|     """
  138|     families: dict[str, dict] = {}
  139|     base_cfg: ResearchConfig | None = None
  140|     if family in ("toy", "both"):
  141|         base_cfg, families["toy"] = _run_family(TOY_CANDIDATES, permutations, csv_map, is_spine=False)
  142|     if family in ("spine", "both"):
  143|         cfg, families["spine"] = _run_family(SPINE_CANDIDATES, permutations, None, is_spine=True)
  144|         base_cfg = base_cfg or cfg
  145| 
  146|     gate = os.environ.get("BACKTEST_ENGINE_GATE")
  147|     lens = ("crt_only_gate_off" if gate == "0"
  148|             else "fusion_gate_on" if gate in ("1", "true", "True")
  149|             else f"gate_{gate}")
  150|     return {
  151|         "qualification_version": QUALIFICATION_VERSION,
  152|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  153|         "bh_method_version": BH_METHOD_VERSION,
  154|         "alpha": QualConfig.from_research_config(base_cfg).significance_alpha,
  155|         "universe": [INSTRUMENT],
  156|         "corpus_path": _guarded_csv_map()[INSTRUMENT].replace("\\", "/"),
  157|         "corpus_status": PHASE1_STATUS,
  158|         "non_promotable": True,
  159|         "validation_lens": lens,
  160|         "backtest_engine_gate": gate,
  161|         "authority_note": authority_status_note(),
  162|         **provenance_block(base_cfg.exit_model, base_cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  163|         "families": families,
  164|     }

### scripts.research.qualify_xauusd:_run_family  (scripts/research/qualify_xauusd.py:84-128)
   84| def _run_family(candidates, permutations, csv_map, *, is_spine: bool) -> tuple[ResearchConfig, dict]:
   85|     cfg_path = SPINE_CONFIG if is_spine else TOY_CONFIG
   86|     if is_spine:
   87|         # ProductionSpineSource reads spine.prod_version/universe from THIS config; pin it. The spine
   88|         # source loads via its own _resolve_csv -> CandleLoader guard -> the SAME frozen candidate, and
   89|         # indexes entries against the FULL corpus, so the spine family always uses the full guarded map
   90|         # (never a truncated slice) to keep index alignment.
   91|         os.environ["RESEARCH_SPINE_CONFIG"] = SPINE_CONFIG
   92|         csv_map = _guarded_csv_map()
   93|     else:
   94|         csv_map = csv_map or _guarded_csv_map()
   95| 
   96|     cfg = ResearchConfig.from_file(cfg_path)
   97|     runner = HypothesisRunner(cfg)
   98|     cost = CostModel(cfg.round_trip_bps)
   99|     agg = EdgeAggregator()
  100|     qcfg = QualConfig.from_research_config(cfg)
  101|     if permutations is not None:
  102|         qcfg = dataclasses.replace(qcfg, n_permutations=permutations)
  103| 
  104|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
  105|     per_by_hyp = {name: runner.collect(name, csv_map) for name in candidates + control_names}
  106|     win_name, win_rrs, win_exp = _winning_control(per_by_hyp, control_names, agg, cost)
  107| 
  108|     states = {}
  109|     for name in candidates:
  110|         outs = per_by_hyp[name].get(INSTRUMENT, [])
  111|         report = agg.aggregate(name, [INSTRUMENT], outs, cost_model=cost)
  112|         states[name] = evaluate_pre_bh(report, {INSTRUMENT: outs},
  113|                                        win_name, win_rrs, win_exp, qcfg, cost)
  114|     bh_inputs = {n: st.p_value for n, st in states.items() if st.passed_1_to_6}
  115|     bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  116|     finals = {n: dataclasses.asdict(finalize(st, bh_survivors, qcfg)) for n, st in states.items()}
  117| 
  118|     family = {
  119|         "config_path": cfg_path,
  120|         "config_sha256": cfg.sha256(),
  121|         "permutation_count": qcfg.n_permutations,
  122|         "winning_control": win_name,
  123|         "winning_control_exp": round(win_exp, 6),
  124|         "hypotheses": {n: finals[n] for n in sorted(finals)},
  125|     }
  126|     if is_spine:
  127|         family["prod_version"] = PROD_VERSION
  128|     return cfg, family

### scripts.research.qualify_xauusd:_winning_control  (scripts/research/qualify_xauusd.py:71-81)
   71| def _winning_control(per_by_hyp, control_names, agg, cost):
   72|     win_name, win_rrs, win_exp = "none", [], float("-inf")
   73|     for name in sorted(control_names):
   74|         outs = per_by_hyp[name].get(INSTRUMENT, [])
   75|         rrs = _net_rrs(outs, cost)
   76|         rep = agg.aggregate(name, [INSTRUMENT], outs, cost_model=cost)
   77|         if rep.expectancy_rr > win_exp:
   78|             win_name, win_rrs, win_exp = name, rrs, rep.expectancy_rr
   79|     if win_exp == float("-inf"):
   80|         win_name, win_rrs, win_exp = "none", [], 0.0
   81|     return win_name, win_rrs, win_exp

### scripts.research.qualify_xauusd:_print_table  (scripts/research/qualify_xauusd.py:167-180)
  167| def _print_table(doc: dict) -> None:
  168|     safe_print(f"\nQUALIFY-XAUUSD (NON-PROMOTABLE; {doc['corpus_status']}; lens={doc['validation_lens']}) "
  169|                f"— intrabar_fixed, {doc.get('round_trip_bps', '?')}bps; alpha={doc['alpha']}\n")
  170|     safe_print(f"| {'Family':6s} | {'Hypothesis':18s} | {'n':>7s} | {'PF':>8s} | {'E(net)':>9s} | {'p':>8s} | {'Verdict':12s} |")
  171|     promoted = []
  172|     for fam in ("toy", "spine"):
  173|         if fam not in doc["families"]:
  174|             continue
  175|         for name, r in doc["families"][fam]["hypotheses"].items():
  176|             safe_print(f"| {fam:6s} | {name:18s} | {r['n']:7d} | {r['profit_factor']:8.3f} | "
  177|                        f"{r['expectancy_rr']:+9.4f} | {r['p_value']:8.4f} | {r['verdict']:12s} |")
  178|             if r["verdict"] == "PROMOTE":
  179|                 promoted.append(f"{fam}:{name}")
  180|     safe_print(f"\nPROMOTE: {promoted or 'none'}   (research-only; no edge claim)")
STUBS (callees outside this flow - signature + first docstring line only)
- utils.run_manifest:build_manifest  src/utils/run_manifest.py:74  `def build_manifest(**fields: Any) -> dict[str, Any]:`  - Build a fully-populated manifest. Raises ManifestFieldError if any required field is absent.
- utils.run_manifest:write_run  src/utils/run_manifest.py:111  `def write_run(run_dir: Path | str, manifest: dict[str, Any],`  - Write run_manifest.json + assertions.json + RUN_SHA256.txt. Returns the written paths.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- data_ingestion.xauusd_phase1_candidate:authority_status_note  src/data_ingestion/xauusd_phase1_candidate.py:265  `def authority_status_note() -> str:`  - Machine/human note: frozen candidate is not production-authoritative.
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
TRIVIAL (omitted, <= 4 lines): _guarded_csv_map

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.from_file[3], ?.sha256[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0530 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0530 (tier D) - root scripts.research.qualify_zone_topk:_InjectZoneGate.__enter__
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _InjectZoneGate.__enter__ -> _InjectZoneGate.__exit__ [i] -> _CannedSpineSource.__init__ [i] -> _winning_control [i] -> _delta [i] -> _print_summary [i] -> _CannedSpineSource.entries [i]
- Called from: scripts.research.qualify_zone_topk:_m4_for_cell, scripts.research.qualify_zone_topk:main
KNOWN (already recorded - do NOT re-report these):
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_zone_topk:_InjectZoneGate.__enter__  (scripts/research/qualify_zone_topk.py:102-119)
  102|     def __enter__(self):
  103|         orig = _pc.get_prod_section
  104|         tk, cmn, csm = self.cell
  105| 
  106|         def patched(name, *args, **kwargs):
  107|             sec = orig(name, *args, **kwargs)
  108|             if name == "engine_runner":
  109|                 sec = copy.deepcopy(sec)
  110|                 zg = dict(sec.get("feature_cluster_similarity", {}))
  111|                 zg["top_k"] = tk
  112|                 zg["cluster_min_n"] = cmn
  113|                 zg["cluster_spread_max"] = csm
  114|                 sec["feature_cluster_similarity"] = zg
  115|             return sec
  116| 
  117|         self._orig = orig
  118|         _pc.get_prod_section = patched
  119|         return self

### scripts.research.qualify_zone_topk:_winning_control  (scripts/research/qualify_zone_topk.py:203-214)
  203| def _winning_control(per_by_hyp, control_names, scope_instruments, agg, cost):
  204|     win_name, win_rrs, win_exp = "none", [], float("-inf")
  205|     for name in sorted(control_names):
  206|         per = {i: per_by_hyp[name][i] for i in scope_instruments}
  207|         rrs = [r for outs in per.values() for r in _net_rrs(outs, cost)]
  208|         rep = agg.aggregate(name, sorted(scope_instruments),
  209|                             [o for outs in per.values() for o in outs], cost_model=cost)
  210|         if rep.expectancy_rr > win_exp:
  211|             win_name, win_rrs, win_exp = name, rrs, rep.expectancy_rr
  212|     if win_exp == float("-inf"):
  213|         win_name, win_rrs, win_exp = "none", [], 0.0
  214|     return win_name, win_rrs, win_exp

### scripts.research.qualify_zone_topk:_print_summary  (scripts/research/qualify_zone_topk.py:429-457)
  429| def _print_summary(body: dict) -> None:
  430|     safe_print("\nΔG001 SUMMARY — Layer-1 expectancy_r (spine goal_report) vs baseline; "
  431|                "Layer-2 = M4 POOLED verdict\n")
  432|     base = body["baseline_cell"]
  433|     safe_print(f"baseline cell = top_k {base['top_k']} / min_n {base['cluster_min_n']} / "
  434|                f"spread {base['cluster_spread_max']}")
  435|     header = (f"| {'cell':16s} | {'inst':8s} | {'trades':>6s} | {'E_r':>9s} | "
  436|               f"{'dE_r':>9s} | {'entries':>7s} | {'M4(pooled)':10s} |")
  437|     safe_print(header)
  438|     safe_print("|------------------|----------|--------|-----------|-----------|---------|------------|")
  439|     for cid, cr in body["cells"].items():
  440|         pooled = cr["layer2_m4"].get("POOLED", {})
  441|         verdict = pooled.get("verdict", "-")
  442|         for inst in body["instruments"]:
  443|             l1 = cr["layer1_g001"].get(inst, {})
  444|             if "error" in l1:
  445|                 safe_print(f"| {cid:16s} | {inst:8s} | {'ERR':>6s} | {'-':>9s} | "
  446|                            f"{'-':>9s} | {'-':>7s} | {verdict:10s} |")
  447|                 continue
  448|             d = cr["delta_g001_vs_baseline"].get(inst, {})
  449|             de = d.get("d_expectancy_r", 0.0)
  450|             safe_print(f"| {cid:16s} | {inst:8s} | {l1.get('approved_trades',0):6d} | "
  451|                        f"{l1.get('expectancy_r',0.0):+9.4f} | {de:+9.4f} | "
  452|                        f"{cr['entry_counts'].get(inst,0):7d} | {verdict:10s} |")
  453|     promoted = [f"{cid}@{sc}"
  454|                 for cid, cr in body["cells"].items()
  455|                 for sc, r in cr["layer2_m4"].items()
  456|                 if r.get("verdict") == "PROMOTE"]
  457|     safe_print(f"\nM4 PROMOTE: {promoted or 'none'}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualification:_net_rrs  src/research/qualification.py:69  `def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:`  - Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
TRIVIAL (omitted, <= 4 lines): _InjectZoneGate.__exit__, _CannedSpineSource.__init__, _delta, _CannedSpineSource.entries

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2]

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

