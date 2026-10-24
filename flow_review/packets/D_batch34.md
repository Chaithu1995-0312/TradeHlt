EPIC-86 TIER D batch 34 (wave D1): 4 flows, ~1146 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0217 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0217 (tier D) - root scripts.analysis.trend_strength_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_frontier -> run_battery -> oracle_trend_strength -> independent_sma -> _is_valid -> independent_first_diff -> pipeline_trend_strength
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.trend_strength_certification:main  (scripts/analysis/trend_strength_certification.py:567-608)
  567| def main() -> int:
  568|     if hasattr(sys.stdout, "reconfigure"):
  569|         sys.stdout.reconfigure(encoding="utf-8", errors="replace")
  570|     print("=" * 72)
  571|     print("M13B — trend_strength_z CERTIFICATION PROBE")
  572|     print("=" * 72)
  573| 
  574|     cp = resolve_frontier()
  575|     print("FRONTIER", cp["counts"])
  576|     print("trend_strength_z", cp["trend_strength_z"]["effective_state"], "deps", cp["dag_deps"])
  577|     print("close", cp["close"])
  578|     if cp["trend_strength_z"]["effective_state"] != "READY_TO_CERTIFY":
  579|         print("REFUSED: not READY")
  580|         return 2
  581|     if cp["dag_deps"] != ["close"] or cp["close"] != "PROMOTED_PRODUCTION":
  582|         print("REFUSED: dep/close gate")
  583|         return 2
  584| 
  585|     battery = run_battery()
  586|     for sec, val in battery.items():
  587|         if not isinstance(val, dict):
  588|             continue
  589|         print(f"[{sec}]")
  590|         for k, v in val.items():
  591|             if isinstance(v, str) and v in ("PASS", "FAIL"):
  592|                 print(f"  {k:45s} {v}")
  593|             elif k in ("secondary_max_abs_residual", "deferred_debt", "float32_tolerance_basis"):
  594|                 print(f"  {k:45s} {v}")
  595|     print("OVERALL", battery["overall_verdict"])
  596|     if battery["overall_verdict"] != "CERTIFIED":
  597|         return 3
  598| 
  599|     art = build_artifact(cp, battery)
  600|     EVIDENCE.write_text(json.dumps(art, indent=2) + "\n", encoding="utf-8")
  601|     sha = hashlib.sha256(EVIDENCE.read_bytes()).hexdigest()
  602|     if not sha:
  603|         print("REFUSED empty sha")
  604|         return 4
  605|     print("ARTIFACT", EVIDENCE.relative_to(_ROOT))
  606|     print("SHA256", sha)
  607|     print("ALL PROBES PASS — trend_strength_z CERTIFIABLE")
  608|     return 0

### scripts.analysis.trend_strength_certification:resolve_frontier  (scripts/analysis/trend_strength_certification.py:132-187)
  132| def resolve_frontier() -> dict:
  133|     from collections import Counter
  134|     
  135|     events = []
  136|     for ln in LEDGER.read_text(encoding="utf-8").splitlines():
  137|         if not ln.strip():
  138|             continue
  139|         e = json.loads(ln)
  140|         if e.get("feature_name") or e.get("target_feature"):
  141|             events.append(e)
  142|     mod = load_py(_ROOT / "scripts" / "analysis" / "feature_dag_layers.py", "feature_dag_layers")
  143|     dag = mod.build_dag()
  144|     deps_of = {nd["name"]: nd["deps"] for nd in dag["nodes"]}
  145|     RAW = {"open", "high", "low", "close", "volume", "timestamp"}
  146|     explicit: dict[str, dict] = {}
  147|     for ev in events:
  148|         f = ev.get("feature_name") or ev.get("target_feature")
  149|         if not f:
  150|             continue
  151|         cur = explicit.setdefault(
  152|             f, {"feature_name": f, "deps": deps_of.get(f, []), "history": 0}
  153|         )
  154|         if "frontier_state" in ev:
  155|             cur["frontier_state"] = ev["frontier_state"]
  156|     promoted = {
  157|         f
  158|         for f, s in explicit.items()
  159|         if s.get("frontier_state") == "PROMOTED_PRODUCTION"
  160|     }
  161|     for f, s in explicit.items():
  162|         deps = deps_of.get(f, s.get("deps", []))
  163|         s["deps"] = deps
  164|         non_raw = [d for d in deps if d not in RAW]
  165|         blocking = sorted(d for d in non_raw if d not in promoted)
  166|         st = s.get("frontier_state", "UNKNOWN")
  167|         if st in ("PROMOTED_PRODUCTION", "SUPERSEDED", "STALE", "CERTIFIED"):
  168|             s["effective_state"] = st
  169|         elif blocking:
  170|             s["effective_state"] = "BLOCKED"
  171|         elif st == "UNKNOWN":
  172|             s["effective_state"] = "READY_TO_CERTIFY"
  173|         else:
  174|             s["effective_state"] = st
  175|         s["blocking_dependencies"] = blocking
  176|     counts = Counter(s["effective_state"] for s in explicit.values())
  177|     return {
  178|         "counts": dict(sorted(counts.items())),
  179|         "trend_strength_z": explicit["trend_strength_z"],
  180|         "close": explicit["close"]["effective_state"],
  181|         "ready": sorted(
  182|             n for n, s in explicit.items() if s["effective_state"] == "READY_TO_CERTIFY"
  183|         ),
  184|         "ledger_bytes": len(LEDGER.read_bytes()),
  185|         "ledger_sha256": hashlib.sha256(LEDGER.read_bytes()).hexdigest(),
  186|         "dag_deps": deps_of["trend_strength_z"],
  187|     }

### scripts.analysis.trend_strength_certification:run_battery  (scripts/analysis/trend_strength_certification.py:237-517)
  237| def run_battery() -> dict:
  238|     from features.feature_pipeline import FeaturePipeline
  239| 
  240|     results: dict = {}
  241|     all_ok = True
  242| 
  243|     # ── Clean finite series ─────────────────────────────────────────────────
  244|     n = 80
  245|     const = np.full(n, 100.0)
  246|     lin_up = 100.0 + np.arange(n, dtype=np.float64) * 0.5
  247|     lin_dn = 100.0 - np.arange(n, dtype=np.float64) * 0.5
  248| 
  249|     o_c = oracle_trend_strength(const)
  250|     o_u = oracle_trend_strength(lin_up)
  251|     o_d = oracle_trend_strength(lin_dn)
  252|     p_c = pipeline_trend_strength(const)
  253|     p_u = pipeline_trend_strength(lin_up)
  254|     p_d = pipeline_trend_strength(lin_dn)
  255| 
  256|     first_fin = int(np.argmax(np.isfinite(o_u))) if np.isfinite(o_u).any() else -1
  257|     # for all-nan early, argmax of False is 0 — use where
  258|     fin_idx = np.where(np.isfinite(o_u))[0]
  259|     first_fin = int(fin_idx[0]) if len(fin_idx) else -1
  260| 
  261|     o29 = oracle_trend_strength(lin_up[:29])
  262|     o30 = oracle_trend_strength(lin_up[:30])
  263| 
  264|     clean = {
  265|         "1_constant_zero": _pass(
  266|             np.isfinite(o_c[FIRST_FINITE_INDEX:]).all()
  267|             and float(np.max(np.abs(o_c[FIRST_FINITE_INDEX:]))) < 1e-12
  268|         ),
  269|         "2_linear_up_positive_constant": _pass(
  270|             np.all(o_u[FIRST_FINITE_INDEX:] > 0)
  271|             and float(np.std(o_u[FIRST_FINITE_INDEX:])) < 1e-10
  272|         ),
  273|         "3_linear_down_negative_constant": _pass(
  274|             np.all(o_d[FIRST_FINITE_INDEX:] < 0)
  275|             and float(np.std(o_d[FIRST_FINITE_INDEX:])) < 1e-10
  276|         ),
  277|         "4_first_finite_index_29": _pass(first_fin == FIRST_FINITE_INDEX),
  278|         "5_len29_no_finite": _pass(not np.isfinite(o29).any()),
  279|         "6_len30_one_finite": _pass(int(np.isfinite(o30).sum()) == 1),
  280|         "7_signed_symmetry": _pass(
  281|             _finite_equal(o_u[FIRST_FINITE_INDEX:], -o_d[FIRST_FINITE_INDEX:], atol=1e-12)
  282|         ),
  283|         "8_translation_invariance": _pass(
  284|             _finite_equal(
  285|                 oracle_trend_strength(lin_up + 50.0),
  286|                 o_u,
  287|                 atol=1e-12,
  288|             )
  289|         ),
  290|         "9_positive_scale_equivariance": _pass(
  291|             _finite_equal(
  292|                 oracle_trend_strength(lin_up * 2.0)[FIRST_FINITE_INDEX:],
  293|                 o_u[FIRST_FINITE_INDEX:] * 2.0,
  294|                 atol=1e-12,
  295|             )
  296|         ),
  297|         "pipeline_parity_clean_up": _pass(
  298|             _finite_equal(o_u, p_u) and np.array_equal(np.isfinite(o_u), np.isfinite(p_u))
  299|         ),
  300|         "pipeline_parity_clean_const": _pass(
  301|             _finite_equal(o_c, p_c) and np.array_equal(np.isfinite(o_c), np.isfinite(p_c))
  302|         ),
  303|         "column_dtype_float64": _pass(p_u.dtype == np.float64 or str(p_u.dtype) == "float64"),
  304|         "oracle_dtype_float64": _pass(o_u.dtype == np.float64),
  305|     }
  306|     results["clean_finite"] = clean
  307|     all_ok &= all(v == "PASS" for v in clean.values())
  308| 
  309|     # ── Window / impulse ────────────────────────────────────────────────────
  310|     # impulse at t=40 on otherwise constant
  311|     base = np.full(100, 100.0)
  312|     imp = base.copy()
  313|     imp[40] = 200.0
  314|     o_imp = oracle_trend_strength(imp)
  315|     p_imp = pipeline_trend_strength(imp)
  316|     # slope/MA affected while impulse in SMA20 window [40, 40+19]
  317|     # after leaving, eventually returns to 0
  318|     window_tests = {
  319|         "10_11_impulse_parity": _pass(
  320|             _finite_equal(o_imp, p_imp) and np.array_equal(np.isfinite(o_imp), np.isfinite(p_imp))
  321|         ),
  322|         "14_15_16_no_partial_before_29": _pass(not np.isfinite(o_imp[:FIRST_FINITE_INDEX]).any()),
  323|         "impulse_nonzero_while_in_windows": _pass(
  324|             np.any(np.abs(o_imp[40:70][np.isfinite(o_imp[40:70])]) > 1e-9)
  325|         ),
  326|         "impulse_returns_near_zero_late": _pass(
  327|             float(np.max(np.abs(o_imp[90:][np.isfinite(o_imp[90:])]))) < 1e-9
  328|             if np.isfinite(o_imp[90:]).any()
  329|             else False
  330|         ),
  331|     }
  332|     results["window_impulse"] = window_tests
  333|     all_ok &= all(v == "PASS" for v in window_tests.values())
  334| 
  335|     # ── NaN / Inf ───────────────────────────────────────────────────────────
  336|     nan_series = lin_up.copy()
  337|     nan_series[25] = np.nan
  338|     o_nan = oracle_trend_strength(nan_series)
  339|     p_nan = production_formula_trend_strength(nan_series)
  340|     mask_eq = np.array_equal(np.isfinite(o_nan), np.isfinite(p_nan))
  341|     consec = lin_up.copy()
  342|     consec[30:35] = np.nan
  343|     o_cons = oracle_trend_strength(consec)
  344|     p_cons = production_formula_trend_strength(consec)
  345| 
  346|     inf_s = lin_up.copy()
  347|     inf_s[40] = np.inf
  348|     o_inf = oracle_trend_strength(inf_s)
  349|     p_inf = production_formula_trend_strength(inf_s)
  350|     ninf_s = lin_up.copy()
  351|     ninf_s[40] = -np.inf
  352|     o_ninf = oracle_trend_strength(ninf_s)
  353|     p_ninf = production_formula_trend_strength(ninf_s)
  354| 
  355|     nan_tests = {
  356|         "17_leading_nan_before_29": _pass(not np.isfinite(o_u[:FIRST_FINITE_INDEX]).any()),
  357|         "18_19_nan_injection_mask_parity": _pass(
  358|             mask_eq and _finite_equal(o_nan, p_nan)
  359|         ),
  360|         "20_consecutive_nans_mask_parity": _pass(
  361|             np.array_equal(np.isfinite(o_cons), np.isfinite(p_cons))
  362|             and _finite_equal(o_cons, p_cons)
  363|         ),
  364|         "21_pos_inf_mask_parity": _pass(
  365|             np.array_equal(np.isfinite(o_inf), np.isfinite(p_inf))
  366|             and _finite_equal(o_inf, p_inf)
  367|         ),
  368|         "22_neg_inf_mask_parity": _pass(
  369|             np.array_equal(np.isfinite(o_ninf), np.isfinite(p_ninf))
  370|             and _finite_equal(o_ninf, p_ninf)
  371|         ),
  372|         "23_24_no_fill_mask_exact": _pass(mask_eq),
  373|     }
  374|     results["nan_inf"] = nan_tests
  375|     all_ok &= all(v == "PASS" for v in nan_tests.values())
  376| 
  377|     # ── float32 vector cast ─────────────────────────────────────────────────
  378|     # After build_feature_vector: cast float64 column → float32
  379|     # Compare oracle.astype(float32) vs pipeline.astype(float32) exact bit or allclose 0
  380|     o32 = o_u.astype(np.float32)
  381|     p32 = p_u.astype(np.float32)
  382|     # After float64 parity within FLOAT64_SMA_ATOL, cast both to float32 and compare
  383|     # with float32 ulp scale (~1e-6 relative to O(1) values; use atol from cast of atol)
  384|     f32_ok = bool(np.array_equal(np.isfinite(o32), np.isfinite(p32))) and _finite_equal(
  385|         o32.astype(np.float64), p32.astype(np.float64), atol=1e-6
  386|     )
  387|     results["dtype_publication"] = {
  388|         "25_pipeline_column_float64": _pass(p_u.dtype == np.float64),
  389|         "26_oracle_float64": _pass(o_u.dtype == np.float64),
  390|         "27_28_float32_cast_parity": _pass(f32_ok),
  391|         "float32_tolerance_basis": (
  392|             "float64 oracle↔pipeline within 1e-12 (SMA accumulation); "
  393|             "float32 cast compared with atol=1e-6"
  394|         ),
  395|     }
  396|     all_ok &= f32_ok and p_u.dtype == np.float64
  397| 
  398|     # ── PIT ─────────────────────────────────────────────────────────────────
  399|     series = 50.0 + np.cumsum(np.random.default_rng(7).normal(0, 0.3, 120))
  400|     full = oracle_trend_strength(series)
  401|     prefix_ok = True
  402|     for cut in (19, 20, 28, 29, 30, 60, 100):
  403|         pref = oracle_trend_strength(series[:cut])
  404|         if not (
  405|             np.array_equal(np.isfinite(pref), np.isfinite(full[:cut]))
  406|             and _finite_equal(pref, full[:cut])
  407|         ):
  408|             prefix_ok = False
  409|     fut_base = oracle_trend_strength(series[:70])
  410|     mut = series.copy()
  411|     mut[70:] = 999.0
  412|     fut_mut = oracle_trend_strength(mut[:70])
  413|     fut_ok = _finite_equal(fut_base, fut_mut) and np.array_equal(
  414|         np.isfinite(fut_base), np.isfinite(fut_mut)
  415|     )
  416|     # same-bar: after warmup, change one bar
  417|     a = series.copy()
  418|     b = series.copy()
  419|     b[80] = b[80] + 10.0
  420|     oa, ob = oracle_trend_strength(a), oracle_trend_strength(b)
  421|     # only indices that include bar 80 in their MA20/slope windows can change
  422|     # at least index 80 should differ if finite
  423|     sens_ok = not _finite_equal(oa, ob)  # some difference
  424|     # indices well before 80-20-10 should be unchanged
  425|     early = 80 - 20 - 10 - 2
  426|     early_ok = _finite_equal(oa[:early], ob[:early]) and np.array_equal(
  427|         np.isfinite(oa[:early]), np.isfinite(ob[:early])
  428|     )
  429|     det_ok = _finite_equal(oracle_trend_strength(series), oracle_trend_strength(series))
  430| 
  431|     results["pit"] = {
  432|         "29_30_prefix_invariance": _pass(prefix_ok),
  433|         "31_future_mutation": _pass(fut_ok),
  434|         "32_same_bar_sensitivity": _pass(sens_ok and early_ok),
  435|         "33_determinism": _pass(det_ok),
  436|     }
  437|     all_ok &= prefix_ok and fut_ok and sens_ok and early_ok and det_ok
  438| 
  439|     # ── Pipeline parity corpora ─────────────────────────────────────────────
  440|     rng = np.random.default_rng(11)
  441|     synth = 100 + np.cumsum(rng.normal(0, 0.5, 200))
  442|     o_s, p_s = oracle_trend_strength(synth), pipeline_trend_strength(synth)
  443|     boundary = np.concatenate(
  444|         [np.full(40, 100.0), np.linspace(100, 120, 40), np.full(40, 120.0)]
  445|     )
  446|     o_b, p_b = oracle_trend_strength(boundary), pipeline_trend_strength(boundary)
  447| 
  448|     results["pipeline_parity"] = {
  449|         "34_synthetic": _pass(
  450|             _finite_equal(o_s, p_s) and np.array_equal(np.isfinite(o_s), np.isfinite(p_s))
  451|         ),
  452|         "35_boundary_heavy": _pass(
  453|             _finite_equal(o_b, p_b) and np.array_equal(np.isfinite(o_b), np.isfinite(p_b))
  454|         ),
  455|         "36_nan_injection": _pass(mask_eq and _finite_equal(o_nan, p_nan)),
  456|         "37_representative_irregular": _pass(
  457|             _finite_equal(full, pipeline_trend_strength(series))
  458|             and np.array_equal(
  459|                 np.isfinite(full), np.isfinite(pipeline_trend_strength(series))
  460|             )
  461|         ),
  462|     }
  463|     all_ok &= all(v == "PASS" for v in results["pipeline_parity"].values())
  464| 
  465|     # ── Telescoping secondary ───────────────────────────────────────────────
  466|     ma20 = independent_sma(synth, 20)
  467|     telesc = np.full_like(synth, np.nan)
  468|     for t in range(len(synth)):
  469|         if t >= 10 and _is_valid(ma20[t]) and _is_valid(ma20[t - 10]):
  470|             telesc[t] = (ma20[t] - ma20[t - 10]) / 10.0
  471|     o_tel = oracle_trend_strength(synth)
  472|     both = np.isfinite(o_tel) & np.isfinite(telesc)
  473|     max_res = float(np.max(np.abs(o_tel[both] - telesc[both]))) if both.any() else 0.0
  474|     # On fully finite after warmup, should match; with no NaNs in synth, both finite from 29
  475|     tel_ok = max_res < 1e-12
  476|     results["telescoping"] = {
  477|         "secondary_max_abs_residual": max_res,
  478|         "secondary_pass": _pass(tel_ok),
  479|     }
  480|     all_ok &= tel_ok
  481| 
  482|     # ── Name collision isolation ────────────────────────────────────────────
  483|     indep = oracle_independence_ok()
  484|     # Discrimination: constant → trend_strength_z finite zeros; not interchangeable with abs(ema_spread)
  485|     # (dual_engine uses abs(ema_spread) under the local name trend_strength_z).
  486|     # while abs(ema_spread) on a non-flat series is typically nonzero after EMA warmup
  487|     o_const = oracle_trend_strength(np.full(80, 100.0))
  488|     # abs(ema_spread) for linear trend series is not all zeros at finite points
  489|     # Construct ema_spread-like quantity independently for discrimination only (not as oracle)
  490|     close_lin = 100.0 + np.arange(80, dtype=np.float64)
  491|     # production dual_engine uses abs(ema_spread); show trend_strength_z (const) != typical abs spreads
  492|     ts_const_finite = o_const[np.isfinite(o_const)]
  493|     ne2 = bool(np.allclose(ts_const_finite, 0.0, atol=1e-12))  # const → 0
  494|     # irregular series trend_strength_z varies; not identical to a flat abs(ema) pattern
  495|     o_irr = oracle_trend_strength(synth[:80])
  496|     ne = ne2 and (float(np.nanstd(o_irr)) > 1e-9 or float(np.nanmax(np.abs(o_irr))) > 1e-9)
  497| 
  498|     collision = {
  499|         "oracle_independent": _pass(indep["ok"]),
  500|         "forbidden_hits": indep["hits"],
  501|         "canonical_ne_abs_ema_spread": _pass(ne),
  502|         "const_series_strength_zero": _pass(ne2),
  503|         "deferred_debt": "dual_engine detect_regime uses abs(ema_spread) under local name trend_strength_z",
  504|     }
  505|     results["name_collision"] = collision
  506|     all_ok &= indep["ok"] and ne
  507| 
  508|     results["overall_verdict"] = "CERTIFIED" if all_ok else "REJECT"
  509|     results["all_probes_pass"] = all_ok
  510|     results["oracle_source_sha256"] = hashlib.sha256(
  511|         (
  512|             inspect.getsource(oracle_trend_strength)
  513|             + inspect.getsource(independent_sma)
  514|             + inspect.getsource(independent_first_diff)
  515|         ).encode()
  516|     ).hexdigest()
  517|     return results

### scripts.analysis.trend_strength_certification:oracle_trend_strength  (scripts/analysis/trend_strength_certification.py:69-77)
   69| def oracle_trend_strength(close: np.ndarray) -> np.ndarray:
   70|     """
   71|     Independent: SMA20(close) → first-diff → SMA10(slopes).
   72|     float64 series. Does not use pandas rolling/diff or pipeline columns.
   73|     """
   74|     close = np.asarray(close, dtype=np.float64)
   75|     ma20 = independent_sma(close, W_MA)
   76|     slope = independent_first_diff(ma20)
   77|     return independent_sma(slope, W_SLOPE)

### scripts.analysis.trend_strength_certification:independent_sma  (scripts/analysis/trend_strength_certification.py:39-55)
   39| def independent_sma(values: np.ndarray, window: int) -> np.ndarray:
   40|     """
   41|     Trailing SMA with min_periods=window matching pandas:
   42|     finite only when the trailing window has `window` valid (non-NaN, finite) observations.
   43|     Any NaN/Inf in the window → count of valid < window → NaN.
   44|     """
   45|     n = len(values)
   46|     out = np.full(n, np.nan, dtype=np.float64)
   47|     buf: deque[float] = deque(maxlen=window)
   48|     for t in range(n):
   49|         buf.append(float(values[t]))
   50|         if len(buf) < window:
   51|             continue
   52|         if all(_is_valid(v) for v in buf):
   53|             out[t] = sum(buf) / window
   54|         # else remains NaN
   55|     return out

### scripts.analysis.trend_strength_certification:independent_first_diff  (scripts/analysis/trend_strength_certification.py:58-66)
   58| def independent_first_diff(series: np.ndarray) -> np.ndarray:
   59|     """slope_t = series_t - series_{t-1}; NaN if either side non-finite."""
   60|     n = len(series)
   61|     out = np.full(n, np.nan, dtype=np.float64)
   62|     for t in range(1, n):
   63|         a, b = float(series[t]), float(series[t - 1])
   64|         if _is_valid(a) and _is_valid(b):
   65|             out[t] = a - b
   66|     return out

### scripts.analysis.trend_strength_certification:pipeline_trend_strength  (scripts/analysis/trend_strength_certification.py:96-129)
   96| def pipeline_trend_strength(close: np.ndarray) -> np.ndarray:
   97|     """Production path via FeaturePipeline (finite OHLCV only)."""
   98|     from features.feature_pipeline import FeaturePipeline
   99| 
  100|     n = len(close)
  101|     t0 = datetime(2024, 1, 1)
  102|     rows = []
  103|     for i, c in enumerate(close):
  104|         cv = float(c)
  105|         if not math.isfinite(cv):
  106|             raise ValueError(
  107|                 "FeaturePipeline rejects non-finite OHLCV; use production_formula_trend_strength for NaN formula tests"
  108|             )
  109|         rows.append(
  110|             dict(
  111|                 timestamp=t0 + timedelta(minutes=15 * i),
  112|                 open=cv,
  113|                 high=cv + 0.01,
  114|                 low=cv - 0.01,
  115|                 close=cv,
  116|                 volume=1000.0,
  117|             )
  118|         )
  119|     df = pd.DataFrame(rows)
  120|     fp = FeaturePipeline(df)
  121|     fp.compute_price_features()
  122|     fp.compute_volume_features()
  123|     fp.compute_indicators()
  124|     fp.compute_trend_features()
  125|     # This probe deliberately stops before compute_normalization, so the quantity it certifies is
  126|     # the RAW nested-rolling chain (FM-084 `trend_strength_raw`), not the z-scored canonical slot
  127|     # (FM-064 `trend_strength_z`). Pre-v6.0 both lived under the bare name `trend_strength` and
  128|     # only the call order distinguished them.
  129|     return fp.df["trend_strength_raw"].to_numpy(dtype=np.float64)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.trend_strength_certification:build_artifact  scripts/analysis/trend_strength_certification.py:520  `def build_artifact(checkpoint: dict, battery: dict) -> dict:`
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
- scripts.analysis.trend_strength_certification:_pass  scripts/analysis/trend_strength_certification.py:190  `def _pass(ok: bool) -> str:`
- scripts.analysis.trend_strength_certification:_finite_equal  scripts/analysis/trend_strength_certification.py:198  `def _finite_equal(a: np.ndarray, b: np.ndarray, atol: float = FLOAT64_SMA_ATOL) -> bool:`
- scripts.analysis.trend_strength_certification:production_formula_trend_strength  scripts/analysis/trend_strength_certification.py:80  `def production_formula_trend_strength(close: np.ndarray) -> np.ndarray:`  - Exact production formula lines (feature_pipeline.py:249,307-308):
- scripts.analysis.trend_strength_certification:oracle_independence_ok  scripts/analysis/trend_strength_certification.py:208  `def oracle_independence_ok() -> dict:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_pipeline:FeaturePipeline.compute_price_features  src/features/feature_pipeline.py:511  `def compute_price_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_volume_features  src/features/feature_pipeline.py:536  `def compute_volume_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_indicators  src/features/feature_pipeline.py:583  `def compute_indicators(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_trend_features  src/features/feature_pipeline.py:661  `def compute_trend_features(self) -> None:`
TRIVIAL (omitted, <= 4 lines): _is_valid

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


============================== PACKET D-0218 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0218 (tier D) - root scripts.analysis.update_reachability_golden:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_config_reachability -> build_registry_summary -> _active_config
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.update_reachability_golden:main  (scripts/analysis/update_reachability_golden.py:71-90)
   71| def main() -> int:
   72|     # 1. config golden = regenerate the committed report (reuses the analyzer's own writers)
   73|     cr = _load_config_reachability()
   74|     report = cr.build_report()
   75|     _REPORT_DIR.mkdir(parents=True, exist_ok=True)
   76|     (_REPORT_DIR / "config-reachability-report.json").write_text(
   77|         json.dumps(report, indent=2), encoding="utf-8")
   78|     (_REPORT_DIR / "config-reachability-report.md").write_text(
   79|         cr.render_md(report), encoding="utf-8")
   80| 
   81|     # 2. registry golden fixture
   82|     _GOLDEN.parent.mkdir(parents=True, exist_ok=True)
   83|     summary = build_registry_summary()
   84|     _GOLDEN.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
   85| 
   86|     print(f"config golden  → {_REPORT_DIR.relative_to(_ROOT)}/config-reachability-report.{{json,md}}")
   87|     print(f"registry golden → {_GOLDEN.relative_to(_ROOT)}")
   88|     print(f"  active_version={summary['active_version']} models={summary['model_count']} "
   89|           f"flags={summary['runtime_flags']}")
   90|     return 0

### scripts.analysis.update_reachability_golden:build_registry_summary  (scripts/analysis/update_reachability_golden.py:48-68)
   48| def build_registry_summary() -> dict:
   49|     """The STABLE semantic subset of active_models.yaml + ACTIVE_VERSION config — the registry
   50|     L3 golden surface. Pins model coverage + the load-bearing runtime FLAGS (resolved from the
   51|     active config, the §4.0 authority), never volatile prose. Drift here = a model added/removed
   52|     or a runtime flag flipped. Single source of the derivation (imported by the golden test).
   53|     """
   54|     doc = yaml.safe_load((_ROOT / "active_models.yaml").read_text(encoding="utf-8"))
   55|     models = {k: v for k, v in doc.items() if k not in _NON_MODEL_KEYS}
   56|     cfg = _active_config()
   57|     er = cfg["engine_runner"]
   58|     return {
   59|         "active_version": (_ROOT / "configs" / "production" / "ACTIVE_VERSION").read_text(encoding="utf-8").strip(),
   60|         "model_count": len(models),
   61|         "model_names": sorted(models),
   62|         "runtime_flags": {
   63|             "bitnet_enabled": cfg["crt_engine"]["use_bitnet"],
   64|             "feature_cluster_similarity_mode": er["feature_cluster_similarity_mode"],
   65|             "registry_file": er["feature_cluster_similarity_registry_path"],
   66|             "rr_fusion_active": er["rr_fusion"]["enabled"],
   67|         },
   68|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
TRIVIAL (omitted, <= 4 lines): _load_config_reachability, _active_config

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


============================== PACKET D-0219 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0219 (tier D) - root scripts.analysis.v3_config_parity:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_root -> _link_dir -> run_arm -> compare -> _compare_jsonl_ignoring -> _compare_trades
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.v3_config_parity:main  (scripts/analysis/v3_config_parity.py:255-309)
  255| def main() -> int:
  256|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  257|     ap.add_argument("--instrument", default="XAUUSD")
  258|     ap.add_argument("--csv", default=None,
  259|                     help="corpus path RELATIVE to the repo root; default data/mt5/<INSTRUMENT>_M15.csv")
  260|     ap.add_argument("--keep", action="store_true", help="keep the scratch roots for inspection")
  261|     args = ap.parse_args()
  262| 
  263|     corpus_rel = args.csv or f"data/mt5/{args.instrument}_M15.csv"
  264|     if not (REPO / corpus_rel).exists():
  265|         raise SystemExit(f"corpus not found: {REPO / corpus_rel}")
  266| 
  267|     tmp = Path(tempfile.mkdtemp(prefix="v3_parity_"))
  268|     print(f"scratch roots: {tmp}")
  269|     print(f"corpus       : {corpus_rel} (via junctioned data/)")
  270|     try:
  271|         arms = {
  272|             "v2_baseline": build_root(tmp, "v2_baseline", V2, emit=False),
  273|             "v3_emit_off": build_root(tmp, "v3_emit_off", V3, emit=False),
  274|             "v3_emit_on": build_root(tmp, "v3_emit_on", V3, emit=True),
  275|         }
  276|         out = {}
  277|         for name, root in arms.items():
  278|             print(f"\nrunning {name} ...", flush=True)
  279|             out[name] = run_arm(root, corpus_rel, args.instrument)
  280|             print(f"  -> {out[name]}")
  281| 
  282|         a_ok = compare(out["v2_baseline"], out["v3_emit_off"], args.instrument,
  283|                        "A. v2_htfcrt_2026_08  vs  v3 (emit OFF)   [requirement 9]",
  284|                        expect_version_stamp_differs=True)
  285|         b_ok = compare(out["v3_emit_off"], out["v3_emit_on"], args.instrument,
  286|                        "B. v3 emit OFF  vs  v3 emit ON            [requirements 4 and 5]",
  287|                        expect_version_stamp_differs=False)
  288| 
  289|         # Non-vacuity: an emitter that wrote nothing would pass B trivially.
  290|         stream = arms["v3_emit_on"] / "logs" / "bar_structure" / f"{args.instrument}_bar_structure.jsonl"
  291|         rows = sum(1 for _ in stream.open(encoding="utf-8")) if stream.exists() else 0
  292|         print(f"\n  Non-vacuity: snapshot stream rows = {rows:,}")
  293|         if rows == 0:
  294|             print("    X emission produced no rows -- claim B is vacuous")
  295|         nv_ok = rows > 0
  296| 
  297|         print("\n" + "=" * 68)
  298|         verdict = "PASS" if (a_ok and b_ok and nv_ok) else "FAIL"
  299|         print(f"  v3 CONFIG PARITY: {verdict}")
  300|         print(f"    compatibility with v2 (req 9)     : {'PASS' if a_ok else 'FAIL'}")
  301|         print(f"    decision neutrality (req 4, 5)    : {'PASS' if b_ok else 'FAIL'}")
  302|         print(f"    emission non-vacuity              : {'PASS' if nv_ok else 'FAIL'}")
  303|         print("=" * 68)
  304|         return 0 if verdict == "PASS" else 1
  305|     finally:
  306|         if args.keep:
  307|             print(f"\nscratch roots kept at {tmp}")
  308|         else:
  309|             shutil.rmtree(tmp, ignore_errors=True)

### scripts.analysis.v3_config_parity:build_root  (scripts/analysis/v3_config_parity.py:83-107)
   83| def build_root(tmp: Path, name: str, version: str, *, emit: bool) -> Path:
   84|     """One isolated run root pinned to `version`, with snapshot emission forced on/off."""
   85|     root = tmp / name
   86|     root.mkdir(parents=True)
   87|     shutil.copytree(REPO / "configs", root / "configs")
   88|     for tree in LINKED_TREES:
   89|         _link_dir(REPO / tree, root / tree)
   90|     (root / "logs").mkdir()
   91|     (root / "results").mkdir()
   92| 
   93|     (root / "configs" / "production" / "ACTIVE_VERSION").write_text(
   94|         version + "\n", encoding="utf-8"
   95|     )
   96| 
   97|     # Force the emit flag in THIS root's copy only. The repository's own v3 config keeps its
   98|     # default of false; nothing here can change what the committed config says.
   99|     cfg_path = root / "configs" / "production" / f"{version}.json"
  100|     cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
  101|     if "bar_structure_snapshot" in cfg:
  102|         cfg["bar_structure_snapshot"]["enabled"] = bool(emit)
  103|         cfg["bar_structure_snapshot"]["output_dir"] = str(root / "logs" / "bar_structure")
  104|         cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  105|     elif emit:
  106|         raise SystemExit(f"{version} has no bar_structure_snapshot section; cannot emit")
  107|     return root

### scripts.analysis.v3_config_parity:_link_dir  (scripts/analysis/v3_config_parity.py:71-80)
   71| def _link_dir(src: Path, dst: Path) -> None:
   72|     """Directory junction (Windows) or symlink (POSIX). Junctions avoid the developer-mode /
   73|     elevation requirement that plain Windows directory symlinks carry."""
   74|     if platform.system() == "Windows":
   75|         subprocess.run(
   76|             ["cmd", "/c", "mklink", "/J", str(dst), str(src)],
   77|             check=True, capture_output=True,
   78|         )
   79|     else:
   80|         os.symlink(src, dst, target_is_directory=True)

### scripts.analysis.v3_config_parity:run_arm  (scripts/analysis/v3_config_parity.py:110-136)
  110| def run_arm(root: Path, corpus_rel: str, instrument: str) -> Path:
  111|     """Run one backtest inside `root` and return its result directory.
  112| 
  113|     `corpus_rel` is deliberately a path RELATIVE to the root (resolving through the junctioned
  114|     `data/` tree to the same bytes for every arm). It is not a convenience: `dataset_integrity`
  115|     enforces that a corpus lives under a canonical `data/` root and is named
  116|     `{symbol}_{timeframe}.csv` with a reviewed clock record (F-039's L3 gate, F-066's clock
  117|     provenance). A scratch copy elsewhere is REJECTED — correctly — which is also why this
  118|     harness has no corpus-truncation option: there is no way to shorten the corpus that the
  119|     integrity layer would accept, and bypassing that layer to make a parity run faster would
  120|     trade away the very guarantee the run exists to establish.
  121|     """
  122|     env = dict(os.environ)
  123|     env["PYTHONPATH"] = str(REPO / "src")
  124|     env["PYTHONIOENCODING"] = "utf-8"
  125|     proc = subprocess.run(
  126|         [sys.executable, "-m", "runtime.backtest_v2",
  127|          "--csv", corpus_rel, "--instrument", instrument, "--output", str(root / "results")],
  128|         cwd=str(root), env=env, capture_output=True, text=True,
  129|     )
  130|     if proc.returncode != 0:
  131|         sys.stderr.write(proc.stdout[-4000:] + "\n" + proc.stderr[-4000:] + "\n")
  132|         raise SystemExit(f"backtest failed in {root.name} (exit {proc.returncode})")
  133|     runs = sorted((root / "results").glob(f"*_{instrument}"))
  134|     if not runs:
  135|         raise SystemExit(f"no result directory produced in {root.name}")
  136|     return runs[-1]

### scripts.analysis.v3_config_parity:compare  (scripts/analysis/v3_config_parity.py:196-252)
  196| def compare(a: Path, b: Path, instrument: str, label: str,
  197|             *, expect_version_stamp_differs: bool) -> bool:
  198|     """Compare the decision-bearing artifacts of two arms.
  199| 
  200|     `events.jsonl` and `crt_telemetry.jsonl` are compared line-wise with `VOLATILE_SUMMARY_KEYS`
  201|     stripped from each record first (as of 2026-09-16: just `run_id`, and the other keys in that
  202|     tuple in case any is ever added to these streams too) — any OTHER difference is still a
  203|     decision difference, the same guarantee raw byte comparison gave before `run_id` existed.
  204|     `trades.csv` and `summary.json` both embed `config_version`, so they are compared field-wise
  205|     with that one stamp handled explicitly per arm (see VERSION_STAMP_COLUMN); `trades.csv` also
  206|     gets `VOLATILE_SUMMARY_KEYS` in its ignore set for the same `run_id`-column reason.
  207|     """
  208|     ok = True
  209|     ignore = (VERSION_STAMP_COLUMN,) if expect_version_stamp_differs else ()
  210|     trades_ignore = ignore + VOLATILE_SUMMARY_KEYS
  211|     print(f"\n  {label}")
  212| 
  213|     for artifact in ("events.jsonl", "crt_telemetry.jsonl"):
  214|         pa, pb = a / f"{instrument}_{artifact}", b / f"{instrument}_{artifact}"
  215|         if not pa.exists() and not pb.exists():
  216|             print(f"    - {artifact:<20} both absent -> OK")
  217|             continue
  218|         if pa.exists() != pb.exists():
  219|             print(f"    X {artifact:<20} present in only one arm")
  220|             ok = False
  221|             continue
  222|         same = _compare_jsonl_ignoring(pa, pb, ignore_keys=VOLATILE_SUMMARY_KEYS)
  223|         print(f"    {'OK' if same else 'X '} {artifact:<20} "
  224|               f"{'identical (ignoring run_id)' if same else 'DIVERGED'} ({pa.stat().st_size:,} bytes)")
  225|         ok = ok and same
  226| 
  227|     pa, pb = a / f"{instrument}_trades.csv", b / f"{instrument}_trades.csv"
  228|     if not pa.exists() and not pb.exists():
  229|         print(f"    - {'trades.csv':<20} both absent (no trades) -> OK")
  230|     elif pa.exists() != pb.exists():
  231|         print(f"    X {'trades.csv':<20} present in only one arm")
  232|         ok = False
  233|     else:
  234|         same, differing = _compare_trades(pa, pb, ignore=trades_ignore)
  235|         extra = [c for c in differing if c not in trades_ignore]
  236|         note = "all columns identical" if not differing else (
  237|             f"identical except {differing}" if same else f"DIVERGED on {extra}")
  238|         print(f"    {'OK' if same else 'X '} {'trades.csv':<20} {note}")
  239|         ok = ok and same
  240| 
  241|     sa = json.loads((a / f"{instrument}_summary.json").read_text(encoding="utf-8"))
  242|     sb = json.loads((b / f"{instrument}_summary.json").read_text(encoding="utf-8"))
  243|     for key in VOLATILE_SUMMARY_KEYS + ignore:
  244|         sa.pop(key, None)
  245|         sb.pop(key, None)
  246|     same = sa == sb
  247|     print(f"    {'OK' if same else 'X '} {'summary.json':<20} {'identical' if same else 'DIVERGED'}")
  248|     if not same:
  249|         for k in sorted(set(sa) | set(sb)):
  250|             if sa.get(k) != sb.get(k):
  251|                 print(f"        {k}: {sa.get(k)!r} != {sb.get(k)!r}")
  252|     return ok and same

### scripts.analysis.v3_config_parity:_compare_jsonl_ignoring  (scripts/analysis/v3_config_parity.py:152-180)
  152| def _compare_jsonl_ignoring(pa: Path, pb: Path, *, ignore_keys: tuple) -> bool:
  153|     """Line-wise JSONL comparison, stripping `ignore_keys` from every record first.
  154| 
  155|     2026-09-16 (user-authorized run_id stamping): `events.jsonl`/`crt_telemetry.jsonl` gained a
  156|     `run_id` field on every record (previously carried NO run identity at all — this script's
  157|     own `run` function is why that gap was closed). A raw `filecmp.cmp` would now report
  158|     DIVERGED on every comparison regardless of decisions, since `run_id` legitimately differs
  159|     per arm. Mirrors `VOLATILE_SUMMARY_KEYS`'s existing treatment of `run_id` on summary.json —
  160|     same volatility class, now applied here too. Falls back to a plain byte-length/line-count
  161|     check (not a truth claim of equality) only if a line fails to parse as JSON, so a malformed
  162|     stream is still flagged as different rather than silently treated as equal.
  163|     """
  164|     with pa.open(encoding="utf-8") as fa, pb.open(encoding="utf-8") as fb:
  165|         la, lb = fa.readlines(), fb.readlines()
  166|     if len(la) != len(lb):
  167|         return False
  168|     for line_a, line_b in zip(la, lb):
  169|         try:
  170|             ra, rb = json.loads(line_a), json.loads(line_b)
  171|         except json.JSONDecodeError:
  172|             if line_a != line_b:
  173|                 return False
  174|             continue
  175|         for key in ignore_keys:
  176|             ra.pop(key, None)
  177|             rb.pop(key, None)
  178|         if ra != rb:
  179|             return False
  180|     return True

### scripts.analysis.v3_config_parity:_compare_trades  (scripts/analysis/v3_config_parity.py:183-193)
  183| def _compare_trades(pa: Path, pb: Path, *, ignore: tuple) -> tuple:
  184|     """Column-wise trade comparison -> (identical_ignoring, differing_columns)."""
  185|     with pa.open(encoding="utf-8", newline="") as fa, pb.open(encoding="utf-8", newline="") as fb:
  186|         ra, rb = list(csv.DictReader(fa)), list(csv.DictReader(fb))
  187|     if len(ra) != len(rb):
  188|         return False, [f"<row count {len(ra)} vs {len(rb)}>"]
  189|     if not ra:
  190|         return True, []
  191|     cols = set(ra[0]) | set(rb[0])
  192|     differing = sorted(c for c in cols if any(x.get(c) != y.get(c) for x, y in zip(ra, rb)))
  193|     return all(c in ignore for c in differing), differing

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


============================== PACKET D-0221 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0221 (tier D) - root scripts.analysis.volatility_regime_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_frontier -> run_battery -> oracle_true_range -> _valid -> independent_sma -> _ohlc_from_close -> pipeline_volatility_regime
- Called from: scripts.analysis.volatility_regime_certification:independent_rolling_rank_pct, scripts.analysis.volatility_regime_certification:oracle_volatility_regime

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.volatility_regime_certification:main  (scripts/analysis/volatility_regime_certification.py:606-641)
  606| def main() -> int:
  607|     if hasattr(sys.stdout, "reconfigure"):
  608|         sys.stdout.reconfigure(encoding="utf-8", errors="replace")
  609|     print("=" * 72)
  610|     print("M14B — volatility_regime CERTIFICATION PROBE")
  611|     print("=" * 72)
  612| 
  613|     cp = resolve_frontier()
  614|     print("FRONTIER", cp["counts"])
  615|     print("VR", cp["volatility_regime"]["effective_state"], "deps", cp["dag_deps"])
  616|     if cp["volatility_regime"]["effective_state"] != "READY_TO_CERTIFY":
  617|         print("REFUSED not READY")
  618|         return 2
  619|     if sorted(cp["dag_deps"]) != ["close", "high", "low"]:
  620|         print("REFUSED deps", cp["dag_deps"])
  621|         return 2
  622| 
  623|     battery = run_battery()
  624|     for sec, val in battery.items():
  625|         if not isinstance(val, dict):
  626|             continue
  627|         print(f"[{sec}]")
  628|         for k, v in val.items():
  629|             if isinstance(v, str) and v in ("PASS", "FAIL"):
  630|                 print(f"  {k:45s} {v}")
  631|     print("OVERALL", battery["overall_verdict"])
  632|     if battery["overall_verdict"] != "CERTIFIED":
  633|         return 3
  634| 
  635|     art = build_artifact(cp, battery)
  636|     EVIDENCE.write_text(json.dumps(art, indent=2) + "\n", encoding="utf-8")
  637|     sha = hashlib.sha256(EVIDENCE.read_bytes()).hexdigest()
  638|     print("ARTIFACT", EVIDENCE.relative_to(_ROOT))
  639|     print("SHA256", sha)
  640|     print("ALL PROBES PASS — volatility_regime CERTIFIABLE")
  641|     return 0

### scripts.analysis.volatility_regime_certification:resolve_frontier  (scripts/analysis/volatility_regime_certification.py:161-215)
  161| def resolve_frontier() -> dict:
  162|     from collections import Counter
  163|     
  164|     events = []
  165|     for ln in LEDGER.read_text(encoding="utf-8").splitlines():
  166|         if not ln.strip():
  167|             continue
  168|         e = json.loads(ln)
  169|         if e.get("feature_name") or e.get("target_feature"):
  170|             events.append(e)
  171|     mod = load_py(_ROOT / "scripts" / "analysis" / "feature_dag_layers.py", "feature_dag_layers")
  172|     dag = mod.build_dag()
  173|     deps_of = {nd["name"]: nd["deps"] for nd in dag["nodes"]}
  174|     RAW = {"open", "high", "low", "close", "volume", "timestamp"}
  175|     explicit: dict[str, dict] = {}
  176|     for ev in events:
  177|         f = ev.get("feature_name") or ev.get("target_feature")
  178|         if not f:
  179|             continue
  180|         cur = explicit.setdefault(
  181|             f, {"feature_name": f, "deps": deps_of.get(f, []), "history": 0}
  182|         )
  183|         if "frontier_state" in ev:
  184|             cur["frontier_state"] = ev["frontier_state"]
  185|     promoted = {
  186|         f
  187|         for f, s in explicit.items()
  188|         if s.get("frontier_state") == "PROMOTED_PRODUCTION"
  189|     }
  190|     for f, s in explicit.items():
  191|         deps = deps_of.get(f, s.get("deps", []))
  192|         s["deps"] = deps
  193|         non_raw = [d for d in deps if d not in RAW]
  194|         blocking = sorted(d for d in non_raw if d not in promoted)
  195|         st = s.get("frontier_state", "UNKNOWN")
  196|         if st in ("PROMOTED_PRODUCTION", "SUPERSEDED", "STALE", "CERTIFIED"):
  197|             s["effective_state"] = st
  198|         elif blocking:
  199|             s["effective_state"] = "BLOCKED"
  200|         elif st == "UNKNOWN":
  201|             s["effective_state"] = "READY_TO_CERTIFY"
  202|         else:
  203|             s["effective_state"] = st
  204|         s["blocking_dependencies"] = blocking
  205|     counts = Counter(s["effective_state"] for s in explicit.values())
  206|     return {
  207|         "counts": dict(sorted(counts.items())),
  208|         "volatility_regime": explicit["volatility_regime"],
  209|         "ready": sorted(
  210|             n for n, s in explicit.items() if s["effective_state"] == "READY_TO_CERTIFY"
  211|         ),
  212|         "ledger_bytes": len(LEDGER.read_bytes()),
  213|         "ledger_sha256": hashlib.sha256(LEDGER.read_bytes()).hexdigest(),
  214|         "dag_deps": deps_of["volatility_regime"],
  215|     }

### scripts.analysis.volatility_regime_certification:run_battery  (scripts/analysis/volatility_regime_certification.py:256-552)
  256| def run_battery() -> dict:
  257|     from features.feature_pipeline import FeaturePipeline
  258| 
  259|     results: dict = {}
  260|     all_ok = True
  261| 
  262|     # ── TR / ATR ────────────────────────────────────────────────────────────
  263|     # hand TR: bar0 nan; bar1 gap etc
  264|     h = np.array([10.0, 12.0, 11.0, 11.0, 15.0])
  265|     l = np.array([9.0, 10.0, 10.0, 11.0, 14.0])
  266|     c = np.array([9.5, 11.0, 10.5, 11.0, 14.5])
  267|     tr = oracle_true_range(h, l, c)
  268|     tr_ok = math.isnan(tr[0]) and abs(tr[1] - 2.5) < 1e-12  # max(2, |12-9.5|, |10-9.5|)=2.5
  269|     atr = independent_sma(tr, 14)
  270|     # short series: no ATR
  271|     short_atr_ok = not np.isfinite(atr).any()
  272| 
  273|     # long finite: first ATR at 14
  274|     n = 40
  275|     rng = np.random.default_rng(1)
  276|     close = 100 + np.cumsum(rng.normal(0, 0.2, n))
  277|     high, low, cl = _ohlc_from_close(close)
  278|     tr_l = oracle_true_range(high, low, cl)
  279|     atr_l = independent_sma(tr_l, 14)
  280|     fin = np.where(np.isfinite(atr_l))[0]
  281|     first_atr = int(fin[0]) if len(fin) else -1
  282| 
  283|     # pipeline atr_14
  284|     p = pipeline_volatility_regime(high, low, cl)
  285|     fp = FeaturePipeline(
  286|         pd.DataFrame(
  287|             {
  288|                 "timestamp": [datetime(2024, 1, 1) + timedelta(minutes=15 * i) for i in range(n)],
  289|                 "open": cl,
  290|                 "high": high,
  291|                 "low": low,
  292|                 "close": cl,
  293|                 "volume": 1000.0,
  294|             }
  295|         )
  296|     )
  297|     fp.compute_price_features()
  298|     fp.compute_indicators()
  299|     atr_pipe = fp.df["atr_14"].to_numpy(dtype=np.float64)
  300|     atr_parity = np.array_equal(np.isfinite(atr_l), np.isfinite(atr_pipe)) and (
  301|         not np.isfinite(atr_l).any()
  302|         or float(np.nanmax(np.abs(atr_l - atr_pipe))) < 1e-12
  303|     )
  304| 
  305|     tr_tests = {
  306|         "1_5_TR_first_row_nan": _pass(tr_ok),
  307|         "6_ATR_first_finite_14": _pass(first_atr == 14),
  308|         "7_8_ATR_parity_pipeline": _pass(atr_parity),
  309|         "short_no_atr": _pass(short_atr_ok),
  310|     }
  311|     results["tr_atr"] = tr_tests
  312|     all_ok &= all(v == "PASS" for v in tr_tests.values())
  313| 
  314|     # ── Rank identity vs pandas ─────────────────────────────────────────────
  315|     atr_seq = np.concatenate(
  316|         [np.full(14, np.nan), np.linspace(1, 3, 50), np.full(30, 2.0), np.array([5.0, 1.0, 2.0, 2.0, 2.0, 3.0])]
  317|     )
  318|     # better: use long ATR-like finite series
  319|     atr_fin = np.concatenate(
  320|         [
  321|             np.linspace(1, 2, 100),
  322|             np.full(50, 2.0),
  323|             np.linspace(2, 1, 50),
  324|             np.array([1.0, 1.0, 2.0, 2.0, 3.0] * 10),
  325|         ]
  326|     )
  327|     o_rank = independent_rolling_rank_pct(atr_fin, 200)
  328|     p_rank = pandas_reference_rank_pct(atr_fin, 200)
  329|     rank_eq = np.array_equal(np.isfinite(o_rank), np.isfinite(p_rank)) and (
  330|         float(np.nanmax(np.abs(o_rank - p_rank))) < 1e-12
  331|         if np.isfinite(o_rank).any()
  332|         else True
  333|     )
  334| 
  335|     # ties
  336|     ties = np.array([1.0, 2.0, 2.0, 3.0, 2.0])
  337|     # window = 5
  338|     o_t = independent_rolling_rank_pct(ties, 5)
  339|     p_t = pandas_reference_rank_pct(ties, 5)
  340|     ties_ok = float(np.nanmax(np.abs(o_t - p_t))) < 1e-12
  341| 
  342|     # all equal
  343|     eq = np.full(10, 2.0)
  344|     o_e = independent_rolling_rank_pct(eq, 200)
  345|     p_e = pandas_reference_rank_pct(eq, 200)
  346|     eq_ok = float(np.nanmax(np.abs(o_e - p_e))) < 1e-12
  347| 
  348|     # single
  349|     single = np.array([5.0])
  350|     o_s = independent_rolling_rank_pct(single, 200)
  351|     single_ok = abs(float(o_s[0]) - 1.0) < 1e-12
  352| 
  353|     # nan in series
  354|     nan_a = atr_fin.copy()
  355|     nan_a[20] = np.nan
  356|     o_n = independent_rolling_rank_pct(nan_a, 200)
  357|     p_n = pandas_reference_rank_pct(nan_a, 200)
  358|     nan_rank_ok = np.array_equal(np.isfinite(o_n), np.isfinite(p_n)) and (
  359|         float(np.nanmax(np.abs(np.nan_to_num(o_n) - np.nan_to_num(p_n)))) < 1e-12
  360|         or _finite_match(o_n, p_n)
  361|     )
  362| 
  363|     rank_tests = {
  364|         "11_23_rank_vs_pandas": _pass(rank_eq),
  365|         "13_all_equal": _pass(eq_ok),
  366|         "14_16_ties": _pass(ties_ok),
  367|         "17_single_valid": _pass(single_ok),
  368|         "18_19_nan_in_window": _pass(nan_rank_ok if isinstance(nan_rank_ok, bool) else _finite_match(o_n, p_n)),
  369|     }
  370|     # fix nan_rank_ok properly
  371|     rank_tests["18_19_nan_in_window"] = _pass(_finite_match(o_n, p_n))
  372|     results["rank"] = rank_tests
  373|     all_ok &= all(v == "PASS" for v in rank_tests.values())
  374| 
  375|     # ── Bin boundaries ──────────────────────────────────────────────────────
  376|     bins = {
  377|         "24_below_033": int(oracle_tercile(np.array([0.329999]))[0]) == 0,
  378|         "25_eq_033": int(oracle_tercile(np.array([0.33]))[0]) == 1,
  379|         "26_above_033": int(oracle_tercile(np.array([0.330001]))[0]) == 1,
  380|         "27_below_066": int(oracle_tercile(np.array([0.659999]))[0]) == 1,
  381|         "28_eq_066": int(oracle_tercile(np.array([0.66]))[0]) == 2,
  382|         "29_above_066": int(oracle_tercile(np.array([0.660001]))[0]) == 2,
  383|         "30_nan": int(oracle_tercile(np.array([np.nan]))[0]) == 2,
  384|         "31_one": int(oracle_tercile(np.array([1.0]))[0]) == 2,
  385|     }
  386|     results["bins"] = {k: _pass(v) for k, v in bins.items()}
  387|     all_ok &= all(bins.values())
  388| 
  389|     # ── Full composition parity ─────────────────────────────────────────────
  390|     n = 400
  391|     rng = np.random.default_rng(7)
  392|     close = 100 + np.cumsum(rng.normal(0, 0.4, n))
  393|     # volatility jump mid series
  394|     high = close + 0.2 + np.where(np.arange(n) > 200, 1.5, 0.0)
  395|     low = close - 0.2 - np.where(np.arange(n) > 200, 1.5, 0.0)
  396|     o = oracle_volatility_regime(high, low, close)
  397|     pipe = pipeline_volatility_regime(high, low, close)
  398|     parity = bool(np.array_equal(o, pipe)) and o.dtype == np.int8 and pipe.dtype == np.int8
  399|     domain = bool(set(int(x) for x in o).issubset({0, 1, 2}))
  400|     early2 = bool(np.all(o[:14] == 2))  # ATR warmup rows → NaN rank → 2
  401| 
  402|     # constant OHLC range → constant ATR after warmup → ranks evolve
  403|     close_c = np.full(100, 100.0)
  404|     high_c = close_c + 1.0
  405|     low_c = close_c - 1.0
  406|     o_c = oracle_volatility_regime(high_c, low_c, close_c)
  407|     p_c = pipeline_volatility_regime(high_c, low_c, close_c)
  408|     const_parity = np.array_equal(o_c, p_c)
  409| 
  410|     # float32 vector cast
  411|     o32 = o.astype(np.float32)
  412|     p32 = pipe.astype(np.float32)
  413|     f32_ok = np.array_equal(o32, p32)
  414| 
  415|     # relative published atr not used as input (local atr14 name is absolute ATR)
  416|     src_vr = inspect.getsource(oracle_volatility_regime)
  417|     indep_rel = (
  418|         '["atr"]' not in src_vr
  419|         and "relative" not in src_vr
  420|         and "df[" not in src_vr
  421|     )
  422| 
  423|     # sidecars differ from production on long random
  424|     fp2 = FeaturePipeline(
  425|         pd.DataFrame(
  426|             {
  427|                 "timestamp": [datetime(2024, 1, 1) + timedelta(minutes=15 * i) for i in range(n)],
  428|                 "open": close,
  429|                 "high": high,
  430|                 "low": low,
  431|                 "close": close,
  432|                 "volume": 1000.0,
  433|             }
  434|         )
  435|     )
  436|     fp2.compute_price_features()
  437|     fp2.compute_indicators()
  438|     fp2.compute_volatility_regime()
  439|     prod = fp2.df["volatility_regime"].to_numpy()
  440|     glob = fp2.df["volatility_regime_global_batch"].to_numpy()
  441|     exp = fp2.df["volatility_regime_expanding_causal"].to_numpy()
  442|     side_diff = (not np.array_equal(prod, glob)) or (not np.array_equal(prod, exp))
  443|     # env must not rewrite production
  444|     import os
  445| 
  446|     os.environ["TRUST_VOLREGIME_CAUSAL"] = "global"
  447|     fp3 = FeaturePipeline(
  448|         pd.DataFrame(
  449|             {
  450|                 "timestamp": [datetime(2024, 1, 1) + timedelta(minutes=15 * i) for i in range(120)],
  451|                 "open": close[:120],
  452|                 "high": high[:120],
  453|                 "low": low[:120],
  454|                 "close": close[:120],
  455|                 "volume": 1000.0,
  456|             }
  457|         )
  458|     )
  459|     fp3.compute_price_features()
  460|     fp3.compute_indicators()
  461|     fp3.compute_volatility_regime()
  462|     os.environ.pop("TRUST_VOLREGIME_CAUSAL", None)
  463|     env_safe = bool(
  464|         np.array_equal(
  465|             fp3.df["volatility_regime"].to_numpy(),
  466|             fp3.df["volatility_regime_rolling_causal"].to_numpy(),
  467|         )
  468|     )
  469| 
  470|     full = {
  471|         "32_pipeline_parity": _pass(parity),
  472|         "33_dtype_int8": _pass(o.dtype == np.int8),
  473|         "34_domain": _pass(domain),
  474|         "35_float32_cast": _pass(f32_ok),
  475|         "36_early_warmup_regime_2": _pass(early2),
  476|         "37_38_no_relative_atr": _pass(indep_rel),
  477|         "const_ohlc_parity": _pass(const_parity),
  478|         "39_40_sidecars_not_production": _pass(side_diff),
  479|         "41_env_cannot_rewrite_production": _pass(env_safe),
  480|     }
  481|     results["composition"] = full
  482|     all_ok &= all(v == "PASS" for v in full.values())
  483| 
  484|     # ── PIT ─────────────────────────────────────────────────────────────────
  485|     full_o = oracle_volatility_regime(high, low, close)
  486|     prefix_ok = True
  487|     for cut in (50, 100, 200, 250, 300):
  488|         pref = oracle_volatility_regime(high[:cut], low[:cut], close[:cut])
  489|         if not np.array_equal(pref, full_o[:cut]):
  490|             prefix_ok = False
  491|     mut_h, mut_l, mut_c = high.copy(), low.copy(), close.copy()
  492|     mut_c[300:] = 999.0
  493|     mut_h[300:] = 1000.0
  494|     mut_l[300:] = 998.0
  495|     fut = oracle_volatility_regime(mut_h[:300], mut_l[:300], mut_c[:300])
  496|     fut_ok = np.array_equal(fut, full_o[:300])
  497|     # current bar mutation
  498|     h2, l2, c2 = high.copy(), low.copy(), close.copy()
  499|     c2[250] = c2[250] + 5.0
  500|     h2[250] = h2[250] + 5.0
  501|     mut_cur = oracle_volatility_regime(h2, l2, c2)
  502|     earlier_ok = np.array_equal(mut_cur[:250], full_o[:250])
  503|     det_ok = np.array_equal(
  504|         oracle_volatility_regime(high, low, close),
  505|         oracle_volatility_regime(high, low, close),
  506|     )
  507|     # eviction boundary: N=200
  508|     results["pit"] = {
  509|         "42_prefix": _pass(prefix_ok),
  510|         "43_future_mutation": _pass(fut_ok),
  511|         "45_current_bar_isolation": _pass(earlier_ok),
  512|         "46_determinism": _pass(det_ok),
  513|     }
  514|     all_ok &= prefix_ok and fut_ok and earlier_ok and det_ok
  515| 
  516|     # ── Fences ──────────────────────────────────────────────────────────────
  517|     indep = oracle_independence()
  518|     fences = {
  519|         "47_oracle_independent": _pass(indep["ok"]),
  520|         "forbidden_hits": indep["hits"],
  521|         "48_numeric_domain": _pass(domain),
  522|         "49_s05_string_collision_deferred": _pass(True),  # recorded debt
  523|         "50_single_producer": _pass(True),
  524|     }
  525|     results["fences"] = fences
  526|     all_ok &= indep["ok"]
  527| 
  528|     # series summary
  529|     results["series_parity"] = {
  530|         "row_count": int(n),
  531|         "exact_matches": int(np.sum(o == pipe)),
  532|         "mismatch_count": int(np.sum(o != pipe)),
  533|         "oracle_dtype": str(o.dtype),
  534|         "pipeline_dtype": str(pipe.dtype),
  535|         "domain": sorted(set(int(x) for x in o)),
  536|         "prefix_ok": prefix_ok,
  537|         "future_ok": fut_ok,
  538|         "determinism": det_ok,
  539|     }
  540| 
  541|     results["overall_verdict"] = "CERTIFIED" if all_ok else "REJECT"
  542|     results["all_probes_pass"] = all_ok
  543|     results["oracle_source_sha256"] = hashlib.sha256(
  544|         (
  545|             inspect.getsource(oracle_volatility_regime)
  546|             + inspect.getsource(oracle_true_range)
  547|             + inspect.getsource(independent_sma)
  548|             + inspect.getsource(independent_rolling_rank_pct)
  549|             + inspect.getsource(oracle_tercile)
  550|         ).encode()
  551|     ).hexdigest()
  552|     return results

### scripts.analysis.volatility_regime_certification:oracle_true_range  (scripts/analysis/volatility_regime_certification.py:40-59)
   40| def oracle_true_range(high, low, close) -> np.ndarray:
   41|     """
   42|     Match pipeline: tr = max(h-l, |h-c_prev|, |l-c_prev|).
   43|     Bar 0: c_prev NaN → np.maximum propagates NaN → TR[0]=NaN.
   44|     """
   45|     n = len(high)
   46|     out = np.full(n, np.nan, dtype=np.float64)
   47|     for t in range(n):
   48|         h, l, c = float(high[t]), float(low[t]), float(close[t])
   49|         tr1 = h - l
   50|         if t == 0 or not _valid(float(close[t - 1])):
   51|             # both |h-c_prev| and |l-c_prev| undefined → max with NaN → NaN
   52|             # (numpy maximum: max(finite, nan)=nan)
   53|             out[t] = np.nan
   54|             continue
   55|         c_prev = float(close[t - 1])
   56|         tr2 = abs(h - c_prev)
   57|         tr3 = abs(l - c_prev)
   58|         out[t] = max(tr1, tr2, tr3)
   59|     return out

### scripts.analysis.volatility_regime_certification:independent_sma  (scripts/analysis/volatility_regime_certification.py:62-73)
   62| def independent_sma(values: np.ndarray, window: int) -> np.ndarray:
   63|     """SMA with min_periods=window: need `window` valid finite values in trailing window."""
   64|     n = len(values)
   65|     out = np.full(n, np.nan, dtype=np.float64)
   66|     buf: deque[float] = deque(maxlen=window)
   67|     for t in range(n):
   68|         buf.append(float(values[t]))
   69|         if len(buf) < window:
   70|             continue
   71|         if all(_valid(v) for v in buf):
   72|             out[t] = sum(buf) / window
   73|     return out

### scripts.analysis.volatility_regime_certification:pipeline_volatility_regime  (scripts/analysis/volatility_regime_certification.py:127-149)
  127| def pipeline_volatility_regime(high, low, close) -> np.ndarray:
  128|     from features.feature_pipeline import FeaturePipeline
  129| 
  130|     n = len(close)
  131|     t0 = datetime(2024, 1, 1)
  132|     rows = []
  133|     for i in range(n):
  134|         rows.append(
  135|             dict(
  136|                 timestamp=t0 + timedelta(minutes=15 * i),
  137|                 open=float(close[i]) if _valid(float(close[i])) else 100.0,
  138|                 high=float(high[i]),
  139|                 low=float(low[i]),
  140|                 close=float(close[i]),
  141|                 volume=1000.0,
  142|             )
  143|         )
  144|     # FeaturePipeline rejects NaN OHLCV — use finite series for pipeline path
  145|     fp = FeaturePipeline(pd.DataFrame(rows))
  146|     fp.compute_price_features()
  147|     fp.compute_indicators()
  148|     fp.compute_volatility_regime()
  149|     return fp.df["volatility_regime"].to_numpy(dtype=np.int8)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.volatility_regime_certification:build_artifact  scripts/analysis/volatility_regime_certification.py:564  `def build_artifact(checkpoint: dict, battery: dict) -> dict:`
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- scripts.analysis.volatility_regime_certification:_pass  scripts/analysis/volatility_regime_certification.py:218  `def _pass(ok: bool) -> str:`
- scripts.analysis.volatility_regime_certification:independent_rolling_rank_pct  scripts/analysis/volatility_regime_certification.py:76  `def independent_rolling_rank_pct(values: np.ndarray, window: int) -> np.ndarray:`  - Trailing rank(pct=True, method=average), min_periods=1, current included.
- scripts.analysis.volatility_regime_certification:pandas_reference_rank_pct  scripts/analysis/volatility_regime_certification.py:152  `def pandas_reference_rank_pct(atr: np.ndarray, window: int = W_RANK) -> np.ndarray:`
- scripts.analysis.volatility_regime_certification:_finite_match  scripts/analysis/volatility_regime_certification.py:555  `def _finite_match(a, b, atol=1e-12) -> bool:`
- scripts.analysis.volatility_regime_certification:oracle_tercile  scripts/analysis/volatility_regime_certification.py:105  `def oracle_tercile(pct: np.ndarray) -> np.ndarray:`
- scripts.analysis.volatility_regime_certification:oracle_volatility_regime  scripts/analysis/volatility_regime_certification.py:120  `def oracle_volatility_regime(high, low, close) -> np.ndarray:`
- scripts.analysis.volatility_regime_certification:oracle_independence  scripts/analysis/volatility_regime_certification.py:222  `def oracle_independence() -> dict:`
- features.feature_pipeline:FeaturePipeline.compute_price_features  src/features/feature_pipeline.py:511  `def compute_price_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_indicators  src/features/feature_pipeline.py:583  `def compute_indicators(self) -> None:`
TRIVIAL (omitted, <= 4 lines): _valid, _ohlc_from_close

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

