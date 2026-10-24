EPIC-86 TIER D batch 79 (wave D2): 10 flows, ~1387 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0512 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0512 (tier D) - root scripts.research.phase_e_structural_asymmetry:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _measure_events -> _measure_idx_dir -> _calibration -> _print
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.phase_e_structural_asymmetry:main  (scripts/research/phase_e_structural_asymmetry.py:89-247)
   89| def main(argv: list[str] | None = None) -> int:
   90|     parser = argparse.ArgumentParser(prog="phase_e_structural_asymmetry")
   91|     parser.add_argument("--config", default=DEFAULT_CONFIG)
   92|     parser.add_argument("--out", default="results/research/phase_e")
   93|     args = parser.parse_args(argv)
   94| 
   95|     cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
   96|     inst = cfg["instrument"]
   97|     csv = str(Path(cfg["data_dir"]) / f"{inst}_M15.csv")
   98|     m = cfg["measure"]
   99|     horizons = list(m["horizons"]); levels = list(m["levels"])
  100|     H = int(m["primary_horizon"]); L = float(m["primary_level"]); hmax = max(horizons)
  101|     alpha = float(cfg["significance"]["alpha"]); nperm = int(cfg["significance"]["n_permutations"])
  102|     oos_split = float(cfg["oos"]["split"]); power_ci_max = float(cfg["power"]["ci_max"])
  103|     atr_period = int(cfg["atr_period"])
  104| 
  105|     out_root = Path(args.out)
  106|     events, funnel, candles = harvest(inst, csv, out_root, atr_period=atr_period)
  107|     n = len(candles)
  108| 
  109|     def atr_of(i):
  110|         from research.indicators import atr as _a
  111|         return _a(candles[max(0, i - atr_period):i + 1], atr_period)
  112| 
  113|     # ── populations ──
  114|     test = [e for e in events if e.stage == "RETEST"]
  115|     sweep_only = [e for e in events if e.stage == "SWEEP" and not e.completed]
  116|     safe_print(f"  {inst}: retests(completed)={len(test)} sweep_only={len(sweep_only)} "
  117|                f"funnel={funnel}")
  118| 
  119|     # per-bar features for matched controls
  120|     valid = list(range(atr_period + 1, n - hmax - 1))
  121|     atrs = np.array([atr_of(i) for i in valid], dtype=float)
  122|     lo, hi = vol_terciles(atrs)
  123|     sess = {i: hour_to_session(hour_of(candles[i].timestamp), _SESSION_WINDOWS) for i in valid}
  124|     vol = {i: vol_label(atr_of(i), lo, hi) for i in valid}
  125|     rng = np.random.default_rng(int(cfg["controls"]["seed"]))
  126| 
  127|     def _rand_in(pool):
  128|         return int(pool[rng.integers(0, len(pool))]) if pool else None
  129| 
  130|     by_sess = {}
  131|     by_vol = {}
  132|     for i in valid:
  133|         by_sess.setdefault(sess[i], []).append(i)
  134|         by_vol.setdefault(vol[i], []).append(i)
  135| 
  136|     test_idx_dir = [(e.entry_index, e.direction) for e in test
  137|                     if e.atr > 0 and e.entry_index in set(valid)]
  138|     # Control A: random bar, same direction (paired). B: same session. C: same vol-tercile.
  139|     ctrl_A, ctrl_B, ctrl_C = [], [], []
  140|     for i, d in test_idx_dir:
  141|         ctrl_A.append((_rand_in(valid), d))
  142|         ctrl_B.append((_rand_in(by_sess.get(sess.get(i, "OFF"), valid)), d))
  143|         ctrl_C.append((_rand_in(by_vol.get(vol.get(i, "N"), valid)), d))
  144|     ctrl_A = [(i, d) for i, d in ctrl_A if i is not None]
  145|     ctrl_B = [(i, d) for i, d in ctrl_B if i is not None]
  146|     ctrl_C = [(i, d) for i, d in ctrl_C if i is not None]
  147| 
  148|     # ── measure ──
  149|     M_test = _measure_events(test, candles, horizons, levels, hmax)
  150|     M_D = _measure_events(sweep_only, candles, horizons, levels, hmax)
  151|     M_A = _measure_idx_dir(ctrl_A, candles, horizons, levels, hmax, atr_of)
  152|     M_B = _measure_idx_dir(ctrl_B, candles, horizons, levels, hmax, atr_of)
  153|     M_C = _measure_idx_dir(ctrl_C, candles, horizons, levels, hmax, atr_of)
  154|     controls = {"random_A": M_A, "session_B": M_B, "vol_C": M_C, "sweep_only_D": M_D}
  155| 
  156|     agg_test = aggregate(M_test, horizons=horizons, levels=levels)
  157|     agg_ctrl = {k: aggregate(v, horizons=horizons, levels=levels) for k, v in controls.items()}
  158| 
  159|     # ── E1.4 permutation: test vs each control (primary H + L) ──
  160|     tvc = {}
  161|     for k, mc in controls.items():
  162|         ex_obs, ex_p = permutation_vs_control(M_test, mc, stat="excursion", key=H,
  163|                                               n_permutations=nperm, seed=seed_for("exc", k))
  164|         fh_obs, fh_p = permutation_vs_control(M_test, mc, stat="first_hit", key=L,
  165|                                               n_permutations=nperm, seed=seed_for("fh", k))
  166|         tvc[k] = {"excursion": [ex_obs, round(ex_p, 6)], "first_hit": [fh_obs, round(fh_p, 6)]}
  167| 
  168|     # ── E1.5 calibration ──
  169|     cal = _calibration(float(cfg["calibration"]["planted_p_plus"]), int(cfg["calibration"]["n"]),
  170|                        horizons, levels)
  171|     cal_ok = abs(cal["recovered_p_plus"] - cal["planted_p_plus"]) <= float(cfg["calibration"]["tolerance"])
  172|     cal["passed"] = cal_ok
  173| 
  174|     # ── E1.6 OOS (chronological split of the test population, by event order) ──
  175|     ev_sorted = sorted(test, key=lambda e: e.entry_index)
  176|     cut = int(round(len(ev_sorted) * (1.0 - oos_split)))
  177|     M_oos = _measure_events(ev_sorted[cut:], candles, horizons, levels, hmax)
  178|     agg_oos = aggregate(M_oos, horizons=horizons, levels=levels)
  179|     oos_exc = agg_oos["excursion"][str(H)]["asymmetry"]
  180|     oos_fh = agg_oos["first_hit"][str(L)]["delta"]
  181|     oos_ci = agg_oos["first_hit"][str(L)]["ci_halfwidth"]
  182|     power = "ADEQUATE" if (oos_ci is not None and oos_ci <= power_ci_max) else "INADEQUATE"
  183| 
  184|     # ── verdict (conjunctive, four-way) ──
  185|     exc_full = agg_test["excursion"][str(H)]["asymmetry"]
  186|     fh_full = agg_test["first_hit"][str(L)]["delta"]
  187|     exc_pos = exc_full > 0
  188|     fh_pos = fh_full > 0
  189| 
  190|     def _beats(k):
  191|         ex = tvc[k]["excursion"]; fh = tvc[k]["first_hit"]
  192|         return ex[0] > 0 and ex[1] <= alpha and fh[0] > 0 and fh[1] <= alpha
  193|     beats_D = _beats("sweep_only_D")
  194|     beats_all = all(_beats(k) for k in controls)
  195|     oos_stable = (oos_exc > 0 and oos_fh > 0)
  196| 
  197|     if exc_pos and fh_pos and beats_all and oos_stable and power == "ADEQUATE" and cal_ok:
  198|         verdict = "ASYMMETRY_SURVIVES"
  199|     elif (exc_pos or fh_pos) and not beats_D:
  200|         verdict = "LOSES_TO_SWEEP_ONLY"
  201|     elif power == "INADEQUATE":
  202|         verdict = "INSUFFICIENT_POWER"
  203|     else:
  204|         verdict = "NULL_ADEQUATE_POWER"
  205| 
  206|     # ── funnel transition probabilities + power ──
  207|     f = funnel
  208|     def _p(a, b):
  209|         return round(f.get(a, 0) / f.get(b), 6) if f.get(b) else None
  210|     funnel_block = {
  211|         "counts": f,
  212|         "P_disp_given_sweep": _p("displacement", "sweep"),
  213|         "P_retest_given_disp": _p("retest", "displacement"),
  214|         "P_exec_given_retest": _p("execution", "retest"),
  215|         "n_test_retests": len(M_test), "n_sweep_only": len(M_D),
  216|         "primary_first_hit_ci_halfwidth_full":
  217|             agg_test["first_hit"][str(L)]["ci_halfwidth"],
  218|     }
  219| 
  220|     report = {
  221|         "phase": "E1", "instrument": inst,
  222|         "frozen": {"horizons": horizons, "levels": levels, "primary_horizon": H, "primary_level": L,
  223|                    "n_permutations": nperm, "alpha": alpha, "oos_split": oos_split,
  224|                    "power_ci_max": power_ci_max, "truth": "exit-agnostic MFE/MAE + first-hit; NO profitability"},
  225|         "funnel": funnel_block,
  226|         "test_retest": agg_test,
  227|         "controls": agg_ctrl,
  228|         "permutation_test_vs_control": tvc,
  229|         "calibration": cal,
  230|         "oos": {"excursion_asym": oos_exc, "first_hit_delta": oos_fh, "ci_halfwidth": oos_ci,
  231|                 "n": agg_oos["n"]},
  232|         "verdict": verdict, "power": power,
  233|         "summary": {"verdict": verdict, "power": power,
  234|                     "excursion_asym_full": exc_full, "first_hit_delta_full": fh_full,
  235|                     "beats_sweep_only_D": beats_D, "beats_all_controls": beats_all,
  236|                     "oos_sign_stable": oos_stable, "calibration_passed": cal_ok},
  237|     }
  238|     out_root.mkdir(parents=True, exist_ok=True)
  239|     (out_root / "phase_e_structural_asymmetry.json").write_text(
  240|         json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
  241|     (out_root / "phase_e_manifest.json").write_text(
  242|         json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
  243|                     "git_commit": _git_commit(), "config": args.config}, sort_keys=True, indent=2),
  244|         encoding="utf-8")
  245|     _print(report)
  246|     safe_print(f"\n-> {out_root / 'phase_e_structural_asymmetry.json'}")
  247|     return 0

### scripts.research.phase_e_structural_asymmetry:_measure_events  (scripts/research/phase_e_structural_asymmetry.py:47-58)
   47| def _measure_events(events, candles, horizons, levels, hmax) -> list[PathMeasure]:
   48|     out = []
   49|     n = len(candles)
   50|     for e in events:
   51|         i = e.entry_index
   52|         if e.atr <= 0 or i + 1 >= n:
   53|             continue
   54|         fut = candles[i + 1:i + 1 + hmax]
   55|         if not fut:
   56|             continue
   57|         out.append(measure_path(e.entry, e.direction, e.atr, fut, horizons=horizons, levels=levels))
   58|     return out

### scripts.research.phase_e_structural_asymmetry:_measure_idx_dir  (scripts/research/phase_e_structural_asymmetry.py:61-72)
   61| def _measure_idx_dir(pairs, candles, horizons, levels, hmax, atr_of) -> list[PathMeasure]:
   62|     out = []
   63|     n = len(candles)
   64|     for i, direction in pairs:
   65|         a = atr_of(i)
   66|         if a <= 0 or i + 1 >= n:
   67|             continue
   68|         fut = candles[i + 1:i + 1 + hmax]
   69|         if not fut:
   70|             continue
   71|         out.append(measure_path(float(candles[i].close), direction, a, fut, horizons=horizons, levels=levels))
   72|     return out

### scripts.research.phase_e_structural_asymmetry:_calibration  (scripts/research/phase_e_structural_asymmetry.py:75-86)
   75| def _calibration(planted_p_plus, n, horizons, levels) -> dict:
   76|     """E1.5 — inject a synthetic population with known first-hit drift; verify the pipeline recovers it."""
   77|     n_plus = int(round(planted_p_plus * n))
   78|     pop = []
   79|     for k in range(n):
   80|         sign = +1 if k < n_plus else -1
   81|         pop.append(PathMeasure(mfe_r={h: (1.0 if sign > 0 else 0.0) for h in horizons},
   82|                                mae_r={h: (0.0 if sign > 0 else -1.0) for h in horizons},
   83|                                first_hit={L: sign for L in levels}))
   84|     agg = aggregate(pop, horizons=horizons, levels=levels)
   85|     recovered = agg["first_hit"][str(levels[len(levels) // 2])]["p_plus"]
   86|     return {"planted_p_plus": planted_p_plus, "recovered_p_plus": recovered}

### scripts.research.phase_e_structural_asymmetry:_print  (scripts/research/phase_e_structural_asymmetry.py:253-273)
  253| def _print(r: dict) -> None:
  254|     fb = r["funnel"]; H = r["frozen"]["primary_horizon"]; L = r["frozen"]["primary_level"]
  255|     safe_print("\nPHASE E1 — structural continuation asymmetry (PURE; no profitability)\n")
  256|     safe_print(f"  FUNNEL {fb['counts']}  P(disp|sweep)={fb['P_disp_given_sweep']} "
  257|                f"P(retest|disp)={fb['P_retest_given_disp']} P(exec|retest)={fb['P_exec_given_retest']}")
  258|     safe_print(f"  N test_retests={fb['n_test_retests']}  sweep_only={fb['n_sweep_only']}")
  259|     t = r["test_retest"]
  260|     safe_print(f"  TEST  excursion_asym(h={H})={t['excursion'][str(H)]['asymmetry']:+.4f}  "
  261|                f"first_hit_delta(L={L})={t['first_hit'][str(L)]['delta']:+.4f} "
  262|                f"(p+={t['first_hit'][str(L)]['p_plus']:.3f} p-={t['first_hit'][str(L)]['p_minus']:.3f} "
  263|                f"CI±{t['first_hit'][str(L)]['ci_halfwidth']})")
  264|     for k, tvc in r["permutation_test_vs_control"].items():
  265|         safe_print(f"    vs {k:14s}: exc Δ={tvc['excursion'][0]:+.4f} p={tvc['excursion'][1]:.4f} | "
  266|                    f"firsthit Δ={tvc['first_hit'][0]:+.4f} p={tvc['first_hit'][1]:.4f}")
  267|     o = r["oos"]
  268|     safe_print(f"  OOS   excursion_asym={o['excursion_asym']:+.4f} first_hit_delta={o['first_hit_delta']:+.4f} "
  269|                f"CI±{o['ci_halfwidth']} (n={o['n']})")
  270|     c = r["calibration"]
  271|     safe_print(f"  CALIBRATION planted={c['planted_p_plus']} recovered={c['recovered_p_plus']} "
  272|                f"passed={c['passed']}")
  273|     safe_print(f"\n  VERDICT: {r['verdict']} · POWER: {r['power']}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.adapters.structural_event_source:harvest  src/research/adapters/structural_event_source.py:44  `def harvest(instrument: str, csv: str, out_root: Path, *, atr_period: int = 14):`  - Return (events, funnel, candles). Runs one backtest, parses events.jsonl into StructuralEvents.
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.conditional_entropy_grid:vol_terciles  src/research/conditional_entropy_grid.py:59  `def vol_terciles(atr_vals: np.ndarray) -> tuple[float, float]:`  - Data-driven 33.3/66.7 ATR percentiles (same cuts as process_characterization).
- research.conditional_entropy_grid:hour_to_session  src/research/conditional_entropy_grid.py:50  `def hour_to_session(hour: int, windows: dict) -> str:`  - Map an hour to a session label via half-open [start, end) integer-hour windows.
- research.conditional_entropy_grid:hour_of  src/research/conditional_entropy_grid.py:37  `def hour_of(ts) -> int:`  - UTC hour from a Candle timestamp (datetime or ISO string).
- research.conditional_entropy_grid:vol_label  src/research/conditional_entropy_grid.py:68  `def vol_label(av: float, lo: float, hi: float) -> str:`
- research.structural_asymmetry:aggregate  src/research/structural_asymmetry.py:87  `def aggregate(measures: Sequence[PathMeasure], *, horizons=HORIZONS_DEFAULT, levels=LEVELS_DEFAULT) -> dict:`  - Per-horizon excursion asymmetry + per-level first-hit asymmetry for a population.
- research.structural_asymmetry:permutation_vs_control  src/research/structural_asymmetry.py:137  `def permutation_vs_control(test: Sequence[PathMeasure], control: Sequence[PathMeasure],`  - One-sided permutation: is the test population's asymmetry > the control's? `stat` ∈
- research.structural_asymmetry:seed_for  src/research/structural_asymmetry.py:28  `def seed_for(*parts) -> int:`
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- research.structural_asymmetry:measure_path  src/research/structural_asymmetry.py:43  `def measure_path(entry: float, direction, atr: float, future: Sequence,`  - Exit-agnostic forward geometry from t0 (= entry close), continuation direction. Never closes a

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_p, research.structural_asymmetry.PathMeasure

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


============================== PACKET D-0513 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0513 (tier D) - root scripts.research.phase_s_selection_effect:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _harvest -> _class_block -> _split -> _print
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.phase_s_selection_effect:main  (scripts/research/phase_s_selection_effect.py:125-192)
  125| def main(argv: list[str] | None = None) -> int:
  126|     parser = argparse.ArgumentParser(prog="phase_s_selection_effect")
  127|     parser.add_argument("--config", default=DEFAULT_CONFIG)
  128|     parser.add_argument("--out", default="results/research/phase_s")
  129|     args = parser.parse_args(argv)
  130| 
  131|     cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
  132|     uni, rep, sigc, oos = cfg["universe"], cfg["replay"], cfg["significance"], cfg["oos"]
  133|     reason_classes = cfg["reason_classes"]
  134|     out_root = Path(args.out)
  135|     data_dir = Path(uni["data_dir"])
  136| 
  137|     per_inst_rows: dict[str, list] = {}
  138|     trust: dict[str, dict] = {}
  139|     for inst in uni["instruments"]:
  140|         csv = str(data_dir / f"{inst}_M15.csv")
  141|         if not Path(csv).exists():
  142|             safe_print(f"  skip {inst}: no CSV"); continue
  143|         rows, approved = _harvest(inst, csv, out_root, rep, reason_classes)
  144|         per_inst_rows[inst] = rows
  145|         n_sel = sum(1 for r in rows if r[1])
  146|         trust[inst] = {"approved_trades": approved, "selected": n_sel,
  147|                        "rejected": len(rows) - n_sel, "selected_eq_approved": n_sel == approved}
  148|         safe_print(f"  {inst}: retests={len(rows)} selected={n_sel} (approved={approved}) "
  149|                    f"rejected={len(rows) - n_sel}")
  150| 
  151|     n_perm = int(sigc["n_permutations"])
  152|     blocks = {cls: _class_block(per_inst_rows, cls, n_perm, float(oos["split"])) for cls in CLASSES}
  153| 
  154|     # Verdict: genuine selection skill must live in SCORE/ZONE (not SESSION), be significant,
  155|     # sign-consistent (>= majority), and OOS-positive.
  156|     def _survives(cls):
  157|         b = blocks[cls]
  158|         if b["pooled_dE"] is None or b["n_instruments_used"] == 0:
  159|             return False
  160|         pos, tot = (int(x) for x in b["sign_consistency"].split("/"))
  161|         return (b["pooled_dE"] > 0 and b["p_value"] <= float(sigc["alpha"])
  162|                 and tot > 0 and pos / tot >= 0.5
  163|                 and (b["pooled_dE_oos"] or 0) > 0)
  164|     skill_classes = [c for c in ("SCORE", "ZONE") if _survives(c)]
  165|     session_only = (not skill_classes) and _survives("SESSION")
  166|     verdict = ("SELECTION_SKILL_SURVIVES" if skill_classes else
  167|                "SELECTION_IS_SESSION_ONLY" if session_only else
  168|                "SELECTION_NULL")
  169| 
  170|     report = {
  171|         "phase": "S1",
  172|         "truth_standard": {"exit_model": rep["exit_model"], "round_trip_bps": rep["round_trip_bps"],
  173|                            "sl_atr_mult": rep["sl_atr_mult"], "tp_atr_mult": rep["tp_atr_mult"],
  174|                            "max_forward": rep["max_forward"], "n_permutations": n_perm,
  175|                            "alpha": sigc["alpha"], "oos_split": oos["split"]},
  176|         "instruments": sorted(per_inst_rows),
  177|         "trust_gate": trust,
  178|         "classes": blocks,
  179|         "verdict": verdict,
  180|         "skill_classes": skill_classes,
  181|         "doctrine": "a survivor is a PRE-REGISTERED OOS CANDIDATE, never an edge",
  182|     }
  183|     out_root.mkdir(parents=True, exist_ok=True)
  184|     (out_root / "phase_s_selection_effect.json").write_text(
  185|         json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
  186|     (out_root / "phase_s_manifest.json").write_text(
  187|         json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
  188|                     "git_commit": _git_commit(), "config": args.config}, sort_keys=True, indent=2),
  189|         encoding="utf-8")
  190|     _print(report)
  191|     safe_print(f"\n-> {out_root / 'phase_s_selection_effect.json'}")
  192|     return 0

### scripts.research.phase_s_selection_effect:_harvest  (scripts/research/phase_s_selection_effect.py:59-87)
   59| def _harvest(instrument: str, csv: str, out_root: Path, replay_cfg: dict, reason_classes: dict):
   60|     """Run the spine backtest, forward-walk retests under governing truth, return per-record rows."""
   61|     tel, _trd, metrics = _run_backtest(instrument, csv, out_root / "_run" / instrument)
   62|     replay = _load_replay(tel)
   63|     candles = list(CandleLoader(csv, instrument).stream())
   64|     for i, c in enumerate(candles):
   65|         c.index = i
   66|     idx = {_norm_ts(str(c.timestamp)): i for i, c in enumerate(candles)}
   67|     cost = CostModel(float(replay_cfg["round_trip_bps"]))
   68|     mf = int(replay_cfg["max_forward"])
   69|     sl_m, tp_m = float(replay_cfg["sl_atr_mult"]), float(replay_cfg["tp_atr_mult"])
   70|     rows = []  # (candle_index, accepted, reason_class, net_rr)
   71|     for r in replay:
   72|         i = idx.get(_norm_ts(r["timestamp"]))
   73|         if i is None:
   74|             continue
   75|         atr = float(r["atr"])
   76|         future = candles[i + 1: i + 1 + mf]
   77|         if atr <= 0.0 or not future:
   78|             continue
   79|         sig = Signal(instrument=instrument, timestamp=candles[i].timestamp, entry_index=i,
   80|                      direction=("long" if int(r["direction"]) == 1 else "short"),
   81|                      entry=float(r["entry"]), sl_atr_mult=sl_m, tp_atr_mult=tp_m, atr=atr)
   82|         o = forward_walk(sig, future, max_forward=mf, exit_model=replay_cfg["exit_model"])
   83|         net = cost.net_rr(o.rr_achieved, float(r["entry"]), sl_m * atr)
   84|         cls = fold_reason(r["reject_reason"], reason_classes) if not r["accepted"] else "ACCEPTED"
   85|         rows.append((i, bool(r["accepted"]), cls, net))
   86|     rows.sort(key=lambda x: x[0])  # chronological for OOS
   87|     return rows, metrics.approved_trades

### scripts.research.phase_s_selection_effect:_class_block  (scripts/research/phase_s_selection_effect.py:100-122)
  100| def _class_block(per_inst_rows: dict, cls: str, n_perm: int, oos_split: float) -> dict:
  101|     groups, per_inst, oos_groups = [], {}, []
  102|     for inst in sorted(per_inst_rows):
  103|         rows = per_inst_rows[inst]
  104|         sel, rej = _split(rows, cls)
  105|         groups.append((sel, rej))
  106|         per_inst[inst] = {"n_sel": len(sel), "n_rej": len(rej),
  107|                           "dE": round(delta_e(sel, rej), 4) if (sel and rej) else None}
  108|         cut = int(round(len(rows) * (1.0 - oos_split)))
  109|         oos_groups.append(_split(rows[cut:], cls))
  110|     pooled, _ = pooled_delta(groups)
  111|     obs, p, n_used = stratified_permutation_p(groups, n_perm, seed_for("phase_s", cls))
  112|     pooled_oos, _ = pooled_delta(oos_groups)
  113|     pos, tot = sign_consistency([per_inst[i]["dE"] for i in per_inst
  114|                                  if per_inst[i]["dE"] is not None])
  115|     return {
  116|         "pooled_dE": round(pooled, 4) if pooled == pooled else None,
  117|         "p_value": round(p, 6),
  118|         "pooled_dE_oos": round(pooled_oos, 4) if pooled_oos == pooled_oos else None,
  119|         "n_instruments_used": n_used,
  120|         "sign_consistency": f"{pos}/{tot}",
  121|         "per_instrument": per_inst,
  122|     }

### scripts.research.phase_s_selection_effect:_split  (scripts/research/phase_s_selection_effect.py:90-97)
   90| def _split(rows, cls):
   91|     """selected net-RRs and rejected(class) net-RRs for one instrument."""
   92|     sel = [r[3] for r in rows if r[1]]
   93|     if cls == "ALL":
   94|         rej = [r[3] for r in rows if not r[1]]
   95|     else:
   96|         rej = [r[3] for r in rows if not r[1] and r[2] == cls]
   97|     return sel, rej

### scripts.research.phase_s_selection_effect:_print  (scripts/research/phase_s_selection_effect.py:198-212)
  198| def _print(report: dict) -> None:
  199|     safe_print("\nPHASE S1 — RETEST selection effect (selected − rejected) under intrabar_fixed+12bps\n")
  200|     safe_print("  ΔE>0 = selected retests beat rejected. SCORE/ZONE = genuine skill; "
  201|                "SESSION = F-017-null lever.\n")
  202|     hdr = f"| {'class':8s} | {'pooled ΔE':>10s} | {'perm_p':>7s} | {'ΔE OOS':>8s} | {'sign':>6s} | {'n_inst':>6s} |"
  203|     sep = "|" + "-" * 10 + "|" + "-" * 12 + "|" + "-" * 9 + "|" + "-" * 10 + "|" + "-" * 8 + "|" + "-" * 8 + "|"
  204|     safe_print(hdr); safe_print(sep)
  205|     for cls in CLASSES:
  206|         b = report["classes"][cls]
  207|         dE = "n/a" if b["pooled_dE"] is None else f"{b['pooled_dE']:+.4f}"
  208|         oos = "n/a" if b["pooled_dE_oos"] is None else f"{b['pooled_dE_oos']:+.4f}"
  209|         safe_print(f"| {cls:8s} | {dE:>10s} | {b['p_value']:7.4f} | {oos:>8s} | "
  210|                    f"{b['sign_consistency']:>6s} | {b['n_instruments_used']:6d} |")
  211|     safe_print(sep)
  212|     safe_print(f"\nVERDICT: {report['verdict']}  skill_classes={report['skill_classes'] or 'none'}")
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- scripts.research.execution_planner_replay:_run_backtest  scripts/research/execution_planner_replay.py:99  `def _run_backtest(`  - Run one deterministic backtest on the ACTIVE prod config; return (telemetry, trades_csv, metrics).
- scripts.research.execution_planner_replay:_load_replay  scripts/research/execution_planner_replay.py:137  `def _load_replay(telemetry_path: Path) -> list[dict]:`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- scripts.research.execution_planner_replay:_norm_ts  scripts/research/execution_planner_replay.py:95  `def _norm_ts(s: str) -> str:`
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.selection_effect:fold_reason  src/research/selection_effect.py:22  `def fold_reason(reason, reason_classes: dict) -> str:`  - Fold a RETEST_REPLAY.reject_reason into a selection-skill class. accepted → 'ACCEPTED'.
- research.selection_effect:delta_e  src/research/selection_effect.py:37  `def delta_e(selected: Sequence[float], rejected: Sequence[float]) -> float:`  - E[selected] − E[rejected]; NaN if either side is empty.
- research.selection_effect:pooled_delta  src/research/selection_effect.py:48  `def pooled_delta(groups: Sequence[tuple]) -> tuple[float, float]:`  - Pool ΔE_i across instruments, weight w_i = min(n_sel, n_rej). Instruments with either
- research.selection_effect:stratified_permutation_p  src/research/selection_effect.py:63  `def stratified_permutation_p(groups: Sequence[tuple], n_permutations: int, seed: int) -> tuple[float, float, int]:`  - One-sided stratified-permutation test of the pooled ΔE (H1: selected > rejected).
- research.selection_effect:seed_for  src/research/selection_effect.py:44  `def seed_for(*parts) -> int:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.net_rr[3], ?.stream[2], research.contracts.Signal, research.costs.CostModel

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


============================== PACKET D-0514 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0514 (tier D) - root scripts.research.program12_parity_one_month:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _echo
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.program12_parity_one_month:main  (scripts/research/program12_parity_one_month.py:50-119)
   50| def main(argv: list[str] | None = None) -> int:
   51|     ap = argparse.ArgumentParser(description="Program 12 one-month projector parity")
   52|     ap.add_argument("--parent", default=DECLARED_PARENT_PATH, help="M15 parent CSV (explicit path)")
   53|     ap.add_argument("--native-h4", default=None, help="Native H4 CSV for the same dates")
   54|     ap.add_argument("--native-h1", default=None, help="Native H1 CSV for the same dates")
   55|     ap.add_argument(
   56|         "--out",
   57|         default=str(_ROOT / "results" / "research" / "program12" / "parity_one_month.json"),
   58|         help="JSON report path",
   59|     )
   60|     args = ap.parse_args(argv)
   61| 
   62|     parent_path = Path(args.parent)
   63|     safe_print(f"parent path={parent_path.resolve()}")
   64|     parent = load_ohlcv_csv(parent_path)
   65|     parent_report = _echo("parent", parent)
   66|     if not parent_report["matches_declared_window"]:
   67|         safe_print(
   68|             "WARN: parent does not match the declared one-month window "
   69|             f"(n={parent_report['declared_n']} "
   70|             f"{parent_report['declared_first']} -> {parent_report['declared_last']})"
   71|         )
   72| 
   73|     body = {
   74|         "kind": "program12_one_month_parity",
   75|         "parent_path": str(parent_path),
   76|         "parent": parent_report,
   77|         "projected": {},
   78|         "compare": {},
   79|     }
   80|     for rule in ("H1", "H4"):
   81|         proj = project(parent, rule)
   82|         body["projected"][rule] = {
   83|             "n": len(proj),
   84|             "first": proj[0].timestamp.isoformat(sep=" ") if proj else None,
   85|             "last": proj[-1].timestamp.isoformat(sep=" ") if proj else None,
   86|         }
   87|         safe_print(
   88|             f"projected {rule}: n={len(proj)} first={body['projected'][rule]['first']} "
   89|             f"last={body['projected'][rule]['last']}"
   90|         )
   91| 
   92|     native_map = {"H1": args.native_h1, "H4": args.native_h4}
   93|     missing_native = [r for r, p in native_map.items() if not p]
   94|     for rule, npath in native_map.items():
   95|         if not npath:
   96|             continue
   97|         np = Path(npath)
   98|         safe_print(f"native {rule} path={np.resolve()}")
   99|         native = load_ohlcv_csv(np)
  100|         _echo(f"native {rule}", native)
  101|         proj = project(parent, rule)
  102|         body["compare"][rule] = compare_projected_vs_native(proj, native, rule=rule)
  103|         safe_print(f"compare {rule}: status={body['compare'][rule]['status']}")
  104| 
  105|     out = Path(args.out)
  106|     out.parent.mkdir(parents=True, exist_ok=True)
  107|     out.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
  108|     safe_print(f"wrote {out}")
  109| 
  110|     if missing_native:
  111|         safe_print(
  112|             "NEED_NATIVE: no native file for " + ",".join(missing_native)
  113|             + " — projector ran; compare skipped for those rules."
  114|         )
  115|         return 2
  116|     statuses = [body["compare"][r]["status"] for r in ("H1", "H4") if r in body["compare"]]
  117|     if any(s == "FAIL" for s in statuses):
  118|         return 1
  119|     return 0

### scripts.research.program12_parity_one_month:_echo  (scripts/research/program12_parity_one_month.py:38-47)
   38| def _echo(label: str, candles) -> dict:
   39|     report = parent_window_report(candles) if candles else {
   40|         "n": 0, "first": None, "last": None,
   41|         "declared_n": None, "declared_first": None, "declared_last": None,
   42|         "matches_declared_window": False,
   43|     }
   44|     safe_print(
   45|         f"{label}: path-echo n={report['n']} first={report['first']} last={report['last']}"
   46|     )
   47|     return report
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.timeframe_ladder.parity:load_ohlcv_csv  src/research/timeframe_ladder/parity.py:32  `def load_ohlcv_csv(path: str | Path) -> list[Candle]:`  - Read canonical OHLCV CSV into Candle objects. No corpus admission.
- research.timeframe_ladder.parity:project  src/research/timeframe_ladder/parity.py:94  `def project(parent: list[Candle], rule: str) -> list[Candle]:`  - Calendar resample of the parent series. Drops the trailing partial bucket.
- research.timeframe_ladder.parity:compare_projected_vs_native  src/research/timeframe_ladder/parity.py:121  `def compare_projected_vs_native(`  - F-080-style overlap compare. Exact OHLC; daily-open mismatches classified.
- research.timeframe_ladder.parity:parent_window_report  src/research/timeframe_ladder/parity.py:74  `def parent_window_report(candles: Iterable[Candle]) -> dict:`  - Echo n / first / last against the declared one-month window.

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


============================== PACKET D-0521 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0521 (tier D) - root scripts.research.qualify_interpreter:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _build_interpreter -> _chain_observability_preview -> _winning_control -> _span_months -> _delta_metrics
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-028: P&F (PNF-v1) double-top/bottom carries NO standalone edge on crypto majors — first interpreter, REJECTED

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_interpreter:main  (scripts/research/qualify_interpreter.py:102-184)
  102| def main(argv: list[str] | None = None) -> int:
  103|     ap = argparse.ArgumentParser(description="Prove the interpreter chain end-to-end.")
  104|     ap.add_argument("--interpreter", default="ma_cross", choices=["ma_cross", "pnf"])
  105|     ap.add_argument("--instrument", default="BNBUSDT")
  106|     ap.add_argument("--data-dir", default="data")
  107|     ap.add_argument("--fast", type=int, default=10)     # ma_cross only
  108|     ap.add_argument("--slow", type=int, default=30)     # ma_cross only
  109|     ap.add_argument("--observe-preview", type=int, default=5,
  110|                     help="print provenance for the first N interpreter observations")
  111|     args = ap.parse_args(argv)
  112| 
  113|     inst = args.instrument
  114|     csv_path = str(Path(args.data_dir) / f"{inst}_M15.csv")
  115|     if not Path(csv_path).exists():
  116|         safe_print(f"[qualify_interpreter] data not found: {csv_path}")
  117|         return 2
  118| 
  119|     # Build + register the candidate (adapter family='interpreter' → NOT a control).
  120|     interp = _build_interpreter(args.interpreter, args)
  121|     candidate = InterpreterHypothesis(interp)
  122|     register_hypothesis(candidate)
  123| 
  124|     # Config: force apply_signal_defaults=False so the interpreter's OWN SL/TP geometry
  125|     # is exercised end-to-end (SpineHypothesis convention).
  126|     cfg = dataclasses.replace(ResearchConfig.from_file(), apply_signal_defaults=False)
  127|     runner = HypothesisRunner(cfg)
  128|     cost = CostModel(cfg.round_trip_bps)
  129|     agg = EdgeAggregator()
  130|     qcfg = QualConfig.from_research_config(cfg)
  131|     csv_map = {inst: csv_path}
  132| 
  133|     # ── Chain observability: prove provenance survives interp→reading→adapter ──────
  134|     _chain_observability_preview(interp, csv_path, inst, cfg, args.observe_preview)
  135| 
  136|     # ── Measure: candidate + controls through the UNCHANGED stack ─────────────────
  137|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
  138|     per_by_hyp = {candidate.name: runner.collect(candidate.name, csv_map)}
  139|     for name in control_names:
  140|         per_by_hyp[name] = runner.collect(name, csv_map)
  141| 
  142|     win_name, win_rrs, win_exp = _winning_control(per_by_hyp, control_names, [inst], agg, cost)
  143|     per = per_by_hyp[candidate.name]
  144|     report = agg.aggregate(candidate.name, [inst],
  145|                            [o for outs in per.values() for o in outs], cost_model=cost)
  146|     state = evaluate_pre_bh(report, per, win_name, win_rrs, win_exp, qcfg, cost)
  147|     bh = benjamini_hochberg({candidate.name: state.p_value} if state.passed_1_to_6 else {},
  148|                             qcfg.significance_alpha)
  149|     final = finalize(state, bh, qcfg)
  150| 
  151|     # ── Report ────────────────────────────────────────────────────────────────────
  152|     safe_print("=" * 64)
  153|     safe_print(f"  INTERPRETER CHAIN PROOF — {candidate.name} on {inst}")
  154|     safe_print("=" * 64)
  155|     safe_print(f"  n={final.n}  PF={final.profit_factor}  E[R]={final.expectancy_rr:+.4f}  "
  156|                f"win_rate={final.win_rate:.3f}")
  157|     safe_print(f"  winning_control={win_name} (E[R]={win_exp:+.4f})  p={round(state.p_value, 4)}")
  158|     safe_print(f"  VERDICT: {final.verdict}   (a working chain is the win — PROMOTE is NOT expected)")
  159|     if final.reject_reasons:
  160|         safe_print(f"  reject_reasons: {final.reject_reasons[0]}")
  161| 
  162|     # ── Δ table: candidate vs winning control (independent oracle; shadow report) ──
  163|     span_months = _span_months(csv_path, inst)
  164|     cand_outs = [o for outs in per.values() for o in outs]
  165|     cand_m = _delta_metrics(cand_outs, cost, span_months)
  166|     if win_name != "none":
  167|         ctrl_outs = [o for outs in per_by_hyp[win_name].values() for o in outs]
  168|         ctrl_m = _delta_metrics(ctrl_outs, cost, span_months)
  169|     else:
  170|         ctrl_m = {k: 0.0 for k in cand_m}
  171| 
  172|     safe_print("-" * 64)
  173|     safe_print(f"  Δ vs winning control ({win_name})   [candidate − control]")
  174|     keys = ["trades_per_month", "expectancy_rr", "avg_rr", "profit_factor",
  175|             "max_drawdown_rr", "median_capture", "median_giveback", "top5_concentration"]
  176|     for k in keys:
  177|         cv, wv = cand_m.get(k), ctrl_m.get(k)
  178|         if cv is None or wv is None:
  179|             safe_print(f"    {k:<20} cand={cv} ctrl={wv}  Δ=NA")
  180|         else:
  181|             safe_print(f"    {k:<20} cand={cv:+.4f} ctrl={wv:+.4f}  Δ={cv - wv:+.4f}")
  182|     safe_print(f"  VERDICT: {final.verdict}   (a working chain + honest Δ is the win — PROMOTE NOT expected)")
  183|     safe_print("=" * 64)
  184|     return 0

### scripts.research.qualify_interpreter:_build_interpreter  (scripts/research/qualify_interpreter.py:45-51)
   45| def _build_interpreter(name: str, args):
   46|     """Construct the selected reference/research interpreter (frozen configs)."""
   47|     if name == "ma_cross":
   48|         return MovingAverageCrossInterpreter(fast_period=args.fast, slow_period=args.slow)
   49|     if name == "pnf":
   50|         return PointAndFigureInterpreter()        # PNF-v1 frozen config (no sweep)
   51|     raise SystemExit(f"unknown --interpreter '{name}' (choose ma_cross|pnf)")

### scripts.research.qualify_interpreter:_chain_observability_preview  (scripts/research/qualify_interpreter.py:197-222)
  197| def _chain_observability_preview(interp, csv_path, inst, cfg, n_preview: int) -> None:
  198|     """Print provenance for the first few interpreter observations that emit events —
  199|     proving trace_id/observation_time/schema_version survive interp→reading."""
  200|     if n_preview <= 0:
  201|         return
  202|     from runtime.backtest_v2 import CandleLoader
  203|     candles = list(CandleLoader(csv_path, inst).stream())
  204|     for i, c in enumerate(candles):
  205|         c.index = i
  206|     safe_print(f"[chain] first {n_preview} interpreter observations with events:")
  207|     shown = 0
  208|     for i in range(cfg.warmup, len(candles)):
  209|         lo = max(0, i - cfg.window_size + 1)
  210|         reading = interp.observe(candles[lo:i + 1], {}, {"instrument": inst})
  211|         if not reading.events:
  212|             continue
  213|         ev = reading.events[0]
  214|         safe_print(f"  interp={interp.name} schema={reading.schema_version} "
  215|                    f"impl_v={interp.version()} trace={reading.trace_id} "
  216|                    f"obs_time={reading.observation_time} dir={ev.direction.value} "
  217|                    f"conf={ev.confidence:.3f} strength={ev.strength:.3f}")
  218|         shown += 1
  219|         if shown >= n_preview:
  220|             break
  221|     if shown == 0:
  222|         safe_print("  (no cross events in this series)")

### scripts.research.qualify_interpreter:_winning_control  (scripts/research/qualify_interpreter.py:85-99)
   85| def _winning_control(per_by_hyp, control_names, instruments, agg, cost):
   86|     """Highest pooled NET-expectancy control (mirrors qualify_majors._winning_control)."""
   87|     win_name, win_rrs, win_exp = "none", [], float("-inf")
   88|     for name in sorted(control_names):
   89|         per = {i: per_by_hyp[name][i] for i in instruments}
   90|         rrs: list[float] = []
   91|         for outs in per.values():
   92|             rrs.extend(_net_rrs(outs, cost))
   93|         rep = agg.aggregate(name, sorted(instruments),
   94|                             [o for outs in per.values() for o in outs], cost_model=cost)
   95|         if rep.expectancy_rr > win_exp:
   96|             win_name, win_rrs, win_exp = name, rrs, rep.expectancy_rr
   97|     if win_exp == float("-inf"):
   98|         win_name, win_rrs, win_exp = "none", [], 0.0
   99|     return win_name, win_rrs, win_exp

### scripts.research.qualify_interpreter:_span_months  (scripts/research/qualify_interpreter.py:187-194)
  187| def _span_months(csv_path: str, inst: str) -> float:
  188|     """Calendar-month span of the data (for trades/month). Deterministic, from candle ts."""
  189|     from runtime.backtest_v2 import CandleLoader
  190|     candles = list(CandleLoader(csv_path, inst).stream())
  191|     if len(candles) < 2:
  192|         return 0.0
  193|     days = (candles[-1].timestamp - candles[0].timestamp).total_seconds() / 86400.0
  194|     return days / 30.4375

### scripts.research.qualify_interpreter:_delta_metrics  (scripts/research/qualify_interpreter.py:54-82)
   54| def _delta_metrics(outcomes, cost, span_months: float) -> dict:
   55|     """Δ-table row for ONE producer, computed from research Outcomes via the INDEPENDENT
   56|     metrics_oracle (nothing frozen is touched). All NET of the 12bps cost model."""
   57|     net = [cost.net_rr(o.rr_achieved, o.signal.entry, o.signal.sl_atr_mult * o.signal.atr)
   58|            for o in outcomes]
   59|     n = len(net)
   60|     # capture/giveback per outcome on the same risk basis (mfe in R = mfe_price / risk_distance)
   61|     caps, gbs = [], []
   62|     for o, r in zip(outcomes, net):
   63|         risk = o.signal.sl_atr_mult * o.signal.atr
   64|         mfe_rr = (o.mfe / risk) if risk > 0 else 0.0
   65|         c = mo.capture_ratio(r, mfe_rr)
   66|         g = mo.giveback(r, mfe_rr)
   67|         if c is not None:
   68|             caps.append(c)
   69|         if g is not None:
   70|             gbs.append(g)
   71|     return {
   72|         "n": n,
   73|         "trades_per_month": round(n / span_months, 4) if span_months > 0 else 0.0,
   74|         "expectancy_rr": round(mo.expectancy_mean(net), 6),
   75|         "avg_rr": round(mo.expectancy_mean(net), 6),         # realized avg RR == E[R] in R-space
   76|         "profit_factor": round(mo.profit_factor(net), 4),
   77|         "max_drawdown_rr": round(mo.max_drawdown_rr(net), 4),
   78|         "median_capture": None if not caps else round(mo.percentile(caps, 50), 4),
   79|         "median_giveback": None if not gbs else round(mo.percentile(gbs, 50), 4),
   80|         "top5_concentration": (lambda v: None if v is None else round(v, 4))(
   81|             mo.top_n_contribution(net, 5)),
   82|     }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- interpreters.adapter:InterpreterHypothesis.__init__  src/interpreters/adapter.py:29  `def __init__(self, interpreter: Interpreter, *, family: str = "interpreter"):`
- research.registry:register_hypothesis  src/research/registry.py:22  `def register_hypothesis(obj: Hypothesis | type | None = None) -> Callable | Hypothesis:`  - Register a hypothesis instance, or act as a zero-arg class decorator.
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).
- interpreters.reference:MovingAverageCrossInterpreter.__init__  src/interpreters/reference.py:107  `def __init__(self, *, fast_period: int = 10, slow_period: int = 30,`
- interpreters.point_and_figure:PointAndFigureInterpreter.__init__  src/interpreters/point_and_figure.py:87  `def __init__(self, *, box_atr_frac: float = 0.5, atr_period: int = 20, reversal: int = 3,`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.from_file[3], ?.net_rr[3], ?.observe[3], ?.stream[2], ?.version[2], research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET D-0524 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0524 (tier D) - root scripts.research.qualify_regime_conditioning:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _label_series -> _load_candles -> _calibration -> _run_family -> _print_table
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_regime_conditioning:main  (scripts/research/qualify_regime_conditioning.py:156-218)
  156| def main(argv: list[str] | None = None) -> int:
  157|     parser = argparse.ArgumentParser(
  158|         prog="qualify_regime_conditioning",
  159|         description="Program 4 — regime-conditioned consumption across crypto majors")
  160|     parser.add_argument("--out", default="results/research/regime")
  161|     parser.add_argument("--regime-config", default=TOY_CONFIG,
  162|                         help="source of the 'regime' block (labeler + control params)")
  163|     args = parser.parse_args(argv)
  164| 
  165|     rcfg = RegimeConfig.from_file(args.regime_config)
  166|     base_cfg = ResearchConfig.from_file(TOY_CONFIG)
  167|     csv_map_majors = _csv_map(base_cfg, MAJORS)
  168|     if not csv_map_majors:
  169|         raise SystemExit(f"No CSVs matched {base_cfg.pattern} in {base_cfg.data_dir}")
  170| 
  171|     label_series = _label_series(csv_map_majors, rcfg)
  172|     calibration = _calibration(csv_map_majors)
  173| 
  174|     families_out: dict[str, dict] = {}
  175|     cfgs: dict[str, ResearchConfig] = {}
  176|     for fam_key, cfg_path, consumers in FAMILIES:
  177|         cfg, fam = _run_family(cfg_path, consumers, csv_map_majors, label_series, rcfg)
  178|         families_out[fam_key] = fam
  179|         cfgs[fam_key] = cfg
  180| 
  181|     doc = {
  182|         "qualification_version": QUALIFICATION_VERSION,
  183|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  184|         "bh_method_version": BH_METHOD_VERSION,
  185|         "alpha": cfgs["toy"].q_significance_alpha,
  186|         "scope_order": SCOPES,
  187|         "majors": MAJORS,
  188|         "regime_params": {
  189|             "atr_period": rcfg.atr_period, "tercile_window": rcfg.tercile_window,
  190|             "lag_k": rcfg.lag_k, "harmful_margin": rcfg.harmful_margin,
  191|             "redundant_tol": rcfg.redundant_tol,
  192|         },
  193|         **provenance_block(cfgs["toy"].exit_model, cfgs["toy"].round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  194|         "calibration": calibration,
  195|         "families": {
  196|             "toy": {"config_path": TOY_CONFIG, "config_sha256": cfgs["toy"].sha256(),
  197|                     **families_out["toy"]},
  198|             "spine": {"config_path": SPINE_CONFIG, "config_sha256": cfgs["spine"].sha256(),
  199|                       "prod_version": "v2_multi_2026_04", **families_out["spine"]},
  200|         },
  201|     }
  202| 
  203|     out_dir = Path(args.out)
  204|     out_dir.mkdir(parents=True, exist_ok=True)
  205|     (out_dir / "regime_conditioning.json").write_text(
  206|         json.dumps(doc, sort_keys=True, indent=2), encoding="utf-8")
  207|     manifest = {
  208|         "generated_at": datetime.now(timezone.utc).isoformat(),
  209|         "git_commit": _git_commit(),
  210|         "toy_config_sha256": cfgs["toy"].sha256(),
  211|         "spine_config_sha256": cfgs["spine"].sha256(),
  212|     }
  213|     (out_dir / "regime_conditioning_manifest.json").write_text(
  214|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  215| 
  216|     _print_table(doc)
  217|     safe_print(f"\n-> {out_dir / 'regime_conditioning.json'}")
  218|     return 0

### scripts.research.qualify_regime_conditioning:_load_candles  (scripts/research/qualify_regime_conditioning.py:68-75)
   68| def _load_candles(csv_path: str, instrument: str) -> list:
   69|     """Same deterministic loader the runner uses, so candle indices align 1:1 with
   70|     `signal.entry_index` produced during runner.collect()."""
   71|     from runtime.backtest_v2 import CandleLoader
   72|     candles = list(CandleLoader(csv_path, instrument).stream())
   73|     for i, c in enumerate(candles):
   74|         c.index = i
   75|     return candles

### scripts.research.qualify_regime_conditioning:_calibration  (scripts/research/qualify_regime_conditioning.py:84-98)
   84| def _calibration(csv_map: dict[str, str]) -> dict:
   85|     """Instrument-validity gate: confirm the labeler's substrate reproduces the known
   86|     BNBUSDT volatility-memory prior (process_characterization). Whole-series stats are OK
   87|     here — this module never feeds the spine."""
   88|     inst = "BNBUSDT" if "BNBUSDT" in csv_map else sorted(csv_map)[0]
   89|     pm = characterize(_load_candles(csv_map[inst], inst), instrument=inst)
   90|     return {
   91|         "instrument": inst,
   92|         "hurst_atr": pm.hurst_atr,
   93|         "hurst_returns": pm.hurst_returns,
   94|         "volatility_persistent": pm.thesis_flags.get("volatility_persistent"),
   95|         "volatility_memory_exceeds_direction": pm.thesis_flags.get(
   96|             "volatility_memory_exceeds_direction"),
   97|         "valid": bool(pm.thesis_flags.get("volatility_persistent")),
   98|     }

### scripts.research.qualify_regime_conditioning:_run_family  (scripts/research/qualify_regime_conditioning.py:101-125)
  101| def _run_family(cfg_path: str, consumer_names: list[str], csv_map_majors,
  102|                 label_series, rcfg: RegimeConfig) -> tuple[ResearchConfig, dict]:
  103|     os.environ["RESEARCH_SPINE_CONFIG"] = cfg_path     # no-op for toy family
  104|     cfg = ResearchConfig.from_file(cfg_path)
  105|     runner = HypothesisRunner(cfg)
  106|     cost = CostModel(cfg.round_trip_bps)
  107|     qcfg = QualConfig.from_research_config(cfg)
  108|     csv_map = _csv_map(cfg, MAJORS)
  109|     if not csv_map:
  110|         raise SystemExit(f"No CSVs matched {cfg.pattern} in {cfg.data_dir} for {MAJORS}")
  111|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
  112| 
  113|     per_by_hyp: dict[str, dict] = {}
  114|     for name in list(consumer_names) + control_names:
  115|         per_by_hyp[name] = runner.collect(name, csv_map)
  116|     consumers = {n: per_by_hyp[n] for n in consumer_names}
  117|     controls = {n: per_by_hyp[n] for n in control_names}
  118| 
  119|     family: dict[str, dict] = {}
  120|     for scope in SCOPES:
  121|         wanted = MAJORS if scope == "POOLED" else [scope]
  122|         scope_instruments = [i for i in wanted if i in csv_map]
  123|         family[scope] = evaluate_scope(
  124|             consumers, controls, label_series, qcfg, cost, rcfg, scope_instruments)
  125|     return cfg, family

### scripts.research.qualify_regime_conditioning:_print_table  (scripts/research/qualify_regime_conditioning.py:131-153)
  131| def _print_table(doc: dict) -> None:
  132|     safe_print("\nQUALIFY-REGIME-CONDITIONING — Program 4 (intrabar_fixed, 12bps; alpha=0.05)")
  133|     cal = doc["calibration"]
  134|     safe_print(f"calibration[{cal['instrument']}]: H_atr={cal['hurst_atr']} "
  135|                f"H_ret={cal['hurst_returns']} valid={cal['valid']}\n")
  136|     header = (f"| {'Family':6s} | {'Consumer':18s} | {'Scope':10s} | {'Verdict':22s} |")
  137|     safe_print(header)
  138|     safe_print("|" + "-" * 8 + "|" + "-" * 20 + "|" + "-" * 12 + "|" + "-" * 24 + "|")
  139|     for fam_key, _cfg, consumers in FAMILIES:
  140|         for consumer in consumers:
  141|             for scope in SCOPES:
  142|                 cons = doc["families"][fam_key][scope]["consumers"].get(consumer)
  143|                 if cons is None:
  144|                     continue
  145|                 safe_print(f"| {fam_key:6s} | {consumer:18s} | {scope:10s} | {cons['verdict']:22s} |")
  146|     exploitable = [
  147|         f"{fam}:{c}@{sc}"
  148|         for fam, _cfg, cons in FAMILIES
  149|         for sc in SCOPES
  150|         for c, r in doc["families"][fam][sc]["consumers"].items()
  151|         if r["verdict"] == "REGIME_EXPLOITABLE"
  152|     ]
  153|     safe_print(f"\nREGIME_EXPLOITABLE: {exploitable or 'none'}")
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualify_matrix:csv_map  src/research/qualify_matrix.py:28  `def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:`  - {instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- interpreters.regime_observer:RegimeLabeler.label_series  src/interpreters/regime_observer.py:73  `def label_series(self, candles: Sequence) -> list[str | None]:`  - Label every bar by absolute index. `None` where the trailing window is not yet
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- research.process_characterization:characterize  src/research/process_characterization.py:238  `def characterize(`  - Run measurements A/B/C over an ordered candle sequence and assemble a
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.regime_conditioning:evaluate_scope  src/research/regime_conditioning.py:296  `def evaluate_scope(`  - Run the full 3×3 cross-matrix (consumers × regimes) for one scope, single pass.
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).
TRIVIAL (omitted, <= 4 lines): _label_series

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_file[3], ?.sha256[2], ?.stream[2], interpreters.regime_observer.RegimeLabeler, research.costs.CostModel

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


============================== PACKET D-0540 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0540 (tier D) - root scripts.research.rr_shadow_value:_gaussian_baseline_topdecile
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _gaussian_baseline_topdecile
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-045: The RR-model economic kill-test is INDETERMINATE — apparent OOS discrimination is measured against F-022-contaminated labels

CODE (only these functions are under review; STUBS are context only)
### scripts.research.rr_shadow_value:_gaussian_baseline_topdecile  (scripts/research/rr_shadow_value.py:210-229)
  210| def _gaussian_baseline_topdecile(X, y_rr, dec, zero_idx):
  211|     """Top-decile mean y_rr selected by the heuristic gaussian score (the incumbent RR duplicates).
  212|     Returns None if the engine can't be constructed cleanly (Tier-2 then uses random baseline only)."""
  213|     try:
  214|         from features.feature_schema import FEATURE_INDEX_MAP
  215|         from engines.ema_momentum_kernel import EmaMomentumKernel  # type: ignore
  216|         from config_layer.production_config import get_prod_section
  217|         cfg = get_prod_section("gaussian_scorer")
  218|         eng = EmaMomentumKernel(cfg)
  219|         iff, ifs, im = (FEATURE_INDEX_MAP["ema_fast"], FEATURE_INDEX_MAP["ema_slow"],
  220|                         FEATURE_INDEX_MAP["momentum_score"])
  221|         scores = np.array([
  222|             float(eng.compute({"ema_fast": X[r, iff], "ema_slow": X[r, ifs],
  223|                                "momentum_score": X[r, im]}).get("score", 0.0))
  224|             for r in range(len(X))
  225|         ])
  226|         top = np.argsort(-scores)[:dec]
  227|         return float(np.mean(y_rr[top]))
  228|     except Exception:
  229|         return None
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- engines.ema_momentum_kernel:EmaMomentumKernel.__init__  src/engines/ema_momentum_kernel.py:221  `def __init__(self, config: dict, *, instrument: Optional[str] = None,`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.compute[28]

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


============================== PACKET D-0551 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0551 (tier D) - root scripts.research.run_model_offline:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _build_parser
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_model_offline:main  (scripts/research/run_model_offline.py:109-171)
  109| def main(argv: list[str] | None = None) -> int:
  110|     parser = _build_parser()
  111|     args = parser.parse_args(argv)
  112| 
  113|     from research.model_runners.contracts import list_models
  114|     from research.model_runners.runner import RunRequest, run_model
  115| 
  116|     if args.list:
  117|         print("Model catalog (OBSERVATION_ONLY):")
  118|         for m in list_models():
  119|             flag = "RUN" if m.runnable else "BLOCK"
  120|             print(
  121|                 f"  [{flag}] {m.model_id:18} spine={m.spine_active} "
  122|                 f"status={m.audit_status}"
  123|             )
  124|             print(f"         {m.description}")
  125|             print(f"         entry={m.entry_point}")
  126|         return 0
  127| 
  128|     missing = [
  129|         name
  130|         for name, val in (
  131|             ("--model", args.model),
  132|             ("--csv", args.csv),
  133|             ("--instrument", args.instrument),
  134|             ("--out-dir", args.out_dir),
  135|         )
  136|         if not val
  137|     ]
  138|     if missing:
  139|         parser.error(
  140|             "scoring run requires "
  141|             + ", ".join(missing)
  142|             + " (or pass --list)"
  143|         )
  144| 
  145|     req = RunRequest(
  146|         model_id=args.model,
  147|         csv_path=Path(args.csv),
  148|         instrument=args.instrument,
  149|         out_dir=Path(args.out_dir),
  150|         repo_root=ROOT,
  151|         config_path=Path(args.config_path) if args.config_path else None,
  152|         start=args.start,
  153|         end=args.end,
  154|         limit=args.limit,
  155|         formats=args.formats,
  156|         artifact=Path(args.artifact) if args.artifact else None,
  157|         emit=args.emit,
  158|     )
  159|     try:
  160|         result = run_model(req)
  161|     except (FileNotFoundError, KeyError, ValueError, RuntimeError, TypeError) as exc:
  162|         print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
  163|         return 2
  164| 
  165|     print(f"model={args.model} instrument={args.instrument}")
  166|     print(f"run_id={result.run_id}")
  167|     print(f"run_dir={result.run_dir}")
  168|     print(f"n_ok={result.n_ok} n_error={result.n_error}")
  169|     print(f"manifest={result.manifest_path}")
  170|     print("authority=research_only PRODUCTION_BEHAVIOR_CHANGED=false")
  171|     return 0 if result.n_error == 0 else 1

### scripts.research.run_model_offline:_build_parser  (scripts/research/run_model_offline.py:33-106)
   33| def _build_parser() -> argparse.ArgumentParser:
   34|     p = argparse.ArgumentParser(
   35|         prog="run_model_offline",
   36|         description=(
   37|             "Run one production model on historical OHLCV. "
   38|             "Research/observation only — no promote authority."
   39|         ),
   40|     )
   41|     p.add_argument(
   42|         "--list",
   43|         action="store_true",
   44|         help="List Phase-1 model ids and exit",
   45|     )
   46|     p.add_argument(
   47|         "--model",
   48|         help="Model id (see --list)",
   49|     )
   50|     p.add_argument(
   51|         "--csv",
   52|         help="Path to historical OHLCV CSV",
   53|     )
   54|     p.add_argument(
   55|         "--instrument",
   56|         help="Instrument id (required for scoring runs)",
   57|     )
   58|     p.add_argument(
   59|         "--out-dir",
   60|         help="Output root directory (required for scoring runs)",
   61|     )
   62|     p.add_argument(
   63|         "--config-path",
   64|         default=None,
   65|         help=(
   66|             "Explicit production JSON path. If omitted, uses "
   67|             "configs/production/ACTIVE_VERSION only (one resolution path)."
   68|         ),
   69|     )
   70|     p.add_argument(
   71|         "--start",
   72|         default=None,
   73|         help="Inclusive window start (ISO). Omit for full post-warmup series.",
   74|     )
   75|     p.add_argument(
   76|         "--end",
   77|         default=None,
   78|         help="Inclusive window end (ISO). Omit for full post-warmup series.",
   79|     )
   80|     p.add_argument(
   81|         "--limit",
   82|         type=int,
   83|         default=None,
   84|         help="Max bars after window filter (omit for no cap)",
   85|     )
   86|     p.add_argument(
   87|         "--format",
   88|         dest="formats",
   89|         default=None,
   90|         help=(
   91|             "Comma-separated: jsonl,csv,manifest,summary. "
   92|             "Omit for fixed contract set (jsonl,manifest,summary)."
   93|         ),
   94|     )
   95|     p.add_argument(
   96|         "--artifact",
   97|         default=None,
   98|         help="Required for tradenet / rr_trained / envelope when runnable",
   99|     )
  100|     p.add_argument(
  101|         "--emit",
  102|         default=None,
  103|         choices=("events", "all"),
  104|         help="Required for crt_state_machine: events|all",
  105|     )
  106|     return p
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.contracts:list_models  src/research/model_runners/contracts.py:539  `def list_models() -> list[ModelContract]:`
- research.model_runners.runner:run_model  src/research/model_runners/runner.py:64  `def run_model(req: RunRequest) -> RunResult:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.model_runners.runner.RunRequest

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


============================== PACKET D-0553 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0553 (tier D) - root scripts.research.run_xau_metals_protocol_v1:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): tag_units_with_arms -> evaluate_e1 [i] -> arm_metrics -> _sensitivity_top -> run_m4 [i] -> build_outcomes
- Called from: scripts.research.run_xau_metals_protocol_v1:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.run_xau_metals_protocol_v1:tag_units_with_arms  (scripts/research/run_xau_metals_protocol_v1.py:958-967)
  958| def tag_units_with_arms(units: list[dict], arms: dict[str, list[int]]) -> list[dict]:
  959|     inv: dict[int, list[str]] = {i: [] for i in range(len(units))}
  960|     for arm, idxs in arms.items():
  961|         for i in idxs:
  962|             inv[i].append(arm)
  963|     out = []
  964|     for i, u in enumerate(units):
  965|         row = {**u, "arms": sorted(inv[i])}
  966|         out.append(row)
  967|     return out

### scripts.research.run_xau_metals_protocol_v1:evaluate_e1  (scripts/research/run_xau_metals_protocol_v1.py:658-741)
  658| def evaluate_e1(units: list[dict], arms: dict[str, list[int]], protocol: dict) -> dict:
  659|     """P5: E1 tables + kill criteria (primary net only)."""
  660|     report = {}
  661|     for arm, idxs in arms.items():
  662|         overall = [float(units[i]["net_rr_primary"]) for i in idxs]
  663|         is_rr = [
  664|             float(units[i]["net_rr_primary"])
  665|             for i in idxs
  666|             if units[i].get("split") == "train"
  667|         ]
  668|         oos_rr = [
  669|             float(units[i]["net_rr_primary"])
  670|             for i in idxs
  671|             if units[i].get("split") == "oos"
  672|         ]
  673|         report[arm] = {
  674|             "n_members": len(idxs),
  675|             "overall": arm_metrics(overall),
  676|             "is": arm_metrics(is_rr),
  677|             "oos": arm_metrics(oos_rr),
  678|         }
  679| 
  680|     # kill criteria from protocol
  681|     top = (report.get("nb_top_decile") or {}).get("oos") or {}
  682|     allu = (report.get("all_units") or {}).get("oos") or {}
  683|     rand = (report.get("random_match_n") or {}).get("oos") or {}
  684|     e_top = top.get("mean_net_rr")
  685|     e_all = allu.get("mean_net_rr")
  686|     e_rand = rand.get("mean_net_rr")
  687| 
  688|     kills = []
  689|     if e_top is None or e_all is None or e_rand is None:
  690|         relative = {
  691|             "verdict": "INSUFFICIENT",
  692|             "reason": "missing OOS mean for top/all/random",
  693|         }
  694|     else:
  695|         beats_all = e_top > e_all
  696|         beats_rand = e_top > e_rand
  697|         if (not beats_all) and (not beats_rand):
  698|             relative = {
  699|                 "verdict": "NO_RELATIVE_SKILL",
  700|                 "reason": protocol["kill_criteria"]["E1_relative"],
  701|                 "beats_all_units_oos": False,
  702|                 "beats_random_oos": False,
  703|             }
  704|             kills.append("NO_RELATIVE_SKILL")
  705|         else:
  706|             relative = {
  707|                 "verdict": "RELATIVE_SIGNAL_RESEARCH_ONLY",
  708|                 "reason": "OOS top beats at least one of all/random",
  709|                 "beats_all_units_oos": beats_all,
  710|                 "beats_random_oos": beats_rand,
  711|             }
  712| 
  713|     if e_top is not None and e_top < 0:
  714|         absolute = {
  715|             "verdict": "NO_ABSOLUTE_EDGE",
  716|             "reason": protocol["kill_criteria"]["E1_absolute"],
  717|             "e_top_oos": e_top,
  718|         }
  719|         kills.append("NO_ABSOLUTE_EDGE")
  720|     elif e_top is None:
  721|         absolute = {"verdict": "INSUFFICIENT", "e_top_oos": None}
  722|     else:
  723|         absolute = {
  724|             "verdict": "ABSOLUTE_E_NONNEG_RESEARCH_ONLY",
  725|             "e_top_oos": e_top,
  726|         }
  727| 
  728|     return {
  729|         "arms": report,
  730|         "kill": {
  731|             "E1_relative": relative,
  732|             "E1_absolute": absolute,
  733|             "kills_fired": kills,
  734|             "e_top_oos": e_top,
  735|             "e_all_oos": e_all,
  736|             "e_random_oos": e_rand,
  737|         },
  738|         "sensitivity_oos_top_decile": _sensitivity_top(
  739|             units, arms.get("nb_top_decile") or [], protocol
  740|         ),
  741|     }

### scripts.research.run_xau_metals_protocol_v1:arm_metrics  (scripts/research/run_xau_metals_protocol_v1.py:631-655)
  631| def arm_metrics(net_rrs: list[float]) -> dict:
  632|     if not net_rrs:
  633|         return {
  634|             "n": 0,
  635|             "mean_net_rr": None,
  636|             "pf": None,
  637|             "win_rate": None,
  638|             "sum_net_rr": 0.0,
  639|         }
  640|     a = np.asarray(net_rrs, dtype=float)
  641|     pos = a[a > 0]
  642|     neg = a[a < 0]
  643|     gw = float(pos.sum()) if pos.size else 0.0
  644|     gl = float(-neg.sum()) if neg.size else 0.0
  645|     pf = (gw / gl) if gl > 0 else (float("inf") if gw > 0 else None)
  646|     return {
  647|         "n": int(a.size),
  648|         "mean_net_rr": float(a.mean()),
  649|         "std_net_rr": float(a.std()),
  650|         "sum_net_rr": float(a.sum()),
  651|         "pf": pf if pf is None or math.isfinite(pf) else None,
  652|         "win_rate": float((a > 0).mean()),
  653|         "n_pos": int((a > 0).sum()),
  654|         "n_neg": int((a < 0).sum()),
  655|     }

### scripts.research.run_xau_metals_protocol_v1:_sensitivity_top  (scripts/research/run_xau_metals_protocol_v1.py:744-759)
  744| def _sensitivity_top(
  745|     units: list[dict], top_idxs: list[int], protocol: dict
  746| ) -> dict:
  747|     from research.xau_metals_protocol import sensitivity_usd_grid
  748| 
  749|     grid = sensitivity_usd_grid(protocol)
  750|     out = {}
  751|     oos_top = [i for i in top_idxs if units[i].get("split") == "oos"]
  752|     for usd in grid:
  753|         key = f"usd_{str(usd).replace('.', 'p')}"
  754|         rrs = [float(units[i][f"net_rr_{key}"]) for i in oos_top]
  755|         out[key] = arm_metrics(rrs)
  756|     # legacy
  757|     rrs_leg = [float(units[i]["net_rr_legacy_12bps"]) for i in oos_top]
  758|     out["legacy_12bps"] = arm_metrics(rrs_leg)
  759|     return out

### scripts.research.run_xau_metals_protocol_v1:run_m4  (scripts/research/run_xau_metals_protocol_v1.py:805-955)
  805| def run_m4(
  806|     units: list[dict],
  807|     arms: dict[str, list[int]],
  808|     protocol: dict,
  809|     *,
  810|     n_permutations: Optional[int] = None,
  811| ) -> dict:
  812|     """P6: M4 with primary fixed USD cost adapter."""
  813|     from research.measurement.metrics import EdgeAggregator
  814|     from research.qualification import (
  815|         BH_METHOD_VERSION,
  816|         PERMUTATION_METHOD_VERSION,
  817|         QUALIFICATION_VERSION,
  818|         QualConfig,
  819|         benjamini_hochberg,
  820|         evaluate_pre_bh,
  821|         finalize,
  822|         _net_rrs,
  823|     )
  824| 
  825|     m4 = protocol["m4"]
  826|     base_qcfg = QualConfig(
  827|         min_samples=int(m4["min_samples"]),
  828|         expectancy_min=float(m4["expectancy_min"]),
  829|         pf_min=float(m4["pf_min"]),
  830|         oos_split=0.3,  # overridden per arm
  831|         oos_retention_min=float(m4["oos_retention_min"]),
  832|         n_permutations=int(
  833|             n_permutations if n_permutations is not None else m4["n_permutations"]
  834|         ),
  835|         significance_alpha=float(m4["significance_alpha"]),
  836|     )
  837|     usd = float(protocol["cost_model"]["primary"]["usd_round_trip"])
  838|     cost = FixedUsdCostAdapter(usd_round_trip=usd)
  839|     agg = EdgeAggregator()
  840| 
  841|     control_name = m4["control"]
  842|     hyp_names = list(m4["hypotheses"])
  843| 
  844|     ctrl_idxs = arms[control_name]
  845|     ctrl_outs = build_outcomes(units, ctrl_idxs)
  846|     n_ctrl_oos = sum(1 for i in ctrl_idxs if units[i]["split"] == "oos")
  847|     n_ctrl = len(ctrl_outs)
  848|     oos_frac_ctrl = (n_ctrl_oos / n_ctrl) if n_ctrl else 0.3
  849|     oos_frac_ctrl = min(max(oos_frac_ctrl, 1e-6), 1.0 - 1e-6)
  850|     ctrl_report = agg.aggregate(control_name, [INSTRUMENT], ctrl_outs, cost_model=cost)
  851|     ctrl_rrs = _net_rrs(ctrl_outs, cost)
  852|     ctrl_exp = ctrl_report.expectancy_rr
  853| 
  854|     pre_states = {}
  855|     for hyp in hyp_names:
  856|         idxs = arms.get(hyp) or []
  857|         outs = build_outcomes(units, idxs)
  858|         if not outs:
  859|             continue
  860|         n_oos = sum(1 for i in idxs if units[i]["split"] == "oos")
  861|         oos_frac = n_oos / len(outs) if outs else 0.3
  862|         oos_frac = min(max(oos_frac, 1e-6), 1.0 - 1e-6)
  863|         qcfg = dataclasses.replace(base_qcfg, oos_split=oos_frac)
  864|         report = agg.aggregate(hyp, [INSTRUMENT], outs, cost_model=cost)
  865|         per_inst = {INSTRUMENT: outs}
  866|         state = evaluate_pre_bh(
  867|             report,
  868|             per_inst,
  869|             control_name,
  870|             ctrl_rrs,
  871|             ctrl_exp,
  872|             qcfg,
  873|             cost,
  874|         )
  875|         pre_states[hyp] = (state, qcfg, oos_frac, n_oos, report)
  876| 
  877|     pvalues = {
  878|         name: st.p_value
  879|         for name, (st, *_rest) in pre_states.items()
  880|         if not st.insufficient
  881|     }
  882|     survivors = benjamini_hochberg(pvalues, base_qcfg.significance_alpha)
  883| 
  884|     results = {}
  885|     for name, (st, qcfg, oos_frac, n_oos, report) in pre_states.items():
  886|         final = finalize(st, survivors, qcfg)
  887|         pf = final.profit_factor
  888|         results[name] = {
  889|             "verdict": final.verdict,
  890|             "reject_reasons": list(final.reject_reasons),
  891|             "n": final.n,
  892|             "expectancy_rr": final.expectancy_rr,
  893|             "profit_factor": None if pf == float("inf") else pf,
  894|             "win_rate": final.win_rate,
  895|             "oos_split_used": oos_frac,
  896|             "n_oos_members": n_oos,
  897|             "passed_gates_1_to_6": st.passed_1_to_6,
  898|             "p_value": st.p_value,
  899|             "bh_survivor": name in survivors,
  900|             "is_expectancy": st.is_report.expectancy_rr,
  901|             "oos_expectancy": st.oos_report.expectancy_rr,
  902|         }
  903| 
  904|     verdicts = Counter(r["verdict"] for r in results.values())
  905|     primary = protocol["scoring_arms"]["primary_hypothesis_for_M4"]
  906|     primary_verdict = (results.get(primary) or {}).get("verdict")
  907|     any_promote = any(r["verdict"] == "PROMOTE" for r in results.values())
  908| 
  909|     return {
  910|         "qualification_versions": {
  911|             "QUALIFICATION_VERSION": QUALIFICATION_VERSION,
  912|             "PERMUTATION_METHOD_VERSION": PERMUTATION_METHOD_VERSION,
  913|             "BH_METHOD_VERSION": BH_METHOD_VERSION,
  914|         },
  915|         "qual_config": {
  916|             "min_samples": base_qcfg.min_samples,
  917|             "expectancy_min": base_qcfg.expectancy_min,
  918|             "pf_min": base_qcfg.pf_min,
  919|             "oos_retention_min": base_qcfg.oos_retention_min,
  920|             "n_permutations": base_qcfg.n_permutations,
  921|             "significance_alpha": base_qcfg.significance_alpha,
  922|             "primary_cost": {
  923|                 "mode": "fixed_usd_round_trip",
  924|                 "usd_round_trip": usd,
  925|             },
  926|         },
  927|         "control": {
  928|             "arm": control_name,
  929|             "n": ctrl_report.n,
  930|             "expectancy_rr": ctrl_report.expectancy_rr,
  931|             "profit_factor": (
  932|                 None
  933|                 if ctrl_report.profit_factor == float("inf")
  934|                 else ctrl_report.profit_factor
  935|             ),
  936|             "win_rate": ctrl_report.win_rate,
  937|             "n_oos": n_ctrl_oos,
  938|             "oos_frac": oos_frac_ctrl,
  939|         },
  940|         "hypotheses": hyp_names,
  941|         "primary_hypothesis": primary,
  942|         "primary_verdict": primary_verdict,
  943|         "results": results,
  944|         "cohort": {
  945|             "verdict_counts": dict(verdicts),
  946|             "any_promote": any_promote,
  947|             "bh_survivors": sorted(survivors),
  948|             "economic_authority_granted": False,
  949|             "e3_allowed": primary_verdict == "PROMOTE",
  950|             "note": (
  951|                 "Even PROMOTE is research M4 only — production authority "
  952|                 "requires separate human E3 + live-path ΔG001."
  953|             ),
  954|         },
  955|     }

### scripts.research.run_xau_metals_protocol_v1:build_outcomes  (scripts/research/run_xau_metals_protocol_v1.py:762-802)
  762| def build_outcomes(
  763|     units: list[dict], idxs: list[int]
  764| ) -> list:
  765|     """Gross Outcome list for M4; cost applied via FixedUsdCostAdapter."""
  766|     from research.contracts import Outcome, Signal
  767| 
  768|     outs = []
  769|     for i in idxs:
  770|         u = units[i]
  771|         ts = u["timestamp"]
  772|         try:
  773|             ts_dt = datetime.fromisoformat(str(ts).replace(" ", "T"))
  774|         except Exception:
  775|             ts_dt = datetime(1970, 1, 1)
  776|         sig = Signal(
  777|             instrument=INSTRUMENT,
  778|             timestamp=ts_dt,
  779|             entry_index=int(u.get("bar_index") or 0),
  780|             direction=str(u["direction"]),
  781|             entry=float(u["entry"]),
  782|             sl_atr_mult=float(u.get("sl_atr_mult") or 1.0),
  783|             tp_atr_mult=float(u.get("tp_atr_mult") or 1.0),
  784|             atr=float(u["atr_abs"]),
  785|             meta={"score": u.get("score"), "split": u.get("split")},
  786|         )
  787|         gross = float(u["gross_rr"])
  788|         outs.append(
  789|             Outcome(
  790|                 signal=sig,
  791|                 outcome=str(u.get("exit_reason") or "UNKNOWN"),
  792|                 rr_achieved=gross,
  793|                 mfe=float(u.get("mfe") or max(gross, 0.0) * float(u["atr_abs"])),
  794|                 mae=float(u.get("mae") or min(gross, 0.0) * float(u["atr_abs"])),
  795|                 duration_candles=int(u.get("duration_candles") or 0),
  796|                 time_to_tp=None,
  797|                 time_to_failure=None,
  798|                 reached_1r=bool(gross >= 1.0),
  799|             )
  800|         )
  801|     outs.sort(key=lambda o: (o.signal.timestamp, o.signal.direction))
  802|     return outs
STUBS (callees outside this flow - signature + first docstring line only)
- research.xau_metals_protocol:sensitivity_usd_grid  src/research/xau_metals_protocol.py:216  `def sensitivity_usd_grid(protocol: Optional[dict] = None) -> list[float]:`
- research.qualification:_net_rrs  src/research/qualification.py:69  `def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:`  - Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], research.contracts.Outcome, research.contracts.Signal, research.measurement.metrics.EdgeAggregator, research.qualification.QualConfig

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


============================== PACKET D-0557 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0557 (tier D) - root scripts.research.shape_statistics_survey:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.shape_statistics_survey:main  (scripts/research/shape_statistics_survey.py:27-67)
   27| def main() -> int:
   28|     ap = argparse.ArgumentParser(description=__doc__)
   29|     ap.add_argument("--csv", required=True, help="OHLCV CSV with a timestamp column")
   30|     ap.add_argument("--horizons", required=True, type=int, nargs="+",
   31|                     help="forward horizons in bars, strictly increasing (e.g. 4 8 20)")
   32|     ap.add_argument("--min-samples", required=True, type=int,
   33|                     help="cell floor below which insufficient=True (repo convention: 30)")
   34|     ap.add_argument("--out", default=None, help="optional JSON output path")
   35|     args = ap.parse_args()
   36| 
   37|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   38|     raw = _corpus_load(args.csv, sequence_check=False).frame()
   39|     profile = ShapeStatisticsBuilder().profile(
   40|         raw, horizons=tuple(args.horizons), min_samples=args.min_samples
   41|     )
   42| 
   43|     d = profile.to_dict()
   44|     print(f"bars_raw={d['bars_raw']} usable={d['bars_usable']} "
   45|           f"excluded={d['excluded']} x_marker_bars={d['x_marker_bars']}")
   46|     for h in profile.horizons:
   47|         print(f"\n== horizon {h} bars (ATR units; * = insufficient n<{profile.min_samples}) ==")
   48|         rows = []
   49|         for fam, cells in profile.by_family.items():
   50|             if h not in cells:
   51|                 continue
   52|             c = cells[h]
   53|             rows.append((fam, c))
   54|         rows.sort(key=lambda r: -r[1].n)
   55|         print(f"  {'family':22s} {'n':>5s} {'fwd_mean':>9s} {'pct_pos':>8s} "
   56|               f"{'up_exc':>7s} {'dn_exc':>7s}")
   57|         for fam, c in rows:
   58|             star = "*" if c.insufficient else " "
   59|             print(f"  {fam:22s} {c.n:5d}{star} {c.fwd_ret_mean:+9.4f} {c.pct_positive:8.3f} "
   60|                   f"{c.up_exc_mean:7.3f} {c.down_exc_mean:7.3f}")
   61| 
   62|     if args.out:
   63|         out = Path(args.out)
   64|         out.parent.mkdir(parents=True, exist_ok=True)
   65|         out.write_text(json.dumps(d, indent=2), encoding="utf-8")
   66|         print(f"\nwritten -> {out}")
   67|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.shape_statistics:ShapeStatisticsBuilder.__init__  src/research/shape_statistics.py:175  `def __init__(self, classifier: MarketShapeClassifier | None = None):`
- research.shape_statistics:ShapeStatisticsBuilder.profile  src/research/shape_statistics.py:178  `def profile(self, raw: pd.DataFrame, *, horizons: Sequence[int],`  - Build the historical profile of one OHLCV corpus.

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


============================== PACKET D-0564 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0564 (tier D) - root scripts.research.sujan_trade_decode:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load -> weekly_open_candidates -> _first_open_at_or_after -> _dist -> daily_ranges -> base_rate -> h1_around_trade
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.sujan_trade_decode:main  (scripts/research/sujan_trade_decode.py:132-177)
  132| def main() -> int:
  133|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  134|     ap.add_argument("--out", default=str(OUT_DIR))
  135|     args = ap.parse_args()
  136| 
  137|     from features.market_calendar import calendar_for_instrument
  138| 
  139|     corpus, df = _load()
  140|     cal = calendar_for_instrument("XAUUSD")
  141|     win_start, win_end = datetime(2026, 9, 14), datetime(2026, 9, 27)
  142|     n_win = int(((df["timestamp"] >= win_start) & (df["timestamp"] < win_end)).sum())
  143|     print(f"corpus={corpus.path} identity={corpus.identity} rows={corpus.n_rows} "
  144|           f"clock={corpus.clock.clock_id if corpus.clock else None} window_rows({win_start.date()}..{win_end.date()})={n_win}")
  145| 
  146|     result = {
  147|         "authority": "NONE — candidates only, UNVALIDATED; human bridge decides",
  148|         "provenance": corpus.provenance(),
  149|         "his_numbers": {"red_lines": RED_LINES, "trade": TRADE, "chat_wall": str(CHAT_WALL)},
  150|         "tolerance_usd": TOL,
  151|         "weekly_open_candidates": weekly_open_candidates(df, cal),
  152|         "calendar_daily_ranges": daily_ranges(df, cal, win_start, win_end),
  153|         "base_rate_any_bar_within_tol": base_rate(df, win_start, win_end),
  154|         "trade_window": {name: {"chat_utc": str(CHAT_WALL - off), **h1_around_trade(df, CHAT_WALL - off)}
  155|                          for name, off in CHAT_CLOCKS.items()},
  156|     }
  157|     out = Path(args.out)
  158|     out.mkdir(parents=True, exist_ok=True)
  159|     (out / "sujan_trade_decode.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
  160| 
  161|     print("\nWeekly-open candidates (price, distance to red lines A=4309.273 / B=4255.613):")
  162|     for c in result["weekly_open_candidates"]:
  163|         d = c["distance"]
  164|         flag = " <= tol" if min(abs(x) for x in d.values()) <= TOL else ""
  165|         print(f"  {c['week_of']} {c['candidate']:<48} {c['price']:>9.2f}  A {d['red_line_a']:+8.2f}  B {d['red_line_b']:+8.2f}{flag}")
  166|     print("\nBase rate (bars in window with any OHLC within tol):",
  167|           {k: v["bars_with_any_ohlc_within_tol"] for k, v in result["base_rate_any_bar_within_tol"].items()},
  168|           f"of {n_win}")
  169|     for name, tw in result["trade_window"].items():
  170|         print(f"\nChat clock = {name} -> chat at {tw['chat_utc']} UTC")
  171|         for b in tw["h1_bars"]:
  172|             print(f"  {b['h1_utc']}  O {b['open']:.2f} H {b['high']:.2f} L {b['low']:.2f} C {b['close']:.2f}"
  173|                   f"{'  <- contains 4276.30' if b['contains_entry'] else ''}")
  174|         for p in tw["c2_sweeps_closing_inside_c1"]:
  175|             print(f"  C1 {p['c1']} / C2 {p['c2']} swept {p['c2_swept']}: SL-C2low {p['sl_minus_c2_low']:+.2f}, TP-C1high {p['tp_minus_c1_high']:+.2f}")
  176|     print(f"\nwrote {out / 'sujan_trade_decode.json'}")
  177|     return 0

### scripts.research.sujan_trade_decode:_load  (scripts/research/sujan_trade_decode.py:41-52)
   41| def _load():
   42|     import pandas as pd
   43|     from data_ingestion.corpus_store import load
   44| 
   45|     # Identity + configured-clock admission only, as the sibling xau_1009_prereg_* scripts do: the
   46|     # full validate_dataset gate REJECTs this file on a filename parse ('XAUUSD_M15_2026-04-20_to'
   47|     # read as the symbol), not on its bars.
   48|     corpus = load(REPO_ROOT / CORPUS, "XAUUSD", sequence_check=False)
   49|     df = corpus.frame()
   50|     df["timestamp"] = pd.to_datetime(df["timestamp"])
   51|     df["source_timestamp"] = pd.to_datetime(df["source_timestamp"])
   52|     return corpus, df.sort_values("timestamp").reset_index(drop=True)

### scripts.research.sujan_trade_decode:weekly_open_candidates  (scripts/research/sujan_trade_decode.py:67-91)
   67| def weekly_open_candidates(df, cal):
   68|     out = []
   69|     for monday in WEEKS:
   70|         sunday = monday - timedelta(days=1)
   71|         defs = {
   72|             # fx_metals calendar: the week starts at the first wall-Monday 00:00 = Sunday 17:00 New York
   73|             "calendar_week_open (Sun 17:00 NY)": ("timestamp", cal.to_utc(monday)),
   74|             "broker_week_open (first bar of broker Monday)": ("source_timestamp", monday),
   75|             "utc_monday_00:00_open": ("timestamp", monday),
   76|             "utc_sunday_22:00_open": ("timestamp", sunday + timedelta(hours=22)),
   77|         }
   78|         for name, (col, t) in defs.items():
   79|             hit = _first_open_at_or_after(df, col, t)
   80|             if hit:
   81|                 out.append({"week_of": monday.date().isoformat(), "candidate": name, **hit,
   82|                             "distance": _dist(hit["price"])})
   83|         # every calendar day open that week (his "daily range acting as a weekly open key level")
   84|         for d in range(5):
   85|             day = monday + timedelta(days=d)
   86|             hit = _first_open_at_or_after(df, "timestamp", cal.to_utc(day))
   87|             if hit:
   88|                 out.append({"week_of": monday.date().isoformat(),
   89|                             "candidate": f"calendar_day_open {day.date()}", **hit,
   90|                             "distance": _dist(hit["price"])})
   91|     return out

### scripts.research.sujan_trade_decode:_first_open_at_or_after  (scripts/research/sujan_trade_decode.py:55-60)
   55| def _first_open_at_or_after(df, col, t):
   56|     row = df[df[col] >= t].head(1)
   57|     if row.empty:
   58|         return None
   59|     r = row.iloc[0]
   60|     return {"bar_utc": str(r["timestamp"]), "bar_source": str(r["source_timestamp"]), "price": float(r["open"])}

### scripts.research.sujan_trade_decode:daily_ranges  (scripts/research/sujan_trade_decode.py:94-100)
   94| def daily_ranges(df, cal, start, end):
   95|     w = df[(df["timestamp"] >= start) & (df["timestamp"] < end)].copy()
   96|     w["wall_day"] = cal.wall_series(w["timestamp"]).dt.date
   97|     g = w.groupby("wall_day").agg(open=("open", "first"), high=("high", "max"),
   98|                                   low=("low", "min"), close=("close", "last"))
   99|     return [{"day": str(k), **{c: float(v) for c, v in r.items()}, "distance_high": _dist(r["high"]),
  100|              "distance_low": _dist(r["low"])} for k, r in g.iterrows()]

### scripts.research.sujan_trade_decode:base_rate  (scripts/research/sujan_trade_decode.py:103-110)
  103| def base_rate(df, start, end):
  104|     w = df[(df["timestamp"] >= start) & (df["timestamp"] < end)]
  105|     rows = {}
  106|     for k, v in RED_LINES.items():
  107|         m = ((w[["open", "high", "low", "close"]] - v).abs() <= TOL).any(axis=1)
  108|         rows[k] = {"bars_in_window": int(len(w)), "bars_with_any_ohlc_within_tol": int(m.sum()),
  109|                    "examples_utc": [str(t) for t in w.loc[m, "timestamp"].head(8)]}
  110|     return rows

### scripts.research.sujan_trade_decode:h1_around_trade  (scripts/research/sujan_trade_decode.py:113-129)
  113| def h1_around_trade(df, chat_utc):
  114|     w = df[(df["timestamp"] >= chat_utc - timedelta(hours=14)) & (df["timestamp"] < chat_utc + timedelta(hours=2))].copy()
  115|     w["h"] = w["timestamp"].dt.floor("h")
  116|     h1 = w.groupby("h").agg(open=("open", "first"), high=("high", "max"),
  117|                             low=("low", "min"), close=("close", "last"))
  118|     bars = [{"h1_utc": str(k), **{c: float(v) for c, v in r.items()},
  119|              "contains_entry": bool(r["low"] <= TRADE["entry"] <= r["high"])} for k, r in h1.iterrows()]
  120|     pairs = []
  121|     for c1, c2 in zip(bars, bars[1:]):
  122|         inside = c1["low"] < c2["close"] < c1["high"]
  123|         sweep = ("low" if c2["low"] < c1["low"] else "") + ("high" if c2["high"] > c1["high"] else "")
  124|         if inside and sweep in ("low", "high"):
  125|             pairs.append({"c1": c1["h1_utc"], "c2": c2["h1_utc"], "c2_swept": sweep,
  126|                           "c1_low": c1["low"], "c1_high": c1["high"], "c2_low": c2["low"], "c2_high": c2["high"],
  127|                           "sl_minus_c2_low": round(TRADE["sl"] - c2["low"], 2),
  128|                           "tp_minus_c1_high": round(TRADE["tp"] - c1["high"], 2)})
  129|     return {"h1_bars": bars, "c2_sweeps_closing_inside_c1": pairs}
STUBS (callees outside this flow - signature + first docstring line only)
- features.market_calendar:calendar_for_instrument  src/features/market_calendar.py:107  `def calendar_for_instrument(symbol: Optional[str]) -> CalendarSpec:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.market_calendar:CalendarSpec.wall_series  src/features/market_calendar.py:56  `def wall_series(self, utc):`
TRIVIAL (omitted, <= 4 lines): _dist

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.provenance[2], ?.to_utc[2]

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

