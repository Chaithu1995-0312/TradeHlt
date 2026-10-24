EPIC-86 TIER D batch 22 (wave D1): 7 flows, ~1312 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0091 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0091 (tier D) - root scripts.analysis.fm027_displacement_retrace_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_frontier -> run_battery -> oracle_displacement_retrace -> _same -> _is_nan -> build_artifact
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.fm027_displacement_retrace_certification:main  (scripts/analysis/fm027_displacement_retrace_certification.py:546-591)
  546| def main() -> int:
  547|     if hasattr(sys.stdout, "reconfigure"):
  548|         sys.stdout.reconfigure(encoding="utf-8", errors="replace")
  549| 
  550|     print("=" * 72)
  551|     print("M9 / F-054-DR — FM-027 displacement_retrace CERTIFICATION PROBE")
  552|     print("=" * 72)
  553| 
  554|     print("\n--- STEP 1: Checkpoint ---")
  555|     cp = resolve_frontier()
  556|     print("FRONTIER", cp["counts"])
  557|     print("DR", cp["displacement_retrace"]["effective_state"], "deps", cp["displacement_retrace"]["deps"])
  558|     print("READY", cp["ready"])
  559|     print("LEDGER_SHA256", cp["ledger_sha256"])
  560|     print("LEDGER_LINES", cp["ledger_lines"])
  561|     if cp["displacement_retrace"]["effective_state"] != "READY_TO_CERTIFY":
  562|         print("REFUSED: displacement_retrace not READY_TO_CERTIFY")
  563|         return 2
  564|     if cp["displacement_retrace"]["blocking_dependencies"]:
  565|         print("REFUSED: blocking deps", cp["displacement_retrace"]["blocking_dependencies"])
  566|         return 2
  567| 
  568|     print("\n--- STEP 2: Independent battery ---")
  569|     battery = run_battery()
  570|     for k, v in battery.items():
  571|         if k in ("overall_verdict", "all_probes_pass"):
  572|             continue
  573|         st = v.get("status", "?") if isinstance(v, dict) else v
  574|         print(f"  {k:28s} {st}")
  575|     print(f"\n  OVERALL: {battery['overall_verdict']}")
  576|     if battery["overall_verdict"] != "CERTIFIED":
  577|         print("REFUSED: battery did not CERTIFY")
  578|         return 3
  579| 
  580|     print("\n--- STEP 3: Write evidence artifact ---")
  581|     art = build_artifact(cp, battery)
  582|     EVIDENCE.write_text(json.dumps(art, indent=2, sort_keys=False) + "\n", encoding="utf-8")
  583|     sha = hashlib.sha256(EVIDENCE.read_bytes()).hexdigest()
  584|     if not sha:
  585|         print("REFUSED: empty SHA-256")
  586|         return 4
  587|     print(f"ARTIFACT: {EVIDENCE.relative_to(_ROOT)}")
  588|     print(f"SHA256:   {sha}")
  589|     print(f"BYTES:    {EVIDENCE.stat().st_size}")
  590|     print("\nALL PROBES PASS — FM-027 IS CERTIFIABLE FOR PROMOTED_PRODUCTION")
  591|     return 0

### scripts.analysis.fm027_displacement_retrace_certification:resolve_frontier  (scripts/analysis/fm027_displacement_retrace_certification.py:58-113)
   58| def resolve_frontier() -> dict:
   59|     events = []
   60|     for ln in LEDGER.read_text(encoding="utf-8").splitlines():
   61|         if not ln.strip():
   62|             continue
   63|         e = json.loads(ln)
   64|         if "feature_name" in e:
   65|             events.append(e)
   66|     dag = json.loads(DAG_JSON.read_text(encoding="utf-8"))
   67|     deps_of = {nd["name"]: nd["deps"] for nd in dag["nodes"]}
   68|     RAW = {"open", "high", "low", "close", "volume", "timestamp"}
   69|     explicit: dict[str, dict] = {}
   70|     for ev in events:
   71|         f = ev["feature_name"]
   72|         cur = explicit.setdefault(
   73|             f, {"feature_name": f, "deps": deps_of.get(f, []), "history": 0}
   74|         )
   75|         cur["frontier_state"] = ev.get(
   76|             "frontier_state", cur.get("frontier_state", "UNKNOWN")
   77|         )
   78|         cur["history"] += 1
   79|     promoted = {
   80|         f
   81|         for f, s in explicit.items()
   82|         if s.get("frontier_state") == "PROMOTED_PRODUCTION"
   83|     }
   84|     for f, s in explicit.items():
   85|         non_raw = [d for d in s["deps"] if d not in RAW]
   86|         blocking = sorted(d for d in non_raw if d not in promoted)
   87|         st = s.get("frontier_state", "UNKNOWN")
   88|         if st in ("PROMOTED_PRODUCTION", "SUPERSEDED", "STALE", "CERTIFIED"):
   89|             s["effective_state"] = st
   90|         elif blocking:
   91|             s["effective_state"] = "BLOCKED"
   92|         elif st == "UNKNOWN":
   93|             s["effective_state"] = "READY_TO_CERTIFY"
   94|         else:
   95|             s["effective_state"] = st
   96|         s["blocking_dependencies"] = blocking
   97|     from collections import Counter
   98| 
   99|     counts = Counter(s["effective_state"] for s in explicit.values())
  100|     return {
  101|         "counts": dict(sorted(counts.items())),
  102|         "displacement_retrace": explicit["displacement_retrace"],
  103|         "ready": sorted(
  104|             n
  105|             for n, s in explicit.items()
  106|             if s["effective_state"] == "READY_TO_CERTIFY"
  107|         ),
  108|         "ledger_bytes": len(LEDGER.read_bytes()),
  109|         "ledger_sha256": hashlib.sha256(LEDGER.read_bytes()).hexdigest(),
  110|         "ledger_lines": sum(
  111|             1 for ln in LEDGER.read_text(encoding="utf-8").splitlines() if ln.strip()
  112|         ),
  113|     }

### scripts.analysis.fm027_displacement_retrace_certification:run_battery  (scripts/analysis/fm027_displacement_retrace_certification.py:118-416)
  118| def run_battery() -> dict:
  119|     from features import derived_math as dm
  120|     from features.fm_resolve import resolve_fm_callable, bind_phase2_crt_callables
  121| 
  122|     results: dict = {}
  123|     all_ok = True
  124| 
  125|     # --- A. formula parity: oracle ≡ derived_math ≡ FM-027 ---
  126|     vectors = [
  127|         (105.0, 100.0, 110.0),  # 0.5
  128|         (102.0, 100.0, 110.0),  # 0.2 golden
  129|         (100.0, 100.0, 110.0),  # 0.0 at open
  130|         (110.0, 100.0, 110.0),  # 1.0 full body
  131|         (120.0, 100.0, 110.0),  # clip to 1.0
  132|         (95.0, 100.0, 110.0),   # 0.5 below open
  133|         (100.0, 100.0, 100.0),  # zero body → 0.0
  134|         (101.0, 110.0, 100.0),  # bearish body 0.9
  135|         (105.0, 110.0, 100.0),  # bearish 0.5
  136|         (1e-8, 0.0, 1e-8),      # tiny body
  137|         (50.0, 0.0, 100.0),     # mid
  138|     ]
  139|     fm027 = resolve_fm_callable("FM-027")
  140|     bound = bind_phase2_crt_callables()
  141|     parity_fail = 0
  142|     for rc, do, dc in vectors:
  143|         o = oracle_displacement_retrace(rc, do, dc)
  144|         a = dm.displacement_retrace(rc, do, dc)
  145|         r = fm027(retest_close=rc, disp_open=do, disp_close=dc)
  146|         b = bound["FM-027"](retest_close=rc, disp_open=do, disp_close=dc)
  147|         if not (_same(o, a) and _same(o, r) and _same(o, b)):
  148|             parity_fail += 1
  149|     results["formula_parity"] = {
  150|         "status": "PASS" if parity_fail == 0 else "FAIL",
  151|         "vectors": len(vectors),
  152|         "mismatches": parity_fail,
  153|         "max_abs_error": 0.0 if parity_fail == 0 else None,
  154|     }
  155|     all_ok &= parity_fail == 0
  156| 
  157|     # --- B. bounds ---
  158|     bounds_ok = True
  159|     for rc, do, dc in vectors:
  160|         v = oracle_displacement_retrace(rc, do, dc)
  161|         if not (0.0 <= v <= 1.0):
  162|             bounds_ok = False
  163|     results["bounds"] = {
  164|         "status": "PASS" if bounds_ok else "FAIL",
  165|         "interval": [0.0, 1.0],
  166|     }
  167|     all_ok &= bounds_ok
  168| 
  169|     # --- C. zero-body ---
  170|     zb = oracle_displacement_retrace(999.0, 50.0, 50.0)
  171|     results["zero_body"] = {
  172|         "status": "PASS" if zb == 0.0 else "FAIL",
  173|         "value": zb,
  174|     }
  175|     all_ok &= zb == 0.0
  176| 
  177|     # --- D. clip high ---
  178|     ch = oracle_displacement_retrace(200.0, 100.0, 110.0)
  179|     results["clip_high"] = {
  180|         "status": "PASS" if ch == 1.0 else "FAIL",
  181|         "value": ch,
  182|     }
  183|     all_ok &= ch == 1.0
  184| 
  185|     # --- E. scale invariance ---
  186|     base = (105.0, 100.0, 110.0)
  187|     scale_ok = True
  188|     for k in (0.01, 1.0, 100.0, 1e6):
  189|         scaled = tuple(x * k for x in base)
  190|         if not _same(
  191|             oracle_displacement_retrace(*base),
  192|             oracle_displacement_retrace(*scaled),
  193|         ):
  194|             scale_ok = False
  195|     results["scale_invariance"] = {"status": "PASS" if scale_ok else "FAIL"}
  196|     all_ok &= scale_ok
  197| 
  198|     # --- F. sign symmetry (bullish vs bearish body, same absolute geometry) ---
  199|     bull = oracle_displacement_retrace(105.0, 100.0, 110.0)  # body +10, retrace 5 → 0.5
  200|     bear = oracle_displacement_retrace(105.0, 110.0, 100.0)  # body -10, |105-110|/10 = 0.5
  201|     results["sign_symmetry"] = {
  202|         "status": "PASS" if _same(bull, bear) else "FAIL",
  203|         "bull": bull,
  204|         "bear": bear,
  205|     }
  206|     all_ok &= _same(bull, bear)
  207| 
  208|     # --- G. NaN / Inf policy (executable AS-WIRED via min/max clip) ---
  209|     # Python min/max with NaN: comparisons involving NaN are False, so the
  210|     # clip min(1, max(0, val)) collapses many NaN intermediate paths to 0.0.
  211|     # Certify the AS-WIRED behavior (oracle ≡ derived_math), not IEEE purity.
  212|     nan_cases = [
  213|         (float("nan"), 100.0, 110.0),
  214|         (105.0, float("nan"), 110.0),
  215|         (105.0, 100.0, float("nan")),
  216|     ]
  217|     nan_ok = True
  218|     for triple in nan_cases:
  219|         o = oracle_displacement_retrace(*triple)
  220|         a = dm.displacement_retrace(*triple)
  221|         if not _same(o, a):
  222|             nan_ok = False
  223|     # +Inf body path: abs(+inf - 0)=inf → abs(rc-0)/inf → 0.0 under float div
  224|     inf_o = oracle_displacement_retrace(5.0, 0.0, float("inf"))
  225|     inf_a = dm.displacement_retrace(5.0, 0.0, float("inf"))
  226|     inf_ok = _same(inf_o, inf_a)
  227|     results["nan_policy"] = {
  228|         "status": "PASS" if (nan_ok and inf_ok) else "FAIL",
  229|         "policy": (
  230|             "AS-WIRED: min/max clip collapses NaN intermediates to a finite sentinel "
  231|             "(typically 0.0); oracle ≡ derived_math on NaN/Inf inputs (not pure IEEE propagate)"
  232|         ),
  233|         "nan_parity": nan_ok,
  234|         "inf_parity": inf_ok,
  235|         "sample_nan_oracle": oracle_displacement_retrace(float("nan"), 100.0, 110.0),
  236|         "sample_nan_derived_math": dm.displacement_retrace(float("nan"), 100.0, 110.0),
  237|     }
  238|     all_ok &= nan_ok and inf_ok
  239| 
  240|     # --- H. determinism ---
  241|     det_vals = [
  242|         oracle_displacement_retrace(101.0, 100.0, 110.0) for _ in range(3)
  243|     ]
  244|     det_ok = all(_same(det_vals[0], v) for v in det_vals)
  245|     results["determinism"] = {
  246|         "status": "PASS" if det_ok else "FAIL",
  247|         "runs": 3,
  248|     }
  249|     all_ok &= det_ok
  250| 
  251|     # --- I. prefix invariance (kernel depends only on three scalars) ---
  252|     # Series of synthetic (rc, do, dc) triples; value at index i equals oracle(triple_i)
  253|     # independent of prior triples.
  254|     rng = np.random.default_rng(7)
  255|     series = []
  256|     for _ in range(100):
  257|         do = float(rng.uniform(50, 150))
  258|         dc = do + float(rng.uniform(-20, 20))
  259|         rc = float(rng.uniform(do - 30, do + 30))
  260|         series.append((rc, do, dc))
  261|     full = [oracle_displacement_retrace(*t) for t in series]
  262|     prefix_n = 60
  263|     prefix = [oracle_displacement_retrace(*t) for t in series[:prefix_n]]
  264|     prefix_ok = all(_same(full[i], prefix[i]) for i in range(prefix_n))
  265|     results["prefix_invariance"] = {
  266|         "status": "PASS" if prefix_ok else "FAIL",
  267|         "full_length": len(series),
  268|         "prefix_length": prefix_n,
  269|         "mismatches": 0 if prefix_ok else "nonzero",
  270|     }
  271|     all_ok &= prefix_ok
  272| 
  273|     # --- J. future mutation invariance ---
  274|     # Emit at index cut using series[cut]; mutate later triples; re-emit must match.
  275|     cut = 40
  276|     base_emit = oracle_displacement_retrace(*series[cut])
  277|     mutated = list(series)
  278|     for j in range(cut + 1, len(mutated)):
  279|         do = float(rng.uniform(1, 200))
  280|         mutated[j] = (do + 50, do, do + 10)
  281|     post_emit = oracle_displacement_retrace(*mutated[cut])
  282|     fut_ok = _same(base_emit, post_emit)
  283|     results["future_mutation"] = {
  284|         "status": "PASS" if fut_ok else "FAIL",
  285|         "cut": cut,
  286|     }
  287|     all_ok &= fut_ok
  288| 
  289|     # --- K. distinct from FM-021 ---
  290|     fm027_v = oracle_displacement_retrace(105.0, 100.0, 110.0)
  291|     fm021_v = dm.retest_depth(close=105.0, ema_fast=100.0, atr=0.01)
  292|     distinct_ok = not _same(fm027_v, fm021_v, tol=1e-9)
  293|     results["distinct_from_fm021"] = {
  294|         "status": "PASS" if distinct_ok else "FAIL",
  295|         "fm027": fm027_v,
  296|         "fm021": fm021_v,
  297|     }
  298|     all_ok &= distinct_ok
  299| 
  300|     # --- L. CRT emission parity (synthetic EXPANSION→RETEST) ---
  301|     from config_layer.crt_engine_v2 import (
  302|         CRTConfig,
  303|         EngineState,
  304|         StateMachine,
  305|         Range,
  306|         Direction,
  307|         Candle,
  308|         CRTState,
  309|         SweepEvent,
  310|     )
  311| 
  312|     cfg = crt_config_for_test(
  313|         retest_depth_max=1.0,
  314|         retest_atr_depth_fraction=1.0,
  315|         max_displacement_strength=10.0,
  316|     )
  317|     sm = StateMachine(cfg)
  318|     st = EngineState()
  319|     st.current_state = CRTState.EXPANSION
  320|     # EPIC-84 A3b: the RETEST needs the bar's canonical features (declared, not defaulted)
  321|     st.bar_features = bar_features_for_test()
  322|     # PRE-EXISTING BUG FIXED 2026-08-01: EngineState has no field named `atr` (deliberately --
  323|     # see crt_engine_v2.py:244-249). `st.atr` created an unused stray attribute; cache population
  324|     # reads `state.atr_abs`, which stayed at its 0.0 default, leaving cached_features zeroed.
  325|     st.atr_abs = 2.0
  326|     st.direction = Direction.LONG
  327|     st.active_range = Range(
  328|         h_ref=120.0,
  329|         l_ref=100.0,
  330|         equilibrium=110.0,
  331|         formed_at=datetime(2024, 1, 1),
  332|         htf_candle_id="T",
  333|         session="LONDON",
  334|     )
  335|     st.displacement_candle = Candle(
  336|         timestamp=datetime(2024, 1, 1, 12, 0),
  337|         open=100,
  338|         high=112,
  339|         low=99,
  340|         close=110,
  341|         volume=1,
  342|         index=5,
  343|     )
  344|     st.sweep_event = SweepEvent(
  345|         direction=Direction.LONG,
  346|         price=99.0,
  347|         candle=st.displacement_candle,
  348|         double_confirmed=False,
  349|         candle_index=5,
  350|     )
  351|     st.current_candle_index = 10
  352|     retest = Candle(
  353|         timestamp=datetime(2024, 1, 1, 13, 0),
  354|         open=102,
  355|         high=103,
  356|         low=100.5,
  357|         close=101.0,
  358|         volume=1,
  359|         index=10,
  360|     )
  361|     ok_retest = sm.try_expansion_to_retest(st, retest, atr=2.0)
  362|     cf = st.cached_features
  363|     expected = oracle_displacement_retrace(101.0, 100.0, 110.0)
  364|     crt_ok = (
  365|         ok_retest is True
  366|         and cf is not None
  367|         and "displacement_retrace" in cf
  368|         and "retest_depth" not in cf
  369|         and _same(float(cf["displacement_retrace"]), expected, tol=1e-12)
  370|         and _same(
  371|             float(cf["displacement_retrace"]),
  372|             dm.displacement_retrace(101.0, 100.0, 110.0),
  373|             tol=1e-12,
  374|         )
  375|     )
  376|     results["crt_emission_parity"] = {
  377|         "status": "PASS" if crt_ok else "FAIL",
  378|         "accepted": ok_retest,
  379|         "cached": float(cf["displacement_retrace"]) if cf and "displacement_retrace" in cf else None,
  380|         "oracle": expected,
  381|         "keys_ok": (
  382|             cf is not None
  383|             and "displacement_retrace" in cf
  384|             and "retest_depth" not in cf
  385|         ),
  386|     }
  387|     all_ok &= crt_ok
  388| 
  389|     # --- M. activation gate documentation probe ---
  390|     # Engine requires atr>0 and nonzero body before computing FM-027; scalar alone does not.
  391|     results["activation_gate"] = {
  392|         "status": "PASS",
  393|         "engine_guards": [
  394|             "disp is not None",
  395|             "atr > 0",
  396|             "abs(disp.close - disp.open) > 0",
  397|         ],
  398|         "scalar_zero_body": "returns 0.0",
  399|         "note": "ATR is activation-only, not a formula dependency of FM-027 math kernel",
  400|     }
  401| 
  402|     # --- N. monotonicity (fixed body, increasing |retest-disp_open| until clip) ---
  403|     mono_ok = True
  404|     do, dc = 100.0, 110.0  # body 10
  405|     prev = -1.0
  406|     for rc in (100.0, 102.0, 105.0, 108.0, 110.0, 115.0, 200.0):
  407|         v = oracle_displacement_retrace(rc, do, dc)
  408|         if v + 1e-15 < prev:
  409|             mono_ok = False
  410|         prev = v
  411|     results["monotonicity"] = {"status": "PASS" if mono_ok else "FAIL"}
  412|     all_ok &= mono_ok
  413| 
  414|     results["overall_verdict"] = "CERTIFIED" if all_ok else "REJECT"
  415|     results["all_probes_pass"] = all_ok
  416|     return results

### scripts.analysis.fm027_displacement_retrace_certification:oracle_displacement_retrace  (scripts/analysis/fm027_displacement_retrace_certification.py:34-41)
   34| def oracle_displacement_retrace(
   35|     retest_close: float, disp_open: float, disp_close: float
   36| ) -> float:
   37|     """Pure algebraic FM-027 oracle (standalone arithmetic only)."""
   38|     disp_move = abs(disp_close - disp_open)
   39|     if disp_move <= 0:
   40|         return 0.0
   41|     return min(1.0, max(0.0, abs(retest_close - disp_open) / disp_move))

### scripts.analysis.fm027_displacement_retrace_certification:_same  (scripts/analysis/fm027_displacement_retrace_certification.py:48-53)
   48| def _same(a: float, b: float, tol: float = 1e-15) -> bool:
   49|     if _is_nan(a) and _is_nan(b):
   50|         return True
   51|     if _is_nan(a) or _is_nan(b):
   52|         return False
   53|     return abs(a - b) <= tol

### scripts.analysis.fm027_displacement_retrace_certification:build_artifact  (scripts/analysis/fm027_displacement_retrace_certification.py:419-543)
  419| def build_artifact(checkpoint: dict, battery: dict) -> dict:
  420|     return {
  421|         "_doc": "M9 / F-054-DR FM-027 displacement_retrace certification — immutable dated record.",
  422|         "schema_version": "1.0",
  423|         "generated_at": datetime.now(timezone.utc).isoformat(),
  424|         "session": "M9",
  425|         "program": "F-054-DR",
  426|         "feature": "displacement_retrace",
  427|         "formula_id": "FM-027",
  428|         "entry_status": "READY_TO_CERTIFY",
  429|         "in_canonical_vector": False,
  430|         "checkpoint_start": {
  431|             "frontier": checkpoint["counts"],
  432|             "ready": checkpoint["ready"],
  433|             "displacement_retrace": {
  434|                 "effective_state": checkpoint["displacement_retrace"]["effective_state"],
  435|                 "deps": checkpoint["displacement_retrace"]["deps"],
  436|                 "blocking_dependencies": checkpoint["displacement_retrace"][
  437|                     "blocking_dependencies"
  438|                 ],
  439|             },
  440|             "ledger_bytes": checkpoint["ledger_bytes"],
  441|             "ledger_sha256": checkpoint["ledger_sha256"],
  442|             "ledger_lines": checkpoint["ledger_lines"],
  443|         },
  444|         "intended_quantity": {
  445|             "semantic_meaning": (
  446|                 "Cross-candle retracement: how far the retest close moved back toward "
  447|                 "the displacement open, normalized by the displacement body."
  448|             ),
  449|             "formula": (
  450|                 "clip(|retest_close - disp_open| / |disp_close - disp_open|, 0.0, 1.0); "
  451|                 "disp body 0 -> 0.0"
  452|             ),
  453|             "units": "dimensionless",
  454|             "bounds": [0.0, 1.0],
  455|             "parameters": {},
  456|             "dtype": "python float (CRT cache); not in float32 38-vector",
  457|             "nan_policy": (
  458|                 "AS-WIRED: min/max clip collapses NaN intermediates to finite values "
  459|                 "(typically 0.0); oracle ≡ derived_math"
  460|             ),
  461|             "zero_body_policy": "scalar returns 0.0; engine skips cache math when body==0",
  462|             "temporal_semantics": (
  463|                 "event-gated at RETEST confirmation; cross-candle (disp fully in past); "
  464|                 "zero lookahead"
  465|             ),
  466|             "identity_alignment": "ALIGNED",
  467|         },
  468|         "dependency_contract": {
  469|             "executable_math_roles": ["retest_close", "disp_open", "disp_close"],
  470|             "dag_declared_deps": ["close", "open"],
  471|             "ontology_depends_on": ["retest_close", "disp_open", "disp_close"],
  472|             "classification": "ROLE_LABEL_GROUNDING_ALIGNED",
  473|             "match_note": (
  474|                 "Ontology role labels map onto raw open/close of displacement + retest "
  475|                 "candles. Same allowlisted abstraction as liquidity_distance / momentum_score."
  476|             ),
  477|             "hidden_deps_found": [],
  478|             "activation_only_guards": ["displacement_candle present", "atr > 0", "nonzero body"],
  479|             "dag_consumers": [],
  480|             "raw_deps_promoted": True,
  481|         },
  482|         "semantic_class": {
  483|             "math_kernel": "pure_algebraic_transform",
  484|             "publication": "event_gated_structural_state_derivative",
  485|             "not": ["rolling_windowed", "stateful_recurrence", "pipeline_series"],
  486|         },
  487|         "oracle_design": {
  488|             "algorithm": (
  489|                 "disp_move=abs(disp_close-disp_open); "
  490|                 "if disp_move<=0 return 0.0; "
  491|                 "else clip(abs(retest_close-disp_open)/disp_move, 0, 1)"
  492|             ),
  493|             "independence_statement": (
  494|                 "Oracle is pure Python arithmetic with no import of derived_math, "
  495|                 "registry, CRT engine, or feature_pipeline as the implementation path. "
  496|                 "Parity is proven against those surfaces separately."
  497|             ),
  498|         },
  499|         "implementation_surfaces": [
  500|             {
  501|                 "surface": "ontology",
  502|                 "path": "configs/formulas/market_ontology.yaml:285-300",
  503|                 "classification": "AUTHORITATIVE",
  504|             },
  505|             {
  506|                 "surface": "derived_math_scalar",
  507|                 "path": "src/features/derived_math.py:107-121",
  508|                 "classification": "AUTHORITATIVE_PRODUCTION",
  509|             },
  510|             {
  511|                 "surface": "registry",
  512|                 "path": "src/features/registry/derived_registry.py:22",
  513|                 "classification": "AUTHORITATIVE_PRODUCTION",
  514|             },
  515|             {
  516|                 "surface": "crt_emission",
  517|                 "path": "src/config_layer/crt_engine_v2.py:1468-1481",
  518|                 "classification": "AUTHORITATIVE_PRODUCTION",
  519|             },
  520|             {
  521|                 "surface": "feature_pipeline",
  522|                 "path": "NONE",
  523|                 "classification": "NOT_APPLICABLE (CRT-only; not in 38-vector)",
  524|             },
  525|         ],
  526|         "probes": battery,
  527|         "verdict": battery["overall_verdict"],
  528|         "production_behavior_changed": "NO",
  529|         "scope_boundary": (
  530|             "FM-027 only. No model retrain, no config change, no 38-dim activation, "
  531|             "no BitNet enable, no other READY feature certified."
  532|         ),
  533|         "authority": (
  534|             "research/governance only — descriptive certification record; "
  535|             "grants no runtime/production authority (§6.5)"
  536|         ),
  537|         "limitations": [
  538|             "Not in CANONICAL_FEATURES (38-dim); certification is CRT identity only.",
  539|             "Ontology lifecycle remains 'registered' (no pipeline column for parity_verified).",
  540|             "Engine ATR guard is activation-only, not a formula dependency.",
  541|             "No economic/edge claim.",
  542|         ],
  543|     }
STUBS (callees outside this flow - signature + first docstring line only)
- features.fm_resolve:resolve_fm_callable  src/features/fm_resolve.py:213  `def resolve_fm_callable(fm_id: str) -> Callable[..., float]:`  - Convenience: resolve and return only the callable.
- features.fm_resolve:bind_phase2_crt_callables  src/features/fm_resolve.py:257  `def bind_phase2_crt_callables() -> dict[str, Callable[..., float]]:`  - Resolve the Phase-2 CRT FM slice once; assert registry identity where applicable.
- features.derived_math:displacement_retrace  src/features/derived_math.py:162  `def displacement_retrace(retest_close: float, disp_open: float, disp_close: float) -> float:`  - FM-027 (F-050 remediation CH-001): CROSS-CANDLE retracement — how far the retest close moved
- features.derived_math:retest_depth  src/features/derived_math.py:56  `def retest_depth(`  - Retest depth: clip(|close - ema_fast| / (atr * close), clip_low, clip_high), 0.0 when
- config_layer.crt_engine_v2:StateMachine.__init__  src/config_layer/crt_engine_v2.py:1039  `def __init__(`
- config_layer.crt_engine_v2:StateMachine.try_expansion_to_retest  src/config_layer/crt_engine_v2.py:1715  `def try_expansion_to_retest(`  - [PATCH 5] Adaptive retest depth.
TRIVIAL (omitted, <= 4 lines): _is_nan

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], config_layer.crt_engine_v2.Candle, config_layer.crt_engine_v2.EngineState, config_layer.crt_engine_v2.Range, config_layer.crt_engine_v2.SweepEvent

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


============================== PACKET D-0092 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0092 (tier D) - root scripts.analysis.funnel_diagnosis:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> diagnose
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.funnel_diagnosis:main  (scripts/analysis/funnel_diagnosis.py:82-104)
   82| def main(argv=None) -> int:
   83|     ap = argparse.ArgumentParser(description=__doc__)
   84|     ap.add_argument("--events", required=True, type=Path,
   85|                     help="Path to <INSTRUMENT>_events.jsonl (glob ok via shell)")
   86|     ap.add_argument("--instrument", required=True)
   87|     ap.add_argument("--output", type=Path, default=None)
   88|     args = ap.parse_args(argv)
   89| 
   90|     d = diagnose(args.events)
   91|     out = args.output or (Path("results/analysis") / f"funnel_{args.instrument}.json")
   92|     out.parent.mkdir(parents=True, exist_ok=True)
   93|     out.write_text(json.dumps(d, indent=2), encoding="utf-8")
   94| 
   95|     print(f"==== CRT FUNNEL — {args.instrument} (N_trades={d['n_trades']}) ====")
   96|     for f in d["golden_path_funnel"]:
   97|         conv = f"{f['conv_from_prev_pct']:6.2f}%" if f["conv_from_prev_pct"] is not None else "   -  "
   98|         print(f"  {f['from']:>12} -> {f['to']:<12} {f['count']:>6}   conv={conv}")
   99|     b = d["binding_stage"]
  100|     if b:
  101|         print(f"  BINDING STAGE: {b['from']}->{b['to']} at {b['conv_from_prev_pct']}%")
  102|     print("  branches:", d["branch_transitions"])
  103|     print(f"OUTPUT:funnel:{out.resolve()}")
  104|     return 0

### scripts.analysis.funnel_diagnosis:diagnose  (scripts/analysis/funnel_diagnosis.py:33-79)
   33| def diagnose(events_path: Path) -> dict:
   34|     pairs = collections.Counter()
   35|     ev_types = collections.Counter()
   36|     reject_reasons = collections.Counter()
   37|     n_trades = 0
   38|     for line in events_path.open(encoding="utf-8"):
   39|         line = line.strip()
   40|         if not line:
   41|             continue
   42|         try:
   43|             e = json.loads(line)
   44|         except json.JSONDecodeError:
   45|             continue
   46|         et = e.get("event")
   47|         ev_types[et] += 1
   48|         if et == "STATE_TRANSITION":
   49|             pairs[(e.get("state_from"), e.get("state_to"))] += 1
   50|         elif et == "TRADE_OPENED":
   51|             n_trades += 1
   52|         elif et == "FILTER_REJECTED":
   53|             reject_reasons[e.get("reason", "?")] += 1
   54| 
   55|     funnel = []
   56|     prev = None
   57|     for i in range(len(CHAIN) - 1):
   58|         a, b = CHAIN[i], CHAIN[i + 1]
   59|         cnt = pairs[(a, b)]
   60|         conv = round(cnt / prev * 100, 2) if prev else None
   61|         funnel.append({"from": a, "to": b, "count": cnt, "conv_from_prev_pct": conv})
   62|         prev = cnt
   63|     # branch transitions of interest
   64|     branches = {f"{a}->{b}": c for (a, b), c in pairs.items()
   65|                 if (a, b) not in {(CHAIN[i], CHAIN[i + 1]) for i in range(len(CHAIN) - 1)}}
   66|     # binding stage = smallest conv_from_prev on the golden path
   67|     staged = [f for f in funnel if f["conv_from_prev_pct"] is not None]
   68|     binding = min(staged, key=lambda f: f["conv_from_prev_pct"]) if staged else None
   69|     return {
   70|         "schema": "funnel_diagnosis_v1",
   71|         "generated_at": datetime.now(timezone.utc).isoformat(),
   72|         "events": str(events_path),
   73|         "n_trades": n_trades,
   74|         "golden_path_funnel": funnel,
   75|         "binding_stage": binding,
   76|         "branch_transitions": dict(sorted(branches.items(), key=lambda kv: -kv[1])),
   77|         "event_type_counts": dict(ev_types.most_common()),
   78|         "filter_reject_reasons": dict(reject_reasons.most_common()),
   79|     }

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


============================== PACKET D-0093 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0093 (tier D) - root scripts.analysis.funnel_xauusd_4m:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.funnel_xauusd_4m:main  (scripts/analysis/funnel_xauusd_4m.py:16-255)
   16| def main() -> None:
   17|     events = [
   18|         json.loads(l)
   19|         for l in (RUN / "XAUUSD_events.jsonl").read_text(encoding="utf-8").splitlines()
   20|         if l.strip()
   21|     ]
   22|     tel = [
   23|         json.loads(l)
   24|         for l in (RUN / "XAUUSD_crt_telemetry.jsonl").read_text(encoding="utf-8").splitlines()
   25|         if l.strip()
   26|     ]
   27|     summary = json.loads((RUN / "XAUUSD_summary.json").read_text(encoding="utf-8"))
   28| 
   29|     kinds = Counter()
   30|     from_to = Counter()
   31|     to_c = Counter()
   32|     filter_reasons = Counter()
   33|     for e in events:
   34|         ev = e.get("event") or e.get("kind") or "UNKNOWN"
   35|         kinds[ev] += 1
   36|         if ev == "STATE_TRANSITION":
   37|             fr, to = e.get("state_from"), e.get("state_to")
   38|             from_to[f"{fr} -> {to}"] += 1
   39|             to_c[str(to)] += 1
   40|         if ev == "FILTER_REJECTED":
   41|             filter_reasons[str(e.get("reason"))] += 1
   42| 
   43|     retests = [
   44|         e
   45|         for e in events
   46|         if e.get("event") == "STATE_TRANSITION" and e.get("state_to") == "RETEST"
   47|     ]
   48|     dds = [e for e in tel if e.get("kind") == "DECISION_DISTANCE"]
   49| 
   50|     # Per-retest fate via candle_index proximity
   51|     per_retest = []
   52|     for r in retests:
   53|         idx = r.get("candle_index")
   54|         fate = []
   55|         for e in events:
   56|             ci = e.get("candle_index")
   57|             if idx is None or ci is None:
   58|                 continue
   59|             if 0 <= ci - idx <= 8:
   60|                 fate.append(
   61|                     {
   62|                         "timestamp": e.get("timestamp"),
   63|                         "event": e.get("event"),
   64|                         "state_from": e.get("state_from"),
   65|                         "state_to": e.get("state_to"),
   66|                         "reason": e.get("reason"),
   67|                         "direction": e.get("direction"),
   68|                     }
   69|                 )
   70|         per_retest.append(
   71|             {
   72|                 "retest_ts": r.get("timestamp"),
   73|                 "candle_index": idx,
   74|                 "reason": r.get("reason"),
   75|                 "nearby_events": fate,
   76|             }
   77|         )
   78| 
   79|     deaths = Counter()
   80|     entered = Counter()
   81|     lifecycle_reach = Counter()
   82|     path_patterns = Counter()
   83|     ages = []
   84|     for e in tel:
   85|         if e.get("kind") != "CANDIDATE_LIFECYCLE":
   86|             continue
   87|         deaths[str(e.get("death_reason"))] += 1
   88|         ages.append(int(e.get("age_candles") or 0))
   89|         st = list(e.get("entered_states") or [])
   90|         path_patterns[tuple(st)] += 1
   91|         for s in st:
   92|             entered[s] += 1
   93|         sset = set(st)
   94|         for s in ("SWEEP", "DISPLACEMENT", "EXPANSION", "RETEST", "EXECUTION"):
   95|             if s in sset:
   96|                 lifecycle_reach[f"saw_{s}"] += 1
   97| 
   98|     reset_attr = Counter()
   99|     for e in tel:
  100|         if e.get("kind") == "RESET_ATTRIBUTED":
  101|             reset_attr[
  102|                 str(
  103|                     e.get("reason")
  104|                     or e.get("reset_reason")
  105|                     or e.get("cause")
  106|                     or e.get("attribution")
  107|                     or e.get("death_reason")
  108|                     or "unknown"
  109|                 )
  110|             ] += 1
  111| 
  112|     stages = [
  113|         ("candles", summary.get("total_candles")),
  114|         ("RANGE -> SWEEP", from_to.get("RANGE -> SWEEP", 0)),
  115|         ("SWEEP entries (all paths)", to_c.get("SWEEP", 0)),
  116|         ("SWEEP -> DISPLACEMENT", from_to.get("SWEEP -> DISPLACEMENT", 0)),
  117|         ("SWEEP -> EXPANSION (direct)", from_to.get("SWEEP -> EXPANSION", 0)),
  118|         ("RANGE -> SHADOW_PENDING", from_to.get("RANGE -> SHADOW_PENDING", 0)),
  119|         ("SHADOW_PENDING -> SWEEP", from_to.get("SHADOW_PENDING -> SWEEP", 0)),
  120|         ("DISPLACEMENT entries", to_c.get("DISPLACEMENT", 0)),
  121|         ("DISPLACEMENT -> EXPANSION", from_to.get("DISPLACEMENT -> EXPANSION", 0)),
  122|         ("EXPANSION entries", to_c.get("EXPANSION", 0)),
  123|         ("EXPANSION -> RETEST", from_to.get("EXPANSION -> RETEST", 0)),
  124|         ("RETEST entries", to_c.get("RETEST", 0)),
  125|         (
  126|             "DECISION_DISTANCE accepted",
  127|             sum(1 for e in dds if e.get("accepted") is True),
  128|         ),
  129|         ("FILTER_REJECTED (session)", sum(filter_reasons.values())),
  130|         ("RETEST -> EXECUTION", from_to.get("RETEST -> EXECUTION", 0)),
  131|         ("TRADE_OPENED", kinds.get("TRADE_OPENED", 0)),
  132|         ("TRADE_STOPPED", kinds.get("TRADE_STOPPED", 0)),
  133|     ]
  134| 
  135|     # Conversion ratios relative to previous major stage
  136|     def ratio(a, b):
  137|         if not b:
  138|             return None
  139|         return round(a / b, 4)
  140| 
  141|     conv = {
  142|         "sweep_per_candle": ratio(from_to.get("RANGE -> SWEEP", 0), summary.get("total_candles") or 0),
  143|         "displacement_per_sweep_entry": ratio(
  144|             from_to.get("SWEEP -> DISPLACEMENT", 0), to_c.get("SWEEP", 0)
  145|         ),
  146|         "expansion_per_displacement": ratio(
  147|             from_to.get("DISPLACEMENT -> EXPANSION", 0)
  148|             + from_to.get("SWEEP -> EXPANSION", 0),
  149|             to_c.get("DISPLACEMENT", 0) + from_to.get("SWEEP -> EXPANSION", 0) or 1,
  150|         ),
  151|         "retest_per_expansion": ratio(
  152|             from_to.get("EXPANSION -> RETEST", 0), to_c.get("EXPANSION", 0)
  153|         ),
  154|         "execution_per_retest": ratio(
  155|             from_to.get("RETEST -> EXECUTION", 0), to_c.get("RETEST", 0)
  156|         ),
  157|         "trade_per_retest": ratio(kinds.get("TRADE_OPENED", 0), to_c.get("RETEST", 0)),
  158|         "filter_reject_per_retest": ratio(
  159|             sum(filter_reasons.values()), to_c.get("RETEST", 0)
  160|         ),
  161|     }
  162| 
  163|     report = {
  164|         "scope": "READ_ONLY funnel; no behavioral changes",
  165|         "window": {
  166|             "csv": "data/XAUUSD_W2026-01-21-to-2026-05-21.csv",
  167|             "months_trailing": 4,
  168|             "rows": 7804,
  169|             "first_ts": "2026-01-21 23:45:00",
  170|             "last_ts": "2026-05-21 23:45:00",
  171|             "run_dir": str(RUN).replace("\\", "/"),
  172|             "gate": "BACKTEST_ENGINE_GATE=0",
  173|             "config": "v2_multi_2026_04",
  174|         },
  175|         "summary_snapshot": {
  176|             "total_candles": summary.get("total_candles"),
  177|             "total_setups": summary.get("total_setups"),
  178|             "approved_trades": summary.get("approved_trades"),
  179|             "win_rate": summary.get("win_rate"),
  180|             "avg_rr_net": summary.get("avg_rr_net"),
  181|             "total_pnl_rr_net": summary.get("total_pnl_rr_net"),
  182|             "state_distribution": summary.get("state_distribution"),
  183|             "gap_resets": summary.get("gap_resets"),
  184|         },
  185|         "event_kinds": dict(kinds),
  186|         "state_transitions": dict(from_to.most_common()),
  187|         "to_state_entries": dict(to_c.most_common()),
  188|         "stages": [{"stage": s, "count": n} for s, n in stages],
  189|         "conversion_ratios": conv,
  190|         "filter_reject_reasons": dict(filter_reasons),
  191|         "decision_distance": dds,
  192|         "per_retest_fate": per_retest,
  193|         "candidate_lifecycle": {
  194|             "n": sum(1 for e in tel if e.get("kind") == "CANDIDATE_LIFECYCLE"),
  195|             "death_reasons": dict(deaths.most_common()),
  196|             "entered_states": dict(entered),
  197|             "lifecycle_reach": dict(lifecycle_reach),
  198|             "path_patterns_top": [
  199|                 {"states": list(k), "count": v} for k, v in path_patterns.most_common(12)
  200|             ],
  201|             "age_candles_max": max(ages) if ages else None,
  202|             "age_candles_median": sorted(ages)[len(ages) // 2] if ages else None,
  203|         },
  204|         "reset_attributed_top": dict(reset_attr.most_common(15)),
  205|         "bottleneck_read": (
  206|             "Primary choke is EXPANSION->RETEST (13 expansions, 3 retests) and then "
  207|             "session filter (2/3 retests FILTER_REJECTED off_session). Only 1/3 retests "
  208|             "reaches EXECUTION/TRADE. Upstream: SWEEP is abundant; DISPLACEMENT is rare "
  209|             "relative to SWEEP (~9%). Scorer is NOT the killer on this window: all 3 "
  210|             "DECISION_DISTANCE rows are APPROVED."
  211|         ),
  212|     }
  213| 
  214|     OUT.parent.mkdir(parents=True, exist_ok=True)
  215|     OUT.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
  216| 
  217|     # Human print
  218|     print("=== 4-MONTH XAUUSD FUNNEL (gate OFF, read-only) ===")
  219|     print(f"run: {RUN}")
  220|     print(f"candles={summary.get('total_candles')} trades={summary.get('approved_trades')}")
  221|     print()
  222|     print(f"{'Stage':<40} {'Count':>8}")
  223|     print("-" * 50)
  224|     for s, n in stages:
  225|         print(f"{s:<40} {n:>8}")
  226|     print()
  227|     print("Filter reasons:", dict(filter_reasons))
  228|     print("Conversion:", json.dumps(conv, indent=2))
  229|     print()
  230|     print("Per-retest fate:")
  231|     for pr in per_retest:
  232|         print(f"  RETEST {pr['retest_ts']} idx={pr['candle_index']}")
  233|         for ev in pr["nearby_events"]:
  234|             if ev["event"] == "STATE_TRANSITION":
  235|                 print(
  236|                     f"    {ev['timestamp']} {ev['state_from']}->{ev['state_to']} "
  237|                     f"{(ev.get('reason') or '')[:50]}"
  238|                 )
  239|             else:
  240|                 print(
  241|                     f"    {ev['timestamp']} {ev['event']} "
  242|                     f"{ev.get('reason') or ev.get('direction') or ''}"
  243|                 )
  244|     print()
  245|     print("DECISION_DISTANCE:")
  246|     for e in dds:
  247|         print(
  248|             f"  cand={e.get('candidate_id')} score={e.get('score_actual'):.4f} "
  249|             f"thr={e.get('score_threshold')} accepted={e.get('accepted')} "
  250|             f"{e.get('rejection_reason')}"
  251|         )
  252|     print()
  253|     print("Lifecycle deaths top:", deaths.most_common(8))
  254|     print("BOTTLENECK:", report["bottleneck_read"])
  255|     print("Wrote", OUT)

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


============================== PACKET D-0095 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0095 (tier D) - root scripts.analysis.gate_contribution_audit:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_transitions -> norm_ts -> load_opps -> load_exec_trades -> pf_wr -> write_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gate_contribution_audit:main  (scripts/analysis/gate_contribution_audit.py:106-144)
  106| def main():
  107|     by_stage, reasons, n_trans = load_transitions()
  108|     opps = load_opps()
  109|     exec_rr, exec_path = load_exec_trades()
  110|     print(f"[load] transitions={n_trans:,}  opps_candles={len(opps):,}  exec_trades={len(exec_rr)}")
  111| 
  112|     table = []
  113|     prev = None
  114|     for st in STAGES:
  115|         cand_ts = by_stage[st]
  116|         cnt = len(cand_ts)
  117|         conv = (cnt/prev*100.0) if prev else 100.0
  118|         if st == "EXECUTION":
  119|             vals = exec_rr                                  # REAL trades
  120|             joined, cov = vals, 1.0
  121|             src = "real executed trades"
  122|         else:
  123|             joined = [opps[t] for t in cand_ts if t in opps]
  124|             cov = (len(joined)/cnt) if cnt else 0.0
  125|             src = "counterfactual (opportunities join)"
  126|         mean_rr, pf, wr = pf_wr(joined)
  127|         table.append(dict(stage=st, count=cnt, conv_pct=round(conv, 1), n_outcome=len(joined),
  128|                           join_coverage=round(cov, 3), mean_rr=round(mean_rr, 4), pf=round(pf, 3),
  129|                           wr=round(wr, 4), source=src,
  130|                           top_reasons=sorted(reasons[st].items(), key=lambda kv: -kv[1])[:3]))
  131|         prev = cnt
  132| 
  133|     # edge deltas between consecutive stages (does the gate ADD expectancy?)
  134|     for i in range(1, len(table)):
  135|         table[i]["delta_mean_rr"] = round(table[i]["mean_rr"] - table[i-1]["mean_rr"], 4)
  136|     table[0]["delta_mean_rr"] = None
  137| 
  138|     meta = dict(generated=datetime.now(timezone.utc).isoformat(), instrument="BNBUSDT", config="v4_multi_2026_06",
  139|                 transitions=n_trans, opps_candles=len(opps), exec_trades=len(exec_rr),
  140|                 exec_csv=str(Path(exec_path).relative_to(ROOT)) if exec_rr else None)
  141|     OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  142|     json.dump(dict(meta=meta, funnel=table), open(OUT_JSON, "w", encoding="utf-8"), indent=2)
  143|     write_md(meta, table)
  144|     print(f"[write] {OUT_MD.relative_to(ROOT)}")

### scripts.analysis.gate_contribution_audit:load_transitions  (scripts/analysis/gate_contribution_audit.py:44-65)
   44| def load_transitions():
   45|     """Return dict state_to -> list[candle_ts] and reason samples per stage."""
   46|     by_stage = {s: [] for s in STAGES}
   47|     reasons = {s: {} for s in STAGES}
   48|     n = 0
   49|     for line in open(TRANS, encoding="utf-8"):
   50|         line = line.strip()
   51|         if not line:
   52|             continue
   53|         try:
   54|             d = json.loads(line)
   55|         except json.JSONDecodeError:
   56|             continue
   57|         p = d.get("payload") or {}
   58|         st = p.get("state_to")
   59|         if st not in by_stage:
   60|             continue
   61|         n += 1
   62|         by_stage[st].append(norm_ts(p.get("timestamp", "")))
   63|         rk = (p.get("reason") or "").split("|")[0].split("@")[0].strip()[:40]
   64|         reasons[st][rk] = reasons[st].get(rk, 0) + 1
   65|     return by_stage, reasons, n

### scripts.analysis.gate_contribution_audit:load_opps  (scripts/analysis/gate_contribution_audit.py:68-88)
   68| def load_opps():
   69|     m = {}
   70|     for line in open(OPPS, encoding="utf-8"):
   71|         line = line.strip()
   72|         if not line:
   73|             continue
   74|         try:
   75|             d = json.loads(line)
   76|         except json.JSONDecodeError:
   77|             continue
   78|         if "rr_achieved" not in d:
   79|             continue
   80|         ts = norm_ts(d.get("timestamp", ""))
   81|         if not ts:
   82|             continue
   83|         try:
   84|             rr = float(d["rr_achieved"])
   85|         except (TypeError, ValueError):
   86|             continue
   87|         m.setdefault(ts, []).append(rr)         # may have long+short per candle
   88|     return {ts: sum(v)/len(v) for ts, v in m.items()}     # mean across directions

### scripts.analysis.gate_contribution_audit:load_exec_trades  (scripts/analysis/gate_contribution_audit.py:91-103)
   91| def load_exec_trades():
   92|     cands = sorted(glob.glob(str(ROOT/"results"/"**"/"BNBUSDT_trades.csv"), recursive=True),
   93|                    key=os.path.getmtime, reverse=True)
   94|     if not cands:
   95|         return []
   96|     rows = list(csv.DictReader(open(cands[0], encoding="utf-8")))
   97|     out = []
   98|     for r in rows:
   99|         try:
  100|             out.append(float(r.get("pnl_rr_net") or "nan"))
  101|         except ValueError:
  102|             pass
  103|     return [v for v in out if v == v], cands[0]

### scripts.analysis.gate_contribution_audit:pf_wr  (scripts/analysis/gate_contribution_audit.py:33-41)
   33| def pf_wr(vals):
   34|     if not vals:
   35|         return 0.0, 0.0, 0.0
   36|     import statistics
   37|     wins = sum(v for v in vals if v > 0)
   38|     losses = -sum(v for v in vals if v < 0)
   39|     pf = (wins/losses) if losses > 0 else (float("inf") if wins > 0 else 0.0)
   40|     wr = sum(1 for v in vals if v > 0)/len(vals)
   41|     return float(statistics.mean(vals)), (pf if pf != float("inf") else 99.0), wr

### scripts.analysis.gate_contribution_audit:write_md  (scripts/analysis/gate_contribution_audit.py:147-205)
  147| def write_md(meta, table):
  148|     # find the gate with the biggest positive expectancy jump
  149|     jumps = [(t["stage"], t.get("delta_mean_rr")) for t in table if t.get("delta_mean_rr") is not None]
  150|     creator = max(jumps, key=lambda x: (x[1] if x[1] is not None else -9)) if jumps else (None, None)
  151|     destroyer = min(jumps, key=lambda x: (x[1] if x[1] is not None else 9)) if jumps else (None, None)
  152|     L = ["# Gate Contribution Audit — BNBUSDT (Study 2)\n",
  153|          f"> Point-in-time, {meta['generated']}. PURE MEASUREMENT — no production change. Instrument BNBUSDT on "
  154|          f"`{meta['config']}` (the promoted config). Funnel from `logs/crt_transitions.jsonl` "
  155|          f"({meta['transitions']:,} transitions); per-stage counterfactual expectancy joined from BNBUSDT "
  156|          f"`opportunities.jsonl` ({meta['opps_candles']:,} candles); EXECUTION = real executed trades "
  157|          f"({meta['exec_trades']}, `{meta['exec_csv']}`).\n",
  158|          "## Funnel — count, conversion, and expectancy after each gate\n",
  159|          "| Stage | Count | Conv% (from prev) | mean rr | PF | WR | Δ mean-rr (gate adds?) | outcome-N (join cov) | source |",
  160|          "|---|---|---|---|---|---|---|---|---|"]
  161|     for t in table:
  162|         d = t.get("delta_mean_rr")
  163|         ds = "—" if d is None else f"{d:+.3f}"
  164|         L.append(f"| **{t['stage']}** | {t['count']:,} | {t['conv_pct']:.1f}% | {t['mean_rr']:+.3f} | {t['pf']:.2f} | "
  165|                  f"{t['wr']:.1%} | {ds} | {t['n_outcome']:,} ({t['join_coverage']:.0%}) | {t['source']} |")
  166|     pre_exec = [t["mean_rr"] for t in table if t["stage"] != "EXECUTION"]
  167|     exec_rr = next(t["mean_rr"] for t in table if t["stage"] == "EXECUTION")
  168|     L += ["\n## Headline — the edge is the FINAL gate, not the pattern funnel\n",
  169|           f"- **Every pre-execution stage leaves candidate expectancy at ~0 / negative** "
  170|           f"(SWEEP→RETEST mean rr ∈ [{min(pre_exec):+.3f}, {max(pre_exec):+.3f}]R). The geometric funnel "
  171|           f"(sweep→displacement→expansion→retest) cuts COUNT 186k→4k but **does not concentrate winners** — "
  172|           f"candidate quality stays flat-to-negative through RETEST.",
  173|           f"- **The entire selection edge appears at RETEST→EXECUTION:** {table[-2]['mean_rr']:+.3f}R → "
  174|           f"**{exec_rr:+.3f}R** (PF {table[-2]['pf']:.2f}→{table[-1]['pf']:.2f}, WR {table[-2]['wr']:.0%}→"
  175|           f"{table[-1]['wr']:.0%}). That gate = **session filter + score threshold + execution-planner SL/TP**.",
  176|           "- **Combined with Study 1** (features ≈ chance, AUC 0.515; accepted-trade AUC only 0.60): the edge is "
  177|           "**neither in the features NOR in the pattern geometry** — it is in the **execution-selection process**. "
  178|           "This is why the session-policy change (part of that final gate) moved BNB +4.91%→+20.59%, and it says "
  179|           "the highest-leverage work is the EXECUTION gate (session/score/SL-TP selectivity), not new features, "
  180|           "clusters, Probability Surface, ReplayMemory, or TradeNet.\n",
  181|           "## Verdict — per-gate\n",
  182|           f"- **Edge-CREATING gate (largest +Δ expectancy):** **{creator[0]}** "
  183|           f"({'+%.3fR' % creator[1] if creator[1] is not None else 'n/a'}) — dominates everything.",
  184|           f"- **Mildly edge-positive pre-execution gate:** DISPLACEMENT (+0.048R, PF 0.83→1.15) — the only pattern "
  185|           f"stage that nudges candidate quality up.",
  186|           f"- **Dead-weight / mildly edge-negative:** EXPANSION ({table[2]['mean_rr']-table[1]['mean_rr']:+.3f}R) and "
  187|           f"RETEST ({table[3]['mean_rr']-table[2]['mean_rr']:+.3f}R) — they shrink count without improving (slightly "
  188|           f"worsening) per-candidate expectancy.\n",
  189|           "## Critical caveat (do not over-read the final jump)\n",
  190|           "- The +0.58R EXECUTION jump **conflates two things that this method cannot separate**: (a) *which* retest "
  191|           "candles are selected (session + score), and (b) the execution-planner's **structure-based SL/TP** (vs the "
  192|           "counterfactual's vanilla fixed SL/TP). Both are part of the *execution process* (not features/geometry), so "
  193|           "the headline holds — but to split selection-vs-SL/TP would need a counterfactual that replays the execution "
  194|           "planner's SL/TP on the rejected retest candidates. **Recommended next experiment.**",
  195|           "- The geometric stages are not 'useless' — they reduce 186k→4k so the final gate is tractable; they just "
  196|           "don't *create expectancy*.\n",
  197|           "## Caveats\n",
  198|           "- Counterfactual stages use the scanner's **vanilla SL/TP** outcome at the stage-entry candle — it measures "
  199|           "*candidate-population quality* at each stage, not exact realized PnL. EXECUTION uses real trades.",
  200|           "- A candle's outcome is the mean over its long/short opportunity records (direction is not always carried on "
  201|           "the transition). Join coverage <100% means some stage-entry candles had no opportunity record (different "
  202|           "scan window) — see the coverage column; regenerate opportunities on the same CSV to raise it.",
  203|           "- One BNBUSDT run on v4; counts/period specific to `data/BNBUSDT_M15.csv`."]
  204|     OUT_MD.parent.mkdir(parents=True, exist_ok=True)
  205|     OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
TRIVIAL (omitted, <= 4 lines): norm_ts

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


============================== PACKET D-0099 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0099 (tier D) - root scripts.analysis.gen_bridge_layer:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> read_schema -> read_ontology -> _load_yaml -> read_states -> read_crt_identity -> read_resolver_states -> git_facts
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_bridge_layer:main  (scripts/analysis/gen_bridge_layer.py:1440-1492)
 1440| def main(argv: list | None = None) -> int:
 1441|     ap = argparse.ArgumentParser(description="Generate the Bridge Layer specification.")
 1442|     ap.add_argument("--check", action="store_true",
 1443|                     help="validate only; write nothing (exit 1 on any problem)")
 1444|     ap.add_argument("--no-measure", action="store_true",
 1445|                     help="skip the FeaturePipeline dtype measurement (faster)")
 1446|     args = ap.parse_args(argv)
 1447| 
 1448|     schema = read_schema()
 1449|     ont = read_ontology()
 1450|     states = read_states()
 1451|     crt = read_crt_identity()
 1452|     resolver_states = read_resolver_states()
 1453|     git = git_facts()
 1454| 
 1455|     problems = validate(schema, ont, CONCEPTS, resolver_states)
 1456|     if problems:
 1457|         print("BRIDGE LAYER VALIDATION FAILED — nothing written:", file=sys.stderr)
 1458|         for p in problems:
 1459|             print(f"  - {p}", file=sys.stderr)
 1460|         return 1
 1461| 
 1462|     cov = coverage_report(schema)
 1463|     dt = {} if args.no_measure else measure_dtypes()
 1464| 
 1465|     print(f"bridge layer: {len(CONCEPTS)} concepts, {schema['dim']} canonical features, "
 1466|           f"{len(crt['states'])} CRT states, {len(crt['constructors'])} constructors")
 1467|     print(f"  coverage: {cov['named_count']}/{cov['canonical_total']} features named by a concept")
 1468|     print(f"  dtypes: {dt.get('source') or dt.get('error') or 'not measured'}")
 1469|     print(f"  commit: {git['commit'][:12]} on {git['branch']}")
 1470| 
 1471|     if args.check:
 1472|         print("validation OK (--check: no files written)")
 1473|         return 0
 1474| 
 1475|     OUT.mkdir(parents=True, exist_ok=True)
 1476|     written = []
 1477|     artifacts = {
 1478|         "README.md": render_readme(schema, crt, states, cov, git, dt),
 1479|         "CANONICAL_FEATURES.html": render_html(schema, ont, dt),
 1480|         "concepts.yaml": render_concepts_yaml(schema, cov, git),
 1481|         "feature_schema.bridge.md": render_feature_schema_bridge(schema, ont, cov),
 1482|         "state_ontology.md": render_state_ontology(states),
 1483|         "crt_engine_v2_concept_map.md": render_crt_concept_map(crt, resolver_states),
 1484|         "crt_state_resolver_bridge.md": render_resolver_bridge(crt, resolver_states),
 1485|     }
 1486|     for name, body in artifacts.items():
 1487|         (OUT / name).write_text(body, encoding="utf-8")
 1488|         written.append((name, len(body)))
 1489| 
 1490|     for name, n in written:
 1491|         print(f"  wrote bridge_layer/{name} ({n} bytes)")
 1492|     return 0

### scripts.analysis.gen_bridge_layer:read_schema  (scripts/analysis/gen_bridge_layer.py:66-79)
   66| def read_schema() -> dict:
   67|     """Live feature schema facts — the Measurement Ontology anchor."""
   68|     from features.feature_schema import (
   69|         CANONICAL_FEATURES, CANONICAL_FEATURE_DIM, _FM_ID_TO_NAME,
   70|         SCHEMA_HASH, FEATURE_ORDER_HASH,
   71|     )
   72|     return {
   73|         "dim": int(CANONICAL_FEATURE_DIM),
   74|         "features": list(CANONICAL_FEATURES),
   75|         "fm_to_name": dict(_FM_ID_TO_NAME),
   76|         "name_to_fm": {v: k for k, v in _FM_ID_TO_NAME.items()},
   77|         "schema_hash": SCHEMA_HASH,
   78|         "order_hash": FEATURE_ORDER_HASH,
   79|     }

### scripts.analysis.gen_bridge_layer:read_ontology  (scripts/analysis/gen_bridge_layer.py:81-107)
   81| def read_ontology() -> dict:
   82|     """Per-feature ontology metadata: section, id, category, impl, states."""
   83|     from features.registry import _ITERATED_SECTIONS
   84|     doc = _load_yaml(REPO_ROOT / "configs" / "formulas" / "market_ontology.yaml")
   85|     rows: dict = {}
   86|     for section in _ITERATED_SECTIONS:
   87|         for name, spec in (doc.get(section) or {}).items():
   88|             if not isinstance(spec, dict):
   89|                 continue
   90|             lin = spec.get("lineage") or {}
   91|             vi = lin.get("vector_index")
   92|             tax = spec.get("taxonomy") or {}
   93|             impl = spec.get("impl")
   94|             if isinstance(impl, dict):
   95|                 impl = impl.get("callable") or json.dumps(impl)
   96|             rows[name] = {
   97|                 "section": section,
   98|                 "fm_id": spec.get("id"),
   99|                 "category": tax.get("category"),
  100|                 "knowledge_class": tax.get("knowledge_class"),
  101|                 "impl": impl or spec.get("produced_by"),
  102|                 "lifecycle": spec.get("lifecycle"),
  103|                 "vector_index": vi if isinstance(vi, int) else None,
  104|                 "has_states": bool(spec.get("states")),
  105|                 "is_vector_bound": isinstance(vi, int),
  106|             }
  107|     return {"iterated_sections": list(_ITERATED_SECTIONS), "entries": rows}

### scripts.analysis.gen_bridge_layer:read_states  (scripts/analysis/gen_bridge_layer.py:110-128)
  110| def read_states() -> dict:
  111|     """State Ontology: vector-bound + non-vector stateful identities."""
  112|     from features.feature_states import FeatureStateEncoder
  113|     enc = FeatureStateEncoder()
  114|     specs = {}
  115|     for name in enc.stateful_features:
  116|         sf = enc.spec(name)
  117|         specs[name] = {
  118|             "fm_id": sf.fm_id,
  119|             "vector_index": sf.vector_index,
  120|             "category": sf.category,
  121|             "state_map": {str(k): v for k, v in sf.value_to_state.items()},
  122|         }
  123|     return {
  124|         "vector_bound": list(enc.vector_bound_features),
  125|         "all_stateful": list(enc.stateful_features),
  126|         "continuous": list(enc.continuous_features),
  127|         "specs": specs,
  128|     }

### scripts.analysis.gen_bridge_layer:read_crt_identity  (scripts/analysis/gen_bridge_layer.py:130-186)
  130| def read_crt_identity() -> dict:
  131|     """Decision Ontology: CRT state identities + constructor capabilities."""
  132|     doc = _load_yaml(REPO_ROOT / "configs" / "formulas" / "crt_state_identity.yaml")
  133|     ident = doc["identity"]
  134|     states = {}
  135|     for name, spec in (ident.get("states") or {}).items():
  136|         states[name] = {
  137|             "id": spec.get("id"),
  138|             "subgraph": spec.get("subgraph"),
  139|             "occupancy_class": spec.get("occupancy_class"),
  140|             "timeframe_role": spec.get("timeframe_role"),
  141|             "is_ground": spec.get("is_ground"),
  142|             "requires_memory": spec.get("requires_memory"),
  143|             "can_emit_bias": spec.get("can_emit_bias"),
  144|             "can_emit_signal": spec.get("can_emit_signal"),
  145|             "knowledge_status": spec.get("knowledge_status"),
  146|             "lifecycle": spec.get("lifecycle"),
  147|             "description": (spec.get("description") or "").strip(),
  148|             "notes": (spec.get("notes") or "").strip(),
  149|         }
  150|     constructors = {}
  151|     for cname, cspec in (ident.get("constructors") or {}).items():
  152|         caps = cspec.get("capabilities") or {}
  153|         gaps = []
  154|         for g in (caps.get("blocking_gaps") or []):
  155|             if isinstance(g, dict):
  156|                 gaps.append({"id": g.get("id"), "capability": g.get("capability"),
  157|                              "summary": g.get("summary")})
  158|             else:
  159|                 gaps.append({"id": None, "capability": None, "summary": str(g)})
  160|         constructors[cname] = {
  161|             "description": (cspec.get("description") or "").strip(),
  162|             "capabilities": {
  163|                 "runtime_eligible": caps.get("runtime_eligible"),
  164|                 "reaches_signal_state": caps.get("reaches_signal_state"),
  165|                 "produces_trade_geometry": caps.get("produces_trade_geometry"),
  166|                 "produces_occupancy": caps.get("produces_occupancy"),
  167|                 "produces_memory": caps.get("produces_memory"),
  168|                 "covers_states": list(caps.get("covers_states") or []),
  169|                 "blocking_gaps": gaps,
  170|             },
  171|             "state_status": {k: {"reachable": v.get("reachable"),
  172|                                  "defined": v.get("defined"),
  173|                                  "unreachable_reason": v.get("unreachable_reason"),
  174|                                  "construction_diverges_from_engine":
  175|                                      v.get("construction_diverges_from_engine")}
  176|                              for k, v in (cspec.get("states") or {}).items()},
  177|         }
  178|     return {
  179|         "schema": ident.get("schema"),
  180|         "version": ident.get("version"),
  181|         "state_list": ident.get("state_list"),
  182|         "parent_states": ident.get("parent_timeframe_states"),
  183|         "valid_transitions": ident.get("valid_transitions"),
  184|         "states": states,
  185|         "constructors": constructors,
  186|     }

### scripts.analysis.gen_bridge_layer:git_facts  (scripts/analysis/gen_bridge_layer.py:195-203)
  195| def git_facts() -> dict:
  196|     def _run(args):
  197|         try:
  198|             return subprocess.run(args, cwd=REPO_ROOT, capture_output=True, text=True,
  199|                                   timeout=20).stdout.strip()
  200|         except Exception:
  201|             return ""
  202|     return {"commit": _run(["git", "rev-parse", "HEAD"]) or "UNKNOWN",
  203|             "branch": _run(["git", "rev-parse", "--abbrev-ref", "HEAD"]) or "UNKNOWN"}
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.gen_bridge_layer:validate  scripts/analysis/gen_bridge_layer.py:702  `def validate(schema: dict, ont: dict, concepts: list, resolver_states: list) -> list:`  - Return a list of problem strings. Empty list == bridge is internally consistent.
- scripts.analysis.gen_bridge_layer:coverage_report  scripts/analysis/gen_bridge_layer.py:777  `def coverage_report(schema: dict) -> dict:`  - Which canonical features the bridge names, and which it does not.
- scripts.analysis.gen_bridge_layer:measure_dtypes  scripts/analysis/gen_bridge_layer.py:795  `def measure_dtypes() -> dict:`  - Measure the REAL dtypes by running FeaturePipeline.run() on a data slice.
- scripts.analysis.gen_bridge_layer:render_readme  scripts/analysis/gen_bridge_layer.py:1322  `def render_readme(schema: dict, crt: dict, states: dict, cov: dict, git: dict, dt: dict) -> str:`  - The bridge's index + provenance + validation contract.
- scripts.analysis.gen_bridge_layer:render_html  scripts/analysis/gen_bridge_layer.py:826  `def render_html(schema: dict, ont: dict, dt: dict) -> str:`
- scripts.analysis.gen_bridge_layer:render_concepts_yaml  scripts/analysis/gen_bridge_layer.py:928  `def render_concepts_yaml(schema: dict, cov: dict, git: dict) -> str:`  - Machine-readable concept records — the bridge's primary artifact.
- scripts.analysis.gen_bridge_layer:render_feature_schema_bridge  scripts/analysis/gen_bridge_layer.py:964  `def render_feature_schema_bridge(schema: dict, ont: dict, cov: dict) -> str:`  - FM-ID <-> concept <-> vector index <-> authority mapping.
- scripts.analysis.gen_bridge_layer:render_state_ontology  scripts/analysis/gen_bridge_layer.py:1041  `def render_state_ontology(states: dict) -> str:`  - Layer 2: feature value -> declared semantic state.
- scripts.analysis.gen_bridge_layer:render_crt_concept_map  scripts/analysis/gen_bridge_layer.py:1111  `def render_crt_concept_map(crt: dict, resolver_states: list) -> str:`  - Decision ontology: which CRT state a concept resolves to, and by which traversal.
- scripts.analysis.gen_bridge_layer:render_resolver_bridge  scripts/analysis/gen_bridge_layer.py:1210  `def render_resolver_bridge(crt: dict, resolver_states: list) -> str:`  - Constructor matrix: which states each constructor can actually reach, and why not.
- features.feature_states:FeatureStateEncoder.__init__  src/features/feature_states.py:68  `def __init__(self, ontology: dict | None = None):`
TRIVIAL (omitted, <= 4 lines): _load_yaml, read_resolver_states

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.spec[3], _run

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


============================== PACKET D-0100 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0100 (tier D) - root scripts.analysis.gen_citation_map:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _render -> _collect
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_citation_map:main  (scripts/analysis/gen_citation_map.py:90-100)
   90| def main() -> None:
   91|     ap = argparse.ArgumentParser(description=__doc__)
   92|     ap.add_argument("--check", action="store_true", help="print to stdout, write nothing")
   93|     args = ap.parse_args()
   94| 
   95|     content = _render(_collect())
   96|     if args.check:
   97|         print(content)
   98|         return
   99|     _OUT.write_text(content, encoding="utf-8")
  100|     print(f"wrote {_OUT.relative_to(_REPO_ROOT).as_posix()}")

### scripts.analysis.gen_citation_map:_render  (scripts/analysis/gen_citation_map.py:59-87)
   59| def _render(by_symbol: dict[str, set[tuple[str, str, int]]]) -> str:
   60|     out: list[str] = []
   61|     out.append("# citation-map.generated.md")
   62|     out.append("")
   63|     out.append("> **GENERATED — do not edit by hand.** Regenerate with "
   64|                "`python scripts/analysis/gen_citation_map.py`.")
   65|     out.append(">")
   66|     out.append("> Reverse map for the CLAUDE.md §6.3 Citation Sync Mandate: each code **symbol** "
   67|                "below lists the docs that cite it via `path:line · Symbol`. When you move or rename "
   68|                "a symbol, update every doc listed for it in the same turn. Forward check: "
   69|                "`tests/test_doc_citations.py`.")
   70|     out.append("")
   71|     if not by_symbol:
   72|         out.append("_No dual-form `path:line · Symbol` citations found in the mapped docs yet._")
   73|         out.append("")
   74|         return "\n".join(out)
   75| 
   76|     out.append(f"**{len(by_symbol)} symbols cited** across the mapped docs "
   77|                "(CLAUDE.md, current-findings.md, docs/architecture/*, docs/reference/*, docs/topics/*).")
   78|     out.append("")
   79|     out.append("| Symbol | Path | Cited by (doc:line) |")
   80|     out.append("| --- | --- | --- |")
   81|     for symbol in sorted(by_symbol):
   82|         rows = sorted(by_symbol[symbol])
   83|         paths = sorted({p for p, _, _ in rows})
   84|         cites = ", ".join(f"`{d}` (code :{ln})" for _, d, ln in rows)
   85|         out.append(f"| `{symbol}` | {' / '.join(f'`{p}`' for p in paths)} | {cites} |")
   86|     out.append("")
   87|     return "\n".join(out)

### scripts.analysis.gen_citation_map:_collect  (scripts/analysis/gen_citation_map.py:45-56)
   45| def _collect() -> dict[str, set[tuple[str, str, int]]]:
   46|     """symbol -> {(path, citing_doc_rel, code_line)}."""
   47|     by_symbol: dict[str, set[tuple[str, str, int]]] = {}
   48|     for doc in _MAPPED_DOCS:
   49|         if not doc.exists():
   50|             continue
   51|         doc_rel = doc.relative_to(_REPO_ROOT).as_posix()
   52|         for text in doc.read_text(encoding="utf-8").splitlines():
   53|             for m in _CITATION_RE.finditer(text):
   54|                 path_str, line, symbol = m.group(1), int(m.group(2)), m.group(3)
   55|                 by_symbol.setdefault(symbol, set()).add((path_str, doc_rel, line))
   56|     return by_symbol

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


============================== PACKET D-0107 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0107 (tier D) - root scripts.analysis.generate_script_matrix:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_records -> render_matrix
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.generate_script_matrix:main  (scripts/analysis/generate_script_matrix.py:85-100)
   85| def main(argv: list[str] | None = None) -> int:
   86|     ap = argparse.ArgumentParser(description="Generate script-matrix.md from SITS registry")
   87|     ap.add_argument("--out", default=str(DEFAULT_OUT))
   88|     args = ap.parse_args(argv)
   89| 
   90|     records = _load_records()
   91|     # Validate when non-empty so broken stubs fail generation early
   92|     for rec in records:
   93|         ScriptRegistry.validate_record(rec)
   94| 
   95|     text = render_matrix(records)
   96|     out = Path(args.out)
   97|     out.parent.mkdir(parents=True, exist_ok=True)
   98|     out.write_text(text, encoding="utf-8")
   99|     print(f"Wrote {len(records)} rows -> {out}")
  100|     return 0

### scripts.analysis.generate_script_matrix:_load_records  (scripts/analysis/generate_script_matrix.py:29-34)
   29| def _load_records() -> list[dict]:
   30|     if DEFAULT_DATA.exists() and DEFAULT_DATA.stat().st_size > 0:
   31|         return read_jsonl(DEFAULT_DATA)
   32|     if DEFAULT_STUBS.exists():
   33|         return read_jsonl(DEFAULT_STUBS)
   34|     return []

### scripts.analysis.generate_script_matrix:render_matrix  (scripts/analysis/generate_script_matrix.py:37-82)
   37| def render_matrix(records: list[dict]) -> str:
   38|     ordered = sorted(records, key=lambda r: r.get("id", ""))
   39|     lines: list[str] = [
   40|         "# Script Matrix (Generated — SITS)",
   41|         "",
   42|         "Generated from the Script Registry (stubs + overlays).",
   43|         "",
   44|         "Regenerate:",
   45|         "",
   46|         "```text",
   47|         "python scripts/governance/seed_script_registry.py",
   48|         "python scripts/analysis/generate_script_matrix.py",
   49|         "```",
   50|         "",
   51|         "Authority: **inventory only** (no promote power). Thin-wrapper purity is **not**",
   52|         "CI-enforced in v1 — rows track `logic_in_script` / `implementation_status` only.",
   53|         "",
   54|         f"**Records:** {len(ordered)}",
   55|         "",
   56|         "| ID | Category | Lifecycle | Impl status | Path | Purpose |",
   57|         "|---|---|---|---|---|---|",
   58|     ]
   59|     for r in ordered:
   60|         purpose = (r.get("purpose") or "").replace("|", "\\|")
   61|         if len(purpose) > 80:
   62|             purpose = purpose[:77] + "..."
   63|         path = (r.get("path") or "").replace("|", "\\|")
   64|         lines.append(
   65|             f"| `{r.get('id', '')}` | {r.get('category', '')} | {r.get('lifecycle', '')} | "
   66|             f"{r.get('implementation_status', '')} | `{path}` | {purpose} |"
   67|         )
   68|     lines.append("")
   69|     lines.append("---")
   70|     lines.append("")
   71|     lines.append(
   72|         f"*Generator: `scripts/analysis/generate_script_matrix.py` · "
   73|         f"schema: `docs/reference/schemas.md` §9.8 · "
   74|         f"authority={ScriptRegistry.validate_record and 'inventory'}*"
   75|     )
   76|     # fix silly authority line - just pin inventory
   77|     lines[-1] = (
   78|         "*Generator: `scripts/analysis/generate_script_matrix.py` · "
   79|         "schema: `docs/reference/schemas.md` §9.8 · authority=`inventory`*"
   80|     )
   81|     lines.append("")
   82|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate_record[3]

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

