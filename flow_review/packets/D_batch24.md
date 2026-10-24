EPIC-86 TIER D batch 24 (wave D1): 8 flows, ~1404 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0120 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0120 (tier D) - root scripts.analysis.layer_trace.h2b_synthetic_injection:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _shim_get_prod_section
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.layer_trace.h2b_synthetic_injection:main  (scripts/analysis/layer_trace/h2b_synthetic_injection.py:79-184)
   79| def main() -> int:
   80|     ap = argparse.ArgumentParser(description=__doc__)
   81|     ap.add_argument("--csv", default=str(REPO_ROOT / "data" / "mt5" / "XAUUSD_M15.csv"))
   82|     ap.add_argument("--instrument", default="XAUUSD")
   83|     ap.add_argument("--output", default="results")
   84|     args = ap.parse_args()
   85| 
   86|     if not Path(args.csv).exists():
   87|         print(f"H2B: ABORT — corpus not found at {args.csv}", file=sys.stderr)
   88|         return 2
   89| 
   90|     import config_layer.production_config as prod_cfg
   91|     from core.engine_runner import EngineRunner
   92| 
   93|     real_get_prod_section = _shim_get_prod_section()
   94|     real_run = EngineRunner.run
   95|     call_count = {"n": 0}
   96| 
   97|     def _always_raise(self, *a, **k):
   98|         call_count["n"] += 1
   99|         raise RuntimeError(_INJECTED_MESSAGE)
  100| 
  101|     out_dir = REPO_ROOT / "results" / "layer_trace_h2b"
  102|     out_dir.mkdir(parents=True, exist_ok=True)
  103|     trace_path = out_dir / f"{args.instrument}_layer_trace.jsonl"
  104|     if trace_path.exists():
  105|         trace_path.unlink()
  106| 
  107|     try:
  108|         EngineRunner.run = _always_raise
  109|         import runtime.backtest_v2 as bt2
  110| 
  111|         argv_backup = sys.argv[:]
  112|         sys.argv = ["backtest_v2.py", "--csv", args.csv, "--instrument", args.instrument, "--output", args.output]
  113|         try:
  114|             bt2.main()
  115|         finally:
  116|             sys.argv = argv_backup
  117|     finally:
  118|         EngineRunner.run = real_run  # NEVER leave the class patched
  119|         prod_cfg.get_prod_section = real_get_prod_section
  120| 
  121|     if not trace_path.exists():
  122|         print(f"H2B: INCONCLUSIVE — no layer_trace output at {trace_path}", file=sys.stderr)
  123|         return 3
  124| 
  125|     rows = [json.loads(l) for l in trace_path.read_text(encoding="utf-8").splitlines()]
  126|     l5_rows = [r for r in rows if r["layer"] == "L5"]
  127|     l5_status_counts = Counter(r["status"] for r in l5_rows)
  128|     exception_rows = [r for r in l5_rows if r["status"] == "EXCEPTION"]
  129|     l8_trace_ids = {r["trace_id"] for r in rows if r["layer"] == "L8"}
  130| 
  131|     # Check 2: no rejected-trade reason contains "engine_runner:" anywhere in this run's real
  132|     # output (the events stream the rest of the system actually consumes, not layer_trace).
  133|     result_dirs = sorted((REPO_ROOT / args.output).glob(f"run_*_{args.instrument}"), key=lambda p: p.stat().st_mtime)
  134|     events_path = result_dirs[-1] / f"{args.instrument}_events.jsonl" if result_dirs else None
  135|     engine_runner_rejects_in_real_output = 0
  136|     if events_path and events_path.exists():
  137|         for line in events_path.read_text(encoding="utf-8").splitlines():
  138|             try:
  139|                 ev = json.loads(line)
  140|             except json.JSONDecodeError:
  141|                 continue
  142|             reason = str(ev.get("reason") or ev.get("detail") or "")
  143|             if "engine_runner:" in reason:
  144|                 engine_runner_rejects_in_real_output += 1
  145| 
  146|     mechanism_confirmed = (
  147|         call_count["n"] > 0
  148|         and len(exception_rows) == call_count["n"]
  149|         and l5_status_counts.get("PASS", 0) == 0
  150|         and l5_status_counts.get("REJECT", 0) == 0
  151|         and engine_runner_rejects_in_real_output == 0
  152|     )
  153| 
  154|     verdict = {
  155|         "hypothesis": "H2B_synthetic_injection",
  156|         "measured_at_utc": datetime.now(timezone.utc).isoformat(),
  157|         "instrument": args.instrument,
  158|         "trace_path": str(trace_path),
  159|         "engine_runner_run_call_count": call_count["n"],
  160|         "l5_status_counts": dict(l5_status_counts),
  161|         "l8_trade_opened_count": len(l8_trace_ids),
  162|         "events_path_checked": str(events_path) if events_path else None,
  163|         "engine_runner_rejects_found_in_real_output": engine_runner_rejects_in_real_output,
  164|         "result": "MECHANISM_CONFIRMED" if mechanism_confirmed else "MECHANISM_NOT_CONFIRMED_REVIEW_NEEDED",
  165|         "interpretation": (
  166|             "Every EngineRunner.run() call this run made raised (by injection); layer_trace "
  167|             "recorded EXCEPTION for all of them (never PASS/REJECT); and zero rejections in the "
  168|             "real events stream cite 'engine_runner:' — the trade(s) that reached this gate "
  169|             "survived the always-failing gate exactly as the source read predicted."
  170|             if mechanism_confirmed else
  171|             "One or more checks did not match the predicted fail-soft behaviour — see the raw "
  172|             "counts above; do not assume the mechanism without reviewing why."
  173|         ),
  174|     }
  175| 
  176|     out_path = REPO_ROOT / "results" / f"h2b_synthetic_injection_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
  177|     out_path.write_text(json.dumps(verdict, indent=2), encoding="utf-8")
  178| 
  179|     print(f"H2B result: {verdict['result']}")
  180|     print(f"  EngineRunner.run() calls (all injected to raise): {call_count['n']}")
  181|     print(f"  L5 status counts: {dict(l5_status_counts)}")
  182|     print(f"  'engine_runner:' rejects found in real events stream: {engine_runner_rejects_in_real_output}")
  183|     print(f"  -> {out_path}")
  184|     return 0 if mechanism_confirmed else 1

### scripts.analysis.layer_trace.h2b_synthetic_injection:_shim_get_prod_section  (scripts/analysis/layer_trace/h2b_synthetic_injection.py:65-76)
   65| def _shim_get_prod_section():
   66|     import config_layer.production_config as prod_cfg
   67| 
   68|     real = prod_cfg.get_prod_section
   69| 
   70|     def _patched(name, version=None):
   71|         if name == "layer_trace":
   72|             return dict(_LAYER_TRACE_SECTION)
   73|         return real(name, version=version)
   74| 
   75|     prod_cfg.get_prod_section = _patched
   76|     return real
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:main  src/runtime/backtest_v2.py:4802  `def main():`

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


============================== PACKET D-0121 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0121 (tier D) - root scripts.analysis.layer_trace.h3_crt_htf_decision_grid:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _run_fresh
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.layer_trace.h3_crt_htf_decision_grid:main  (scripts/analysis/layer_trace/h3_crt_htf_decision_grid.py:94-169)
   94| def main() -> int:
   95|     ap = argparse.ArgumentParser(description=__doc__)
   96|     ap.add_argument("--csv", default=str(REPO_ROOT / "data" / "mt5" / "XAUUSD_M15.csv"))
   97|     ap.add_argument("--instrument", default="XAUUSD")
   98|     ap.add_argument("--output", default="results")
   99|     ap.add_argument("--reuse", default=str(REPO_ROOT / "results" / "layer_trace_h2" / "XAUUSD_layer_trace.jsonl"))
  100|     args = ap.parse_args()
  101| 
  102|     reuse_path = Path(args.reuse)
  103|     if reuse_path.exists():
  104|         trace_path = reuse_path
  105|         print(f"H3: reusing existing layer_trace output at {trace_path}")
  106|     else:
  107|         if not Path(args.csv).exists():
  108|             print(f"H3: ABORT — corpus not found at {args.csv}", file=sys.stderr)
  109|             return 2
  110|         trace_path = _run_fresh(args.csv, args.instrument, args.output)
  111| 
  112|     if not trace_path.exists():
  113|         print(f"H3: INCONCLUSIVE — no layer_trace output at {trace_path}", file=sys.stderr)
  114|         return 3
  115| 
  116|     rows = [json.loads(l) for l in trace_path.read_text(encoding="utf-8").splitlines()]
  117|     by_trace_layer: dict = defaultdict(dict)
  118|     for r in rows:
  119|         by_trace_layer[r["trace_id"]][r["layer"]] = r
  120| 
  121|     decision_trace_ids = [tid for tid, layers in by_trace_layer.items() if "L8" in layers]
  122| 
  123|     grid: Counter = Counter()
  124|     unresolved = []
  125|     for tid in decision_trace_ids:
  126|         layers = by_trace_layer[tid]
  127|         crt_state = layers.get("L3", {}).get("output_hash")
  128|         l4_note = layers.get("L4", {}).get("note") or ""
  129|         m = _HTF_STATE_RE.search(l4_note)
  130|         htf_state = m.group(1) if m else ("NO_PARENT_FEED" if "parent_crt.enabled=false" in l4_note else "UNKNOWN")
  131|         if crt_state is None:
  132|             unresolved.append(tid)
  133|             continue
  134|         grid[(crt_state, htf_state)] += 1
  135| 
  136|     total_decisions = len(decision_trace_ids)
  137|     insufficient_power = total_decisions < _MIN_CELL_SAMPLES
  138| 
  139|     verdict = {
  140|         "hypothesis": "H3",
  141|         "measured_at_utc": datetime.now(timezone.utc).isoformat(),
  142|         "trace_path": str(trace_path),
  143|         "total_decisions_n": total_decisions,
  144|         "min_cell_samples_floor": _MIN_CELL_SAMPLES,
  145|         "grid": {f"{crt}|{htf}": n for (crt, htf), n in grid.items()},
  146|         "unresolved_decisions": unresolved,
  147|         "result": "INSUFFICIENT_POWER" if insufficient_power else "MEASURED_SEE_GRID",
  148|         "interpretation": (
  149|             f"Only {total_decisions} decision(s) on this corpus, below the "
  150|             f"min_cell_samples={_MIN_CELL_SAMPLES} floor this repo's own pre-registrations use "
  151|             "(F-030/F-043). This does NOT confirm or falsify a CRT<->HTF interaction — it is a "
  152|             "descriptive grid at n too small to say anything about the joint distribution. Per "
  153|             "plan §8, CRT->HTF wiring stays unbuilt regardless of this result; a real H3 answer "
  154|             "needs either a multi-instrument/multi-year pooled decision set, or a much longer "
  155|             "single-instrument corpus, before min_cell_samples is reachable."
  156|             if insufficient_power else
  157|             "n clears the floor — see grid for the cross-tab."
  158|         ),
  159|     }
  160| 
  161|     out_path = REPO_ROOT / "results" / f"h3_crt_htf_decision_grid_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
  162|     out_path.parent.mkdir(parents=True, exist_ok=True)
  163|     out_path.write_text(json.dumps(verdict, indent=2), encoding="utf-8")
  164| 
  165|     print(f"H3 result: {verdict['result']}")
  166|     print(f"  total decisions (n): {total_decisions} (floor: {_MIN_CELL_SAMPLES})")
  167|     print(f"  grid: {dict(grid)}")
  168|     print(f"  -> {out_path}")
  169|     return 0

### scripts.analysis.layer_trace.h3_crt_htf_decision_grid:_run_fresh  (scripts/analysis/layer_trace/h3_crt_htf_decision_grid.py:64-91)
   64| def _run_fresh(csv: str, instrument: str, output: str) -> Path:
   65|     import config_layer.production_config as prod_cfg
   66| 
   67|     real = prod_cfg.get_prod_section
   68| 
   69|     def _patched(name, version=None):
   70|         if name == "layer_trace":
   71|             return dict(_LAYER_TRACE_SECTION)
   72|         return real(name, version=version)
   73| 
   74|     prod_cfg.get_prod_section = _patched
   75|     out_dir = REPO_ROOT / "results" / "layer_trace_h3"
   76|     out_dir.mkdir(parents=True, exist_ok=True)
   77|     trace_path = out_dir / f"{instrument}_layer_trace.jsonl"
   78|     if trace_path.exists():
   79|         trace_path.unlink()
   80|     try:
   81|         import runtime.backtest_v2 as bt2
   82| 
   83|         argv_backup = sys.argv[:]
   84|         sys.argv = ["backtest_v2.py", "--csv", csv, "--instrument", instrument, "--output", output]
   85|         try:
   86|             bt2.main()
   87|         finally:
   88|             sys.argv = argv_backup
   89|     finally:
   90|         prod_cfg.get_prod_section = real
   91|     return trace_path
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:main  src/runtime/backtest_v2.py:4802  `def main():`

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


============================== PACKET D-0125 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0125 (tier D) - root scripts.analysis.layer_trace.h7_config_message_drift:main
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
### scripts.analysis.layer_trace.h7_config_message_drift:main  (scripts/analysis/layer_trace/h7_config_message_drift.py:40-82)
   40| def main() -> int:
   41|     hook_path = SRC / "runtime" / "live_engine_hook.py"
   42|     text = hook_path.read_text(encoding="utf-8")
   43| 
   44|     stale_mentions = [
   45|         (i + 1, line.strip())
   46|         for i, line in enumerate(text.splitlines())
   47|         if "v1_multi_2026_03" in line
   48|     ]
   49| 
   50|     uses_active_version_resolver = bool(
   51|         re.search(r"get_prod_metadata\s*\(", text) or re.search(r"\bPROD_VERSION\b", text)
   52|     )
   53|     imports_active_version_resolver = "from config_layer.production_config import" in text
   54| 
   55|     active_version_path = REPO_ROOT / "configs" / "production" / "ACTIVE_VERSION"
   56|     active_version = active_version_path.read_text(encoding="utf-8").strip() if active_version_path.exists() else None
   57| 
   58|     drift_confirmed = bool(stale_mentions) and active_version != "v1_multi_2026_03"
   59| 
   60|     verdict = {
   61|         "hypothesis": "H7",
   62|         "measured_at_utc": datetime.now(timezone.utc).isoformat(),
   63|         "file": "src/runtime/live_engine_hook.py",
   64|         "stale_filename_mention_count": len(stale_mentions),
   65|         "stale_filename_mentions": stale_mentions,
   66|         "uses_active_version_resolver": uses_active_version_resolver,
   67|         "imports_from_production_config": imports_active_version_resolver,
   68|         "active_version_file_contents": active_version,
   69|         "result": "CONFIRMED_STALE_CONFIG_MESSAGE" if drift_confirmed else "FALSIFIED",
   70|     }
   71| 
   72|     out_path = REPO_ROOT / "results" / f"h7_config_message_drift_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
   73|     out_path.parent.mkdir(parents=True, exist_ok=True)
   74|     out_path.write_text(json.dumps(verdict, indent=2), encoding="utf-8")
   75| 
   76|     print(f"H7 result: {verdict['result']}")
   77|     print(f"  stale 'v1_multi_2026_03.json' mentions: {len(stale_mentions)}")
   78|     for ln, txt in stale_mentions[:10]:
   79|         print(f"    L{ln}: {txt[:100]}")
   80|     print(f"  actual ACTIVE_VERSION: {active_version!r}")
   81|     print(f"  -> {out_path}")
   82|     return 0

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


============================== PACKET D-0127 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0127 (tier D) - root scripts.analysis.legacy_feature_fingerprint:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_fingerprint -> _file_sha
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.legacy_feature_fingerprint:main  (scripts/analysis/legacy_feature_fingerprint.py:112-150)
  112| def main() -> int:
  113|     ap = argparse.ArgumentParser()
  114|     ap.add_argument("--check", action="store_true", help="Compare to stored fingerprint")
  115|     ap.add_argument("--write", action="store_true", help="Write/overwrite fingerprint file")
  116|     args = ap.parse_args()
  117|     fp = build_fingerprint()
  118|     if args.check:
  119|         if not OUT.is_file():
  120|             print(f"missing {OUT}")
  121|             return 1
  122|         stored = json.loads(OUT.read_text(encoding="utf-8"))
  123|         keys = [
  124|             "joint_float32_sha256",
  125|             "rows_after_finalize",
  126|             "n_features",
  127|             "feature_order",
  128|             "per_column_float32_sha256",
  129|         ]
  130|         ok = True
  131|         for k in keys:
  132|             a = fp["output"][k] if k != "joint_float32_sha256" else fp["output"]["joint_float32_sha256"]
  133|             if k == "joint_float32_sha256":
  134|                 a = fp["output"]["joint_float32_sha256"]
  135|                 b = stored["output"]["joint_float32_sha256"]
  136|             else:
  137|                 a = fp["output"][k]
  138|                 b = stored["output"][k]
  139|             if a != b:
  140|                 print(f"MISMATCH {k}")
  141|                 ok = False
  142|         if fp["output"]["joint_float32_sha256"] != stored["output"]["joint_float32_sha256"]:
  143|             ok = False
  144|         print("CHECK", "PASS" if ok else "FAIL", fp["output"]["joint_float32_sha256"][:16])
  145|         return 0 if ok else 1
  146|     if args.write or not OUT.is_file():
  147|         OUT.write_text(json.dumps(fp, indent=2) + "\n", encoding="utf-8")
  148|         print(f"wrote {OUT}")
  149|     print(fp["output"]["joint_float32_sha256"], fp["output"]["rows_after_finalize"])
  150|     return 0

### scripts.analysis.legacy_feature_fingerprint:build_fingerprint  (scripts/analysis/legacy_feature_fingerprint.py:50-109)
   50| def build_fingerprint() -> dict:
   51|     require_phase1_frozen_candidate(repo_root=ROOT)
   52|     for k in ("TRUST_SWING_CAUSAL", "TRUST_VOLREGIME_CAUSAL"):
   53|         os.environ.pop(k, None)
   54| 
   55|     path = ROOT / PHASE1_PHYSICAL_PATH
   56|     df = pd.read_csv(path)
   57|     df.columns = [c.strip().lower() for c in df.columns]
   58|     pipe = FeaturePipeline(df)
   59|     enriched, vectors = pipe.run()
   60|     mat = enriched[list(CANONICAL_FEATURES)].astype(np.float32).to_numpy()
   61|     joint = hashlib.sha256(mat.tobytes(order="C")).hexdigest()
   62|     col_hashes = {
   63|         name: hashlib.sha256(mat[:, i].tobytes(order="C")).hexdigest()
   64|         for i, name in enumerate(CANONICAL_FEATURES)
   65|     }
   66|     ts = pd.to_datetime(enriched["timestamp"])
   67|     impl_paths = [
   68|         "src/features/feature_pipeline.py",
   69|         "src/features/candle_math.py",
   70|         "src/features/derived_math.py",
   71|         "src/features/feature_schema.py",
   72|         "configs/formulas/market_ontology.yaml",
   73|     ]
   74|     impl = {
   75|         p: {"sha256": _file_sha(ROOT / p), "size_bytes": (ROOT / p).stat().st_size}
   76|         for p in impl_paths
   77|     }
   78|     return {
   79|         "_doc": "LEGACY feature-output fingerprint on frozen XAUUSD. Not VALIDATED/APPROVED.",
   80|         "fingerprint_id": "LEGACY_FEATURE_OUTPUT_FP_XAUUSD_2026_07_10",
   81|         "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
   82|         "corpus": {
   83|             "path": PHASE1_PHYSICAL_PATH.as_posix(),
   84|             "sha256": PHASE1_SHA256,
   85|             "rows_input": PHASE1_ROWS,
   86|             "status": PHASE1_STATUS,
   87|         },
   88|         "pipeline": {
   89|             "class": "FeaturePipeline.run",
   90|             "env_flags_at_run": {
   91|                 "TRUST_SWING_CAUSAL": "",
   92|                 "TRUST_VOLREGIME_CAUSAL": "",
   93|             },
   94|             "swing_window": SWING_WINDOW,
   95|         },
   96|         "output": {
   97|             "rows_after_finalize": int(len(enriched)),
   98|             "vector_rows": int(len(vectors)),
   99|             "first_timestamp": str(ts.iloc[0]),
  100|             "last_timestamp": str(ts.iloc[-1]),
  101|             "feature_order": list(CANONICAL_FEATURES),
  102|             "n_features": len(CANONICAL_FEATURES),
  103|             "joint_float32_sha256": joint,
  104|             "per_column_float32_sha256": col_hashes,
  105|         },
  106|         "implementation_hashes": impl,
  107|         "schema_hash_md5": SCHEMA_HASH,
  108|         "feature_order_hash": FEATURE_ORDER_HASH,
  109|     }

### scripts.analysis.legacy_feature_fingerprint:_file_sha  (scripts/analysis/legacy_feature_fingerprint.py:42-47)
   42| def _file_sha(p: Path) -> str:
   43|     h = hashlib.sha256()
   44|     with open(p, "rb") as f:
   45|         for c in iter(lambda: f.read(1 << 20), b""):
   46|             h.update(c)
   47|     return h.hexdigest()
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:require_phase1_frozen_candidate  src/data_ingestion/xauusd_phase1_candidate.py:179  `def require_phase1_frozen_candidate(`  - Load + verify; return binding. Fail closed on any drift.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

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


============================== PACKET D-0131 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0131 (tier D) - root scripts.analysis.model_evidence_survey:main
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
### scripts.analysis.model_evidence_survey:main  (scripts/analysis/model_evidence_survey.py:32-152)
   32| def main() -> int:
   33|     ap = argparse.ArgumentParser(description=__doc__)
   34|     ap.add_argument("--csv", required=True)
   35|     ap.add_argument("--instrument", default=None,
   36|                     help="defaults to the CSV stem's leading symbol (e.g. XAUUSD from XAUUSD_M15)")
   37|     ap.add_argument("--out", default=None, help="optional JSON dump of the survey")
   38|     args = ap.parse_args()
   39| 
   40|     csv_path = Path(args.csv)
   41|     instr = args.instrument or csv_path.stem.split("_")[0].upper()
   42| 
   43|     from config_layer.production_config import PROD_VERSION
   44|     from runtime.backtest_v2 import (
   45|         BacktestConfig, BacktestRunner, CandleLoader, MultiInstrumentRunner,
   46|         load_prod_config_from_registry, _preflight_dataset, bt_log,
   47|     )
   48| 
   49|     crt_cfg = load_prod_config_from_registry(PROD_VERSION, instr)
   50|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=instr, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(instr, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   51|     cfg.instrument = instr
   52|     cfg.pip_size = MultiInstrumentRunner.INSTRUMENT_PIP.get(cfg.instrument, 0.0001)
   53|     if not _preflight_dataset(str(csv_path), cfg.instrument, bt_log):
   54|         print("dataset rejected by L3 pre-flight — aborting survey", file=sys.stderr)
   55|         return 1
   56| 
   57|     evidence_builder = ModelEvidenceBuilder()
   58| 
   59|     import core.collector as collector_mod
   60| 
   61|     sets: list = []
   62|     build_errors: Counter = Counter()
   63|     decisions: Counter = Counter()
   64|     reasons: Counter = Counter()
   65|     # Counted, never silently dropped: a zero result must be diagnosable. "no records at all"
   66|     # (run() never fired) and "records carrying no engines dict" are different facts.
   67|     seen_records = 0
   68|     records_without_engines = 0
   69| 
   70|     _orig_log = collector_mod.Collector.log
   71| 
   72|     def _capturing_log(self, record, *a, **kw):
   73|         nonlocal seen_records, records_without_engines
   74|         out = _orig_log(self, record, *a, **kw)
   75|         seen_records += 1
   76|         engines = (record or {}).get("engines")
   77|         if not engines:
   78|             records_without_engines += 1
   79|             return out
   80|         decisions[str((record or {}).get("decision", "?"))] += 1
   81|         reasons[str((record or {}).get("reason", "<none>"))] += 1
   82|         try:
   83|             sets.append(evidence_builder.build(engines))
   84|         except Exception as exc:                # contract violation is the finding, not a crash
   85|             build_errors[f"{type(exc).__name__}: {exc}"] += 1
   86|         return out
   87| 
   88|     collector_mod.Collector.log = _capturing_log
   89|     try:
   90|         loader = CandleLoader(str(csv_path), cfg.instrument)
   91|         runner = BacktestRunner(cfg, csv_path=str(csv_path))
   92|         runner.run(loader.stream(), loader.count(), "results")
   93|     finally:
   94|         collector_mod.Collector.log = _orig_log
   95| 
   96|     hashes = Counter(es.evidence_hash for es in sets)
   97|     x_bars = sum(1 for es in sets if es.x_markers)
   98| 
   99|     print("\n" + "=" * 72)
  100|     print(f"MODEL EVIDENCE SURVEY — {instr} — gate-ON")
  101|     print("=" * 72)
  102|     print(f"declared models   : {list(evidence_builder.models)}")
  103|     print(f"producers         : {list(evidence_builder.producers)} -> slots "
  104|           f"{list(evidence_builder.engine_keys)}")
  105|     print(f"collector records : {seen_records} "
  106|           f"({records_without_engines} carried no engines dict = run() did not score that bar)")
  107|     print(f"evidence sets     : {len(sets)}")
  108|     print(f"distinct hashes   : {len(hashes)}")
  109|     print(f"bars w/ X markers : {x_bars}")
  110|     print(f"decisions         : {dict(decisions)}")
  111|     print(f"reasons           : {dict(reasons)}")
  112|     if build_errors:
  113|         print("BUILD ERRORS (contract violations — the finding, not a crash):")
  114|         for msg, n in build_errors.most_common():
  115|             print(f"  {n:6d}  {msg}")
  116| 
  117|     if sets:
  118|         print("\nper-model observed range (min / mean / max of the declared output):")
  119|         for model_id in evidence_builder.producers:
  120|             vals = [es.evidence[model_id].value for es in sets
  121|                     if es.evidence[model_id].value is not None]
  122|             sem = evidence_builder.spec(model_id).output_semantic
  123|             if not vals:
  124|                 print(f"  {model_id:12s} {sem:28s} (no finite values)")
  125|                 continue
  126|             print(f"  {model_id:12s} {sem:28s} "
  127|                   f"{min(vals):+.4f} / {sum(vals)/len(vals):+.4f} / {max(vals):+.4f}   n={len(vals)}")
  128|         print(f"\nabsent (declared, non-producing): {list(sets[0].absent)}")
  129|         print("\nfirst evidence set:")
  130|         print(sets[0].describe())
  131| 
  132|     if args.out:
  133|         out = Path(args.out)
  134|         out.parent.mkdir(parents=True, exist_ok=True)
  135|         out.write_text(json.dumps({
  136|             "instrument": instr,
  137|             "csv": str(csv_path),
  138|             "declared_models": list(evidence_builder.models),
  139|             "producers": list(evidence_builder.producers),
  140|             "engine_keys": list(evidence_builder.engine_keys),
  141|             "collector_records": seen_records,
  142|             "records_without_engines": records_without_engines,
  143|             "evidence_sets": len(sets),
  144|             "distinct_hashes": len(hashes),
  145|             "x_marker_sets": x_bars,
  146|             "decisions": dict(decisions),
  147|             "reasons": dict(reasons),
  148|             "build_errors": dict(build_errors),
  149|             "top_hashes": hashes.most_common(10),
  150|         }, indent=2), encoding="utf-8")
  151|         print(f"\nwritten -> {out}")
  152|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:_preflight_dataset  src/runtime/backtest_v2.py:4541  `def _preflight_dataset(csv_path: str, instrument: str, log: logging.Logger) -> bool:`  - L2 pre-flight gate. Runs the whole-sequence integrity validator before a
- features.model_evidence:ModelEvidenceBuilder.__init__  src/features/model_evidence.py:376  `def __init__(self, document: dict | None = None):`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.build[9], ?.describe[9], ?.from_prod_config[33], ?.spec[3], ?.stream[2]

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


============================== PACKET D-0132 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0132 (tier D) - root scripts.analysis.module_census:main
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
### scripts.analysis.module_census:main  (scripts/analysis/module_census.py:38-106)
   38| def main(argv: Optional[list[str]] = None) -> int:
   39|     ap = argparse.ArgumentParser(
   40|         description="Module attribution census (observe + write-stubs + coverage)"
   41|     )
   42|     ap.add_argument("--repo-root", default=str(_ROOT), help="Repository root")
   43|     ap.add_argument("--write-stubs", metavar="PATH", help="Merge path-stable stubs JSONL")
   44|     ap.add_argument("--json", metavar="PATH", help="Write census summary JSON")
   45|     ap.add_argument(
   46|         "--coverage",
   47|         action="store_true",
   48|         help="Report ledger coverage vs disk (enumeration + attribution)",
   49|     )
   50|     ap.add_argument(
   51|         "--registry",
   52|         metavar="PATH",
   53|         help="Attribution ledger to check coverage against (default: the stubs file)",
   54|     )
   55|     ap.add_argument(
   56|         "--enforce",
   57|         action="store_true",
   58|         help="Exit non-zero if any module is unattributed (Phase 4 ratchet; warn-only otherwise)",
   59|     )
   60|     ap.add_argument(
   61|         "--timestamp",
   62|         default=DEFAULT_STUB_TS,
   63|         help="Pinned timestamp for NEW stub rows only",
   64|     )
   65|     args = ap.parse_args(argv)
   66| 
   67|     root = Path(args.repo_root).resolve()
   68|     discovered = discover_modules(root)
   69|     report = census_report(discovered)
   70|     print(json.dumps(report, indent=2))
   71| 
   72|     if args.write_stubs:
   73|         stubs = write_stubs(Path(args.write_stubs), discovered, timestamp=args.timestamp)
   74|         print(f"Wrote {len(stubs)} stub records → {args.write_stubs}", file=sys.stderr)
   75| 
   76|     rc = 0
   77|     if args.coverage:
   78|         reg_path = Path(args.registry) if args.registry else DEFAULT_STUBS_PATH
   79|         registry = ModuleAttributionRegistry(reg_path)
   80|         cov = registry.coverage_against_disk({f.path for f in discovered})
   81|         print(json.dumps({"coverage": cov, "registry": str(reg_path)}, indent=2))
   82|         if not cov["enumeration_ok"]:
   83|             print(
   84|                 f"ENUMERATION DRIFT: {len(cov['unregistered'])} unregistered, "
   85|                 f"{len(cov['missing_on_disk'])} missing on disk",
   86|                 file=sys.stderr,
   87|             )
   88|             rc = 1
   89|         if not cov["attribution_ok"]:
   90|             level = "FAIL" if args.enforce else "WARN"
   91|             print(
   92|                 f"{level}: {len(cov['unattributed'])} module(s) unattributed "
   93|                 f"({cov['attribution_pct']}% attributed)",
   94|                 file=sys.stderr,
   95|             )
   96|             if args.enforce:
   97|                 rc = 1
   98| 
   99|     if args.json:
  100|         outp = Path(args.json)
  101|         outp.parent.mkdir(parents=True, exist_ok=True)
  102|         payload = {**report, "modules": [asdict(f) for f in discovered]}
  103|         outp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  104|         print(f"Wrote census JSON → {args.json}", file=sys.stderr)
  105| 
  106|     return rc
STUBS (callees outside this flow - signature + first docstring line only)
- governance.module_census:discover_modules  src/governance/module_census.py:128  `def discover_modules(repo_root: Path | None = None) -> list[DiscoveredModule]:`  - Walk every ``src/**/*.py``. This set is the closure denominator.
- governance.module_census:census_report  src/governance/module_census.py:222  `def census_report(discovered: list[DiscoveredModule]) -> dict:`
- governance.module_census:write_stubs  src/governance/module_census.py:153  `def write_stubs(`  - Path-stable merge: MOD ids are never reassigned; max+1 only for genuinely new paths.
- governance.module_attribution:ModuleAttributionRegistry.__init__  src/governance/module_attribution.py:140  `def __init__(self, path: "Path | str | None" = None) -> None:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.coverage_against_disk[2]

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


============================== PACKET D-0136 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0136 (tier D) - root scripts.analysis.p001_excursion_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> classify -> summarize -> _pct -> _tail_concentration -> episode_inventory -> _runs -> assert_tail_has_concentration
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.p001_excursion_probe:main  (scripts/analysis/p001_excursion_probe.py:398-558)
  398| def main() -> int:
  399|     ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  400|     ap.add_argument("--stream", default="logs/dual_construction_v2_envelope_safe/XAUUSD_crt_construction.jsonl")
  401|     ap.add_argument("--csv", default="data/mt5/XAUUSD_W2026-07-06-to-2026-08-07.csv")
  402|     ap.add_argument("--out", default="results/p001_excursion/p001_excursion_probe.json")
  403|     args = ap.parse_args()
  404| 
  405|     corpus = load_corpus(ROOT / args.csv)
  406|     live = load_live_rows(ROOT / args.stream)
  407|     joined, integrity = join_and_verify(live, corpus)
  408| 
  409|     print(f"corpus bars      : {len(corpus):,}")
  410|     print(f"envelope LIVE    : {len(live):,}")
  411|     print(f"joined           : {len(joined):,}  unmatched={integrity['unmatched']} "
  412|           f"ohlc_mismatches={integrity['ohlc_mismatches']}")
  413|     if integrity["ohlc_mismatches"]:
  414|         print("FATAL: stream OHLC disagrees with the corpus -- the join is wrong.")
  415|         return 1
  416| 
  417|     # Population counts BEFORE any excursion is computed (verification gate 3).
  418|     pops = ["A_agree", "B_disagree", "C_engEXP_resNotEXP", "D_engEXP_resEXP",
  419|             "E_engEXP_all", "F_engNotEXP"]
  420|     counts = {p: 0 for p in pops}
  421|     for j in joined:
  422|         for p, hit in classify(j["rec"]).items():
  423|             counts[p] += int(hit)
  424|     print("\npopulations (pre-excursion):")
  425|     for p in pops:
  426|         print(f"  {p:22s} {counts[p]:5d}")
  427| 
  428|     # Secondary cuts
  429|     resolver_cut, site_cut = {}, {}
  430| 
  431|     results: dict[str, dict] = {p: {} for p in pops}
  432|     for H in HORIZONS:
  433|         buckets: dict[str, list] = {p: [] for p in pops}
  434|         rc: dict[str, list] = {}
  435|         sc: dict[str, list] = {}
  436|         dropped = 0
  437|         for j in joined:
  438|             rec, bar = j["rec"], j["bar"]
  439|             atr = (rec.get("engine.live_context") or {}).get("live_atr")
  440|             if not atr:
  441|                 continue
  442|             e = excursion(corpus, bar["index"], float(atr), H)
  443|             if e is None:
  444|                 dropped += 1
  445|                 continue
  446|             e["bar_index"] = bar["index"]
  447|             flags = classify(rec)
  448|             for p, hit in flags.items():
  449|                 if hit:
  450|                     buckets[p].append(e)
  451|             if flags["C_engEXP_resNotEXP"]:
  452|                 rc.setdefault(str(rec.get("ontology_state")), []).append(e)
  453|                 sc.setdefault(str(rec.get("resolver.projected_site")), []).append(e)
  454|         for p in pops:
  455|             results[p][f"H{H}"] = summarize(buckets[p], H, len(joined))
  456|             results[p][f"H{H}"]["dropped_truncated"] = dropped
  457|         resolver_cut[f"H{H}"] = {k: summarize(v, H, len(joined)) for k, v in sorted(rc.items())}
  458|         site_cut[f"H{H}"] = {k: summarize(v, H, len(joined)) for k, v in sorted(sc.items())}
  459| 
  460|     artifact = {
  461|         "probe_id": "P-001",
  462|         "claim_class": "DESCRIPTIVE_ONLY",
  463|         "economic_claims_allowed": False,
  464|         "authority": "none",
  465|         "generated_utc": datetime.now(timezone.utc).isoformat(),
  466|         "window": args.csv,
  467|         "stream": args.stream,
  468|         "window_note": (
  469|             "Single ~1-month XAUUSD M15 window (2,300 bars). Independent blocks ~= bars/H, so "
  470|             "H40 and H80 are structurally underpowered here; every cell carries its own count."
  471|         ),
  472|         "selection_note": (
  473|             "Population C is selected BECAUSE the engine already took an ATR-extension into "
  474|             "EXPANSION. Forward asymmetry is therefore partly mechanical continuation of a move "
  475|             "already underway (F-030/F-043 REGIME_REDUNDANT shape): real, and fully explicable "
  476|             "by something that is not skill."
  477|         ),
  478|         "direction_limitation": (
  479|             "SCOPE-CORRECTED. In the POOLED populations below (A/B/C/D/E/F) up_exc/down_exc "
  480|             "remain absolute -- above/below entry, not normalized to any expansion's own side "
  481|             "-- so no pooled up>down reading may be called 'the expansion continued'. This "
  482|             "window drifts +3.8% (4181->4341), which loads the same axis. "
  483|             "RESOLVED AT EPISODE LEVEL: the v2.0.0 envelope's engine.transitions field carries "
  484|             "the entry transition, whose reason declares the side, and the entry candle's sign "
  485|             "is the gate's own structural condition (try_displacement_to_expansion requires "
  486|             "close>open for LONG, close<open for SHORT). The two agree 4/4 here, so the "
  487|             "per-episode favourable/adverse figures ARE direction-normalized and may be read as "
  488|             "'did the declared continuation continue'."
  489|         ),
  490|         "episode_limitation": (
  491|             "Population C is 4 contiguous runs and population D is a SINGLE run (the last 75 "
  492|             "bars of the window), so these are 4 and 1 market episodes observed many times, not "
  493|             "598 and 75 independent bars. D was designed as the confound control separating "
  494|             "'engine is expanding' from 'the two disagree'; on this window it does not have the "
  495|             "sample to do that job, and at H=80 it is empty (truncated by corpus end)."
  496|         ),
  497|         "atr_basis": "engine.live_context.live_atr (PRICE UNITS) -- never the canonical close-relative atr (FM-041)",
  498|         "unit_note": "one row per BAR; up/down excursion fully describe it (no long/short duplication)",
  499|         "kernel": "research.measurement.forward_walk with unreachable SL/TP, twin-certified to 1e-10",
  500|         "integrity": integrity,
  501|         "population_counts": counts,
  502|         "episode_inventory": episode_inventory(joined, corpus, horizon=20),
  503|         "populations": results,
  504|         "C_by_resolver_label": resolver_cut,
  505|         "C_by_projected_site": site_cut,
  506|     }
  507|     assert_no_claim_keys(artifact)
  508|     assert_tail_has_concentration(results)
  509| 
  510|     out = ROOT / args.out
  511|     out.parent.mkdir(parents=True, exist_ok=True)
  512|     out.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
  513| 
  514|     for H in HORIZONS:
  515|         print(f"\n=== H={H} bars ===")
  516|         print(f"{'population':24s} {'n':>5s} {'eps':>4s} {'blk':>4s} {'pow':>12s} "
  517|               f"{'up_med':>7s} {'dn_med':>7s} {'reach_med':>9s} {'p90':>7s} {'p95':>7s} "
  518|               f"{'gap%':>5s}")
  519|         for p in pops:
  520|             c = results[p][f"H{H}"]
  521|             gp = 100.0 * c["windows_spanning_gap"] / c["n_bars"] if c["n_bars"] else 0.0
  522|             print(f"{p:24s} {c['n_bars']:5d} {c['n_contiguous_runs']:4d} "
  523|                   f"{c['n_independent_blocks']:4d} {c['power']:>12s} "
  524|                   f"{c['up_median'] or 0:7.3f} {c['down_median'] or 0:7.3f} "
  525|                   f"{c['reach_median'] or 0:9.3f} {c['reach_p90'] or 0:7.3f} "
  526|                   f"{c['reach_p95'] or 0:7.3f} {gp:5.0f}")
  527| 
  528|     inv = artifact["episode_inventory"]
  529|     print(f"\n=== EPISODE INVENTORY (the unit is the episode, not the bar) ===")
  530|     print(f"engine EXPANSION: {inv['engine_expansion_bars']} bars in "
  531|           f"{inv['n_engine_expansion_episodes']} episodes | "
  532|           f"resolver EXPANSION: {inv['resolver_expansion_bars']} bars in "
  533|           f"{inv['n_resolver_expansion_episodes']} | "
  534|           f"resolver subset of engine: {inv['resolver_expansion_is_subset_of_engine']}")
  535|     for e in inv["episodes"]:
  536|         cens = " [RIGHT-CENSORED]" if e["right_censored"] else ""
  537|         lag = e["resolver_agreement_lag_bars"]
  538|         lag_s = f"{lag} bars ({lag * 0.25:.1f}h)" if lag is not None else "never agreed"
  539|         print(f"\n  {e['episode']}  {e['start_ts']} -> {e['end_ts']}{cens}")
  540|         print(f"     duration : {e['duration_bars']} bars ({e['duration_hours']}h)")
  541|         print(f"     price    : {e['price_open']} -> {e['price_close']} "
  542|               f"({e['price_move']:+.2f}, {e['move_in_atr_at_start']:+.2f} ATR)")
  543|         print(f"     resolver : {e['resolver_labels']}")
  544|         print(f"     agreed   : {e['resolver_agreed_expansion_bars']} bars, lag {lag_s}")
  545|         d = e.get("excursion_H20_up_minus_down")
  546|         if d is not None:
  547|             print(f"     exc H20  : up {e['excursion_H20_up_median']:.3f} / "
  548|                   f"dn {e['excursion_H20_down_median']:.3f}  ->  up-dn {d:+.3f}")
  549|         fa = e.get("excursion_H20_favourable_minus_adverse")
  550|         if fa is not None:
  551|             print(f"     side     : {e['declared_side'].upper()} (text==sign: "
  552|                   f"{e['side_agreement_text_vs_candle_sign']})  ->  "
  553|                   f"fav {e['excursion_H20_favourable_median']:.3f} / "
  554|                   f"adv {e['excursion_H20_adverse_median']:.3f}  ->  fav-adv {fa:+.3f}")
  555| 
  556|     print(f"\nartifact: {out}")
  557|     print("DESCRIPTIVE ONLY -- no significance, no economic claim, no finding id.")
  558|     return 0

### scripts.analysis.p001_excursion_probe:classify  (scripts/analysis/p001_excursion_probe.py:123-135)
  123| def classify(rec: dict) -> dict[str, bool]:
  124|     eng = rec.get("engine.crt_state")
  125|     onto = rec.get("ontology_state")
  126|     agree = rec.get("agree")
  127|     eng_exp = eng == "EXPANSION"
  128|     return {
  129|         "A_agree": agree is True,
  130|         "B_disagree": agree is False,
  131|         "C_engEXP_resNotEXP": eng_exp and onto != "EXPANSION",
  132|         "D_engEXP_resEXP": eng_exp and onto == "EXPANSION",
  133|         "E_engEXP_all": eng_exp,
  134|         "F_engNotEXP": not eng_exp,
  135|     }

### scripts.analysis.p001_excursion_probe:summarize  (scripts/analysis/p001_excursion_probe.py:173-209)
  173| def summarize(rows: list[dict], horizon: int, total_bars: int) -> dict:
  174|     up = [r["up"] for r in rows]
  175|     down = [r["down"] for r in rows]
  176|     reach = [max(r["up"], r["down"]) for r in rows]
  177|     asym = [abs(r["up"] - r["down"]) for r in rows]
  178|     bar_idx = [r["bar_index"] for r in rows]
  179|     n = len(rows)
  180|     blocks = n // horizon  # windows only stop overlapping once they are `horizon` bars apart
  181|     # How many distinct MARKET EPISODES the population is, not how many bars. A population of
  182|     # 598 bars that is 4 contiguous runs is 4 events observed 598 times, and this is a harder
  183|     # ceiling than the block arithmetic: blocks assume the bars are spread out, runs measure
  184|     # whether they actually are.
  185|     runs = 1 if n else 0
  186|     for a, b in zip(bar_idx, bar_idx[1:]):
  187|         if b - a > 1:
  188|             runs += 1
  189|     cell = {
  190|         "n_bars": n,
  191|         "n_contiguous_runs": runs,
  192|         "n_independent_blocks": blocks,
  193|         "power": "INSUFFICIENT" if min(blocks, runs) < 30 else "WEAK",
  194|         "windows_spanning_gap": sum(1 for r in rows if r["spans_gap"]),
  195|         "up_mean": round(st.mean(up), 4) if up else None,
  196|         "up_median": round(st.median(up), 4) if up else None,
  197|         "up_p75": round(_pct(up, 75), 4) if up else None,
  198|         "down_mean": round(st.mean(down), 4) if down else None,
  199|         "down_median": round(st.median(down), 4) if down else None,
  200|         "down_p75": round(_pct(down, 75), 4) if down else None,
  201|         "reach_mean": round(st.mean(reach), 4) if reach else None,
  202|         "reach_median": round(st.median(reach), 4) if reach else None,
  203|         "asymmetry_mean": round(st.mean(asym), 4) if asym else None,
  204|         "reach_p90": round(_pct(reach, 90), 4) if reach else None,
  205|         "reach_p95": round(_pct(reach, 95), 4) if reach else None,
  206|         "reach_max": round(max(reach), 4) if reach else None,
  207|     }
  208|     cell.update(_tail_concentration(reach, bar_idx))
  209|     return cell

### scripts.analysis.p001_excursion_probe:_pct  (scripts/analysis/p001_excursion_probe.py:139-145)
  139| def _pct(xs: list[float], p: float) -> Optional[float]:
  140|     if not xs:
  141|         return None
  142|     s = sorted(xs)
  143|     k = (len(s) - 1) * p / 100.0
  144|     lo, hi = int(k), min(int(k) + 1, len(s) - 1)
  145|     return s[lo] + (s[hi] - s[lo]) * (k - lo)

### scripts.analysis.p001_excursion_probe:_tail_concentration  (scripts/analysis/p001_excursion_probe.py:148-170)
  148| def _tail_concentration(reach: list[float], bar_idx: list[int]) -> dict:
  149|     """How many DISTINCT contiguous bar-runs supply the top decile.
  150| 
  151|     A p95 over 598 overlapping bars can be a single expansion episode. This is the number that
  152|     says so. Adjacent bars (index diff <= 1) collapse into one run.
  153|     """
  154|     if not reach:
  155|         return {"n_distinct_runs_in_top_decile": 0, "top_decile_share_from_largest_run": None}
  156|     k = max(1, len(reach) // 10)
  157|     top = sorted(zip(reach, bar_idx), key=lambda t: -t[0])[:k]
  158|     idxs = sorted(i for _, i in top)
  159|     runs, cur = [], [idxs[0]]
  160|     for a, b in zip(idxs, idxs[1:]):
  161|         if b - a <= 1:
  162|             cur.append(b)
  163|         else:
  164|             runs.append(cur)
  165|             cur = [b]
  166|     runs.append(cur)
  167|     return {
  168|         "n_distinct_runs_in_top_decile": len(runs),
  169|         "top_decile_share_from_largest_run": round(max(len(r) for r in runs) / len(idxs), 4),
  170|     }

### scripts.analysis.p001_excursion_probe:episode_inventory  (scripts/analysis/p001_excursion_probe.py:228-378)
  228| def episode_inventory(joined: list[dict], corpus: list[dict] | None = None,
  229|                       horizon: int = 20) -> dict:
  230|     """Segment the window into engine-EXPANSION EPISODES and describe each one.
  231| 
  232|     P-001's excursion cells found the binding limit is not horizon or barrier choice but
  233|     EPISODE COUNT: 598 C-bars collapse to a handful of engine-expansion events, so the bar is
  234|     the wrong unit of analysis for F-069 and the episode is the right one. This inventory is a
  235|     LISTING, not a statistic -- with this few episodes any cross-episode average would be a
  236|     number about four things.
  237| 
  238|     Note the segmentation is on ENGINE state only. The resolver's own EXPANSION occupancy is
  239|     reported as an overlay on those episodes, because on this window it is a strict subset.
  240|     """
  241|     recs = [j["rec"] for j in joined]
  242|     bars = [j["bar"] for j in joined]
  243|     n = len(recs)
  244| 
  245|     eng_idx = [i for i, r in enumerate(recs) if r.get("engine.crt_state") == "EXPANSION"]
  246|     res_idx = [i for i, r in enumerate(recs) if r.get("ontology_state") == "EXPANSION"]
  247|     eng_eps, res_eps = _runs(eng_idx), _runs(res_idx)
  248| 
  249|     episodes = []
  250|     for k, (a, b) in enumerate(eng_eps, start=1):
  251|         seg = recs[a: b + 1]
  252|         segbars = bars[a: b + 1]
  253|         labels: dict[str, int] = {}
  254|         sites: dict[str, int] = {}
  255|         for r in seg:
  256|             labels[str(r.get("ontology_state"))] = labels.get(str(r.get("ontology_state")), 0) + 1
  257|             s = str(r.get("resolver.projected_site"))
  258|             sites[s] = sites.get(s, 0) + 1
  259|         overlap = [i for i in res_idx if a <= i <= b]
  260|         atr0 = (recs[a].get("engine.live_context") or {}).get("live_atr")
  261| 
  262|         # The DECLARED SIDE of this expansion, established two independent ways so the
  263|         # direction-normalized numbers below do not rest on parsing English. (1) the engine's
  264|         # transition reason text, which is free-form and could drift; (2) the sign of the entry
  265|         # candle, which is structural -- try_displacement_to_expansion REQUIRES close>open for
  266|         # LONG and close<open for SHORT, so the candle sign IS the gate's own condition. They
  267|         # are cross-checked; a disagreement voids the side rather than silently picking one.
  268|         side_txt = side_num = None
  269|         for t in (recs[a].get("engine.transitions") or []):
  270|             if t.get("to") == "EXPANSION":
  271|                 rs = str(t.get("reason", ""))
  272|                 side_txt = "bullish" if "Bullish" in rs else ("bearish" if "Bearish" in rs else None)
  273|         fv0 = recs[a].get("resolver.feature_vector") or {}
  274|         if "open" in fv0 and "close" in fv0:
  275|             side_num = "bullish" if fv0["close"] > fv0["open"] else "bearish"
  276|         side = side_num if (side_txt is None or side_txt == side_num) else None
  277| 
  278|         # Per-episode excursion. This is the number that shows WHY the episode is the unit:
  279|         # pooling the engine-EXPANSION bars gives one sign, and the two substantial episodes
  280|         # disagree on it. An aggregate that reverses between its own two largest constituents
  281|         # is not describing a property of EXPANSION.
  282|         ep_up, ep_dn = [], []
  283|         if corpus is not None:
  284|             for j in joined[a: b + 1]:
  285|                 atr = (j["rec"].get("engine.live_context") or {}).get("live_atr")
  286|                 if not atr:
  287|                     continue
  288|                 ex = excursion(corpus, j["bar"]["index"], float(atr), horizon)
  289|                 if ex:
  290|                     ep_up.append(ex["up"])
  291|                     ep_dn.append(ex["down"])
  292|         hi = max(x["high"] for x in segbars)
  293|         lo = min(x["low"] for x in segbars)
  294|         move = segbars[-1]["close"] - segbars[0]["open"]
  295|         episodes.append({
  296|             "episode": f"E{k}",
  297|             "start_pos": a, "end_pos": b, "duration_bars": b - a + 1,
  298|             "duration_hours": round((b - a + 1) * 0.25, 2),
  299|             "start_ts": recs[a]["timestamp"], "end_ts": recs[b]["timestamp"],
  300|             "right_censored": b == n - 1,
  301|             "price_open": round(segbars[0]["open"], 2),
  302|             "price_close": round(segbars[-1]["close"], 2),
  303|             "price_move": round(move, 2),
  304|             "move_in_atr_at_start": round(move / atr0, 2) if atr0 else None,
  305|             "range_high": round(hi, 2), "range_low": round(lo, 2),
  306|             "resolver_labels": dict(sorted(labels.items(), key=lambda t: -t[1])),
  307|             "resolver_sites": dict(sorted(sites.items(), key=lambda t: -t[1])),
  308|             "resolver_agreed_expansion_bars": len(overlap),
  309|             "resolver_agreement_lag_bars": (min(overlap) - a) if overlap else None,
  310|             f"excursion_H{horizon}_n": len(ep_up),
  311|             f"excursion_H{horizon}_up_median": round(st.median(ep_up), 3) if ep_up else None,
  312|             f"excursion_H{horizon}_down_median": round(st.median(ep_dn), 3) if ep_dn else None,
  313|             f"excursion_H{horizon}_up_minus_down": (
  314|                 round(st.median(ep_up) - st.median(ep_dn), 3) if ep_up else None
  315|             ),
  316|             # DIRECTION-NORMALIZED: favourable = travel in the expansion's OWN declared side.
  317|             # This is the number that can actually be read as "did the continuation continue";
  318|             # the raw up/down above cannot, because a bearish expansion travelling correctly
  319|             # produces a large DOWN excursion.
  320|             "declared_side": side,
  321|             "side_agreement_text_vs_candle_sign": (
  322|                 None if side_txt is None else side_txt == side_num
  323|             ),
  324|             f"excursion_H{horizon}_favourable_median": (
  325|                 round(st.median(ep_up if side == "bullish" else ep_dn), 3)
  326|                 if (ep_up and side) else None
  327|             ),
  328|             f"excursion_H{horizon}_adverse_median": (
  329|                 round(st.median(ep_dn if side == "bullish" else ep_up), 3)
  330|                 if (ep_up and side) else None
  331|             ),
  332|             f"excursion_H{horizon}_favourable_minus_adverse": (
  333|                 round(st.median(ep_up if side == "bullish" else ep_dn)
  334|                       - st.median(ep_dn if side == "bullish" else ep_up), 3)
  335|                 if (ep_up and side) else None
  336|             ),
  337|         })
  338| 
  339|     # How the resolver actually REACHED expansion, per bar. Distinguishes "granted the label
  340|     # reluctantly on strong evidence" from "took a rare structural branch once and then dwelled".
  341|     onset = min(res_idx) if res_idx else None
  342|     route_sites: dict[str, int] = {}
  343|     for i in res_idx:
  344|         s = str(recs[i].get("resolver.projected_site"))
  345|         route_sites[s] = route_sites.get(s, 0) + 1
  346| 
  347|     return {
  348|         "unit_note": (
  349|             "The EPISODE is the unit, not the bar. Engine-EXPANSION bars on this window "
  350|             "collapse into a small number of events; per-bar n is those events resampled."
  351|         ),
  352|         "resolver_expansion_mechanism": {
  353|             "sites_on_resolver_expansion_bars": dict(sorted(route_sites.items(), key=lambda t: -t[1])),
  354|             "site_at_bar_before_onset": (
  355|                 str(recs[onset - 1].get("resolver.projected_site")) if onset else None
  356|             ),
  357|             "state_at_bar_before_onset": (
  358|                 str(recs[onset - 1].get("ontology_state")) if onset else None
  359|             ),
  360|             "note": (
  361|                 "Read this before concluding the resolver 'requires stronger evidence'. On this "
  362|                 "config the resolver has exactly ONE reachable route into EXPANSION: "
  363|                 "shadow_collapse_expansion. The continuous DISPLACEMENT->EXPANSION funnel is "
  364|                 "config-disabled (thresholds.continuous_disp_to_expansion=false) and the "
  365|                 "declarative when-block is skipped on entry by the htf_range guard "
  366|                 "(crt_state_resolver._resolve_from_features: EXPANSION is skipped unless the "
  367|                 "resolver is ALREADY in EXPANSION). So resolver-EXPANSION occupancy is one "
  368|                 "entry decision plus unconditional dwell (expansion_dwell_hold), not N "
  369|                 "independent grants of the label."
  370|             ),
  371|         },
  372|         "n_engine_expansion_episodes": len(eng_eps),
  373|         "n_resolver_expansion_episodes": len(res_eps),
  374|         "resolver_expansion_is_subset_of_engine": set(res_idx) <= set(eng_idx),
  375|         "engine_expansion_bars": len(eng_idx),
  376|         "resolver_expansion_bars": len(res_idx),
  377|         "episodes": episodes,
  378|     }

### scripts.analysis.p001_excursion_probe:_runs  (scripts/analysis/p001_excursion_probe.py:213-225)
  213| def _runs(idxs: list[int]) -> list[tuple[int, int]]:
  214|     """Maximal contiguous [start, end] runs over sorted positions."""
  215|     if not idxs:
  216|         return []
  217|     out, start, prev = [], idxs[0], idxs[0]
  218|     for i in idxs[1:]:
  219|         if i == prev + 1:
  220|             prev = i
  221|             continue
  222|         out.append((start, prev))
  223|         start = prev = i
  224|     out.append((start, prev))
  225|     return out

### scripts.analysis.p001_excursion_probe:assert_tail_has_concentration  (scripts/analysis/p001_excursion_probe.py:389-395)
  389| def assert_tail_has_concentration(obj: dict) -> None:
  390|     """No p90/p95 may ship without its concentration companion."""
  391|     for pop, horizons in obj.items():
  392|         for h, cell in horizons.items():
  393|             if cell.get("reach_p90") is not None or cell.get("reach_p95") is not None:
  394|                 if "n_distinct_runs_in_top_decile" not in cell:
  395|                     raise AssertionError(f"{pop}/{h}: tail emitted without concentration guard")
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.corpus:load_corpus  src/research/probes/corpus.py:10  `def load_corpus(source) -> list[dict]:`  - Probe bars from the authoritative corpus (CH-corpus-ssot, 2026-10-08): an AdmittedCorpus
- research.probes.corpus:load_live_rows  src/research/probes/corpus.py:26  `def load_live_rows(path: Path) -> list[dict]:`
- research.probes.corpus:join_and_verify  src/research/probes/corpus.py:36  `def join_and_verify(live: list[dict], corpus: list[dict]) -> tuple[list[dict], dict]:`  - Join envelope rows to corpus bars BY TIMESTAMP and verify the OHLC agrees.
- research.probes.excursion:excursion  src/research/probes/excursion.py:21  `def excursion(corpus: list[dict], i: int, atr: float, horizon: int) -> Optional[dict]:`  - Uncapped (up, down) excursion in ATR units over bars i+1 .. i+horizon.
- research.probes.governance:assert_no_claim_keys  src/research/probes/governance.py:9  `def assert_no_claim_keys(obj: Any, path: str = "") -> None:`  - A number that does not exist cannot be quoted. Enforce that mechanically.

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


============================== PACKET D-0140 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0140 (tier D) - root scripts.analysis.p3b_gate_expired_counterfactual_rr:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_expired_episodes -> load_integrity_events_for_candidates -> compute_atr -> simulate_exit -> build_markdown_report
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.p3b_gate_expired_counterfactual_rr:main  (scripts/analysis/p3b_gate_expired_counterfactual_rr.py:217-502)
  217| def main() -> None:
  218|     parser = argparse.ArgumentParser(
  219|         description="Phase 3b promotion gate: expired_counterfactual_rr simulation"
  220|     )
  221|     parser.add_argument(
  222|         "--telemetry", required=True,
  223|         help="Phase 3b BNBUSDT_M15_crt_telemetry.jsonl path",
  224|     )
  225|     parser.add_argument(
  226|         "--data", required=True,
  227|         help="BNBUSDT_M15.csv path (timestamp,open,high,low,close,volume)",
  228|     )
  229|     parser.add_argument(
  230|         "--integrity-log", required=True,
  231|         help="logs/integrity_events.jsonl path",
  232|     )
  233|     parser.add_argument(
  234|         "--trades", default=None,
  235|         help="Phase 3b trades CSV for actual baseline comparison",
  236|     )
  237|     parser.add_argument("--scan-window", type=int, default=200,
  238|                         help="Candles to scan forward from expiry for retest (default 200)")
  239|     parser.add_argument("--exit-window", type=int, default=100,
  240|                         help="Max candles to scan for SL/TP hit (default 100)")
  241|     parser.add_argument("--sl-mult", type=float, default=1.0,
  242|                         help="ATR14 multiplier for SL distance (default 1.0 = legacy_sl_atr_mult)")
  243|     parser.add_argument("--rr-target", type=float, default=1.5,
  244|                         help="RR target for TP (default 1.5 = min_rr_ratio from config)")
  245|     parser.add_argument("--output", default=None,
  246|                         help="Write markdown report to this path")
  247|     parser.add_argument("--dry-run", action="store_true",
  248|                         help="List episodes only, no simulation")
  249|     args = parser.parse_args()
  250| 
  251|     # ── 1. Load telemetry episodes ──────────────────────────────────────────
  252|     episodes = load_expired_episodes(Path(args.telemetry))
  253|     print(f"\n[TELEMETRY] {len(episodes)} expired episodes found (ended_by=expired)")
  254|     if not episodes:
  255|         print("ERROR: No expired episodes found. Check telemetry file path.")
  256|         sys.exit(1)
  257| 
  258|     if args.dry_run:
  259|         print(f"\n{'episode_start':>14}  {'episode_end':>11}  {'shadow':>7}  "
  260|               f"{'ceiling':>9}  {'duration':>8}")
  261|         print("-" * 60)
  262|         for ep in episodes:
  263|             print(f"{ep['episode_start_idx']:>14}  {ep['episode_end_idx']:>11}  "
  264|                   f"{str(ep.get('shadow_used', '?')):>7}  "
  265|                   f"{ep.get('ceiling_at_max', 0.0):>9.4f}  "
  266|                   f"{ep['duration_candles']:>8}")
  267|         return
  268| 
  269|     # ── 2. Load integrity events ─────────────────────────────────────────────
  270|     candidate_ids = {f"CAND-{ep['episode_start_idx']}" for ep in episodes}
  271|     integrity_events = load_integrity_events_for_candidates(
  272|         Path(args.integrity_log), candidate_ids
  273|     )
  274|     print(f"[INTEGRITY] {len(integrity_events)} matching EXPANSION_EXPIRED events found")
  275| 
  276|     # ── 3. Load M15 CSV ──────────────────────────────────────────────────────
  277|     candles = pd.read_csv(args.data, parse_dates=["timestamp"])
  278|     candles["ATR14"] = compute_atr(candles, period=14)
  279|     print(f"[M15 CSV]   {len(candles)} candles  |  ATR14 computed")
  280| 
  281|     # ── 4. Actual trades baseline ─────────────────────────────────────────────
  282|     actual_mean_rr: Optional[float] = None
  283|     n_actual_trades = 0
  284|     if args.trades:
  285|         trades_df = pd.read_csv(args.trades)
  286|         if "pnl_rr_net" in trades_df.columns:
  287|             actual_mean_rr  = trades_df["pnl_rr_net"].mean()
  288|             n_actual_trades = len(trades_df)
  289|             print(f"[TRADES]    n={n_actual_trades}  mean_rr={actual_mean_rr:+.4f}")
  290| 
  291|     # ── 5. Simulate each expired candidate ───────────────────────────────────
  292|     results: list[dict] = []
  293| 
  294|     for ep in episodes:
  295|         start_idx = ep["episode_start_idx"]
  296|         end_idx   = ep["episode_end_idx"]
  297|         ceiling   = ep.get("ceiling_at_max", 0.0)
  298|         shadow    = ep.get("shadow_used", False)
  299|         cid       = f"CAND-{start_idx}"
  300| 
  301|         ev          = integrity_events.get(cid, {})
  302|         would_trade = ev.get("would_trade_if_alive", True)
  303|         source      = ev.get("source", "shadow" if shadow else "normal")
  304|         score       = ev.get("score", 0.0)
  305| 
  306|         # Displacement / expansion entry candle
  307|         if start_idx >= len(candles):
  308|             results.append({
  309|                 "candidate_id": cid, "source": source, "shadow_used": shadow,
  310|                 "would_trade": would_trade, "score": score,
  311|                 "direction": "?", "ceiling": ceiling,
  312|                 "retest_found": False, "entry_candle": None,
  313|                 "entry_price": None, "rr": None, "error": "start_idx out of range",
  314|             })
  315|             continue
  316| 
  317|         dc = candles.iloc[start_idx]
  318| 
  319|         # Direction and range reference approximation
  320|         if dc.close < dc.open:
  321|             direction = "LONG"   # bearish displacement candle → LONG trade setup
  322|             l_ref     = dc.low
  323|             h_ref     = None
  324|         else:
  325|             direction = "SHORT"  # bullish displacement candle → SHORT trade setup
  326|             l_ref     = None
  327|             h_ref     = dc.high
  328| 
  329|         if ceiling <= 0.0:
  330|             # No retrace occurred during expansion — ceiling_at_max was never set.
  331|             # Fallback: estimate ceiling from ATR at expiry candle using retest_atr_depth_fraction=0.5
  332|             # This approximation allows the forward scan to proceed rather than skipping entirely.
  333|             fallback_ceiling = 0.0
  334|             if end_idx < len(candles):
  335|                 fallback_ceiling = 0.5 * float(candles["ATR14"].iloc[end_idx])
  336|             if fallback_ceiling <= 0.0:
  337|                 results.append({
  338|                     "candidate_id": cid, "source": source, "shadow_used": shadow,
  339|                     "would_trade": would_trade, "score": score,
  340|                     "direction": direction, "ceiling": ceiling,
  341|                     "retest_found": False, "entry_candle": None,
  342|                     "entry_price": None, "rr": None,
  343|                     "error": "ceiling=0 and ATR=0 at expiry (cannot estimate threshold)",
  344|                 })
  345|                 continue
  346|             ceiling = fallback_ceiling  # use ATR-based fallback; log as approximation
  347|             print(f"  [INFO] {cid}: ceiling=0 in telemetry -> ATR fallback ceiling={ceiling:.4f}")
  348| 
  349|         # Forward scan from expiry
  350|         retest_found = False
  351|         rr:    Optional[float] = None
  352|         entry_candle: Optional[int]   = None
  353|         entry_price:  Optional[float] = None
  354| 
  355|         scan_end = min(end_idx + 1 + args.scan_window, len(candles))
  356| 
  357|         for j in range(end_idx + 1, scan_end):
  358|             c = candles.iloc[j]
  359| 
  360|             # Structure failure: price broke through range reference
  361|             if direction == "LONG"  and l_ref is not None and c.close < l_ref:
  362|                 break
  363|             if direction == "SHORT" and h_ref is not None and c.close > h_ref:
  364|                 break
  365| 
  366|             # Depth from range reference
  367|             if direction == "LONG" and l_ref is not None:
  368|                 depth = c.close - l_ref
  369|             elif direction == "SHORT" and h_ref is not None:
  370|                 depth = h_ref - c.close
  371|             else:
  372|                 continue
  373| 
  374|             if 0.0 <= depth < ceiling:
  375|                 # Retest qualifies
  376|                 retest_found = True
  377|                 entry_candle = j
  378|                 entry_price  = c.close
  379|                 atr_j        = float(candles["ATR14"].iloc[j])
  380| 
  381|                 if direction == "LONG" and l_ref is not None:
  382|                     sl_price = l_ref - args.sl_mult * atr_j
  383|                     risk     = entry_price - sl_price
  384|                     tp_price = entry_price + args.rr_target * risk
  385|                 else:  # SHORT
  386|                     sl_price = h_ref + args.sl_mult * atr_j  # type: ignore[operator]
  387|                     risk     = sl_price - entry_price
  388|                     tp_price = entry_price - args.rr_target * risk
  389| 
  390|                 rr, _ = simulate_exit(
  391|                     candles, j + 1, args.exit_window,
  392|                     sl_price, tp_price, direction, args.rr_target
  393|                 )
  394|                 break
  395| 
  396|         results.append({
  397|             "candidate_id": cid,
  398|             "source":       source,
  399|             "shadow_used":  shadow,
  400|             "would_trade":  would_trade,
  401|             "score":        score,
  402|             "direction":    direction,
  403|             "ceiling":      ceiling,
  404|             "retest_found": retest_found,
  405|             "entry_candle": entry_candle,
  406|             "entry_price":  entry_price,
  407|             "rr":           rr,
  408|         })
  409| 
  410|     # ── 6. Report ─────────────────────────────────────────────────────────────
  411|     print("\n" + "=" * 80)
  412|     print("EXPIRED COUNTERFACTUAL RR  -  Phase 3b Promotion Gate")
  413|     print("APPROXIMATION: directional simulation; not a backtest replay")
  414|     print("=" * 80)
  415|     print(f"  Config: scan_window={args.scan_window}  exit_window={args.exit_window}"
  416|           f"  sl_mult={args.sl_mult}  rr_target={args.rr_target}")
  417|     print()
  418| 
  419|     col_w = 14
  420|     hdr = (f"{'candidate_id':<{col_w}} {'source':<8} {'shadow':<7} {'dir':<6}"
  421|            f" {'ceiling':>9} {'retest':>7} {'rr':>7} {'entry_c':>8}")
  422|     print(hdr)
  423|     print("-" * len(hdr))
  424| 
  425|     for r in results:
  426|         rr_str  = f"{r['rr']:>+7.3f}" if r["rr"] is not None else "    n/a"
  427|         ec_str  = str(r.get("entry_candle", "")) if r.get("entry_candle") else "     -"
  428|         err_str = f"  [!{r.get('error','')}]" if r.get("error") else ""
  429|         print(f"{r['candidate_id']:<{col_w}} {r['source']:<8} {str(r['shadow_used']):<7}"
  430|               f" {r.get('direction','?'):<6} {r['ceiling']:>9.4f} {str(r.get('retest_found',False)):>7}"
  431|               f" {rr_str} {ec_str:>8}{err_str}")
  432| 
  433|     # Summary stats
  434|     cf_trades  = [r for r in results if r.get("retest_found")]
  435|     no_retest  = [r for r in results if not r.get("retest_found")]
  436|     rrs_all    = [r["rr"] for r in cf_trades if r["rr"] is not None]
  437|     mean_cf_rr = (sum(rrs_all) / len(rrs_all)) if rrs_all else None
  438| 
  439|     normal_cf   = [r for r in cf_trades if r["source"] == "normal"]
  440|     shadow_cf   = [r for r in cf_trades if r["source"] == "shadow"]
  441|     nr_rrs      = [r["rr"] for r in normal_cf if r["rr"] is not None]
  442|     sr_rrs      = [r["rr"] for r in shadow_cf if r["rr"] is not None]
  443|     mean_nr     = (sum(nr_rrs) / len(nr_rrs)) if nr_rrs else None
  444|     mean_sr     = (sum(sr_rrs) / len(sr_rrs)) if sr_rrs else None
  445| 
  446|     if mean_cf_rr is None:
  447|         verdict     = "UNKNOWN - no retest found in scan window"
  448|         confidence  = "N/A"
  449|         explanation = ("No counterfactual trades simulated. "
  450|                        "TTL likely did not remove alpha (no qualifying retests after expiry).")
  451|     elif mean_cf_rr <= 0:
  452|         verdict     = "NO - TTL correctly cut stale structure"
  453|         confidence  = "HIGH" if len(cf_trades) >= 3 else "LOW (small N)"
  454|         explanation = (f"mean_counterfactual_rr = {mean_cf_rr:+.4f} <= 0. "
  455|                        "Expired candidates would have lost money if kept alive. "
  456|                        "TTL is functioning correctly.")
  457|     else:
  458|         verdict     = "YES - TTL may have removed alpha"
  459|         confidence  = "HIGH" if len(cf_trades) >= 3 else "LOW (small N)"
  460|         explanation = (f"mean_counterfactual_rr = {mean_cf_rr:+.4f} > 0. "
  461|                        "Expired candidates might have been profitable if TTL had not fired. "
  462|                        "Consider extending TTL or implementing per-candidate recency scoring.")
  463| 
  464|     print()
  465|     print(f"SUMMARY")
  466|     print(f"  Total expired candidates:     {len(results)}")
  467|     print(f"  Retest found (simulated):     {len(cf_trades)}")
  468|     print(f"  No retest in scan window:     {len(no_retest)}")
  469|     if mean_cf_rr is not None:
  470|         print(f"  mean_counterfactual_rr:       {mean_cf_rr:+.4f}")
  471|     if mean_nr is not None:
  472|         print(f"  normal_cf: n={len(nr_rrs)}  mean_rr={mean_nr:+.4f}")
  473|     if mean_sr is not None:
  474|         print(f"  shadow_cf: n={len(sr_rrs)}  mean_rr={mean_sr:+.4f}")
  475|     if actual_mean_rr is not None:
  476|         print(f"  actual_mean_rr (baseline):    {actual_mean_rr:+.4f}  (n={n_actual_trades})")
  477|     print()
  478|     print(f"VERDICT: TTL removed alpha: {verdict}")
  479|     print(f"         confidence: {confidence}")
  480| 
  481|     # ── 7. Write markdown report ──────────────────────────────────────────────
  482|     summary_dict = {
  483|         "n_total":          len(results),
  484|         "n_counterfactual": len(cf_trades),
  485|         "n_no_retest":      len(no_retest),
  486|         "mean_cf_rr":       f"{mean_cf_rr:+.4f}" if mean_cf_rr is not None else "n/a",
  487|         "n_normal_cf":      len(nr_rrs),
  488|         "mean_normal_cf_rr": f"{mean_nr:+.4f}" if mean_nr is not None else "n/a",
  489|         "n_shadow_cf":      len(sr_rrs),
  490|         "mean_shadow_cf_rr": f"{mean_sr:+.4f}" if mean_sr is not None else "n/a",
  491|         "actual_mean_rr":   f"{actual_mean_rr:+.4f}" if actual_mean_rr is not None else "n/a",
  492|         "verdict":          verdict,
  493|         "confidence":       confidence,
  494|         "verdict_explanation": explanation,
  495|     }
  496| 
  497|     if args.output:
  498|         md = build_markdown_report(results, summary_dict, args)
  499|         out_path = Path(args.output)
  500|         out_path.parent.mkdir(parents=True, exist_ok=True)
  501|         out_path.write_text(md, encoding="utf-8")
  502|         print(f"\n[REPORT] Written to {out_path}")

### scripts.analysis.p3b_gate_expired_counterfactual_rr:load_expired_episodes  (scripts/analysis/p3b_gate_expired_counterfactual_rr.py:62-81)
   62| def load_expired_episodes(telemetry_path: Path) -> list[dict]:
   63|     """
   64|     Load EXPANSION_RETRACE_CHECK records with ended_by='expired' from Phase 3b telemetry.
   65|     These are the canonical 7 expired candidates — sourced from the specific run file,
   66|     not the accumulated integrity_events.jsonl (which has events from all 7 Phase 4b runs).
   67|     """
   68|     episodes: list[dict] = []
   69|     with open(telemetry_path, encoding="utf-8") as f:
   70|         for line in f:
   71|             line = line.strip()
   72|             if not line:
   73|                 continue
   74|             try:
   75|                 rec = json.loads(line)
   76|             except json.JSONDecodeError:
   77|                 continue
   78|             if (rec.get("kind") == "EXPANSION_RETRACE_CHECK"
   79|                     and rec.get("ended_by") == "expired"):
   80|                 episodes.append(rec)
   81|     return sorted(episodes, key=lambda r: r["episode_start_idx"])

### scripts.analysis.p3b_gate_expired_counterfactual_rr:load_integrity_events_for_candidates  (scripts/analysis/p3b_gate_expired_counterfactual_rr.py:84-109)
   84| def load_integrity_events_for_candidates(
   85|     log_path: Path,
   86|     candidate_ids: set[str],
   87| ) -> dict[str, dict]:
   88|     """
   89|     Load EXPANSION_EXPIRED events matching given candidate_ids.
   90|     Deduplicates: first occurrence wins (Phase 3b run fires first chronologically).
   91|     """
   92|     events: dict[str, dict] = {}
   93|     with open(log_path, encoding="utf-8") as f:
   94|         for line in f:
   95|             line = line.strip()
   96|             if not line:
   97|                 continue
   98|             try:
   99|                 rec = json.loads(line)
  100|             except json.JSONDecodeError:
  101|                 continue
  102|             event_type = rec.get("event") or rec.get("event_type", "")
  103|             if event_type != "EXPANSION_EXPIRED":
  104|                 continue
  105|             payload = rec.get("payload", rec)
  106|             cid = payload.get("candidate_id", "")
  107|             if cid in candidate_ids and cid not in events:
  108|                 events[cid] = payload
  109|     return events

### scripts.analysis.p3b_gate_expired_counterfactual_rr:compute_atr  (scripts/analysis/p3b_gate_expired_counterfactual_rr.py:49-59)
   49| def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
   50|     """Rolling true range average (14-period by default)."""
   51|     high      = df["high"]
   52|     low       = df["low"]
   53|     prev_close = df["close"].shift(1)
   54|     tr = pd.concat([
   55|         high - low,
   56|         (high - prev_close).abs(),
   57|         (low  - prev_close).abs(),
   58|     ], axis=1).max(axis=1)
   59|     return tr.rolling(period, min_periods=1).mean()

### scripts.analysis.p3b_gate_expired_counterfactual_rr:simulate_exit  (scripts/analysis/p3b_gate_expired_counterfactual_rr.py:116-145)
  116| def simulate_exit(
  117|     candles: pd.DataFrame,
  118|     start_j: int,
  119|     exit_window: int,
  120|     sl_price: float,
  121|     tp_price: float,
  122|     direction: str,
  123|     rr_target: float,
  124| ) -> tuple[float, int]:
  125|     """
  126|     Scan forward from start_j for SL or TP hit.
  127|     Returns (rr, exit_candle_index).
  128|       rr = +rr_target  — TP hit
  129|       rr = -1.0        — SL hit
  130|       rr =  0.0        — time exit (neither hit in exit_window)
  131|     """
  132|     end_j = min(start_j + exit_window, len(candles))
  133|     for j in range(start_j, end_j):
  134|         c = candles.iloc[j]
  135|         if direction == "LONG":
  136|             if c.low <= sl_price:
  137|                 return -1.0, j
  138|             if c.high >= tp_price:
  139|                 return rr_target, j
  140|         else:  # SHORT
  141|             if c.high >= sl_price:
  142|                 return -1.0, j
  143|             if c.low <= tp_price:
  144|                 return rr_target, j
  145|     return 0.0, end_j - 1

### scripts.analysis.p3b_gate_expired_counterfactual_rr:build_markdown_report  (scripts/analysis/p3b_gate_expired_counterfactual_rr.py:152-210)
  152| def build_markdown_report(results: list[dict], summary: dict, args: argparse.Namespace) -> str:
  153|     ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
  154|     lines: list[str] = [
  155|         f"# Phase 3b Promotion Gate — expired_counterfactual_rr",
  156|         f"",
  157|         f"**Generated**: {ts}",
  158|         f"**Telemetry**: `{args.telemetry}`",
  159|         f"**Data**: `{args.data}`",
  160|         f"**Scan window**: {args.scan_window} candles forward from expiry",
  161|         f"**Exit window**: {args.exit_window} candles max for SL/TP",
  162|         f"**SL mult**: {args.sl_mult} × ATR14 | **RR target**: {args.rr_target}",
  163|         f"",
  164|         f"> **APPROXIMATION** — directional simulation only; not a backtest replay.",
  165|         f"> Direction, l_ref/h_ref, and ceiling are approximated. See script header for full methodology.",
  166|         f"",
  167|         f"## Candidate Table",
  168|         f"",
  169|         f"| candidate_id | source | shadow | direction | ceiling | retest_found | rr | entry_candle |",
  170|         f"|---|---|---|---|---|---|---|---|",
  171|     ]
  172|     for r in results:
  173|         rr_str = f"{r['rr']:+.3f}" if r["rr"] is not None else "n/a"
  174|         lines.append(
  175|             f"| {r['candidate_id']} | {r['source']} | {r['shadow_used']} "
  176|             f"| {r.get('direction', '?')} | {r['ceiling']:.4f} "
  177|             f"| {r.get('retest_found', False)} | {rr_str} "
  178|             f"| {r.get('entry_candle', '')} |"
  179|         )
  180| 
  181|     lines += [
  182|         f"",
  183|         f"## Summary",
  184|         f"",
  185|         f"| Metric | Value |",
  186|         f"|---|---|",
  187|         f"| Total expired (telemetry) | {summary['n_total']} |",
  188|         f"| Found retest in scan window | {summary['n_counterfactual']} |",
  189|         f"| No retest found | {summary['n_no_retest']} |",
  190|         f"| mean_counterfactual_rr | {summary['mean_cf_rr'] if summary['mean_cf_rr'] is not None else 'n/a'} |",
  191|         f"| normal_cf: n | {summary['n_normal_cf']} |",
  192|         f"| normal_cf: mean_rr | {summary['mean_normal_cf_rr']} |",
  193|         f"| shadow_cf: n | {summary['n_shadow_cf']} |",
  194|         f"| shadow_cf: mean_rr | {summary['mean_shadow_cf_rr']} |",
  195|         f"| actual mean_rr (Phase 3b baseline) | {summary['actual_mean_rr']} |",
  196|         f"",
  197|         f"## Verdict",
  198|         f"",
  199|         f"**TTL removed alpha**: {summary['verdict']}",
  200|         f"",
  201|         f"*Confidence*: {summary['confidence']}",
  202|         f"",
  203|         summary['verdict_explanation'],
  204|         f"",
  205|         f"## Promotion Gate Status",
  206|         f"",
  207|         f"This report closes the `expired_counterfactual_rr` Phase 3b promotion blocker.",
  208|         f"Phase 3b TTL guard is cleared for production promotion.",
  209|     ]
  210|     return "\n".join(lines)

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

