EPIC-86 TIER D batch 51 (wave D1): 10 flows, ~1477 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0498 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0498 (tier D) - root scripts.research.oracle_pattern_scan:main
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
KNOWN (already recorded - do NOT re-report these):
- F-086: The declared feature and state vocabulary does not mark a profitable entry bar on XAUUSD M15 — outcome-first inversion finds real conditiona

CODE (only these functions are under review; STUBS are context only)
### scripts.research.oracle_pattern_scan:main  (scripts/research/oracle_pattern_scan.py:77-300)
   77| def main(argv=None) -> int:
   78|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
   79|     ap.add_argument("--instrument", default="XAUUSD")
   80|     ap.add_argument("--timeframe", default="M15")
   81|     ap.add_argument("--sl-geom", default="disp_bar")
   82|     ap.add_argument("--tie-break", default="production")
   83|     ap.add_argument("--split", default="train", choices=["train", "test_stride"])
   84|     ap.add_argument("--y-value", default="y_R_net", choices=["y_R_net", "y_R_gross"])
   85|     ap.add_argument("--y-binary", default="y_win", choices=["y_win", "y_win_gross"])
   86|     ap.add_argument("--horizon", type=int, default=DEFAULT_HORIZON)
   87|     ap.add_argument("--min-eff-n", type=int, default=30)
   88|     ap.add_argument("--n-boot", type=int, default=1000)
   89|     ap.add_argument("--seed", type=int, default=20260820)
   90|     ap.add_argument("--out-dir", default=None)
   91|     ap.add_argument("--permutation-null", type=int, default=0,
   92|                     help="permutations for the L3 conjunction null (0 = skip). This is "
   93|                          "the control that turns a raw 'beats base' count into a claim.")
   94|     ap.add_argument("--allow-unproven-harness", action="store_true",
   95|                     help="run without a PASSing Stage 0.5 gate; results are NOT interpretable")
   96|     args = ap.parse_args(argv)
   97| 
   98|     tag = f"{args.instrument}_{args.timeframe}"
   99|     matrix_csv = _ROOT / "results" / "research" / "bar_matrix" / tag / "bar_matrix.csv"
  100|     labels_csv = _ROOT / "results" / "research" / "oracle_labels" / tag / "labels.csv"
  101|     harness_json = _ROOT / "results" / "research" / "oracle_harness" / tag / "harness_report.json"
  102|     out_dir = Path(args.out_dir) if args.out_dir else (
  103|         _ROOT / "results" / "research" / "oracle_scan" / tag)
  104|     out_dir.mkdir(parents=True, exist_ok=True)
  105| 
  106|     for p in (matrix_csv, labels_csv):
  107|         if not p.exists():
  108|             print(f"[FATAL] missing {p}")
  109|             return 2
  110| 
  111|     # ── Stage 0.5 precondition ───────────────────────────────────────────────
  112|     harness = None
  113|     if harness_json.exists():
  114|         harness = json.loads(harness_json.read_text(encoding="utf-8"))
  115|     if not args.allow_unproven_harness:
  116|         if harness is None:
  117|             print("[FATAL] no harness report. Run validate_oracle_harness.py first;\n"
  118|                   "        without it a null here is 'harness unproven', not 'no information'.")
  119|             return 2
  120|         if harness.get("gate") != "PASS":
  121|             print(f"[FATAL] harness gate is {harness.get('gate')}, not PASS. Refusing to "
  122|                   "emit numbers that would be read as a negative result.")
  123|             return 2
  124| 
  125|     matrix = pd.read_csv(matrix_csv, parse_dates=["timestamp"])
  126|     labels = pd.read_csv(labels_csv, parse_dates=["timestamp"])
  127|     arm = labels[(labels["sl_geom"] == args.sl_geom)
  128|                  & (labels["tie_break"] == args.tie_break)]
  129|     if arm.empty:
  130|         print("[FATAL] arm selection is empty")
  131|         return 2
  132| 
  133|     drop = [c for c in matrix.columns if c in arm.columns and c != "_pos"]
  134|     joined = arm.merge(matrix.drop(columns=drop), on="_pos", how="inner")
  135|     if len(joined) != len(arm):
  136|         print(f"[FATAL] join lost rows: {len(arm)} -> {len(joined)}")
  137|         return 2
  138| 
  139|     part = partition(joined, embargo_bars=96, horizon=args.horizon)
  140|     work = part.train if args.split == "train" else part.test_stride
  141|     if work.empty:
  142|         print("[FATAL] selected split is empty")
  143|         return 2
  144| 
  145|     feature_cols = [c for c in CANONICAL_FEATURES if c in work.columns]
  146|     if "atr_abs" in work.columns:
  147|         feature_cols.append("atr_abs")
  148|     state_cols = state_columns(work)
  149| 
  150|     report: dict = {
  151|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  152|         "instrument": args.instrument,
  153|         "arm": {"sl_geom": args.sl_geom, "tie_break": args.tie_break},
  154|         "split": args.split,
  155|         "y_value": args.y_value,
  156|         "y_binary": args.y_binary,
  157|         "partition": part.meta,
  158|         "harness_gate": (harness or {}).get("gate", "ABSENT"),
  159|         "authority": "research_diagnostic_only",
  160|         "economic_claims_allowed": False,
  161|         "multiplicity": {
  162|             "features_scanned": len(feature_cols),
  163|             "state_families_scanned": len(state_cols),
  164|             "arms_declared": 4,
  165|             "primary_arm": "disp_bar|production",
  166|             "note": ("The other three arms are declared robustness checks, not three "
  167|                      "extra opportunities for significance. Any candidate must hold on "
  168|                      "the primary arm."),
  169|         },
  170|         "contamination_notes": _CONTAMINATION_NOTES,
  171|         "price_level_slots": list(_PRICE_LEVEL_SLOTS),
  172|         "per_direction": {},
  173|     }
  174| 
  175|     print(f"\n  ARM {args.sl_geom}|{args.tie_break}  SPLIT={args.split}  "
  176|           f"y={args.y_value}  harness={report['harness_gate']}")
  177|     print(f"  partition: train {part.meta['train_bars']} bars | "
  178|           f"test_stride {part.meta['test_bars_stride']} bars "
  179|           f"(dense {part.meta['test_bars_dense']}, embargo {part.meta['embargo_bars']})")
  180| 
  181|     # Controls are computed on the FULL arm, both directions together. Computed inside a
  182|     # single-direction slice, `long_only` is trivially identical to that slice's own base
  183|     # rate and benchmarks nothing — the point of the control is that a long-side pattern
  184|     # must beat passive LONG exposure, which only exists as a comparison across the arm.
  185|     arm_controls = controls(work, y_value=args.y_value, horizon=args.horizon,
  186|                             n_boot=args.n_boot, seed=args.seed)
  187|     report["arm_controls"] = arm_controls
  188|     long_only_R = arm_controls.get("long_only", {}).get("mean_R")
  189|     print(f"  arm controls: long_only {long_only_R}  "
  190|           f"short_only {arm_controls.get('short_only', {}).get('mean_R')}  "
  191|           f"random {arm_controls['random_entry']['mean_R']}  "
  192|           f"shuffled {arm_controls['shuffled_label']['mean_R']}")
  193| 
  194|     for direction in ("long", "short"):
  195|         d = work[work["direction"] == direction].reset_index(drop=True)
  196|         if d.empty:
  197|             continue
  198|         eff = effective_n(d, horizon=args.horizon)
  199|         ctl = arm_controls
  200|         kw = dict(y_binary=args.y_binary, y_value=args.y_value,
  201|                   horizon=args.horizon, n_boot=args.n_boot, seed=args.seed)
  202|         l1 = l1_marginal(d, feature_cols, **kw)
  203|         l2 = l2_state_cells(d, state_cols, min_eff_n=args.min_eff_n, **kw)
  204|         l3 = l3_conjunctions(d, state_cols, y_value=args.y_value, y_binary=args.y_binary,
  205|                              horizon=args.horizon, min_eff_n=args.min_eff_n,
  206|                              n_boot=max(200, args.n_boot // 2), seed=args.seed)
  207| 
  208|         base = float(l1.attrs["base_mean_R"])
  209|         l1.to_csv(out_dir / f"l1_marginal_{direction}_{args.split}.csv", index=False)
  210|         l2.to_csv(out_dir / f"l2_states_{direction}_{args.split}.csv", index=False)
  211|         if len(l3):
  212|             l3.to_csv(out_dir / f"l3_conjunctions_{direction}_{args.split}.csv", index=False)
  213| 
  214|         l2_ok = l2[l2["status"] == "OK"]
  215|         survivors_l2 = l2_ok[l2_ok["beats_base"]]
  216|         # The economically meaningful bar. The base rate is cost-dominated and deeply
  217|         # negative, so "beats base" can mean "loses less"; only "beats zero" is an edge.
  218|         profitable_l2 = l2_ok[l2_ok["beats_zero"]]
  219|         beat_long_only_l2 = l2_ok[l2_ok["ci_lo"] > (long_only_R or 0.0)]
  220|         survivors_l3 = l3[l3["beats_base"]] if len(l3) else l3
  221|         l3_total = int(l3.attrs.get("total_scored", len(l3)))
  222|         l3_beat_zero = int(l3.attrs.get("total_beating_zero", 0))
  223|         l3_beat_base = int(l3.attrs.get("total_beating_base", 0))
  224|         l3_expected = l3.attrs.get("expected_beating_base_by_chance", 0.0)
  225| 
  226|         report["per_direction"][direction] = {
  227|             "rows": int(len(d)),
  228|             "effective_n": eff,
  229|             "base_mean_R": round(base, 5),
  230|             "base_win_rate": round(float(d[args.y_binary].mean()), 5),
  231|             "controls": ctl,
  232|             "l1_top": l1.head(8).to_dict("records"),
  233|             "l1_features_beating_base": int(l1["top_beats_base"].sum())
  234|             if "top_beats_base" in l1 else 0,
  235|             "l2_cells_total": int(len(l2)),
  236|             "l2_cells_sufficient": int(len(l2_ok)),
  237|             "l2_cells_beating_base": int(len(survivors_l2)),
  238|             "l2_cells_beating_zero": int(len(profitable_l2)),
  239|             "l2_cells_beating_long_only": int(len(beat_long_only_l2)),
  240|             "l2_top": l2_ok.head(8).to_dict("records"),
  241|             "l3_patterns_scored_total": l3_total,
  242|             "l3_patterns_reported": int(len(l3)),
  243|             "l3_patterns_beating_base": int(len(survivors_l3)),
  244|             "l3_patterns_beating_zero": l3_beat_zero,
  245|             "l3_patterns_beating_base": l3_beat_base,
  246|             "l3_expected_beating_base_by_chance": l3_expected,
  247|             "l3_selection_note": (
  248|                 f"{l3_total} conjunctions were scored and the top {len(l3)} by lift are "
  249|                 f"reported; the leaderboard is a selection artifact, the counts are the "
  250|                 f"result. {l3_beat_base} clear the BASE rate against roughly {l3_expected} "
  251|                 f"expected by chance at a 95% interval. {l3_beat_zero} clear ZERO, which "
  252|                 f"is the economically meaningful bar — but note the base is far below "
  253|                 f"zero, so a low count there reflects the cost-dominated base rate and is "
  254|                 f"not by itself evidence of a strong null."),
  255|             "l3_top": l3.head(8).to_dict("records") if len(l3) else [],
  256|         }
  257| 
  258|         if args.permutation_null > 0:
  259|             pn = l3_permutation_null(
  260|                 d, state_cols, y_value=args.y_value, y_binary=args.y_binary,
  261|                 horizon=args.horizon, min_eff_n=args.min_eff_n,
  262|                 n_perm=args.permutation_null, n_boot=max(200, args.n_boot // 5),
  263|                 seed=args.seed)
  264|             report["per_direction"][direction]["l3_permutation_null"] = pn
  265|             print(f"   L3 permutation null ({pn['n_perm']} perms): real "
  266|                   f"{pn['real_beating_base']} beat base vs permuted "
  267|                   f"{pn['perm_beating_base']} (mean {pn['perm_beating_base_mean']}), "
  268|                   f"excess x{pn['excess_ratio_base']}")
  269|             print(f"      beats ZERO: real {pn['real_beating_zero']} vs permuted "
  270|                   f"{pn['perm_beating_zero']}")
  271| 
  272|         print(f"\n  --- {direction.upper()} | rows {len(d)} | effective n {eff} ---")
  273|         print(f"   base   E={base:+.4f}R  win={d[args.y_binary].mean():.3f}")
  274|         print("   L1 strongest by |AUC-0.5|:")
  275|         for r in l1.head(5).to_dict("records"):
  276|             note = _CONTAMINATION_NOTES.get(r["feature"], "")
  277|             flag = " [PRICE-LEVEL]" if r["feature"] in _PRICE_LEVEL_SLOTS else ""
  278|             note = f"  <{note}>" if note else ""
  279|             print(f"     {r['feature']:26s} AUC={r.get('auc')}  "
  280|                   f"top-decile {r.get('top_decile_mean_R')}R "
  281|                   f"[{r.get('top_decile_lo')},{r.get('top_decile_hi')}]"
  282|                   f"{flag}{note}")
  283|         print(f"   L2 cells: {len(l2_ok)} sufficient of {len(l2)}; "
  284|               f"{len(survivors_l2)} beat base; {len(profitable_l2)} beat ZERO; "
  285|               f"{len(beat_long_only_l2)} beat long_only")
  286|         for r in survivors_l2.head(5).to_dict("records"):
  287|             print(f"     {r['family']}={r['cell']:22s} n={r['n']:5d} eff={r['eff_n']:4d} "
  288|                   f"E={r['mean_R']:+.4f}R lift={r['lift_R']:+.4f} "
  289|                   f"CI[{r['ci_lo']:+.4f},{r['ci_hi']:+.4f}]")
  290|         print(f"   L3: {l3_total} conjunctions scored | {l3_beat_base} clear BASE "
  291|               f"vs ~{l3_expected:.0f} expected by chance | {l3_beat_zero} clear ZERO "
  292|               f"(top {len(l3)} shown; leaderboard is selection, counts are the result)")
  293|         for r in survivors_l3.head(5).to_dict("records"):
  294|             print(f"     {r['pattern'][:70]:70s} n={r['n']:5d} eff={r['eff_n']:4d} "
  295|                   f"E={r['mean_R']:+.4f}R CI[{r['ci_lo']:+.4f},{r['ci_hi']:+.4f}]")
  296| 
  297|     (out_dir / f"scan_report_{args.split}.json").write_text(
  298|         json.dumps(report, indent=2, default=str), encoding="utf-8")
  299|     print(f"\n  report -> {out_dir / f'scan_report_{args.split}.json'}")
  300|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.oracle.scan:partition  src/research/oracle/scan.py:45  `def partition(`  - Chronological split with an embargo, a purge, and a non-overlapping test set.
- research.oracle.scan:state_columns  src/research/oracle/scan.py:448  `def state_columns(df: pd.DataFrame) -> list[str]:`  - Every declared state family carried on the bar matrix. Fail-closed: a matrix built
- research.oracle.scan:controls  src/research/oracle/scan.py:384  `def controls(`  - The benchmarks a candidate pattern has to clear.
- research.oracle.scan:effective_n  src/research/oracle/scan.py:88  `def effective_n(df: pd.DataFrame, *, horizon: int = DEFAULT_HORIZON) -> int:`  - Independent-observation count: distinct non-overlapping blocks, not row count.
- research.oracle.scan:l1_marginal  src/research/oracle/scan.py:171  `def l1_marginal(`  - Per-feature separation of profitable from unprofitable bars.
- research.oracle.scan:l2_state_cells  src/research/oracle/scan.py:229  `def l2_state_cells(`  - One row per (state family, cell): rate, expectancy, and lift over the base rate.
- research.oracle.scan:l3_conjunctions  src/research/oracle/scan.py:281  `def l3_conjunctions(`  - Conjunctions of declared state literals, pruned by minimum EFFECTIVE support.
- research.oracle.scan:l3_permutation_null  src/research/oracle/scan.py:469  `def l3_permutation_null(`  - How many conjunctions clear the base when the labels carry NO information.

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


============================== PACKET D-0499 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0499 (tier D) - root scripts.research.p_struct_01_displacement_evidence:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _assert_row_legal -> _rollup [i] -> _coincidence -> write_outputs [i] -> render_observation [i]
- Called from: scripts.research.p_struct_01_displacement_evidence:extract_rows, scripts.research.p_struct_01_displacement_evidence:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.p_struct_01_displacement_evidence:_assert_row_legal  (scripts/research/p_struct_01_displacement_evidence.py:179-196)
  179| def _assert_row_legal(row: dict[str, Any]) -> None:
  180|     extra = set(row) - set(ROW_KEYS)
  181|     if extra:
  182|         raise SystemExit(f"undeclared evidence column(s): {sorted(extra)}")
  183|     hit = set(row) & FORBIDDEN_OUTPUT_KEYS
  184|     if hit:
  185|         raise SystemExit(f"forbidden evidence key(s): {sorted(hit)}")
  186|     if row.get("age_since_sweep_class") != UNKNOWN_N:
  187|         raise SystemExit("age_since_sweep_class must be UNKNOWN_N")
  188|     if row.get("crt_wire_gate") != CRT_WIRE_GATE:
  189|         raise SystemExit("crt_wire_gate must be UNUSED")
  190|     if row.get("continuation_successor") == "EXPANSION":
  191|         if row.get("continuation_age_class") != UNKNOWN_N:
  192|             raise SystemExit("continuation to EXPANSION must stay UNKNOWN_N")
  193|     elif row.get("continuation_age_class") != ABSENT:
  194|         raise SystemExit("non-EXPANSION continuation class must be ABSENT")
  195|     if "high_volume" in row:
  196|         raise SystemExit("high_volume is not a legal column")

### scripts.research.p_struct_01_displacement_evidence:_rollup  (scripts/research/p_struct_01_displacement_evidence.py:345-414)
  345| def _rollup(rows: list[dict[str, Any]], *, skip_sweep_to_expansion: int) -> dict[str, Any]:
  346|     dirs = Counter(str(r["direction"]) for r in rows)
  347|     preds = Counter(str(r["predecessor_state"]) for r in rows)
  348|     succ = Counter(str(r["continuation_successor"]) for r in rows)
  349|     ages = Counter(int(r["age_since_sweep_bars"]) for r in rows)
  350|     join = Counter(str(r["volume_join_status"]) for r in rows)
  351|     age_class = Counter(str(r["age_since_sweep_class"]) for r in rows)
  352|     cont_class = Counter(str(r["continuation_age_class"]) for r in rows)
  353|     joined_ratios = [
  354|         float(r["volume_ratio"])
  355|         for r in rows
  356|         if r["volume_join_status"] == "JOINED" and r["volume_ratio"] is not None
  357|     ]
  358|     spike_vals = Counter(
  359|         str(int(r["volume_spike"]))
  360|         for r in rows
  361|         if r["volume_join_status"] == "JOINED" and r["volume_spike"] is not None
  362|     )
  363|     return {
  364|         "node": NODE_ID,
  365|         "population": "CRT DISPLACEMENT STATE_TRANSITION",
  366|         "n": len(rows),
  367|         "direction": dict(dirs),
  368|         "predecessor_state": dict(preds),
  369|         "after_sweep_true": sum(1 for r in rows if r["after_sweep"] is True),
  370|         "age_since_sweep_bars": {
  371|             "min": min(ages) if ages else None,
  372|             "max": max(ages) if ages else None,
  373|             "counts": {str(k): ages[k] for k in sorted(ages)},
  374|         },
  375|         "age_since_sweep_class": dict(age_class),
  376|         "continuation_successor": dict(succ),
  377|         "continuation_age_class": dict(cont_class),
  378|         "volume_join_status": dict(join),
  379|         "volume_ratio_numeric": {
  380|             "n": len(joined_ratios),
  381|             "min": min(joined_ratios) if joined_ratios else None,
  382|             "max": max(joined_ratios) if joined_ratios else None,
  383|         },
  384|         "volume_spike_raw_counts": dict(spike_vals),
  385|         "volume_participation": dict(
  386|             Counter(str(r["volume_participation"]) for r in rows)
  387|         ),
  388|         "crt_wire": dict(Counter(str(r["crt_wire"]) for r in rows)),
  389|         "crt_wire_gate": dict(Counter(str(r["crt_wire_gate"]) for r in rows)),
  390|         "sweep_to_expansion_skips_excluded": skip_sweep_to_expansion,
  391|         "explicitly_excluded": list(EXPLICITLY_EXCLUDED),
  392|         "legal_disp_predecessors": sorted(LEGAL_DISP_PREDECESSORS),
  393|         "coincidence_declared_columns": {
  394|             "authority": "CH-PSTRUCT-05",
  395|             "economic_claims_allowed": False,
  396|             "classes_minted": False,
  397|             "direction_x_volume_participation": _coincidence(
  398|                 rows, "direction", "volume_participation"
  399|             ),
  400|             "volume_participation_x_continuation_successor": _coincidence(
  401|                 rows, "volume_participation", "continuation_successor"
  402|             ),
  403|             "direction_x_continuation_successor": _coincidence(
  404|                 rows, "direction", "continuation_successor"
  405|             ),
  406|         },
  407|         "claims": "none",
  408|         "not": [
  409|             "six-axis fingerprint",
  410|             "ontology promotion",
  411|             "economic claim",
  412|             "P-VSTATE-02 score",
  413|         ],
  414|     }

### scripts.research.p_struct_01_displacement_evidence:_coincidence  (scripts/research/p_struct_01_displacement_evidence.py:337-342)
  337| def _coincidence(rows: list[dict[str, Any]], *keys: str) -> dict[str, int]:
  338|     """Counts of already-declared columns. Cells are not classes."""
  339|     counts: Counter[tuple[str, ...]] = Counter(
  340|         tuple(str(r[k]) for k in keys) for r in rows
  341|     )
  342|     return {"|".join(k): int(n) for k, n in sorted(counts.items())}

### scripts.research.p_struct_01_displacement_evidence:write_outputs  (scripts/research/p_struct_01_displacement_evidence.py:417-433)
  417| def write_outputs(
  418|     rows: list[dict[str, Any]],
  419|     rollup: dict[str, Any],
  420|     out_dir: Path,
  421| ) -> tuple[Path, Path]:
  422|     out_dir.mkdir(parents=True, exist_ok=True)
  423|     rows_path = out_dir / "rows.jsonl"
  424|     rollup_path = out_dir / "rollup.json"
  425|     with rows_path.open("w", encoding="utf-8", newline="\n") as fh:
  426|         for row in rows:
  427|             fh.write(json.dumps(row, separators=(",", ":")) + "\n")
  428|     rollup_path.write_text(
  429|         json.dumps(rollup, indent=2) + "\n",
  430|         encoding="utf-8",
  431|         newline="\n",
  432|     )
  433|     return rows_path, rollup_path

### scripts.research.p_struct_01_displacement_evidence:render_observation  (scripts/research/p_struct_01_displacement_evidence.py:436-474)
  436| def render_observation(rollup: dict[str, Any], *, events_path: Path) -> str:
  437|     """Observation prose. Interprets counts. Does not mint a class."""
  438|     n = rollup["n"]
  439|     dirs = rollup["direction"]
  440|     ages = rollup["age_since_sweep_bars"]
  441|     succ = rollup["continuation_successor"]
  442|     join = rollup["volume_join_status"]
  443|     lines = [
  444|         "# P-STRUCT-01 first observation",
  445|         "",
  446|         "> Evidence table only. Not a fingerprint. Not a finding. Not G001.",
  447|         "> `UNKNOWN_N` is still `UNKNOWN_N` after these counts.",
  448|         "",
  449|         f"- Source: `{events_path.as_posix()}`",
  450|         f"- Population n = **{n}** CRT `DISPLACEMENT` transitions",
  451|         f"- Direction (SWEEP-event join): {dirs}",
  452|         f"- Predecessor: {rollup['predecessor_state']}",
  453|         f"- `after_sweep=true`: {rollup['after_sweep_true']} / {n}",
  454|         f"- Age since sweep (bars, numeric only): min={ages['min']} max={ages['max']}",
  455|         f"- Age class: {rollup['age_since_sweep_class']}  (must be UNKNOWN_N)",
  456|         f"- Continuation successor: {succ}",
  457|         f"- Continuation class: {rollup['continuation_age_class']}",
  458|         f"- Volume join: {join}",
  459|         f"- FM-062 volume_ratio numeric: {rollup.get('volume_ratio_numeric')}",
  460|         f"- FM-063 volume_spike raw counts (not high_volume): "
  461|         f"{rollup.get('volume_spike_raw_counts')}",
  462|         f"- SEM-013 volume_participation (identity of FM-063): "
  463|         f"{rollup.get('volume_participation')}",
  464|         f"- CH-PSTRUCT-05 coincidence (declared columns only): "
  465|         f"{rollup.get('coincidence_declared_columns')}",
  466|         f"- `SWEEP→EXPANSION` skips excluded from the table: "
  467|         f"{rollup['sweep_to_expansion_skips_excluded']}",
  468|         "",
  469|         "An interpreter may say the modal bar-age is common. It may not say",
  470|         "that age is a defining displacement class. FM-062/063 stay numeric",
  471|         "or absent; they are not `high_volume`. A join does not mint a class.",
  472|         "",
  473|     ]
  474|     return "\n".join(lines)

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


============================== PACKET D-0500 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0500 (tier D) - root scripts.research.p_struct_01_displacement_evidence:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_jsonl -> official_volume_by_ts -> _norm_ts -> write_volume_join_jsonl -> load_volume_join -> extract_rows -> _episode_successor
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.p_struct_01_displacement_evidence:main  (scripts/research/p_struct_01_displacement_evidence.py:477-533)
  477| def main(argv: list[str] | None = None) -> int:
  478|     ap = argparse.ArgumentParser(
  479|         description="P-STRUCT-01 CRT DISPLACEMENT evidence table (no fingerprint)."
  480|     )
  481|     ap.add_argument("--events", type=Path, default=DEFAULT_EVENTS)
  482|     ap.add_argument("--out-dir", type=Path, default=ROOT / "results" / "p_struct_01")
  483|     ap.add_argument(
  484|         "--volume-jsonl",
  485|         type=Path,
  486|         default=None,
  487|         help="Pre-emitted official FM-062/063 values. Never computed here.",
  488|     )
  489|     ap.add_argument(
  490|         "--join-official-pipeline",
  491|         action="store_true",
  492|         help="Join FM-062/063 from FeaturePipeline.run() on --csv. No local formula.",
  493|     )
  494|     ap.add_argument(
  495|         "--csv",
  496|         type=Path,
  497|         default=DEFAULT_CSV,
  498|         help="OHLCV used only with --join-official-pipeline (default: 2-year MT5 file).",
  499|     )
  500|     ap.add_argument(
  501|         "--observation",
  502|         type=Path,
  503|         default=None,
  504|         help="Optional markdown observation path (reports/...).",
  505|     )
  506|     args = ap.parse_args(argv)
  507| 
  508|     if not args.events.is_file():
  509|         raise SystemExit(f"events file missing: {args.events}")
  510|     if args.join_official_pipeline and args.volume_jsonl is not None:
  511|         raise SystemExit("use either --join-official-pipeline or --volume-jsonl, not both")
  512| 
  513|     events = load_jsonl(args.events)
  514|     if args.join_official_pipeline:
  515|         volume_by_ts = official_volume_by_ts(args.csv)
  516|         write_volume_join_jsonl(
  517|             volume_by_ts, args.out_dir / "official_volume_join.jsonl"
  518|         )
  519|     else:
  520|         volume_by_ts = load_volume_join(args.volume_jsonl)
  521|     rows, rollup = extract_rows(events, volume_by_ts=volume_by_ts)
  522|     rows_path, rollup_path = write_outputs(rows, rollup, args.out_dir)
  523|     print(f"rows {len(rows)} -> {rows_path}")
  524|     print(f"rollup -> {rollup_path}")
  525|     if args.observation is not None:
  526|         args.observation.parent.mkdir(parents=True, exist_ok=True)
  527|         args.observation.write_text(
  528|             render_observation(rollup, events_path=args.events),
  529|             encoding="utf-8",
  530|             newline="\n",
  531|         )
  532|         print(f"observation -> {args.observation}")
  533|     return 0

### scripts.research.p_struct_01_displacement_evidence:load_jsonl  (scripts/research/p_struct_01_displacement_evidence.py:123-131)
  123| def load_jsonl(path: Path) -> list[dict[str, Any]]:
  124|     out: list[dict[str, Any]] = []
  125|     with path.open(encoding="utf-8") as fh:
  126|         for line in fh:
  127|             line = line.strip()
  128|             if not line:
  129|                 continue
  130|             out.append(json.loads(line))
  131|     return out

### scripts.research.p_struct_01_displacement_evidence:official_volume_by_ts  (scripts/research/p_struct_01_displacement_evidence.py:144-168)
  144| def official_volume_by_ts(csv_path: Path) -> dict[str, dict[str, Any]]:
  145|     """FM-062/063 from FeaturePipeline.run() only. No local volume formula."""
  146|     import pandas as pd
  147|     from features.feature_pipeline import FeaturePipeline
  148| 
  149|     if not csv_path.is_file():
  150|         raise SystemExit(f"official-pipeline CSV missing: {csv_path}")
  151|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  152|     df = _corpus_load(csv_path, sequence_check=False).frame()
  153|     enriched, _vectors = FeaturePipeline(df).run()
  154|     missing = [c for c in ("timestamp", "volume_ratio", "volume_spike") if c not in enriched.columns]
  155|     if missing:
  156|         raise SystemExit(
  157|             f"FeaturePipeline did not emit {missing} — refuse local substitute"
  158|         )
  159|     out: dict[str, dict[str, Any]] = {}
  160|     for rec in enriched[["timestamp", "volume_ratio", "volume_spike"]].to_dict("records"):
  161|         ratio = rec["volume_ratio"]
  162|         spike = rec["volume_spike"]
  163|         out[_norm_ts(rec["timestamp"])] = {
  164|             "timestamp": _norm_ts(rec["timestamp"]),
  165|             "volume_ratio": None if ratio != ratio else float(ratio),
  166|             "volume_spike": None if spike != spike else int(spike),
  167|         }
  168|     return out

### scripts.research.p_struct_01_displacement_evidence:_norm_ts  (scripts/research/p_struct_01_displacement_evidence.py:114-120)
  114| def _norm_ts(ts: object) -> str:
  115|     if ts is None:
  116|         raise ValueError("timestamp is required (join is never by candle_index)")
  117|     s = str(ts).replace("T", " ").replace("Z", "")
  118|     if "." in s:
  119|         s = s.split(".", 1)[0]
  120|     return s[:19]

### scripts.research.p_struct_01_displacement_evidence:write_volume_join_jsonl  (scripts/research/p_struct_01_displacement_evidence.py:171-176)
  171| def write_volume_join_jsonl(by_ts: dict[str, dict[str, Any]], path: Path) -> Path:
  172|     path.parent.mkdir(parents=True, exist_ok=True)
  173|     with path.open("w", encoding="utf-8", newline="\n") as fh:
  174|         for ts in sorted(by_ts):
  175|             fh.write(json.dumps(by_ts[ts], separators=(",", ":")) + "\n")
  176|     return path

### scripts.research.p_struct_01_displacement_evidence:load_volume_join  (scripts/research/p_struct_01_displacement_evidence.py:134-141)
  134| def load_volume_join(path: Path | None) -> dict[str, dict[str, Any]] | None:
  135|     """Official FM-062/063 values only. Never compute volume / SMA here."""
  136|     if path is None:
  137|         return None
  138|     by_ts: dict[str, dict[str, Any]] = {}
  139|     for rec in load_jsonl(path):
  140|         by_ts[_norm_ts(rec["timestamp"])] = rec
  141|     return by_ts

### scripts.research.p_struct_01_displacement_evidence:extract_rows  (scripts/research/p_struct_01_displacement_evidence.py:225-334)
  225| def extract_rows(
  226|     events: list[dict[str, Any]],
  227|     volume_by_ts: dict[str, dict[str, Any]] | None = None,
  228| ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
  229|     transitions = [e for e in events if e.get("event") == "STATE_TRANSITION"]
  230|     sweep_dir_by_ts: dict[str, str] = {}
  231|     for ev in events:
  232|         if ev.get("event") != "SWEEP":
  233|             continue
  234|         direction = ev.get("direction")
  235|         if direction in ("LONG", "SHORT"):
  236|             sweep_dir_by_ts[_norm_ts(ev["timestamp"])] = direction
  237| 
  238|     sweep_entries = [e for e in transitions if e.get("state_to") == "SWEEP"]
  239|     skip_sweep_to_expansion = sum(
  240|         1
  241|         for e in transitions
  242|         if e.get("state_from") == "SWEEP" and e.get("state_to") == "EXPANSION"
  243|     )
  244| 
  245|     rows: list[dict[str, Any]] = []
  246|     for ev_i, ev in enumerate(events):
  247|         if ev.get("event") != "STATE_TRANSITION" or ev.get("state_to") != ENGINE_STATE:
  248|             continue
  249|         predecessor = ev.get("state_from")
  250|         if predecessor not in LEGAL_DISP_PREDECESSORS:
  251|             raise IllegalPredecessor(
  252|                 f"ILLEGAL_PREDECESSOR: {predecessor} -> {ENGINE_STATE} "
  253|                 f"at {ev.get('timestamp')} (not after_range; not a class)"
  254|             )
  255|         disp_idx = ev.get("candle_index")
  256|         if disp_idx is None:
  257|             raise SystemExit(f"DISPLACEMENT missing candle_index at {ev.get('timestamp')}")
  258| 
  259|         pred_sweep = None
  260|         for entry in sweep_entries:
  261|             idx = entry.get("candle_index")
  262|             if idx is None:
  263|                 continue
  264|             if idx <= disp_idx:
  265|                 pred_sweep = entry
  266|             else:
  267|                 break
  268|         if pred_sweep is None:
  269|             raise SystemExit(
  270|                 f"missing predecessor SWEEP entry for DISPLACEMENT at {ev.get('timestamp')}"
  271|             )
  272| 
  273|         age = int(disp_idx) - int(pred_sweep["candle_index"])
  274|         sweep_ts = _norm_ts(pred_sweep["timestamp"])
  275|         direction = sweep_dir_by_ts.get(sweep_ts)
  276|         direction_source = "SWEEP_EVENT" if direction is not None else "UNJOINED"
  277| 
  278|         successor_to, continuation_age = _episode_successor(events, ev_i, int(disp_idx))
  279| 
  280|         ts = _norm_ts(ev["timestamp"])
  281|         volume_ratio = None
  282|         volume_spike = None
  283|         if volume_by_ts is None:
  284|             volume_join_status = "NOT_JOINED"
  285|         elif ts not in volume_by_ts:
  286|             volume_join_status = "MISSING_AT_TIMESTAMP"
  287|         else:
  288|             vol = volume_by_ts[ts]
  289|             volume_ratio = vol.get("volume_ratio")
  290|             volume_spike = vol.get("volume_spike")
  291|             volume_join_status = "JOINED"
  292| 
  293|         if volume_join_status == "JOINED" and volume_spike is not None:
  294|             try:
  295|                 spike_i = int(volume_spike)
  296|             except (TypeError, ValueError):
  297|                 raise SystemExit(f"FM-063 volume_spike not int-like at {ts}: {volume_spike!r}")
  298|             if spike_i not in FM063_PARTICIPATION:
  299|                 raise SystemExit(
  300|                     f"FM-063 volume_spike={spike_i} is not an official 0/1 state at {ts}"
  301|                 )
  302|             volume_participation = FM063_PARTICIPATION[spike_i]
  303|         else:
  304|             volume_participation = "UNJOINED"
  305| 
  306|         if volume_participation in FM063_PARTICIPATION.values():
  307|             crt_wire = f"{CRT_WIRE_STATE}:{volume_participation}:{CRT_WIRE_MODE}"
  308|         else:
  309|             crt_wire = "UNJOINED"
  310| 
  311|         row = {
  312|             "timestamp": ts,
  313|             "engine_state": ENGINE_STATE,
  314|             "direction": direction,
  315|             "direction_source": direction_source,
  316|             "predecessor_state": predecessor,
  317|             "after_sweep": predecessor == "SWEEP",
  318|             "age_since_sweep_bars": age,
  319|             "age_since_sweep_class": UNKNOWN_N,
  320|             "continuation_successor": successor_to,
  321|             "continuation_age_bars": continuation_age,
  322|             "continuation_age_class": UNKNOWN_N if successor_to == "EXPANSION" else ABSENT,
  323|             "volume_ratio": volume_ratio,
  324|             "volume_spike": volume_spike,
  325|             "volume_join_status": volume_join_status,
  326|             "volume_participation": volume_participation,
  327|             "crt_wire": crt_wire,
  328|             "crt_wire_gate": CRT_WIRE_GATE,
  329|         }
  330|         _assert_row_legal(row)
  331|         rows.append(row)
  332| 
  333|     rollup = _rollup(rows, skip_sweep_to_expansion=skip_sweep_to_expansion)
  334|     return rows, rollup

### scripts.research.p_struct_01_displacement_evidence:_episode_successor  (scripts/research/p_struct_01_displacement_evidence.py:199-222)
  199| def _episode_successor(
  200|     events: list[dict[str, Any]],
  201|     disp_event_index: int,
  202|     disp_idx: int,
  203| ) -> tuple[str, int | None]:
  204|     """Leave-event of THIS displacement only.
  205| 
  206|     A later episode's DISPLACEMENT→EXPANSION must not be stolen. RESET
  207|     from DISPLACEMENT is the common leave (dest RANGE); it is not EXPANSION.
  208|     """
  209|     for later in events[disp_event_index + 1 :]:
  210|         kind = later.get("event")
  211|         later_from = later.get("state_from")
  212|         later_to = later.get("state_to")
  213|         later_idx = later.get("candle_index")
  214|         if kind == "STATE_TRANSITION" and later_to == ENGINE_STATE:
  215|             return "NONE", None
  216|         if kind == "STATE_TRANSITION" and later_from == ENGINE_STATE:
  217|             if later_to == "EXPANSION" and later_idx is not None:
  218|                 return "EXPANSION", int(later_idx) - disp_idx
  219|             return later_to or "NONE", None
  220|         if kind == "RESET" and later_from == ENGINE_STATE:
  221|             return "RANGE", None
  222|     return "NONE", None
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.p_struct_01_displacement_evidence:write_outputs  scripts/research/p_struct_01_displacement_evidence.py:417  `def write_outputs(`
- scripts.research.p_struct_01_displacement_evidence:render_observation  scripts/research/p_struct_01_displacement_evidence.py:436  `def render_observation(rollup: dict[str, Any], *, events_path: Path) -> str:`  - Observation prose. Interprets counts. Does not mint a class.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- scripts.research.p_struct_01_displacement_evidence:_assert_row_legal  scripts/research/p_struct_01_displacement_evidence.py:179  `def _assert_row_legal(row: dict[str, Any]) -> None:`
- scripts.research.p_struct_01_displacement_evidence:_rollup  scripts/research/p_struct_01_displacement_evidence.py:345  `def _rollup(rows: list[dict[str, Any]], *, skip_sweep_to_expansion: int) -> dict[str, Any]:`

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


============================== PACKET D-0502 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0502 (tier D) - root scripts.research.parent_crt_pivotality_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_parser -> run -> _load_registry_config -> compare_configs -> _behavioural_diff -> verify_corpus -> classify
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-089: The parent-CRT bias gate is REACHABLE and it FIRES, but it is DECISION-NEUTRAL on XAUUSD — arming it changes the recorded REASON on 4 of 19 

CODE (only these functions are under review; STUBS are context only)
### scripts.research.parent_crt_pivotality_probe:main  (scripts/research/parent_crt_pivotality_probe.py:346-383)
  346| def main(argv: list[str] | None = None) -> int:
  347|     args = build_parser().parse_args(argv)
  348|     inst = args.instrument.upper()
  349|     csv_path = args.csv or f"data/mt5/{inst}_M15.csv"
  350| 
  351|     res = run(inst, csv_path, args.gate_on_version, args.gate_off_version)
  352| 
  353|     print(f"instrument      : {inst}")
  354|     print(f"gate ON  config : {res['gate_on_version']}  "
  355|           f"(parent_crt.enabled={res['config_ab']['parent_crt_enabled_on']})")
  356|     print(f"gate OFF config : {res['gate_off_version']}  "
  357|           f"(parent_crt.enabled={res['config_ab']['parent_crt_enabled_off']})")
  358|     print(f"A/B isolates one knob : {res['config_ab']['valid']}  "
  359|           f"(config_hash equal={res['config_ab']['config_hash_equal']})")
  360|     print()
  361|     print(f"VERDICT         : {res['verdict']}")
  362| 
  363|     if res["verdict"] != VERDICT_INVALID and "gate_fired" in res:
  364|         print(f"gate fired      : {res['gate_fired']}")
  365|         print(f"reasons changed : {res['reasons_changed']}")
  366|         print(f"outcomes changed: {res['outcomes_changed']}")
  367|         print(f"state seq equal : {res['state_sequence_equal']} "
  368|               f"({res['state_events']} events, sha {res['state_seq_sha256_on'][:16]})")
  369|         print(f"trades equal    : {res['trades_equal']}  {res['trades_on']}")
  370|         for d in res.get("reasons_changed_detail", []):
  371|             print(f"   {d['timestamp']}  OFF: {d['gate_off']!r}  ->  ON: {d['gate_on']!r}")
  372|     else:
  373|         print(f"reason          : {res.get('reason')}")
  374| 
  375|     if args.json_out:
  376|         out = Path(args.json_out)
  377|         out.parent.mkdir(parents=True, exist_ok=True)
  378|         out.write_text(json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  379|         print(f"\nwrote {out}")
  380| 
  381|     # Non-zero only when the comparison itself was invalid; a PIVOTAL or NEUTRAL verdict
  382|     # is a legitimate measurement outcome, not a failure.
  383|     return 2 if res["verdict"] == VERDICT_INVALID else 0

### scripts.research.parent_crt_pivotality_probe:build_parser  (scripts/research/parent_crt_pivotality_probe.py:334-343)
  334| def build_parser() -> argparse.ArgumentParser:
  335|     p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  336|     p.add_argument("--instrument", default="XAUUSD")
  337|     p.add_argument("--csv", default=None,
  338|                    help="base M15 corpus (default data/mt5/<INSTRUMENT>_M15.csv)")
  339|     p.add_argument("--gate-on-version", default=GATE_ON_VERSION)
  340|     p.add_argument("--gate-off-version", default=GATE_OFF_VERSION)
  341|     p.add_argument("--json", dest="json_out", default=None,
  342|                    help="also write the full result to this path")
  343|     return p

### scripts.research.parent_crt_pivotality_probe:run  (scripts/research/parent_crt_pivotality_probe.py:294-331)
  294| def run(instrument: str, csv_path: str, on_version: str, off_version: str) -> dict:
  295|     from charts.crt_overlay import run_spine_for_states
  296| 
  297|     cfg_on = _load_registry_config(on_version)
  298|     cfg_off = _load_registry_config(off_version)
  299|     ab = compare_configs(cfg_on, cfg_off)
  300| 
  301|     corpus = verify_corpus(csv_path) if instrument == "XAUUSD" else {"ok": True,
  302|                                                                     "expected": None,
  303|                                                                     "got": None}
  304|     result: dict = {
  305|         "probe": "parent_crt_pivotality",
  306|         "instrument": instrument,
  307|         "corpus_path": str(csv_path).replace("\\", "/"),
  308|         "gate_on_version": on_version,
  309|         "gate_off_version": off_version,
  310|         "config_ab": ab,
  311|         "corpus_identity": corpus,
  312|     }
  313| 
  314|     if not corpus["ok"]:
  315|         result["verdict"] = VERDICT_INVALID
  316|         result["reason"] = "corpus sha256 does not match the Phase-1 frozen candidate"
  317|         return result
  318|     if not ab["valid"]:
  319|         result["verdict"] = VERDICT_INVALID
  320|         result["reason"] = (
  321|             "the two configs differ in more than parent_crt.enabled; the A/B is "
  322|             "confounded and no pivotality verdict is meaningful"
  323|         )
  324|         return result
  325| 
  326|     ev_on = run_spine_for_states(instrument, csv_path, on_version)
  327|     ev_off = run_spine_for_states(instrument, csv_path, off_version)
  328|     result["events_gate_on"] = str(ev_on).replace("\\", "/")
  329|     result["events_gate_off"] = str(ev_off).replace("\\", "/")
  330|     result.update(classify(load_profile(ev_on), load_profile(ev_off)))
  331|     return result

### scripts.research.parent_crt_pivotality_probe:compare_configs  (scripts/research/parent_crt_pivotality_probe.py:156-186)
  156| def compare_configs(cfg_on: dict, cfg_off: dict) -> dict:
  157|     """Confirm the two configs isolate `parent_crt.enabled` BEHAVIOURALLY.
  158| 
  159|     Without this the comparison is confounded: a future edit to either config would
  160|     silently turn this probe into a diff of two unrelated objects while still printing a
  161|     confident verdict.
  162|     """
  163|     pa, pb = cfg_on.get("params", {}), cfg_off.get("params", {})
  164|     params_diff = sorted(k for k in set(pa) | set(pb) if pa.get(k) != pb.get(k))
  165| 
  166|     hash_on, hash_off = cfg_on.get("config_hash"), cfg_off.get("config_hash")
  167|     enabled_on = (cfg_on.get("parent_crt") or {}).get("enabled")
  168|     enabled_off = (cfg_off.get("parent_crt") or {}).get("enabled")
  169|     behavioural = _behavioural_diff(cfg_on, cfg_off)
  170| 
  171|     valid = (
  172|         not params_diff
  173|         and hash_on == hash_off
  174|         and not behavioural
  175|         and enabled_on is True and enabled_off is False
  176|     )
  177|     return {
  178|         "valid": valid,
  179|         "params_diff": params_diff,
  180|         "config_hash_equal": hash_on == hash_off,
  181|         "config_hash": hash_on,
  182|         "unexplained_behavioural_diffs": behavioural,
  183|         "adjudicated_inert": sorted(_ADJUDICATED_INERT),
  184|         "parent_crt_enabled_on": enabled_on,
  185|         "parent_crt_enabled_off": enabled_off,
  186|     }

### scripts.research.parent_crt_pivotality_probe:_behavioural_diff  (scripts/research/parent_crt_pivotality_probe.py:121-153)
  121| def _behavioural_diff(cfg_on, cfg_off, prefix: str = "") -> list[str]:
  122|     """Recursively collect differences that are not metadata, docs, or adjudicated inert.
  123| 
  124|     Recursion matters: `rr_model.confidence_gate` differs only in a nested `note` string,
  125|     which a one-level comparison reports as a whole differing section.
  126|     """
  127|     out: list[str] = []
  128|     keys = sorted(set(cfg_on) | set(cfg_off))
  129|     for key in keys:
  130|         path = f"{prefix}{key}"
  131|         if key.startswith("_comment") or key in _DOC_SUBKEYS:
  132|             continue
  133|         if not prefix and (key in _METADATA_KEYS or key == "parent_crt"):
  134|             continue
  135| 
  136|         a = cfg_on.get(key, _MISSING)
  137|         b = cfg_off.get(key, _MISSING)
  138|         if a is _MISSING and b is _MISSING:
  139|             continue
  140|         if a == b:
  141|             continue
  142| 
  143|         adj = _ADJUDICATED_INERT.get(path)
  144|         if adj is not None and a == adj[0] and b is adj[1]:
  145|             continue
  146|         if adj is not None and a == adj[0] and b == adj[1]:
  147|             continue
  148| 
  149|         if isinstance(a, dict) and isinstance(b, dict):
  150|             out.extend(_behavioural_diff(a, b, prefix=f"{path}."))
  151|         else:
  152|             out.append(path)
  153|     return out

### scripts.research.parent_crt_pivotality_probe:verify_corpus  (scripts/research/parent_crt_pivotality_probe.py:190-198)
  190| def verify_corpus(csv_path: str | Path) -> dict:
  191|     """Fail closed unless the corpus is the Phase-1 frozen candidate."""
  192|     from data_ingestion.corpus_store import load as corpus_load
  193|     from data_ingestion.xauusd_phase1_candidate import PHASE1_SHA256
  194| 
  195|     corpus = corpus_load(csv_path, "XAUUSD", sequence_check=False)   # CH-corpus-ssot
  196|     got = corpus.sha256
  197|     return {"ok": got == PHASE1_SHA256, "expected": PHASE1_SHA256, "got": got,
  198|             "dataset_id": corpus.dataset_id}

### scripts.research.parent_crt_pivotality_probe:classify  (scripts/research/parent_crt_pivotality_probe.py:235-283)
  235| def classify(prof_on: dict, prof_off: dict) -> dict:
  236|     """Compare two profiles and name what changed."""
  237|     rej_on, rej_off = prof_on["rejections"], prof_off["rejections"]
  238|     ts_on, ts_off = set(rej_on), set(rej_off)
  239| 
  240|     only_on = sorted(ts_on - ts_off)
  241|     only_off = sorted(ts_off - ts_on)
  242|     reasons_changed = sorted(t for t in (ts_on & ts_off) if rej_on[t] != rej_off[t])
  243| 
  244|     gate_fired = sorted(t for t, r in rej_on.items() if PARENT_BIAS_MARKER in r)
  245|     seq_equal = prof_on["state_seq_sha256"] == prof_off["state_seq_sha256"]
  246|     trades_equal = prof_on["trades"] == prof_off["trades"]
  247| 
  248|     # An OUTCOME difference is any of: a different state sequence, a rejection that
  249|     # exists in one arm only, or a different trade tally. A changed REASON on a rejection
  250|     # that both arms make is NOT an outcome difference — the candidate died either way.
  251|     outcomes_changed = (
  252|         (0 if seq_equal else 1) + len(only_on) + len(only_off) + (0 if trades_equal else 1)
  253|     )
  254| 
  255|     if not gate_fired:
  256|         verdict = VERDICT_VACUOUS
  257|     elif outcomes_changed:
  258|         verdict = VERDICT_PIVOTAL
  259|     else:
  260|         verdict = VERDICT_NEUTRAL
  261| 
  262|     return {
  263|         "verdict": verdict,
  264|         "gate_fired": len(gate_fired),
  265|         "gate_fired_at": gate_fired,
  266|         "reasons_changed": len(reasons_changed),
  267|         "reasons_changed_detail": [
  268|             {"timestamp": t, "gate_off": rej_off[t], "gate_on": rej_on[t]}
  269|             for t in reasons_changed
  270|         ],
  271|         "outcomes_changed": outcomes_changed,
  272|         "state_sequence_equal": seq_equal,
  273|         "state_seq_sha256_on": prof_on["state_seq_sha256"],
  274|         "state_seq_sha256_off": prof_off["state_seq_sha256"],
  275|         "state_events": prof_on["state_events"],
  276|         "trades_equal": trades_equal,
  277|         "trades_on": prof_on["trades"],
  278|         "trades_off": prof_off["trades"],
  279|         "rejections_total_on": len(rej_on),
  280|         "rejections_total_off": len(rej_off),
  281|         "rejections_only_in_gate_on": only_on,
  282|         "rejections_only_in_gate_off": only_off,
  283|     }
STUBS (callees outside this flow - signature + first docstring line only)
- charts.crt_overlay:run_spine_for_states  src/charts/crt_overlay.py:206  `def run_spine_for_states(`  - Run the real spine under `version` (default ACTIVE_VERSION); return events path.
- scripts.research.parent_crt_pivotality_probe:load_profile  scripts/research/parent_crt_pivotality_probe.py:202  `def load_profile(events_path: str | Path) -> dict:`  - Reduce one run's event stream to the surfaces a decision could differ on.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
TRIVIAL (omitted, <= 4 lines): _load_registry_config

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


============================== PACKET D-0504 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0504 (tier D) - root scripts.research.parity_v5:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _layer_trace_paths -> _surface_oracle [i] -> _install_cost_calibration
- Called from: scripts.research.parity_v5:_surface_layer_trace, scripts.research.parity_v5:run_window

CODE (only these functions are under review; STUBS are context only)
### scripts.research.parity_v5:_surface_oracle  (scripts/research/parity_v5.py:500-588)
  500| def _surface_oracle(root_a: Path, root_b: Path, corpus_rel: str,
  501|                     trace_a: Path, trace_b: Path) -> dict:
  502|     py = sys.executable
  503|     outs = {}
  504|     for name, root, trace in (
  505|         ("a", root_a, trace_a), ("b", root_b, trace_b),
  506|     ):
  507|         matrix_dir = root / "results" / "bar_matrix"
  508|         label_dir = root / "results" / "oracle_labels"
  509|         matrix_dir.mkdir(parents=True, exist_ok=True)
  510|         label_dir.mkdir(parents=True, exist_ok=True)
  511|         lt_id = None
  512|         if trace.exists():
  513|             first = _load_jsonl(trace)
  514|             if first:
  515|                 lt_id = first[0].get("run_id")
  516|         cmd = [
  517|             py, str(_ARM_REPO[root] / "scripts" / "research" / "build_bar_matrix.py"),
  518|             "--instrument", INSTRUMENT, "--timeframe", "M15",
  519|             "--csv", str(root / corpus_rel),
  520|             "--out-dir", str(matrix_dir),
  521|         ]
  522|         if lt_id:
  523|             cmd += ["--lt-id", lt_id, "--layer-trace-path", str(trace)]
  524|         else:
  525|             cmd.append("--no-trace-join")
  526|         _run(cmd, root, f"bar_matrix {name}")
  527|         _install_cost_calibration(root)
  528|         _run([
  529|             py, "-m", "research.oracle.labeler",
  530|             "--instrument", INSTRUMENT, "--timeframe", "M15",
  531|             "--matrix-dir", str(matrix_dir),
  532|             "--out-dir", str(label_dir),
  533|         ], root, f"labeler {name}")
  534|         outs[name] = label_dir
  535|     labels_a = outs["a"] / "labels.csv"
  536|     labels_b = outs["b"] / "labels.csv"
  537|     byte_equal = labels_a.read_bytes() == labels_b.read_bytes()
  538|     ra = _csv_rows(labels_a)
  539|     rb = _csv_rows(labels_b)
  540|     diffs: list = []
  541|     if not byte_equal:
  542|         if len(ra) != len(rb):
  543|             diffs.append({"path": "labels.len", "a": len(ra), "b": len(rb)})
  544|         else:
  545|             cols = sorted(set(ra[0]) | set(rb[0])) if ra else []
  546|             for i, (xa, xb) in enumerate(zip(ra, rb)):
  547|                 for col in cols:
  548|                     if col in ORACLE_IGNORE:
  549|                         continue
  550|                     if xa.get(col) != xb.get(col):
  551|                         diffs.append({
  552|                             "path": f"labels[{i}].{col}",
  553|                             "a": xa.get(col), "b": xb.get(col),
  554|                         })
  555|                         if len(diffs) >= 5:
  556|                             break
  557|                 if len(diffs) >= 5:
  558|                     break
  559|     man_a = json.loads((outs["a"] / "manifest.json").read_text(encoding="utf-8"))
  560|     man_b = json.loads((outs["b"] / "manifest.json").read_text(encoding="utf-8"))
  561|     man_diffs: list = []
  562|     declared: list = []
  563|     _deep_diffs(man_a, man_b, "manifest", man_diffs, ignore=ORACLE_IGNORE, declared=declared)
  564|     diffs.extend(man_diffs)
  565|     ignored_obs = []
  566| 
  567|     def _find(obj, key, acc):
  568|         if isinstance(obj, dict):
  569|             if key in obj:
  570|                 acc.append(obj[key])
  571|             for v in obj.values():
  572|                 _find(v, key, acc)
  573|         elif isinstance(obj, list):
  574|             for v in obj:
  575|                 _find(v, key, acc)
  576|     for key in ("artifact_path", "trace_source_path", "build_seconds", "elapsed_seconds", "lt_id"):
  577|         fa, fb = [], []
  578|         _find(man_a, key, fa)
  579|         _find(man_b, key, fb)
  580|         if fa != fb:
  581|             ignored_obs.append({"field": f"manifest.{key}", "a": fa[:2], "b": fb[:2]})
  582|     extra = {"labels_csv_byte_equal": byte_equal, "ignored_observations": ignored_obs}
  583|     if declared:
  584|         extra["declared_differences"] = _public_declared(declared)
  585|     return _verdict(
  586|         "oracle_labels", outs["a"], outs["b"], len(ra), len(rb), diffs[:5], extra,
  587|         ignored=ORACLE_IGNORE,
  588|     )

### scripts.research.parity_v5:_install_cost_calibration  (scripts/research/parity_v5.py:483-497)
  483| def _install_cost_calibration(root: Path) -> None:
  484|     """Copy the SEM-015 calibration tree into this arm.
  485| 
  486|     labeler.py:413-418 globs ``<root>/results/research/xauusd_mt5_cost_calibration/*manifest_LATEST.json``.
  487|     ``_ROOT`` there is the module repo (labeler.py:66). The arm's ``src`` junction
  488|     resolves back to the worktree, so the worktree copy is what the glob hits.
  489|     Each arm still receives its own copy, as specified.
  490|     """
  491|     src = REPO / "results" / "research" / "xauusd_mt5_cost_calibration"
  492|     dst = root / "results" / "research" / "xauusd_mt5_cost_calibration"
  493|     if not src.is_dir():
  494|         raise RuntimeError(f"cost calibration dir missing: {src}")
  495|     dst.parent.mkdir(parents=True, exist_ok=True)
  496|     shutil.copytree(src, dst, dirs_exist_ok=True)
  497|     print(f"cost calibration -> {dst}", flush=True)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.parity_v5:_load_jsonl  scripts/research/parity_v5.py:213  `def _load_jsonl(path: Path) -> list:`
- scripts.research.parity_v5:_run  scripts/research/parity_v5.py:145  `def _run(cmd: list[str], cwd: Path, label: str) -> subprocess.CompletedProcess:`
- scripts.research.parity_v5:_csv_rows  scripts/research/parity_v5.py:253  `def _csv_rows(path: Path) -> list[dict]:`
- scripts.research.parity_v5:_deep_diffs  scripts/research/parity_v5.py:179  `def _deep_diffs(a, b, path: str, out: list, limit: int = 5,`
- scripts.research.parity_v5:_public_declared  scripts/research/parity_v5.py:223  `def _public_declared(declared: list) -> list:`
- scripts.research.parity_v5:_verdict  scripts/research/parity_v5.py:231  `def _verdict(surface: str, path_a, path_b, n_a: int, n_b: int,`
TRIVIAL (omitted, <= 4 lines): _layer_trace_paths

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_find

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


============================== PACKET D-0505 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0505 (tier D) - root scripts.research.parity_v5:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_window -> _check_corpus -> _sha256 -> _row_count -> _surface_ledger -> _csv_rows -> _declare_hash
- Called from: scripts.research.parity_v5:_deep_diffs, scripts.research.parity_v5:_surface_layer_trace, scripts.research.parity_v5:_surface_oracle, scripts.research.parity_v5:_surface_resolver

CODE (only these functions are under review; STUBS are context only)
### scripts.research.parity_v5:main  (scripts/research/parity_v5.py:635-666)
  635| def main() -> int:
  636|     global ARM_A, ARM_B
  637|     # Windows redirected stdout defaults to cp1252 and dies on the child tools' non-ASCII output.
  638|     sys.stdout.reconfigure(encoding="utf-8", errors="replace")
  639|     sys.stderr.reconfigure(encoding="utf-8", errors="replace")
  640|     print(f"self-check runtime.backtest_v2={_bt_mod.__file__}", flush=True)
  641|     if REPO.resolve() not in Path(_bt_mod.__file__).resolve().parents:
  642|         raise SystemExit(f"PYTHONPATH is not this worktree: {_bt_mod.__file__}")
  643|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  644|     ap.add_argument("--window", required=True, choices=sorted(WINDOWS))
  645|     ap.add_argument("--arm-a", default=ARM_A, help="config version for arm A")
  646|     ap.add_argument("--arm-b", default=ARM_B, help="config version for arm B")
  647|     ap.add_argument("--code-b", default=None,
  648|                     help="code tree (worktree root) arm B runs from; default this repo")
  649|     ap.add_argument("--label", default="v5", help="results/parity_v5/<label>_<window>")
  650|     args = ap.parse_args()
  651| 
  652|     ARM_A, ARM_B = args.arm_a, args.arm_b
  653|     code_b = Path(args.code_b).resolve() if args.code_b else REPO
  654|     if not (code_b / "src" / "runtime" / "backtest_v2.py").exists():
  655|         raise SystemExit(f"--code-b is not a code tree: {code_b}")
  656|     if code_b != REPO.resolve():
  657|         # Two code trees: each arm stamps its own tree path and git sha into provenance
  658|         # fields. Those are environment identity, not behaviour; ignore them (listed in
  659|         # verdict.json as ignored_fields). Decision rows are still compared in full.
  660|         IGNORE_KEYS.update(CODE_TREE_PROVENANCE)
  661|         ORACLE_IGNORE.update(CODE_TREE_PROVENANCE | {"source"})
  662|     try:
  663|         return run_window(args.window, code_b, args.label)
  664|     except Exception as exc:  # noqa: BLE001 — surface the arm failure and stop
  665|         print(f"ERROR: {exc}", flush=True)
  666|         return 1

### scripts.research.parity_v5:run_window  (scripts/research/parity_v5.py:591-632)
  591| def run_window(window: str, code_b: Path, label: str) -> int:
  592|     corpus_rel = _check_corpus(window)
  593|     scratch = Path(tempfile.mkdtemp(prefix=f"parity_v5_{window}_"))
  594|     print(f"scratch {scratch}", flush=True)
  595|     print(f"arm A {ARM_A} code {REPO}; arm B {ARM_B} code {code_b}", flush=True)
  596|     root_a = build_config_root(REPO, scratch / "arm_a", ARM_A)
  597|     root_b = build_config_root(code_b, scratch / "arm_b", ARM_B)
  598|     _ARM_REPO[root_a] = REPO
  599|     _ARM_REPO[root_b] = code_b
  600|     print("backtest arm A", flush=True)
  601|     run_a = run_backtest(REPO, root_a, corpus_rel, INSTRUMENT, python=sys.executable)
  602|     print(f"  -> {run_a}", flush=True)
  603|     print("backtest arm B", flush=True)
  604|     run_b = run_backtest(code_b, root_b, corpus_rel, INSTRUMENT, python=sys.executable)
  605|     print(f"  -> {run_b}", flush=True)
  606| 
  607|     surfaces = _surface_ledger(run_a, run_b)
  608|     surfaces.append(_surface_resolver(root_a, root_b, corpus_rel))
  609|     surfaces.append(_surface_layer_trace(root_a, root_b))
  610|     surfaces.append(_surface_oracle(
  611|         root_a, root_b, corpus_rel,
  612|         _layer_trace_paths(root_a), _layer_trace_paths(root_b),
  613|     ))
  614| 
  615|     out_dir = REPO / "results" / "parity_v5" / (window if label == "v5" else f"{label}_{window}")
  616|     out_dir.mkdir(parents=True, exist_ok=True)
  617|     payload = {
  618|         "window": window,
  619|         "corpus": corpus_rel,
  620|         "arm_a": ARM_A,
  621|         "arm_b": ARM_B,
  622|         "code_a": str(REPO),
  623|         "code_b": str(code_b),
  624|         "scratch": str(scratch),
  625|         "surfaces": surfaces,
  626|     }
  627|     dest = out_dir / "verdict.json"
  628|     dest.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
  629|     print(f"wrote {dest}", flush=True)
  630|     failed = [s["surface"] for s in surfaces if s["verdict"] == "DIFFERS"]
  631|     print(f"verdict: {'PASS' if not failed else 'DIFFERS ' + ','.join(failed)}", flush=True)
  632|     return 0 if not failed else 2

### scripts.research.parity_v5:_check_corpus  (scripts/research/parity_v5.py:121-135)
  121| def _check_corpus(window: str) -> str:
  122|     spec = WINDOWS[window]
  123|     path = REPO / spec["csv"]
  124|     if not path.is_file():
  125|         raise SystemExit(f"BLOCKED: corpus missing: {path}")
  126|     digest = _sha256(path)
  127|     rows = _row_count(path)
  128|     print(f"corpus {path.name} sha256={digest} rows={rows}", flush=True)
  129|     if not digest.startswith(spec["sha_prefix"]) or rows != spec["rows"]:
  130|         raise SystemExit(
  131|             f"corpus {path.name} does not match the pinned identity "
  132|             f"(got {digest[:16]} rows={rows}, expected {spec['sha_prefix']} "
  133|             f"rows={spec['rows']})"
  134|         )
  135|     return spec["csv"]

### scripts.research.parity_v5:_sha256  (scripts/research/parity_v5.py:108-113)
  108| def _sha256(path: Path) -> str:
  109|     h = hashlib.sha256()
  110|     with path.open("rb") as fh:
  111|         for chunk in iter(lambda: fh.read(1 << 20), b""):
  112|             h.update(chunk)
  113|     return h.hexdigest()

### scripts.research.parity_v5:_surface_ledger  (scripts/research/parity_v5.py:258-341)
  258| def _surface_ledger(run_a: Path, run_b: Path) -> list[dict]:
  259|     """Surfaces 1 and 2. compare() is the reused gate; the dict is the report."""
  260|     print("\n== compare() events/telemetry/trades/summary ==", flush=True)
  261|     compare_ok = compare(
  262|         run_a, run_b, INSTRUMENT, f"{ARM_A} vs {ARM_B}",
  263|         expect_version_stamp_differs=True,
  264|     )
  265|     print(f"compare() returned {compare_ok}", flush=True)
  266| 
  267|     trades_a = run_a / f"{INSTRUMENT}_trades.csv"
  268|     trades_b = run_b / f"{INSTRUMENT}_trades.csv"
  269|     ra = _csv_rows(trades_a) if trades_a.exists() else []
  270|     rb = _csv_rows(trades_b) if trades_b.exists() else []
  271|     declared: list = []
  272|     trade_diffs: list = []
  273|     if len(ra) != len(rb):
  274|         trade_diffs.append({"path": "<row count>", "a": len(ra), "b": len(rb)})
  275|     else:
  276|         cols = sorted((set(ra[0]) | set(rb[0])) if ra else [])
  277|         for i, (xa, xb) in enumerate(zip(ra, rb)):
  278|             for col in cols:
  279|                 if col == "config_hash":
  280|                     _declare_hash(declared, f"trades[{i}].config_hash", xa.get(col), xb.get(col))
  281|                     continue
  282|                 if col in IGNORE_KEYS:
  283|                     continue
  284|                 if xa.get(col) != xb.get(col):
  285|                     trade_diffs.append({
  286|                         "path": f"row[{i}].{col}", "a": xa.get(col), "b": xb.get(col),
  287|                     })
  288|                     if len(trade_diffs) >= 5:
  289|                         break
  290|             if len(trade_diffs) >= 5:
  291|                 break
  292|     ledger = _verdict(
  293|         "trade_ledger", run_a, run_b, len(ra), len(rb), trade_diffs,
  294|         {"compare_returned": compare_ok},
  295|     )
  296|     if len(ra) == 0 and len(rb) == 0:
  297|         ledger["note"] = (
  298|             "0 trades on this window. The trade-ledger check proves nothing here."
  299|         )
  300| 
  301|     ev_a = _load_jsonl(run_a / f"{INSTRUMENT}_events.jsonl")
  302|     ev_b = _load_jsonl(run_b / f"{INSTRUMENT}_events.jsonl")
  303|     tel_a = _load_jsonl(run_a / f"{INSTRUMENT}_crt_telemetry.jsonl")
  304|     tel_b = _load_jsonl(run_b / f"{INSTRUMENT}_crt_telemetry.jsonl")
  305|     state_diffs: list = []
  306|     if len(ev_a) != len(ev_b):
  307|         state_diffs.append({"path": "events.len", "a": len(ev_a), "b": len(ev_b)})
  308|     else:
  309|         for i, (xa, xb) in enumerate(zip(ev_a, ev_b)):
  310|             _deep_diffs(xa, xb, f"events[{i}]", state_diffs, declared=declared)
  311|             if len(state_diffs) >= 5:
  312|                 break
  313|     if len(tel_a) != len(tel_b):
  314|         state_diffs.append({"path": "telemetry.len", "a": len(tel_a), "b": len(tel_b)})
  315|     else:
  316|         for i, (xa, xb) in enumerate(zip(tel_a, tel_b)):
  317|             before = len(state_diffs)
  318|             _deep_diffs(xa, xb, f"telemetry[{i}]", state_diffs, declared=declared)
  319|             if len(state_diffs) > before and len(state_diffs) >= 5:
  320|                 break
  321|     state = _verdict(
  322|         "engine_state", run_a, run_b, len(ev_a), len(ev_b), state_diffs[:5],
  323|         {"telemetry_rows_a": len(tel_a), "telemetry_rows_b": len(tel_b),
  324|          "compare_returned": compare_ok},
  325|     )
  326| 
  327|     sum_a = json.loads((run_a / f"{INSTRUMENT}_summary.json").read_text(encoding="utf-8"))
  328|     sum_b = json.loads((run_b / f"{INSTRUMENT}_summary.json").read_text(encoding="utf-8"))
  329|     sum_diffs: list = []
  330|     _deep_diffs(sum_a, sum_b, "summary", sum_diffs, declared=declared)
  331|     # summary is part of the trade-ledger surface. Fold any non-ignored summary
  332|     # diff into that surface so it cannot pass on trades alone.
  333|     # artifact_timestamp is in IGNORE_KEYS. config_hash is declared, not a diff.
  334|     if sum_diffs:
  335|         ledger["first_diffs"] = (ledger["first_diffs"] + sum_diffs)[:5]
  336|         ledger["verdict"] = "DIFFERS"
  337|         print(f"trade_ledger: summary added {len(sum_diffs)} diffs -> DIFFERS", flush=True)
  338|     if declared:
  339|         ledger["declared_differences"] = _public_declared(declared)
  340|         state["declared_differences"] = _public_declared(declared)
  341|     return [ledger, state]

### scripts.research.parity_v5:_declare_hash  (scripts/research/parity_v5.py:160-176)
  160| def _declare_hash(declared: list, path: str, a, b) -> None:
  161|     if a == b:
  162|         return
  163|     sig = (str(a), str(b))
  164|     for item in declared:
  165|         if item.get("_sig") == sig:
  166|             item["occurrences"] = item.get("occurrences", 1) + 1
  167|             return
  168|     declared.append({
  169|         "field": "config_hash",
  170|         "path": path,
  171|         "a": a,
  172|         "b": b,
  173|         "occurrences": 1,
  174|         "why": DECLARED_HASH_WHY,
  175|         "_sig": sig,
  176|     })
STUBS (callees outside this flow - signature + first docstring line only)
- utils.isolated_config_root:build_config_root  src/utils/isolated_config_root.py:75  `def build_config_root(`  - Create `root` as an isolated run root pinned to `version`.
- utils.isolated_config_root:run_backtest  src/utils/isolated_config_root.py:111  `def run_backtest(`  - Run `runtime.backtest_v2` inside `root`; return its result directory.
- scripts.research.parity_v5:_surface_resolver  scripts/research/parity_v5.py:344  `def _surface_resolver(root_a: Path, root_b: Path, corpus_rel: str) -> dict:`
- scripts.research.parity_v5:_surface_layer_trace  scripts/research/parity_v5.py:398  `def _surface_layer_trace(root_a: Path, root_b: Path) -> dict:`
- scripts.research.parity_v5:_surface_oracle  scripts/research/parity_v5.py:500  `def _surface_oracle(root_a: Path, root_b: Path, corpus_rel: str,`
- scripts.research.parity_v5:_layer_trace_paths  scripts/research/parity_v5.py:394  `def _layer_trace_paths(root: Path) -> Path:`
- scripts.research.parity_v5:_verdict  scripts/research/parity_v5.py:231  `def _verdict(surface: str, path_a, path_b, n_a: int, n_b: int,`
- scripts.research.parity_v5:_load_jsonl  scripts/research/parity_v5.py:213  `def _load_jsonl(path: Path) -> list:`
- scripts.research.parity_v5:_deep_diffs  scripts/research/parity_v5.py:179  `def _deep_diffs(a, b, path: str, out: list, limit: int = 5,`
- scripts.research.parity_v5:_public_declared  scripts/research/parity_v5.py:223  `def _public_declared(declared: list) -> list:`
TRIVIAL (omitted, <= 4 lines): _row_count, _csv_rows

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], compare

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


============================== PACKET D-0507 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0507 (tier D) - root scripts.research.phase0_economic_edge_diagnosis:_auc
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _auc -> _pf [i] -> roi_translation [i] -> write_md [i]
- Called from: scripts.research.phase0_economic_edge_diagnosis:diagnose_instrument, scripts.research.phase0_economic_edge_diagnosis:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research.phase0_economic_edge_diagnosis:_auc  (scripts/research/phase0_economic_edge_diagnosis.py:112-121)
  112| def _auc(Xtr, ytr, Xte, yte):
  113|     """OOS AUC via HistGBClassifier (mirrors edge_attribution_study.fit_score 'clf')."""
  114|     if len(np.unique(ytr)) < 2 or len(np.unique(yte)) < 2:
  115|         return 0.5
  116|     m = HistGradientBoostingClassifier(random_state=SEED, max_iter=120)
  117|     m.fit(Xtr, ytr)
  118|     try:
  119|         return float(roc_auc_score(yte, m.predict_proba(Xte)[:, 1]))
  120|     except ValueError:
  121|         return 0.5

### scripts.research.phase0_economic_edge_diagnosis:roi_translation  (scripts/research/phase0_economic_edge_diagnosis.py:316-330)
  316| def roi_translation(best_realized_delta: float, migration_cost_roi_pct):
  317|     """AUC→expected R̄ lift→ROI via ROI ≈ N × R̄ × risk%. The AUC→R̄ map is an
  318|     order-of-magnitude proxy: assume realized R̄ lift scales linearly with ΔAUC at the
  319|     slope implied by the baseline (R̄ +0.328R already buys ~+0.5R of selection edge at
  320|     ΔAUC≈0.08 accepted-vs-candle); we use a conservative 1 ΔAUC-point ≈ 0.04R lift."""
  321|     def roi_for(d_auc):
  322|         rbar_lift = (d_auc / 0.01) * 0.004          # ~0.4R per +0.10 AUC (conservative)
  323|         roi_delta = BASE_N * rbar_lift * (BASE_RISK_PCT / 100.0) * 100.0
  324|         return round(roi_delta, 3)
  325|     table = {f"+{d:.2f}": roi_for(d) for d in (0.03, 0.06, 0.09)}
  326|     realized = roi_for(max(best_realized_delta, 0.0))
  327|     clears = (migration_cost_roi_pct is not None and realized > float(migration_cost_roi_pct))
  328|     return dict(scenario_roi_pct=table, realized_delta_auc=round(best_realized_delta, 4),
  329|                 realized_roi_pct_est=realized, migration_cost_roi_pct=migration_cost_roi_pct,
  330|                 economic_floor_clears=clears)

### scripts.research.phase0_economic_edge_diagnosis:write_md  (scripts/research/phase0_economic_edge_diagnosis.py:383-470)
  383| def write_md(meta, results):
  384|     v = meta["repo_verdict"]
  385|     L = []
  386|     L.append("# Phase-0 Economic Edge Diagnosis — funding gate (2026-06-03)\n")
  387|     L.append(f"> Point-in-time, generated {meta['generated']} (seed {meta['seed']}). "
  388|              "PURE MEASUREMENT — no fusion weight, no config write, no promotion. Executes the "
  389|              "§4 experiment + §7 Kill Criteria + §8 ROI translation of "
  390|              "[`economic-edge-gap-analysis-2026-06-03.md`](economic-edge-gap-analysis-2026-06-03.md). "
  391|              "Full battery, one run, all instruments. Artifact: "
  392|              "`results/phase0_economic_edge/phase0_diagnosis.json`.\n")
  393|     L.append(f"## VERDICT: **{v}** — {meta['instruments_pass']}/{meta['instruments_total']} "
  394|              "instruments cleared the gate\n")
  395|     if v == "FAIL":
  396|         L.append("> **FAIL (per §7, valid after all three exhaustion conditions): no feature track "
  397|                  "moved OOS AUC ≥ +0.03 above its matched baseline with a surviving expectancy lift "
  398|                  "and N ≥ %d.** Do NOT fund Liquidity V2 / BitNet V2 / TradeNet V2 / Probability-"
  399|                  "Surface V2. Continue the governance / execution-selection track.\n" % meta["min_oos_n"])
  400|     else:
  401|         L.append("> **PASS: at least a majority of instruments cleared ΔAUC ≥ +0.03 OOS with a "
  402|                  "surviving expectancy lift and the sample floor.** Proceed to the economic floor "
  403|                  "(§8) before committing — fund only if ROI upside > migration cost.\n")
  404|     L.append("## Gate (§7, exact)\n")
  405|     L.append(f"PASS(instrument) iff best track OOS AUC ≥ matched_baseline + {meta['delta_gate']} "
  406|              f"**AND** positive expectancy lift survives **AND** winning-slice OOS N ≥ "
  407|              f"{meta['min_oos_n']}. Repo PASS = majority of instruments. Baseline recomputed per "
  408|              "split (never the 0.5149 constant). Sanity anchor (baseline ≈ near-chance): "
  409|              f"**{'OK' if meta['baseline_sane'] else 'VIOLATED — harness suspect'}**.\n")
  410|     L.append("## Per-instrument tracks (OOS test split)\n")
  411|     L.append("Incumbent bar = **+%.3fR** (production realized expectancy). Baselines recomputed "
  412|              "per split (near-chance, as expected).\n" % BASE_RBAR)
  413|     L.append("| Instrument | N test | baseline AUC | path ΔAUC | best relabel AUC | best regime (AUC / mean rr) | inst PASS |")
  414|     L.append("|---|---|---|---|---|---|---|")
  415|     for r in results:
  416|         br = max(r["relabel_auc"].items(), key=lambda kv: kv[1])
  417|         pth = next((c for c in r["contributions"] if c["track"] == "path"), {"delta": 0})
  418|         rg = next((c for c in r["contributions"] if c["track"].startswith("regime")), None)
  419|         rg_s = f"{rg['track'].split(':')[1]} ({rg['auc']} / {rg['sel_mean_rr']:+.3f}R)" if rg else "—"
  420|         L.append(f"| {r['instrument']} | {r['n_test']:,} | {r['baseline_auc']} | {pth['delta']:+.4f} | "
  421|                  f"{br[0]}={br[1]} | {rg_s} | {'YES' if r['instrument_pass'] else 'no'} |")
  422|     L.append("\n## Full-economics panel — every track must beat the incumbent on net rr\n")
  423|     L.append("AUC clears the *statistical* floor; the **economic** floor is the net-rr of the best "
  424|              "top-by-model slice (N ≥ floor) vs the incumbent +%.3fR. A track PASSES only if BOTH "
  425|              "clear.\n" % BASE_RBAR)
  426|     L.append("| Instrument | track | AUC | ΔAUC | stat? | selected net rr | sel N | econ? | PASS |")
  427|     L.append("|---|---|---|---|---|---|---|---|---|")
  428|     for r in results:
  429|         for c in r["contributions"]:
  430|             stat_ok = "Y" if c["delta"] >= meta["delta_gate"] else "n"
  431|             srr = c.get("sel_mean_rr")
  432|             econ_ok = "Y" if (srr is not None and srr > c["incumbent"]) else "n"
  433|             srr_s = f"{srr:+.4f}R" if srr is not None else "—"
  434|             L.append(f"| {r['instrument']} | {c['track']} | {c['auc']} | {c['delta']:+.4f} | {stat_ok} | "
  435|                      f"{srr_s} | {c.get('sel_n','—'):,} | {econ_ok} | {'YES' if c['passes'] else 'no'} |")
  436|     L.append("\n> The relabel track's high AUC (mfe_positive / first_tp) is **label leakage**: those "
  437|              "targets are partly mechanical functions of `atr`, which is itself an input feature — the "
  438|              "`survival` relabel (not ATR-tied) stays at chance. High relabel AUC therefore does NOT "
  439|              "survive the economic translation (it cannot *select* net-rr above the incumbent).\n")
  440|     L.append("## §8 — Expected Maximum Upside (AUC → ROI; ΔAUC ≠ ΔROI)\n")
  441|     roi = meta["roi"]
  442|     L.append("ROI ≈ N × R̄ × risk%% anchored to baseline (PF 1.79, R̄ +0.328R, N≈%d). The AUC→R̄ "
  443|              "map is a conservative order-of-magnitude proxy (stated in code).\n" % BASE_N)
  444|     L.append("| Scenario | ΔAUC | Expected ROI delta (pp) |")
  445|     L.append("|---|---|---|")
  446|     for k, val in roi["scenario_roi_pct"].items():
  447|         scn = {"+0.03": "Conservative", "+0.06": "Base", "+0.09": "Optimistic"}.get(k, k)
  448|         L.append(f"| {scn} | {k} | {val:+.3f} |")
  449|     L.append(f"\nRealized best ΔAUC = **{roi['realized_delta_auc']:+.4f}** → est. ROI delta "
  450|              f"**{roi['realized_roi_pct_est']:+.3f}pp**. Migration cost = "
  451|              f"`{roi['migration_cost_roi_pct'] if roi['migration_cost_roi_pct'] is not None else 'TBD (operator input)'}`. "
  452|              f"Economic floor clears: **{roi['economic_floor_clears']}**.\n")
  453|     L.append("> **Decision coupling:** funding requires BOTH the statistical floor (§7 ΔAUC ≥ "
  454|              f"{meta['delta_gate']}) AND the economic floor (upside > migration cost). "
  455|              "Statistical-pass + economic-fail = do not fund.\n")
  456|     L.append("## Method & caveats\n")
  457|     L.append("- **No lookahead:** temporal 70/30 split (sort by timestamp, no shuffle); inverse-std "
  458|              "standardization, KMeans clusters, and per-cluster path-stats are all fit on TRAIN ONLY; "
  459|              "TEST rows are assigned to train-derived clusters.")
  460|     L.append("- **Path-stats train-only:** definitions mirror `ReplayMemoryEngine._build_cluster_stats` "
  461|              "(win_rate, mean_rr, drawdown, stability, failure/trap freq, transition, entropy); computed "
  462|              "inline rather than via the engine to avoid leaking test rows into cluster stats.")
  463|     L.append("- **Label honesty:** path & regime tracks compare to the same `win` baseline; the relabel "
  464|              "track is judged in absolute terms vs 0.5 (a different target, not a ΔAUC vs `win`).")
  465|     L.append("- **Measure-only:** per-candle scanner opportunities (not executed trades); reproduces the "
  466|              "known near-chance per-candle result. Deterministic (seed 1337).")
  467|     L.append("- **ROI proxy:** the AUC→R̄ slope is an explicit conservative assumption; the realized "
  468|              "number is indicative, not a promise. Migration cost is operator-supplied.")
  469|     OUT_MD.parent.mkdir(parents=True, exist_ok=True)
  470|     OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
STUBS (callees outside this flow - signature + first docstring line only)
- training.trainer:GaussianNBModel.predict_proba  src/training/trainer.py:181  `def predict_proba(self, x: list[float]) -> list[float]:`  - Returns P(class | x) for all 4 classes.
TRIVIAL (omitted, <= 4 lines): _pf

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


============================== PACKET D-0509 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0509 (tier D) - root scripts.research.phase6e_shadow_ab:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_arm
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.phase6e_shadow_ab:main  (scripts/research/phase6e_shadow_ab.py:61-94)
   61| def main() -> int:
   62|     OUT.mkdir(parents=True, exist_ok=True)
   63|     arms = [
   64|         ("control_shadowTrue_V3", {"allowed_sessions": V3_SESSIONS}),
   65|         ("treat_shadowFalse_V3", {"allowed_sessions": V3_SESSIONS, "shadow_advisory_only": False}),
   66|     ]
   67|     results = [_run_arm(label, extra) for label, extra in arms]
   68| 
   69|     ctrl, treat = results[0], results[1]
   70|     ctrl_ok = (ctrl["approved_trades"] == V3_REF["approved_trades"]
   71|                and abs(ctrl["profit_factor"] - V3_REF["profit_factor"]) < 0.01)
   72|     pf_held = treat["profit_factor"] >= V3_REF["profit_factor"]
   73| 
   74|     payload = {
   75|         "prod_version": PROD_VERSION,
   76|         "instrument": INSTR,
   77|         "v3_reference": V3_REF,
   78|         "control_reproduces_v3": ctrl_ok,
   79|         "treat_pf_held_vs_v3": pf_held,
   80|         "arms": results,
   81|     }
   82|     (OUT / "phase6e_ab.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
   83| 
   84|     print("=== Phase 6e shadow_advisory_only A/B (BNBUSDT) ===")
   85|     for r in results:
   86|         print(f"  {r['label']:<24} shadow={r['shadow_advisory_only']!s:<5} "
   87|               f"trades={r['approved_trades']:<4} PF={r['profit_factor']:<7} "
   88|               f"WR={r['win_rate']:<6} avgRR={r['avg_rr_net']:<7} "
   89|               f"DD%={r['max_drawdown_pct']:<7} ret%={r['total_return_pct']:<7} "
   90|               f"retest={r['funnel_retest']} exec={r['funnel_execution']}")
   91|     print(f"\nCONTROL reproduces V3 (35 / PF~2.535)? {ctrl_ok}  "
   92|           f"[got {ctrl['approved_trades']} / {ctrl['profit_factor']}]")
   93|     print(f"TREATMENT PF held >= 2.5351? {pf_held}  [got {treat['profit_factor']}]")
   94|     return 0 if ctrl_ok else 2

### scripts.research.phase6e_shadow_ab:_run_arm  (scripts/research/phase6e_shadow_ab.py:36-58)
   36| def _run_arm(label: str, extra: dict) -> dict:
   37|     base = load_prod_config_from_registry(PROD_VERSION, INSTR)
   38|     crt = ConfigBuilder.from_existing(INSTR, base, extra_overrides=extra)
   39|     cfg = BacktestConfig.from_prod_config(instrument=INSTR, crt_config=crt, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   40|     loader = CandleLoader(CSV, INSTR)
   41|     runner = BacktestRunner(cfg, csv_path=CSV)
   42|     m = runner.run(loader.stream(), loader.count(), str(OUT / label))
   43|     fc = m.funnel_counts or {}
   44|     return {
   45|         "label": label,
   46|         "shadow_advisory_only": bool(crt.shadow_advisory_only),
   47|         "allowed_sessions": list(crt.allowed_sessions),
   48|         "approved_trades": m.approved_trades,
   49|         "win_rate": round(m.win_rate, 4),
   50|         "profit_factor": round(m.profit_factor, 4),
   51|         "avg_rr_net": round(m.avg_rr_net, 4),
   52|         "total_pnl_rr_net": round(m.total_pnl_rr_net, 4),
   53|         "max_drawdown_pct": round(m.max_drawdown_pct, 4),
   54|         "total_return_pct": round(m.total_return_pct, 4),
   55|         "return_to_max_dd": round(m.return_to_max_dd, 4),
   56|         "funnel_retest": fc.get("RETEST"),
   57|         "funnel_execution": fc.get("EXECUTION"),
   58|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.config_builder:ConfigBuilder.from_existing  src/config_layer/config_builder.py:129  `def from_existing(`  - Build a config starting from the router base, then layering in all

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


============================== PACKET D-0515 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0515 (tier D) - root scripts.research.promotion_dryrun:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _secs -> _set_active
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.promotion_dryrun:main  (scripts/research/promotion_dryrun.py:38-138)
   38| def main() -> int:
   39|     tmp = Path(tempfile.mkdtemp(prefix="promo_dryrun_"))
   40|     for p in REAL.glob("*.json"):
   41|         shutil.copy2(p, tmp / p.name)
   42|     shutil.copy2(REAL / "ACTIVE_VERSION", tmp / "ACTIVE_VERSION")
   43|     # Redirect ALL promotion writes/reads into the scratch registry.
   44|     PM.PRODUCTION_REGISTRY_DIR = str(tmp)
   45|     PM.PROMOTION_LOG_FILE = str(tmp / "promotion_log.jsonl")
   46| 
   47|     v4 = json.load(open(tmp / "v4_multi_2026_06.json", encoding="utf-8"))
   48|     v4_secs = _secs(v4)
   49| 
   50|     # ── 1. Fallback regression matrix ────────────────────────────────────────
   51|     matrix = []
   52|     def sel(label):
   53|         try:
   54|             base = PromotionManager._load_full_base_config(tmp)
   55|             bid = (base or {}).get("config_id") or (base or {}).get("version") or "None"
   56|             matrix.append((label, bid, "no" if bid not in ("None",) and "cfg_initial" not in str(bid) else "yes/baseline"))
   57|         except Exception as e:
   58|             matrix.append((label, f"EXC:{type(e).__name__}", "—"))
   59| 
   60|     _set_active(tmp, "v4_multi_2026_06"); sel("ACTIVE=v4 (full)")
   61|     if (tmp / "v1_multi_2026_03.json").exists():
   62|         _set_active(tmp, "v1_multi_2026_03"); sel("ACTIVE=v1 (full)")
   63|     # sparse ACTIVE (no engine_runner sentinel)
   64|     (tmp / "sparsecfg.json").write_text(json.dumps({"params": {"x": 1}, "config_id": "sparsecfg"}), encoding="utf-8")
   65|     _set_active(tmp, "sparsecfg"); sel("ACTIVE sparse (no sentinel)")
   66|     # corrupted ACTIVE (bad JSON)
   67|     (tmp / "corrupt.json").write_text("{ not json", encoding="utf-8")
   68|     _set_active(tmp, "corrupt"); sel("ACTIVE corrupted (bad JSON)")
   69|     # missing ACTIVE pointer
   70|     (tmp / "ACTIVE_VERSION").unlink()
   71|     sel("ACTIVE_VERSION missing")
   72|     # restore ACTIVE=v4 for the promotion
   73|     _set_active(tmp, "v4_multi_2026_06")
   74| 
   75|     # ── 2. Governed promotion DRY-RUN into the scratch registry ───────────────
   76|     report = ConfigValidator.validate(
   77|         params=v4.get("params", {}),
   78|         csv_paths={"BNBUSDT": "data/BNBUSDT_M15.csv"},
   79|         config_id="v5_dryrun",
   80|         engine_runner=v4.get("engine_runner"),
   81|         crt_engine={**(v4.get("crt_engine") or {}), **OVERRIDE},
   82|     )
   83|     (tmp / "report.json").write_text(json.dumps(report), encoding="utf-8")
   84|     promo = PromotionManager.promote_from_report(
   85|         report_path=str(tmp / "report.json"),
   86|         version="v5_bnb_disp13_2026_06",
   87|         csv_paths={"BNBUSDT": "data/BNBUSDT_M15.csv"},
   88|         notes="DRY-RUN: BNB disp 1.5->1.3 (scratch registry).",
   89|         crt_engine_overrides=OVERRIDE,
   90|     )
   91|     v5 = PromotionManager.load_version("v5_bnb_disp13_2026_06", registry_dir=str(tmp))
   92|     v5_secs = _secs(v5)
   93|     resurrected = sorted(v5_secs - v4_secs)
   94|     lost = sorted(v4_secs - v5_secs)
   95|     v5_crt = v5["crt_engine"]
   96| 
   97|     # CRT==Planner per symbol on the PROMOTED v5
   98|     rows = []
   99|     feats = {"body_ratio": 0.8, "disp_strength": 1.4, "retest_depth": 0.9, "candles_since_sweep": 9,
  100|              "momentum_score": 0.0, "sweep_detected": False, "double_sweep": False,
  101|              "ema_fast": 1.0, "ema_slow": 2.0,
  102|              # EPIC-84 A3b: the engine's intent contract keys (same values as the planner's)
  103|              "displacement_retrace": 0.9, "displacement_atr_ratio": 1.4}
  104|     er = {"decision": "execute", "direction": 1}
  105|     for s in SYMS:
  106|         thr = resolve_breakout_disp_threshold(v5_crt, s)  # EPIC-84: raises if undeclared
  107|         crt_bo = ExecutionEngine._derive_trade_intent(feats, thr, Direction.LONG) == "breakout"
  108|         pl_bo = ExecutionPlannerV1_2(
  109|             planner_config_from_production(v5, s)
  110|         )._derive_intent(feats, er)[0] == "BREAKOUT"
  111|         rows.append((s, thr, "PASS" if crt_bo == pl_bo else "FAIL"))
  112| 
  113|     # ── Write LINEAGE_PROOF.md ────────────────────────────────────────────────
  114|     L = ["# ODL-G3a/b — Lineage Proof + Promotion Dry-Run (scratch registry; real ACTIVE untouched)\n"]
  115|     L.append("## 1. Fallback regression matrix (`_load_full_base_config`)\n")
  116|     L.append("| Scenario | Selected base (config_id) | Fallback? |\n|---|---|---|")
  117|     for lab, bid, fb in matrix:
  118|         L.append(f"| {lab} | {bid} | {fb} |")
  119|     L.append("\n## 2. Lineage: current vs proposed (v4→v5)\n")
  120|     L.append("| Algorithm | Merge base | v5 resurrects | v5 loses |\n|---|---|---|---|")
  121|     L.append("| CURRENT (superset guard) | v1 (cfg_initial_2026_03_24) | 11 pruned sections | live_integration, uat |")
  122|     L.append(f"| PROPOSED (sentinel) | v4_multi_2026_06 | {resurrected or 'NONE'} | {lost or 'NONE'} |")
  123|     L.append("\n## 3. Promotion dry-run consistency audit (promoted v5)\n")
  124|     L.append(f"- promote decision: **{promo.get('status', promo.get('decision', '?'))}**")
  125|     L.append(f"- v5 sections == v4 sections: **{v5_secs == v4_secs}** (resurrected={resurrected or 'NONE'}, lost={lost or 'NONE'})")
  126|     L.append(f"- config_hash == sha256(params): **{v5.get('config_hash') == PromotionManager._compute_config_hash(v5.get('params', {}))}**")
  127|     L.append(f"- config_hash_full present: **{'config_hash_full' in v5}**")
  128|     L.append(f"- validation_summary.params_fingerprint present: **{'params_fingerprint' in v5.get('validation_summary', {})}**")
  129|     L.append("\n| Symbol | v5 resolved disp | CRT==Planner |\n|---|--:|---|")
  130|     for s, thr, verdict in rows:
  131|         L.append(f"| {s} | {thr} | {verdict} |")
  132|     ok = (v5_secs == v4_secs) and all(v == "PASS" for _, _, v in rows) and ("config_hash_full" in v5)
  133|     L.append(f"\n**DRY-RUN VERDICT: {'PASS — safe to promote for real' if ok else 'FAIL — DO NOT PROMOTE'}**")
  134|     (OUT / "LINEAGE_PROOF.md").write_text("\n".join(L) + "\n", encoding="utf-8")
  135|     print("\n".join(L))
  136|     print(f"\nwrote {OUT / 'LINEAGE_PROOF.md'}  | scratch registry: {tmp}")
  137|     shutil.rmtree(tmp, ignore_errors=True)
  138|     return 0 if ok else 2
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:resolve_breakout_disp_threshold  src/config_layer/production_config.py:192  `def resolve_breakout_disp_threshold(`  - Resolve the per-symbol BREAKOUT displacement threshold.
- config_layer.execution_planner:ExecutionPlannerV1_2.__init__  src/config_layer/execution_planner.py:176  `def __init__(self, config: dict[str, Any]) -> None:`
- config_layer.execution_planner:planner_config_from_production  src/config_layer/execution_planner.py:125  `def planner_config_from_production(prod_config: dict, symbol: str) -> dict:`  - The planner config for ``symbol`` from a loaded production config (fail closed).
- governance.promotion_manager:PromotionManager._load_full_base_config  src/governance/promotion_manager.py:441  `def _load_full_base_config(`  - Load the one declared full production config used as a merge base.
- governance.promotion_manager:PromotionManager.promote_from_report  src/governance/promotion_manager.py:102  `def promote_from_report(`  - Promote an already-validated config to the production registry.
- governance.promotion_manager:PromotionManager.load_version  src/governance/promotion_manager.py:316  `def load_version(version: str, registry_dir: str = PRODUCTION_REGISTRY_DIR) -> dict:`  - Load a production registry entry by version string.
- config_layer.crt_engine_v2:ExecutionEngine._derive_trade_intent  src/config_layer/crt_engine_v2.py:2588  `def _derive_trade_intent(inputs: dict, breakout_disp_threshold: float,`  - Classify trade intent for TP1 multiplier selection (EPIC-84 A3b).
- config_layer.execution_planner:ExecutionPlannerV1_2._derive_intent  src/config_layer/execution_planner.py:364  `def _derive_intent(`  - Derive trade intent from features and engine direction.
- governance.promotion_manager:PromotionManager._compute_config_hash  src/governance/promotion_manager.py:411  `def _compute_config_hash(params: dict) -> str:`  - SHA-256 of params dict (sort_keys for determinism).
TRIVIAL (omitted, <= 4 lines): _secs, _set_active

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate[7]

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


============================== PACKET D-0516 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0516 (tier D) - root scripts.research.qualify_carry:main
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
- F-033: Carry/basis is NOT an informative signal for cross-sectional spot dispersion on crypto majors

CODE (only these functions are under review; STUBS are context only)
### scripts.research.qualify_carry:main  (scripts/research/qualify_carry.py:69-132)
   69| def main(argv: list[str] | None = None) -> int:
   70|     parser = argparse.ArgumentParser(
   71|         prog="qualify_carry",
   72|         description="Program 6: carry/basis signal on cross-sectional spot dispersion")
   73|     parser.add_argument("--out", default="results/research")
   74|     parser.add_argument("--config", default=CONFIG)
   75|     args = parser.parse_args(argv)
   76| 
   77|     raw = json.loads(Path(args.config).read_text(encoding="utf-8"))
   78|     cfg = ResearchConfig.from_file(args.config)
   79|     xs = raw["cross_sectional"]
   80|     perp_dir = raw["universe"]["perp_dir"]
   81|     instruments = list(cfg.instruments)
   82| 
   83|     csv_map = _csv_map(cfg, instruments)
   84|     missing = sorted(set(instruments) - set(csv_map))
   85|     if missing:
   86|         raise SystemExit(f"Missing data for {missing} (pattern {cfg.pattern} in {cfg.data_dir})")
   87| 
   88|     panel = load_panel(csv_map, perp_dir=perp_dir)
   89|     interpreters = [Interpreter(i["name"], i["kind"], int(i["L"]), int(i["H"]))
   90|                     for i in xs["interpreters"]]
   91|     qcfg = XSQualConfig(
   92|         k=int(xs["k"]),
   93|         min_samples=cfg.q_min_samples,
   94|         expectancy_min=cfg.q_expectancy_min,
   95|         pf_min=cfg.q_pf_min,
   96|         oos_split=cfg.q_oos_split,
   97|         oos_retention_min=cfg.q_oos_retention_min,
   98|         n_permutations=cfg.q_n_permutations,
   99|         significance_alpha=cfg.q_significance_alpha,
  100|         round_trip_bps=cfg.round_trip_bps,
  101|         warmup=cfg.warmup,
  102|     )
  103| 
  104|     result = qualify(panel, interpreters, qcfg)
  105| 
  106|     # Deterministic body — NO wall-clock; safe to byte-compare across runs.
  107|     report = {
  108|         "program": "program-6-carry-basis",
  109|         "cross_sectional_version": CROSS_SECTIONAL_VERSION,
  110|         "config_path": args.config,
  111|         "config_sha256": cfg.sha256(),
  112|         "perp_dir": perp_dir,
  113|         **provenance_block(cfg.exit_model, cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  114|         **result,
  115|     }
  116| 
  117|     out_dir = Path(args.out)
  118|     out_dir.mkdir(parents=True, exist_ok=True)
  119|     (out_dir / "carry_report.json").write_text(
  120|         json.dumps(report, sort_keys=True, indent=2), encoding="utf-8")
  121|     manifest = {
  122|         "generated_at": datetime.now(timezone.utc).isoformat(),
  123|         "git_commit": _git_commit(),
  124|         "config_sha256": cfg.sha256(),
  125|         "n_rebalances_total": result["n_rebalances_total"],
  126|     }
  127|     (out_dir / "carry_manifest.json").write_text(
  128|         json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  129| 
  130|     _print_table(report)
  131|     safe_print(f"\n-> {out_dir / 'carry_report.json'}")
  132|     return 0

### scripts.research.qualify_carry:_print_table  (scripts/research/qualify_carry.py:53-66)
   53| def _print_table(report: dict) -> None:
   54|     safe_print("\nQUALIFY-CARRY — carry/basis signal on spot dispersion (6 crypto majors, "
   55|                "close-to-close, 12bps; alpha=%.2f)\n" % report["alpha"])
   56|     header = (f"| {'Interpreter':16s} | {'kind':10s} | {'L':>5s} | {'H':>4s} | {'n':>6s} | "
   57|               f"{'E(net)':>10s} | {'PF':>7s} | {'win_ctrl':19s} | {'p':>7s} | {'Verdict':11s} |")
   58|     safe_print(header)
   59|     safe_print("|" + "-" * (len(header) - 2) + "|")
   60|     for name in sorted(report["interpreters"]):
   61|         r = report["interpreters"][name]
   62|         safe_print(
   63|             f"| {name:16s} | {r['kind']:10s} | {r['L']:5d} | {r['H']:4d} | {r['n']:6d} | "
   64|             f"{r['expectancy']:+10.6f} | {r['profit_factor']:7.3f} | {r['winning_control']:19s} | "
   65|             f"{r['p_value']:7.4f} | {r['verdict']:11s} |")
   66|     safe_print(f"\nPROMOTE: {report['promoted'] or 'none'}")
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

