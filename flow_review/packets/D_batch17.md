EPIC-86 TIER D batch 17 (wave D1): 3 flows, ~963 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0050 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0050 (tier D) - root scripts.analysis.crt_guard_ablation_6m:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_arm -> count_structure -> deltas
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_guard_ablation_6m:main  (scripts/analysis/crt_guard_ablation_6m.py:238-418)
  238| def main() -> int:
  239|     if not CSV.is_file():
  240|         raise SystemExit(f"missing {CSV}")
  241|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  242|     os.environ["BACKTEST_ENGINE_GATE"] = "0"
  243| 
  244|     print(f"CSV={CSV.name} active={get_active_version()} gate=0", flush=True)
  245|     print(f"Arms: {len(ABLATIONS)} (baseline + {len(ABLATIONS)-1} single-predicate ablations)", flush=True)
  246| 
  247|     results = []
  248|     t_all = time.perf_counter()
  249|     for arm_id, desc, ov in ABLATIONS:
  250|         results.append(run_arm(arm_id, desc, ov))
  251|     total_elapsed = time.perf_counter() - t_all
  252| 
  253|     baseline = next(r for r in results if r["arm_id"] == "baseline")
  254|     for r in results:
  255|         if r["arm_id"] == "baseline":
  256|             r["delta_vs_baseline"] = None
  257|         else:
  258|             r["delta_vs_baseline"] = deltas(baseline, r)
  259| 
  260|     # Rank ablations by throughput (retest, then trades) and by expectancy shift
  261|     ablations = [r for r in results if r["arm_id"] != "baseline"]
  262|     by_retest = sorted(
  263|         ablations,
  264|         key=lambda r: (r["delta_vs_baseline"]["delta_n_retest"] or 0),
  265|         reverse=True,
  266|     )
  267|     by_trades = sorted(
  268|         ablations,
  269|         key=lambda r: (r["delta_vs_baseline"]["delta_approved_trades"] or 0),
  270|         reverse=True,
  271|     )
  272|     by_pnl = sorted(
  273|         ablations,
  274|         key=lambda r: (r["delta_vs_baseline"]["delta_total_pnl_rr_net"] or 0),
  275|         reverse=True,
  276|     )
  277| 
  278|     report = {
  279|         "scope": (
  280|             "Episode-level counterfactual: one CRT structural predicate disabled per arm "
  281|             "via in-memory CRTConfig.replace. Production code/JSON not modified."
  282|         ),
  283|         "authority": "DESCRIPTIVE_ONLY_NOT_PROMOTION — no activation / economic claims",
  284|         "window": {
  285|             "csv": CSV.relative_to(ROOT).as_posix(),
  286|             "instrument": INSTRUMENT,
  287|             "gate": "BACKTEST_ENGINE_GATE=0",
  288|             "active_version": get_active_version(),
  289|         },
  290|         "method": {
  291|             "runner": "BacktestRunner + CandleLoader",
  292|             "ablation_mechanism": "dataclasses.replace(CRTConfig, **single_override_set)",
  293|             "unit": (
  294|                 "Full run metrics (transition counts from events = episode transitions, "
  295|                 "not bar-level attempts). Expectancy from summary avg_rr_net / total_pnl_rr_net."
  296|             ),
  297|             "controls": "session filter, scorer, risk path unchanged across arms",
  298|         },
  299|         "total_elapsed_s": round(total_elapsed, 2),
  300|         "baseline": baseline,
  301|         "arms": results,
  302|         "ranking": {
  303|             "by_delta_retest": [
  304|                 {"arm_id": r["arm_id"], "delta_n_retest": r["delta_vs_baseline"]["delta_n_retest"]}
  305|                 for r in by_retest
  306|             ],
  307|             "by_delta_trades": [
  308|                 {
  309|                     "arm_id": r["arm_id"],
  310|                     "delta_approved_trades": r["delta_vs_baseline"]["delta_approved_trades"],
  311|                 }
  312|                 for r in by_trades
  313|             ],
  314|             "by_delta_total_pnl_rr": [
  315|                 {
  316|                     "arm_id": r["arm_id"],
  317|                     "delta_total_pnl_rr_net": r["delta_vs_baseline"]["delta_total_pnl_rr_net"],
  318|                 }
  319|                 for r in by_pnl
  320|             ],
  321|         },
  322|         "interpretation_template": (
  323|             "Positive delta_n_retest/trades = that guard was binding against throughput. "
  324|             "Expectancy deltas on tiny n are noisy; prefer paired structure deltas first."
  325|         ),
  326|     }
  327| 
  328|     OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=True, default=str) + "\n", encoding="utf-8")
  329| 
  330|     # Markdown
  331|     lines = [
  332|         "# Guard Ablation Report — XAUUSD 6-month RB1",
  333|         "",
  334|         "**Counterfactual, one predicate at a time. Production unchanged.**",
  335|         "",
  336|         f"- CSV: `{CSV.name}`",
  337|         f"- Config base: `{get_active_version()}`",
  338|         f"- Gate: `BACKTEST_ENGINE_GATE=0`",
  339|         f"- Total wall: {total_elapsed:.1f}s",
  340|         f"- Authority: **descriptive only** (no promotion)",
  341|         "",
  342|         "## Method",
  343|         "",
  344|         "Each arm runs full `BacktestRunner` with a single CRTConfig field(s) set to a "
  345|         "permissive value so that one structural guard never rejects. Deltas are vs baseline.",
  346|         "",
  347|         "## Results table",
  348|         "",
  349|         "| Arm | Δ retest | Δ disp | Δ exp | Δ trades | Δ total PnL R | Δ avg RR | retest | trades | avgRR |",
  350|         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
  351|     ]
  352|     for r in results:
  353|         t = r["throughput"]
  354|         e = r["expectancy"]
  355|         s = r["structure"]
  356|         if r["arm_id"] == "baseline":
  357|             lines.append(
  358|                 f"| **baseline** | — | — | — | — | — | — | "
  359|                 f"{t['n_retest']} | {t['approved_trades']} | {e['avg_rr_net']} |"
  360|             )
  361|         else:
  362|             d = r["delta_vs_baseline"]
  363|             lines.append(
  364|                 f"| `{r['arm_id']}` | {d['delta_n_retest']} | {d['delta_n_displacement']} | "
  365|                 f"{d['delta_n_expansion']} | {d['delta_approved_trades']} | "
  366|                 f"{d['delta_total_pnl_rr_net']} | {d['delta_avg_rr_net']} | "
  367|                 f"{t['n_retest']} | {t['approved_trades']} | {e['avg_rr_net']} |"
  368|             )
  369| 
  370|     lines += [
  371|         "",
  372|         "## Ranking by Δ retest (throughput of structure)",
  373|         "",
  374|     ]
  375|     for item in report["ranking"]["by_delta_retest"]:
  376|         lines.append(f"- `{item['arm_id']}`: Δ retest = **{item['delta_n_retest']}**")
  377| 
  378|     lines += [
  379|         "",
  380|         "## Ranking by Δ trades",
  381|         "",
  382|     ]
  383|     for item in report["ranking"]["by_delta_trades"]:
  384|         lines.append(
  385|             f"- `{item['arm_id']}`: Δ trades = **{item['delta_approved_trades']}**"
  386|         )
  387| 
  388|     lines += [
  389|         "",
  390|         "## Ranking by Δ total PnL (R)",
  391|         "",
  392|         "_Noise warning: trade counts are tiny; expectancy ranks are not authority._",
  393|         "",
  394|     ]
  395|     for item in report["ranking"]["by_delta_total_pnl_rr"]:
  396|         lines.append(
  397|             f"- `{item['arm_id']}`: Δ ΣR = **{item['delta_total_pnl_rr_net']}**"
  398|         )
  399| 
  400|     lines += [
  401|         "",
  402|         "## Arm descriptions",
  403|         "",
  404|     ]
  405|     for arm_id, desc, ov in ABLATIONS:
  406|         lines.append(f"- **`{arm_id}`**: {desc}  ")
  407|         if ov:
  408|             lines.append(f"  overrides: `{ov}`")
  409| 
  410|     lines += [
  411|         "",
  412|         f"JSON: `{OUT_JSON.relative_to(ROOT).as_posix()}`",
  413|         "",
  414|     ]
  415|     OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
  416|     print("Wrote", OUT_JSON, flush=True)
  417|     print("Wrote", OUT_MD, flush=True)
  418|     return 0

### scripts.analysis.crt_guard_ablation_6m:run_arm  (scripts/analysis/crt_guard_ablation_6m.py:138-204)
  138| def run_arm(arm_id: str, description: str, overrides: dict) -> dict:
  139|     os.environ["BACKTEST_ENGINE_GATE"] = "0"
  140|     base = load_prod_config_from_registry("v2_multi_2026_04", INSTRUMENT)
  141|     crt_cfg = replace(base, **overrides) if overrides else base
  142|     bt_cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=INSTRUMENT, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  143|     bt_cfg.instrument = INSTRUMENT
  144| 
  145|     out = OUT_DIR / arm_id
  146|     out.mkdir(parents=True, exist_ok=True)
  147| 
  148|     loader = CandleLoader(str(CSV), INSTRUMENT)
  149|     candles = list(loader.stream())
  150|     runner = BacktestRunner(
  151|         bt_cfg,
  152|         csv_path=str(CSV),
  153|         overrides={"ablation": arm_id, **{k: str(v) for k, v in overrides.items()}},
  154|     )
  155| 
  156|     t0 = time.perf_counter()
  157|     metrics = runner.run(iter(candles), len(candles), str(out))
  158|     elapsed = time.perf_counter() - t0
  159| 
  160|     # Find run dir
  161|     runs = sorted(out.glob("run_*"), key=lambda p: p.stat().st_mtime)
  162|     if not runs:
  163|         raise RuntimeError(f"no run dir for {arm_id}")
  164|     run_dir = runs[-1]
  165|     summary = json.loads((run_dir / f"{INSTRUMENT}_summary.json").read_text(encoding="utf-8"))
  166|     structure = count_structure(run_dir / f"{INSTRUMENT}_events.jsonl")
  167| 
  168|     rec = {
  169|         "arm_id": arm_id,
  170|         "description": description,
  171|         "config_overrides": overrides,
  172|         "elapsed_s": round(elapsed, 2),
  173|         "run_dir": run_dir.relative_to(ROOT).as_posix(),
  174|         "structure": structure,
  175|         "throughput": {
  176|             "approved_trades": summary.get("approved_trades"),
  177|             "total_setups": summary.get("total_setups"),
  178|             "n_trade_opened": structure.get("n_trade_opened", 0),
  179|             "n_retest": structure.get("n_retest", 0),
  180|             "n_execution": structure.get("n_execution", 0),
  181|             "n_filter_rejected": structure.get("n_filter_rejected", 0),
  182|         },
  183|         "expectancy": {
  184|             "avg_rr_net": summary.get("avg_rr_net"),
  185|             "total_pnl_rr_net": summary.get("total_pnl_rr_net"),
  186|             "win_rate": summary.get("win_rate"),
  187|             "max_drawdown_pct": summary.get("max_drawdown_pct"),
  188|             "tp1_hits": summary.get("tp1_hits"),
  189|             "tp2_hits": summary.get("tp2_hits"),
  190|             "authority": "DESCRIPTIVE_ONLY_NOT_PROMOTION",
  191|         },
  192|         "summary_snapshot": {
  193|             "total_candles": summary.get("total_candles"),
  194|             "state_distribution": summary.get("state_distribution"),
  195|         },
  196|     }
  197|     print(
  198|         f"[{arm_id}] {elapsed:.1f}s retest={structure.get('n_retest')} "
  199|         f"trades={summary.get('approved_trades')} "
  200|         f"avgRR={summary.get('avg_rr_net')} "
  201|         f"disp={structure.get('n_displacement')} exp={structure.get('n_expansion')}",
  202|         flush=True,
  203|     )
  204|     return rec

### scripts.analysis.crt_guard_ablation_6m:count_structure  (scripts/analysis/crt_guard_ablation_6m.py:52-85)
   52| def count_structure(events_path: Path) -> dict:
   53|     n = Counter()
   54|     filter_reasons = Counter()
   55|     for line in events_path.read_text(encoding="utf-8").splitlines():
   56|         if not line.strip():
   57|             continue
   58|         e = json.loads(line)
   59|         ev = e.get("event") or e.get("kind")
   60|         if ev == "STATE_TRANSITION":
   61|             to = e.get("state_to")
   62|             fr = e.get("state_from")
   63|             if fr == "RANGE" and to == "SWEEP":
   64|                 n["n_sweep"] += 1
   65|             if fr == "SWEEP" and to == "DISPLACEMENT":
   66|                 n["n_displacement"] += 1
   67|             if to == "EXPANSION":
   68|                 n["n_expansion"] += 1
   69|             if to == "RETEST":
   70|                 n["n_retest"] += 1
   71|             if to == "EXECUTION":
   72|                 n["n_execution"] += 1
   73|             if fr == "SHADOW_PENDING" and to == "EXPANSION":
   74|                 n["n_shadow_expansion"] += 1
   75|             if fr == "SWEEP" and to == "EXPANSION":
   76|                 n["n_sweep_direct_expansion"] += 1
   77|             if fr == "DISPLACEMENT" and to == "EXPANSION":
   78|                 n["n_disp_to_expansion"] += 1
   79|         if ev == "FILTER_REJECTED":
   80|             n["n_filter_rejected"] += 1
   81|             filter_reasons[str(e.get("reason"))] += 1
   82|         if ev == "TRADE_OPENED":
   83|             n["n_trade_opened"] += 1
   84|     n["filter_reasons"] = dict(filter_reasons)
   85|     return dict(n)

### scripts.analysis.crt_guard_ablation_6m:deltas  (scripts/analysis/crt_guard_ablation_6m.py:207-235)
  207| def deltas(baseline: dict, arm: dict) -> dict:
  208|     b_t = baseline["throughput"]
  209|     a_t = arm["throughput"]
  210|     b_e = baseline["expectancy"]
  211|     a_e = arm["expectancy"]
  212|     b_s = baseline["structure"]
  213|     a_s = arm["structure"]
  214| 
  215|     def d(key, src_b, src_a):
  216|         vb, va = src_b.get(key), src_a.get(key)
  217|         if vb is None or va is None:
  218|             return None
  219|         try:
  220|             return va - vb
  221|         except TypeError:
  222|             return None
  223| 
  224|     return {
  225|         "delta_n_retest": d("n_retest", b_t, a_t),
  226|         "delta_n_execution": d("n_execution", b_t, a_t),
  227|         "delta_approved_trades": d("approved_trades", b_t, a_t),
  228|         "delta_n_displacement": d("n_displacement", b_s, a_s),
  229|         "delta_n_expansion": d("n_expansion", b_s, a_s),
  230|         "delta_n_sweep": d("n_sweep", b_s, a_s),
  231|         "delta_avg_rr_net": d("avg_rr_net", b_e, a_e),
  232|         "delta_total_pnl_rr_net": d("total_pnl_rr_net", b_e, a_e),
  233|         "delta_win_rate": d("win_rate", b_e, a_e),
  234|         "delta_filter_rejected": d("n_filter_rejected", b_t, a_t),
  235|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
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


============================== PACKET D-0051 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0051 (tier D) - root scripts.analysis.crt_guard_ablation_run:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_arm -> count_structure -> deltas
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_guard_ablation_run:main  (scripts/analysis/crt_guard_ablation_run.py:224-398)
  224| def main() -> int:
  225|     ap = argparse.ArgumentParser(description=__doc__)
  226|     ap.add_argument("--csv", type=Path, required=True)
  227|     ap.add_argument("--instrument", required=True)
  228|     ap.add_argument("--label", required=True, help="dataset label for reports")
  229|     ap.add_argument("--out-dir", type=Path, required=True)
  230|     ap.add_argument(
  231|         "--regime-note",
  232|         default="",
  233|         help="human note: trend/range/instrument characterization",
  234|     )
  235|     args = ap.parse_args()
  236| 
  237|     csv = args.csv if args.csv.is_absolute() else ROOT / args.csv
  238|     out_dir = args.out_dir if args.out_dir.is_absolute() else ROOT / args.out_dir
  239|     if not csv.is_file():
  240|         raise SystemExit(f"missing csv: {csv}")
  241|     out_dir.mkdir(parents=True, exist_ok=True)
  242|     os.environ["BACKTEST_ENGINE_GATE"] = "0"
  243| 
  244|     print(
  245|         f"label={args.label} csv={csv.name} instrument={args.instrument} "
  246|         f"active={get_active_version()} gate=0",
  247|         flush=True,
  248|     )
  249| 
  250|     results = []
  251|     t_all = time.perf_counter()
  252|     for arm_id, desc, ov in ABLATIONS:
  253|         results.append(
  254|             run_arm(
  255|                 arm_id=arm_id,
  256|                 description=desc,
  257|                 overrides=ov,
  258|                 csv=csv,
  259|                 instrument=args.instrument,
  260|                 out_dir=out_dir,
  261|             )
  262|         )
  263|     total_elapsed = time.perf_counter() - t_all
  264| 
  265|     baseline = next(r for r in results if r["arm_id"] == "baseline")
  266|     for r in results:
  267|         r["delta_vs_baseline"] = (
  268|             None if r["arm_id"] == "baseline" else deltas(baseline, r)
  269|         )
  270| 
  271|     ablations = [r for r in results if r["arm_id"] != "baseline"]
  272|     by_retest = sorted(
  273|         ablations,
  274|         key=lambda r: (r["delta_vs_baseline"]["delta_n_retest"] or 0),
  275|         reverse=True,
  276|     )
  277|     by_trades = sorted(
  278|         ablations,
  279|         key=lambda r: (r["delta_vs_baseline"]["delta_approved_trades"] or 0),
  280|         reverse=True,
  281|     )
  282|     by_pnl = sorted(
  283|         ablations,
  284|         key=lambda r: (r["delta_vs_baseline"]["delta_total_pnl_rr_net"] or 0),
  285|         reverse=True,
  286|     )
  287|     by_disp = sorted(
  288|         ablations,
  289|         key=lambda r: (r["delta_vs_baseline"]["delta_n_displacement"] or 0),
  290|         reverse=True,
  291|     )
  292| 
  293|     report = {
  294|         "scope": (
  295|             "Identical single-predicate ablation protocol as XAUUSD 6m baseline. "
  296|             "Production unchanged."
  297|         ),
  298|         "authority": "DESCRIPTIVE_ONLY_NOT_PROMOTION",
  299|         "label": args.label,
  300|         "regime_note": args.regime_note,
  301|         "window": {
  302|             "csv": csv.relative_to(ROOT).as_posix()
  303|             if csv.is_relative_to(ROOT)
  304|             else str(csv),
  305|             "instrument": args.instrument,
  306|             "gate": "BACKTEST_ENGINE_GATE=0",
  307|             "active_version": get_active_version(),
  308|         },
  309|         "protocol_id": "CRT_GUARD_ABLATION_V1",
  310|         "arms_spec": [
  311|             {"arm_id": a, "description": d, "overrides": o} for a, d, o in ABLATIONS
  312|         ],
  313|         "total_elapsed_s": round(total_elapsed, 2),
  314|         "baseline": baseline,
  315|         "arms": results,
  316|         "ranking": {
  317|             "by_delta_n_displacement": [
  318|                 {
  319|                     "arm_id": r["arm_id"],
  320|                     "delta_n_displacement": r["delta_vs_baseline"][
  321|                         "delta_n_displacement"
  322|                     ],
  323|                 }
  324|                 for r in by_disp
  325|             ],
  326|             "by_delta_retest": [
  327|                 {
  328|                     "arm_id": r["arm_id"],
  329|                     "delta_n_retest": r["delta_vs_baseline"]["delta_n_retest"],
  330|                 }
  331|                 for r in by_retest
  332|             ],
  333|             "by_delta_trades": [
  334|                 {
  335|                     "arm_id": r["arm_id"],
  336|                     "delta_approved_trades": r["delta_vs_baseline"][
  337|                         "delta_approved_trades"
  338|                     ],
  339|                 }
  340|                 for r in by_trades
  341|             ],
  342|             "by_delta_total_pnl_rr": [
  343|                 {
  344|                     "arm_id": r["arm_id"],
  345|                     "delta_total_pnl_rr_net": r["delta_vs_baseline"][
  346|                         "delta_total_pnl_rr_net"
  347|                     ],
  348|                 }
  349|                 for r in by_pnl
  350|             ],
  351|         },
  352|     }
  353| 
  354|     out_json = out_dir / f"guard_ablation_{args.label}_report.json"
  355|     out_md = out_dir / f"guard_ablation_{args.label}_report.md"
  356|     out_json.write_text(
  357|         json.dumps(report, indent=2, ensure_ascii=True, default=str) + "\n",
  358|         encoding="utf-8",
  359|     )
  360| 
  361|     lines = [
  362|         f"# Guard Ablation — `{args.label}`",
  363|         "",
  364|         f"**Regime:** {args.regime_note or '(see label)'}",
  365|         f"**CSV:** `{csv.name}` · **Instrument:** `{args.instrument}`",
  366|         f"**Protocol:** CRT_GUARD_ABLATION_V1 · gate OFF · {get_active_version()}",
  367|         f"**Wall:** {total_elapsed:.1f}s · **Authority:** descriptive only",
  368|         "",
  369|         "| Arm | Δ disp | Δ exp | Δ retest | Δ trades | Δ ΣR | retest | trades | avgRR |",
  370|         "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
  371|     ]
  372|     for r in results:
  373|         t, e = r["throughput"], r["expectancy"]
  374|         if r["arm_id"] == "baseline":
  375|             lines.append(
  376|                 f"| **baseline** | — | — | — | — | — | {t['n_retest']} | "
  377|                 f"{t['approved_trades']} | {e['avg_rr_net']} |"
  378|             )
  379|         else:
  380|             d = r["delta_vs_baseline"]
  381|             lines.append(
  382|                 f"| `{r['arm_id']}` | {d['delta_n_displacement']} | "
  383|                 f"{d['delta_n_expansion']} | {d['delta_n_retest']} | "
  384|                 f"{d['delta_approved_trades']} | {d['delta_total_pnl_rr_net']} | "
  385|                 f"{t['n_retest']} | {t['approved_trades']} | {e['avg_rr_net']} |"
  386|             )
  387|     lines += ["", "## Rank by Δ displacement", ""]
  388|     for item in report["ranking"]["by_delta_n_displacement"]:
  389|         lines.append(
  390|             f"- `{item['arm_id']}`: Δ disp = **{item['delta_n_displacement']}**"
  391|         )
  392|     lines += ["", "## Rank by Δ retest", ""]
  393|     for item in report["ranking"]["by_delta_retest"]:
  394|         lines.append(f"- `{item['arm_id']}`: Δ retest = **{item['delta_n_retest']}**")
  395|     out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
  396|     print("Wrote", out_json, flush=True)
  397|     print("Wrote", out_md, flush=True)
  398|     return 0

### scripts.analysis.crt_guard_ablation_run:run_arm  (scripts/analysis/crt_guard_ablation_run.py:148-221)
  148| def run_arm(
  149|     *,
  150|     arm_id: str,
  151|     description: str,
  152|     overrides: dict,
  153|     csv: Path,
  154|     instrument: str,
  155|     out_dir: Path,
  156| ) -> dict:
  157|     os.environ["BACKTEST_ENGINE_GATE"] = "0"
  158|     base = load_prod_config_from_registry("v2_multi_2026_04", instrument)
  159|     crt_cfg = replace(base, **overrides) if overrides else base
  160|     bt_cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instrument, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  161|     bt_cfg.instrument = instrument
  162| 
  163|     arm_out = out_dir / arm_id
  164|     arm_out.mkdir(parents=True, exist_ok=True)
  165| 
  166|     loader = CandleLoader(str(csv), instrument)
  167|     candles = list(loader.stream())
  168|     runner = BacktestRunner(
  169|         bt_cfg,
  170|         csv_path=str(csv),
  171|         overrides={"ablation": arm_id, **{k: str(v) for k, v in overrides.items()}},
  172|     )
  173|     t0 = time.perf_counter()
  174|     runner.run(iter(candles), len(candles), str(arm_out))
  175|     elapsed = time.perf_counter() - t0
  176| 
  177|     runs = sorted(arm_out.glob("run_*"), key=lambda p: p.stat().st_mtime)
  178|     if not runs:
  179|         raise RuntimeError(f"no run dir for {arm_id}")
  180|     run_dir = runs[-1]
  181|     summary = json.loads(
  182|         (run_dir / f"{instrument}_summary.json").read_text(encoding="utf-8")
  183|     )
  184|     structure = count_structure(run_dir / f"{instrument}_events.jsonl")
  185| 
  186|     rec = {
  187|         "arm_id": arm_id,
  188|         "description": description,
  189|         "config_overrides": overrides,
  190|         "elapsed_s": round(elapsed, 2),
  191|         "run_dir": run_dir.relative_to(ROOT).as_posix(),
  192|         "structure": structure,
  193|         "throughput": {
  194|             "approved_trades": summary.get("approved_trades"),
  195|             "total_setups": summary.get("total_setups"),
  196|             "n_trade_opened": structure.get("n_trade_opened", 0),
  197|             "n_retest": structure.get("n_retest", 0),
  198|             "n_execution": structure.get("n_execution", 0),
  199|             "n_filter_rejected": structure.get("n_filter_rejected", 0),
  200|         },
  201|         "expectancy": {
  202|             "avg_rr_net": summary.get("avg_rr_net"),
  203|             "total_pnl_rr_net": summary.get("total_pnl_rr_net"),
  204|             "win_rate": summary.get("win_rate"),
  205|             "max_drawdown_pct": summary.get("max_drawdown_pct"),
  206|             "tp1_hits": summary.get("tp1_hits"),
  207|             "tp2_hits": summary.get("tp2_hits"),
  208|             "authority": "DESCRIPTIVE_ONLY_NOT_PROMOTION",
  209|         },
  210|         "summary_snapshot": {
  211|             "total_candles": summary.get("total_candles"),
  212|             "state_distribution": summary.get("state_distribution"),
  213|         },
  214|     }
  215|     print(
  216|         f"[{arm_id}] {elapsed:.1f}s retest={structure.get('n_retest')} "
  217|         f"trades={summary.get('approved_trades')} avgRR={summary.get('avg_rr_net')} "
  218|         f"disp={structure.get('n_displacement')} exp={structure.get('n_expansion')}",
  219|         flush=True,
  220|     )
  221|     return rec

### scripts.analysis.crt_guard_ablation_run:count_structure  (scripts/analysis/crt_guard_ablation_run.py:87-118)
   87| def count_structure(events_path: Path) -> dict:
   88|     n: Counter = Counter()
   89|     filter_reasons: Counter = Counter()
   90|     for line in events_path.read_text(encoding="utf-8").splitlines():
   91|         if not line.strip():
   92|             continue
   93|         e = json.loads(line)
   94|         ev = e.get("event") or e.get("kind")
   95|         if ev == "STATE_TRANSITION":
   96|             to, fr = e.get("state_to"), e.get("state_from")
   97|             if fr == "RANGE" and to == "SWEEP":
   98|                 n["n_sweep"] += 1
   99|             if fr == "SWEEP" and to == "DISPLACEMENT":
  100|                 n["n_displacement"] += 1
  101|             if to == "EXPANSION":
  102|                 n["n_expansion"] += 1
  103|             if to == "RETEST":
  104|                 n["n_retest"] += 1
  105|             if to == "EXECUTION":
  106|                 n["n_execution"] += 1
  107|             if fr == "SHADOW_PENDING" and to == "EXPANSION":
  108|                 n["n_shadow_expansion"] += 1
  109|             if fr == "DISPLACEMENT" and to == "EXPANSION":
  110|                 n["n_disp_to_expansion"] += 1
  111|         if ev == "FILTER_REJECTED":
  112|             n["n_filter_rejected"] += 1
  113|             filter_reasons[str(e.get("reason"))] += 1
  114|         if ev == "TRADE_OPENED":
  115|             n["n_trade_opened"] += 1
  116|     out = dict(n)
  117|     out["filter_reasons"] = dict(filter_reasons)
  118|     return out

### scripts.analysis.crt_guard_ablation_run:deltas  (scripts/analysis/crt_guard_ablation_run.py:121-145)
  121| def deltas(baseline: dict, arm: dict) -> dict:
  122|     def d(key, src_b, src_a):
  123|         vb, va = src_b.get(key), src_a.get(key)
  124|         if vb is None or va is None:
  125|             return None
  126|         try:
  127|             return va - vb
  128|         except TypeError:
  129|             return None
  130| 
  131|     b_t, a_t = baseline["throughput"], arm["throughput"]
  132|     b_e, a_e = baseline["expectancy"], arm["expectancy"]
  133|     b_s, a_s = baseline["structure"], arm["structure"]
  134|     return {
  135|         "delta_n_retest": d("n_retest", b_t, a_t),
  136|         "delta_n_execution": d("n_execution", b_t, a_t),
  137|         "delta_approved_trades": d("approved_trades", b_t, a_t),
  138|         "delta_n_displacement": d("n_displacement", b_s, a_s),
  139|         "delta_n_expansion": d("n_expansion", b_s, a_s),
  140|         "delta_n_sweep": d("n_sweep", b_s, a_s),
  141|         "delta_avg_rr_net": d("avg_rr_net", b_e, a_e),
  142|         "delta_total_pnl_rr_net": d("total_pnl_rr_net", b_e, a_e),
  143|         "delta_win_rate": d("win_rate", b_e, a_e),
  144|         "delta_filter_rejected": d("n_filter_rejected", b_t, a_t),
  145|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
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


============================== PACKET D-0053 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0053 (tier D) - root scripts.analysis.crt_predicate_failure_census_6m:EdgeCensus.to_dict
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EdgeCensus.to_dict -> main [i] -> _edge_key
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_predicate_failure_census_6m:main  (scripts/analysis/crt_predicate_failure_census_6m.py:76-421)
   76| def main() -> int:
   77|     if not CSV.is_file():
   78|         raise SystemExit(f"missing CSV: {CSV}")
   79| 
   80|     crt_cfg = load_prod_config_from_registry("v2_multi_2026_04", INSTRUMENT)
   81|     bt_cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=INSTRUMENT, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   82|     bt_cfg.instrument = INSTRUMENT
   83| 
   84|     loader = CandleLoader(str(CSV), INSTRUMENT)
   85|     candles = list(loader.stream())
   86|     total = len(candles)
   87| 
   88|     engine = CRTEngine.from_production(crt_cfg)
   89|     hooks = CRTBaselineTraceHooks()
   90|     hooks.enabled = True
   91|     # Permanent attach: process_candle sets sm.trace_hooks = baseline_trace when enabled
   92|     engine.baseline_trace = hooks
   93| 
   94|     htf = HTFBuilder(bt_cfg.htf_candles_per_range, INSTRUMENT)
   95|     warmup = bt_cfg.warmup_candles
   96| 
   97|     edges: dict[str, EdgeCensus] = {
   98|         "SWEEP->DISPLACEMENT": EdgeCensus("SWEEP", "DISPLACEMENT"),
   99|         "DISPLACEMENT->EXPANSION": EdgeCensus("DISPLACEMENT", "EXPANSION"),
  100|         "EXPANSION->RETEST": EdgeCensus("EXPANSION", "RETEST"),
  101|         "SWEEP->EXPANSION": EdgeCensus("SWEEP", "EXPANSION"),
  102|     }
  103|     # catch-all for other from→candidate pairs seen in guards
  104|     other_edges: dict[str, EdgeCensus] = {}
  105| 
  106|     state_bars = Counter()
  107|     transitions = Counter()
  108|     actions = Counter()
  109| 
  110|     # Also count structural outcomes without hooks (state change)
  111|     structural_pass = Counter()
  112| 
  113|     t0 = time.perf_counter()
  114|     initialised = False
  115|     warmup_done = False
  116|     candle_idx = 0
  117| 
  118|     # session helper — same as backtest (string label for range init)
  119|     def session_label(ts) -> str:
  120|         # minimal: use OFF_SESSION-safe path via engine config windows if available
  121|         try:
  122|             from runtime.backtest_v2 import BacktestRunner
  123| 
  124|             # use a tiny runner only for _session method if needed
  125|         except Exception:
  126|             pass
  127|         # Fallback matching CRT: resolve from crt_cfg.session_windows if present
  128|         hour = ts.hour if hasattr(ts, "hour") else pd_hour(ts)
  129|         # Prefer CRT engine's own session if exposed; else simple label for range init
  130|         return "LONDON" if 8 <= hour < 16 else ("ASIA" if hour < 8 else "NEWYORK")
  131| 
  132|     def pd_hour(ts):
  133|         import pandas as pd
  134| 
  135|         return pd.Timestamp(ts).hour
  136| 
  137|     # Use same session resolution as backtest if possible
  138|     from runtime.backtest_v2 import BacktestRunner
  139| 
  140|     runner_for_session = BacktestRunner(bt_cfg, csv_path=str(CSV))
  141| 
  142|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  143|     _bar_frame = BarFeatureFrame.from_candles(candles)
  144|     for candle in candles:
  145|         candle_idx += 1
  146|         htf.push(candle)
  147| 
  148|         if not warmup_done:
  149|             if candle_idx < warmup:
  150|                 continue
  151|             warmup_done = True
  152| 
  153|         if not initialised:
  154|             seeds = htf.seed_candles()
  155|             if seeds:
  156|                 lab = runner_for_session._session(candle.timestamp)
  157|                 engine.initialise_range(seeds, htf.current_htf_id, lab)
  158|                 initialised = True
  159|             continue
  160| 
  161|         state_before = engine.state.current_state.name
  162|         state_bars[state_before] += 1
  163| 
  164|         # reset hook bar buffer; process_candle will reset again when enabled
  165|         hooks.reset_bar()
  166|         hooks.enabled = True
  167|         engine.baseline_trace = hooks
  168| 
  169|         result = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  170|         state_after = engine.state.current_state.name
  171|         action = result.get("action", "NONE")
  172|         actions[action] += 1
  173| 
  174|         if state_before != state_after:
  175|             transitions[f"{state_before}->{state_after}"] += 1
  176|             structural_pass[f"{state_before}->{state_after}"] += 1
  177| 
  178|         # Classify guards for primary edges
  179|         guards = list(hooks.guards)
  180|         # Group by candidate edge
  181|         by_edge: dict[str, list] = defaultdict(list)
  182|         for g in guards:
  183|             ek = _edge_key(g.from_state, g.candidate_to_state)
  184|             by_edge[ek].append(g)
  185| 
  186|         for ek, glist in by_edge.items():
  187|             if ek in edges:
  188|                 cen = edges[ek]
  189|             else:
  190|                 if ek not in other_edges:
  191|                     fr, to = ek.split("->", 1)
  192|                     other_edges[ek] = EdgeCensus(fr, to)
  193|                 cen = other_edges[ek]
  194| 
  195|             # An "attempt" for primary edges = we were in from_state and the try_* ran.
  196|             # Detect via presence of any guard for that edge OR structural from_state match.
  197|             # Prefer: if any guard for edge, count one attempt this bar.
  198|             if not glist:
  199|                 continue
  200|             cen.attempts += 1
  201| 
  202|             # Pass if any guard result True with PASS id or state changed to target
  203|             passed = state_before == cen.from_state and state_after == cen.to_state
  204|             # also G_*_PASS guard
  205|             pass_g = [g for g in glist if g.result is True]
  206|             fail_g = [g for g in glist if g.result is False]
  207| 
  208|             if passed or (pass_g and not fail_g):
  209|                 cen.passes += 1
  210|                 for g in pass_g:
  211|                     cen.pass_guard_ids[g.guard_id] = cen.pass_guard_ids.get(g.guard_id, 0) + 1
  212|             elif fail_g:
  213|                 cen.fails += 1
  214|                 # short-circuit: first fail in evaluation_order
  215|                 fail_g_sorted = sorted(fail_g, key=lambda x: x.evaluation_order)
  216|                 first = fail_g_sorted[0]
  217|                 reason = first.failure_reason or first.guard_name or first.guard_id
  218|                 cen.failure_reasons[reason] = cen.failure_reasons.get(reason, 0) + 1
  219|                 cen.first_fail_guard[first.guard_id] = (
  220|                     cen.first_fail_guard.get(first.guard_id, 0) + 1
  221|                 )
  222|                 # store up to 3 examples per reason
  223|                 ex = cen.fail_examples.setdefault(reason, [])
  224|                 if len(ex) < 3:
  225|                     ex.append(
  226|                         {
  227|                             "candle_index": candle_idx,
  228|                             "timestamp": str(getattr(candle, "timestamp", "")),
  229|                             "guard_id": first.guard_id,
  230|                             "guard_name": first.guard_name,
  231|                             "operator": first.operator,
  232|                             "operands": [
  233|                                 {
  234|                                     "name": getattr(o, "name", None),
  235|                                     "value": getattr(o, "runtime_value", None),
  236|                                 }
  237|                                 for o in (first.operands or [])
  238|                             ],
  239|                             "thresholds": [
  240|                                 {
  241|                                     "name": getattr(t, "name", None),
  242|                                     "value": getattr(t, "runtime_value", None),
  243|                                     "config_key": getattr(t, "config_key", None),
  244|                                 }
  245|                                 for t in (first.thresholds or [])
  246|                             ],
  247|                         }
  248|                     )
  249|             else:
  250|                 # guards present but neither clear pass nor fail — rare
  251|                 cen.fails += 1
  252|                 cen.failure_reasons["unknown_no_result"] = (
  253|                     cen.failure_reasons.get("unknown_no_result", 0) + 1
  254|                 )
  255| 
  256|         # Attempt accounting for bars in SWEEP/EXPANSION/DISPLACEMENT even if
  257|         # no guard fired (shouldn't happen for try_* paths):
  258|         if state_before == "SWEEP" and "SWEEP->DISPLACEMENT" not in by_edge:
  259|             # shadow path may skip to EXPANSION without DISPLACEMENT guards
  260|             if state_after == "EXPANSION":
  261|                 edges["SWEEP->EXPANSION"].attempts += 1
  262|                 edges["SWEEP->EXPANSION"].passes += 1
  263|             elif state_after == "SWEEP":
  264|                 # try_sweep_to_displacement returned False without guards? count as attempt miss
  265|                 pass
  266| 
  267|         if candle_idx % 3000 == 0:
  268|             print(
  269|                 f"  progress {candle_idx}/{total} state={state_after} "
  270|                 f"SWEEP→DISP attempts={edges['SWEEP->DISPLACEMENT'].attempts}",
  271|                 flush=True,
  272|             )
  273| 
  274|     elapsed = time.perf_counter() - t0
  275| 
  276|     # Reconcile: for primary edges, attempts while in from_state may exceed
  277|     # guard-tagged attempts if hooks missed. Report both.
  278|     # Prefer structural: bars_in_from_state for attempt denominator alternative
  279|     report = {
  280|         "scope": "READ_ONLY predicate failure census — 6-month RB1 XAUUSD",
  281|         "active_version": get_active_version(),
  282|         "csv": str(CSV.relative_to(ROOT)).replace("\\", "/"),
  283|         "csv_rows": total,
  284|         "instrument": INSTRUMENT,
  285|         "elapsed_s": round(elapsed, 2),
  286|         "warmup_candles": warmup,
  287|         "config_thresholds": {
  288|             "atr_min_displacement": crt_cfg.atr_min_displacement,
  289|             "body_ratio_min": crt_cfg.body_ratio_min,
  290|             "atr_multiplier_min": crt_cfg.atr_multiplier_min,
  291|             "max_sweep_age_candles": crt_cfg.max_sweep_age_candles,
  292|             "expansion_atr_min_distance": crt_cfg.expansion_atr_min_distance,
  293|             "retest_min_depth_atr_fraction": crt_cfg.retest_min_depth_atr_fraction,
  294|             "retest_depth_max": crt_cfg.retest_depth_max,
  295|             "retest_atr_depth_fraction": crt_cfg.retest_atr_depth_fraction,
  296|             "max_displacement_strength": crt_cfg.max_displacement_strength,
  297|         },
  298|         "state_bar_counts": dict(state_bars.most_common()),
  299|         "observed_transitions": dict(transitions.most_common()),
  300|         "actions": dict(actions.most_common(30)),
  301|         "edges": {k: v.to_dict() for k, v in edges.items()},
  302|         "other_guard_edges": {k: v.to_dict() for k, v in other_edges.items()},
  303|         "method": (
  304|             "CRTEngine.process_candle replay with CRTBaselineTraceHooks.enabled; "
  305|             "each failed guard short-circuit failure_reason is counted once per attempt "
  306|             "(first fail by evaluation_order). Pass = state transition to target or "
  307|             "PASS guard without fails."
  308|         ),
  309|     }
  310| 
  311|     # Consistency check vs known 6m funnel
  312|     report["consistency_check"] = {
  313|         "expected_retest_approx": 9,
  314|         "observed_EXPANSION_to_RETEST_passes": edges["EXPANSION->RETEST"].passes,
  315|         "observed_SWEEP_to_DISPLACEMENT_passes": edges["SWEEP->DISPLACEMENT"].passes,
  316|         "structural_SWEEP_to_DISPLACEMENT": transitions.get("SWEEP->DISPLACEMENT", 0),
  317|         "structural_EXPANSION_to_RETEST": transitions.get("EXPANSION->RETEST", 0),
  318|     }
  319| 
  320|     OUT_DIR.mkdir(parents=True, exist_ok=True)
  321|     OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=True, default=str) + "\n", encoding="utf-8")
  322| 
  323|     # Markdown
  324|     lines = [
  325|         "# Predicate Failure Census — XAUUSD 6-month RB1",
  326|         "",
  327|         "**Read-only.** Replay of `CRTEngine` with guard hooks; no production changes.",
  328|         "",
  329|         f"- CSV: `{CSV.name}` ({total} rows)",
  330|         f"- Config: `{get_active_version()}`",
  331|         f"- Wall time: {elapsed:.1f}s",
  332|         "",
  333|         "## Method",
  334|         "",
  335|         report["method"],
  336|         "",
  337|         "## Config thresholds",
  338|         "",
  339|         "| Key | Value |",
  340|         "|---|---:|",
  341|     ]
  342|     for k, v in report["config_thresholds"].items():
  343|         lines.append(f"| `{k}` | {v} |")
  344|     lines += ["", "## Primary edges", ""]
  345| 
  346|     for name in (
  347|         "SWEEP->DISPLACEMENT",
  348|         "DISPLACEMENT->EXPANSION",
  349|         "EXPANSION->RETEST",
  350|         "SWEEP->EXPANSION",
  351|     ):
  352|         e = edges[name].to_dict()
  353|         lines += [
  354|             f"### {name}",
  355|             "",
  356|             f"| Metric | Value |",
  357|             f"|---|---:|",
  358|             f"| Attempts | {e['attempts']} |",
  359|             f"| Passes | {e['passes']} |",
  360|             f"| Fails | {e['fails']} |",
  361|             f"| Pass rate | {e['pass_rate']} |",
  362|             f"| Fail rate | {e['fail_rate']} |",
  363|             "",
  364|             "**Failure reasons (first short-circuit):**",
  365|             "",
  366|             "| Reason | Count | Share of fails |",
  367|             "|---|---:|---:|",
  368|         ]
  369|         fails = e["fails"] or 1
  370|         for reason, cnt in sorted(
  371|             e["failure_reasons"].items(), key=lambda x: -x[1]
  372|         ):
  373|             lines.append(f"| `{reason}` | {cnt} | {cnt/fails:.1%} |")
  374|         if not e["failure_reasons"]:
  375|             lines.append("| *(none)* | 0 | — |")
  376|         lines += [
  377|             "",
  378|             "**First-fail guard_id:**",
  379|             "",
  380|             "| guard_id | Count |",
  381|             "|---|---:|",
  382|         ]
  383|         for gid, cnt in sorted(e["first_fail_guard"].items(), key=lambda x: -x[1]):
  384|             lines.append(f"| `{gid}` | {cnt} |")
  385|         if not e["first_fail_guard"]:
  386|             lines.append("| *(none)* | 0 |")
  387|         lines.append("")
  388| 
  389|     lines += [
  390|         "## Observed state transitions (structural)",
  391|         "",
  392|         "| Transition | Count |",
  393|         "|---|---:|",
  394|     ]
  395|     for k, v in transitions.most_common():
  396|         lines.append(f"| `{k}` | {v} |")
  397|     lines += [
  398|         "",
  399|         "## Consistency vs 6m funnel",
  400|         "",
  401|         "```json",
  402|         json.dumps(report["consistency_check"], indent=2),
  403|         "```",
  404|         "",
  405|         f"Full JSON: `{OUT_JSON.relative_to(ROOT).as_posix()}`",
  406|         "",
  407|     ]
  408|     OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
  409| 
  410|     print("=== CENSUS DONE ===", flush=True)
  411|     print(f"elapsed {elapsed:.1f}s", flush=True)
  412|     for name, e in edges.items():
  413|         d = e.to_dict()
  414|         print(
  415|             f"{name}: attempts={d['attempts']} pass={d['passes']} "
  416|             f"fail={d['fails']} reasons={d['failure_reasons']}",
  417|             flush=True,
  418|         )
  419|     print("Wrote", OUT_JSON, flush=True)
  420|     print("Wrote", OUT_MD, flush=True)
  421|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.crt_baseline_trace:CRTBaselineTraceHooks.__init__  src/runtime/crt_baseline_trace.py:91  `def __init__(self) -> None:`
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- features.bar_feature_frame:BarFeatureFrame.from_candles  src/features/bar_feature_frame.py:80  `def from_candles(cls, candles) -> "BarFeatureFrame":`  - Build the frame from the SAME candle sequence a caller feeds the engine (scripts that
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).
TRIVIAL (omitted, <= 4 lines): EdgeCensus.to_dict, _edge_key

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?._session[2], ?.from_prod_config[33], ?.from_production[2], ?.push[6], ?.reset_bar[2], ?.stream[2]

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

