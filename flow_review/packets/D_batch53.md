EPIC-86 TIER D batch 53 (wave D1): 5 flows, ~1227 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0531 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0531 (tier D) - root scripts.research.qualify_zone_topk:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _selfcheck -> _run_spine_once -> _resolve_csv -> _InjectZoneGate.__init__ -> _cells -> _cell_id -> _m4_for_cell
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-036: zone_gate top_k / cluster knobs are TUNABLE but INERT — ΔG001 ≡ 0 (mechanism CORRECTED; live-path now tested)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_zone_topk:main  (scripts/research/qualify_zone_topk.py:310-426)
  310| def main(argv: list[str] | None = None) -> int:
  311|     p = argparse.ArgumentParser(prog="qualify_zone_topk",
  312|                                 description="Measure ΔG001 of the feature_cluster_similarity knobs (crypto majors).")
  313|     p.add_argument("--stage", choices=["A", "B"], default="A")
  314|     p.add_argument("--instruments", nargs="*", default=MAJORS)
  315|     p.add_argument("--out", default="results/research/zone_topk_sweep")
  316|     p.add_argument("--no-selfcheck", action="store_true")
  317|     args = p.parse_args(argv)
  318| 
  319|     os.environ["RESEARCH_SPINE_CONFIG"] = SPINE_CONFIG          # tp_target for _parse_trades
  320|     logging.getLogger("CRT").setLevel(logging.ERROR)           # spine is deterministic; hush
  321|     logging.getLogger("ENGINE_RUNNER").setLevel(logging.ERROR)
  322| 
  323|     _spine_block = json.loads(Path(SPINE_CONFIG).read_text(encoding="utf-8")).get("spine", {})
  324|     version = _spine_block.get("prod_version") or _bt.PROD_VERSION
  325|     instruments = [i for i in args.instruments if (Path("data") / f"{i}_M15.csv").exists()]
  326|     if not instruments:
  327|         raise SystemExit(f"no data CSVs for {args.instruments}")
  328| 
  329|     out_dir = Path(args.out)
  330|     out_dir.mkdir(parents=True, exist_ok=True)
  331|     spine_root = out_dir / "_spine"
  332| 
  333|     # ── V0 self-check ─────────────────────────────────────────────────────────
  334|     selfcheck = None
  335|     if not args.no_selfcheck:
  336|         safe_print("V0 self-check (injection neutrality at defaults)…")
  337|         selfcheck = _selfcheck(version, spine_root, instruments[0])
  338|         safe_print(f"  {selfcheck['instrument']}: byte_identical={selfcheck['byte_identical']} "
  339|                    f"(unpatched={selfcheck['unpatched_sha'][:12]} "
  340|                    f"patched={selfcheck['patched_default_sha'][:12]})")
  341|         if not selfcheck["byte_identical"]:
  342|             raise SystemExit("V0 self-check FAILED — get_prod_section wrap is not neutral at "
  343|                              "defaults. STOP (do not trust ΔG001).")
  344| 
  345|     # ── sweep ─────────────────────────────────────────────────────────────────
  346|     cells = _cells(args.stage)
  347|     safe_print(f"\nStage {args.stage}: {len(cells)} cells × {len(instruments)} instruments "
  348|                f"(baseline={BASELINE})\n")
  349|     cell_results: dict[str, dict] = {}
  350|     base_layer1: dict[str, dict] = {}     # baseline metrics per instrument (ΔG001 reference)
  351| 
  352|     for cell in cells:
  353|         cid = _cell_id(cell)
  354|         safe_print(f"[cell {cid}] top_k={cell[0]} cluster_min_n={cell[1]} spread_max={cell[2]}")
  355|         layer1_by_inst: dict[str, dict] = {}
  356|         entries_by_inst: dict[str, dict] = {}
  357|         sha_by_inst: dict[str, str] = {}
  358|         with _InjectZoneGate(cell):
  359|             for inst in instruments:
  360|                 try:
  361|                     l1, entries, sha = _run_spine_once(
  362|                         inst, version, spine_root / cid / inst)
  363|                     layer1_by_inst[inst] = l1
  364|                     entries_by_inst[inst] = entries
  365|                     sha_by_inst[inst] = sha
  366|                     safe_print(f"    {inst}: trades={l1['approved_trades']} "
  367|                                f"E_r={l1['expectancy_r']:+.4f} PF={l1['profit_factor']:.3f} "
  368|                                f"entries={len(entries)} goal={l1['goal_decision']}")
  369|                 except Exception as e:                                   # noqa: BLE001
  370|                     safe_print(f"    {inst}: ERROR {e}")
  371|                     layer1_by_inst[inst] = {"error": str(e)}
  372|         # Layer 2 — M4 over the cell's entries (skip instruments that errored).
  373|         ok_inst = [i for i in instruments if entries_by_inst.get(i) is not None
  374|                    and "error" not in layer1_by_inst.get(i, {})]
  375|         m4 = _m4_for_cell({i: entries_by_inst[i] for i in ok_inst}, ok_inst) if ok_inst else {}
  376| 
  377|         if cell == BASELINE:
  378|             base_layer1 = layer1_by_inst
  379|         deltas = {
  380|             inst: (_delta(layer1_by_inst[inst], base_layer1[inst])
  381|                    if inst in base_layer1 and "error" not in layer1_by_inst.get(inst, {})
  382|                    and "error" not in base_layer1.get(inst, {}) else {})
  383|             for inst in instruments
  384|         }
  385|         cell_results[cid] = {
  386|             "cell": {"top_k": cell[0], "cluster_min_n": cell[1], "cluster_spread_max": cell[2]},
  387|             "layer1_g001": layer1_by_inst,
  388|             "delta_g001_vs_baseline": deltas,
  389|             "entry_counts": {i: len(entries_by_inst.get(i, {})) for i in instruments},
  390|             "trades_sha": sha_by_inst,
  391|             "layer2_m4": m4,
  392|         }
  393| 
  394|     # ── deterministic body + manifest ─────────────────────────────────────────
  395|     rc = ResearchConfig.from_file(SPINE_CONFIG)
  396|     body = {
  397|         "experiment": "zone_topk_g001",
  398|         "stage": args.stage,
  399|         "baseline_cell": {"top_k": BASELINE[0], "cluster_min_n": BASELINE[1],
  400|                           "cluster_spread_max": BASELINE[2]},
  401|         "instruments": instruments,
  402|         "prod_version": version,
  403|         "qualification_version": QUALIFICATION_VERSION,
  404|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  405|         "bh_method_version": BH_METHOD_VERSION,
  406|         "permutation_count": rc.q_n_permutations,
  407|         "alpha": rc.q_significance_alpha,
  408|         "spine_config_sha256": rc.sha256(),
  409|         **provenance_block(rc.exit_model, rc.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  410|         "selfcheck": selfcheck,
  411|         "cells": cell_results,
  412|     }
  413|     body_json = json.dumps(body, sort_keys=True, indent=2)
  414|     body_sha = hashlib.sha256(body_json.encode("utf-8")).hexdigest()
  415|     (out_dir / "zone_topk_sweep.json").write_text(body_json, encoding="utf-8")
  416|     (out_dir / "zone_topk_sweep_manifest.json").write_text(json.dumps({
  417|         "generated_at": datetime.now(timezone.utc).isoformat(),
  418|         "git_commit": _git_commit(),
  419|         "body_sha256": body_sha,
  420|         "spine_config_sha256": rc.sha256(),
  421|     }, sort_keys=True, indent=2), encoding="utf-8")
  422| 
  423|     _print_summary(body)
  424|     safe_print(f"\nbody_sha256={body_sha}")
  425|     safe_print(f"-> {out_dir / 'zone_topk_sweep.json'}")
  426|     return 0

### scripts.research.qualify_zone_topk:_selfcheck  (scripts/research/qualify_zone_topk.py:289-298)
  289| def _selfcheck(version: str, root: Path, instrument: str = "BNBUSDT") -> dict:
  290|     """Injection-neutrality gate: an UNPATCHED run and a PATCHED-default run must produce a
  291|     byte-identical trade ledger (the wrap is a no-op at the active-config defaults).
  292|     Uses repo-relative dirs (the Windows ReportWriter needs its run-subdir under a real path)."""
  293|     l_un, _, sha_un = _run_spine_once(instrument, version, root / "_selfcheck_unpatched")  # no patch
  294|     with _InjectZoneGate(BASELINE):
  295|         l_pa, _, sha_pa = _run_spine_once(instrument, version, root / "_selfcheck_patched")
  296|     ok = bool(sha_un) and sha_un == sha_pa
  297|     return {"instrument": instrument, "unpatched_sha": sha_un, "patched_default_sha": sha_pa,
  298|             "byte_identical": ok, "trades": l_un["approved_trades"]}

### scripts.research.qualify_zone_topk:_run_spine_once  (scripts/research/qualify_zone_topk.py:147-197)
  147| def _run_spine_once(instrument: str, version: str, out_dir: Path) -> tuple[dict, dict, str]:
  148|     """Faithful spine run (mirrors ProductionSpineSource._compute_entries). Returns
  149|     (layer1_metrics, entries_dict, trades_sha). get_prod_section must already be patched."""
  150|     csv_path = _resolve_csv(instrument)
  151|     out_dir.mkdir(parents=True, exist_ok=True)
  152|     crt_cfg = _pc.load_prod_config_from_registry(version, instrument)
  153|     cfg = _bt.BacktestConfig.from_prod_config(
  154|         instrument=instrument,
  155|         pip_size=_bt.MultiInstrumentRunner.INSTRUMENT_PIP.get(instrument, 0.0001),
  156|         crt_config=crt_cfg,
  157|         scorer_mode="calibrated",
  158|         allow_router_crt_config=False,
  159|         strategy_id="",
  160|     )
  161|     cfg.scorer_mode = "calibrated"
  162|     loader = _bt.CandleLoader(csv_path, instrument)
  163|     runner = _bt.BacktestRunner(cfg, csv_path=csv_path, overrides={"_spine_adapter": "1"})
  164|     m = runner.run(loader.stream(), loader.count(), str(out_dir))
  165| 
  166|     expectancy_r = round(float(getattr(m, "avg_rr_net", 0.0)), 6)             # goal expectancy_r
  167|     trades_per_month = round(float(getattr(m, "trades_per_month", 0.0)), 4)
  168|     win_rate = round(float(getattr(m, "win_rate", 0.0)), 4)
  169|     max_dd = round(float(getattr(m, "max_drawdown_pct", 0.0)), 4)
  170|     # Evaluate G001 directly (pure; loads the active GoalSpec) — self-contained, independent
  171|     # of whether this harness path attached goal_report to BacktestMetrics.distribution.
  172|     gr = GoalValidator.evaluate({
  173|         "trades_per_month": trades_per_month, "win_rate": win_rate,
  174|         "max_drawdown_pct": max_dd, "expectancy_r": expectancy_r, "avg_rr": expectancy_r,
  175|     }).to_dict()
  176|     crit = gr.get("criteria", []) or []
  177|     layer1 = {
  178|         "approved_trades":  int(getattr(m, "approved_trades", 0)),
  179|         "expectancy_r":     expectancy_r,
  180|         "trades_per_month": trades_per_month,
  181|         "win_rate":         win_rate,
  182|         "max_drawdown_pct": max_dd,
  183|         "profit_factor":    round(float(getattr(m, "profit_factor", 0.0)), 4),
  184|         "total_pnl_rr_net": round(float(getattr(m, "total_pnl_rr_net", 0.0)), 6),
  185|         "goal_id":          gr.get("goal_id", "UNSET"),
  186|         "goal_decision":    gr.get("decision", "DISABLED"),
  187|         "goal_pass_count":  sum(1 for c in crit if c.get("status") == "PASS"),
  188|         "goal_criteria_n":  len(crit),
  189|     }
  190| 
  191|     trades = sorted(out_dir.rglob(f"{instrument}_trades.csv"), key=lambda p: p.stat().st_mtime)
  192|     if not trades:
  193|         return layer1, {}, ""
  194|     trades_path = trades[-1]
  195|     trades_sha = hashlib.sha256(trades_path.read_bytes()).hexdigest()
  196|     entries = ProductionSpineSource()._parse_trades(trades_path, instrument)  # reuse parser
  197|     return layer1, entries, trades_sha

### scripts.research.qualify_zone_topk:_cells  (scripts/research/qualify_zone_topk.py:266-280)
  266| def _cells(stage: str) -> list[tuple[int, int, float]]:
  267|     if stage == "A":
  268|         cells = [(tk, 2, 0.15) for tk in STAGE_A_TOPK]
  269|     else:
  270|         cells = [(tk, mn, sp) for tk, mn, sp in
  271|                  itertools.product(STAGE_B_TOPK, STAGE_B_MINN, STAGE_B_SPREAD)]
  272|     if BASELINE not in cells:
  273|         cells.insert(0, BASELINE)
  274|     # baseline first (so ΔG001 reference is computed up front), then the rest, deduped.
  275|     ordered = [BASELINE] + [c for c in cells if c != BASELINE]
  276|     seen, uniq = set(), []
  277|     for c in ordered:
  278|         if c not in seen:
  279|             seen.add(c); uniq.append(c)
  280|     return uniq

### scripts.research.qualify_zone_topk:_m4_for_cell  (scripts/research/qualify_zone_topk.py:217-260)
  217| def _m4_for_cell(entries_by_inst: dict[str, dict], instruments: list[str]) -> dict:
  218|     """Run gates 1–7 for the spine (canned entries) across per-instrument + POOLED scopes."""
  219|     cfg = ResearchConfig.from_file(SPINE_CONFIG)
  220|     runner = HypothesisRunner(cfg)
  221|     cost = CostModel(cfg.round_trip_bps)
  222|     agg = EdgeAggregator()
  223|     qcfg = QualConfig.from_research_config(cfg)
  224| 
  225|     # Inject the cell's entries as the registry's spine instance (no backtest re-run).
  226|     HYPOTHESIS_REGISTRY["spine"] = SpineHypothesis(source=_CannedSpineSource(entries_by_inst))
  227| 
  228|     csv_map = {i: _resolve_csv(i) for i in instruments}
  229|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
  230| 
  231|     per_by_hyp: dict[str, dict] = {}
  232|     for name in ["spine"] + control_names:
  233|         per_by_hyp[name] = runner.collect(name, csv_map)
  234| 
  235|     scopes = [i for i in instruments] + [SCOPES_TAIL]
  236|     out: dict[str, dict] = {}
  237|     for scope in scopes:
  238|         wanted = instruments if scope == SCOPES_TAIL else [scope]
  239|         scope_instruments = [i for i in wanted if i in csv_map]
  240|         win_name, win_rrs, win_exp = _winning_control(
  241|             per_by_hyp, control_names, scope_instruments, agg, cost)
  242|         per = {i: per_by_hyp["spine"][i] for i in scope_instruments}
  243|         report = agg.aggregate("spine", sorted(scope_instruments),
  244|                                [o for outs in per.values() for o in outs], cost_model=cost)
  245|         state = evaluate_pre_bh(report, per, win_name, win_rrs, win_exp, qcfg, cost)
  246|         bh = benjamini_hochberg({"spine": state.p_value} if state.passed_1_to_6 else {},
  247|                                 qcfg.significance_alpha)
  248|         final = finalize(state, bh, qcfg)
  249|         out[scope] = {
  250|             "n": final.n,
  251|             "profit_factor": final.profit_factor,
  252|             "expectancy_rr": final.expectancy_rr,
  253|             "p_value": final.p_value,
  254|             "baseline_name": final.baseline_name,
  255|             "baseline_delta": final.baseline_delta,
  256|             "oos_retention": final.oos_retention,
  257|             "verdict": final.verdict,
  258|             "reject_reasons": final.reject_reasons,
  259|         }
  260|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- scripts.research.qualify_zone_topk:_delta  scripts/research/qualify_zone_topk.py:304  `def _delta(cell_m: dict, base_m: dict) -> dict:`
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- scripts.research.qualify_zone_topk:_print_summary  scripts/research/qualify_zone_topk.py:429  `def _print_summary(body: dict) -> None:`
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- research.adapters.spine_signal_source:ProductionSpineSource.__init__  src/research/adapters/spine_signal_source.py:109  `def __init__(self, config_path: str | None = None, *,`
- research.adapters.spine_signal_source:ProductionSpineSource._parse_trades  src/research/adapters/spine_signal_source.py:228  `def _parse_trades(self, path: Path, instrument: str) -> dict[int, SpineEntry]:`
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.hypotheses.spine_hypothesis:SpineHypothesis.__init__  src/research/hypotheses/spine_hypothesis.py:44  `def __init__(self, source=None, atr_period: int = 14):`
TRIVIAL (omitted, <= 4 lines): _resolve_csv, _InjectZoneGate.__init__, _cell_id

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.evaluate[10], ?.from_file[3], ?.from_prod_config[33], ?.sha256[2], ?.stream[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0533 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0533 (tier D) - root scripts.research.rerun_xau_metals_m4:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_runner
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.rerun_xau_metals_m4:main  (scripts/research/rerun_xau_metals_m4.py:23-173)
   23| def main() -> int:
   24|     n_perm = 2000
   25|     if len(sys.argv) > 1:
   26|         n_perm = int(sys.argv[1])
   27| 
   28|     mod = _load_runner()
   29|     from research.xau_metals_protocol import (
   30|         assert_control_acceptance,
   31|         load_protocol,
   32|         protocol_sha256,
   33|     )
   34| 
   35|     protocol = load_protocol()
   36|     psha = protocol_sha256()
   37|     out_dir = ROOT / protocol["outputs"]["dir"]
   38|     units_path = out_dir / "units_scored.jsonl"
   39|     if not units_path.exists():
   40|         print(f"ERROR: missing {units_path}", file=sys.stderr)
   41|         return 2
   42| 
   43|     units = [
   44|         json.loads(line)
   45|         for line in units_path.read_text(encoding="utf-8").splitlines()
   46|         if line.strip()
   47|     ]
   48|     arms: dict[str, list[int]] = defaultdict(list)
   49|     for i, u in enumerate(units):
   50|         for a in u.get("arms") or []:
   51|             arms[a].append(i)
   52|     arms = dict(arms)
   53| 
   54|     in_top = ["nb_top_decile" in (u.get("arms") or []) for u in units]
   55|     in_rand = ["random_match_n" in (u.get("arms") or []) for u in units]
   56|     splits = [str(u["split"]) for u in units]
   57|     assert_control_acceptance(in_top=in_top, in_random=in_rand, splits=splits)
   58| 
   59|     print(f"[M4-rerun] units={len(units)} n_permutations={n_perm}")
   60|     print(f"[M4-rerun] arms={{k: len(v) for k,v in arms.items()}}".replace(
   61|         "{k: len(v) for k,v in arms.items()}",
   62|         str({k: len(v) for k, v in arms.items()}),
   63|     ))
   64| 
   65|     m4 = mod.run_m4(units, arms, protocol, n_permutations=n_perm)
   66|     for name, r in m4["results"].items():
   67|         reasons = (r.get("reject_reasons") or [])[:1]
   68|         print(
   69|             f"  {name:18s} {r['verdict']:14s} "
   70|             f"E={r.get('expectancy_rr')} PF={r.get('profit_factor')} "
   71|             f"p={r.get('p_value')} reasons={reasons}"
   72|         )
   73|     print(
   74|         f"primary={m4['primary_verdict']} any_PROMOTE={m4['cohort']['any_promote']} "
   75|         f"economic_authority=false"
   76|     )
   77| 
   78|     run_ts = mod._utc()
   79|     e1 = json.loads((out_dir / "e1_manifest.json").read_text(encoding="utf-8"))
   80|     ledger_path = out_dir / "ledger.jsonl"
   81|     cand_out = out_dir / "candidates.jsonl"
   82|     journals = sorted(out_dir.glob("journal_*.jsonl"), key=lambda p: p.stat().st_mtime)
   83|     journal = journals[-1] if journals else out_dir / "journal_missing.jsonl"
   84| 
   85|     e2_manifest = {
   86|         "phase": "E2_M4",
   87|         "protocol_id": protocol["protocol_id"],
   88|         "protocol_sha256": psha,
   89|         "run_id": f"xau_metals_v1_m4_{run_ts}",
   90|         "timestamp_utc": run_ts,
   91|         "authority": mod.AUTHORITY,
   92|         "smoke": False,
   93|         "m4_rerun_from_units": True,
   94|         "n_permutations_requested": n_perm,
   95|         "prior_run_n_permutations_note": "units built under 200-perm execute; M4 re-run independent",
   96|         **m4,
   97|         "inputs": {
   98|             "units_scored": str(units_path).replace("\\", "/"),
   99|             "units_sha256": mod._sha256_file(units_path),
  100|             "ledger": str(ledger_path).replace("\\", "/"),
  101|             "ledger_sha256": mod._sha256_file(ledger_path),
  102|             "candidates": str(cand_out).replace("\\", "/"),
  103|             "journal": str(journal).replace("\\", "/"),
  104|             "model": protocol["model"]["path"],
  105|             "model_version": protocol["model"]["version"],
  106|         },
  107|         "e1_kill_context": e1.get("kill"),
  108|         "economic_authority_granted": False,
  109|     }
  110|     e2_path = out_dir / "e2_m4_manifest.json"
  111|     payload = json.dumps(e2_manifest, indent=2, default=str)
  112|     e2_path.write_text(payload, encoding="utf-8")
  113|     (out_dir / f"e2_m4_manifest_{run_ts}.json").write_text(payload, encoding="utf-8")
  114| 
  115|     exec_path = out_dir / "EXECUTION_RECORD.json"
  116|     rec = json.loads(exec_path.read_text(encoding="utf-8"))
  117|     rec["m4_formal_n_permutations"] = n_perm
  118|     rec["m4_rerun_ts"] = run_ts
  119|     rec["primary_verdict"] = m4["primary_verdict"]
  120|     rec["any_promote"] = m4["cohort"]["any_promote"]
  121|     rec["m4_verdict_counts"] = m4["cohort"]["verdict_counts"]
  122|     rec["e3_allowed"] = m4["cohort"].get("e3_allowed", False)
  123|     rec["economic_authority_granted"] = False
  124|     exec_path.write_text(json.dumps(rec, indent=2, default=str), encoding="utf-8")
  125| 
  126|     n_train = sum(1 for u in units if u["split"] == "train")
  127|     n_oos = sum(1 for u in units if u["split"] == "oos")
  128|     lines = [
  129|         "# xau_metals_protocol_v1 — execution result",
  130|         "",
  131|         "**Run (units):** 20260722T211010Z",
  132|         f"**M4 formal re-run:** {run_ts} · **n_permutations={n_perm}** (protocol default)",
  133|         f"**protocol_sha256:** `{psha}`",
  134|         "**Authority:** RESEARCH_ONLY · `economic_authority_granted=false`",
  135|         "",
  136|         "## Population",
  137|         "",
  138|         f"- RETEST candidates scored: **{len(units)}** (train {n_train} / oos {n_oos})",
  139|         "- Control acceptance: **PASS**",
  140|         "",
  141|         "## E1 kills (unchanged from unit build)",
  142|         "",
  143|         f"- kills: {e1.get('kill', {}).get('kills_fired')}",
  144|         f"- relative: {e1.get('kill', {}).get('E1_relative', {}).get('verdict')}",
  145|         f"- absolute: {e1.get('kill', {}).get('E1_absolute', {}).get('verdict')}",
  146|         "",
  147|         f"## M4 (n_permutations={n_perm})",
  148|         "",
  149|         "| Hypothesis | Verdict | E[R] | PF | p | reject |",
  150|         "|---|---|---:|---:|---:|---|",
  151|     ]
  152|     for name, r in m4["results"].items():
  153|         reasons = r.get("reject_reasons") or []
  154|         lines.append(
  155|             f"| {name} | {r['verdict']} | {r.get('expectancy_rr')} | "
  156|             f"{r.get('profit_factor')} | {r.get('p_value')} | {reasons[:1]} |"
  157|         )
  158|     lines += [
  159|         "",
  160|         f"**Primary (`nb_top_decile`):** `{m4['primary_verdict']}`",
  161|         f"**any_PROMOTE:** {m4['cohort']['any_promote']}",
  162|         f"**E3 allowed:** {m4['cohort'].get('e3_allowed')}",
  163|         "",
  164|         "## Note",
  165|         "",
  166|         "M4 re-run reused frozen `units_scored.jsonl` from the execute path "
  167|         "(same P1–P5). Gate1 sample and gate2 expectancy do not depend on "
  168|         "permutation count; p-values/BH may differ vs the 200-perm run.",
  169|         "",
  170|     ]
  171|     (out_dir / "PROTOCOL_V1_RESULT.md").write_text("\n".join(lines), encoding="utf-8")
  172|     print(f"wrote {e2_path}")
  173|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.xau_metals_protocol:load_protocol  src/research/xau_metals_protocol.py:33  `def load_protocol(path: str | None = None) -> dict[str, Any]:`
- research.xau_metals_protocol:protocol_sha256  src/research/xau_metals_protocol.py:45  `def protocol_sha256(path: str | None = None) -> str:`
- research.xau_metals_protocol:assert_control_acceptance  src/research/xau_metals_protocol.py:193  `def assert_control_acceptance(`  - Pure acceptance check used by tests and runners.
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
TRIVIAL (omitted, <= 4 lines): _load_runner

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


============================== PACKET D-0534 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0534 (tier D) - root scripts.research.retest_divergence_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _engine_retest_raw_indices
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.retest_divergence_probe:main  (scripts/research/retest_divergence_probe.py:113-368)
  113| def main() -> int:
  114|     from features.crt_state_resolver import CRTStateResolver, build_htf_id_timeline
  115|     from features.feature_schema import CANONICAL_FEATURES
  116| 
  117|     PROBE_ROOT.mkdir(parents=True, exist_ok=True)
  118| 
  119|     print(f"[1/5] Loading frozen engine timeline from {DEFAULT_EVENTS} ...")
  120|     engine_ctx = cm.prepare_engine_context(
  121|         DEFAULT_OHLCV, DEFAULT_EVENTS, reference_summary_path=DEFAULT_SUMMARY
  122|     )
  123|     retest_raw_idx = set(_engine_retest_raw_indices(engine_ctx))
  124|     print(f"      engine RETEST bars (enter-state occupancy): {len(retest_raw_idx)}")
  125|     if not retest_raw_idx:
  126|         print("      NOTHING TO ATTRIBUTE -- engine has 0 RETEST bars on this replay. Abort.")
  127|         return 1
  128| 
  129|     print("[2/5] Running FeaturePipeline once (compute_enriched_frame) ...")
  130|     enriched = cm.compute_enriched_frame(DEFAULT_OHLCV)
  131|     source_indices = [int(v) for v in enriched["_src_idx"].tolist()]
  132| 
  133|     print("[3/5] Constructing resolver (shipped config, base variant == default) ...")
  134|     resolver = CRTStateResolver(instrument=INSTRUMENT)
  135|     thr = resolver._config.get("thresholds", {})
  136|     depth_max = float(thr["retest_depth_max"])
  137|     # Declared in market_crt_states.yaml but NOT read by the resolver (confirmed
  138|     # 0 occurrences by grep before this script existed) -- read directly off the
  139|     # loaded config for the "what-if" arithmetic only. Never fed back into the
  140|     # resolver's own gate.
  141|     atr_depth_fraction_declared = thr.get("retest_atr_depth_fraction")
  142|     # Confirmed absent from the resolver's vocabulary entirely (0 occurrences).
  143|     min_depth_atr_fraction_declared = thr.get("retest_min_depth_atr_fraction")
  144| 
  145|     life = thr.get("lifecycle") or {}
  146|     cph = int(life.get("htf_candles_per_range", 4))
  147|     # n_raw for HTF timeline must be the RAW stream length, not the enriched
  148|     # (post-warmup-drop) length -- mirror build_resolver_timeline exactly.
  149|     n_raw = int(_corpus_load(DEFAULT_OHLCV, sequence_check=False).n_rows)  # CH-corpus-ssot
  150|     engine_htf_ids = build_htf_id_timeline(n_raw, candles_per_htf=cph, instrument=INSTRUMENT)
  151| 
  152|     # Warmup seed (htf_range geometry only) -- mirrors build_resolver_timeline
  153|     # exactly so active_range state at inspection time matches what the F-069
  154|     # parity kernel itself measures, not a divergent bootstrap.
  155|     first_src = int(source_indices[0]) if source_indices else 0
  156|     if getattr(resolver, "_sweep_geometry", "pipeline_swing") == "htf_range" and first_src > 0:
  157|         df_raw = _corpus_load(DEFAULT_OHLCV, sequence_check=False).frame()
  158|         df_raw.columns = [c.lower() for c in df_raw.columns]
  159|         raw_o = df_raw["open"].astype(float).tolist()
  160|         raw_h = df_raw["high"].astype(float).tolist()
  161|         raw_l = df_raw["low"].astype(float).tolist()
  162|         raw_c = df_raw["close"].astype(float).tolist()
  163|         for i in range(first_src):
  164|             hid = engine_htf_ids[i] if i < len(engine_htf_ids) else None
  165|             resolver.seed_ohlc(raw_o[i], raw_h[i], raw_l[i], raw_c[i], htf_id=hid)
  166|         resolver.finalize_seed_range()
  167| 
  168|     ts_col = None
  169|     for cand in ("timestamp", "time", "datetime"):
  170|         if cand in enriched.columns:
  171|             ts_col = cand
  172|             break
  173|     if ts_col is not None:
  174|         enriched = enriched.copy()
  175|         enriched[ts_col] = pd.to_datetime(enriched[ts_col])
  176| 
  177|     rsi_ob = float(thr.get("rsi_overbought", 70.0))
  178|     rsi_os = float(thr.get("rsi_oversold", 30.0))
  179| 
  180|     print("[4/5] Sequential resolve() pass -- snapshotting resolve_metadata() "
  181|           "immediately before each resolve() call (injection=none, matching "
  182|           "F-069's primary metric) ...")
  183| 
  184|     rows: list[dict] = []
  185|     funnel_admitted = 0
  186|     funnel_rejected_precondition = 0
  187| 
  188|     for row_i, (_, row) in enumerate(enriched.iterrows()):
  189|         fv: dict[str, float] = {}
  190|         for name in CANONICAL_FEATURES:
  191|             if name in enriched.columns:
  192|                 val = row[name]
  193|                 fv[name] = 0.0 if pd.isna(val) else float(val)
  194|         for name in ("retest_flag", "displacement_flag"):
  195|             if name in enriched.columns:
  196|                 val = row[name]
  197|                 fv[name] = 0.0 if pd.isna(val) else float(val)
  198|             else:
  199|                 fv[name] = 0.0
  200|         rsi = fv.get("rsi_14", 50.0)
  201|         fv["rsi_state"] = 1.0 if rsi > rsi_ob else (-1.0 if rsi < rsi_os else 0.0)
  202| 
  203|         ts = row[ts_col] if ts_col is not None else None
  204|         if ts is not None and pd.isna(ts):
  205|             ts = None
  206| 
  207|         src = source_indices[row_i]
  208|         htf_id = engine_htf_ids[src] if 0 <= src < len(engine_htf_ids) else None
  209| 
  210|         is_target = src in retest_raw_idx
  211|         if is_target:
  212|             # ── Pre-resolve() snapshot: behavior-neutral, pinned inert ──
  213|             meta = resolver.resolve_metadata(fv, timestamp=ts, enforce_required_when=False)
  214|             mem = resolver._memory
  215|             depth_pipeline = fv.get("retest_depth")
  216|             atr_abs = resolver._atr_abs(fv)
  217| 
  218|             range_size = (mem.range_h_ref - mem.range_l_ref) if mem.range_ready else None
  219|             static_ceiling_if_scaled = (depth_max * range_size) if range_size is not None else None
  220|             atr_ceiling_if_read = (
  221|                 float(atr_depth_fraction_declared) * atr_abs
  222|                 if atr_depth_fraction_declared is not None and atr_abs is not None
  223|                 else None
  224|             )
  225|             adaptive_ceiling_if_fixed = (
  226|                 max(v for v in (static_ceiling_if_scaled, atr_ceiling_if_read) if v is not None)
  227|                 if (static_ceiling_if_scaled is not None or atr_ceiling_if_read is not None)
  228|                 else None
  229|             )
  230|             min_depth_if_declared = (
  231|                 float(min_depth_atr_fraction_declared) * atr_abs
  232|                 if min_depth_atr_fraction_declared is not None and atr_abs is not None
  233|                 else None  # confirmed: this key does not exist in the resolver's config at all
  234|             )
  235| 
  236|             precondition_ok = mem.current_state in ("EXPANSION", "RETEST")
  237|             if precondition_ok:
  238|                 funnel_admitted += 1
  239|             else:
  240|                 funnel_rejected_precondition += 1
  241| 
  242|             rows.append({
  243|                 "raw_index": src,
  244|                 "timestamp": str(ts) if ts is not None else None,
  245|                 "resolver_memory_state_before_bar": mem.current_state,
  246|                 "funnel_precondition_ok": precondition_ok,
  247|                 "continuous_gate_RETEST_passed": meta.continuous_passed.get("RETEST"),
  248|                 "predicate_affinity_RETEST": meta.predicate_affinity.get("RETEST"),
  249|                 "projected_funnel_site": meta.projected_funnel_site,
  250|                 # divergence 1: quantity
  251|                 "depth_pipeline_retest_depth_FM021": depth_pipeline,
  252|                 "resolver_gate_compares_this_to": "thresholds.retest_depth_max (bare scalar)",
  253|                 "resolver_gate_threshold_value": depth_max,
  254|                 "resolver_gate_would_reject": (
  255|                     depth_pipeline is not None and depth_pipeline > depth_max
  256|                 ),
  257|                 # divergence 2/3/4: what-if arithmetic (NOT fed back into the resolver)
  258|                 "range_ready": bool(mem.range_ready),
  259|                 "range_size_h_minus_l": range_size,
  260|                 "atr_abs_resolved": atr_abs,
  261|                 "whatif_static_ceiling_rng_size_scaled": static_ceiling_if_scaled,
  262|                 "whatif_atr_ceiling_if_fraction_were_read": atr_ceiling_if_read,
  263|                 "whatif_adaptive_ceiling_max_of_both": adaptive_ceiling_if_fixed,
  264|                 "whatif_min_depth_floor_if_key_existed": min_depth_if_declared,
  265|             })
  266| 
  267|         resolved_state = resolver.resolve(
  268|             fv, timestamp=ts, htf_id=htf_id,
  269|             engine_reset=False, engine_state_to=None,  # injection=none
  270|         )
  271|         if is_target:
  272|             rows[-1]["resolver_state_after_this_bar"] = resolved_state
  273| 
  274|     print(f"      snapshotted {len(rows)}/{len(retest_raw_idx)} target bars "
  275|           f"({len(retest_raw_idx) - len(rows)} fell in FeaturePipeline warmup and "
  276|           "were never presented to the resolver at all -- a 5th, structural "
  277|           "divergence if nonzero)")
  278| 
  279|     print("[5/5] Attribution summary ...")
  280|     n = len(rows)
  281|     n_funnel_rejected = funnel_rejected_precondition
  282|     n_funnel_admitted = funnel_admitted
  283|     n_gate_would_reject_given_admitted = sum(
  284|         1 for r in rows if r["funnel_precondition_ok"] and r["resolver_gate_would_reject"]
  285|     )
  286|     n_no_pipeline_depth = sum(1 for r in rows if r["depth_pipeline_retest_depth_FM021"] is None)
  287| 
  288|     summary = {
  289|         "engine_retest_bars_total": len(retest_raw_idx),
  290|         "engine_retest_bars_reached_by_resolver_post_warmup": n,
  291|         "engine_retest_bars_dropped_by_featurepipeline_warmup": len(retest_raw_idx) - n,
  292|         "funnel_precondition_rejected": n_funnel_rejected,
  293|         "funnel_precondition_admitted": n_funnel_admitted,
  294|         "of_admitted_gate_would_still_reject_on_depth_scalar": n_gate_would_reject_given_admitted,
  295|         "bars_with_no_pipeline_retest_depth_value": n_no_pipeline_depth,
  296|         "config_declared_retest_atr_depth_fraction": atr_depth_fraction_declared,
  297|         "config_declared_retest_min_depth_atr_fraction_present": (
  298|             min_depth_atr_fraction_declared is not None
  299|         ),
  300|     }
  301| 
  302|     verdict_lines = []
  303|     if n == 0:
  304|         verdict_lines.append(
  305|             "INSUFFICIENT EVIDENCE: every engine-RETEST bar fell in FeaturePipeline "
  306|             "warmup; the resolver never saw one of the 17 bars. That IS a finding "
  307|             "(structural, not gate-level) but this probe cannot attribute among "
  308|             "divergences 1-4 without at least one presented bar."
  309|         )
  310|     else:
  311|         if n_funnel_rejected == n:
  312|             verdict_lines.append(
  313|                 f"DECISIVE (at n={n}): the funnel precondition "
  314|                 "(current_state in {EXPANSION, RETEST}) rejects ALL presented bars "
  315|                 "before the depth gate is ever evaluated. Divergences 1-4 are "
  316|                 "PRESENT but INERT at this corpus -- fixing the depth quantity/"
  317|                 "scaling/ceiling/floor changes nothing until EXPANSION is reachable "
  318|                 "on the same bars (continuous_disp_to_expansion=false; ties to the "
  319|                 "shadow-vs-continuous EXPANSION finding from this session)."
  320|             )
  321|         elif n_funnel_admitted > 0 and n_gate_would_reject_given_admitted == n_funnel_admitted:
  322|             verdict_lines.append(
  323|                 f"DECISIVE (at n={n}): {n_funnel_admitted} bar(s) pass the funnel "
  324|                 "precondition but the depth-scalar gate rejects all of them under "
  325|                 "the CURRENT (unscaled, no-ceiling, no-floor) comparison. Divergences "
  326|                 "1-4 are load-bearing for these bars specifically."
  327|             )
  328|         elif n_funnel_admitted > 0 and n_gate_would_reject_given_admitted < n_funnel_admitted:
  329|             verdict_lines.append(
  330|                 f"AMBIGUOUS at n={n_funnel_admitted} admitted bar(s): the current "
  331|                 "gate does NOT reject every admitted bar on the depth comparison "
  332|                 "alone, yet resolver_n is still 0 elsewhere in the pipeline "
  333|                 f"(n={n_funnel_admitted - n_gate_would_reject_given_admitted} pass "
  334|                 "depth but do not end in RETEST) -- a fifth mechanism is acting "
  335|                 "downstream of _continuous_gates_pass. Do not attribute without "
  336|                 "reading rows[] for these specific bars."
  337|             )
  338|         else:
  339|             verdict_lines.append(
  340|                 f"MIXED at n={n}: {n_funnel_rejected} precondition-rejected, "
  341|                 f"{n_funnel_admitted} admitted. See rows[] for per-bar attribution; "
  342|                 "no single divergence dominates at this n."
  343|             )
  344|     verdict_lines.append(
  345|         f"EPISTEMIC GUARD: n={len(retest_raw_idx)} engine RETEST bars total "
  346|         f"({n} reached the resolver). This is a MECHANISM diagnostic, not a "
  347|         "powered economic measurement -- no finding should be registered off "
  348|         "this alone (CLAUDE.md Epistemic Integrity Pre-Registration Ritual, "
  349|         "question 2: could INSUFFICIENT explain the observation)."
  350|     )
  351| 
  352|     out = {
  353|         "probe": "retest_divergence_probe",
  354|         "purpose": "attribute resolver RETEST recall=0.0% among 4 source-identified "
  355|                    "gate divergences vs the engine + 1 funnel precondition; "
  356|                    "read-only, no config or src changes",
  357|         "ohlcv": str(DEFAULT_OHLCV),
  358|         "events": str(DEFAULT_EVENTS),
  359|         "resolver_config": "configs/formulas/market_crt_states.yaml (shipped, "
  360|                             "no variant, no override -- resolver default)",
  361|         "summary": summary,
  362|         "verdict": verdict_lines,
  363|         "rows": rows,
  364|     }
  365|     OUT_JSON.write_text(json.dumps(out, indent=2, sort_keys=False, default=str), encoding="utf-8")
  366|     print(f"\nWrote {OUT_JSON}")
  367|     print("\n".join(verdict_lines))
  368|     return 0

### scripts.research.retest_divergence_probe:_engine_retest_raw_indices  (scripts/research/retest_divergence_probe.py:99-110)
   99| def _engine_retest_raw_indices(engine_ctx: "cm.PreparedEngineContext") -> list[int]:
  100|     """Raw candle indices the engine's timeline counts as RETEST occupancy.
  101| 
  102|     `state_distribution` (the 17 reference count in market_crt_states.yaml) is
  103|     the engine's ENTER-state per-bar occupancy -- reconstruct_engine_timeline's
  104|     own docstring: "enter_states is what the engine summary's state_distribution
  105|     counts." Matches crt_state_confusion_matrix's own reference-summary loader.
  106|     """
  107|     return [
  108|         i for i, s in enumerate(engine_ctx.timeline.enter_states)
  109|         if s == "RETEST"
  110|     ]
STUBS (callees outside this flow - signature + first docstring line only)
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.crt_state_resolver:build_htf_id_timeline  src/features/crt_state_resolver.py:2472  `def build_htf_id_timeline(`  - Build per-bar HTF window ids using the engine's HTFBuilder semantics.
- features.crt_state_resolver:CRTStateResolver.seed_ohlc  src/features/crt_state_resolver.py:611  `def seed_ohlc(`  - Push one pre-resolution OHLC bar into HTF-range memory (no state emit).
- features.crt_state_resolver:CRTStateResolver.finalize_seed_range  src/features/crt_state_resolver.py:652  `def finalize_seed_range(self) -> None:`  - After ``seed_ohlc`` stream, set active_range like engine ``initialise_range``.
- features.crt_state_resolver:CRTStateResolver.resolve_metadata  src/features/crt_state_resolver.py:976  `def resolve_metadata(`  - The resolver's `F_t | S_t` view for one bar. Returns NO state label — read the docstring.
- features.crt_state_resolver:CRTStateResolver._atr_abs  src/features/crt_state_resolver.py:2131  `def _atr_abs(self, raw: Mapping[str, float]) -> Optional[float]:`  - Resolve absolute ATR from the feature vector.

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


============================== PACKET D-0535 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0535 (tier D) - root scripts.research.rr_kill_test_clean_l3:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _raw_model_outputs -> _rel -> _corr -> _auc -> _average_precision
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-059: Clean-label RR kill-test (L1 freeze protocol) classifies KEEP_CANDIDATE research-only — modest OOS discrimination, still negative mean R; no

CODE (only these functions are under review; STUBS are context only)
### scripts.research.rr_kill_test_clean_l3:main  (scripts/research/rr_kill_test_clean_l3.py:140-397)
  140| def main(argv: Optional[List[str]] = None) -> int:
  141|     ap = argparse.ArgumentParser(description=__doc__)
  142|     ap.add_argument("--cert", type=Path, default=DEFAULT_CERT)
  143|     ap.add_argument("--cert-id", type=str, default=None)
  144|     ap.add_argument("--seed", type=int, default=_SEED)
  145|     ap.add_argument("--k-folds", type=int, default=_K)
  146|     args = ap.parse_args(argv)
  147| 
  148|     cert_path = args.cert if args.cert.is_absolute() else (REPO_ROOT / args.cert)
  149|     if cmd_assert_signed(cert_path) != 0:
  150|         return 2
  151|     cert = json.loads(cert_path.read_text(encoding="utf-8"))
  152|     if compute_protocol_hash(cert["contract"]) != cert["protocol_hash"]:
  153|         print("FAIL: protocol_hash drift", file=sys.stderr)
  154|         return 1
  155| 
  156|     cert_id = args.cert_id or cert["certificate_id"]
  157|     protocol_hash = cert["protocol_hash"]
  158|     rules = cert["contract"]["success_failure_rules"]
  159|     min_floor = int(cert["contract"]["sampling"].get("min_samples_floor") or 500)
  160| 
  161|     l3_dir = REPO_ROOT / "results" / "rr_research" / "l3" / cert_id
  162|     l4_dir = REPO_ROOT / "results" / "rr_research" / "l4" / cert_id
  163|     clean_npz = l3_dir / "clean_dataset.npz"
  164|     l3_prov = json.loads((l3_dir / "L3_PROVENANCE.json").read_text(encoding="utf-8"))
  165|     if l3_prov.get("protocol_hash") != protocol_hash:
  166|         print("FAIL: L3 protocol_hash mismatch", file=sys.stderr)
  167|         return 1
  168|     if not clean_npz.is_file():
  169|         print(f"FAIL: missing {clean_npz}", file=sys.stderr)
  170|         return 1
  171| 
  172|     # Epoch RUNNING
  173|     charter_path = l4_dir / "RR_EPOCH_CHARTER.json"
  174|     if charter_path.is_file():
  175|         charter = json.loads(charter_path.read_text(encoding="utf-8"))
  176|         charter["RUNNING"] = True
  177|         charter["running_started_at_utc"] = _utc_now()
  178|         charter["running_job"] = "rr_kill_test_clean_l3"
  179|         charter_path.write_text(json.dumps(charter, indent=2) + "\n", encoding="utf-8")
  180| 
  181|     pack = np.load(clean_npz, allow_pickle=True)
  182|     X = np.asarray(pack["X"], dtype=np.float64)
  183|     y_rr = np.asarray(pack["y_rr"], dtype=np.float64)
  184|     y_win = np.asarray(pack["y_win"], dtype=np.int32)
  185|     n = len(y_rr)
  186|     if X.shape[1] != N_FEATURES:
  187|         print(f"FAIL: n_features {X.shape[1]} != {N_FEATURES}", file=sys.stderr)
  188|         return 1
  189|     if n < min_floor:
  190|         print(f"FAIL: n={n} < min_samples_floor={min_floor}", file=sys.stderr)
  191|         return 1
  192| 
  193|     # Ensure zero mask from certificate / model
  194|     with open(DEFAULT_MODEL_PATH, encoding="utf-8") as f:
  195|         zero_idx = sorted(int(i) for i in json.load(f).get("zero_indices", []))
  196|     for i in zero_idx:
  197|         X[:, i] = 0.0
  198|     dof = N_FEATURES - len(zero_idx)
  199| 
  200|     print(f"KILL-TEST clean L3 n={n} k={args.k_folds} protocol_hash={protocol_hash[:16]}…")
  201|     print("  5-fold CV train heads on clean y (gate bypassed at predict)…")
  202| 
  203|     rng = np.random.default_rng(args.seed)
  204|     perm = rng.permutation(n)
  205|     folds = np.array_split(perm, args.k_folds)
  206|     oos_rr = np.full(n, np.nan)
  207|     oos_pw = np.full(n, np.nan)
  208| 
  209|     for k in range(args.k_folds):
  210|         test_idx = folds[k]
  211|         train_idx = np.concatenate([folds[j] for j in range(args.k_folds) if j != k])
  212|         print(f"  fold {k+1}/{args.k_folds} train={len(train_idx)} test={len(test_idx)}")
  213|         state = RRPatternTrainer().train(
  214|             X[train_idx].tolist(),
  215|             y_rr[train_idx].tolist(),
  216|             y_win[train_idx].tolist(),
  217|         )
  218|         # attach zero_indices for raw predict consistency
  219|         state["zero_indices"] = zero_idx
  220|         rr, pw = _raw_model_outputs(state, X[test_idx])
  221|         oos_rr[test_idx] = rr
  222|         oos_pw[test_idx] = pw
  223| 
  224|     # Tier 0 — label validity (clean L3)
  225|     wins = y_win > 0
  226|     frac_win_1 = float(np.mean(np.isclose(y_rr[wins], 1.0))) if wins.any() else 0.0
  227|     label_validity_pass = (
  228|         l3_prov.get("degeneracy_check", {}).get("pass", False)
  229|         and frac_win_1 <= 0.99
  230|         and str(l3_prov.get("governing_exit", {}).get("method")) == "forward_walk"
  231|     )
  232|     tier0 = {
  233|         "label_source": "L3 forward_walk(intrabar_fixed) net 12bps",
  234|         "l3_path": _rel(clean_npz),
  235|         "f022_stream_primary": False,
  236|         "frac_win_y_rr_exact_1": frac_win_1,
  237|         "degeneracy_check_pass": bool(l3_prov.get("degeneracy_check", {}).get("pass")),
  238|         "credible": bool(label_validity_pass),
  239|         "label_validity_pass": bool(label_validity_pass),
  240|     }
  241| 
  242|     # Metrics
  243|     rr_corr = _corr(oos_rr, y_rr)
  244|     auc = _auc(oos_pw, y_win)
  245|     pr_auc = _average_precision(oos_pw, y_win)
  246|     brier = float(np.mean((oos_pw - y_win) ** 2))
  247|     y_shuf = y_win.copy()
  248|     rng.shuffle(y_shuf)
  249|     auc_shuffle = _auc(oos_pw, y_shuf)
  250|     pr_auc_shuffle = _average_precision(oos_pw, y_shuf)
  251| 
  252|     dec = max(1, n // 10)
  253|     top = np.argsort(-oos_rr)[:dec]
  254|     rand_idx = rng.choice(n, size=dec, replace=False)
  255|     top_mean = float(np.mean(y_rr[top]))
  256|     rand_mean = float(np.mean(y_rr[rand_idx]))
  257|     # also report vs overall mean for context
  258|     overall_mean = float(np.mean(y_rr))
  259| 
  260|     disc_pass = (rr_corr > _RRCORR_KEEP) or (pr_auc > pr_auc_shuffle + _PR_AUC_MARGIN)
  261|     select_pass = top_mean > rand_mean
  262|     disc_fail = (rr_corr <= _RRCORR_KEEP) and (pr_auc <= pr_auc_shuffle + _PR_AUC_MARGIN)
  263|     select_fail = top_mean <= rand_mean
  264| 
  265|     if not label_validity_pass:
  266|         classification = "INSUFFICIENT_LABEL_INVALID"
  267|     elif disc_pass and select_pass:
  268|         classification = "KEEP_CANDIDATE"
  269|     elif disc_fail and select_fail:
  270|         classification = "RETIRE"
  271|     else:
  272|         classification = "INDETERMINATE_MIXED"
  273| 
  274|     report: Dict[str, Any] = {
  275|         "experiment": "rr_kill_test_clean_l3",
  276|         "prereg_rules": rules,
  277|         "certificate_id": cert_id,
  278|         "protocol_hash": protocol_hash,
  279|         "schema_hash": l3_prov.get("schema_hash") or l3_prov.get("l2_schema_hash"),
  280|         "dataset": _rel(clean_npz),
  281|         "n": int(n),
  282|         "k_folds": int(args.k_folds),
  283|         "seed": int(args.seed),
  284|         "effective_dof": int(dof),
  285|         "zero_indices": zero_idx,
  286|         "confidence_gate": "bypassed",
  287|         "authority": "RESEARCH_ONLY (§6.5) — KEEP_CANDIDATE never re-enables rr_fusion",
  288|         "hard_flags": cert["contract"]["hard_flags"],
  289|         "tier0_label_validity": tier0,
  290|         "tier1_discrimination": {
  291|             "rr_corr_pred_rr_vs_y_rr": round(rr_corr, 6),
  292|             "auc_p_win_vs_y_win": round(auc, 6),
  293|             "pr_auc_p_win_vs_y_win": round(pr_auc, 6),
  294|             "auc_shuffle_control": round(auc_shuffle, 6),
  295|             "pr_auc_shuffle_control": round(pr_auc_shuffle, 6),
  296|             "pr_auc_margin_required": _PR_AUC_MARGIN,
  297|             "brier": round(brier, 6),
  298|             "base_win_rate": round(float(y_win.mean()), 6),
  299|             "rr_corr_threshold": _RRCORR_KEEP,
  300|             "disc_pass": bool(disc_pass),
  301|         },
  302|         "tier2_selection": {
  303|             "top_decile_mean_y_rr": round(top_mean, 6),
  304|             "random_decile_mean_y_rr": round(rand_mean, 6),
  305|             "overall_mean_y_rr": round(overall_mean, 6),
  306|             "select_pass": bool(select_pass),
  307|         },
  308|         "gates": {
  309|             "label_validity_pass": bool(label_validity_pass),
  310|             "disc_pass": bool(disc_pass),
  311|             "select_pass": bool(select_pass),
  312|             "disc_fail": bool(disc_fail),
  313|             "select_fail": bool(select_fail),
  314|         },
  315|         "classification": classification,
  316|         "verdict_reason": "",
  317|         "completed_at_utc": _utc_now(),
  318|     }
  319| 
  320|     if classification == "KEEP_CANDIDATE":
  321|         report["verdict_reason"] = (
  322|             f"Label validity PASS. Discrimination PASS (rr_corr={rr_corr:.4f}, "
  323|             f"pr_auc={pr_auc:.4f} vs shuffle {pr_auc_shuffle:.4f}+margin). "
  324|             f"Selection PASS (top_decile y_rr={top_mean:.4f} > random {rand_mean:.4f}). "
  325|             f"KEEP_CANDIDATE only — research authority; rr_fusion stays disabled; no promote."
  326|         )
  327|     elif classification == "RETIRE":
  328|         report["verdict_reason"] = (
  329|             f"Label validity PASS. Discrimination FAIL (rr_corr={rr_corr:.4f}, "
  330|             f"pr_auc={pr_auc:.4f} vs shuffle {pr_auc_shuffle:.4f}). "
  331|             f"Selection FAIL (top_decile={top_mean:.4f} <= random {rand_mean:.4f}). "
  332|             f"RETIRE trained-RR signal under this protocol — no re-enable path from this result."
  333|         )
  334|     elif classification == "INDETERMINATE_MIXED":
  335|         report["verdict_reason"] = (
  336|             f"Label validity PASS but mixed gates: disc_pass={disc_pass}, select_pass={select_pass}. "
  337|             f"rr_corr={rr_corr:.4f}, pr_auc={pr_auc:.4f} (shuffle {pr_auc_shuffle:.4f}), "
  338|             f"top_decile={top_mean:.4f} random={rand_mean:.4f}. No KEEP/RETIRE under prereg conjunction."
  339|         )
  340|     else:
  341|         report["verdict_reason"] = "Label validity failed; cannot classify KEEP/RETIRE."
  342| 
  343|     out_dir = REPO_ROOT / "results" / "rr_research" / "epoch" / cert_id / "kill_test"
  344|     out_dir.mkdir(parents=True, exist_ok=True)
  345|     (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
  346| 
  347|     t1 = report["tier1_discrimination"]
  348|     t2 = report["tier2_selection"]
  349|     md = f"""# RR Kill-Test — CLEAN L3 (preregistered)
  350| 
  351| **protocol_hash:** `{protocol_hash}`  
  352| **certificate_id:** `{cert_id}`  
  353| **dataset:** `{report['dataset']}`  
  354| **n={n}** · **{args.k_folds}-fold CV** · gate **bypassed** · dof≈{dof}  
  355| **Authority:** RESEARCH_ONLY — never production / never rr_fusion re-enable
  356| 
  357| ## Tier 0 — Label validity
  358| - source: {tier0['label_source']}
  359| - frac(win ∧ y_rr≈1.0) = {tier0['frac_win_y_rr_exact_1']:.4f}
  360| - **credible / label_validity_pass = {tier0['label_validity_pass']}**
  361| 
  362| ## Tier 1 — Discrimination (OOS)
  363| - rr_corr = **{t1['rr_corr_pred_rr_vs_y_rr']}** (threshold > {_RRCORR_KEEP})
  364| - AUC = **{t1['auc_p_win_vs_y_win']}** (shuffle {t1['auc_shuffle_control']})
  365| - PR-AUC = **{t1['pr_auc_p_win_vs_y_win']}** (shuffle {t1['pr_auc_shuffle_control']}; need +{_PR_AUC_MARGIN})
  366| - Brier = {t1['brier']} · base win-rate = {t1['base_win_rate']}
  367| - disc_pass = **{t1['disc_pass']}**
  368| 
  369| ## Tier 2 — Selection
  370| - top-decile mean y_rr = **{t2['top_decile_mean_y_rr']}**
  371| - random-decile mean y_rr = **{t2['random_decile_mean_y_rr']}**
  372| - overall mean y_rr = {t2['overall_mean_y_rr']}
  373| - select_pass = **{t2['select_pass']}**
  374| 
  375| ## CLASSIFICATION: **{classification}**
  376| 
  377| {report['verdict_reason']}
  378| 
  379| ---
  380| Prereg rules: `{rules.get('kill_test_primary')}`
  381| """
  382|     (out_dir / "report.md").write_text(md, encoding="utf-8")
  383| 
  384|     # Update charter with result pointer (still no production authority)
  385|     if charter_path.is_file():
  386|         charter = json.loads(charter_path.read_text(encoding="utf-8"))
  387|         charter["last_kill_test"] = {
  388|             "path": _rel(out_dir / "report.json"),
  389|             "classification": classification,
  390|             "completed_at_utc": report["completed_at_utc"],
  391|         }
  392|         charter_path.write_text(json.dumps(charter, indent=2) + "\n", encoding="utf-8")
  393| 
  394|     print(md)
  395|     print(f"\nArtifact: {_rel(out_dir)}/report.json")
  396|     print(f"CLASSIFICATION: {classification}")
  397|     return 0

### scripts.research.rr_kill_test_clean_l3:_raw_model_outputs  (scripts/research/rr_kill_test_clean_l3.py:110-137)
  110| def _raw_model_outputs(state: dict, Xtest: np.ndarray):
  111|     W = np.asarray(state["ridge_w"], dtype=np.float64)
  112|     b = float(state["ridge_b"])
  113|     smu = np.asarray(state["scale_mu"], dtype=np.float64)
  114|     ssig = np.asarray(state["scale_sigma"], dtype=np.float64)
  115|     ssig = np.where(ssig == 0, 1.0, ssig)
  116|     gC0 = np.asarray(state["gnb_C"][0], dtype=np.float64)
  117|     gV0 = np.asarray(state["gnb_V"][0], dtype=np.float64)
  118|     gm0 = np.asarray(state["gnb_mu"][0], dtype=np.float64)
  119|     gC1 = np.asarray(state["gnb_C"][1], dtype=np.float64)
  120|     gV1 = np.asarray(state["gnb_V"][1], dtype=np.float64)
  121|     gm1 = np.asarray(state["gnb_mu"][1], dtype=np.float64)
  122|     zi = [int(i) for i in (state.get("zero_indices") or [])]
  123| 
  124|     X = np.array(Xtest, dtype=np.float64, copy=True)
  125|     if zi:
  126|         X[:, zi] = 0.0
  127|     Xs = (X - smu) / ssig
  128|     if zi:
  129|         Xs[:, zi] = 0.0
  130|     exp_rr = np.clip(Xs @ W + b, RR_SCORE_MIN, RR_SCORE_MAX)
  131|     ll0 = (gC0 - 0.5 * gV0 * (Xs - gm0) ** 2).sum(axis=1)
  132|     ll1 = (gC1 - 0.5 * gV1 * (Xs - gm1) ** 2).sum(axis=1)
  133|     mx = np.maximum(ll0, ll1)
  134|     e0 = np.exp(ll0 - mx)
  135|     e1 = np.exp(ll1 - mx)
  136|     p_win = e1 / (e0 + e1)
  137|     return exp_rr, p_win

### scripts.research.rr_kill_test_clean_l3:_auc  (scripts/research/rr_kill_test_clean_l3.py:65-83)
   65| def _auc(scores: np.ndarray, labels: np.ndarray) -> float:
   66|     labels = labels.astype(int)
   67|     n_pos = int(labels.sum())
   68|     n_neg = int(len(labels) - n_pos)
   69|     if n_pos == 0 or n_neg == 0:
   70|         return float("nan")
   71|     order = np.argsort(scores, kind="mergesort")
   72|     ranks = np.empty(len(scores), float)
   73|     ranks[order] = np.arange(1, len(scores) + 1)
   74|     s = scores[order]
   75|     i = 0
   76|     while i < len(s):
   77|         j = i
   78|         while j + 1 < len(s) and s[j + 1] == s[i]:
   79|             j += 1
   80|         if j > i:
   81|             ranks[order[i : j + 1]] = (i + 1 + j + 1) / 2.0
   82|         i = j + 1
   83|     return float((ranks[labels == 1].sum() - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))

### scripts.research.rr_kill_test_clean_l3:_average_precision  (scripts/research/rr_kill_test_clean_l3.py:86-100)
   86| def _average_precision(scores: np.ndarray, labels: np.ndarray) -> float:
   87|     """PR-AUC (average precision) without sklearn."""
   88|     labels = labels.astype(int)
   89|     n_pos = int(labels.sum())
   90|     if n_pos == 0:
   91|         return float("nan")
   92|     order = np.argsort(-scores, kind="mergesort")
   93|     y = labels[order]
   94|     tp = 0
   95|     ap = 0.0
   96|     for i, yi in enumerate(y, start=1):
   97|         if yi == 1:
   98|             tp += 1
   99|             ap += tp / i
  100|     return float(ap / n_pos)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.rr_l1_freeze_certificate:cmd_assert_signed  scripts/governance/rr_l1_freeze_certificate.py:238  `def cmd_assert_signed(path: Path) -> int:`  - Exit 0 only if consumers may proceed (SIGNED + valid hash + no unset).
- scripts.governance.rr_l1_freeze_certificate:compute_protocol_hash  scripts/governance/rr_l1_freeze_certificate.py:57  `def compute_protocol_hash(contract: dict) -> str:`
- research.provenance:utc_now_iso  src/research/provenance.py:185  `def utc_now_iso() -> str:`  - UTC wall clock as ``YYYY-MM-DDTHH:MM:SSZ`` (manifest ``generated_at`` stamp).
- config_layer.rr.rr_trained:RRPatternTrainer.__init__  src/config_layer/rr/rr_trained.py:191  `def __init__(`
- config_layer.rr.rr_trained:RRPatternTrainer.train  src/config_layer/rr/rr_trained.py:203  `def train(`
TRIVIAL (omitted, <= 4 lines): _rel, _corr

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


============================== PACKET D-0536 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0536 (tier D) - root scripts.research.rr_l2_feature_truth:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_cert -> _assert_l1 -> _load_candles -> _run_pipeline -> _apply_mask -> _schema_hash -> _pit_sanity
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.rr_l2_feature_truth:main  (scripts/research/rr_l2_feature_truth.py:155-323)
  155| def main(argv: List[str] | None = None) -> int:
  156|     ap = argparse.ArgumentParser(description=__doc__)
  157|     ap.add_argument("--cert", type=Path, default=DEFAULT_CERT)
  158|     ap.add_argument(
  159|         "--candles",
  160|         type=Path,
  161|         default=REPO_ROOT / "data" / "BNBUSDT_M15.csv",
  162|     )
  163|     ap.add_argument(
  164|         "--out-dir",
  165|         type=Path,
  166|         default=None,
  167|         help="default: results/rr_research/l2/<certificate_id>/",
  168|     )
  169|     args = ap.parse_args(argv)
  170| 
  171|     cert_path = args.cert if args.cert.is_absolute() else (REPO_ROOT / args.cert)
  172|     cert = _load_cert(cert_path)
  173|     _assert_l1(cert_path, cert)
  174| 
  175|     contract = cert["contract"]
  176|     instruments = contract["instrument_universe"]["instruments"]
  177|     if not isinstance(instruments, list) or not instruments:
  178|         raise SystemExit("instrument_universe.instruments invalid")
  179|     # Candle path heuristic: default file is BNB; require instrument match in name
  180|     inst0 = str(instruments[0])
  181|     candles_path = args.candles if args.candles.is_absolute() else (REPO_ROOT / args.candles)
  182|     if inst0 not in candles_path.name.upper().replace("_", ""):
  183|         # soft check: BNBUSDT in BNBUSDT_M15
  184|         if inst0 not in str(candles_path).upper():
  185|             print(
  186|                 f"WARNING: instrument {inst0} not found in candles path {candles_path}",
  187|                 file=sys.stderr,
  188|             )
  189| 
  190|     names = list(contract["feature_list"]["names"])
  191|     if list(names) != list(CANONICAL_FEATURES):
  192|         raise SystemExit(
  193|             "feature_list.names must equal CANONICAL_FEATURES for this L2 builder "
  194|             f"(got {len(names)} vs {len(CANONICAL_FEATURES)})"
  195|         )
  196|     if contract["feature_list"].get("names_frozen") is not True:
  197|         raise SystemExit("feature_list.names_frozen must be true")
  198| 
  199|     zero_names = contract["structure_mask_policy"]["zero_indices_or_names"]
  200|     if not isinstance(zero_names, list):
  201|         raise SystemExit("structure_mask_policy.zero_indices_or_names must be list")
  202| 
  203|     print(f"Loading candles: {candles_path}")
  204|     raw = _load_candles(candles_path)
  205|     print(f"  rows_in={len(raw)}")
  206| 
  207|     print("Running FeaturePipeline (production causal binds)...")
  208|     df, X_raw = _run_pipeline(raw)
  209|     print(f"  rows_out={len(df)} vectors={X_raw.shape}")
  210| 
  211|     X = _apply_mask(X_raw, names, zero_names)
  212|     schema_hash = _schema_hash(names)
  213|     pit_checks = _pit_sanity(df)
  214| 
  215|     cert_id = cert["certificate_id"]
  216|     protocol_hash = cert["protocol_hash"]
  217|     out_dir = args.out_dir
  218|     if out_dir is None:
  219|         out_dir = REPO_ROOT / "results" / "rr_research" / "l2" / cert_id
  220|     else:
  221|         out_dir = out_dir if out_dir.is_absolute() else (REPO_ROOT / out_dir)
  222|     out_dir.mkdir(parents=True, exist_ok=True)
  223| 
  224|     ts = df["timestamp"].astype(str).tolist() if "timestamp" in df.columns else []
  225|     npz_path = out_dir / "feature_matrix.npz"
  226|     np.savez_compressed(
  227|         npz_path,
  228|         X=X.astype(np.float32),
  229|         X_unmasked=np.asarray(X_raw, dtype=np.float32),
  230|         feature_names=np.array(names, dtype=object),
  231|         timestamps=np.array(ts, dtype=object),
  232|     )
  233| 
  234|     provenance = {
  235|         "layer": "L2_FEATURE_TRUTH",
  236|         "certificate_id": cert_id,
  237|         "protocol_hash": protocol_hash,
  238|         "l1_certificate_path": str(cert_path.relative_to(REPO_ROOT)).replace("\\", "/"),
  239|         "schema_hash": schema_hash,
  240|         "pit_status": "PIT_CLEAN_PRODUCTION_PIPELINE",
  241|         "pit_dimensions": [
  242|             "causal_structure_fc1a",
  243|             "rolling_causal_volatility_regime_fc1d",
  244|         ],
  245|         "rc_ids_resolved": [
  246|             "RR-FEAT-001",
  247|             "RR-FEAT-002",
  248|             "RR-FEAT-003",
  249|             "RR-FEAT-004",
  250|             "RR-FEAT-006",
  251|         ],
  252|         "instrument_universe": contract["instrument_universe"],
  253|         "candles_path": str(candles_path.relative_to(REPO_ROOT)).replace("\\", "/")
  254|         if candles_path.is_relative_to(REPO_ROOT)
  255|         else str(candles_path),
  256|         "n_rows_in": int(len(raw)),
  257|         "n_rows_out": int(X.shape[0]),
  258|         "n_features": int(X.shape[1]),
  259|         "feature_list": names,
  260|         "structure_mask_policy": contract["structure_mask_policy"],
  261|         "zero_names_applied": zero_names,
  262|         "pipeline": "src/features/feature_pipeline.py FeaturePipeline (production binds)",
  263|         "labels_included": False,
  264|         "y_rr": None,
  265|         "y_win": None,
  266|         "pit_sanity": pit_checks,
  267|         "created_at_utc": _utc_now(),
  268|         "artifacts": {
  269|             "feature_matrix_npz": str(npz_path.relative_to(REPO_ROOT)).replace("\\", "/"),
  270|             "provenance_json": str((out_dir / "L2_PROVENANCE.json").relative_to(REPO_ROOT)).replace(
  271|                 "\\", "/"
  272|             ),
  273|         },
  274|     }
  275|     prov_path = out_dir / "L2_PROVENANCE.json"
  276|     prov_path.write_text(json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  277| 
  278|     completion = {
  279|         "L2_COMPLETE": True,
  280|         "certificate_id": cert_id,
  281|         "protocol_hash": protocol_hash,
  282|         "schema_hash": schema_hash,
  283|         "pit_status": provenance["pit_status"],
  284|         "n_rows": int(X.shape[0]),
  285|         "n_features": int(X.shape[1]),
  286|         "out_dir": str(out_dir.relative_to(REPO_ROOT)).replace("\\", "/"),
  287|         "rc_ids_resolved": provenance["rc_ids_resolved"],
  288|         "completed_at_utc": _utc_now(),
  289|         "next_layer": "L3_LABEL_GENERATION",
  290|         "forbidden": "Do not write labels here; L3 consumes this matrix + governing_exit",
  291|     }
  292|     (out_dir / "L2_COMPLETION.json").write_text(
  293|         json.dumps(completion, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
  294|     )
  295| 
  296|     md = f"""# L2 Feature Truth — COMPLETE
  297| 
  298| | Field | Value |
  299| |-------|--------|
  300| | certificate_id | `{cert_id}` |
  301| | protocol_hash | `{protocol_hash}` |
  302| | schema_hash | `{schema_hash}` |
  303| | pit_status | `{provenance["pit_status"]}` |
  304| | n_rows × n_features | {X.shape[0]} × {X.shape[1]} |
  305| | candles | `{provenance["candles_path"]}` |
  306| | matrix | `{provenance["artifacts"]["feature_matrix_npz"]}` |
  307| 
  308| ## RC resolved
  309| 
  310| - RR-FEAT-001 · RR-FEAT-002 · RR-FEAT-003 · RR-FEAT-004 · RR-FEAT-006
  311| 
  312| ## Next
  313| 
  314| L3 Label generation: attach `forward_walk(intrabar_fixed)` labels; embed same L1 ids + this `schema_hash`.
  315| """
  316|     (out_dir / "L2_COMPLETION.md").write_text(md, encoding="utf-8")
  317| 
  318|     print("L2_COMPLETE=YES")
  319|     print(f"  out_dir={out_dir}")
  320|     print(f"  schema_hash={schema_hash}")
  321|     print(f"  protocol_hash={protocol_hash}")
  322|     print(f"  n_rows={X.shape[0]}")
  323|     return 0

### scripts.research.rr_l2_feature_truth:_assert_l1  (scripts/research/rr_l2_feature_truth.py:71-77)
   71| def _assert_l1(cert_path: Path, cert: dict) -> None:
   72|     rc = cmd_assert_signed(cert_path)
   73|     if rc != 0:
   74|         raise SystemExit(f"L1 assert-signed failed (exit {rc}); refuse L2")
   75|     h = compute_protocol_hash(cert["contract"])
   76|     if h != cert.get("protocol_hash"):
   77|         raise SystemExit("protocol_hash drift vs recomputed contract hash")

### scripts.research.rr_l2_feature_truth:_load_candles  (scripts/research/rr_l2_feature_truth.py:80-95)
   80| def _load_candles(path: Path) -> pd.DataFrame:
   81|     df = pd.read_csv(path)
   82|     cols = {c.lower(): c for c in df.columns}
   83|     rename = {}
   84|     for need in ("timestamp", "open", "high", "low", "close", "volume"):
   85|         if need in cols:
   86|             rename[cols[need]] = need
   87|         elif need.title() in df.columns:
   88|             rename[need.title()] = need
   89|     df = df.rename(columns=rename)
   90|     missing = [c for c in ("timestamp", "open", "high", "low", "close", "volume") if c not in df.columns]
   91|     if missing:
   92|         raise SystemExit(f"candles missing columns: {missing}")
   93|     df["timestamp"] = pd.to_datetime(df["timestamp"], utc=False)
   94|     df = df.sort_values("timestamp").reset_index(drop=True)
   95|     return df

### scripts.research.rr_l2_feature_truth:_run_pipeline  (scripts/research/rr_l2_feature_truth.py:98-120)
   98| def _run_pipeline(df: pd.DataFrame) -> Tuple[pd.DataFrame, np.ndarray]:
   99|     """Production FeaturePipeline feature math without per-row monitor (batch)."""
  100|     pipe = FeaturePipeline(df)
  101|     pipe.compute_price_features()
  102|     pipe.compute_volume_features()
  103|     pipe.compute_indicators()
  104|     pipe.compute_trend_features()
  105|     pipe.compute_volatility_regime()
  106|     pipe.compute_context()
  107|     pipe.compute_structure_liquidity()
  108|     pipe.compute_normalization()
  109|     pipe.compute_canonical_price_features()
  110|     pipe.compute_canonical_volatility_features()
  111|     pipe.compute_canonical_ema_features()
  112|     pipe.compute_canonical_trend_features()
  113|     pipe.compute_canonical_structure_features()
  114|     pipe.compute_canonical_temporal_features()
  115|     pipe.compute_liquidity_distance()
  116|     pipe.promote_volume_spike()
  117|     pipe.compute_canonical_session()
  118|     out = pipe.finalize()
  119|     vectors = pipe.build_feature_vector()
  120|     return out, vectors

### scripts.research.rr_l2_feature_truth:_apply_mask  (scripts/research/rr_l2_feature_truth.py:123-131)
  123| def _apply_mask(X: np.ndarray, names: List[str], zero_names: List[str]) -> np.ndarray:
  124|     out = np.array(X, dtype=np.float64, copy=True)
  125|     name_to_i = {n: i for i, n in enumerate(names)}
  126|     missing = [n for n in zero_names if n not in name_to_i]
  127|     if missing:
  128|         raise SystemExit(f"zero mask names not in feature list: {missing}")
  129|     for n in zero_names:
  130|         out[:, name_to_i[n]] = 0.0
  131|     return out

### scripts.research.rr_l2_feature_truth:_schema_hash  (scripts/research/rr_l2_feature_truth.py:57-64)
   57| def _schema_hash(names: List[str]) -> str:
   58|     payload = {
   59|         "schema_name": "canonical_38",
   60|         "n_features": len(names),
   61|         "names": list(names),
   62|     }
   63|     raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
   64|     return hashlib.sha256(raw).hexdigest()

### scripts.research.rr_l2_feature_truth:_pit_sanity  (scripts/research/rr_l2_feature_truth.py:134-152)
  134| def _pit_sanity(df: pd.DataFrame) -> Dict[str, Any]:
  135|     """Lightweight checks that production binds are present (not centered-batch)."""
  136|     checks = {
  137|         "has_volatility_regime": "volatility_regime" in df.columns,
  138|         "has_rolling_causal_col": "volatility_regime_rolling_causal" in df.columns,
  139|         "has_swing_high": "swing_high" in df.columns,
  140|         "has_centered_batch_col": "swing_high_centered_batch" in df.columns,
  141|     }
  142|     # Production swing should not equal all-centered identity if both exist —
  143|     # only report rates; do not fail on partial equality.
  144|     if checks["has_swing_high"] and checks["has_centered_batch_col"]:
  145|         a = df["swing_high"].astype(float).values
  146|         b = df["swing_high_centered_batch"].astype(float).values
  147|         checks["swing_high_vs_centered_batch_agree_rate"] = float(np.mean(a == b))
  148|     if checks["has_volatility_regime"] and "volatility_regime_global_batch" in df.columns:
  149|         a = df["volatility_regime"].astype(float).values
  150|         b = df["volatility_regime_global_batch"].astype(float).values
  151|         checks["vol_regime_vs_global_batch_agree_rate"] = float(np.mean(a == b))
  152|     return checks
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:utc_now_iso  src/research/provenance.py:185  `def utc_now_iso() -> str:`  - UTC wall clock as ``YYYY-MM-DDTHH:MM:SSZ`` (manifest ``generated_at`` stamp).
- scripts.governance.rr_l1_freeze_certificate:cmd_assert_signed  scripts/governance/rr_l1_freeze_certificate.py:238  `def cmd_assert_signed(path: Path) -> int:`  - Exit 0 only if consumers may proceed (SIGNED + valid hash + no unset).
- scripts.governance.rr_l1_freeze_certificate:compute_protocol_hash  scripts/governance/rr_l1_freeze_certificate.py:57  `def compute_protocol_hash(contract: dict) -> str:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_pipeline:FeaturePipeline.compute_price_features  src/features/feature_pipeline.py:511  `def compute_price_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_volume_features  src/features/feature_pipeline.py:536  `def compute_volume_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_indicators  src/features/feature_pipeline.py:583  `def compute_indicators(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_trend_features  src/features/feature_pipeline.py:661  `def compute_trend_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_volatility_regime  src/features/feature_pipeline.py:676  `def compute_volatility_regime(self) -> None:`  - Emit three distinct volatility-rank identities (Phase-1 + FC1-D).
- features.feature_pipeline:FeaturePipeline.compute_context  src/features/feature_pipeline.py:740  `def compute_context(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_structure_liquidity  src/features/feature_pipeline.py:768  `def compute_structure_liquidity(self) -> None:`  - Structure + liquidity with explicit swing identity split (FC1-A).
- features.feature_pipeline:FeaturePipeline.compute_normalization  src/features/feature_pipeline.py:893  `def compute_normalization(self) -> None:`
TRIVIAL (omitted, <= 4 lines): _load_cert

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.finalize[2], ?.sha256[2]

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

