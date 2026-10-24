EPIC-86 TIER D batch 84 (wave D3): 12 flows, ~1187 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0626 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0626 (tier D) - root scripts.training.auto_tuner_multi:AutoTuner.run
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): AutoTuner.run -> AutoTuner._run_phase -> sample_neighbourhood -> sample_random -> AutoTuner._extract_display_metrics -> AutoTuner._print_progress -> AutoTuner._checkpoint -> AutoTuner._run_oos_validation
- Called from: scripts.training.auto_tuner_multi:AutoTuner._save_final_report

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner_multi:AutoTuner.run  (scripts/training/auto_tuner_multi.py:623-655)
  623|     def run(self) -> TunerResult:
  624|         mode_label = "MULTI-INSTRUMENT" if len(self.csv_paths) > 1 else "SINGLE-INSTRUMENT"
  625|         safe_print(f"\n{'═'*65}")
  626|         safe_print(f"  CRT AUTO-TUNER [v3 — {mode_label}]")
  627|         safe_print(f"  Instruments:  {', '.join(self.csv_paths)}")
  628|         for inst, total in self.total_candles_map.items():
  629|             end = self.train_end_indices[inst]
  630|             if self.train_split < 1.0:
  631|                 safe_print(f"  {inst:<12} candles={total:,}  IS=0→{end}  OOS={end}→{total}")
  632|             else:
  633|                 safe_print(f"  {inst:<12} candles={total:,}")
  634|         safe_print(f"  Workers:      {self.max_workers} processes")
  635|         safe_print(f"{'═'*65}\n")
  636| 
  637|         try:
  638|             self._run_phase("random", self.n_iter_phase1)
  639| 
  640|             top_configs = self.store.top_20pct_configs()
  641|             if top_configs:
  642|                 self._run_phase("focused", self.n_iter_phase2, seed_configs=top_configs)
  643| 
  644|             if self.train_split < 1.0:
  645|                 self._run_oos_validation()
  646| 
  647|         except KeyboardInterrupt:
  648|             safe_print("\n\n  [!] INTERRUPTED — saving checkpoint safely...\n")
  649|         finally:
  650|             self._save_final_report()
  651| 
  652|         best = self.store.best()
  653|         if not best:
  654|             sys.exit(1)
  655|         return best

### scripts.training.auto_tuner_multi:AutoTuner._run_phase  (scripts/training/auto_tuner_multi.py:659-733)
  659|     def _run_phase(
  660|         self,
  661|         phase:        str,
  662|         n_iter:       int,
  663|         seed_configs: Optional[list[dict]] = None,
  664|     ) -> None:
  665|         label = "RANDOM SEARCH" if phase == "random" else "FOCUSED SEARCH"
  666|         safe_print(f"\n  Phase {1 if phase == 'random' else 2}: {label} (In-Sample, all instruments)")
  667|         safe_print(f"  {'─'*60}")
  668| 
  669|         # Build unique param tasks deterministically
  670|         tasks: list[dict] = []
  671|         while len(tasks) < n_iter:
  672|             if phase == "focused" and seed_configs:
  673|                 base = self.rng.choice(seed_configs)
  674|                 params = sample_neighbourhood(base, self.rng)
  675|             else:
  676|                 params = sample_random(self.rng)
  677|             if not self.store.is_duplicate(params):
  678|                 tasks.append(params)
  679|                 self.store.mark_seen(params)
  680| 
  681|         # Build per-instrument train-only index windows
  682|         start_indices = {inst: 0 for inst in self.csv_paths}
  683|         end_indices   = {inst: self.train_end_indices[inst] for inst in self.csv_paths}
  684| 
  685|         with concurrent.futures.ProcessPoolExecutor(max_workers=self.max_workers) as executor:
  686|             future_map = {
  687|                 executor.submit(
  688|                     evaluate_params_multi,
  689|                     p,
  690|                     self.csv_paths,
  691|                     self.base_bt_config,
  692|                     str(self.output_dir / "runs"),
  693|                     start_indices,
  694|                     end_indices,
  695|                     self.weights,
  696|                     self.use_llm,
  697|                 ): p for p in tasks
  698|             }
  699| 
  700|             for future in concurrent.futures.as_completed(future_map):
  701|                 self.iteration += 1
  702|                 t0 = time.perf_counter()
  703| 
  704|                 try:
  705|                     result = future.result()
  706|                 except Exception as exc:
  707|                     tuner_log.warning(f"Worker raised: {exc}")
  708|                     continue
  709| 
  710|                 elapsed = time.perf_counter() - t0
  711|                 score   = result["final_score"]
  712|                 params  = result["params"]
  713| 
  714|                 # Flatten per-instrument metrics for display (first valid instrument)
  715|                 display_metrics = self._extract_display_metrics(result)
  716| 
  717|                 tr = TunerResult(
  718|                     iteration           = self.iteration,
  719|                     params              = params,
  720|                     metrics             = display_metrics,
  721|                     score               = score,
  722|                     elapsed_s           = elapsed,
  723|                     instrument          = "MULTI" if len(self.csv_paths) > 1 else next(iter(self.csv_paths)),
  724|                     phase               = phase,
  725|                     instrument_results  = result["instrument_results"],
  726|                     consistency_penalty = result["consistency_penalty"],
  727|                     config_snapshot     = result["config_snapshot"],
  728|                 )
  729|                 self.store.add(tr)
  730|                 self._print_progress(tr, elapsed)
  731| 
  732|                 if self.iteration % self.checkpoint_every == 0:
  733|                     self._checkpoint()

### scripts.training.auto_tuner_multi:sample_neighbourhood  (scripts/training/auto_tuner_multi.py:123-135)
  123| def sample_neighbourhood(base: dict, rng: random.Random, perturbation: float = 0.3) -> dict:
  124|     """
  125|     Focused exploitation: start from a known-good config, perturb each param
  126|     with probability = perturbation.
  127|     """
  128|     result = {}
  129|     for k, choices in PARAM_SPACE.items():
  130|         if rng.random() < perturbation:
  131|             result[k] = rng.choice(choices)
  132|         else:
  133|             current = base.get(k, rng.choice(choices))
  134|             result[k] = current if current in choices else min(choices, key=lambda x: abs(x - current))
  135|     return result

### scripts.training.auto_tuner_multi:AutoTuner._extract_display_metrics  (scripts/training/auto_tuner_multi.py:790-796)
  790|     def _extract_display_metrics(result: dict) -> dict:
  791|         """Pull the first valid instrument's metrics for progress display."""
  792|         for inst_data in result.get("instrument_results", {}).values():
  793|             m = inst_data.get("metrics", {})
  794|             if m.get("error") is None:
  795|                 return m
  796|         return {}

### scripts.training.auto_tuner_multi:AutoTuner._print_progress  (scripts/training/auto_tuner_multi.py:798-817)
  798|     def _print_progress(self, r: TunerResult, elapsed: float) -> None:
  799|         m = r.metrics
  800|         if r.score > -999:
  801|             status = "OK "
  802|         elif m.get("expansions", 0) > 20 and m.get("retests", 0) == 0:
  803|             status = "BCK"
  804|         else:
  805|             status = "LOW"
  806| 
  807|         inst_scores = " | ".join(
  808|             f"{inst}={data.get('score', -999):+.3f}"
  809|             for inst, data in r.instrument_results.items()
  810|         ) if r.instrument_results else ""
  811| 
  812|         safe_print(
  813|             f"  [{status}] iter={r.iteration:>4}  score={r.score:>+.4f}  "
  814|             f"pen={r.consistency_penalty:.4f}  "
  815|             f"exp={m.get('expectancy_rr', 0):>+.3f}R  wr={m.get('win_rate', 0):.0%}  "
  816|             f"n={m.get('approved_trades', 0):>3}  [{inst_scores}]  t={elapsed:.1f}s"
  817|         )

### scripts.training.auto_tuner_multi:AutoTuner._run_oos_validation  (scripts/training/auto_tuner_multi.py:735-785)
  735|     def _run_oos_validation(self) -> None:
  736|         safe_print(f"\n  Phase 3: OUT-OF-SAMPLE VALIDATION (all instruments)")
  737|         safe_print(f"  {'─'*60}")
  738| 
  739|         top10 = self.store.top_n(10)
  740|         start_indices = {inst: self.train_end_indices[inst] for inst in self.csv_paths}
  741|         end_indices   = {inst: self.total_candles_map[inst]  for inst in self.csv_paths}
  742| 
  743|         with concurrent.futures.ProcessPoolExecutor(max_workers=self.max_workers) as executor:
  744|             future_map = {
  745|                 executor.submit(
  746|                     evaluate_params_multi,
  747|                     r.params,
  748|                     self.csv_paths,
  749|                     self.base_bt_config,
  750|                     str(self.output_dir / "runs_oos"),
  751|                     start_indices,
  752|                     end_indices,
  753|                     self.weights,
  754|                     self.use_llm,
  755|                 ): r for r in top10
  756|             }
  757| 
  758|             for future in concurrent.futures.as_completed(future_map):
  759|                 orig_res = future_map[future]
  760|                 try:
  761|                     result = future.result()
  762|                 except Exception as exc:
  763|                     tuner_log.warning(f"OOS worker raised: {exc}")
  764|                     continue
  765| 
  766|                 score = result["final_score"]
  767|                 safe_print(
  768|                     f"  [OOS ] score={score:>+.4f}  "
  769|                     f"consist_pen={result['consistency_penalty']:>.4f}  "
  770|                     f"{self._params_str(orig_res.params)}"
  771|                 )
  772| 
  773|                 oos_tr = TunerResult(
  774|                     iteration           = self.iteration,
  775|                     params              = orig_res.params,
  776|                     metrics             = self._extract_display_metrics(result),
  777|                     score               = score,
  778|                     elapsed_s           = 0.0,
  779|                     instrument          = "MULTI_OOS",
  780|                     phase               = "oos_validation",
  781|                     instrument_results  = result["instrument_results"],
  782|                     consistency_penalty = result["consistency_penalty"],
  783|                     config_snapshot     = result["config_snapshot"],
  784|                 )
  785|                 self.store.add(oos_tr)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- scripts.training.auto_tuner_multi:AutoTuner._save_final_report  scripts/training/auto_tuner_multi.py:822  `def _save_final_report(self) -> None:`
- scripts.training.auto_tuner_multi:AutoTuner._params_str  scripts/training/auto_tuner_multi.py:835  `def _params_str(params: dict) -> str:`
TRIVIAL (omitted, <= 4 lines): sample_random, AutoTuner._checkpoint

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.best[3], ?.is_duplicate[3], ?.mark_seen[3], ?.save[7], ?.top_20pct_configs[3], ?.top_n[3]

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


============================== PACKET D-0627 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0627 (tier D) - root scripts.training.auto_tuner_multi:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _build_csv_paths -> AutoTuner.__init__ -> ResultStore.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.auto_tuner_multi:main  (scripts/training/auto_tuner_multi.py:881-909)
  881| def main() -> None:
  882|     ap = argparse.ArgumentParser(description="CRT Multi-Instrument Auto-Tuner [v3]")
  883|     ap.add_argument("--csv",         help="Single M15 CSV path (use with --instrument)")
  884|     ap.add_argument("--instrument",  help="Instrument name (e.g. GBPUSD)")
  885|     ap.add_argument("--data-dir",    default="data", help="Directory with M15 CSVs")
  886|     ap.add_argument("--instruments", nargs="+",       help="Instruments to tune (multi mode)")
  887|     ap.add_argument("--output-dir",  default="results/tuner")
  888|     ap.add_argument("--n-iter",      type=int,   default=100)
  889|     ap.add_argument("--seed",        type=int,   default=42)
  890|     ap.add_argument("--workers",     type=int,   default=os.cpu_count() or 4)
  891|     ap.add_argument("--train-split", type=float, default=1.0,
  892|                     help="Fraction of data for In-Sample training (e.g. 0.8)")
  893|     ap.add_argument("--no-llm",      action="store_true",
  894|                     help="Disable LLM gate (faster, fully deterministic)")
  895| 
  896|     args = ap.parse_args()
  897|     csv_paths = _build_csv_paths(args)
  898| 
  899|     tuner = AutoTuner(
  900|         csv_paths       = csv_paths,
  901|         output_dir      = args.output_dir,
  902|         n_iter_phase1   = args.n_iter,
  903|         n_iter_phase2   = max(args.n_iter // 2, 20),
  904|         seed            = args.seed,
  905|         max_workers     = args.workers,
  906|         train_split     = args.train_split,
  907|         use_llm         = not args.no_llm,
  908|     )
  909|     tuner.run()

### scripts.training.auto_tuner_multi:_build_csv_paths  (scripts/training/auto_tuner_multi.py:843-878)
  843| def _build_csv_paths(args: argparse.Namespace) -> dict[str, str]:
  844|     """Resolve instrument→CSV mapping from CLI args."""
  845|     csv_paths: dict[str, str] = {}
  846| 
  847|     if args.csv and args.instrument:
  848|         csv_paths[args.instrument.upper()] = args.csv
  849|         return csv_paths
  850| 
  851|     data_dir = Path(args.data_dir)
  852|     instruments = [i.upper() for i in (args.instruments or [])]
  853| 
  854|     if instruments:
  855|         for inst in instruments:
  856|             # Try common filename patterns
  857|             candidates = [
  858|                 data_dir / f"{inst}_M15.csv",
  859|                 data_dir / f"{inst}.csv",
  860|                 data_dir / f"{inst.lower()}_m15.csv",
  861|             ]
  862|             for c in candidates:
  863|                 if c.exists():
  864|                     csv_paths[inst] = str(c)
  865|                     break
  866|             else:
  867|                 tuner_log.warning(f"No CSV found for {inst} in {data_dir} — skipping.")
  868|     else:
  869|         # Auto-discover all CSVs in data_dir
  870|         for csv_file in sorted(data_dir.glob("*.csv")):
  871|             inst = csv_file.stem.upper().replace("_M15", "").replace("_M1", "")
  872|             csv_paths[inst] = str(csv_file)
  873| 
  874|     if not csv_paths:
  875|         print(f"\n  ERROR: No CSV files resolved. Check --data-dir or --csv / --instrument.\n")
  876|         sys.exit(1)
  877| 
  878|     return csv_paths

### scripts.training.auto_tuner_multi:AutoTuner.__init__  (scripts/training/auto_tuner_multi.py:572-619)
  572|     def __init__(
  573|         self,
  574|         csv_paths:        dict[str, str],
  575|         output_dir:       str  = "results/tuner",
  576|         n_iter_phase1:    int  = 100,
  577|         n_iter_phase2:    int  = 50,
  578|         seed:             int  = 42,
  579|         base_bt_config:   Optional[BacktestConfig] = None,
  580|         checkpoint_every: int  = 20,
  581|         max_workers:      int  = 4,
  582|         train_split:      float = 1.0,
  583|         weights:          Optional[dict[str, float]] = None,
  584|         use_llm:          bool = True,
  585|     ):
  586|         if not csv_paths:
  587|             raise ValueError("csv_paths must contain at least one instrument.")
  588| 
  589|         self.csv_paths        = csv_paths
  590|         self.output_dir       = Path(output_dir)
  591|         self.n_iter_phase1    = n_iter_phase1
  592|         self.n_iter_phase2    = n_iter_phase2
  593|         # Deterministic RNG — immutable seed, no global mutation
  594|         self.rng              = random.Random(seed)
  595|         self.base_bt_config   = base_bt_config
  596|         self.checkpoint_every = checkpoint_every
  597|         self.max_workers      = max_workers
  598|         self.train_split      = train_split
  599|         self.weights          = weights
  600|         self.use_llm          = use_llm
  601| 
  602|         self.store     = ResultStore()
  603|         self.iteration = 0
  604| 
  605|         # Per-instrument data-split indices (train / OOS)
  606|         self.train_end_indices: dict[str, int] = {}
  607|         self.total_candles_map: dict[str, int] = {}
  608|         for instrument, csv_path in csv_paths.items():
  609|             if Path(csv_path).exists():
  610|                 total = CandleLoader(csv_path, instrument).count()
  611|                 self.total_candles_map[instrument]  = total
  612|                 self.train_end_indices[instrument]  = int(total * train_split)
  613|             else:
  614|                 tuner_log.warning(f"CSV not found at init: {csv_path}")
  615|                 self.total_candles_map[instrument]  = 0
  616|                 self.train_end_indices[instrument]  = 0
  617| 
  618|         self.output_dir.mkdir(parents=True, exist_ok=True)
  619|         self.best_score = -999.0
TRIVIAL (omitted, <= 4 lines): ResultStore.__init__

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


============================== PACKET D-0634 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0634 (tier D) - root scripts.training.train_bitnet_contract_c:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_bitnet_contract_c:main  (scripts/training/train_bitnet_contract_c.py:27-91)
   27| def main(argv: list[str] | None = None) -> int:
   28|     p = argparse.ArgumentParser(description="CONTRACT-C BitNet trainer → model.bundle")
   29|     p.add_argument("--csv", action="append", default=[], help="OHLCV CSV (repeatable)")
   30|     p.add_argument("--synthetic", action="store_true", help="Use synthetic data (tests/smoke)")
   31|     p.add_argument("--synthetic-n", type=int, default=256)
   32|     p.add_argument("--out-dir", default="results/bitnet/bundles")
   33|     p.add_argument("--bundle-name", default=None)
   34|     p.add_argument("--epochs", type=int, default=30)
   35|     p.add_argument("--lr", type=float, default=1e-3)
   36|     p.add_argument("--batch-size", type=int, default=64)
   37|     p.add_argument("--seed", type=int, default=42)
   38|     p.add_argument("--hidden-dim", type=int, default=64)
   39|     p.add_argument("--latent-dim", type=int, default=32)
   40|     p.add_argument("--n-res", type=int, default=2)
   41|     p.add_argument("--max-samples", type=int, default=None)
   42|     p.add_argument("--holdout-fraction", type=float, default=0.2)
   43|     p.add_argument(
   44|         "--label-contract",
   45|         default="BITNET_LABEL_ATR_RACE_BULL_V1",
   46|         help="label_contract_id (default DIAGNOSTIC_ONLY ATR race)",
   47|     )
   48|     p.add_argument("-v", "--verbose", action="store_true")
   49|     args = p.parse_args(argv)
   50| 
   51|     logging.basicConfig(
   52|         level=logging.DEBUG if args.verbose else logging.INFO,
   53|         format="%(levelname)s %(name)s: %(message)s",
   54|     )
   55| 
   56|     if not args.synthetic and not args.csv:
   57|         p.error("Provide --csv PATH and/or --synthetic")
   58| 
   59|     cfg = TrainerConfig(
   60|         label_contract_id=args.label_contract,
   61|         hidden_dim=args.hidden_dim,
   62|         latent_dim=args.latent_dim,
   63|         n_residual_blocks=args.n_res,
   64|         epochs=args.epochs,
   65|         lr=args.lr,
   66|         batch_size=args.batch_size,
   67|         seed=args.seed,
   68|         max_samples=args.max_samples,
   69|         holdout_fraction=args.holdout_fraction,
   70|     )
   71|     # Custom L2 dims for synthetic small models
   72|     if args.synthetic and args.hidden_dim != 64:
   73|         pass
   74|     if args.synthetic and cfg.input_dim == 38 and args.hidden_dim <= 16:
   75|         # keep 38 unless user wants tiny - for smoke allow smaller via flags
   76|         pass
   77| 
   78|     result = train_and_export(
   79|         csv_paths=args.csv or None,
   80|         out_dir=args.out_dir,
   81|         cfg=cfg,
   82|         synthetic=args.synthetic,
   83|         synthetic_n=args.synthetic_n,
   84|         bundle_name=args.bundle_name,
   85|     )
   86|     print(f"CONTRACT-C model.bundle → {result.bundle_path}")
   87|     print(f"n_train={result.n_train} n_holdout={result.n_holdout}")
   88|     print(f"train_metrics={result.metrics.get('train')}")
   89|     print(f"holdout_metrics={result.metrics.get('holdout')}")
   90|     print("economic_authority=DIAGNOSTIC_ONLY (no enable authority)")
   91|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.contract_c_trainer:train_and_export  src/bitnet/contract_c_trainer.py:601  `def train_and_export(`  - Full R1 path: dataset → train → model.bundle.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
bitnet.contract_c_trainer.TrainerConfig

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


============================== PACKET D-0635 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0635 (tier D) - root scripts.training.train_gaussian_xauusd:_pearson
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _pearson
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.training.train_gaussian_xauusd:_pearson  (scripts/training/train_gaussian_xauusd.py:109-117)
  109| def _pearson(xs: list[float], ys: list[float]) -> float:
  110|     n = len(xs)
  111|     if n < 3:
  112|         return 0.0
  113|     mx, my = sum(xs) / n, sum(ys) / n
  114|     cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / n
  115|     sx = math.sqrt(sum((x - mx) ** 2 for x in xs) / n)
  116|     sy = math.sqrt(sum((y - my) ** 2 for y in ys) / n)
  117|     return cov / (sx * sy) if sx > 0 and sy > 0 else 0.0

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


============================== PACKET D-0001 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0001 (tier D) - root scripts._tmp_measure_rag_ranking:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> measure -> _load_gold -> _questions -> _norm
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts._tmp_measure_rag_ranking:main  (scripts/_tmp_measure_rag_ranking.py:138-194)
  138| def main() -> None:
  139|     ap = argparse.ArgumentParser()
  140|     ap.add_argument("--limit", type=int, default=95)
  141|     ap.add_argument("--gold", choices=["original", "remapped", "current"], default=None)
  142|     ap.add_argument("--compare", action="store_true", help="Measure original and remapped")
  143|     ap.add_argument("--out", type=str, default=str(EVAL / "measure_file_route_report.json"))
  144|     args = ap.parse_args()
  145| 
  146|     results = []
  147|     if args.compare or args.gold is None:
  148|         for kind in ("original", "remapped"):
  149|             # remapped may not exist yet
  150|             p = EVAL / f"benchmark_100.{kind}.json"
  151|             if kind == "remapped" and not p.exists():
  152|                 print("remapped gold missing — run gold_remap.py first")
  153|                 continue
  154|             results.append(measure(kind, args.limit))
  155|     else:
  156|         results.append(measure(args.gold, args.limit))
  157| 
  158|     # Flips: gold file newly in top-5 under remapped vs missing under original,
  159|     # OR same gold but routing helped (present in remapped details matched).
  160|     flips = []
  161|     if len(results) == 2:
  162|         by_id_a = {d["id"]: d for d in results[0]["details"]}
  163|         by_id_b = {d["id"]: d for d in results[1]["details"]}
  164|         for qid, db in by_id_b.items():
  165|             da = by_id_a.get(qid)
  166|             if not da:
  167|                 continue
  168|             if da["recall"] == 0 and db["recall"] > 0:
  169|                 flips.append(
  170|                     {
  171|                         "id": qid,
  172|                         "question": db["question"],
  173|                         "matched_now": db["matched"],
  174|                         "top_files": db["top_files"][:5],
  175|                         "expected": db["expected"],
  176|                     }
  177|                 )
  178|         print("\n=== flips (0 -> >0 Recall) due to routing/remap ===")
  179|         for ex in flips[:5]:
  180|             print(f"  Q{ex['id']}: {ex['question'][:80]}")
  181|             print(f"    matched={ex['matched_now']}")
  182|             print(f"    top={ex['top_files']}")
  183| 
  184|     report = {
  185|         "results": [
  186|             {k: v for k, v in r.items() if k != "details"} | {"n_details": len(r["details"])}
  187|             for r in results
  188|         ],
  189|         "flips_sample": flips[:10],
  190|         "full": results,
  191|     }
  192|     out = Path(args.out)
  193|     out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  194|     print(f"wrote {out}")

### scripts._tmp_measure_rag_ranking:measure  (scripts/_tmp_measure_rag_ranking.py:55-135)
   55| def measure(kind: str, limit: int | None, top_k: int = 5) -> dict[str, Any]:
   56|     import sys
   57| 
   58|     sys.path.insert(0, str(ROOT / "src"))
   59|     from retrieval import RetrievalPipeline
   60|     from retrieval.config import build_default_config
   61| 
   62|     path, data = _load_gold(kind)
   63|     questions = _questions(data, limit)
   64|     cfg = build_default_config()
   65|     pipe = RetrievalPipeline(cfg)
   66|     t0 = time.time()
   67|     pipe.lexical.ensure_loaded()
   68|     load_s = time.time() - t0
   69|     print(
   70|         f"[{kind}] gold={path.name} N={len(questions)} "
   71|         f"candidate_n={cfg.candidate_n} file_route_boost={getattr(cfg, 'file_route_boost', None)} "
   72|         f"load={load_s:.2f}s backend={pipe.lexical._backend}"
   73|     )
   74| 
   75|     recalls: list[float] = []
   76|     any_hit = 0
   77|     latencies: list[float] = []
   78|     examples_flip: list[dict[str, Any]] = []  # filled by caller for compare
   79| 
   80|     details = []
   81|     for q in questions:
   82|         expected = [_norm(x) for x in (q.get("expected_files") or [])]
   83|         t1 = time.time()
   84|         ctx = pipe.retrieve_assembly(q["question"], top_k=top_k)
   85|         latencies.append(time.time() - t1)
   86|         seen: list[str] = []
   87|         seen_set: set[str] = set()
   88|         for h in ctx.chunks:
   89|             fp = _norm(h.filepath)
   90|             if fp not in seen_set:
   91|                 seen_set.add(fp)
   92|                 seen.append(fp)
   93|         matched = [ef for ef in expected if ef in seen_set]
   94|         # also basename match soft
   95|         if not matched and expected:
   96|             seen_bases = {s.rsplit("/", 1)[-1].lower() for s in seen_set}
   97|             matched = [
   98|                 ef
   99|                 for ef in expected
  100|                 if ef.rsplit("/", 1)[-1].lower() in seen_bases
  101|             ]
  102|         r = (len(matched) / len(expected)) if expected else 0.0
  103|         recalls.append(r)
  104|         if matched:
  105|             any_hit += 1
  106|         details.append(
  107|             {
  108|                 "id": q.get("id"),
  109|                 "question": q.get("question"),
  110|                 "expected": expected,
  111|                 "top_files": seen,
  112|                 "matched": matched,
  113|                 "recall": r,
  114|             }
  115|         )
  116| 
  117|     mean_r = sum(recalls) / max(len(recalls), 1)
  118|     warm = sorted(latencies)[len(latencies) // 2] if latencies else 0.0
  119|     out = {
  120|         "kind": kind,
  121|         "gold_path": str(path),
  122|         "n": len(questions),
  123|         "mean_file_recall_at_5": mean_r,
  124|         "pct_questions_any_gold_in_top5": any_hit / max(len(questions), 1),
  125|         "median_latency_s": warm,
  126|         "p95_latency_s": sorted(latencies)[int(0.95 * (len(latencies) - 1))] if latencies else 0.0,
  127|         "details": details,
  128|     }
  129|     print(
  130|         f"[{kind}] mean_file_Recall@5={mean_r:.4f}  "
  131|         f"any_hit={any_hit}/{len(questions)}  "
  132|         f"median_s={warm:.3f} p95_s={out['p95_latency_s']:.3f}"
  133|     )
  134|     print(f"[{kind}] baselines: ranking-only=0.0385  pre-ranking=0.0211")
  135|     return out

### scripts._tmp_measure_rag_ranking:_load_gold  (scripts/_tmp_measure_rag_ranking.py:23-41)
   23| def _load_gold(kind: str) -> tuple[Path, dict[str, Any]]:
   24|     mapping = {
   25|         "original": EVAL / "benchmark_100.original.json",
   26|         "remapped": EVAL / "benchmark_100.remapped.json",
   27|         "current": EVAL / "benchmark_100.json",
   28|     }
   29|     # Prefer explicit; fall back
   30|     path = mapping.get(kind, EVAL / kind)
   31|     if kind == "original" and not path.exists():
   32|         path = EVAL / "benchmark_100.json"
   33|     if kind == "remapped" and not path.exists():
   34|         # active pointer
   35|         ptr = EVAL / "benchmark_100.active"
   36|         if ptr.exists():
   37|             path = EVAL / ptr.read_text(encoding="utf-8").strip()
   38|         else:
   39|             path = EVAL / "benchmark_100.json"
   40|     data = json.loads(path.read_text(encoding="utf-8"))
   41|     return path, data
STUBS (callees outside this flow - signature + first docstring line only)
- retrieval.config:build_default_config  src/retrieval/config.py:154  `def build_default_config() -> RetrievalConfig:`  - Build a RetrievalConfig from the literals that ran when fields had defaults.
- retrieval:RetrievalPipeline.__init__  src/retrieval/__init__.py:74  `def __init__(self, config: RetrievalConfig | None = None) -> None:`
- retrieval.lexical:LexicalIndex.ensure_loaded  src/retrieval/lexical.py:415  `def ensure_loaded(self) -> None:`
- retrieval:RetrievalPipeline.retrieve_assembly  src/retrieval/__init__.py:110  `def retrieve_assembly(`
TRIVIAL (omitted, <= 4 lines): _questions, _norm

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


============================== PACKET D-0006 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0006 (tier D) - root scripts.analysis.asset_writer_census:_Scan.visit_ClassDef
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _Scan.visit_ClassDef -> _Scan.visit_FunctionDef [i] -> _Scan.visit_Call [i] -> _open_is_write -> module_name -> _expr
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.asset_writer_census:_Scan.visit_Call  (scripts/analysis/asset_writer_census.py:67-89)
   67|     def visit_Call(self, node: ast.Call) -> None:
   68|         call = ""
   69|         keep = False
   70|         if isinstance(node.func, ast.Name) and node.func.id == "open":
   71|             call = "open"
   72|             keep = _open_is_write(node)
   73|         elif isinstance(node.func, ast.Attribute) and node.func.attr in WRITE_ATTRS:
   74|             call = node.func.attr
   75|             keep = True
   76|         if keep:
   77|             target = node.args[0] if node.args else None
   78|             writer = self.stack[-1] if self.stack else "<module>"
   79|             self.rows.append(
   80|                 {
   81|                     "module": module_name(self.path),
   82|                     "writer_symbol": writer,
   83|                     "call": call,
   84|                     "path_literal_or_expr": _expr(target),
   85|                     "file": str(self.path.relative_to(ROOT)).replace("\\", "/"),
   86|                     "line": node.lineno,
   87|                 }
   88|             )
   89|         self.generic_visit(node)

### scripts.analysis.asset_writer_census:_open_is_write  (scripts/analysis/asset_writer_census.py:35-46)
   35| def _open_is_write(call: ast.Call) -> bool:
   36|     mode = None
   37|     if len(call.args) >= 2:
   38|         mode = call.args[1]
   39|     for kw in call.keywords:
   40|         if kw.arg == "mode":
   41|             mode = kw.value
   42|     if mode is None:
   43|         return False
   44|     if isinstance(mode, ast.Constant) and isinstance(mode.value, str):
   45|         return any(flag in mode.value for flag in ("w", "a", "x", "+"))
   46|     return True

### scripts.analysis.asset_writer_census:module_name  (scripts/analysis/asset_writer_census.py:18-23)
   18| def module_name(path: Path) -> str:
   19|     rel = path.relative_to(ROOT).with_suffix("")
   20|     parts = list(rel.parts)
   21|     if parts and parts[0] == "src":
   22|         parts = parts[1:]
   23|     return ".".join(parts)

### scripts.analysis.asset_writer_census:_expr  (scripts/analysis/asset_writer_census.py:26-32)
   26| def _expr(node: ast.AST | None) -> str:
   27|     if node is None:
   28|         return ""
   29|     try:
   30|         return ast.unparse(node)
   31|     except Exception:
   32|         return type(node).__name__
TRIVIAL (omitted, <= 4 lines): _Scan.visit_ClassDef, _Scan.visit_FunctionDef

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


============================== PACKET D-0007 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0007 (tier D) - root scripts.analysis.asset_writer_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> census -> _Scan.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.asset_writer_census:main  (scripts/analysis/asset_writer_census.py:109-114)
  109| def main() -> int:
  110|     rows = census()
  111|     for row in rows:
  112|         print(json.dumps(row, ensure_ascii=False))
  113|     print(f"# n={len(rows)} writers={len({(r['module'], r['writer_symbol']) for r in rows})}", file=sys.stderr)
  114|     return 0

### scripts.analysis.asset_writer_census:census  (scripts/analysis/asset_writer_census.py:92-106)
   92| def census() -> list[dict]:
   93|     rows: list[dict] = []
   94|     for root in SCAN_ROOTS:
   95|         for path in sorted(root.rglob("*.py")):
   96|             if "__pycache__" in path.parts:
   97|                 continue
   98|             try:
   99|                 tree = ast.parse(path.read_text(encoding="utf-8"))
  100|             except (SyntaxError, UnicodeError):
  101|                 continue
  102|             scan = _Scan(path)
  103|             scan.visit(tree)
  104|             rows.extend(scan.rows)
  105|     rows.sort(key=lambda r: (r["module"], r["writer_symbol"], r["call"], r["file"], r["line"]))
  106|     return rows
TRIVIAL (omitted, <= 4 lines): _Scan.__init__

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


============================== PACKET D-0011 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0011 (tier D) - root scripts.analysis.behavior_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _collect_function_constants -> _is_config_wired [i] -> _maturity [i] -> check_migrated [i] -> _to_markdown [i]
- Called from: scripts.analysis.behavior_census:build_report, scripts.analysis.behavior_census:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.behavior_census:_collect_function_constants  (scripts/analysis/behavior_census.py:240-292)
  240| def _collect_function_constants(tree: ast.AST, rel: str) -> list[dict]:
  241|     """FUNCTION-BODY numeric constants — reported SEPARATELY from `_collect_constants`.
  242| 
  243|     T-10 (2026-07-19). `_collect_constants` deliberately sees only module/class-level
  244|     assignments, which is the right scope for the config-first maturity ladder (a signature
  245|     default overridden via `from_prod_config` is config-readiness-OK, not hidden debt).
  246| 
  247|     But that scope MISSES an entire class of hidden runtime constant: a literal assigned inside a
  248|     method body, e.g. ``_ROLL_N = 200`` / ``window = 5`` in `feature_pipeline.compute_*`. Those
  249|     are exactly the numbers the config-first doctrine cares about, and they were invisible.
  250| 
  251|     Reported under a DISTINCT key rather than merged into `behavioral`/`hardcoded`, on purpose:
  252|     the existing regression floors (e.g. `test_crt_engine_no_genuine_hardcoded`) assert those
  253|     lists are empty. Merging would break them — not because anything regressed, but because the
  254|     measurement definition changed. Keeping this additive preserves the meaning of every existing
  255|     assertion while making the new layer visible.
  256|     """
  257|     found: list[dict] = []
  258| 
  259|     def _walk(body, cls_scope: str | None):
  260|         for node in body:
  261|             if isinstance(node, ast.ClassDef):
  262|                 _walk(node.body, cls_scope=node.name)
  263|                 continue
  264|             if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
  265|                 continue
  266|             fq = f"{cls_scope}.{node.name}" if cls_scope else node.name
  267|             for sub in ast.walk(node):
  268|                 targets = []
  269|                 if isinstance(sub, ast.Assign):
  270|                     targets = [t.id for t in sub.targets if isinstance(t, ast.Name)]
  271|                     value = sub.value
  272|                 elif isinstance(sub, ast.AnnAssign) and isinstance(sub.target, ast.Name):
  273|                     targets = [sub.target.id]
  274|                     value = sub.value
  275|                 else:
  276|                     continue
  277|                 if value is None:
  278|                     continue
  279|                 rep = _numeric_repr(value)
  280|                 if rep is None:
  281|                     continue
  282|                 for nm in targets:
  283|                     found.append({
  284|                         "name": nm,
  285|                         "value": rep,
  286|                         "line": sub.lineno,
  287|                         "scope": f"def {fq}",
  288|                         "verdict": _classify(nm, rel, fq),
  289|                     })
  290| 
  291|     _walk(tree.body, cls_scope=None)
  292|     return found

### scripts.analysis.behavior_census:_is_config_wired  (scripts/analysis/behavior_census.py:295-302)
  295| def _is_config_wired(source: str) -> bool:
  296|     return (
  297|         "from_prod_config" in source
  298|         or "get_prod_section" in source
  299|         or "_require_decision_cfg" in source
  300|         or "_cfg_require" in source
  301|         or "_planner_require" in source
  302|     )

### scripts.analysis.behavior_census:_maturity  (scripts/analysis/behavior_census.py:305-319)
  305| def _maturity(behavioral_total: int, hardcoded_count: int, config_wired: bool) -> str:
  306|     """Behavior-ladder maturity (GOAL_SEEKING is orthogonal — see is_goal_seeking marker, never a rung).
  307|         CONFIG_DRIVEN  zero behavioral code constants (fully externalized)
  308|         CONFIG_WIRED   behavioral canonical-defaults remain BUT every one routes through config
  309|                        (in-file from_prod_config OR externally injected by a consumer/schema class)
  310|         HARD_CODED     genuine magic-number debt remains (behavioral consts neither in-file- nor
  311|                        externally-wired)"""
  312|     if behavioral_total == 0:
  313|         return "CONFIG_DRIVEN"
  314|     if hardcoded_count == 0 and config_wired:
  315|         return "CONFIG_WIRED"
  316|     if hardcoded_count == 0:
  317|         # all behavioral consts are externally wired (e.g. FusionConfig built by engine_runner)
  318|         return "CONFIG_WIRED"
  319|     return "HARD_CODED"

### scripts.analysis.behavior_census:check_migrated  (scripts/analysis/behavior_census.py:396-415)
  396| def check_migrated(report: dict) -> list[str]:
  397|     """Return regression messages (empty = clean) for the Batch-A migrated modules. Pins the
  398|     maturity ladder so behavior cannot silently drift back into code."""
  399|     problems: list[str] = []
  400|     mods = report["modules"]
  401|     for rel in _MIGRATED_NO_CONST:
  402|         b = mods.get(rel, {})
  403|         if b.get("behavioral"):
  404|             problems.append(f"{rel}: behavioral constants must be fully removed, found {b['behavioral']}")
  405|         if b and b.get("maturity") != "CONFIG_DRIVEN":
  406|             problems.append(f"{rel}: maturity must be CONFIG_DRIVEN, got {b.get('maturity')}")
  407|     for rel in _MIGRATED_WIRED:
  408|         b = mods.get(rel)
  409|         if b is None:
  410|             continue  # no constants at all is fine
  411|         if not b.get("config_wired"):
  412|             problems.append(f"{rel}: migrated module is no longer config-wired (from_prod_config missing)")
  413|         if b.get("maturity") not in ("CONFIG_WIRED", "CONFIG_DRIVEN"):
  414|             problems.append(f"{rel}: maturity regressed to {b.get('maturity')} (expected CONFIG_WIRED/CONFIG_DRIVEN)")
  415|     return problems

### scripts.analysis.behavior_census:_to_markdown  (scripts/analysis/behavior_census.py:418-471)
  418| def _to_markdown(report: dict) -> str:
  419|     s = report["summary"]
  420|     m = report["maturity_summary"]
  421|     lines = [
  422|         "# Behavior Census — live-spine BEHAVIORAL constant inventory",
  423|         "",
  424|         f"_Generated {report['generated_at']} by `scripts/analysis/behavior_census.py` (read-only)._",
  425|         "",
  426|         f"**Totals** — BEHAVIORAL {s['BEHAVIORAL']} · STRUCTURAL {s['STRUCTURAL']} · "
  427|         f"GOAL_SEEKING {s['GOAL_SEEKING']} · UNCLASSIFIED {s['UNCLASSIFIED']}",
  428|         "",
  429|         f"**Maturity ladder** (behavior) — CONFIG_DRIVEN {m['CONFIG_DRIVEN']} · "
  430|         f"CONFIG_WIRED {m['CONFIG_WIRED']} · HARD_CODED {m['HARD_CODED']}  "
  431|         f"_(GOAL_SEEKING is orthogonal, not a rung)_",
  432|         "",
  433|         "## Maturity by module (behavioral modules)",
  434|         "",
  435|         "_Behavioral = all behavioral literals; Hardcoded = genuine debt (neither in-file- nor "
  436|         "externally-wired); Ext-wired = config-injected by a consumer/schema class._",
  437|         "",
  438|         "| Module | Behavioral | Ext-wired | Hardcoded | Maturity | Goal-seeking |",
  439|         "|---|---|---|---|---|---|",
  440|     ]
  441|     _tracked = _MIGRATED_NO_CONST + _MIGRATED_WIRED
  442|     for rel, b in report["modules"].items():
  443|         # Show behavioral modules, goal-seeking modules, and the tracked migrated exemplars
  444|         # (incl. fully-externalized ones with 0 behavioral consts); skip pure-structural noise.
  445|         if not b["behavioral"] and not b["is_goal_seeking"] and rel not in _tracked:
  446|             continue
  447|         lines.append(
  448|             f"| `{rel}` | {len(b['behavioral'])} | {len(b['externally_wired'])} | "
  449|             f"{len(b['hardcoded'])} | {b['maturity']} | {'yes' if b['is_goal_seeking'] else '-'} |"
  450|         )
  451|     lines += [
  452|         "",
  453|         "## Future config opportunities (GENUINE HARD_CODED debt — excludes externally-wired)",
  454|         "",
  455|     ]
  456|     fo = report["future_config_opportunities"]
  457|     lines += [f"- `{x}`" for x in fo] if fo else ["_none_"]
  458|     lines += ["", "## Per-module", ""]
  459|     for rel, b in report["modules"].items():
  460|         wired = "config-wired" if b["config_wired"] else "NOT config-wired"
  461|         lines.append(f"### `{rel}` — {b['maturity']} · {wired}")
  462|         for label, key in (("BEHAVIORAL", "behavioral"), ("STRUCTURAL", "structural"),
  463|                            ("GOAL_SEEKING", "goal_seeking"), ("UNCLASSIFIED", "unclassified")):
  464|             if b[key]:
  465|                 lines.append(f"- **{label}**: " + "; ".join(b[key]))
  466|         if b.get("externally_wired"):
  467|             lines.append(f"- **EXTERNALLY-WIRED** (config-injected, not debt): " + "; ".join(b["externally_wired"]))
  468|         if b.get("hardcoded"):
  469|             lines.append(f"- **GENUINE HARD_CODED**: " + "; ".join(b["hardcoded"]))
  470|         lines.append("")
  471|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.behavior_census:_numeric_repr  scripts/analysis/behavior_census.py:153  `def _numeric_repr(node: ast.AST) -> str | None:`  - Return a compact repr if node is a numeric literal / container of numerics, else None.
- scripts.analysis.behavior_census:_classify  scripts/analysis/behavior_census.py:191  `def _classify(name: str, rel: str, scope: str = "<module>") -> str:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_walk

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


============================== PACKET D-0012 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0012 (tier D) - root scripts.analysis.behavior_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_report -> _iter_live_files -> _rel -> _collect_read_keys -> _collect_constants -> _numeric_repr -> _classify
- Called from: scripts.analysis.behavior_census:_collect_function_constants

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.behavior_census:main  (scripts/analysis/behavior_census.py:474-508)
  474| def main() -> int:
  475|     ap = argparse.ArgumentParser(description="Config-first behavior census (read-only).")
  476|     ap.add_argument("--check", action="store_true", help="exit 1 if a migrated module regressed")
  477|     args = ap.parse_args()
  478| 
  479|     report = build_report()
  480|     problems = check_migrated(report)
  481| 
  482|     if args.check:
  483|         if problems:
  484|             print("BEHAVIOR CENSUS REGRESSION:")
  485|             for p in problems:
  486|                 print(f"  - {p}")
  487|             return 1
  488|         print("behavior census: migrated modules OK")
  489|         return 0
  490| 
  491|     out_dir = _ROOT / "docs" / "research-readiness"
  492|     out_dir.mkdir(parents=True, exist_ok=True)
  493|     (out_dir / "behavior-census-report.json").write_text(
  494|         json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
  495|     (out_dir / "behavior-census-report.md").write_text(_to_markdown(report), encoding="utf-8")
  496|     s = report["summary"]
  497|     mat = report["maturity_summary"]
  498|     print(f"behavior census written → docs/research-readiness/behavior-census-report.{{json,md}}")
  499|     print(f"  BEHAVIORAL {s['BEHAVIORAL']} · STRUCTURAL {s['STRUCTURAL']} · "
  500|           f"GOAL_SEEKING {s['GOAL_SEEKING']} · UNCLASSIFIED {s['UNCLASSIFIED']}")
  501|     print(f"  maturity: CONFIG_DRIVEN {mat['CONFIG_DRIVEN']} · CONFIG_WIRED {mat['CONFIG_WIRED']} · "
  502|           f"HARD_CODED {mat['HARD_CODED']}")
  503|     print(f"  future config opportunities: {len(report['future_config_opportunities'])}")
  504|     if problems:
  505|         print("  WARNING — migrated-module regressions:")
  506|         for p in problems:
  507|             print(f"    - {p}")
  508|     return 0

### scripts.analysis.behavior_census:build_report  (scripts/analysis/behavior_census.py:322-393)
  322| def build_report() -> dict:
  323|     modules: dict[str, dict] = {}
  324|     summary = {"STRUCTURAL": 0, "BEHAVIORAL": 0, "GOAL_SEEKING": 0, "UNCLASSIFIED": 0}
  325|     maturity_summary = {"CONFIG_DRIVEN": 0, "CONFIG_WIRED": 0, "HARD_CODED": 0}
  326|     future_opportunities: list[str] = []
  327| 
  328|     files = _iter_live_files()
  329|     read_keys = _collect_read_keys(files)  # corpus-wide external-wiring evidence (WI-1)
  330| 
  331|     for p in files:
  332|         rel = _rel(p)
  333|         src = p.read_text(encoding="utf-8")
  334|         try:
  335|             tree = ast.parse(src)
  336|         except SyntaxError:
  337|             continue
  338|         consts = _collect_constants(tree, rel)
  339|         # T-10: collect function-body constants BEFORE the skip decision. feature_pipeline.py has
  340|         # ZERO module/class-level constants (SWING_WINDOW became a lazy __getattr__), so the old
  341|         # ordering skipped the single most constant-dense module in the feature layer outright —
  342|         # a silent blind spot that would have read as "clean".
  343|         fn_consts = _collect_function_constants(tree, rel)
  344|         # Always include the explicitly-tracked migrated modules even when they carry zero
  345|         # constants (e.g. dynamic_threshold.py after full externalization) so their maturity
  346|         # is reported + assertable, not silently absent.
  347|         if not consts and not fn_consts and rel not in (_MIGRATED_NO_CONST + _MIGRATED_WIRED):
  348|             continue
  349|         wired = _is_config_wired(src)
  350|         bucket = {"behavioral": [], "structural": [], "goal_seeking": [], "unclassified": [],
  351|                   "config_wired": wired, "externally_wired": [], "hardcoded": []}
  352|         hardcoded_count = 0
  353|         for c in consts:
  354|             summary[c["verdict"]] += 1
  355|             key = {"BEHAVIORAL": "behavioral", "STRUCTURAL": "structural",
  356|                    "GOAL_SEEKING": "goal_seeking", "UNCLASSIFIED": "unclassified"}[c["verdict"]]
  357|             label = f"{c['scope']}.{c['name']}={c['value']} (L{c['line']})"
  358|             bucket[key].append(label)
  359|             if c["verdict"] != "BEHAVIORAL":
  360|                 continue
  361|             # External-injection: name read as a config key anywhere, OR owned by a schema class.
  362|             ext_wired = (c["name"] in read_keys) or (c["scope"] in _CONFIG_SCHEMA_CLASSES)
  363|             if ext_wired:
  364|                 bucket["externally_wired"].append(label)
  365|             if wired or ext_wired:
  366|                 continue  # routed through config (in-file or external) — not genuine debt
  367|             # Genuine HARD_CODED debt = future config opportunity.
  368|             hardcoded_count += 1
  369|             bucket["hardcoded"].append(label)
  370|             future_opportunities.append(f"{rel}:{c['line']} {c['name']}={c['value']}")
  371|         # Maturity ladder (behavior) + orthogonal goal-seeking marker (kept separate from the
  372|         # goal_seeking constant LIST so the marker never becomes a maturity rung).
  373|         # T-10: function-body constants, ADDITIVE and non-maturity-affecting (see
  374|         # _collect_function_constants for why they are not merged into `behavioral`/`hardcoded`).
  375|         bucket["function_constants"] = [
  376|             f"{c['scope']}.{c['name']}={c['value']} (L{c['line']})" for c in fn_consts
  377|         ]
  378|         bucket["function_behavioral"] = [
  379|             f"{c['scope']}.{c['name']}={c['value']} (L{c['line']})"
  380|             for c in fn_consts if c["verdict"] == "BEHAVIORAL"
  381|         ]
  382|         bucket["maturity"] = _maturity(len(bucket["behavioral"]), hardcoded_count, wired)
  383|         bucket["is_goal_seeking"] = bool(bucket["goal_seeking"])
  384|         maturity_summary[bucket["maturity"]] += 1
  385|         modules[rel] = bucket
  386| 
  387|     return {
  388|         "generated_at": datetime.now(timezone.utc).isoformat(),
  389|         "summary": summary,
  390|         "maturity_summary": maturity_summary,
  391|         "future_config_opportunities": sorted(future_opportunities),
  392|         "modules": dict(sorted(modules.items())),
  393|     }

### scripts.analysis.behavior_census:_iter_live_files  (scripts/analysis/behavior_census.py:140-150)
  140| def _iter_live_files() -> list[Path]:
  141|     out: list[Path] = []
  142|     for d in _SCAN_DIRS:
  143|         for p in sorted((_SRC / d).rglob("*.py")):
  144|             if p.name == "__init__.py":
  145|                 continue
  146|             rel = _rel(p)
  147|             if any(frag in rel.lower() for frag in _DORMANT_FRAGMENTS):
  148|                 continue
  149|             out.append(p)
  150|     return out

### scripts.analysis.behavior_census:_collect_read_keys  (scripts/analysis/behavior_census.py:109-115)
  109| def _collect_read_keys(files: list[Path]) -> set[str]:
  110|     """Config-key string literals read anywhere in the live corpus (the external-wiring evidence)."""
  111|     keys: set[str] = set()
  112|     for p in files:
  113|         for m in _KEY_READ_RE.finditer(p.read_text(encoding="utf-8")):
  114|             keys.add(m.group(1) or m.group(2))
  115|     return keys

### scripts.analysis.behavior_census:_collect_constants  (scripts/analysis/behavior_census.py:205-237)
  205| def _collect_constants(tree: ast.AST, rel: str) -> list[dict]:
  206|     """Module-level + class-level numeric constant assignments (NOT function-body / signature)."""
  207|     found: list[dict] = []
  208| 
  209|     def _scan_body(body, scope: str):
  210|         for node in body:
  211|             targets = []
  212|             if isinstance(node, ast.Assign):
  213|                 targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
  214|                 value = node.value
  215|             elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
  216|                 targets = [node.target.id]
  217|                 value = node.value
  218|             else:
  219|                 if isinstance(node, ast.ClassDef):
  220|                     _scan_body(node.body, scope=node.name)  # class-level constants
  221|                 continue
  222|             if value is None:
  223|                 continue
  224|             rep = _numeric_repr(value)
  225|             if rep is None:
  226|                 continue
  227|             for nm in targets:
  228|                 found.append({
  229|                     "name": nm,
  230|                     "value": rep,
  231|                     "line": node.lineno,
  232|                     "scope": scope,
  233|                     "verdict": _classify(nm, rel, scope),
  234|                 })
  235| 
  236|     _scan_body(tree.body, scope="<module>")
  237|     return found

### scripts.analysis.behavior_census:_numeric_repr  (scripts/analysis/behavior_census.py:153-168)
  153| def _numeric_repr(node: ast.AST) -> str | None:
  154|     """Return a compact repr if node is a numeric literal / container of numerics, else None."""
  155|     if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
  156|         return repr(node.value)
  157|     if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)) and isinstance(node.operand, ast.Constant):
  158|         if isinstance(node.operand.value, (int, float)) and not isinstance(node.operand.value, bool):
  159|             return ("-" if isinstance(node.op, ast.USub) else "") + repr(node.operand.value)
  160|     if isinstance(node, (ast.Tuple, ast.List)):
  161|         parts = [_numeric_repr(e) for e in node.elts]
  162|         if parts and all(p is not None for p in parts):
  163|             return ("[" + ", ".join(parts) + "]")  # container of numerics
  164|     if isinstance(node, ast.Dict):
  165|         vals = [_numeric_repr(v) for v in node.values]
  166|         if vals and all(v is not None for v in vals):
  167|             return "{...numeric...}"
  168|     return None

### scripts.analysis.behavior_census:_classify  (scripts/analysis/behavior_census.py:191-202)
  191| def _classify(name: str, rel: str, scope: str = "<module>") -> str:
  192|     if _GOAL_SEEKING_RE.search(rel) or _GOAL_SEEKING_RE.search(name):
  193|         return "GOAL_SEEKING"
  194|     # Output/state-schema field defaults are placeholders, not behavior.
  195|     if _RESULT_SCHEMA_RE.search(scope) or scope in _RUNTIME_STATE_CLASSES:
  196|         return "STRUCTURAL"
  197|     # Structural takes precedence (a *_window_size is structural even if it contains 'size').
  198|     if _STRUCTURAL_RE.search(name):
  199|         return "STRUCTURAL"
  200|     if _BEHAVIORAL_RE.search(name):
  201|         return "BEHAVIORAL"
  202|     return "UNCLASSIFIED"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.behavior_census:check_migrated  scripts/analysis/behavior_census.py:396  `def check_migrated(report: dict) -> list[str]:`  - Return regression messages (empty = clean) for the Batch-A migrated modules. Pins the
- scripts.analysis.behavior_census:_to_markdown  scripts/analysis/behavior_census.py:418  `def _to_markdown(report: dict) -> str:`
- scripts.analysis.behavior_census:_collect_function_constants  scripts/analysis/behavior_census.py:240  `def _collect_function_constants(tree: ast.AST, rel: str) -> list[dict]:`  - FUNCTION-BODY numeric constants — reported SEPARATELY from `_collect_constants`.
- scripts.analysis.behavior_census:_is_config_wired  scripts/analysis/behavior_census.py:295  `def _is_config_wired(source: str) -> bool:`
- scripts.analysis.behavior_census:_maturity  scripts/analysis/behavior_census.py:305  `def _maturity(behavioral_total: int, hardcoded_count: int, config_wired: bool) -> str:`  - Behavior-ladder maturity (GOAL_SEEKING is orthogonal — see is_goal_seeking marker, never a rung).
TRIVIAL (omitted, <= 4 lines): _rel

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET D-0013 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0013 (tier D) - root scripts.analysis.blind_label_rasterize:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> extract_svgs -> arm_c_item_ids -> _render
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.blind_label_rasterize:main  (scripts/analysis/blind_label_rasterize.py:98-121)
   98| def main(argv=None) -> int:
   99|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
  100|     ap.add_argument("--items", default=None, help="comma-separated item_ids")
  101|     ap.add_argument("--arm-c", action="store_true", help="render the 20 Arm-C annotation images")
  102|     ap.add_argument("--out", required=True)
  103|     args = ap.parse_args(argv)
  104| 
  105|     svgs = extract_svgs()
  106|     if args.arm_c:
  107|         ids = arm_c_item_ids()
  108|     elif args.items:
  109|         ids = [s.strip() for s in args.items.split(",") if s.strip()]
  110|     else:
  111|         raise SystemExit("pass --arm-c or --items")
  112| 
  113|     missing = [i for i in ids if i not in svgs]
  114|     if missing:
  115|         raise SystemExit(f"no SVG in stimulus for: {missing}")
  116| 
  117|     written = asyncio.run(_render(svgs, ids, Path(args.out)))
  118|     print(f"rendered {len(written)} PNG(s) -> {args.out}")
  119|     for w in written:
  120|         print(f"  {w.name}  ({w.stat().st_size:,} bytes)")
  121|     return 0

### scripts.analysis.blind_label_rasterize:arm_c_item_ids  (scripts/analysis/blind_label_rasterize.py:48-56)
   48| def arm_c_item_ids() -> list[str]:
   49|     """The 20 items Arm C needs: each Arm-C repeat AND the Arm-A original it repeats."""
   50|     m = json.load(io.open(MANIFEST, encoding="utf-8"))
   51|     cs = [i for i in m["items"] if i["arm"] == "C"]
   52|     ids: list[str] = []
   53|     for c in cs:
   54|         ids.append(c["repeat_of"])   # original first
   55|         ids.append(c["item_id"])     # then the repeat
   56|     return ids

### scripts.analysis.blind_label_rasterize:_render  (scripts/analysis/blind_label_rasterize.py:59-95)
   59| async def _render(svgs: dict[str, str], item_ids: list[str], out_dir: Path) -> list[Path]:
   60|     from playwright.async_api import async_playwright
   61| 
   62|     out_dir.mkdir(parents=True, exist_ok=True)
   63|     written: list[Path] = []
   64|     async with async_playwright() as p:
   65|         browser = await p.chromium.launch()
   66|         page = await browser.new_page(viewport={"width": 760, "height": 300},
   67|                                        device_scale_factor=2)
   68|         # Sanity: the stimulus is dark-themed; a screenshot that came out mostly white would
   69|         # mean the CSS did not apply. Verified after render in __main__.
   70|         for item in item_ids:
   71|             svg = svgs[item]
   72|             # CRITICAL FIDELITY REQUIREMENT -- the SVG references CSS custom properties
   73|             # (var(--up)/var(--down)/var(--mark)) and .candles' own background, ALL of which
   74|             # live in session_01.html's <style> block. Rendering the bare <svg> without them
   75|             # silently destroys three visual channels at once: the green/red up-down
   76|             # distinction, the dark chart background, and the ORANGE HIGHLIGHT + dashed
   77|             # vertical line that identify the marked (target) bar. An annotator shown that
   78|             # degraded image is not looking at the stimulus the experiment froze, and the
   79|             # resulting labels would be uninterpretable while appearing perfectly normal.
   80|             # These values are copied verbatim from the committed stimulus, not invented.
   81|             html = (
   82|                 "<html><head><style>"
   83|                 ":root { --up:#26a269; --down:#c01c28; --mark:#f5a623; "
   84|                 "--bg:#111; --fg:#eee; --card:#1a1a1a; }"
   85|                 ".candles { width:100%; height:auto; background:#000; border-radius:4px; }"
   86|                 "</style></head>"
   87|                 "<body style='margin:0;background:#111'>"
   88|                 f"{svg}</body></html>"
   89|             )
   90|             await page.set_content(html)
   91|             el = await page.query_selector("svg")
   92|             dst = out_dir / f"{item}.png"
   93|             await el.screenshot(path=str(dst))
   94|             written.append(dst)
   95|     return written
TRIVIAL (omitted, <= 4 lines): extract_svgs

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


============================== PACKET D-0014 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0014 (tier D) - root scripts.analysis.blind_label_sample:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _render_html -> _render_candles_svg
- Called from: scripts.analysis.blind_label_sample:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.blind_label_sample:_render_html  (scripts/analysis/blind_label_sample.py:289-379)
  289| def _render_html(items: list[dict], seed: int) -> str:
  290|     body = []
  291|     for it in items:
  292|         svg = _render_candles_svg(it["ohlcv"], it["item_id"])
  293|         q_blocks = []
  294|         for qkey, qtext, options in _QUESTIONS:
  295|             opts_html = "".join(
  296|                 f'<label><input type="radio" name="{qkey}__{it["item_id"]}" '
  297|                 f'value="{val}"> {label}</label>'
  298|                 for val, label in options
  299|             )
  300|             q_blocks.append(f'<div class="qblock"><p>{html.escape(qtext)}</p>{opts_html}</div>')
  301|         body.append(
  302|             f'<section class="item" data-item="{it["item_id"]}" '
  303|             f'data-pos="{it["display_position"]}">'
  304|             f'<h3>Chart {it["display_position"]} of {len(items)}</h3>'
  305|             f'{svg}{"".join(q_blocks)}</section>'
  306|         )
  307| 
  308|     return f"""<!doctype html><html><head><meta charset="utf-8">
  309| <title>Blind Label Session</title>
  310| <style>
  311| :root {{ --up:#26a269; --down:#c01c28; --mark:#f5a623; --bg:#111; --fg:#eee; --card:#1a1a1a; }}
  312| body {{ background:var(--bg); color:var(--fg); font-family:system-ui,sans-serif; max-width:800px;
  313|        margin:0 auto; padding:16px; }}
  314| .item {{ background:var(--card); border-radius:8px; padding:12px; margin-bottom:20px; }}
  315| .candles {{ width:100%; height:auto; background:#000; border-radius:4px; }}
  316| .qblock {{ margin-top:10px; }}
  317| .qblock label {{ display:inline-block; margin-right:16px; cursor:pointer; }}
  318| #progress {{ position:sticky; top:0; background:var(--bg); padding:8px 0; z-index:10;
  319|             border-bottom:1px solid #333; }}
  320| button {{ background:var(--mark); color:#111; border:none; padding:8px 16px; border-radius:4px;
  321|          font-weight:bold; cursor:pointer; }}
  322| </style></head><body>
  323| <div id="progress">Answered: <span id="count">0</span> / {len(items)}
  324| &nbsp; <button id="dl">Download CSV</button></div>
  325| {"".join(body)}
  326| <script>
  327| const SEED = {seed};
  328| const STORE_KEY = "blind_label_answers_v1";
  329| function loadState() {{ try {{ return JSON.parse(localStorage.getItem(STORE_KEY)) || {{}}; }}
  330|                         catch(e) {{ return {{}}; }} }}
  331| function saveState(s) {{ localStorage.setItem(STORE_KEY, JSON.stringify(s)); }}
  332| let state = loadState();
  333| 
  334| function restore() {{
  335|   document.querySelectorAll('input[type=radio]').forEach(inp => {{
  336|     const [q, itemId] = inp.name.split('__');
  337|     if (state[itemId] && state[itemId][q] === inp.value) inp.checked = true;
  338|   }});
  339|   updateCount();
  340| }}
  341| 
  342| function updateCount() {{
  343|   const total = document.querySelectorAll('.item').length;
  344|   let answered = 0;
  345|   document.querySelectorAll('.item').forEach(sec => {{
  346|     const id = sec.dataset.item;
  347|     const s = state[id];
  348|     if (s && s.q1_trend && s.q2_vol && s.q3_sweep && s.q4_bos) answered++;
  349|   }});
  350|   document.getElementById('count').textContent = answered;
  351| }}
  352| 
  353| document.addEventListener('change', (e) => {{
  354|   if (e.target.type !== 'radio') return;
  355|   const [q, itemId] = e.target.name.split('__');
  356|   state[itemId] = state[itemId] || {{}};
  357|   state[itemId][q] = e.target.value;
  358|   saveState(state);
  359|   updateCount();
  360| }});
  361| 
  362| document.getElementById('dl').addEventListener('click', () => {{
  363|   const rows = [['item_id','display_position','q1_trend','q2_vol','q3_sweep','q4_bos']];
  364|   document.querySelectorAll('.item').forEach(sec => {{
  365|     const id = sec.dataset.item, pos = sec.dataset.pos;
  366|     const s = state[id] || {{}};
  367|     rows.push([id, pos, s.q1_trend||'', s.q2_vol||'', s.q3_sweep||'', s.q4_bos||'']);
  368|   }});
  369|   const csv = rows.map(r => r.join(',')).join('\\n');
  370|   const blob = new Blob([csv], {{type:'text/csv'}});
  371|   const a = document.createElement('a');
  372|   a.href = URL.createObjectURL(blob);
  373|   a.download = 'blind_label_answers.csv';
  374|   a.click();
  375| }});
  376| 
  377| restore();
  378| </script>
  379| </body></html>"""

### scripts.analysis.blind_label_sample:_render_candles_svg  (scripts/analysis/blind_label_sample.py:221-270)
  221| def _render_candles_svg(ohlcv: list[dict], item_id: str) -> str:
  222|     n = len(ohlcv)
  223|     highs = [b["h"] for b in ohlcv]
  224|     lows = [b["l"] for b in ohlcv]
  225|     vols = [b["v"] for b in ohlcv]
  226|     p_min, p_max = min(lows), max(highs)
  227|     p_span = (p_max - p_min) or 1.0
  228|     v_max = max(vols) or 1.0
  229| 
  230|     slot_w = (_CHART_W - 2 * _MARGIN) / n
  231|     body_w = max(1.5, slot_w * 0.6)
  232| 
  233|     def y(price: float) -> float:
  234|         return _MARGIN + (p_max - price) / p_span * (_CHART_H - 2 * _MARGIN)
  235| 
  236|     parts = [
  237|         f'<svg class="candles" data-item="{html.escape(item_id)}" '
  238|         f'viewBox="0 0 {_CHART_W} {_CHART_H + _VOL_H}" xmlns="http://www.w3.org/2000/svg">'
  239|     ]
  240|     for i, b in enumerate(ohlcv):
  241|         cx = _MARGIN + slot_w * i + slot_w / 2
  242|         is_last = (i == n - 1)
  243|         up = b["c"] >= b["o"]
  244|         color = "var(--up)" if up else "var(--down)"
  245|         y_wick_top, y_wick_bot = y(b["h"]), y(b["l"])
  246|         y_body_top, y_body_bot = y(max(b["o"], b["c"])), y(min(b["o"], b["c"]))
  247|         body_h = max(1.0, y_body_bot - y_body_top)
  248|         stroke = ' stroke="var(--mark)" stroke-width="2"' if is_last else ""
  249|         parts.append(
  250|             f'<line x1="{cx:.2f}" y1="{y_wick_top:.2f}" x2="{cx:.2f}" y2="{y_wick_bot:.2f}" '
  251|             f'stroke="{color}" stroke-width="1"/>'
  252|         )
  253|         parts.append(
  254|             f'<rect x="{cx - body_w/2:.2f}" y="{y_body_top:.2f}" width="{body_w:.2f}" '
  255|             f'height="{body_h:.2f}" fill="{color}"{stroke}/>'
  256|         )
  257|         vh = (b["v"] / v_max) * (_VOL_H - 4)
  258|         vy = _CHART_H + _VOL_H - vh
  259|         parts.append(
  260|             f'<rect x="{cx - body_w/2:.2f}" y="{vy:.2f}" width="{body_w:.2f}" '
  261|             f'height="{vh:.2f}" fill="{color}" opacity="0.5"/>'
  262|         )
  263|     if n:
  264|         cx_last = _MARGIN + slot_w * (n - 1) + slot_w / 2
  265|         parts.append(
  266|             f'<line x1="{cx_last:.2f}" y1="0" x2="{cx_last:.2f}" y2="{_CHART_H}" '
  267|             f'stroke="var(--mark)" stroke-width="1" stroke-dasharray="3,3" opacity="0.6"/>'
  268|         )
  269|     parts.append("</svg>")
  270|     return "".join(parts)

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


============================== PACKET D-0024 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0024 (tier D) - root scripts.analysis.build_resolver_overlay:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_parser
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.build_resolver_overlay:main  (scripts/analysis/build_resolver_overlay.py:52-68)
   52| def main(argv: list[str] | None = None) -> int:
   53|     args = build_parser().parse_args(argv)
   54|     logging.basicConfig(
   55|         level=logging.INFO if args.verbose else logging.WARNING,
   56|         format="%(levelname)s %(name)s: %(message)s",
   57|     )
   58| 
   59|     inst = args.instrument.upper()
   60|     csv_path = args.csv or f"data/mt5/{inst}_M15.csv"
   61| 
   62|     print(f"[1/2] resolving CRT states over {csv_path} (FeaturePipeline + CRTStateResolver, "
   63|           f"multi-minute pass)")
   64|     out_dir = ro.build_and_cache(inst, csv_path, variant=args.variant)
   65| 
   66|     print(f"[2/2] cached -> {out_dir}")
   67|     print(f"    states.csv  meta.json")
   68|     return 0

### scripts.analysis.build_resolver_overlay:build_parser  (scripts/analysis/build_resolver_overlay.py:39-49)
   39| def build_parser() -> argparse.ArgumentParser:
   40|     p = argparse.ArgumentParser(
   41|         description="Precompute the CRTStateResolver per-bar track for the dashboard's "
   42|                     "Trade Chart tab.")
   43|     p.add_argument("--instrument", default="XAUUSD")
   44|     p.add_argument("--csv", default=None,
   45|                    help="base M15 corpus (default data/mt5/<INSTRUMENT>_M15.csv)")
   46|     p.add_argument("--variant", default=ro.DEFAULT_VARIANT,
   47|                    help="resolver link-set variant id (default: all links off)")
   48|     p.add_argument("-v", "--verbose", action="store_true")
   49|     return p
STUBS (callees outside this flow - signature + first docstring line only)
- charts.resolver_overlay:build_and_cache  src/charts/resolver_overlay.py:133  `def build_and_cache(`  - Run FeaturePipeline + CRTStateResolver over `csv_path` and cache the per-bar track.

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

