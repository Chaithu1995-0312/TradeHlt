EPIC-86 TIER D batch 59 (wave D1): 4 flows, ~1353 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0580 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0580 (tier D) - root scripts.research.validate_oracle_harness:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_checks -> _plant
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-086: The declared feature and state vocabulary does not mark a profitable entry bar on XAUUSD M15 — outcome-first inversion finds real conditiona

CODE (only these functions are under review; STUBS are context only)
### scripts.research.validate_oracle_harness:main  (scripts/research/validate_oracle_harness.py:227-309)
  227| def main(argv=None) -> int:
  228|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  229|     ap.add_argument("--instrument", default="XAUUSD")
  230|     ap.add_argument("--timeframe", default="M15")
  231|     ap.add_argument("--arm-geom", default="disp_bar")
  232|     ap.add_argument("--arm-tie", default="production")
  233|     ap.add_argument("--direction", default="long")
  234|     ap.add_argument("--horizon", type=int, default=DEFAULT_HORIZON)
  235|     ap.add_argument("--seed", type=int, default=20260820)
  236|     ap.add_argument("--out-dir", default=None)
  237|     args = ap.parse_args(argv)
  238| 
  239|     tag = f"{args.instrument}_{args.timeframe}"
  240|     matrix_csv = _ROOT / "results" / "research" / "bar_matrix" / tag / "bar_matrix.csv"
  241|     labels_csv = _ROOT / "results" / "research" / "oracle_labels" / tag / "labels.csv"
  242|     for p in (matrix_csv, labels_csv):
  243|         if not p.exists():
  244|             print(f"[FATAL] missing {p}")
  245|             return 2
  246|     out_dir = Path(args.out_dir) if args.out_dir else (
  247|         _ROOT / "results" / "research" / "oracle_harness" / tag)
  248|     out_dir.mkdir(parents=True, exist_ok=True)
  249| 
  250|     matrix = pd.read_csv(matrix_csv, parse_dates=["timestamp"])
  251|     labels = pd.read_csv(labels_csv, parse_dates=["timestamp"])
  252|     arm = labels[(labels["sl_geom"] == args.arm_geom)
  253|                  & (labels["tie_break"] == args.arm_tie)
  254|                  & (labels["direction"] == args.direction)].reset_index(drop=True)
  255|     if arm.empty:
  256|         print("[FATAL] arm selection is empty")
  257|         return 2
  258| 
  259|     results = run_checks(arm, matrix, horizon=args.horizon, seed=args.seed)
  260|     blocking = {k: v for k, v in results.items() if v["blocking"]}
  261|     all_pass = all(v["pass"] for v in blocking.values())
  262| 
  263|     report = {
  264|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  265|         "instrument": args.instrument,
  266|         "arm": {"sl_geom": args.arm_geom, "tie_break": args.arm_tie,
  267|                 "direction": args.direction},
  268|         "rows": int(len(arm)),
  269|         "effective_n": effective_n(arm, horizon=args.horizon),
  270|         "horizon": args.horizon,
  271|         "seed": args.seed,
  272|         "gate": "PASS" if all_pass else "FAIL",
  273|         "verdict_meaning": (
  274|             "PASS means a null from this harness is interpretable as absence of "
  275|             "information. FAIL means any downstream null is 'harness unproven' and must "
  276|             "not be reported as a negative result."),
  277|         "checks": results,
  278|     }
  279|     (out_dir / "harness_report.json").write_text(
  280|         json.dumps(report, indent=2, default=str), encoding="utf-8")
  281| 
  282|     print(f"\n  HARNESS GATE: {report['gate']}")
  283|     print(f"  arm {args.arm_geom}|{args.arm_tie}|{args.direction} "
  284|           f"| rows {report['rows']} | effective n {report['effective_n']}")
  285|     for name, r in results.items():
  286|         mark = {True: "PASS", False: "FAIL", None: "----"}[r["pass"]]
  287|         kind = "BLOCKING" if r["blocking"] else "reported"
  288|         print(f"   [{mark}] {name:16s} ({kind})")
  289|     d = results["planted_signal"]["detail"]
  290|     print("   planted AUC recovery: " + ", ".join(
  291|         f"{v['planted']}->{v['recovered']}" for v in d.values()))
  292|     print("   identities          : " + ", ".join(
  293|         f"{k.split('==')[0].strip()} err={v['max_abs_error']:.2e}"
  294|         for k, v in results["deterministic"]["detail"].items()))
  295|     sd = results["label_shift_independent"]["detail"]
  296|     h = sd["shift_bars"]
  297|     print(f"   label shift (+/-{h:d})   : aligned {sd['aligned_auc']} -> "
  298|           f"+{h} {sd[f'shift_+{h}_auc']} / -{h} {sd[f'shift_-{h}_auc']}")
  299|     print("   off-by-one detector : " + ", ".join(
  300|         f"{k.split('==')[0].strip()} shifted_err={v['max_abs_error_when_shifted']:.4g}"
  301|         for k, v in results["deterministic_shift"]["detail"]["identities"].items()))
  302|     ac_d = results["label_autocorrelation"]["detail"]["decay"]
  303|     print("   label autocorr      : " + ", ".join(
  304|         f"{k.replace('lag_','k=')}:{v['corr']:+.3f}" for k, v in ac_d.items()))
  305|     sn = results["shuffled_null"]["detail"]
  306|     print(f"   shuffled null       : base {sn['base_mean_R']} vs "
  307|           f"shuffled {sn['shuffled_mean_R']} (base CI {sn['base_ci']})")
  308|     print(f"\n  report -> {out_dir / 'harness_report.json'}")
  309|     return 0 if all_pass else 1

### scripts.research.validate_oracle_harness:run_checks  (scripts/research/validate_oracle_harness.py:85-224)
   85| def run_checks(labels: pd.DataFrame, matrix: pd.DataFrame, *, horizon: int, seed: int) -> dict:
   86|     rng = np.random.default_rng(seed)
   87|     results: dict = {}
   88| 
   89|     y = labels["y_win"].to_numpy().astype(int)
   90|     blocks = (labels["_pos"].to_numpy() // horizon).astype(np.int64)
   91| 
   92|     # ── BLOCKING 1: planted-signal recovery ─────────────────────────────────
   93|     planted = {}
   94|     ok_planted = True
   95|     for target in PLANTED_TARGETS:
   96|         x = _plant(rng, y, target)
   97|         got = rank_auc(x, y)
   98|         passed = abs(got - target) <= _AUC_TOLERANCE
   99|         ok_planted &= passed
  100|         planted[f"auc_{target}"] = {
  101|             "planted": target, "recovered": round(got, 5),
  102|             "abs_error": round(abs(got - target), 5), "pass": bool(passed)}
  103|     results["planted_signal"] = {"blocking": True, "pass": bool(ok_planted), "detail": planted}
  104| 
  105|     # ── BLOCKING 2: an INDEPENDENT shift must destroy the planted effect ────
  106|     # Shifted by a full horizon, the label shares no forward bar with the one the
  107|     # feature was planted on, so the only thing that could keep AUC above 0.5 is a
  108|     # misaligned or duplicated join. A +/-1 shift CANNOT be used here: adjacent labels
  109|     # overlap by horizon-1 forward bars and are genuinely correlated, so a residual
  110|     # there is physics, not a leak. (An earlier version of this check asserted collapse
  111|     # at +/-1 and failed the gate for exactly that reason — it assumed the label
  112|     # independence this whole program exists to reject.)
  113|     x = _plant(rng, y, 0.60)
  114|     shift_detail = {"aligned_auc": round(rank_auc(x, y), 5), "shift_bars": horizon}
  115|     ok_shift = True
  116|     for k in (horizon, -horizon):
  117|         got = rank_auc(x, np.roll(y, k))
  118|         collapsed = abs(got - 0.5) < 0.02
  119|         ok_shift &= collapsed
  120|         shift_detail[f"shift_{k:+d}_auc"] = round(got, 5)
  121|         shift_detail[f"shift_{k:+d}_collapsed"] = bool(collapsed)
  122|     results["label_shift_independent"] = {
  123|         "blocking": True, "pass": bool(ok_shift), "detail": shift_detail}
  124| 
  125|     # ── BLOCKING 3: exact per-bar identities ────────────────────────────────
  126|     # These hold EXACTLY on every row by definition (FM-001, FM-002), so any residual is
  127|     # a column that is not on the row it claims to be on.
  128|     ident_detail, ident_pass = {}, True
  129|     identities = {
  130|         "body_size == abs(close - open)": (
  131|             matrix["body_size"].to_numpy(float),
  132|             np.abs(matrix["close"].to_numpy(float) - matrix["open"].to_numpy(float))),
  133|         "candle_range == high - low": (
  134|             matrix["candle_range"].to_numpy(float),
  135|             matrix["high"].to_numpy(float) - matrix["low"].to_numpy(float)),
  136|     }
  137|     for name, (lhs, rhs) in identities.items():
  138|         err = float(np.nanmax(np.abs(lhs - rhs)))
  139|         ok = err < 1e-6
  140|         ident_pass &= ok
  141|         ident_detail[name] = {"max_abs_error": err, "pass": bool(ok)}
  142|     results["deterministic"] = {
  143|         "blocking": True, "pass": bool(ident_pass), "detail": ident_detail}
  144| 
  145|     # ── BLOCKING 4: off-by-one detector ─────────────────────────────────────
  146|     # The same identities, with one side shifted a single bar, must BREAK. They are
  147|     # built on close/open/high/low, which change every bar, so a one-bar shift is
  148|     # genuinely destructive. (A smooth quantity is useless here: an earlier version used
  149|     # trend_bias vs ema_fast-ema_slow and stayed at AUC 0.999 under a one-bar shift
  150|     # purely because the EMA spread barely moves between adjacent bars.)
  151|     shift_detail, shift_ok = {}, True
  152|     for name, (lhs, rhs) in identities.items():
  153|         err = float(np.nanmax(np.abs(lhs - np.roll(rhs, 1))))
  154|         broke = err > 1e-3
  155|         shift_ok &= broke
  156|         shift_detail[name] = {"max_abs_error_when_shifted": round(err, 8), "broke": bool(broke)}
  157|     results["deterministic_shift"] = {
  158|         "blocking": True, "pass": bool(shift_ok),
  159|         "detail": {"identities": shift_detail,
  160|                    "why": ("an exact identity that survives a one-bar shift means the "
  161|                            "columns are not on the row they claim")}}
  162| 
  163|     # ── BLOCKING 4: shuffled label returns the base rate ────────────────────
  164|     vals = labels["y_R_net"].to_numpy(dtype=float)
  165|     base_mean, base_lo, base_hi = block_bootstrap_mean_ci(vals, blocks, n_boot=1000, seed=seed)
  166|     shuffled = vals.copy()
  167|     rng.shuffle(shuffled)
  168|     sh_mean, sh_lo, sh_hi = block_bootstrap_mean_ci(shuffled, blocks, n_boot=1000, seed=seed)
  169|     sh_pass = bool(base_lo <= sh_mean <= base_hi)
  170|     results["shuffled_null"] = {
  171|         "blocking": True, "pass": sh_pass,
  172|         "detail": {"base_mean_R": round(base_mean, 5),
  173|                    "base_ci": [round(base_lo, 5), round(base_hi, 5)],
  174|                    "shuffled_mean_R": round(sh_mean, 5),
  175|                    "shuffled_ci": [round(sh_lo, 5), round(sh_hi, 5)]}}
  176| 
  177|     # ── REPORTED: how fast label overlap actually decays ────────────────────
  178|     # The block bootstrap uses a block of `horizon` bars. This measures whether that is
  179|     # the right size: if outcome correlation dies well before `horizon`, the block is
  180|     # conservative (wider intervals than strictly needed), which is the safe direction.
  181|     ac = {}
  182|     for k in (1, 2, 5, 10, 20, horizon, 2 * horizon):
  183|         if k >= y.size:
  184|             continue
  185|         ac[f"lag_{k}"] = {
  186|             "agreement": round(float((y[k:] == y[:-k]).mean()), 5),
  187|             "corr": round(float(np.corrcoef(y[k:], y[:-k])[0, 1]), 5),
  188|             "planted_auc_at_lag": round(float(rank_auc(x, np.roll(y, k))), 5),
  189|         }
  190|     results["label_autocorrelation"] = {
  191|         "blocking": False, "pass": None,
  192|         "detail": {
  193|             "note": ("Adjacent oracle labels share forward bars and ARE correlated; this "
  194|                      "is why every interval in this program is a block bootstrap. Blocks "
  195|                      "are sized at the full horizon, so if correlation dies before that "
  196|                      "the intervals are conservative rather than optimistic."),
  197|             "block_size_used": horizon,
  198|             "decay": ac,
  199|         }}
  200| 
  201|     # ── REPORTED: resolver dwell vs the engine reference ────────────────────
  202|     dwell = matrix["ontology_state"].value_counts().to_dict()
  203|     comparison = {}
  204|     for state, ref in _ENGINE_DWELL_REFERENCE.items():
  205|         got = int(dwell.get(state, 0))
  206|         comparison[state] = {"resolver": got, "engine_reference": ref,
  207|                              "ratio": round(got / ref, 3) if ref else None}
  208|     results["resolver_dwell"] = {
  209|         "blocking": False,
  210|         "pass": None,
  211|         "detail": {
  212|             "note": ("Characterises the RESOLVER, not this harness. The reference is a "
  213|                      "different epoch's ENGINE run pinned in market_crt_states.yaml, so a "
  214|                      "divergence here is expected and is not evidence of a harness fault. "
  215|                      "It is reported because any pattern keyed on ontology_state is a "
  216|                      "statement about the resolver until an engine re-measurement is run "
  217|                      "(engine_state_after is the DIFFERENT quantity, F-069)."),
  218|             "resolver_distribution": {k: int(v) for k, v in dwell.items()},
  219|             "comparison": comparison,
  220|             "states_never_produced": sorted(
  221|                 s for s in _ENGINE_DWELL_REFERENCE if s not in dwell),
  222|         }}
  223| 
  224|     return results

### scripts.research.validate_oracle_harness:_plant  (scripts/research/validate_oracle_harness.py:74-82)
   74| def _plant(rng: np.random.Generator, y: np.ndarray, target_auc: float) -> np.ndarray:
   75|     """A feature whose AUC against `y` is `target_auc` by construction.
   76| 
   77|     For two unit-variance normals separated by delta, AUC = Phi(delta / sqrt(2)), so
   78|     delta = sqrt(2) * Phi^-1(AUC). Planting through the known identity means the check
   79|     tests the MINER, not the planting.
   80|     """
   81|     delta = np.sqrt(2.0) * NormalDist().inv_cdf(target_auc)
   82|     return y.astype(float) * delta + rng.standard_normal(y.size)
STUBS (callees outside this flow - signature + first docstring line only)
- research.oracle.scan:effective_n  src/research/oracle/scan.py:88  `def effective_n(df: pd.DataFrame, *, horizon: int = DEFAULT_HORIZON) -> int:`  - Independent-observation count: distinct non-overlapping blocks, not row count.
- research.oracle.scan:rank_auc  src/research/oracle/scan.py:144  `def rank_auc(scores: np.ndarray, labels: np.ndarray) -> float:`  - AUC of `scores` separating `labels` (1/0), by the rank identity. 0.5 = nothing.
- research.oracle.scan:block_bootstrap_mean_ci  src/research/oracle/scan.py:98  `def block_bootstrap_mean_ci(`  - (mean, lo, hi) of `values`, resampling whole BLOCKS with replacement.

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


============================== PACKET D-0586 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0586 (tier D) - root scripts.research.visual_state_score:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): cohen_kappa -> _confusion_shim [i] -> _as_id_set [i] -> llm_vs_human_ceiling [i] -> mismatch_dossier [i] -> write_report [i] -> _fmt_cell
- Called from: scripts.research.visual_state_score:_kappa_cell, scripts.research.visual_state_score:main, scripts.research.visual_state_score:score, scripts.research.visual_state_score:score_arm

CODE (only these functions are under review; STUBS are context only)
### scripts.research.visual_state_score:cohen_kappa  (scripts/research/visual_state_score.py:82-112)
   82| def cohen_kappa(y_true: list, y_pred: list, *, weights: str | None) -> float:
   83|     """Cohen's κ. `weights` is None (nominal) or 'linear'."""
   84|     n = len(y_true)
   85|     if n == 0:
   86|         return float("nan")
   87|     labels = sorted(set(y_true) | set(y_pred), key=lambda x: (str(type(x)), x))
   88|     idx = {lab: i for i, lab in enumerate(labels)}
   89|     k = len(labels)
   90|     mat = [[0] * k for _ in range(k)]
   91|     for a, b in zip(y_true, y_pred):
   92|         mat[idx[a]][idx[b]] += 1
   93|     p0 = sum(mat[i][i] for i in range(k)) / n
   94|     row = [sum(mat[i][j] for j in range(k)) for i in range(k)]
   95|     col = [sum(mat[i][j] for i in range(k)) for j in range(k)]
   96|     if weights != "linear":
   97|         pe = sum((row[i] / n) * (col[i] / n) for i in range(k))
   98|         return 0.0 if pe == 1 else (p0 - pe) / (1 - pe)
   99|     # Linear-weighted: weight = 1 - |i-j|/(k-1)
  100|     if k == 1:
  101|         return 1.0
  102|     denom = k - 1
  103|     obs = 0.0
  104|     exp = 0.0
  105|     for i in range(k):
  106|         for j in range(k):
  107|             w = 1.0 - abs(i - j) / denom
  108|             obs += w * mat[i][j]
  109|             exp += w * row[i] * col[j] / n
  110|     obs /= n
  111|     exp /= n
  112|     return 0.0 if exp == 1 else (obs - exp) / (1 - exp)

### scripts.research.visual_state_score:_confusion_shim  (scripts/research/visual_state_score.py:162-190)
  162| def _confusion_shim(y_true: list, y_pred: list, src: list[int], *, mode: str) -> dict:
  163|     """CSV-loader shim: aligned label lists + identity source_indices.
  164| 
  165|     build_confusion indexes engine_states[src_i], so we pass the true
  166|     labels as engine_states and identity indices. Visual labels go in as
  167|     the 'resolver' column verbatim. The matrix is not reimplemented here.
  168|     """
  169|     if not y_true:
  170|         return {"agreement": 0, "total": 0, "top_confusions": [], "matrix": {}}
  171|     # Labels must be strings for a readable matrix.
  172|     eng = [str(v) for v in y_true]
  173|     vis = [str(v) for v in y_pred]
  174|     report = build_confusion(
  175|         eng,
  176|         vis,
  177|         list(range(len(eng))),
  178|         engine_mode=mode,
  179|         reference={},
  180|         engine_events=[],
  181|     )
  182|     return {
  183|         "agreement": report.agreement,
  184|         "total": report.total,
  185|         "top_confusions": report.top_confusions,
  186|         "matrix": {f"{a}|{b}": c for (a, b), c in report.matrix.items()}
  187|         if isinstance(report.matrix, dict)
  188|         else dict(report.matrix),
  189|         "n_aligned_bars": report.n_aligned_bars,
  190|     }

### scripts.research.visual_state_score:_as_id_set  (scripts/research/visual_state_score.py:261-266)
  261| def _as_id_set(val) -> set[str]:
  262|     if val is None:
  263|         return set()
  264|     if isinstance(val, str):
  265|         return {val}
  266|     return {str(x) for x in val}

### scripts.research.visual_state_score:llm_vs_human_ceiling  (scripts/research/visual_state_score.py:269-304)
  269| def llm_vs_human_ceiling(
  270|     human: dict[str, dict],
  271|     llm: dict[str, dict],
  272| ) -> dict:
  273|     """Cohen's κ between human and LLM on the same items (Arm 1 images).
  274| 
  275|     This is the reliability ceiling. Bulk engine-vs-LLM numbers are reported
  276|     as a fraction of it, never at face value. A thin minority class is
  277|     INSUFFICIENT — the raw κ is stored only as a non-authoritative diagnostic.
  278|     """
  279|     out: dict = {"n_human": len(human), "n_paired": 0, "questions": {}}
  280|     paired = 0
  281|     for q in QUESTIONS:
  282|         codes = q["codes"]
  283|         y_h: list = []
  284|         y_l: list = []
  285|         for iid, hrow in human.items():
  286|             lrow = llm.get(iid)
  287|             if not lrow:
  288|                 continue
  289|             hv = str(hrow.get(q["id"], "")).strip().lower()
  290|             lv = str(lrow.get(q["id"], "")).strip().lower()
  291|             if hv not in codes or lv not in codes:
  292|                 continue
  293|             y_h.append(codes[hv])
  294|             y_l.append(codes[lv])
  295|         paired = max(paired, len(y_h))
  296|         cell = _kappa_cell(y_h, y_l, ordinal=q["ordinal"])
  297|         if y_h:
  298|             raw_k = cohen_kappa(y_h, y_l, weights="linear" if q["ordinal"] else None)
  299|             cell["diagnostic_kappa_unfloored"] = float(raw_k)
  300|         cell["human_counts"] = dict(Counter(y_h))
  301|         cell["llm_counts"] = dict(Counter(y_l))
  302|         out["questions"][q["id"]] = cell
  303|     out["n_paired"] = paired
  304|     return out

### scripts.research.visual_state_score:mismatch_dossier  (scripts/research/visual_state_score.py:234-258)
  234| def mismatch_dossier(manifest: dict, labels: dict[str, dict], arm: str) -> list[dict]:
  235|     rows: list[dict] = []
  236|     for it in manifest["items"]:
  237|         lab = labels.get(it["item_id"])
  238|         if not lab:
  239|             continue
  240|         for q in QUESTIONS:
  241|             pred = str(lab.get(q["id"], "")).strip().lower()
  242|             truth = it["answers"][q["id"]]
  243|             if pred and pred != truth:
  244|                 rows.append({
  245|                     "item_id": it["item_id"],
  246|                     "arm": arm,
  247|                     "question": q["id"],
  248|                     "engine_state": it.get("engine_state"),
  249|                     "visual_state": pred,
  250|                     "engine_answer": truth,
  251|                     "visual_confidence": lab.get(f"{q['id']}_confidence") or lab.get(f"{q['id']}conf"),
  252|                     "visual_evidence": lab.get("evidence"),
  253|                     "ohlc_match": "not_recomputed",
  254|                     "role": it.get("role"),
  255|                     "timestamp": it.get("timestamp"),
  256|                     "overlaps_prior_item": it.get("overlaps_prior_item"),
  257|                 })
  258|     return rows

### scripts.research.visual_state_score:write_report  (scripts/research/visual_state_score.py:373-569)
  373| def write_report(path: Path, report: dict, manifest: dict) -> None:
  374|     a: list[str] = []
  375|     a.append("# XAUUSD visual CRT state fidelity")
  376|     a.append("")
  377|     a.append(f"> **Verdict:** `{report['verdict']}`")
  378|     a.append(">")
  379|     a.append("> VISUAL claim (`smc_visual_verification.py` split). Renders the")
  380|     a.append("> evidence and stops. Never self-certifies. TradingView declares")
  381|     a.append("> no state — there is no `TradingView_state` column.")
  382|     a.append(">")
  383|     a.append("> Authority: research/docs only. Grants no G001, no promotion,")
  384|     a.append("> no CRT re-closure. F-019…F-043 are not in scope.")
  385|     a.append("")
  386|     a.append("Pre-registration: `docs/research/preregistration-visual-crt-state-fidelity.md`.")
  387|     a.append("")
  388|     a.append("## Evidence-package close checklist")
  389|     a.append("")
  390|     a.append("| # | Required | Where |")
  391|     a.append("|---|---|---|")
  392|     a.append("| 1 | Prediction vs measured | section below |")
  393|     a.append("| 2 | 12-batch/arm deviation disclosed | Arm independence |")
  394|     a.append("| 3 | Human-ceiling insufficiency | LLM-vs-human ceiling |")
  395|     a.append("| 4 | Arm1/Arm2 inventory | Official close |")
  396|     a.append("| 5 | Paired difference ≠ causal effect | Official close |")
  397|     a.append("| 6 | Exact SHA verification | this checklist |")
  398|     a.append("| 7 | `RENDERED_PENDING_HUMAN_ADJUDICATION` | verdict banner |")
  399|     a.append("| 8 | No F-id | Official close |")
  400|     a.append("| 9 | No §6.8 | Official close |")
  401|     a.append("| 10 | Experiment 2 is **LATER**, not a continuation | this checklist |")
  402|     a.append("")
  403|     a.append("Sealed prediction SHA-256 (re-verified at score time against")
  404|     a.append("`docs/research/visual-crt-user-predictions.SEALED.md`):")
  405|     a.append("`130b928c54f504d85edc78994d95a4771882a4b87725b6b442640ad3085baf63`.")
  406|     a.append("")
  407|     a.append("**Experiment 1 status: STOP / ARCHIVE.** No unresolved action inside this experiment.")
  408|     a.append("P-VSTATE-02 (DISPLACEMENT / EXPANSION / RETEST on a larger corpus) is **LATER**.")
  409|     a.append("It is not implied by this close and is not authorized by these numbers.")
  410|     a.append("")
  411|     a.append("## Arm independence")
  412|     a.append("")
  413|     ind = report["arm_independence"]
  414|     a.append(f"- Arm 1 labeler: `{ind['arm1_labeler']}`")
  415|     a.append(f"- Arm 2 labeler: `{ind['arm2_labeler']}`")
  416|     a.append(f"- Distinct invocations: **{ind['distinct']}**")
  417|     a.append(f"- Agents: Arm 1 n={ind.get('n_arm1_agents')} · Arm 2 n={ind.get('n_arm2_agents')}")
  418|     a.append("- **Deviation (disclosed):** the prereg said one cold agent per arm.")
  419|     a.append("  222 images do not fit in one context, so each arm was split into")
  420|     a.append("  **12 batches of 18–19**. No agent id appears in both arms, so the")
  421|     a.append("  load-bearing Arm2−Arm1 delta is not destroyed. This is not one")
  422|     a.append("  observer seeing both pictures.")
  423|     a.append("")
  424|     a.append("## LLM-vs-human ceiling (Arm 1 images, user subsample)")
  425|     a.append("")
  426|     ceil = report.get("llm_vs_human_ceiling")
  427|     if not ceil:
  428|         a.append("Not supplied. Bulk κ is **not** a face-value result (F-079: a skipped ceiling must not look absent).")
  429|         a.append("")
  430|     else:
  431|         a.append(f"Paired items: **{ceil['n_paired']}** / human rows {ceil['n_human']}.")
  432|         a.append("This is the reliability ceiling. Bulk engine-vs-LLM κ is a fraction of it, never a standalone claim.")
  433|         a.append("")
  434|         a.append("| Question | Ceiling | Diagnostic unfloored κ |")
  435|         a.append("|---|---|---|")
  436|         for q in QUESTIONS:
  437|             c = ceil["questions"][q["id"]]
  438|             diag = c.get("diagnostic_kappa_unfloored")
  439|             diag_s = f"{diag:.3f}" if diag is not None else "—"
  440|             a.append(f"| {q['id'].upper()} | {_fmt_cell(c)} | {diag_s} |")
  441|         a.append("")
  442|     a.append("## V1 Arm2 − Arm1 (load-bearing)")
  443|     a.append("")
  444|     delta = report["v1_arm2_minus_arm1"]
  445|     a.append(f"- Δκ = `{delta}` (pre-registered prediction: ≥ +0.30)")
  446|     a.append(f"- Arm 1 V1: {_fmt_cell(report['arm1']['questions']['v1'])}")
  447|     a.append(f"- Arm 2 V1: {_fmt_cell(report['arm2']['questions']['v1'])}")
  448|     a.append("")
  449|     a.append("## Per-question κ")
  450|     a.append("")
  451|     a.append("| Question | Arm 1 | Arm 2 | Isolated Arm 1 | Overlapping Arm 1 |")
  452|     a.append("|---|---|---|---|---|")
  453|     for q in QUESTIONS:
  454|         c1 = report["arm1"]["questions"][q["id"]]
  455|         c2 = report["arm2"]["questions"][q["id"]]
  456|         a.append(
  457|             f"| {q['id'].upper()} | {_fmt_cell(c1)} | {_fmt_cell(c2)} | "
  458|             f"{_fmt_cell(c1['isolated'])} | {_fmt_cell(c1['overlapping'])} |"
  459|         )
  460|     a.append("")
  461|     a.append("## Control false-positive rate (observer sweep on engine-silent bars)")
  462|     a.append("")
  463|     for arm, block in (("arm1", report["arm1"]), ("arm2", report["arm2"])):
  464|         fp = block["control_fp"]
  465|         a.append(
  466|             f"- {arm}: {fp['observer_sweep_calls']}/{fp['n_controls_labeled']} "
  467|             f"= {fp['rate']}"
  468|         )
  469|     a.append("")
  470|     a.append("Arm 1 pre-registered prediction: observers call a sweep on ≥20% of silent bars.")
  471|     a.append("")
  472|     a.append("## Control balance (reported, not gated on a p-value)")
  473|     a.append("")
  474|     a.append("```json")
  475|     a.append(json.dumps(report.get("control_balance"), indent=2))
  476|     a.append("```")
  477|     a.append("")
  478|     a.append("## Config consistency")
  479|     a.append("")
  480|     a.append("```json")
  481|     a.append(json.dumps(report.get("config_consistency"), indent=2))
  482|     a.append("```")
  483|     a.append("")
  484|     a.append("## Mismatch dossier")
  485|     a.append("")
  486|     a.append("Every disagreement records `engine_state`, `visual_state`,")
  487|     a.append("`visual_confidence`, `visual_evidence`. Never `TradingView_state`.")
  488|     a.append("")
  489|     a.append("| item | arm | q | engine_state | visual_state | engine_answer | confidence | evidence |")
  490|     a.append("|---|---|---|---|---|---|---|---|")
  491|     for row in report["mismatches"][:200]:
  492|         ev = (row.get("visual_evidence") or "").replace("|", "/").replace("\n", " ")[:80]
  493|         a.append(
  494|             f"| {row['item_id']} | {row['arm']} | {row['question']} | "
  495|             f"{row['engine_state']} | {row['visual_state']} | {row['engine_answer']} | "
  496|             f"{row.get('visual_confidence')} | {ev} |"
  497|         )
  498|     if len(report["mismatches"]) > 200:
  499|         a.append(f"| … | | | | | | | {len(report['mismatches']) - 200} more |")
  500|     a.append("")
  501|     a.append("## Predictions vs measured (V1 is the only scored cell)")
  502|     a.append("")
  503|     a.append("| Cell | Sealed prediction | Measured |")
  504|     a.append("|---|---|---|")
  505|     a.append(f"| V1 Arm 1 | κ ∈ [0.15, 0.35] | {_fmt_cell(report['arm1']['questions']['v1'])} |")
  506|     a.append(f"| V1 Arm 2 | κ ≥ 0.65 | {_fmt_cell(report['arm2']['questions']['v1'])} |")
  507|     a.append(f"| V1 Arm2 − Arm1 | ≥ +0.30 | {report['v1_arm2_minus_arm1']} |")
  508|     a.append("| V2 / V3 / V4 | INSUFFICIENT | "
  509|              f"{report['arm1']['questions']['v2']['status']} / "
  510|              f"{report['arm1']['questions']['v3']['status']} / "
  511|              f"{report['arm1']['questions']['v4']['status']} |")
  512|     a.append(f"| Controls Arm 1 | observer-positive ≥ 20% | {report['arm1']['control_fp']['rate']} |")
  513|     a.append("| LLM-vs-human ceiling | κ ≥ 0.55 | "
  514|              + (
  515|                  _fmt_cell(report["llm_vs_human_ceiling"]["questions"]["v1"])
  516|                  if report.get("llm_vs_human_ceiling")
  517|                  else "not supplied"
  518|              )
  519|              + " |")
  520|     a.append("")
  521|     a.append("## Interpretation (frozen in the prereg, applied not rewritten)")
  522|     a.append("")
  523|     a.append("- Arm 2 high, Arm 1 low, delta large → level choice, not state logic. No engine defect.")
  524|     a.append("- Arm 2 also low → state logic diverges given the same level. Only then a §6.8 review,")
  525|     a.append("  and only if the user-adjudicated ceiling on that question is ≥ 0.5.")
  526|     a.append("- High observer-positive rate on controls → coverage, not correctness.")
  527|     a.append("- Ceiling < 0.5 → question is ambiguous; no conclusion about the engine.")
  528|     a.append("- Any cell < 15 minority instances → INSUFFICIENT, never a null.")
  529|     a.append("- An INSUFFICIENT ceiling is not a measured ceiling < 0.5. It is a missing")
  530|     a.append("  reliability bound (F-079). It does **not** authorize a §6.8 review.")
  531|     a.append("")
  532|     applied = report.get("applied_interpretation") or {}
  533|     a.append(f"- Applied branch: {applied.get('branch')}")
  534|     a.append(f"- Semantic review authorized: **{applied.get('semantic_review_authorized')}**")
  535|     a.append("")
  536|     a.append("## Official close (2026-08-18, user-confirmed)")
  537|     a.append("")
  538|     a.append("Phase E is closed as a **gated measurement**, not a semantic verdict.")
  539|     a.append("")
  540|     a.append("> The experiment falsified the preregistered expectation that supplying")
  541|     a.append("> the engine's range level would make visual SWEEP agreement high.")
  542|     a.append("> It did not establish why.")
  543|     a.append("")
  544|     a.append("| Field | Official state |")
  545|     a.append("|---|---|")
  546|     a.append("| Prediction | failed |")
  547|     a.append("| Measurement | valid |")
  548|     a.append("| Interpretation | unresolved |")
  549|     a.append("| Engine defect | not demonstrated |")
  550|     a.append("| §6.8 | not opened |")
  551|     a.append("| New F-id | none |")
  552|     a.append("| Next experiment | not automatically authorized |")
  553|     a.append("| Verdict token | `RENDERED_PENDING_HUMAN_ADJUDICATION` |")
  554|     a.append("")
  555|     a.append("Arm 1 → Arm 2 (0.143 → 0.286) is information that the engine level")
  556|     a.append("moves agreement, not a causal claim: the human ceiling is underpowered.")
  557|     a.append("The two arms were labelled by **different** agents, so an item-level")
  558|     a.append("V1 change is not the same observer changing their mind when lines appear.")
  559|     a.append("Descriptive paired inventory only (not a mechanism): 185/222 same V1 call;")
  560|     a.append("Arm 1 called a sweep on 25 items, Arm 2 on 35; 23 onto-sweep / 13 off-sweep.")
  561|     a.append("On the 84 engine V1-sweep bars, exact-direction hits were 12 → 22")
  562|     a.append("(13 newly correct, 3 newly wrong). Control sweep-calls were 5 → 12.")
  563|     a.append("Both the extra hits and the extra false calls move together — that is")
  564|     a.append("why the lift can exist and still fall well short of κ ≥ 0.65.")
  565|     a.append("Object-relations CLOSED still does not certify M15-SLR meaning,")
  566|     a.append("TradingView liquidity identity, or economics.")
  567|     a.append("")
  568|     path.parent.mkdir(parents=True, exist_ok=True)
  569|     path.write_text("\n".join(a) + "\n", encoding="utf-8")
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.crt_state_confusion_matrix:build_confusion  scripts/research/crt_state_confusion_matrix.py:688  `def build_confusion(`  - Align resolver bars to engine via source_indices; build matrix.
- scripts.research.visual_state_score:_kappa_cell  scripts/research/visual_state_score.py:115  `def _kappa_cell(y_true: list, y_pred: list, *, ordinal: bool) -> dict:`
TRIVIAL (omitted, <= 4 lines): _fmt_cell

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


============================== PACKET D-0587 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0587 (tier D) - root scripts.research.visual_state_score:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_labels -> _load_jsonl -> score -> score_arm -> _pairs -> question_by_id -> _kappa_cell
- Called from: scripts.research.visual_state_score:llm_vs_human_ceiling

CODE (only these functions are under review; STUBS are context only)
### scripts.research.visual_state_score:main  (scripts/research/visual_state_score.py:572-604)
  572| def main(argv: list[str] | None = None) -> int:
  573|     p = argparse.ArgumentParser(description="Score visual CRT state-fidelity labels")
  574|     p.add_argument("--labels", required=True, help="Directory containing arm1/arm2 label files")
  575|     p.add_argument("--human", default=None, help="Human subsample JSON/JSONL (Arm 1 images)")
  576|     p.add_argument("--manifest", default=None)
  577|     p.add_argument("--out", default=str(ROOT / "reports" / "xauusd_visual_crt_state_fidelity.md"))
  578|     args = p.parse_args(argv)
  579| 
  580|     labels_dir = Path(args.labels)
  581|     manifest_path = Path(args.manifest) if args.manifest else labels_dir.parent / "manifest.json"
  582|     if not manifest_path.is_file():
  583|         raise SystemExit(f"manifest not found: {manifest_path}")
  584|     manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
  585|     arm1 = load_labels(labels_dir, "arm1")
  586|     arm2 = load_labels(labels_dir, "arm2")
  587|     human = None
  588|     if args.human:
  589|         human = _load_jsonl(Path(args.human))
  590|     else:
  591|         for name in ("human.json", "human.jsonl", "human_subsample.jsonl"):
  592|             hp = labels_dir / name
  593|             if hp.is_file():
  594|                 human = _load_jsonl(hp)
  595|                 break
  596|     report = score(manifest, arm1, arm2, human)
  597|     out = Path(args.out)
  598|     write_report(out, report, manifest)
  599|     json_out = out.with_suffix(".json")
  600|     json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
  601|     print(f"wrote {out}")
  602|     print(f"wrote {json_out}")
  603|     print(f"verdict={report['verdict']} delta={report['v1_arm2_minus_arm1']}")
  604|     return 0

### scripts.research.visual_state_score:load_labels  (scripts/research/visual_state_score.py:70-79)
   70| def load_labels(labels_dir: Path, arm: str) -> dict[str, dict]:
   71|     for name in (f"{arm}.jsonl", f"{arm}_labels.jsonl", f"{arm}.json"):
   72|         p = labels_dir / name
   73|         if p.is_file():
   74|             return _load_jsonl(p)
   75|     arm_dir = labels_dir / arm
   76|     if arm_dir.is_dir():
   77|         for p in sorted(arm_dir.glob("*.jsonl")) + sorted(arm_dir.glob("*.json")):
   78|             return _load_jsonl(p)
   79|     return {}

### scripts.research.visual_state_score:_load_jsonl  (scripts/research/visual_state_score.py:47-67)
   47| def _load_jsonl(path: Path) -> dict[str, dict]:
   48|     out: dict[str, dict] = {}
   49|     text = path.read_text(encoding="utf-8").strip()
   50|     if not text:
   51|         return out
   52|     if text[0] == "[":
   53|         rows = json.loads(text)
   54|     elif text[0] == "{":
   55|         # single object or concatenated objects / jsonl
   56|         try:
   57|             parsed = json.loads(text)
   58|             rows = parsed if isinstance(parsed, list) else [parsed]
   59|         except json.JSONDecodeError:
   60|             rows = [json.loads(line) for line in text.splitlines() if line.strip()]
   61|     else:
   62|         rows = [json.loads(line) for line in text.splitlines() if line.strip()]
   63|     for row in rows:
   64|         iid = row.get("item_id")
   65|         if iid:
   66|             out[str(iid)] = row
   67|     return out

### scripts.research.visual_state_score:score  (scripts/research/visual_state_score.py:307-363)
  307| def score(
  308|     manifest: dict,
  309|     arm1: dict[str, dict],
  310|     arm2: dict[str, dict],
  311|     human: dict[str, dict] | None = None,
  312| ) -> dict:
  313|     s1 = score_arm(manifest, arm1, "arm1")
  314|     s2 = score_arm(manifest, arm2, "arm2")
  315|     d_v1 = None
  316|     k1 = s1["questions"]["v1"].get("kappa")
  317|     k2 = s2["questions"]["v1"].get("kappa")
  318|     if k1 is not None and k2 is not None:
  319|         d_v1 = float(k2) - float(k1)
  320|     a1 = _as_id_set(manifest.get("arm1_labeler"))
  321|     a2 = _as_id_set(manifest.get("arm2_labeler"))
  322|     independence = {
  323|         "arm1_labeler": manifest.get("arm1_labeler"),
  324|         "arm2_labeler": manifest.get("arm2_labeler"),
  325|         "distinct": bool(a1 and a2 and a1.isdisjoint(a2)),
  326|         "n_arm1_agents": len(a1),
  327|         "n_arm2_agents": len(a2),
  328|     }
  329|     ceiling = llm_vs_human_ceiling(human, arm1) if human else None
  330|     arm2_low = k2 is not None and float(k2) < 0.65
  331|     ceil_v1 = (ceiling or {}).get("questions", {}).get("v1") or {}
  332|     ceil_ok = ceil_v1.get("status") == "SCORED" and (ceil_v1.get("kappa") or 0) >= 0.5
  333|     applied = {
  334|         "v1_arm1_in_predicted_band": k1 is not None and 0.15 <= float(k1) <= 0.35,
  335|         "v1_arm2_ge_0_65": k2 is not None and float(k2) >= 0.65,
  336|         "delta_ge_0_30": d_v1 is not None and float(d_v1) >= 0.30,
  337|         "control_fp_arm1_ge_0_20": (s1.get("control_fp") or {}).get("rate") is not None
  338|         and float(s1["control_fp"]["rate"]) >= 0.20,
  339|         "ceiling_v1_status": ceil_v1.get("status"),
  340|         "semantic_review_authorized": bool(arm2_low and ceil_ok),
  341|         "branch": (
  342|             "Arm 2 also low, but the V1 ceiling is not a scored κ≥0.5, "
  343|             "so the §6.8 review branch is NOT authorized. "
  344|             "The level-choice branch is also not taken (Arm 2 was not high "
  345|             "and the delta was not ≥ +0.30). V2/V3/V4 INSUFFICIENT as predicted. "
  346|             "Control observer-positive rate is not ≥20%."
  347|         ),
  348|     }
  349|     return {
  350|         "verdict": VERDICT,
  351|         "authority": "research/docs only — VISUAL claim, never self-certified",
  352|         "arm1": s1,
  353|         "arm2": s2,
  354|         "v1_arm2_minus_arm1": d_v1,
  355|         "arm_independence": independence,
  356|         "llm_vs_human_ceiling": ceiling,
  357|         "applied_interpretation": applied,
  358|         "control_balance": manifest.get("control_balance"),
  359|         "config_consistency": manifest.get("config_consistency"),
  360|         "mismatches": mismatch_dossier(manifest, arm1, "arm1")
  361|         + mismatch_dossier(manifest, arm2, "arm2"),
  362|         "n_manifest_items": len(manifest.get("items") or []),
  363|     }

### scripts.research.visual_state_score:score_arm  (scripts/research/visual_state_score.py:193-231)
  193| def score_arm(manifest: dict, labels: dict[str, dict], arm: str) -> dict:
  194|     items = manifest["items"]
  195|     out: dict = {"arm": arm, "n_labeled": len(labels), "questions": {}, "control_fp": {}}
  196|     for q in QUESTIONS:
  197|         y_t, y_p, src, used = _pairs(items, labels, q["id"])
  198|         cell = _kappa_cell(y_t, y_p, ordinal=q["ordinal"])
  199|         cell["confusion"] = _confusion_shim(y_t, y_p, src, mode=f"{arm}_{q['id']}")
  200|         # Split on overlaps_prior_item (frozen in the prereg).
  201|         for flag, name in ((True, "overlapping"), (False, "isolated")):
  202|             yt = [a for a, it in zip(y_t, used) if bool(it.get("overlaps_prior_item")) is flag]
  203|             yp = [b for b, it in zip(y_p, used) if bool(it.get("overlaps_prior_item")) is flag]
  204|             cell[name] = _kappa_cell(yt, yp, ordinal=q["ordinal"])
  205|         out["questions"][q["id"]] = cell
  206| 
  207|         # Role-conditional: positives vs controls for V1 (the load-bearing cell).
  208|         if q["id"] == "v1":
  209|             for role in ("positive", "control"):
  210|                 yt = [a for a, it in zip(y_t, used) if it.get("role") == role]
  211|                 yp = [b for b, it in zip(y_p, used) if it.get("role") == role]
  212|                 out["questions"][q["id"]][f"{role}_only"] = _kappa_cell(yt, yp, ordinal=q["ordinal"])
  213| 
  214|     # Control false-positive rate: observer calls a sweep (not neither) on engine-silent bars.
  215|     v1_fp = 0
  216|     v1_ctl = 0
  217|     for it in items:
  218|         if it.get("role") != "control":
  219|             continue
  220|         lab = labels.get(it["item_id"])
  221|         if not lab or "v1" not in lab:
  222|             continue
  223|         v1_ctl += 1
  224|         if str(lab["v1"]).strip().lower() in ("above", "below"):
  225|             v1_fp += 1
  226|     out["control_fp"] = {
  227|         "n_controls_labeled": v1_ctl,
  228|         "observer_sweep_calls": v1_fp,
  229|         "rate": (v1_fp / v1_ctl) if v1_ctl else None,
  230|     }
  231|     return out

### scripts.research.visual_state_score:_pairs  (scripts/research/visual_state_score.py:140-159)
  140| def _pairs(manifest_items: list[dict], labels: dict[str, dict], qid: str) -> tuple[list, list, list[int], list[dict]]:
  141|     y_true: list = []
  142|     y_pred: list = []
  143|     src: list[int] = []
  144|     used: list[dict] = []
  145|     q = question_by_id(qid)
  146|     codes = q["codes"]
  147|     for i, it in enumerate(manifest_items):
  148|         lab = labels.get(it["item_id"])
  149|         if not lab:
  150|             continue
  151|         pred_raw = str(lab.get(qid, "")).strip().lower()
  152|         if pred_raw not in codes:
  153|             continue
  154|         true_raw = it["answers"][qid]
  155|         y_true.append(codes[true_raw])
  156|         y_pred.append(codes[pred_raw])
  157|         src.append(i)
  158|         used.append(it)
  159|     return y_true, y_pred, src, used

### scripts.research.visual_state_score:_kappa_cell  (scripts/research/visual_state_score.py:115-137)
  115| def _kappa_cell(y_true: list, y_pred: list, *, ordinal: bool) -> dict:
  116|     n = len(y_true)
  117|     counts = Counter(y_true)
  118|     minority = min(counts.values()) if counts else 0
  119|     if n < MIN_CELL_N or minority < MIN_CELL_N:
  120|         return {
  121|             "n": n,
  122|             "minority_n": minority,
  123|             "status": "INSUFFICIENT",
  124|             "kappa": None,
  125|             "raw_agreement": None,
  126|         }
  127|     w = "linear" if ordinal else None
  128|     k = cohen_kappa(y_true, y_pred, weights=w)
  129|     agree = sum(1 for a, b in zip(y_true, y_pred) if a == b) / n
  130|     return {
  131|         "n": n,
  132|         "minority_n": minority,
  133|         "status": "SCORED",
  134|         "kappa": float(k),
  135|         "raw_agreement": float(agree),
  136|         "weights": "linear" if ordinal else "nominal",
  137|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research.visual_state_score:write_report  scripts/research/visual_state_score.py:373  `def write_report(path: Path, report: dict, manifest: dict) -> None:`
- scripts.research.visual_state_score:_as_id_set  scripts/research/visual_state_score.py:261  `def _as_id_set(val) -> set[str]:`
- scripts.research.visual_state_score:llm_vs_human_ceiling  scripts/research/visual_state_score.py:269  `def llm_vs_human_ceiling(`  - Cohen's κ between human and LLM on the same items (Arm 1 images).
- scripts.research.visual_state_score:mismatch_dossier  scripts/research/visual_state_score.py:234  `def mismatch_dossier(manifest: dict, labels: dict[str, dict], arm: str) -> list[dict]:`
- scripts.research.visual_state_score:_confusion_shim  scripts/research/visual_state_score.py:162  `def _confusion_shim(y_true: list, y_pred: list, src: list[int], *, mode: str) -> dict:`  - CSV-loader shim: aligned label lists + identity source_indices.
- scripts.research.visual_state_score:cohen_kappa  scripts/research/visual_state_score.py:82  `def cohen_kappa(y_true: list, y_pred: list, *, weights: str | None) -> float:`  - Cohen's κ. `weights` is None (nominal) or 'linear'.
TRIVIAL (omitted, <= 4 lines): question_by_id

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


============================== PACKET D-0600 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0600 (tier D) - root scripts.research.xauusd_episode_semantic_reconstruction:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_csv -> _pipeline_frame -> _run_crt -> _series_context_from_arr -> _select_episodes -> _reconstruct_one -> _feat_map_at
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.xauusd_episode_semantic_reconstruction:main  (scripts/research/xauusd_episode_semantic_reconstruction.py:670-766)
  670| def main() -> int:
  671|     ap = argparse.ArgumentParser(description=__doc__)
  672|     ap.add_argument("--csv", type=Path, default=ROOT / "data" / "mt5" / "XAUUSD_M15.csv")
  673|     ap.add_argument(
  674|         "--out",
  675|         type=Path,
  676|         default=ROOT / "results" / "research" / "xauusd_episode_semantic_reconstruction",
  677|     )
  678|     args = ap.parse_args()
  679|     args.out.mkdir(parents=True, exist_ok=True)
  680| 
  681|     print("Loading corpus…", args.csv)
  682|     df = _load_csv(args.csv)
  683|     print(f"  bars={len(df)} {df['timestamp'].iloc[0]} → {df['timestamp'].iloc[-1]}")
  684| 
  685|     print("FeaturePipeline…")
  686|     enriched, arr, key_to_i = _pipeline_frame(df)
  687|     print(f"  feature rows={len(arr)}")
  688| 
  689|     print("CRT runtime…")
  690|     events, state_by_idx, action_by_idx = _run_crt(df)
  691|     print(f"  interesting events={len(events)}")
  692| 
  693|     print("Semantic layers…")
  694|     encoder = FeatureStateEncoder()
  695|     mag_encoder = MagnitudeStateEncoder(state_encoder=encoder)
  696|     series_context = _series_context_from_arr(arr)
  697|     ctx_builder = MarketContextBuilder(encoder)
  698|     shape_clf = MarketShapeClassifier(ctx_builder)
  699|     evidence_builder = ModelEvidenceBuilder()
  700| 
  701|     # production-ish engine config for model testimony (read-only)
  702|     from config_layer.production_config import get_prod_metadata
  703| 
  704|     meta = get_prod_metadata()
  705|     eng_cfg = dict(meta.get("engine_runner") or {})
  706|     eng_cfg.update(meta.get("decision_engine") or {})
  707|     if "feature_cluster_similarity" not in eng_cfg:
  708|         eng_cfg["feature_cluster_similarity"] = meta.get("engine_runner", {}).get("feature_cluster_similarity") or {
  709|             "cluster_min_n": 1,
  710|             "cluster_spread_max": 1.0,
  711|         }
  712|     try:
  713|         feature_cluster_similarity = get_zone_gate()
  714|     except Exception:
  715|         feature_cluster_similarity = None
  716| 
  717|     episodes = _select_episodes(df, events, state_by_idx, arr, key_to_i)
  718|     print(f"Selected episodes={len(episodes)}")
  719| 
  720|     reconstructions = []
  721|     for ep in episodes:
  722|         print(" ", ep["id"], ep["kind"], ep["anchor_idx"])
  723|         rec = _reconstruct_one(
  724|             ep, df, arr, key_to_i, state_by_idx, action_by_idx,
  725|             encoder, mag_encoder, series_context,
  726|             ctx_builder, shape_clf, evidence_builder, feature_cluster_similarity, eng_cfg,
  727|         )
  728|         reconstructions.append(rec)
  729| 
  730|     # Cross-episode synthesis of missing dimensions
  731|     missing = _synthesize_missing_dimensions(reconstructions, encoder)
  732| 
  733|     payload = {
  734|         "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  735|         "corpus": {
  736|             "path": str(args.csv.as_posix()),
  737|             "sha256": _sha256(args.csv),
  738|             "n_bars": len(df),
  739|             "start": str(df["timestamp"].iloc[0]),
  740|             "end": str(df["timestamp"].iloc[-1]),
  741|         },
  742|         "active_version": get_active_version(),
  743|         "surfaces_used": [
  744|             "FeaturePipeline/CANONICAL_FEATURES",
  745|             "FeatureStateEncoder",
  746|             "MagnitudeStateEncoder(O6/O7/O18 shadow)",
  747|             "research.episode_propositions(O11/O12 Phase 2B)",
  748|             "research.episode_agreement(O14 Phase 2C AGR-v0)",
  749|             "MarketContextBuilder",
  750|             "MarketShapeClassifier",
  751|             "CRTEngine+HTFBuilder(htf=4)",
  752|             "ModelEvidenceBuilder(crt,gaussian,feature_cluster_similarity,rr)",
  753|         ],
  754|         "explicitly_not_used": ["CPR", "new_indicators", "fusion_weights", "risk_tables"],
  755|         "episodes": reconstructions,
  756|         "missing_semantic_dimensions": missing,
  757|         "production_behavior_changed": False,
  758|     }
  759| 
  760|     json_path = args.out / "episodes.json"
  761|     md_path = args.out / "reconstruction.md"
  762|     json_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
  763|     md_path.write_text(_render_md(payload), encoding="utf-8")
  764|     print("Wrote", json_path)
  765|     print("Wrote", md_path)
  766|     return 0

### scripts.research.xauusd_episode_semantic_reconstruction:_load_csv  (scripts/research/xauusd_episode_semantic_reconstruction.py:57-62)
   57| def _load_csv(path: Path) -> pd.DataFrame:
   58|     df = pd.read_csv(path)
   59|     df["timestamp"] = pd.to_datetime(df["timestamp"])
   60|     for c in ("open", "high", "low", "close", "volume"):
   61|         df[c] = pd.to_numeric(df[c], errors="coerce")
   62|     return df.dropna(subset=["open", "high", "low", "close"]).reset_index(drop=True)

### scripts.research.xauusd_episode_semantic_reconstruction:_pipeline_frame  (scripts/research/xauusd_episode_semantic_reconstruction.py:65-77)
   65| def _pipeline_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, dict[str, int]]:
   66|     pipe = FeaturePipeline(
   67|         df[["timestamp", "open", "high", "low", "close", "volume"]].copy()
   68|     )
   69|     enriched, vectors = pipe.run()
   70|     arr = np.asarray(vectors, dtype=np.float64)
   71|     enriched = enriched.copy()
   72|     enriched["timestamp"] = pd.to_datetime(enriched["timestamp"])
   73|     key_to_i = {
   74|         ts.strftime("%Y-%m-%d %H:%M:%S"): i
   75|         for i, ts in enumerate(enriched["timestamp"])
   76|     }
   77|     return enriched, arr, key_to_i

### scripts.research.xauusd_episode_semantic_reconstruction:_run_crt  (scripts/research/xauusd_episode_semantic_reconstruction.py:92-146)
   92| def _run_crt(df: pd.DataFrame) -> tuple[list[dict], list[str], dict[int, dict]]:
   93|     """Return (events, state_path per bar index raw, event_by_idx)."""
   94|     cfg = load_prod_config_from_registry(get_active_version(), "XAUUSD")
   95|     engine = CRTEngine.from_production(cfg)
   96|     htf = HTFBuilder(4, "XAUUSD")
   97|     init = False
   98|     state_by_idx: dict[int, str] = {}
   99|     events: list[dict] = []
  100|     action_by_idx: dict[int, dict] = {}
  101| 
  102|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  103|     _bar_frame = BarFeatureFrame.from_ohlcv_df(df)
  104|     for i, row in df.iterrows():
  105|         candle = Candle(
  106|             timestamp=row["timestamp"].to_pydatetime()
  107|             if hasattr(row["timestamp"], "to_pydatetime")
  108|             else row["timestamp"],
  109|             open=float(row["open"]),
  110|             high=float(row["high"]),
  111|             low=float(row["low"]),
  112|             close=float(row["close"]),
  113|             volume=float(row["volume"] or 0),
  114|             index=int(i),
  115|         )
  116|         completed = htf.push(candle)
  117|         if not init:
  118|             if completed:
  119|                 engine.initialise_range(htf.seed_candles(), htf.current_htf_id, "UNKNOWN")
  120|                 init = True
  121|             else:
  122|                 state_by_idx[int(i)] = "WARMUP"
  123|                 continue
  124|         before = engine.state.current_state.name
  125|         action = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  126|         after = engine.state.current_state.name
  127|         state_by_idx[int(i)] = after
  128|         act = action.get("action") if isinstance(action, dict) else str(action)
  129|         rec = {
  130|             "idx": int(i),
  131|             "ts": str(row["timestamp"]),
  132|             "action": act,
  133|             "state_before": before,
  134|             "state_after": after,
  135|             "direction": engine.state.direction.name if engine.state.direction else None,
  136|             "close": float(row["close"]),
  137|             "high": float(row["high"]),
  138|             "low": float(row["low"]),
  139|             "open": float(row["open"]),
  140|             "atr": float(engine.state.atr_abs or 0),
  141|             "reason": action.get("reason") if isinstance(action, dict) else None,
  142|         }
  143|         if act not in ("NONE", None) or before != after:
  144|             events.append(rec)
  145|             action_by_idx[int(i)] = rec
  146|     return events, state_by_idx, action_by_idx

### scripts.research.xauusd_episode_semantic_reconstruction:_series_context_from_arr  (scripts/research/xauusd_episode_semantic_reconstruction.py:320-330)
  320| def _series_context_from_arr(arr: np.ndarray) -> dict[str, list[float]]:
  321|     """Full-corpus series for percentile magnitude bands (O7/O18). No new formulas."""
  322|     idx = {name: i for i, name in enumerate(CANONICAL_FEATURES)}
  323|     out: dict[str, list[float]] = {}
  324|     for name in ("atr", "momentum_score"):
  325|         j = idx.get(name)
  326|         if j is None:
  327|             continue
  328|         col = arr[:, j]
  329|         out[name] = [float(x) for x in col if np.isfinite(x)]
  330|     return out

### scripts.research.xauusd_episode_semantic_reconstruction:_select_episodes  (scripts/research/xauusd_episode_semantic_reconstruction.py:211-304)
  211| def _select_episodes(
  212|     df: pd.DataFrame,
  213|     events: list[dict],
  214|     state_by_idx: dict[int, str],
  215|     arr: np.ndarray,
  216|     key_to_i: dict[str, int],
  217| ) -> list[dict]:
  218|     """Pick meaningful episodes from CRT + price structure (existing surfaces only)."""
  219|     n = len(df)
  220|     atr14 = pd.Series(df["close"]).diff().abs().rolling(14).mean().to_numpy()  # rough for ranking only
  221|     # better: use pipeline atr if available
  222|     body = (df["close"] - df["open"]).abs().to_numpy()
  223|     rng = (df["high"] - df["low"]).to_numpy() + 1e-12
  224|     body_atr = np.full(n, np.nan)
  225|     for i in range(n):
  226|         key = pd.Timestamp(df.loc[i, "timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
  227|         j = key_to_i.get(key)
  228|         if j is not None and j < len(arr):
  229|             # atr in vector is relative; use candle range / body for episode ranking
  230|             body_atr[i] = body[i] / max(rng[i], 1e-9)
  231| 
  232|     candidates: list[dict] = []
  233| 
  234|     # 1) Largest body expansions (top 5 unique days)
  235|     order = np.argsort(-np.nan_to_num(body / (pd.Series(rng).rolling(14, min_periods=1).median().to_numpy() + 1e-9)))
  236|     seen_days = set()
  237|     for i in order[:200]:
  238|         day = str(df.loc[int(i), "timestamp"])[:10]
  239|         if day in seen_days:
  240|             continue
  241|         seen_days.add(day)
  242|         candidates.append({
  243|             "id": f"EXPANSION_BAR_{day}",
  244|             "kind": "large_body_expansion",
  245|             "anchor_idx": int(i),
  246|             "why": "largest body/range among remaining days — structural expansion candle",
  247|         })
  248|         if len([c for c in candidates if c["kind"] == "large_body_expansion"]) >= 3:
  249|             break
  250| 
  251|     # 2) CRT terminal events
  252|     for ev in events:
  253|         if ev["action"] in ("TRADE_OPENED", "FILTER_REJECTED", "RETEST_CONFIRMED", "EXPANSION_CONFIRMED"):
  254|             candidates.append({
  255|                 "id": f"CRT_{ev['action']}_{ev['ts'].replace(':','').replace(' ','_')}",
  256|                 "kind": f"crt_{ev['action'].lower()}",
  257|                 "anchor_idx": ev["idx"],
  258|                 "why": f"CRT runtime event {ev['action']} dir={ev.get('direction')}",
  259|                 "crt_event": ev,
  260|             })
  261| 
  262|     # 3) Long EXPANSION dwells: contiguous EXPANSION runs length >= 20
  263|     run_start = None
  264|     for i in range(n):
  265|         st = state_by_idx.get(i, "WARMUP")
  266|         if st == "EXPANSION":
  267|             if run_start is None:
  268|                 run_start = i
  269|         else:
  270|             if run_start is not None and i - run_start >= 20:
  271|                 mid = (run_start + i - 1) // 2
  272|                 candidates.append({
  273|                     "id": f"EXPANSION_DWELL_{run_start}_{i-1}",
  274|                     "kind": "expansion_dwell",
  275|                     "anchor_idx": mid,
  276|                     "why": f"contiguous CRT EXPANSION dwell bars {run_start}..{i-1} (len={i-run_start})",
  277|                     "dwell": [run_start, i - 1],
  278|                 })
  279|             run_start = None
  280|     if run_start is not None and n - run_start >= 20:
  281|         mid = (run_start + n - 1) // 2
  282|         candidates.append({
  283|             "id": f"EXPANSION_DWELL_{run_start}_{n-1}",
  284|             "kind": "expansion_dwell",
  285|             "anchor_idx": mid,
  286|             "why": f"contiguous CRT EXPANSION dwell to EOF len={n-run_start}",
  287|             "dwell": [run_start, n - 1],
  288|         })
  289| 
  290|     # Dedup by anchor proximity (keep first of each 8-bar cluster per kind family)
  291|     candidates.sort(key=lambda c: (c["anchor_idx"], c["kind"]))
  292|     kept: list[dict] = []
  293|     last_idx = -999
  294|     for c in candidates:
  295|         if abs(c["anchor_idx"] - last_idx) < 8 and c["kind"] == (kept[-1]["kind"] if kept else None):
  296|             continue
  297|         # limit total
  298|         if len(kept) >= 12:
  299|             break
  300|         kept.append(c)
  301|         last_idx = c["anchor_idx"]
  302| 
  303|     # Prefer diversity: ensure we have at least one of key kinds if present
  304|     return kept[:10]

### scripts.research.xauusd_episode_semantic_reconstruction:_reconstruct_one  (scripts/research/xauusd_episode_semantic_reconstruction.py:333-640)
  333| def _reconstruct_one(
  334|     ep: dict,
  335|     df: pd.DataFrame,
  336|     arr: np.ndarray,
  337|     key_to_i: dict[str, int],
  338|     state_by_idx: dict[int, str],
  339|     action_by_idx: dict[int, dict],
  340|     encoder: FeatureStateEncoder,
  341|     mag_encoder: MagnitudeStateEncoder,
  342|     series_context: dict[str, list[float]],
  343|     ctx_builder: MarketContextBuilder,
  344|     shape_clf: MarketShapeClassifier,
  345|     evidence_builder: ModelEvidenceBuilder,
  346|     feature_cluster_similarity,
  347|     eng_cfg: dict,
  348| ) -> dict[str, Any]:
  349|     i = ep["anchor_idx"]
  350|     row = df.loc[i]
  351|     window = df.loc[max(0, i - 8): min(len(df) - 1, i + 8)]
  352|     feat = _feat_map_at(df, arr, key_to_i, i)
  353| 
  354|     market = {
  355|         "anchor_ts": str(row["timestamp"]),
  356|         "ohlc": {
  357|             "o": float(row["open"]),
  358|             "h": float(row["high"]),
  359|             "l": float(row["low"]),
  360|             "c": float(row["close"]),
  361|             "v": float(row["volume"] or 0),
  362|         },
  363|         "local_path": {
  364|             "close_start": float(window.iloc[0]["close"]),
  365|             "close_end": float(window.iloc[-1]["close"]),
  366|             "range_high": float(window["high"].max()),
  367|             "range_low": float(window["low"].min()),
  368|             "net_move": float(window.iloc[-1]["close"] - window.iloc[0]["close"]),
  369|             "bars": int(len(window)),
  370|         },
  371|         "narrative_seed": (
  372|             f"Bar {i} @ {row['timestamp']}: O={row['open']:.2f} H={row['high']:.2f} "
  373|             f"L={row['low']:.2f} C={row['close']:.2f}; "
  374|             f"±8-bar net={window.iloc[-1]['close']-window.iloc[0]['close']:.2f} "
  375|             f"path high/low={window['high'].max():.2f}/{window['low'].min():.2f}"
  376|         ),
  377|     }
  378| 
  379|     out: dict[str, Any] = {
  380|         "episode_id": ep["id"],
  381|         "kind": ep["kind"],
  382|         "why_selected": ep["why"],
  383|         "market": market,
  384|         "crt": {
  385|             "state": state_by_idx.get(i, "UNKNOWN"),
  386|             "event": action_by_idx.get(i),
  387|             "nearby_events": [
  388|                 action_by_idx[k]
  389|                 for k in range(max(0, i - 5), min(len(df), i + 6))
  390|                 if k in action_by_idx
  391|             ],
  392|         },
  393|         "canonical_features": None,
  394|         "feature_states": None,
  395|         "magnitude_states": None,
  396|         "market_context": None,
  397|         "market_shape": None,
  398|         "model_evidence": None,
  399|         "agreement": None,
  400|         "unexplained": [],
  401|         "errors": [],
  402|     }
  403| 
  404|     if feat is None:
  405|         out["errors"].append("no_feature_vector_for_anchor (warmup/finalize drop)")
  406|         out["unexplained"].append(
  407|             "Anchor bar has no 39-dim vector — finalize warmup or timestamp mismatch; "
  408|             "market OHLC exists but canonical representation is absent."
  409|         )
  410|         return out
  411| 
  412|     out["canonical_features"] = {
  413|         "continuous_snapshot": _continuous_snapshot(feat),
  414|         "stateful_raw": {k: feat.get(k) for k in encoder.vector_bound_features if k in feat},
  415|     }
  416| 
  417|     # Feature states + Phase 2A magnitude states + context + shape
  418|     try:
  419|         states = encoder.classify(feat)
  420|         out["feature_states"] = states
  421|         try:
  422|             out["magnitude_states"] = mag_encoder.classify_features(
  423|                 feat, series_context=series_context
  424|             )
  425|         except Exception as mag_exc:
  426|             out["errors"].append(f"magnitude_states:{mag_exc}")
  427|             out["magnitude_states"] = None
  428|         # L4: merge magnitude twins into context when available (never invent them).
  429|         mag = out.get("magnitude_states") or None
  430|         if mag:
  431|             ctx = ctx_builder.build_with_magnitude(states, mag)
  432|         else:
  433|             ctx = ctx_builder.build(states)
  434|         out["market_context"] = {
  435|             "signature": ctx.signature,
  436|             "context_hash": ctx.context_hash,
  437|             "describe": ctx.describe(),
  438|             "dimensions": ctx.dimensions,  # flat substrate for shape / legacy
  439|             "dimensions_flat": ctx.dimensions,
  440|             "dimension_records": {
  441|                 cat: rec.to_dict() for cat, rec in ctx.dimension_records.items()
  442|             },
  443|             "completeness": ctx.completeness,
  444|             "completeness_ratio": ctx.completeness_ratio,
  445|             "unknown_dimensions": list(ctx.unknown_dimensions),
  446|             "unresolved_continuous": list(ctx.unresolved_continuous),
  447|             "provenance": list(ctx.provenance),
  448|             "temporal": ctx.temporal.to_dict() if ctx.temporal else None,
  449|             "x_markers": list(ctx.x_markers),
  450|         }
  451|         shape = shape_clf.classify_context(ctx)
  452|         out["market_shape"] = {
  453|             "shape_id": shape.shape_id,
  454|             "name": shape.name,
  455|             "family": shape.family,
  456|             "label": shape.label,
  457|             "matched": shape.matched,
  458|             "projected_signature": shape.projected_signature,
  459|             "x_markers": list(shape.x_markers),
  460|         }
  461|     except Exception as exc:
  462|         out["errors"].append(f"semantic_layers:{exc}")
  463| 
  464|     # Model evidence (L7 testimony) — CRT story surfaces kept separate from scores
  465|     direction = 1
  466|     crt_dir_raw = None
  467|     if out["crt"].get("event") and out["crt"]["event"].get("direction") == "SHORT":
  468|         direction = -1
  469|         crt_dir_raw = "SHORT"
  470|     elif out["crt"].get("event") and out["crt"]["event"].get("direction") == "LONG":
  471|         direction = 1
  472|         crt_dir_raw = "LONG"
  473|     try:
  474|         er = _engine_results(feat, direction, feature_cluster_similarity, eng_cfg)
  475|         # ensure rr has required fields
  476|         if "candle_polarity" not in er["rr"]:
  477|             er["rr"]["candle_polarity"] = float(er["rr"].get("score", 0.5))
  478|         if "semantic" not in er["rr"]:
  479|             er["rr"]["semantic"] = "candle_structure_quality"
  480|         # crt must expose score
  481|         if "score" not in er["crt"]:
  482|             er["crt"]["score"] = float(er["crt"].get("final", er["crt"].get("structure", 0.0)) or 0.0)
  483|         # Story snapshot for relationship fields (does not alter scores)
  484|         trend = (out.get("feature_states") or {}).get("trend_bias")
  485|         shape_name = (out.get("market_shape") or {}).get("name")
  486|         story = {
  487|             "crt_state": out["crt"].get("state"),
  488|             "crt_direction": crt_dir_raw,
  489|             "context_direction": trend,
  490|             "shape_name": shape_name,
  491|             "shape_direction": shape_name,
  492|         }
  493|         evset = evidence_builder.build(er, story=story)
  494|         out["model_evidence"] = {
  495|             "signature": evset.signature,
  496|             "evidence_hash": evset.evidence_hash,
  497|             "describe": evset.describe(),
  498|             "absent": list(evset.absent),
  499|             "absent_records": dict(evset.absent_records),
  500|             "x_markers": list(evset.x_markers),
  501|             "provenance": list(evset.provenance),
  502|             "story_snapshot": evset.story_snapshot,
  503|             "crt_story": evset.crt_story,
  504|             "crt_testimony": evset.crt_testimony,
  505|             "values": {
  506|                 mid: {
  507|                     "value": ev.value,
  508|                     "score": ev.value,
  509|                     "semantic": ev.semantic,
  510|                     "score_semantics": ev.score_semantics,
  511|                     "question": ev.question,
  512|                     "reason": ev.reason,
  513|                     "status": ev.status,
  514|                     "producer": ev.producer,
  515|                     "availability": ev.availability,
  516|                     "direction": ev.direction,
  517|                     "applicability": ev.applicability,
  518|                     "relationship_to_story": ev.relationship_to_story,
  519|                     "story_refs": dict(ev.story_refs),
  520|                     "provenance": ev.provenance,
  521|                 }
  522|                 for mid, ev in evset.evidence.items()
  523|             },
  524|             "raw_engine_results": {
  525|                 k: {kk: vv for kk, vv in v.items() if kk in ("score", "candle_polarity", "reason", "semantic", "passed")}
  526|                 for k, v in er.items()
  527|             },
  528|         }
  529|     except Exception as exc:
  530|         out["errors"].append(f"model_evidence:{exc}")
  531| 
  532|     # Phase 2B propositions + Phase 2C Agreement fold (O14). Conflict preserved under AGR-v0.
  533|     try:
  534|         out["propositions"] = propositions_to_jsonable(build_propositions(out))
  535|         folded = attach_agreement(out, ensure_propositions=False)
  536|         out["propositions"] = folded["propositions"]
  537|         out["agreement_object"] = folded["agreement_object"]
  538|         out["agreement"] = folded["agreement"]
  539|         # Morphology note that is not an O11/O12 proposition — keep as diagnostic tension only
  540|         crt_s = out["crt"]["state"]
  541|         if crt_s == "RANGE" and body_atr_like(feat) > 0.7:
  542|             out["agreement"]["tension"] = list(out["agreement"].get("tension") or []) + [
  543|                 "Large body/range bar while CRT state=RANGE — expansion morphology without CRT expansion state"
  544|             ]
  545|     except Exception as agr_exc:
  546|         out["errors"].append(f"agreement:{agr_exc}")
  547|         out["propositions"] = out.get("propositions") or []
  548|         out["agreement_object"] = None
  549|         out["agreement"] = {
  550|             "aligned": [],
  551|             "tension": [f"agreement_build_failed:{agr_exc}"],
  552|             "silent": [],
  553|             "verdict": "BREAK",
  554|             "policy_version": "AGR-v0",
  555|             "note": "build_failed",
  556|         }
  557| 
  558|     # Unexplained dimensions (from continuous remainder + X_ markers + CRT gaps)
  559|     unex = []
  560|     cont = encoder.continuous_features
  561|     mag = out.get("magnitude_states") or {}
  562|     interpreted_sources = {
  563|         "body_ratio": mag.get("body_commitment"),
  564|         "atr": mag.get("atr_magnitude"),
  565|         "momentum_score": mag.get("momentum_magnitude"),
  566|     }
  567|     still_raw = [
  568|         f for f in cont
  569|         if f not in interpreted_sources
  570|         or not interpreted_sources[f]
  571|         or str(interpreted_sources[f]).startswith("X_")
  572|     ]
  573|     # O6/O7/O18 twin states cover three continuous measurements without removing them from the vector
  574|     covered_mag = [
  575|         f"{src}→{st}"
  576|         for src, st in interpreted_sources.items()
  577|         if st and not str(st).startswith("X_")
  578|     ]
  579|     if covered_mag:
  580|         unex.append(
  581|             f"MAGNITUDE_STATES_PHASE2A: interpreted {covered_mag} "
  582|             f"(shadow FM-071/072/073; continuous vector slots remain for math)"
  583|         )
  584|     unex.append(
  585|         f"CONTINUOUS_UNINTERPRETED: {len(still_raw)}/{len(cont)} continuous features still lack "
  586|         f"magnitude twins or declared states, e.g. {list(still_raw)[:12]}…"
  587|     )
  588|     if out.get("market_context") and out["market_context"].get("x_markers"):
  589|         unex.append(f"X_MARKERS in context: {out['market_context']['x_markers']}")
  590|     if out.get("market_shape") and not out["market_shape"].get("matched"):
  591|         unex.append(
  592|             f"SHAPE_UNNAMED: fine id {out['market_shape'].get('shape_id')} matched no coarse predicate "
  593|             f"(recurring structure without human family name)"
  594|         )
  595|     if out["crt"]["state"] == "RANGE" and ep["kind"] == "large_body_expansion":
  596|         unex.append(
  597|             "CRT_RANGE_VS_EXPANSION_CANDLE: market printed expansion-scale body but CRT remained RANGE "
  598|             "(state machine did not enter DISPLACEMENT/EXPANSION)"
  599|         )
  600|     if feat.get("volume_spike", 0) == 0 and ep["kind"] == "large_body_expansion":
  601|         unex.append(
  602|             "EXPANSION_WITHOUT_VOLUME_SPIKE: large body event without volume_spike=1 — "
  603|             "participation channel not semantically tied to expansion event"
  604|         )
  605|     # wick geometry not in 39-dim (mature audit known gap)
  606|     unex.append(
  607|         "WICK_GEOMETRY_NON_VECTOR: upper_wick/lower_wick/price_position may be pipeline-computed "
  608|         "but are not first-class 39-dim semantic states (known representational gap)"
  609|     )
  610|     # session vs move — temporal contract: observed vs causality (UNKNOWN is explicit closure)
  611|     temporal = (out.get("market_context") or {}).get("temporal") or {}
  612|     sess = temporal.get("session_state") or (out.get("feature_states") or {}).get("session")
  613|     if sess is not None:
  614|         unex.append(
  615|             f"SESSION_STATE={sess}: observed_time_context labeled; "
  616|             f"inferred_episode_causality={temporal.get('causality', 'UNKNOWN')} "
  617|             f"(session is not auto-cause; single owner=session_classifier)"
  618|         )
  619|     # L4 completeness note
  620|     mc = out.get("market_context") or {}
  621|     if mc.get("completeness"):
  622|         unex.append(
  623|             f"CONTEXT_CONTRACT: completeness={mc.get('completeness')} "
  624|             f"ratio={mc.get('completeness_ratio')}; "
  625|             f"unknown_dimensions={mc.get('unknown_dimensions')}; "
  626|             f"unresolved_continuous_n={len(mc.get('unresolved_continuous') or [])}"
  627|         )
  628|     # L7 CRT story vs testimony separation
  629|     me = out.get("model_evidence") or {}
  630|     if me.get("crt_story") is not None or me.get("crt_testimony") is not None:
  631|         unex.append(
  632|             f"CRT_STORY_VS_TESTIMONY: story={me.get('crt_story')}; "
  633|             f"testimony={me.get('crt_testimony')} "
  634|             f"(kept separate; structure_rule_score ≠ chapter validity)"
  635|         )
  636|     out["unexplained"] = unex
  637| 
  638|     # Human market narrative synthesis from existing layers only
  639|     out["reconstruction"] = _compose_narrative(out)
  640|     return out

### scripts.research.xauusd_episode_semantic_reconstruction:_feat_map_at  (scripts/research/xauusd_episode_semantic_reconstruction.py:80-89)
   80| def _feat_map_at(df: pd.DataFrame, arr: np.ndarray, key_to_i: dict[str, int], row_i: int) -> dict[str, float] | None:
   81|     key = pd.Timestamp(df.loc[row_i, "timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
   82|     j = key_to_i.get(key)
   83|     if j is None or j >= len(arr):
   84|         return None
   85|     feat = {CANONICAL_FEATURES[k]: float(arr[j, k]) for k in range(min(len(CANONICAL_FEATURES), arr.shape[1]))}
   86|     # OHLCV always present from raw
   87|     for c in ("open", "high", "low", "close", "volume"):
   88|         feat[c] = float(df.loc[row_i, c])
   89|     return feat
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_states:FeatureStateEncoder.__init__  src/features/feature_states.py:68  `def __init__(self, ontology: dict | None = None):`
- features.magnitude_states:MagnitudeStateEncoder.__init__  src/features/magnitude_states.py:106  `def __init__(`
- features.market_context:MarketContextBuilder.__init__  src/features/market_context.py:226  `def __init__(self, encoder: FeatureStateEncoder | None = None,`
- features.market_shape:MarketShapeClassifier.__init__  src/features/market_shape.py:75  `def __init__(self, builder: MarketContextBuilder | None = None,`
- features.model_evidence:ModelEvidenceBuilder.__init__  src/features/model_evidence.py:376  `def __init__(self, document: dict | None = None):`
- config_layer.production_config:get_prod_metadata  src/config_layer/production_config.py:305  `def get_prod_metadata() -> dict:`  - Return the full production registry entry for the current version.
- engines.live_engine:get_zone_gate  src/engines/live_engine.py:415  `def get_zone_gate(`  - Get (or create) the singleton BitNetZoneGate.
- scripts.research.xauusd_episode_semantic_reconstruction:_synthesize_missing_dimensions  scripts/research/xauusd_episode_semantic_reconstruction.py:769  `def _synthesize_missing_dimensions(recs: list[dict], encoder: FeatureStateEncoder) -> list[dict]:`  - Genuine gaps from episode evidence — not new indicators.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- scripts.research.xauusd_episode_semantic_reconstruction:_render_md  scripts/research/xauusd_episode_semantic_reconstruction.py:850  `def _render_md(payload: dict) -> str:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.classify[4], ?.describe[9], ?.from_production[2], ?.push[6], config_layer.crt_engine_v2.Candle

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

