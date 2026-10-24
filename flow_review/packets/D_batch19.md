EPIC-86 TIER D batch 19 (wave D1): 10 flows, ~1235 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0063 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0063 (tier D) - root scripts.analysis.f048_decision_probe:main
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
### scripts.analysis.f048_decision_probe:main  (scripts/analysis/f048_decision_probe.py:35-122)
   35| def main() -> int:
   36|     ap = argparse.ArgumentParser(description=__doc__)
   37|     ap.add_argument("--csv", required=True)
   38|     ap.add_argument("--instrument", default=None,
   39|                     help="defaults to the CSV stem's leading symbol (e.g. XAUUSD from XAUUSD_M15)")
   40|     ap.add_argument("--out", default=None, help="optional JSON dump of the tally")
   41|     args = ap.parse_args()
   42| 
   43|     csv_path = Path(args.csv)
   44|     instr = args.instrument or csv_path.stem.split("_")[0].upper()
   45| 
   46|     # ── mirror the CLI construction (backtest_v2.main, single-instrument arm) ─
   47|     from config_layer.production_config import PROD_VERSION
   48|     from runtime.backtest_v2 import (
   49|         BacktestConfig, BacktestRunner, CandleLoader, MultiInstrumentRunner,
   50|         load_prod_config_from_registry, _preflight_dataset, bt_log,
   51|     )
   52| 
   53|     crt_cfg = load_prod_config_from_registry(PROD_VERSION, instr)
   54|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instr, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instr, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   55|     cfg.instrument = instr
   56|     cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(cfg.instrument, 0.0001)
   57|     if not _preflight_dataset(str(csv_path), cfg.instrument, bt_log):
   58|         print("dataset rejected by L3 pre-flight — aborting probe", file=sys.stderr)
   59|         return 1
   60| 
   61|     # ── counting wrapper around EngineRunner.run (call-through, no mutation) ─
   62|     import core.engine_runner as er_mod
   63| 
   64|     decisions: Counter = Counter()
   65|     reasons: Counter = Counter()
   66|     stages: Counter = Counter()
   67|     executes: list[dict] = []
   68| 
   69|     _orig_run = er_mod.EngineRunner.run
   70| 
   71|     def _counting_run(self, input_data, *a, **kw):
   72|         result = _orig_run(self, input_data, *a, **kw)
   73|         d = (result or {}).get("decision") or (result or {}).get("status", "<none>")
   74|         decisions[str(d)] += 1
   75|         if str(d).upper() in ("REJECT", "REJECTED", "HOLD"):
   76|             reasons[str((result or {}).get("reason", "<none>"))] += 1
   77|             stages[str((result or {}).get("reject_stage", "?"))] += 1
   78|         else:
   79|             executes.append({
   80|                 "timestamp": str(input_data.get("timestamp", "")),
   81|                 "decision": str(d),
   82|                 "score": (result or {}).get("final_score"),
   83|             })
   84|         return result
   85| 
   86|     er_mod.EngineRunner.run = _counting_run
   87|     try:
   88|         loader = CandleLoader(str(csv_path), cfg.instrument)
   89|         runner = BacktestRunner(cfg, csv_path=str(csv_path))
   90|         metrics = runner.run(loader.stream(), loader.count(), "results")
   91|     finally:
   92|         er_mod.EngineRunner.run = _orig_run  # always restore
   93| 
   94|     n_calls = sum(decisions.values())
   95|     n_exec = sum(v for k, v in decisions.items() if k.upper() not in ("REJECT", "REJECTED", "HOLD"))
   96|     print("\n" + "=" * 70)
   97|     print(f"F-048 PROBE — {instr} gate-ON — EngineRunner.run() outcome distribution")
   98|     print("=" * 70)
   99|     print(f"run() calls (candidate trades): {n_calls}")
  100|     print(f"decisions: {dict(decisions)}")
  101|     print(f"NON-VETO (allows trade through): {n_exec}")
  102|     if reasons:
  103|         print("reject reasons:")
  104|         for r, c in reasons.most_common():
  105|             print(f"  {r:40s} {c}")
  106|         print(f"reject stages: {dict(stages)}")
  107|     print(f"low_rr rejects: {sum(c for r, c in reasons.items() if 'low_rr' in r)}  "
  108|           f"(F-048 structural block == every call; shim working == 0)")
  109|     if executes:
  110|         print(f"first executes: {executes[:3]}")
  111|     trades = getattr(metrics, "total_trades", None)
  112|     print(f"backtest trades closed: {trades}")
  113| 
  114|     if args.out:
  115|         Path(args.out).write_text(json.dumps({
  116|             "instrument": instr, "csv": str(csv_path),
  117|             "run_calls": n_calls, "decisions": dict(decisions),
  118|             "reject_reasons": dict(reasons), "reject_stages": dict(stages),
  119|             "non_veto": n_exec, "trades": trades,
  120|         }, indent=2), encoding="utf-8")
  121|         print(f"written -> {args.out}")
  122|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:_preflight_dataset  src/runtime/backtest_v2.py:4541  `def _preflight_dataset(csv_path: str, instrument: str, log: logging.Logger) -> bool:`  - L2 pre-flight gate. Runs the whole-sequence integrity validator before a
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical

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


============================== PACKET D-0065 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0065 (tier D) - root scripts.analysis.feature_dag_layers:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_dag -> _kahn_toposort -> _grounds_in_raw -> _write -> _to_md
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-062: [FIX SHIPPED 2026-07-31] The feature-DAG spine was stale against schema v4.0, so `feature_surface_query --summary` reported `surface_status:
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_dag_layers:main  (scripts/analysis/feature_dag_layers.py:397-409)
  397| def main() -> int:
  398|     rep = build_dag()
  399|     out_json, sha = _write(rep)
  400|     print(f"probe → {out_json.relative_to(_ROOT)}  (sha256 {sha[:12]}…)")
  401|     print(f"  is_dag={rep['is_dag']} nodes={rep['n_nodes']} "
  402|           f"canonical={rep['n_canonical_covered']}/{CANONICAL_FEATURE_DIM}")
  403|     print(f"  missing_canonical={rep['missing_canonical'] or '[]'}  undefined_deps={rep['undefined_dependency_nodes'] or '[]'}")
  404|     print(f"  monotonicity_violations={len(rep['layer_monotonicity_violations'])}  ungrounded={rep['ungrounded_nodes'] or '[]'}")
  405|     print(f"  bugfixes={rep['bugfixes_applied']}")
  406|     ok = (rep["is_dag"] and not rep["missing_canonical"] and not rep["undefined_dependency_nodes"]
  407|           and not rep["layer_monotonicity_violations"] and not rep["ungrounded_nodes"]
  408|           and all(rep["bugfixes_applied"].values()))
  409|     return 0 if ok else 2

### scripts.analysis.feature_dag_layers:build_dag  (scripts/analysis/feature_dag_layers.py:255-340)
  255| def build_dag() -> dict:
  256|     edges = {n: list(v[0]) for n, v in _NODES.items()}
  257|     layer = {n: v[1] for n, v in _NODES.items()}
  258|     formula_id = {n: v[2] for n, v in _NODES.items()}
  259| 
  260|     # every referenced dependency must be a known node
  261|     missing = sorted({d for deps in edges.values() for d in deps if d not in edges})
  262|     order, cycle = _kahn_toposort(edges)
  263|     topo_index = {n: i for i, n in enumerate(order)}
  264| 
  265|     # groundedness
  266|     memo: dict[str, bool] = {}
  267|     ungrounded = sorted(n for n in edges if not _grounds_in_raw(n, edges, memo))
  268| 
  269|     # layer monotonicity: every edge dep→node must have layer(dep) <= layer(node)
  270|     violations = []
  271|     for n, deps in edges.items():
  272|         for d in deps:
  273|             if layer.get(d, 99) > layer[n]:
  274|                 violations.append({"edge": f"{d}->{n}", "dep_layer": layer.get(d), "node_layer": layer[n]})
  275| 
  276|     # cross-check the registered-feature edges against the ontology depends_on
  277|     lin = build_lineage_graph()
  278|     ont_dep = lin["depends_on"]
  279|     # v4.0 re-sync: ontology and DAG both use `candle_range` now, so no alias is needed for that
  280|     # pair. Kept as an empty, documented seam in case a future ontology rename needs one again.
  281|     _ALIAS: dict[str, str] = {}  # ontology name -> our vector name
  282|     xcheck = []
  283|     for name, ont_deps in ont_dep.items():
  284|         our = name if name in edges else _ALIAS.get(name)
  285|         if our is None or our not in edges:
  286|             continue
  287|         norm_ont = sorted(_ALIAS.get(d, d) for d in ont_deps)
  288|         norm_our = sorted(edges[our])
  289|         # ontology may carry finer structural leaves (ref_high/ref_low/bos_level/close_delta/
  290|         # disp_open/...) that we roll up to their producing node; record, don't fail.
  291|         extra_ont = sorted(set(norm_ont) - set(norm_our))
  292|         extra_our = sorted(set(norm_our) - set(norm_ont))
  293|         if extra_ont or extra_our:
  294|             xcheck.append({"feature": name, "ontology_only": extra_ont, "dag_only": extra_our})
  295| 
  296|     canon_idx = {f: i for i, f in enumerate(CANONICAL_FEATURES)}
  297|     nodes_out = []
  298|     for n in sorted(edges):
  299|         nodes_out.append({
  300|             "name": n,
  301|             "layer": layer[n],
  302|             "layer_name": LAYER_NAMES[layer[n]],
  303|             "topo_index": topo_index.get(n),
  304|             "deps": sorted(edges[n]),
  305|             "formula_id": formula_id[n],
  306|             "in_canonical_vector": n in canon_idx,
  307|             "canonical_index": canon_idx.get(n),
  308|         })
  309| 
  310|     layer_hist: dict[str, int] = {}
  311|     for n in edges:
  312|         layer_hist[LAYER_NAMES[layer[n]]] = layer_hist.get(LAYER_NAMES[layer[n]], 0) + 1
  313| 
  314|     covered = {n for n in edges if n in canon_idx}
  315|     missing_canonical = sorted(set(CANONICAL_FEATURES) - covered)
  316| 
  317|     return {
  318|         "probe": "feature_dag_layers",
  319|         "generated_at": datetime.now(timezone.utc).isoformat(),
  320|         "authority": ("research/governance only — structural DAG + semantic layering for bottom-up "
  321|                       "certification order. No feature math. Grants no authority (§6.5)."),
  322|         "layer_names": LAYER_NAMES,
  323|         "n_nodes": len(edges),
  324|         "n_canonical_covered": len(covered),
  325|         "missing_canonical": missing_canonical,
  326|         "undefined_dependency_nodes": missing,
  327|         "is_dag": not cycle,
  328|         "cycle_nodes": cycle,
  329|         "ungrounded_nodes": ungrounded,
  330|         "layer_monotonicity_violations": violations,
  331|         "layer_histogram": layer_hist,
  332|         "topological_order": order,
  333|         "ontology_crosscheck": xcheck,
  334|         "bugfixes_applied": {
  335|             "disp_strength_body_size_close_edge": sorted(edges["disp_strength"]) == ["atr", "body_size", "close"],
  336|             "double_sweep_single_entry": edges["double_sweep"] == ["liquidity_sweep"],
  337|         },
  338|         "nodes": nodes_out,
  339|         "permanent_floor": "tests/test_feature_dag_layers.py",
  340|     }

### scripts.analysis.feature_dag_layers:_kahn_toposort  (scripts/analysis/feature_dag_layers.py:217-239)
  217| def _kahn_toposort(edges: dict[str, list[str]]) -> tuple[list[str], list[str]]:
  218|     """Return (topological_order, cycle_nodes). cycle_nodes non-empty ⇒ not a DAG."""
  219|     indeg = {n: 0 for n in edges}
  220|     for n, deps in edges.items():
  221|         for _ in deps:
  222|             indeg[n] += 1
  223|     # deterministic: process ready nodes in sorted order
  224|     ready = sorted(n for n, d in indeg.items() if d == 0)
  225|     order: list[str] = []
  226|     users: dict[str, list[str]] = {n: [] for n in edges}
  227|     for n, deps in edges.items():
  228|         for d in deps:
  229|             users[d].append(n)
  230|     while ready:
  231|         n = ready.pop(0)
  232|         order.append(n)
  233|         for u in sorted(users[n]):
  234|             indeg[u] -= 1
  235|             if indeg[u] == 0:
  236|                 ready.append(u)
  237|         ready.sort()
  238|     cycle = sorted(n for n, d in indeg.items() if d > 0)
  239|     return order, cycle

### scripts.analysis.feature_dag_layers:_grounds_in_raw  (scripts/analysis/feature_dag_layers.py:242-250)
  242| def _grounds_in_raw(node: str, edges: dict[str, list[str]], memo: dict[str, bool]) -> bool:
  243|     if node in memo:
  244|         return memo[node]
  245|     if node in _RAW_INPUTS:
  246|         memo[node] = True
  247|         return True
  248|     deps = edges.get(node, [])
  249|     memo[node] = bool(deps) and all(_grounds_in_raw(d, edges, memo) for d in deps)
  250|     return memo[node]

### scripts.analysis.feature_dag_layers:_write  (scripts/analysis/feature_dag_layers.py:376-394)
  376| def _write(rep: dict) -> tuple[Path, str]:
  377|     stem = f"feature_dag_layers-{_STAMP}"
  378|     out_json = _GOV / f"{stem}.json"
  379|     out_md = _GOV / f"{stem}.md"
  380|     out_ptr = _GOV / "feature_dag_layers.LATEST.json"
  381|     payload = json.dumps(rep, indent=2) + "\n"
  382|     out_json.write_text(payload, encoding="utf-8")
  383|     out_md.write_text(_to_md(rep), encoding="utf-8")
  384|     sha = hashlib.sha256(payload.encode("utf-8")).hexdigest()
  385|     out_ptr.write_text(json.dumps({
  386|         "_doc": "Stable pointer to the freshest feature-DAG layer spine. Dated artifacts are "
  387|                 "immutable; resolve via this pointer (verify sha256) — never by filename date.",
  388|         "path": str(out_json.relative_to(_ROOT)).replace("\\", "/"),
  389|         "generated_at": rep["generated_at"],
  390|         "sha256": sha,
  391|         "is_dag": rep["is_dag"],
  392|         "n_nodes": rep["n_nodes"],
  393|     }, indent=2) + "\n", encoding="utf-8")
  394|     return out_json, sha

### scripts.analysis.feature_dag_layers:_to_md  (scripts/analysis/feature_dag_layers.py:343-373)
  343| def _to_md(rep: dict) -> str:
  344|     lines = [
  345|         "# Feature DAG — Topological Layer Spine (bottom-up certification order)",
  346|         "",
  347|         f"_Generated {rep['generated_at']} · READ-ONLY · {rep['n_nodes']} nodes, "
  348|         f"{rep['n_canonical_covered']}/{CANONICAL_FEATURE_DIM} canonical covered._",
  349|         "",
  350|         f"- is_dag: **{rep['is_dag']}** · cycles: {rep['cycle_nodes'] or 'none'}",
  351|         f"- ungrounded: {rep['ungrounded_nodes'] or 'none'} · layer-monotonicity violations: "
  352|         f"{len(rep['layer_monotonicity_violations'])}",
  353|         f"- missing canonical: {rep['missing_canonical'] or 'none'}",
  354|         f"- bug-fixes applied: {rep['bugfixes_applied']}",
  355|         "",
  356|         "## Layer histogram",
  357|         "",
  358|     ]
  359|     for lname in LAYER_NAMES.values():
  360|         if lname in rep["layer_histogram"]:
  361|             lines.append(f"- {lname}: {rep['layer_histogram'][lname]}")
  362|     lines += ["", "## Nodes by layer then topo index", ""]
  363|     for lvl in sorted(LAYER_NAMES):
  364|         names = [n for n in rep["nodes"] if n["layer"] == lvl]
  365|         if not names:
  366|             continue
  367|         lines.append(f"### {LAYER_NAMES[lvl]}")
  368|         for nd in sorted(names, key=lambda x: x["topo_index"]):
  369|             idx = f" (vec idx {nd['canonical_index']})" if nd["in_canonical_vector"] else ""
  370|             fid = f" [{nd['formula_id']}]" if nd["formula_id"] else ""
  371|             lines.append(f"- `{nd['name']}`{fid}{idx} ← {nd['deps'] or 'raw'}")
  372|         lines.append("")
  373|     return "\n".join(lines) + "\n"
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry:build_lineage_graph  src/features/registry/__init__.py:243  `def build_lineage_graph(ontology: dict | None = None) -> dict:`  - Build the feature dependency DAG from the ontology's `depends_on` edges.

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


============================== PACKET D-0066 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0066 (tier D) - root scripts.analysis.feature_dag_rolling_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _write
- Called from: scripts.analysis.feature_dag_rolling_certification:main
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_dag_rolling_certification:_write  (scripts/analysis/feature_dag_rolling_certification.py:162-177)
  162| def _write(rep) -> tuple[Path, str]:
  163|     stem = f"feature_dag_rolling_certification-{_STAMP}"
  164|     oj, om = _GOV / f"{stem}.json", _GOV / f"{stem}.md"
  165|     payload = json.dumps(rep, indent=2) + "\n"
  166|     oj.write_text(payload, encoding="utf-8")
  167|     lines = [f"# Rolling-Indicator Series Certification (FM-040..046)", "",
  168|              f"_Generated {rep['generated_at']} · READ-ONLY · overall **{rep['overall']}**._", ""]
  169|     for c, v in rep["verdicts"].items():
  170|         lines.append(f"- `{c}` [{rep['formula_id_map'][c]}]: **{v}**")
  171|     om.write_text("\n".join(lines) + "\n", encoding="utf-8")
  172|     sha = hashlib.sha256(payload.encode()).hexdigest()
  173|     (_GOV / "feature_dag_rolling_certification.LATEST.json").write_text(json.dumps({
  174|         "path": str(oj.relative_to(_ROOT)).replace("\\", "/"), "generated_at": rep["generated_at"],
  175|         "sha256": sha, "overall": rep["overall"],
  176|     }, indent=2) + "\n", encoding="utf-8")
  177|     return oj, sha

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


============================== PACKET D-0068 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0068 (tier D) - root scripts.analysis.feature_dag_structural_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _double_sweep -> _candles_since_retest -> _oracle_causal_online [i] -> _exact_eq [i] -> _indep_close_relative_atr [i] -> _liquidity_distance [i] -> _load [i] -> _repo_state_hash [i]
- Called from: scripts.analysis.feature_dag_structural_certification:_oracle_centered, scripts.analysis.feature_dag_structural_certification:build_report, scripts.analysis.feature_dag_structural_certification:certify_arm
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_dag_structural_certification:_double_sweep  (scripts/analysis/feature_dag_structural_certification.py:97-103)
   97| def _double_sweep(liq: np.ndarray) -> np.ndarray:
   98|     """int8 {0,1}: both a >0 sweep AND a <0 sweep within the trailing window (feature_pipeline.py:612-626).
   99|     Trailing rolling(window,min_periods=1).max — causal; a directional conjunction, NOT a count."""
  100|     s = pd.Series(liq)
  101|     seen_up = (s > 0).rolling(_DOUBLE_SWEEP_WINDOW, min_periods=1).max().astype(bool)
  102|     seen_down = (s < 0).rolling(_DOUBLE_SWEEP_WINDOW, min_periods=1).max().astype(bool)
  103|     return (seen_up & seen_down).to_numpy().astype("int8")

### scripts.analysis.feature_dag_structural_certification:_candles_since_retest  (scripts/analysis/feature_dag_structural_certification.py:106-125)
  106| def _candles_since_retest(liq: np.ndarray) -> np.ndarray:
  107|     """int16 >=0: bars since the last liquidity_sweep!=0 event, as an INDEPENDENT ONLINE state machine
  108|     (vs the pipeline's batch groupby.cumcount). SWEEP bar → 0, each non-sweep bar +1, 0 before the
  109|     first sweep. Causal by construction (feature_pipeline.py:655-672, PRODUCTION liquidity_sweep branch).
  110|     NOTE: reset event is the SWEEP (name 'retest' is a misnomer); the retest_flag fallback is NOT modeled
  111|     (non-authoritative, class B)."""
  112|     n = len(liq)
  113|     out = np.zeros(n, dtype="int16")
  114|     counter = 0
  115|     started = False
  116|     for t in range(n):
  117|         if liq[t] != 0:            # sweep event → new group; event bar publishes 0
  118|             counter = 0
  119|             started = True
  120|         elif started:              # non-sweep bar after a sweep → increment
  121|             counter += 1
  122|         else:                      # before the first sweep → 0
  123|             counter = 0
  124|         out[t] = counter
  125|     return out

### scripts.analysis.feature_dag_structural_certification:_oracle_causal_online  (scripts/analysis/feature_dag_structural_certification.py:210-234)
  210| def _oracle_causal_online(raw: pd.DataFrame) -> pd.DataFrame:
  211|     """CAUSALITY oracle — sequential: at bar t confirm the pivot for bar t-k using bars <= t only."""
  212|     df = raw.copy(); df.columns = [c.strip().lower() for c in df.columns]
  213|     high = df["high"].to_numpy("float64"); low = df["low"].to_numpy("float64"); close = df["close"].to_numpy("float64")
  214|     n, k = len(high), SWING_WINDOW
  215|     last_h = np.full(n, np.nan); last_l = np.full(n, np.nan)
  216|     cur_h = np.nan; cur_l = np.nan
  217|     for t in range(n):
  218|         j = t - k                     # centered position confirmed at bar t
  219|         if j - k >= 0:                # window [j-k, j+k] == [t-2k, t], all bars <= t
  220|             win_h = high[t - 2 * k: t + 1]
  221|             if high[j] == win_h.max():
  222|                 cur_h = high[j]
  223|             win_l = low[t - 2 * k: t + 1]
  224|             if low[j] == win_l.min():
  225|                 cur_l = low[j]
  226|         last_h[t] = cur_h; last_l[t] = cur_l
  227|     ref_high = pd.Series(last_h).shift(1).to_numpy("float64")   # last_swing.shift(1)
  228|     ref_low = pd.Series(last_l).shift(1).to_numpy("float64")
  229|     flags = _flags_from_refs(high, low, close, ref_high, ref_low)
  230|     flags["double_sweep"] = _double_sweep(flags["liquidity_sweep"])
  231|     flags["candles_since_sweep"] = _candles_since_retest(flags["liquidity_sweep"])
  232|     out = pd.DataFrame({**flags, "ref_high": ref_high, "ref_low": ref_low})
  233|     out.index = pd.Index(pd.to_datetime(df["timestamp"]), name="timestamp")
  234|     return out

### scripts.analysis.feature_dag_structural_certification:_indep_close_relative_atr  (scripts/analysis/feature_dag_structural_certification.py:85-94)
   85| def _indep_close_relative_atr(raw: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
   86|     """Independent close + close-relative atr (SMA14(TR)/close) over the FULL frame — mirrors the
   87|     promoted FM-041 atr so liquidity_distance is reconstructed entirely from promoted upstream."""
   88|     df = raw.copy(); df.columns = [c.strip().lower() for c in df.columns]
   89|     close = df["close"].astype("float64"); high = df["high"].astype("float64"); low = df["low"].astype("float64")
   90|     pc = close.shift(1)
   91|     tr = np.maximum(high - low, np.maximum((high - pc).abs(), (low - pc).abs()))
   92|     atr_raw = tr.rolling(14).mean()
   93|     atr = np.where(close.to_numpy() > 0, (atr_raw / close).to_numpy(), 0.0)
   94|     return close.to_numpy(), atr

### scripts.analysis.feature_dag_structural_certification:_liquidity_distance  (scripts/analysis/feature_dag_structural_certification.py:67-82)
   67| def _liquidity_distance(ref_high, ref_low, bos_flag, close, atr) -> np.ndarray:
   68|     """FM-025 via the REGISTRY-AUTHORITATIVE scalar derived_math.liquidity_distance, fed with
   69|     independently-reconstructed levels. bos_level = ffill of {ref_high at BOS==1, ref_low at BOS==-1}
   70|     (feature_pipeline.py:698-704). Returns float32; NaN where atr*close<=0 or no finite level."""
   71|     rh = pd.Series(np.asarray(ref_high, dtype="float64"))
   72|     rl = pd.Series(np.asarray(ref_low, dtype="float64"))
   73|     bos = np.asarray(bos_flag)
   74|     bos_level = pd.Series(np.nan, index=rh.index)
   75|     bos_level[bos == 1] = rh[bos == 1]
   76|     bos_level[bos == -1] = rl[bos == -1]
   77|     bos_level = bos_level.ffill().to_numpy()
   78|     c = np.asarray(close, dtype="float64"); a = np.asarray(atr, dtype="float64")
   79|     rhv, rlv = rh.to_numpy(), rl.to_numpy()
   80|     out = np.array([dm.liquidity_distance(c[t], a[t], rhv[t], rlv[t], bos_level[t])
   81|                     for t in range(len(c))], dtype="float32")
   82|     return out

### scripts.analysis.feature_dag_structural_certification:_load  (scripts/analysis/feature_dag_structural_certification.py:149-156)
  149| def _load(sym, limit):
  150|     csv = _ROOT / "data" / f"{sym}_M15.csv"
  151|     if not csv.exists():
  152|         return None
  153|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  154|     df = _corpus_load(csv, sequence_check=False).frame()
  155|     df.columns = [c.strip().lower() for c in df.columns]
  156|     return df.head(limit).copy() if limit else df

### scripts.analysis.feature_dag_structural_certification:_repo_state_hash  (scripts/analysis/feature_dag_structural_certification.py:128-135)
  128| def _repo_state_hash() -> str:
  129|     """HEAD[:12]+diffsha[:12] — binds the PIT reference to the exact current repo state."""
  130|     try:
  131|         head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=_ROOT).decode().strip()[:12]
  132|         diff = subprocess.check_output(["git", "diff", "HEAD"], cwd=_ROOT)
  133|         return f"{head}+{hashlib.sha256(diff).hexdigest()[:12]}"
  134|     except Exception:
  135|         return "UNKNOWN_REPO_STATE"
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_dag_structural_certification:_flags_from_refs  scripts/analysis/feature_dag_structural_certification.py:176  `def _flags_from_refs(high, low, close, ref_high, ref_low) -> dict[str, np.ndarray]:`  - The pinned pipeline boundary semantics (feature_pipeline.py:462-484), int8.
- features.derived_math:liquidity_distance  src/features/derived_math.py:144  `def liquidity_distance(close: float, atr: float, *levels: float) -> float:`  - ATR-normalized distance to the nearest liquidity level:
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
TRIVIAL (omitted, <= 4 lines): _exact_eq

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.sha256[2]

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


============================== PACKET D-0069 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0069 (tier D) - root scripts.analysis.feature_dag_structural_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _write
- Called from: scripts.analysis.feature_dag_structural_certification:main
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_dag_structural_certification:_write  (scripts/analysis/feature_dag_structural_certification.py:341-359)
  341| def _write(rep) -> tuple[Path, str]:
  342|     stem = f"feature_dag_structural_certification-{_STAMP}"
  343|     oj, om = _GOV / f"{stem}.json", _GOV / f"{stem}.md"
  344|     payload = json.dumps(rep, indent=2) + "\n"
  345|     oj.write_text(payload, encoding="utf-8")
  346|     lines = ["# L3 Swing-Structural Family Certification", "",
  347|              f"_Generated {rep['generated_at']} · READ-ONLY · overall **{rep['overall']}** · "
  348|              f"repo_state {rep['pit_evidence']['repo_state_hash']}._", "",
  349|              "Two oracles (formula-parity centered + CAUSAL online) both == pipeline int8 columns; "
  350|              "equality-boundary probes exercised.", ""]
  351|     for f, v in rep["verdicts"].items():
  352|         lines.append(f"- `{f}`: **{v}**")
  353|     om.write_text("\n".join(lines) + "\n", encoding="utf-8")
  354|     sha = hashlib.sha256(payload.encode()).hexdigest()
  355|     (_GOV / "feature_dag_structural_certification.LATEST.json").write_text(json.dumps({
  356|         "path": str(oj.relative_to(_ROOT)).replace("\\", "/"), "generated_at": rep["generated_at"],
  357|         "sha256": sha, "overall": rep["overall"], "repo_state_hash": rep["pit_evidence"]["repo_state_hash"],
  358|     }, indent=2) + "\n", encoding="utf-8")
  359|     return oj, sha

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


============================== PACKET D-0070 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0070 (tier D) - root scripts.analysis.feature_dag_structural_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_report -> _synthetic -> certify_arm -> _run -> _legacy_fp_cfg -> _oracle_centered -> _flags_from_refs
- Called from: scripts.analysis.feature_dag_structural_certification:_oracle_causal_online
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_dag_structural_certification:main  (scripts/analysis/feature_dag_structural_certification.py:362-373)
  362| def main() -> int:
  363|     ap = argparse.ArgumentParser()
  364|     ap.add_argument("--limit", type=int, default=8000)
  365|     args = ap.parse_args()
  366|     rep = build_report(args.limit)
  367|     oj, sha = _write(rep)
  368|     print(f"probe → {oj.relative_to(_ROOT)} (sha {sha[:12]})  overall={rep['overall']}")
  369|     for f, v in rep["verdicts"].items():
  370|         print(f"  {f:20s} {v}")
  371|     for a in rep["arms"]:
  372|         print(f"  boundary[{a['corpus']}]: {a['equality_boundary_counts']}")
  373|     return 0 if rep["overall"] == "CERTIFIED" else 2

### scripts.analysis.feature_dag_structural_certification:build_report  (scripts/analysis/feature_dag_structural_certification.py:288-338)
  288| def build_report(limit: int, include_corpus: bool = True) -> dict:
  289|     synth = _synthetic()
  290|     arms = [certify_arm(synth, "synthetic_1400")]
  291|     if include_corpus:
  292|         for s in _MAJORS:
  293|             c = _load(s, limit)
  294|             if c is not None:
  295|                 arms.append(certify_arm(c, f"{s}_M15"))
  296|     verdicts = {}
  297|     for f in _ALL_CERTIFIED:
  298|         both = all(a["per_flag"][f]["formula_parity_centered"] and
  299|                    a["per_flag"][f]["causal_online_matches_pipeline"] for a in arms)
  300|         verdicts[f] = "CERTIFIED" if both else "REJECT"
  301|     return {
  302|         "probe": "feature_dag_structural_certification",
  303|         "generated_at": datetime.now(timezone.utc).isoformat(),
  304|         "authority": ("research/governance only — SERIES parity (formula) + CAUSAL online (causality) "
  305|                       "certification of L3 swing-structural flags; ledger-only, grants no activation "
  306|                       "authority (§6.5)."),
  307|         "swing_window": SWING_WINDOW,
  308|         "pinned_semantics": {
  309|             "source": "src/features/feature_pipeline.py:462-484",
  310|             "higher_high": "high > ref_high (strict)", "lower_low": "low < ref_low (strict)",
  311|             "break_of_structure": "+1 close>ref_high / -1 close<ref_low / 0 (strict)",
  312|             "liquidity_sweep": "+1 (high>ref_high & close<=ref_high) / -1 (low<ref_low & close>=ref_low) / 0 (INCLUSIVE close-return)",
  313|             "sweep_detected": "int8 {0,1}: (liquidity_sweep != 0) — direction-agnostic sweep presence (feature_pipeline.py:590)",
  314|             "double_sweep": "int8 {0,1}: seen_up(rolling5 liq>0) AND seen_down(rolling5 liq<0) — trailing 5-bar directional conjunction, NOT a count (feature_pipeline.py:612-626)",
  315|             "candles_since_sweep": "int16 >=0: bars since last liquidity_sweep!=0 (grouped cumcount; sweep bar=0, +1 per non-sweep bar, 0 pre-first-sweep). MISNOMER: resets on SWEEP not retest_flag (feature_pipeline.py:655-672)",
  316|             "liquidity_distance": "FM-025 float32 >=0: min_k |close-level_k|/(atr*close) over {ref_high, ref_low, bos_level}, clipped >=0; NaN if atr*close<=0 or no finite level. Certified via derived_math.liquidity_distance (registry authority) + oracle-reconstructed levels (feature_pipeline.py:692-718)",
  317|         },
  318|         "candles_since_retest_fallback": {
  319|             "classification": "B_TEST_ONLY_COMPATIBILITY_SHIM",
  320|             "authority": "non_authoritative",
  321|             "reason": "the retest_flag branch (feature_pipeline.py:665-666) is reached only when the "
  322|                       "liquidity_sweep column is ABSENT; run() computes liquidity_sweep (:896) before "
  323|                       "candles_since_sweep (:905), so it is unreachable in production. Certified "
  324|                       "contract = the liquidity_sweep branch ONLY. Fenced by runtime + branch-discrimination tests.",
  325|         },
  326|         "pit_evidence": {
  327|             "referenced_artifact": "docs/governance/pit_phaseC_feature_certification.LATEST.json",
  328|             "referenced_floor": "tests/test_pit_prefix_invariance.py",
  329|             "repo_state_hash": _repo_state_hash(),
  330|             "causal_online_oracle": "matched" if all(v == "CERTIFIED" for v in verdicts.values()) else "MISMATCH",
  331|             "note": "PIT is dependency-bound: the causal ONLINE oracle is the primary causality proof; "
  332|                     "the pit_phaseC 38-vector prefix floor is the corroborating reference at this repo state.",
  333|         },
  334|         "arms": arms,
  335|         "verdicts": verdicts,
  336|         "overall": "CERTIFIED" if all(v == "CERTIFIED" for v in verdicts.values()) else "REJECT",
  337|         "permanent_floor": "tests/test_feature_dag_structural_certification.py",
  338|     }

### scripts.analysis.feature_dag_structural_certification:_synthetic  (scripts/analysis/feature_dag_structural_certification.py:138-146)
  138| def _synthetic(n=1400, seed=11) -> pd.DataFrame:
  139|     rng = np.random.default_rng(seed)
  140|     close = 100 + np.cumsum(rng.normal(0, 0.5, n))
  141|     open_ = close + rng.normal(0, 0.1, n)
  142|     high = np.maximum(open_, close) + rng.uniform(0.05, 0.8, n)
  143|     low = np.minimum(open_, close) - rng.uniform(0.05, 0.8, n)
  144|     ts = pd.date_range("2024-01-01", periods=n, freq="15min")
  145|     return pd.DataFrame({"timestamp": ts, "open": open_, "high": high, "low": low,
  146|                          "close": close, "volume": rng.uniform(100, 1000, n)})

### scripts.analysis.feature_dag_structural_certification:certify_arm  (scripts/analysis/feature_dag_structural_certification.py:241-285)
  241| def certify_arm(raw: pd.DataFrame, label: str) -> dict:
  242|     pipe = _run(raw)
  243|     cen = _oracle_centered(raw)
  244|     onl = _oracle_causal_online(raw)
  245|     shared = pipe.index.intersection(cen.index).intersection(onl.index)
  246|     # compare only rows where the causal ref is defined (post-warmup) — same mask for all oracles
  247|     ref_ok = np.isfinite(onl.loc[shared, "ref_high"].to_numpy()) | np.isfinite(onl.loc[shared, "ref_low"].to_numpy())
  248|     idx = shared[ref_ok]
  249|     res = {}
  250|     for f in _ALL_FLAGS:
  251|         p = pipe.loc[idx, f].to_numpy("int64")
  252|         c = cen.loc[idx, f].to_numpy("int64")
  253|         o = onl.loc[idx, f].to_numpy("int64")
  254|         res[f] = {
  255|             "formula_parity_centered": _exact_eq(c, p),
  256|             "causal_online_matches_pipeline": _exact_eq(o, p),
  257|             "rows": int(len(idx)),
  258|         }
  259|     # FM-025 liquidity_distance: authoritative scalar (derived_math) + independently-reconstructed
  260|     # levels + independent close-relative atr, over the FULL frame (correct bos_level ffill), then
  261|     # aligned to idx and compared to the pipeline float32 column.
  262|     close_full, atr_full = _indep_close_relative_atr(raw)
  263|     for label, oracle in (("centered", cen), ("causal_online", onl)):
  264|         ld_full = _liquidity_distance(oracle["ref_high"].to_numpy("float64"),
  265|                                       oracle["ref_low"].to_numpy("float64"),
  266|                                       oracle["break_of_structure"].to_numpy("int64"),
  267|                                       close_full, atr_full)
  268|         ld = pd.Series(ld_full, index=oracle.index).loc[idx].to_numpy("float64")
  269|         p = pipe.loc[idx, "liquidity_distance"].to_numpy("float64")
  270|         finite_match = bool(np.array_equal(np.isfinite(ld), np.isfinite(p)))
  271|         m = np.isfinite(ld) & np.isfinite(p)
  272|         val_match = bool(np.allclose(ld[m], p[m], rtol=_LD_RTOL, atol=_LD_ATOL)) if m.any() else False
  273|         key = "formula_parity_centered" if label == "centered" else "causal_online_matches_pipeline"
  274|         res.setdefault("liquidity_distance", {"rows": int(len(idx))})[key] = finite_match and val_match
  275| 
  276|     # equality-boundary probe counts (proves the boundary rows are actually exercised)
  277|     rh = onl.loc[idx, "ref_high"].to_numpy("float64"); rl = onl.loc[idx, "ref_low"].to_numpy("float64")
  278|     hi = pipe.loc[idx, "high"].to_numpy("float64") if "high" in pipe else None
  279|     boundary = {
  280|         "close_eq_ref_high": int(np.sum(pipe.loc[idx, "close"].to_numpy("float64") == rh)),
  281|         "close_eq_ref_low": int(np.sum(pipe.loc[idx, "close"].to_numpy("float64") == rl)),
  282|         "high_eq_ref_high": int(np.sum(pipe.loc[idx, "high"].to_numpy("float64") == rh)),
  283|         "low_eq_ref_low": int(np.sum(pipe.loc[idx, "low"].to_numpy("float64") == rl)),
  284|     }
  285|     return {"corpus": label, "per_flag": res, "equality_boundary_counts": boundary}

### scripts.analysis.feature_dag_structural_certification:_legacy_fp_cfg  (scripts/analysis/feature_dag_structural_certification.py:159-166)
  159| def _legacy_fp_cfg() -> dict:
  160|     """This probe certifies the LEGACY sweep identity (FM-058/059/060/065, `latest_unconsumed`)
  161|     against independent oracles. The ACTIVE config may select the E01 lifecycle identity
  162|     (FM-090..093, certified by tests/test_e01_sweep_semantics.py); a certification must name the
  163|     identity it certifies instead of inheriting whichever one is active."""
  164|     from config_layer.production_config import get_prod_section
  165|     from features.feature_pipeline import SWEEP_LEGACY
  166|     return dict(get_prod_section("feature_pipeline"), sweep_semantics=SWEEP_LEGACY)

### scripts.analysis.feature_dag_structural_certification:_oracle_centered  (scripts/analysis/feature_dag_structural_certification.py:189-207)
  189| def _oracle_centered(raw: pd.DataFrame) -> pd.DataFrame:
  190|     """FORMULA-PARITY oracle — replicates the pipeline's centered→shift publication (leaks pre-shift)."""
  191|     df = raw.copy(); df.columns = [c.strip().lower() for c in df.columns]
  192|     high, low, close = df["high"].astype("float64"), df["low"].astype("float64"), df["close"].astype("float64")
  193|     w, k = 2 * SWING_WINDOW + 1, SWING_WINDOW
  194|     roll_high = high.rolling(w, center=True, min_periods=w).max()
  195|     roll_low = low.rolling(w, center=True, min_periods=w).min()
  196|     sh_c = (high == roll_high)
  197|     sl_c = (low == roll_low)
  198|     last_high = high.where(sh_c).ffill().shift(k)
  199|     last_low = low.where(sl_c).ffill().shift(k)
  200|     ref_high = last_high.shift(1).to_numpy("float64")
  201|     ref_low = last_low.shift(1).to_numpy("float64")
  202|     flags = _flags_from_refs(high.to_numpy(), low.to_numpy(), close.to_numpy(), ref_high, ref_low)
  203|     flags["double_sweep"] = _double_sweep(flags["liquidity_sweep"])
  204|     flags["candles_since_sweep"] = _candles_since_retest(flags["liquidity_sweep"])
  205|     out = pd.DataFrame({**flags, "ref_high": ref_high, "ref_low": ref_low})
  206|     out.index = pd.Index(pd.to_datetime(df["timestamp"]), name="timestamp")
  207|     return out

### scripts.analysis.feature_dag_structural_certification:_flags_from_refs  (scripts/analysis/feature_dag_structural_certification.py:176-186)
  176| def _flags_from_refs(high, low, close, ref_high, ref_low) -> dict[str, np.ndarray]:
  177|     """The pinned pipeline boundary semantics (feature_pipeline.py:462-484), int8."""
  178|     hh = (high > ref_high).astype("int8")
  179|     ll = (low < ref_low).astype("int8")
  180|     bos = np.where(close > ref_high, 1, np.where(close < ref_low, -1, 0)).astype("int8")
  181|     sweep_high = (high > ref_high) & (close <= ref_high)   # INCLUSIVE close-return
  182|     sweep_low = (low < ref_low) & (close >= ref_low)       # INCLUSIVE
  183|     liq = np.where(sweep_high, 1, np.where(sweep_low, -1, 0)).astype("int8")
  184|     sweep_detected = (liq != 0).astype("int8")             # derived: direction-agnostic presence (feature_pipeline.py:590)
  185|     return {"higher_high": hh, "lower_low": ll, "break_of_structure": bos,
  186|             "liquidity_sweep": liq, "sweep_detected": sweep_detected}
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_dag_structural_certification:_write  scripts/analysis/feature_dag_structural_certification.py:341  `def _write(rep) -> tuple[Path, str]:`
- scripts.analysis.feature_dag_structural_certification:_load  scripts/analysis/feature_dag_structural_certification.py:149  `def _load(sym, limit):`
- scripts.analysis.feature_dag_structural_certification:_repo_state_hash  scripts/analysis/feature_dag_structural_certification.py:128  `def _repo_state_hash() -> str:`  - HEAD[:12]+diffsha[:12] — binds the PIT reference to the exact current repo state.
- scripts.analysis.feature_dag_structural_certification:_oracle_causal_online  scripts/analysis/feature_dag_structural_certification.py:210  `def _oracle_causal_online(raw: pd.DataFrame) -> pd.DataFrame:`  - CAUSALITY oracle — sequential: at bar t confirm the pivot for bar t-k using bars <= t only.
- scripts.analysis.feature_dag_structural_certification:_exact_eq  scripts/analysis/feature_dag_structural_certification.py:237  `def _exact_eq(a: np.ndarray, b: np.ndarray) -> bool:`
- scripts.analysis.feature_dag_structural_certification:_indep_close_relative_atr  scripts/analysis/feature_dag_structural_certification.py:85  `def _indep_close_relative_atr(raw: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:`  - Independent close + close-relative atr (SMA14(TR)/close) over the FULL frame — mirrors the
- scripts.analysis.feature_dag_structural_certification:_liquidity_distance  scripts/analysis/feature_dag_structural_certification.py:67  `def _liquidity_distance(ref_high, ref_low, bos_flag, close, atr) -> np.ndarray:`  - FM-025 via the REGISTRY-AUTHORITATIVE scalar derived_math.liquidity_distance, fed with
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- scripts.analysis.feature_dag_structural_certification:_double_sweep  scripts/analysis/feature_dag_structural_certification.py:97  `def _double_sweep(liq: np.ndarray) -> np.ndarray:`  - int8 {0,1}: both a >0 sweep AND a <0 sweep within the trailing window (feature_pipeline.py:612-626).
- scripts.analysis.feature_dag_structural_certification:_candles_since_retest  scripts/analysis/feature_dag_structural_certification.py:106  `def _candles_since_retest(liq: np.ndarray) -> np.ndarray:`  - int16 >=0: bars since the last liquidity_sweep!=0 event, as an INDEPENDENT ONLINE state machine
TRIVIAL (omitted, <= 4 lines): _run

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


============================== PACKET D-0073 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0073 (tier D) - root scripts.analysis.feature_math_drift_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_probe -> _current_body_ratio_and_wick -> _crt_score -> _stats -> _to_md
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-052: PLAN-002 closure — second engines-path CODE authority for `score_component_weights` removed; both score-weight identities now HOW-owned

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_math_drift_probe:main  (scripts/analysis/feature_math_drift_probe.py:169-186)
  169| def main() -> int:
  170|     ap = argparse.ArgumentParser(description="Gate-2 feature-math drift probe (read-only).")
  171|     ap.add_argument("--symbol", default="BNBUSDT")
  172|     ap.add_argument("--limit", type=int, default=30000, help="max bars (0 = all)")
  173|     args = ap.parse_args()
  174| 
  175|     rep = run_probe(args.symbol, args.limit)
  176|     out = _ROOT / "reports"
  177|     out.mkdir(parents=True, exist_ok=True)
  178|     (out / "feature-math-drift-probe.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
  179|     (out / "feature-math-drift-probe.md").write_text(_to_md(rep), encoding="utf-8")
  180|     v, s = rep["value_drift"], rep["crt_score_drift"]
  181|     print(f"drift probe → reports/feature-math-drift-probe.{{json,md}}  ({rep['symbol']}, {rep['bars']} bars)")
  182|     print(f"  value differ {v['differ_rate']:.1%} · current≥canonical {v['current_ge_canonical_rate']:.1%} · "
  183|           f">1 violations {v['bound_violations_gt1']} ({v['bound_violation_rate']:.2%})")
  184|     print(f"  CRT-score differ {s['score_differ_rate']:.1%} · inflated {s['score_inflated_rate']:.1%} · "
  185|           f"|Δscore| p95 {s['abs_score_delta'].get('p95',0):.4f}")
  186|     return 0

### scripts.analysis.feature_math_drift_probe:run_probe  (scripts/analysis/feature_math_drift_probe.py:82-144)
   82| def run_probe(symbol: str, limit: int) -> dict:
   83|     csv = _ROOT / "data" / f"{symbol}_M15.csv"
   84|     if not csv.exists():
   85|         raise FileNotFoundError(csv)
   86|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   87|     df = _corpus_load(csv, sequence_check=False).frame()
   88|     if limit:
   89|         df = df.head(limit).copy()
   90|     feat_df, _ = FeaturePipeline(df).run()
   91| 
   92|     n = 0
   93|     value_differ = 0
   94|     bound_violations = 0            # current body_ratio > 1.0 (impossible for canonical)
   95|     current_ge_canonical = 0        # directional inflation check
   96|     br_deltas: list[float] = []     # current - canonical (body_ratio)
   97|     ws_deltas: list[float] = []     # current - canonical (wick_size)
   98|     score_differ = 0
   99|     score_deltas: list[float] = []  # current_score - canonical_score
  100|     score_up = 0                    # current inflates the CRT score
  101| 
  102|     for _, r in feat_df.iterrows():
  103|         o, h, l, c = float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])
  104|         canonical_br = float(r["body_ratio"])
  105|         canonical_ws = h - l
  106|         current_br, current_ws = _current_body_ratio_and_wick(o, h, l, c)
  107|         n += 1
  108|         d_br = current_br - canonical_br
  109|         br_deltas.append(abs(d_br)); ws_deltas.append(abs(current_ws - canonical_ws))
  110|         if abs(d_br) > _TOL:
  111|             value_differ += 1
  112|         if current_br > canonical_br - _TOL:
  113|             current_ge_canonical += 1
  114|         if current_br > 1.0 + _TOL:
  115|             bound_violations += 1
  116|         s_can = _crt_score(r, canonical_br)
  117|         s_cur = _crt_score(r, current_br)
  118|         ds = s_cur - s_can
  119|         score_deltas.append(abs(ds))
  120|         if abs(ds) > _TOL:
  121|             score_differ += 1
  122|         if ds > _TOL:
  123|             score_up += 1
  124| 
  125|     return {
  126|         "generated_at": datetime.now(timezone.utc).isoformat(),
  127|         "symbol": symbol, "bars": n,
  128|         "gd_ids": ["GD-001", "GD-002"],
  129|         "value_drift": {
  130|             "bars_differ": value_differ, "differ_rate": value_differ / n if n else 0.0,
  131|             "current_ge_canonical_rate": current_ge_canonical / n if n else 0.0,
  132|             "bound_violations_gt1": bound_violations,
  133|             "bound_violation_rate": bound_violations / n if n else 0.0,
  134|             "abs_body_ratio_delta": _stats(br_deltas),
  135|             "abs_wick_size_delta": _stats(ws_deltas),
  136|         },
  137|         "crt_score_drift": {
  138|             "bars_score_differ": score_differ, "score_differ_rate": score_differ / n if n else 0.0,
  139|             "score_inflated_rate": score_up / n if n else 0.0,
  140|             "abs_score_delta": _stats(score_deltas),
  141|         },
  142|         "scope_caveat": ("CRT-score delta is the necessary channel to a fusion flip; live-hook path is "
  143|                          "F-010-unverified and backtests bypass it (F-037). Bounds potential impact only."),
  144|     }

### scripts.analysis.feature_math_drift_probe:_current_body_ratio_and_wick  (scripts/analysis/feature_math_drift_probe.py:52-57)
   52| def _current_body_ratio_and_wick(open_, high, low, close):
   53|     """Replicate live_engine_hook.py:360-362 EXACTLY (read-only reproduction, not an import)."""
   54|     body_size = abs(close - open_)
   55|     wick_size = max(0.0, (high - low) - body_size)         # = total_wick (NON-canonical)
   56|     body_ratio = body_size / wick_size if wick_size > 1e-8 else 0.0
   57|     return body_ratio, wick_size

### scripts.analysis.feature_math_drift_probe:_crt_score  (scripts/analysis/feature_math_drift_probe.py:60-70)
   60| def _crt_score(feat_row: dict, body_ratio: float) -> float:
   61|     features = {
   62|         "body_ratio": body_ratio,
   63|         "disp_strength": feat_row["disp_strength"],
   64|         "atr": feat_row["atr"],
   65|         "retest_depth": feat_row["retest_depth"],
   66|         "candles_since_sweep": int(feat_row.get("candles_since_sweep", 0)),
   67|         "sweep_detected": bool(feat_row.get("sweep_detected", 0)),
   68|         "double_sweep": bool(feat_row.get("double_sweep", 0)),
   69|     }
   70|     return float(crt_engine.compute("drift_probe", features, {"score_component_weights": [0.35, 0.25, 0.20, 0.20]}).get("score", 0.0))

### scripts.analysis.feature_math_drift_probe:_stats  (scripts/analysis/feature_math_drift_probe.py:73-79)
   73| def _stats(xs: list[float]) -> dict:
   74|     if not xs:
   75|         return {"n": 0}
   76|     xs_sorted = sorted(xs)
   77|     p = lambda q: xs_sorted[min(len(xs_sorted) - 1, int(q * len(xs_sorted)))]
   78|     return {"n": len(xs), "mean": statistics.fmean(xs), "median": statistics.median(xs),
   79|             "p95": p(0.95), "max": xs_sorted[-1]}

### scripts.analysis.feature_math_drift_probe:_to_md  (scripts/analysis/feature_math_drift_probe.py:147-166)
  147| def _to_md(rep: dict) -> str:
  148|     v, s = rep["value_drift"], rep["crt_score_drift"]
  149|     return "\n".join([
  150|         f"# Feature-Math Drift Probe — GD-001/GD-002 (Matrix v2 measurement)",
  151|         "",
  152|         f"_Generated {rep['generated_at']} · symbol {rep['symbol']} · {rep['bars']} bars · read-only._",
  153|         "",
  154|         "## Value drift (canonical body/candle_range vs current body/total_wick)",
  155|         f"- bars where the two differ: **{v['bars_differ']}** ({v['differ_rate']:.1%})",
  156|         f"- current ≥ canonical (systematic inflation): **{v['current_ge_canonical_rate']:.1%}**",
  157|         f"- current body_ratio > 1.0 (bound violation, impossible for canonical): **{v['bound_violations_gt1']}** ({v['bound_violation_rate']:.2%})",
  158|         f"- |Δ body_ratio|: mean {v['abs_body_ratio_delta'].get('mean',0):.4f} · median {v['abs_body_ratio_delta'].get('median',0):.4f} · p95 {v['abs_body_ratio_delta'].get('p95',0):.4f} · max {v['abs_body_ratio_delta'].get('max',0):.4f}",
  159|         "",
  160|         "## CRT-score drift (real crt_engine.compute, canonical vs current body_ratio, all else fixed)",
  161|         f"- bars where the CRT score changes: **{s['bars_score_differ']}** ({s['score_differ_rate']:.1%})",
  162|         f"- CRT score inflated by the current formula: **{s['score_inflated_rate']:.1%}**",
  163|         f"- |Δ CRT score|: mean {s['abs_score_delta'].get('mean',0):.4f} · median {s['abs_score_delta'].get('median',0):.4f} · p95 {s['abs_score_delta'].get('p95',0):.4f} · max {s['abs_score_delta'].get('max',0):.4f}",
  164|         "",
  165|         f"> {rep['scope_caveat']}",
  166|     ])
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- engines.crt_engine:compute  src/engines/crt_engine.py:17  `def compute(trade_id: str, features: dict, context: dict) -> dict:`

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


============================== PACKET D-0075 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0075 (tier D) - root scripts.analysis.feature_math_lint:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _is_registry_module -> _call_is_registry -> _dotted_module_of -> _classify_rhs [i] -> _attr_root_leaf -> _enclosing_qualname [i] -> _durable_key [i] -> _target_names [i]
- Called from: scripts.analysis.feature_math_lint:_registry_import_ctx, scripts.analysis.feature_math_lint:_scan_module
KNOWN (already recorded - do NOT re-report these):
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_math_lint:_call_is_registry  (scripts/analysis/feature_math_lint.py:416-429)
  416| def _call_is_registry(func: ast.AST, registered: set[str], import_ctx: dict | None = None) -> bool:
  417|     ctx = import_ctx or {"mod_aliases": {}, "func_names": set(), "dispatch_maps": set()}
  418|     if isinstance(func, ast.Name):
  419|         # bare call is authority only if imported FROM a registry module in this file
  420|         return func.id in ctx["func_names"]
  421|     if isinstance(func, ast.Subscript):
  422|         # dispatch-map call: `_FM_CRT["FM-028"](...)` where the map was bound from a
  423|         # provenance-verified registry call at module level (see _registry_import_ctx)
  424|         return (isinstance(func.value, ast.Name)
  425|                 and func.value.id in ctx.get("dispatch_maps", set()))
  426|     dotted = _dotted_module_of(func, ctx["mod_aliases"])
  427|     if dotted is not None and _is_registry_module(dotted):
  428|         return True
  429|     return False

### scripts.analysis.feature_math_lint:_dotted_module_of  (scripts/analysis/feature_math_lint.py:397-413)
  397| def _dotted_module_of(func: ast.AST, mod_aliases: dict[str, str]) -> str | None:
  398|     """Resolve the module part of an Attribute call to a dotted path via this file's imports."""
  399|     if not isinstance(func, ast.Attribute):
  400|         return None
  401|     parts: list[str] = []
  402|     node: ast.AST = func.value
  403|     while isinstance(node, ast.Attribute):
  404|         parts.append(node.attr)
  405|         node = node.value
  406|     if not isinstance(node, ast.Name):
  407|         return None
  408|     root = node.id
  409|     if root not in mod_aliases:
  410|         return None
  411|     resolved = mod_aliases[root]
  412|     parts.reverse()
  413|     return ".".join([resolved, *parts]) if parts else resolved

### scripts.analysis.feature_math_lint:_classify_rhs  (scripts/analysis/feature_math_lint.py:432-463)
  432| def _classify_rhs(node: ast.AST, registered: set[str], import_ctx: dict | None = None) -> str:
  433|     """registry_call | transport | derivation (round-3: distinguish derivation from transport)."""
  434|     if isinstance(node, ast.Call):
  435|         if _call_is_registry(node.func, registered, import_ctx):
  436|             return "registry_call"
  437|         _root, leaf = _attr_root_leaf(node.func)
  438|         if leaf in _TRANSPORT_CALLS:                 # x.get("body_ratio", 0.0), getattr(o, "x")
  439|             return "transport"
  440|         if leaf in _COERCION_CALLS:                   # float(features.get(...)) carries arg's class
  441|             return _classify_rhs(node.args[0], registered, import_ctx) if node.args else "transport"
  442|         if leaf in _BOUND_CALLS:                       # max/min/clip: clamp of a consumed value
  443|             kinds = [_classify_rhs(a, registered, import_ctx) for a in node.args]
  444|             return "derivation" if "derivation" in kinds else "transport"
  445|         return "derivation"                           # np.divide(...), a bare helper() that computes
  446|     if isinstance(node, (ast.BinOp, ast.UnaryOp, ast.Compare)):
  447|         return "derivation"
  448|     if isinstance(node, ast.BoolOp):
  449|         # T-16 (2026-07-19): `x or 0.0` is null-coalescing DEFAULTING, not arithmetic. Classify like
  450|         # IfExp / _BOUND_CALLS — derivation only if an operand actually computes. `a > b or c > d`
  451|         # still resolves to derivation via its Compare operands, so detection power is preserved.
  452|         kinds = [_classify_rhs(v, registered, import_ctx) for v in node.values]
  453|         return "derivation" if "derivation" in kinds else "transport"
  454|     if isinstance(node, ast.IfExp):
  455|         # `<expr> if <cond> else <expr>` — derivation if either value branch computes.
  456|         b = _classify_rhs(node.body, registered, import_ctx)
  457|         o = _classify_rhs(node.orelse, registered, import_ctx)
  458|         return "derivation" if "derivation" in (b, o) else "transport"
  459|     if isinstance(node, (ast.GeneratorExp, ast.ListComp, ast.SetComp)):
  460|         # comprehension producing values — derivation if its element expression computes
  461|         return _classify_rhs(node.elt, registered, import_ctx)
  462|     # Subscript / Attribute / Name / Constant / everything else = data movement, not derivation.
  463|     return "transport"

### scripts.analysis.feature_math_lint:_attr_root_leaf  (scripts/analysis/feature_math_lint.py:309-319)
  309| def _attr_root_leaf(func: ast.AST) -> tuple[str | None, str | None]:
  310|     if isinstance(func, ast.Name):
  311|         return func.id, func.id
  312|     if isinstance(func, ast.Attribute):
  313|         leaf = func.attr
  314|         node: ast.AST = func
  315|         while isinstance(node, ast.Attribute):
  316|             node = node.value
  317|         root = node.id if isinstance(node, ast.Name) else None
  318|         return root, leaf
  319|     return None, None

### scripts.analysis.feature_math_lint:_enclosing_qualname  (scripts/analysis/feature_math_lint.py:493-501)
  493| def _enclosing_qualname(node: ast.AST, parents: dict) -> str:
  494|     """module→class→function path enclosing `node` (e.g. 'EngineRunner.run')."""
  495|     names: list[str] = []
  496|     cur = parents.get(node)
  497|     while cur is not None:
  498|         if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
  499|             names.append(cur.name)
  500|         cur = parents.get(cur)
  501|     return ".".join(reversed(names)) or "<module>"

### scripts.analysis.feature_math_lint:_target_names  (scripts/analysis/feature_math_lint.py:466-482)
  466| def _target_names(target: ast.AST):
  467|     """Yield governed-name candidates from ANY assignment target form (2026-07-11
  468|     hardening): bare names, tuple/list destructuring incl. Starred, attribute targets
  469|     (obj.body_ratio = ...) and constant-string subscript SINKS (df["body_ratio"] = ...)."""
  470|     if isinstance(target, ast.Name):
  471|         yield target.id
  472|     elif isinstance(target, ast.Starred):
  473|         yield from _target_names(target.value)
  474|     elif isinstance(target, (ast.Tuple, ast.List)):
  475|         for el in target.elts:
  476|             yield from _target_names(el)
  477|     elif isinstance(target, ast.Attribute):
  478|         yield target.attr
  479|     elif isinstance(target, ast.Subscript):
  480|         sl = target.slice
  481|         if isinstance(sl, ast.Constant) and isinstance(sl.value, str):
  482|             yield sl.value
TRIVIAL (omitted, <= 4 lines): _is_registry_module, _durable_key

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


============================== PACKET D-0076 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0076 (tier D) - root scripts.analysis.feature_math_lint:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _scan_dimensional_mismatches -> _find_calls -> _is_safe_price_unit_arg -> check_dimensional_violations [i] -> _dim_pinned_keys -> check_violations [i] -> _to_markdown [i]
- Called from: scripts.analysis.feature_math_lint:build_report, scripts.analysis.feature_math_lint:main
KNOWN (already recorded - do NOT re-report these):
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_math_lint:_scan_dimensional_mismatches  (scripts/analysis/feature_math_lint.py:599-623)
  599| def _scan_dimensional_mismatches(src_root: Path) -> list[dict]:
  600|     violations: list[dict] = []
  601|     for path in sorted(src_root.rglob("*.py")):
  602|         try:
  603|             tree = ast.parse(path.read_text(encoding="utf-8"))
  604|         except (SyntaxError, UnicodeDecodeError):
  605|             continue
  606|         rel = _rel(path)
  607|         for call_name, param in _DIMENSIONAL_WATCHLIST:
  608|             for call in _find_calls(tree, call_name):
  609|                 arg_node = None
  610|                 for kw in call.keywords:
  611|                     if kw.arg == param:
  612|                         arg_node = kw.value
  613|                         break
  614|                 if arg_node is None:
  615|                     continue  # positional-only call sites are not currently in the watch-list's usage
  616|                 text = ast.unparse(arg_node)
  617|                 if _is_safe_price_unit_arg(text):
  618|                     continue
  619|                 violations.append({
  620|                     "module": rel, "line": arg_node.lineno, "call": call_name,
  621|                     "param": param, "arg_text": text,
  622|                 })
  623|     return violations

### scripts.analysis.feature_math_lint:_find_calls  (scripts/analysis/feature_math_lint.py:578-587)
  578| def _find_calls(tree: ast.AST, name: str):
  579|     for node in ast.walk(tree):
  580|         if isinstance(node, ast.Call):
  581|             fname = None
  582|             if isinstance(node.func, ast.Name):
  583|                 fname = node.func.id
  584|             elif isinstance(node.func, ast.Attribute):
  585|                 fname = node.func.attr
  586|             if fname == name:
  587|                 yield node

### scripts.analysis.feature_math_lint:_is_safe_price_unit_arg  (scripts/analysis/feature_math_lint.py:590-596)
  590| def _is_safe_price_unit_arg(text: str) -> bool:
  591|     """Naming-convention heuristic (see module docstring) — not true unit inference."""
  592|     if "_abs" in text:
  593|         return True
  594|     if "*" in text and "close" in text:
  595|         return True
  596|     return False

### scripts.analysis.feature_math_lint:check_dimensional_violations  (scripts/analysis/feature_math_lint.py:626-643)
  626| def check_dimensional_violations(dim_violations: list[dict]) -> tuple[list[str], list[str]]:
  627|     """Returns (new-problem messages, stale-pin messages). Empty both = clean."""
  628|     pinned = _dim_pinned_keys()
  629|     live_keys = {(v["module"], v["line"], v["arg_text"]) for v in dim_violations}
  630|     new = [v for v in dim_violations if (v["module"], v["line"], v["arg_text"]) not in pinned]
  631|     stale = [p for p in _KNOWN_DIMENSIONAL_MISMATCHES
  632|              if (p["file"], p["line"], p["arg_text"]) not in live_keys]
  633|     problems = [
  634|         f"{v['module']}:{v['line']} — {v['call']}({v['param']}={v['arg_text']}) looks close-relative, "
  635|         f"not price-unit (naming heuristic: expected '_abs' or a '* close' multiplication)"
  636|         for v in new
  637|     ]
  638|     stale_msgs = [
  639|         f"stale dimensional pin '{p['id']}' ({p['file']}:{p['line']}) — the line no longer matches; "
  640|         f"re-adjudicate (fixed? re-pin the new text; moved? update line)"
  641|         for p in stale
  642|     ]
  643|     return problems, stale_msgs

### scripts.analysis.feature_math_lint:check_violations  (scripts/analysis/feature_math_lint.py:868-897)
  868| def check_violations(report: dict) -> list[str]:
  869|     """Regression floor: messages for NEW (unpinned) re-derivations + stale pins. Empty = clean."""
  870|     problems: list[str] = []
  871|     for v in report["new_violations"]:
  872|         problems.append(
  873|             f"{v['module']}:{v['line']} — '{v['target']}' re-derives registered feature "
  874|             f"'{v['name']}' outside the registry (route through candle_math/derived_math/registry)"
  875|         )
  876|     for gid in report["stale_pins"]:
  877|         problems.append(
  878|             f"stale pin '{gid}' — its site's durable_key no longer matches (formula edited / moved). "
  879|             f"Re-adjudicate: retire it via the manifest if resolved, or re-pin the new site."
  880|         )
  881|     for msg in check_structural_shape_violations(
  882|         report.get("structural_shape", {}).get("violations", [])
  883|     ):
  884|         problems.append(msg)
  885|     dim = report.get("dimensional", {})
  886|     for v in dim.get("new_violations", []):
  887|         problems.append(
  888|             f"{v['module']}:{v['line']} — {v['call']}({v['param']}={v['arg_text']}) looks "
  889|             f"close-relative, not price-unit (naming heuristic: expected '_abs' or a '* close' "
  890|             f"multiplication) — see F-072"
  891|         )
  892|     for gid in dim.get("stale_pins", []):
  893|         problems.append(
  894|             f"stale dimensional pin '{gid}' — its site's line/text no longer matches. "
  895|             f"Re-adjudicate: fixed → drop the pin; moved → update file/line/arg_text."
  896|         )
  897|     return problems

### scripts.analysis.feature_math_lint:_to_markdown  (scripts/analysis/feature_math_lint.py:900-966)
  900| def _to_markdown(report: dict) -> str:
  901|     s = report["summary"]
  902|     lines = [
  903|         "# Feature-Math Ownership Lint",
  904|         "",
  905|         f"_Generated {report['generated_at']} by `scripts/analysis/feature_math_lint.py` (read-only)._",
  906|         "",
  907|         f"**Modules scanned** {s['modules_scanned']} · **registered features** {s['registered_count']} · "
  908|         f"**derivations found** {s['total_derivations']} "
  909|         f"(NEW {s['new_violations']} · pins {s['current_pins']} · retired {s['retired']} · "
  910|         f"stale-pins {s['stale_pins']})",
  911|         "",
  912|         "## NEW violations (must be empty — fix by routing through the registry)",
  913|         "",
  914|     ]
  915|     nv = report["new_violations"]
  916|     lines += ([f"- `{v['module']}:{v['line']}` — `{v['target']}` re-derives `{v['name']}`" for v in nv]
  917|               if nv else ["_none — floor is green_"])
  918|     lines += ["", "## Grandfather ledger (GD-0NN → Matrix v1 adjudication)", "",
  919|               "| GD | site | semantic | formula_equiv | exec_reach | decision_reach |",
  920|               "|---|---|---|---|---|---|"]
  921|     present = set(report["known_present"])
  922|     for p in report["pins"]:
  923|         stale = "" if p["durable_key"] in present else " ⚠STALE"
  924|         lines.append(
  925|             f"| {p['id']}{stale} | `{p['file']}` {p['enclosing_qualname']}::{p['target_symbol']} | "
  926|             f"{p['semantic_class']} | {p['formula_equivalence']} | {p['execution_reachability']} | "
  927|             f"{p['decision_reachability']} |")
  928|     led = report["ledger"]
  929|     lines += ["", f"_Ledger: baseline {len(led['original_baseline_ids'])} · current "
  930|               f"{len(led['current_ids'])} · retired {len(led['retired_ids'])}. Full evidence + call-chains: "
  931|               "`docs/analysis/feature-math-divergence-adjudication.md`._"]
  932| 
  933|     shp = report.get("structural_shape", {}).get("violations", [])
  934|     lines += [
  935|         "",
  936|         "## Structural shape copies (RC-6 — SP-001 sweep / SP-002 F-074 core, shape not name)",
  937|         "",
  938|         f"**NEW** {len(shp)} — the pair (pierce AND close-back) is required, never a lone compare.",
  939|         "",
  940|     ]
  941|     lines += ([f"- `{v['module']}:{v['line']}` — {v['kind']}: `{v['detail']}`" for v in shp]
  942|               if shp else ["_none — floor is green_"])
  943| 
  944|     dim = report.get("dimensional", {})
  945|     lines += [
  946|         "",
  947|         "## Dimensional-unit mismatches (F-072, naming-convention heuristic — see module docstring)",
  948|         "",
  949|         f"**Watch-list** {', '.join(w['call'] + '(' + w['param'] + ')' for w in dim.get('watchlist', []))} · "
  950|         f"**NEW** {s.get('dimensional_new_violations', 0)} · "
  951|         f"**pinned** {s.get('dimensional_current_pins', 0)} · "
  952|         f"**stale-pins** {s.get('dimensional_stale_pins', 0)}",
  953|         "",
  954|     ]
  955|     dnv = dim.get("new_violations", [])
  956|     lines += (
  957|         [f"- `{v['module']}:{v['line']}` — `{v['call']}({v['param']}={v['arg_text']})`" for v in dnv]
  958|         if dnv else ["_none — floor is green_"]
  959|     )
  960|     if dim.get("pins"):
  961|         lines += ["", "| pin | site | reason |", "|---|---|---|"]
  962|         dim_present = set(dim.get("known_present", []))
  963|         for p in dim["pins"]:
  964|             stale = "" if p["id"] in dim_present else " ⚠STALE"
  965|             lines.append(f"| {p['id']}{stale} | `{p['file']}:{p['line']}` | {p['reason']} |")
  966|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_math_lint:_rel  scripts/analysis/feature_math_lint.py:231  `def _rel(path: Path) -> str:`
- scripts.analysis.feature_math_lint:check_structural_shape_violations  scripts/analysis/feature_math_lint.py:768  `def check_structural_shape_violations(violations: list[dict]) -> list[str]:`
TRIVIAL (omitted, <= 4 lines): _dim_pinned_keys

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


============================== PACKET D-0077 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0077 (tier D) - root scripts.analysis.feature_math_lint:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_report -> _registered_names -> _rel -> _is_allowlisted -> _scan_module -> _build_parent_map -> _registry_import_ctx
- Called from: scripts.analysis.feature_math_lint:_scan_dimensional_mismatches, scripts.analysis.feature_math_lint:_scan_structural_shapes
KNOWN (already recorded - do NOT re-report these):
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_math_lint:main  (scripts/analysis/feature_math_lint.py:969-998)
  969| def main() -> int:
  970|     ap = argparse.ArgumentParser(description="Feature-math ownership lint (read-only).")
  971|     ap.add_argument("--check", action="store_true", help="exit 1 on any NEW (unpinned) violation")
  972|     args = ap.parse_args()
  973| 
  974|     report = build_report()
  975|     problems = check_violations(report)
  976| 
  977|     if args.check:
  978|         if problems:
  979|             print("FEATURE-MATH LINT VIOLATION (ownership and/or dimensional-unit):")
  980|             for p in problems:
  981|                 print(f"  - {p}")
  982|             return 1
  983|         print("feature-math ownership lint: clean (floor green over pinned divergences)")
  984|         return 0
  985| 
  986|     out_dir = _ROOT / "docs" / "research-readiness"
  987|     out_dir.mkdir(parents=True, exist_ok=True)
  988|     (out_dir / "feature-math-lint-report.json").write_text(
  989|         json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
  990|     (out_dir / "feature-math-lint-report.md").write_text(_to_markdown(report), encoding="utf-8")
  991|     s = report["summary"]
  992|     print("feature-math lint written → docs/research-readiness/feature-math-lint-report.{json,md}")
  993|     print(f"  scanned {s['modules_scanned']} · registered {s['registered_count']} · "
  994|           f"NEW {s['new_violations']} · pins {s['current_pins']} · retired {s['retired']} · "
  995|           f"stale {s['stale_pins']}")
  996|     for p in problems:
  997|         print(f"  WARNING — {p}")
  998|     return 0

### scripts.analysis.feature_math_lint:build_report  (scripts/analysis/feature_math_lint.py:785-865)
  785| def build_report() -> dict:
  786|     ont = load_ontology()
  787|     registered = _registered_names(ont)
  788|     all_violations: list[dict] = []
  789|     scanned = 0
  790|     scan_roots = [_SRC / d for d in _SCAN_DIRS]
  791|     for path in sorted(_SRC.rglob("*.py")):
  792|         rel = _rel(path)
  793|         if not any(str(path).startswith(str(r)) for r in scan_roots):
  794|             continue
  795|         if _is_allowlisted(rel) or path.name == "__init__.py":
  796|             continue
  797|         scanned += 1
  798|         all_violations.extend(_scan_module(path, registered))
  799| 
  800|     pinned = _pinned_keys()
  801|     live_keys = {v["durable_key"] for v in all_violations}
  802|     new_violations = [v for v in all_violations if v["durable_key"] not in pinned]
  803|     known_present = sorted(pinned & live_keys)
  804|     stale_pins = sorted(p["id"] for p in _KNOWN_DIVERGENCES if p["durable_key"] not in live_keys)
  805| 
  806|     retired = load_retirements()
  807|     retired_ids = {r.get("gd_id") for r in retired}
  808|     current_ids = {p["id"] for p in _KNOWN_DIVERGENCES}
  809| 
  810|     shape_violations = _scan_structural_shapes(_SRC)
  811|     shape_problems = check_structural_shape_violations(shape_violations)
  812| 
  813|     dim_violations = _scan_dimensional_mismatches(_SRC)
  814|     dim_problems, dim_stale_msgs = check_dimensional_violations(dim_violations)
  815|     dim_pinned = _dim_pinned_keys()
  816|     dim_live_keys = {(v["module"], v["line"], v["arg_text"]) for v in dim_violations}
  817|     dim_known_present = sorted(
  818|         p["id"] for p in _KNOWN_DIMENSIONAL_MISMATCHES
  819|         if (p["file"], p["line"], p["arg_text"]) in dim_pinned & dim_live_keys
  820|     )
  821| 
  822|     return {
  823|         "generated_at": datetime.now(timezone.utc).isoformat(),
  824|         "summary": {
  825|             "modules_scanned": scanned,
  826|             "total_derivations": len(all_violations),
  827|             "new_violations": len(new_violations),
  828|             "known_present": len(known_present),
  829|             "stale_pins": len(stale_pins),
  830|             "current_pins": len(current_ids),
  831|             "retired": len(retired_ids),
  832|             "registered_count": len(registered),
  833|             "structural_shape_violations": len(shape_problems),
  834|             "dimensional_new_violations": len(dim_problems),
  835|             "dimensional_stale_pins": len(dim_stale_msgs),
  836|             "dimensional_current_pins": len(_KNOWN_DIMENSIONAL_MISMATCHES),
  837|         },
  838|         "registered_names": sorted(registered),
  839|         "new_violations": sorted(new_violations, key=lambda v: (v["module"], v["line"])),
  840|         "known_present": known_present,
  841|         "stale_pins": stale_pins,
  842|         "pins": _KNOWN_DIVERGENCES,
  843|         "ledger": {
  844|             "original_baseline_ids": sorted(_ORIGINAL_BASELINE_IDS),
  845|             "current_ids": sorted(current_ids),
  846|             "retired_ids": sorted(i for i in retired_ids if i),
  847|         },
  848|         "structural_shape": {
  849|             "violations": sorted(shape_violations, key=lambda v: (v["module"], v["line"])),
  850|         },
  851|         "dimensional": {
  852|             "watchlist": [{"call": c, "param": p} for c, p in _DIMENSIONAL_WATCHLIST],
  853|             "new_violations": sorted(
  854|                 [v for v in dim_violations
  855|                  if (v["module"], v["line"], v["arg_text"]) not in dim_pinned],
  856|                 key=lambda v: (v["module"], v["line"]),
  857|             ),
  858|             "known_present": dim_known_present,
  859|             "stale_pins": sorted(
  860|                 p["id"] for p in _KNOWN_DIMENSIONAL_MISMATCHES
  861|                 if (p["file"], p["line"], p["arg_text"]) not in dim_live_keys
  862|             ),
  863|             "pins": list(_KNOWN_DIMENSIONAL_MISMATCHES),
  864|         },
  865|     }

### scripts.analysis.feature_math_lint:_registered_names  (scripts/analysis/feature_math_lint.py:243-306)
  243| def _registered_names(ont: dict | None = None) -> set[str]:
  244|     """The governed feature set (ontology names) plus code/column aliases."""
  245|     ont = ont or load_ontology()
  246|     names: set[str] = set()
  247|     # T-16 (2026-07-19): `rolling_indicators` added. Windowed identities (FM-040..050: atr, rsi_14,
  248|     # ema_fast, ema_slow, true_range, swing_high, swing_low, macd_*, volatility_regime) were
  249|     # first-class registered from 2026-07-12 but were NEVER policed here — un-flaggable by
  250|     # construction, so the F-054 promotion conferred identity/lineage but no enforcement.
  251|     # Item-2 (2026-07-19): +temporal_context (FM-051/052 hour_of_day/session). `session` has a
  252|     # documented 4-way collision (pipeline 8/16 vs scanner 7/17 vs dataset_integrity calendar vs
  253|     # M16-WU-SESSION-ENCODING); policing the name is the whole reason it was registered.
  254|     # Phase 2A (2026-07-24): DERIVED from the registry's own section tuple, never re-declared.
  255|     # The two notes above record this same bug happening twice — a section was registered in the
  256|     # ontology but stayed absent from this hand-written list, so its names were "un-flaggable by
  257|     # construction" and the promotion conferred identity without enforcement. It happened a THIRD
  258|     # time with `structural_states` (registered 40 names when the ontology held 49). A literal here
  259|     # is a silent enforcement hole by design; deriving it makes a new section policed on arrival.
  260|     # SK-0b (2026-08-19): the pattern above happened a FOURTH time, in the OTHER section
  261|     # family. `_ITERATED_SECTIONS` is the frozen feature-vector family and is DISJOINT from
  262|     # `spec_schema.semantic_registry.sections`, so SK-0's `structural_predicates` (SP-001
  263|     # swept_boundary / SP-002 directional_impulse / SP-003 retest_band) were registered but
  264|     # un-flaggable — identity and lineage without enforcement, exactly as described above.
  265|     # Fixed by ALSO deriving from the ontology-declared `lint_policed_sections`. That list is
  266|     # deliberately NOT the whole `sections:` tuple: `canonical_unknowns` nodes are UNKNOWN by
  267|     # definition and `structural_walks` entries are sequencing, not arithmetic — policing them
  268|     # would assert a math contract that does not exist. The ontology declares the intent; this
  269|     # function derives it, so a new computational section is policed on arrival.
  270|     #
  271|     # EXCEPTION (2026-09-16, FEATURE-NAME-IDENTITY-BINDING Step 1): `source_inputs`
  272|     # (open/high/low/close/volume) is deliberately EXCLUDED here, for the same reason
  273|     # `semantic_registry.canonical_unknowns`/`structural_walks` are excluded from the OTHER
  274|     # policed-section loop below — "policing them would assert a math contract that does not
  275|     # exist." source_inputs entries have NO formula and NO FORMULA_REGISTRY impl (the SOURCE-impl
  276|     # exemption in validate_registry(); `impl` names the ingestion authority, not a callable) —
  277|     # there is nothing for a re-derivation to DIVERGE FROM. Every read of `close`/`open`/etc.
  278|     # throughout the codebase (dict `.get`, dataclass attribute, a project helper like
  279|     # `_require_ohlcv_value`) is TRANSPORT by construction, not derivation; the AST classifier's
  280|     # "unknown bare helper call = assume derivation" fallback (`_classify_rhs`, the `np.divide(...),
  281|     # a bare helper() that computes` branch) cannot tell a transport helper from a math one by name
  282|     # alone, so registering these 5 names here would flag every ordinary raw-column read in the
  283|     # repo as a false-positive ownership violation. This is not "un-flaggable by construction" in
  284|     # the sense the notes above warn against (that phrase describes a computational section that
  285|     # SHOULD be policed and silently wasn't); it is a section with no computation to police.
  286|     from features.registry import _ITERATED_SECTIONS
  287| 
  288|     for section in _ITERATED_SECTIONS:
  289|         if section == "source_inputs":
  290|             continue
  291|         names |= set((ont.get(section) or {}).keys())
  292| 
  293|     _sr = (ont.get("spec_schema") or {}).get("semantic_registry") or {}
  294|     _declared = tuple(_sr.get("sections") or ())
  295|     for section in tuple(_sr.get("lint_policed_sections") or ()):
  296|         if section not in _declared:
  297|             raise SystemExit(
  298|                 f"spec_schema.semantic_registry.lint_policed_sections names {section!r}, "
  299|                 "which is not in its own `sections:` list — fix the ontology"
  300|             )
  301|         names |= set((ont.get(section) or {}).keys())
  302| 
  303|     for canon, aliases in _NAME_ALIASES.items():
  304|         if canon in names:
  305|             names |= set(aliases)
  306|     return names

### scripts.analysis.feature_math_lint:_rel  (scripts/analysis/feature_math_lint.py:231-236)
  231| def _rel(path: Path) -> str:
  232|     try:
  233|         return path.relative_to(_SRC).as_posix()
  234|     except ValueError:
  235|         # out-of-tree module (e.g. a test snippet driving _scan_module directly)
  236|         return path.name

### scripts.analysis.feature_math_lint:_scan_module  (scripts/analysis/feature_math_lint.py:511-571)
  511| def _scan_module(path: Path, registered: set[str]) -> list[dict]:
  512|     rel = _rel(path)
  513|     try:
  514|         tree = ast.parse(path.read_text(encoding="utf-8"))
  515|     except (SyntaxError, UnicodeDecodeError):
  516|         return []
  517|     parents = _build_parent_map(tree)
  518|     import_ctx = _registry_import_ctx(tree)
  519|     violations: list[dict] = []
  520| 
  521|     def _record(anode: ast.AST, raw: str, kind: str, value: ast.AST, forced: bool = False) -> None:
  522|         canon = raw.lstrip("_")
  523|         if canon not in registered:
  524|             return
  525|         if forced or _classify_rhs(value, registered, import_ctx) == "derivation":
  526|             qualname = _enclosing_qualname(anode, parents)
  527|             violations.append({
  528|                 "module": rel, "line": anode.lineno, "name": canon, "target": raw,
  529|                 "enclosing_qualname": qualname, "statement_kind": kind,
  530|                 "durable_key": _durable_key(rel, qualname, raw, kind, value),
  531|                 "key": f"{rel}::{canon}",  # legacy advisory label
  532|             })
  533| 
  534|     # 2026-07-11 hardening: cover EVERY binding form a governed quantity can be
  535|     # re-derived through — not just Assign/AnnAssign.
  536|     for anode in ast.walk(tree):
  537|         if isinstance(anode, ast.Assign):
  538|             for t in anode.targets:
  539|                 for raw in _target_names(t):
  540|                     _record(anode, raw, "Assign", anode.value)
  541|         elif isinstance(anode, ast.AnnAssign):
  542|             if anode.value is None:
  543|                 continue
  544|             for raw in _target_names(anode.target):
  545|                 _record(anode, raw, "AnnAssign", anode.value)
  546|         elif isinstance(anode, ast.AugAssign):
  547|             # `x += expr` COMPUTES on the governed value by definition
  548|             for raw in _target_names(anode.target):
  549|                 _record(anode, raw, "AugAssign", anode.value, forced=True)
  550|         elif isinstance(anode, ast.NamedExpr):
  551|             for raw in _target_names(anode.target):
  552|                 _record(anode, raw, "NamedExpr", anode.value)
  553|         elif isinstance(anode, ast.For):
  554|             # loop binding from a computing iterable (genexp/comprehension of math)
  555|             for raw in _target_names(anode.target):
  556|                 _record(anode, raw, "ForTarget", anode.iter)
  557|         elif isinstance(anode, ast.With):
  558|             for item in anode.items:
  559|                 if item.optional_vars is not None:
  560|                     for raw in _target_names(item.optional_vars):
  561|                         _record(anode, raw, "WithTarget", item.context_expr)
  562|         elif isinstance(anode, ast.Call):
  563|             # dict/DataFrame sink: d.update({"governed": <expr>, ...})
  564|             _root, leaf = _attr_root_leaf(anode.func)
  565|             if leaf == "update":
  566|                 for arg in anode.args:
  567|                     if isinstance(arg, ast.Dict):
  568|                         for k, v in zip(arg.keys, arg.values):
  569|                             if isinstance(k, ast.Constant) and isinstance(k.value, str):
  570|                                 _record(anode, k.value, "DictUpdateSink", v)
  571|     return violations

### scripts.analysis.feature_math_lint:_build_parent_map  (scripts/analysis/feature_math_lint.py:485-490)
  485| def _build_parent_map(tree: ast.AST) -> dict:
  486|     parents: dict = {}
  487|     for n in ast.walk(tree):
  488|         for c in ast.iter_child_nodes(n):
  489|             parents[c] = n
  490|     return parents

### scripts.analysis.feature_math_lint:_registry_import_ctx  (scripts/analysis/feature_math_lint.py:343-394)
  343| def _registry_import_ctx(tree: ast.AST) -> dict:
  344|     """Per-module provenance: {module_aliases: {alias -> dotted module}, func_names: set,
  345|     dispatch_maps: set}. dispatch_maps are module-level names bound from a provenance-verified
  346|     registry call (e.g. `_FM_CRT = bind_phase2_crt_callables()`), so `_FM_CRT["FM-028"](...)`
  347|     is registry authority — the map's contents come from the registry, not local math."""
  348|     mod_aliases: dict[str, str] = {}
  349|     func_names: set[str] = set()
  350|     for n in ast.walk(tree):
  351|         if isinstance(n, ast.Import):
  352|             for a in n.names:
  353|                 if _is_registry_module(a.name):
  354|                     if a.asname:
  355|                         mod_aliases[a.asname] = a.name
  356|                     else:
  357|                         # `import features.candle_math` → usable as features.candle_math.f()
  358|                         mod_aliases[a.name.split(".")[0]] = a.name.split(".")[0]
  359|         elif isinstance(n, ast.ImportFrom):
  360|             base = n.module or ""
  361|             for a in n.names:
  362|                 full = f"{base}.{a.name}" if base else a.name
  363|                 bound = a.asname or a.name
  364|                 if _is_registry_module(base):
  365|                     # `from features.candle_math import body_ratio as br` → br is a
  366|                     # registry FUNC (base itself is the registry module). Checked FIRST:
  367|                     # `from features.registry.composition_registry import compute_composition`
  368|                     # must land here, not in mod_aliases. The bound name may also be a
  369|                     # SUBMODULE (`from features.registry import derived_registry`) — record
  370|                     # it as a module alias too so `derived_registry.compute_derived(...)`
  371|                     # resolves; both maps are provenance-verified either way.
  372|                     func_names.add(bound)
  373|                     mod_aliases[bound] = full
  374|                 elif _is_registry_module(full):
  375|                     # `from features import candle_math as _cm` → _cm is a registry MODULE
  376|                     mod_aliases[bound] = full
  377| 
  378|     # Second pass (needs the import maps above): module-level dispatch maps bound from a
  379|     # provenance-verified registry call, e.g. `_FM_CRT = bind_phase2_crt_callables()`.
  380|     partial_ctx = {"mod_aliases": mod_aliases, "func_names": func_names, "dispatch_maps": set()}
  381|     dispatch_maps: set[str] = set()
  382|     for n in ast.walk(tree):
  383|         if isinstance(n, ast.Assign):
  384|             targets, value = n.targets, n.value
  385|         elif isinstance(n, ast.AnnAssign):     # `_FM_CRT: dict = bind_phase2_crt_callables()`
  386|             targets, value = [n.target], n.value
  387|         else:
  388|             continue
  389|         if not isinstance(value, ast.Call) or not _call_is_registry(value.func, set(), partial_ctx):
  390|             continue
  391|         for t in targets:
  392|             if isinstance(t, ast.Name):
  393|                 dispatch_maps.add(t.id)
  394|     return {"mod_aliases": mod_aliases, "func_names": func_names, "dispatch_maps": dispatch_maps}
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_math_lint:check_violations  scripts/analysis/feature_math_lint.py:868  `def check_violations(report: dict) -> list[str]:`  - Regression floor: messages for NEW (unpinned) re-derivations + stale pins. Empty = clean.
- scripts.analysis.feature_math_lint:_to_markdown  scripts/analysis/feature_math_lint.py:900  `def _to_markdown(report: dict) -> str:`
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- scripts.analysis.feature_math_lint:_pinned_keys  scripts/analysis/feature_math_lint.py:227  `def _pinned_keys() -> set[str]:`
- scripts.analysis.feature_math_lint:load_retirements  scripts/analysis/feature_math_lint.py:220  `def load_retirements() -> list[dict]:`  - Append-only retirement records. Missing manifest == nothing retired yet.
- scripts.analysis.feature_math_lint:_scan_structural_shapes  scripts/analysis/feature_math_lint.py:714  `def _scan_structural_shapes(src_root: Path) -> list[dict]:`  - Find sweep-shape and F-074-core-shape pairs across the scan universe.
- scripts.analysis.feature_math_lint:check_structural_shape_violations  scripts/analysis/feature_math_lint.py:768  `def check_structural_shape_violations(violations: list[dict]) -> list[str]:`
- scripts.analysis.feature_math_lint:_scan_dimensional_mismatches  scripts/analysis/feature_math_lint.py:599  `def _scan_dimensional_mismatches(src_root: Path) -> list[dict]:`
- scripts.analysis.feature_math_lint:check_dimensional_violations  scripts/analysis/feature_math_lint.py:626  `def check_dimensional_violations(dim_violations: list[dict]) -> tuple[list[str], list[str]]:`  - Returns (new-problem messages, stale-pin messages). Empty both = clean.
- scripts.analysis.feature_math_lint:_dim_pinned_keys  scripts/analysis/feature_math_lint.py:574  `def _dim_pinned_keys() -> set[tuple[str, int, str]]:`
- scripts.analysis.feature_math_lint:_classify_rhs  scripts/analysis/feature_math_lint.py:432  `def _classify_rhs(node: ast.AST, registered: set[str], import_ctx: dict | None = None) -> str:`  - registry_call | transport | derivation (round-3: distinguish derivation from transport).
- scripts.analysis.feature_math_lint:_enclosing_qualname  scripts/analysis/feature_math_lint.py:493  `def _enclosing_qualname(node: ast.AST, parents: dict) -> str:`  - module→class→function path enclosing `node` (e.g. 'EngineRunner.run').
TRIVIAL (omitted, <= 4 lines): _is_allowlisted

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_record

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

