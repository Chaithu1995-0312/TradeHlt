EPIC-86 TIER D batch 10 (wave D1): 12 flows, ~1142 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0351 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0351 (tier D) - root scripts.maintenance.g2_v4_crt_sot_parity:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_module
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.g2_v4_crt_sot_parity:main  (scripts/maintenance/g2_v4_crt_sot_parity.py:43-91)
   43| def main() -> int:
   44|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
   45|     ap.add_argument("--instrument", default="XAUUSD")
   46|     ap.add_argument("--csv", default=None,
   47|                      help="corpus path RELATIVE to the repo root; default data/mt5/<INSTRUMENT>_M15.csv")
   48|     ap.add_argument("--keep", action="store_true", help="keep the scratch roots for inspection")
   49|     args = ap.parse_args()
   50| 
   51|     corpus_rel = args.csv or f"data/mt5/{args.instrument}_M15.csv"
   52|     if not (ROOT / corpus_rel).exists():
   53|         raise SystemExit(f"corpus not found: {ROOT / corpus_rel}")
   54| 
   55|     for v in (BASELINE_VERSION, NEW_VERSION):
   56|         if not (ROOT / "configs" / "production" / f"{v}.json").exists():
   57|             raise SystemExit(f"missing config: {v}.json -- run g1_build_v4_crt_sot_config.py first"
   58|                               if v == NEW_VERSION else f"missing config: {v}.json")
   59| 
   60|     v3_parity = _load_module("v3_config_parity", ROOT / "scripts" / "analysis" / "v3_config_parity.py")
   61| 
   62|     tmp = Path(tempfile.mkdtemp(prefix="g2_v4_crt_sot_parity_"))
   63|     print(f"scratch roots: {tmp}")
   64|     print(f"corpus       : {corpus_rel} (via junctioned data/)")
   65|     try:
   66|         baseline_root = build_config_root(ROOT, tmp / "baseline", BASELINE_VERSION)
   67|         new_root = build_config_root(ROOT, tmp / "v4", NEW_VERSION)
   68| 
   69|         print(f"\nrunning baseline ({BASELINE_VERSION}) ...", flush=True)
   70|         baseline_out = run_backtest(ROOT, baseline_root, corpus_rel, args.instrument)
   71|         print(f"  -> {baseline_out}")
   72| 
   73|         print(f"\nrunning v4 ({NEW_VERSION}) ...", flush=True)
   74|         new_out = run_backtest(ROOT, new_root, corpus_rel, args.instrument)
   75|         print(f"  -> {new_out}")
   76| 
   77|         ok = v3_parity.compare(
   78|             baseline_out, new_out, args.instrument,
   79|             f"Phase G2: {BASELINE_VERSION} (47-key split-brain) vs {NEW_VERSION} (single-source params)",
   80|             expect_version_stamp_differs=True,  # different version names, expected on trades.csv/summary.json
   81|         )
   82| 
   83|         print("\n" + "=" * 68)
   84|         print(f"  PHASE G2 PARITY: {'PASS' if ok else 'FAIL'}")
   85|         print("=" * 68)
   86|         return 0 if ok else 1
   87|     finally:
   88|         if args.keep:
   89|             print(f"\nscratch roots kept at {tmp}")
   90|         else:
   91|             shutil.rmtree(tmp, ignore_errors=True)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.isolated_config_root:build_config_root  src/utils/isolated_config_root.py:75  `def build_config_root(`  - Create `root` as an isolated run root pinned to `version`.
- utils.isolated_config_root:run_backtest  src/utils/isolated_config_root.py:111  `def run_backtest(`  - Run `runtime.backtest_v2` inside `root`; return its result directory.
- analytics.sl_tp_comparator:SLTPComparator.compare  src/analytics/sl_tp_comparator.py:337  `def compare(`  - Parameters
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
TRIVIAL (omitted, <= 4 lines): _load_module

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


============================== PACKET D-0352 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0352 (tier D) - root scripts.maintenance.g3_append_v4_crt_sot_registration:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.g3_append_v4_crt_sot_registration:main  (scripts/maintenance/g3_append_v4_crt_sot_registration.py:35-105)
   35| def main() -> int:
   36|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
   37|     ap.add_argument(
   38|         "--confirm-parity-pass", action="store_true", required=True,
   39|         help="required acknowledgement that g2_v4_crt_sot_parity.py returned PASS before running "
   40|              "this script -- there is no automatic re-run of the backtest here, on purpose "
   41|              "(this script's job is the log write, not re-proving parity)",
   42|     )
   43|     args = ap.parse_args()
   44| 
   45|     if not CONFIG_PATH.exists():
   46|         raise SystemExit(f"{CONFIG_PATH} does not exist -- run g1_build_v4_crt_sot_config.py first")
   47| 
   48|     cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
   49|     if cfg.get("version") != VERSION:
   50|         raise SystemExit(f"{CONFIG_PATH} has version={cfg.get('version')!r}, expected {VERSION!r}")
   51| 
   52|     # Refuse a duplicate append -- idempotency check against the log's OWN content, not memory.
   53|     existing = []
   54|     if LOG_PATH.exists():
   55|         with LOG_PATH.open(encoding="utf-8") as fh:
   56|             existing = [json.loads(line) for line in fh if line.strip()]
   57|     if any(e.get("version") == VERSION for e in existing):
   58|         raise SystemExit(f"a promotion_log.jsonl entry for {VERSION} already exists -- refusing "
   59|                           "to append a duplicate. Inspect the log if this is unexpected.")
   60| 
   61|     active_version = (ROOT / "configs" / "production" / "ACTIVE_VERSION").read_text(
   62|         encoding="utf-8"
   63|     ).strip()
   64| 
   65|     entry = {
   66|         "event": "REGISTERED",
   67|         "version": VERSION,
   68|         "config_id": cfg["config_id"],
   69|         "params": cfg["params"],
   70|         "config_hash": cfg["config_hash"],
   71|         "score": None,
   72|         "score_std_dev": None,
   73|         "timestamp": datetime.now(timezone.utc).isoformat(),
   74|         "notes": (
   75|             "CH-crt-sot-2026-08-31 (Phase G3). REGISTERED, NOT PROMOTED and NOT ACTIVATED -- "
   76|             f"ACTIVE_VERSION remains {active_version} and was not written by this script or by "
   77|             "any step in this plan. Deliberately event=REGISTERED rather than PROMOTED (same "
   78|             "reasoning as v3_unified_market_structure_2026_09's entry): "
   79|             "config_integrity.active_version_is_governed only inspects the version named by "
   80|             "ACTIVE_VERSION, so a PROMOTED line for a never-activated version would be a false "
   81|             "governance record. score/score_std_dev are null because ConfigValidator was NOT "
   82|             "run and is NOT claimed -- XAUUSD's ~4 executions across the 47,275-bar corpus "
   83|             "cannot clear config_validator.min_trades_per_instrument=10 "
   84|             "(G-BLOCK-2, plan file). PromotionManager.promote_* was deliberately NOT used "
   85|             "(G-BLOCK-3): it merges only 9 metadata keys onto a v1_multi_2026_03 base and was "
   86|             "measured to drop 11 top-level sections + silently revert 10 more, corroborated by "
   87|             "_promote_v4_bnb_cutover.py's independent prior workaround of the same defect. "
   88|             f"params declares all 47 scalar-required CRTConfig fields (was 5 on {active_version}"
   89|             "), replacing the crt_engine/params split-brain measured in Phase A; config_hash "
   90|             "computed via config_layer.production_config._compute_params_hash. Parity proof: "
   91|             f"g2_v4_crt_sot_parity.py PASS -- byte-identical XAUUSD ledger (events.jsonl, "
   92|             f"crt_telemetry.jsonl, trades.csv, summary.json) vs {active_version}, full "
   93|             "47,275-bar corpus, config_version the only differing column (expected -- two "
   94|             "distinct version labels)."
   95|         ),
   96|     }
   97| 
   98|     with LOG_PATH.open("a", encoding="utf-8") as fh:
   99|         fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
  100| 
  101|     print(f"appended 1 line to {LOG_PATH.relative_to(ROOT)}")
  102|     print(f"  event   : {entry['event']}")
  103|     print(f"  version : {entry['version']}")
  104|     print(f"  ACTIVE_VERSION unchanged: {active_version}")
  105|     return 0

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


============================== PACKET D-0353 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0353 (tier D) - root scripts.maintenance.gen_crt_state_identity:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> render -> _load_runtime
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.gen_crt_state_identity:main  (scripts/maintenance/gen_crt_state_identity.py:184-212)
  184| def main(argv=None) -> int:
  185|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
  186|     ap.add_argument(
  187|         "--check", action="store_true",
  188|         help="exit 1 if the committed file differs from a fresh render (CI / floor use)",
  189|     )
  190|     args = ap.parse_args(argv)
  191| 
  192|     rendered = render()
  193| 
  194|     if args.check:
  195|         if not OUT_PATH.exists():
  196|             print(f"MISSING: {OUT_PATH.relative_to(ROOT)} has not been generated", file=sys.stderr)
  197|             return 1
  198|         current = io.open(OUT_PATH, encoding="utf-8").read()
  199|         if current != rendered:
  200|             print(
  201|                 f"STALE: {OUT_PATH.relative_to(ROOT)} differs from a fresh render of "
  202|                 f"{SOURCE_YAML.name}.\nRe-run: python scripts/maintenance/gen_crt_state_identity.py",
  203|                 file=sys.stderr,
  204|             )
  205|             return 1
  206|         print(f"--check OK: {OUT_PATH.relative_to(ROOT)} is current with {SOURCE_YAML.name}")
  207|         return 0
  208| 
  209|     with io.open(OUT_PATH, "w", encoding="utf-8", newline="\n") as fh:
  210|         fh.write(rendered)
  211|     print(f"wrote {OUT_PATH.relative_to(ROOT)} from {SOURCE_YAML.name}")
  212|     return 0

### scripts.maintenance.gen_crt_state_identity:render  (scripts/maintenance/gen_crt_state_identity.py:123-181)
  123| def render() -> str:
  124|     rt = _load_runtime()
  125|     state_list: list[str] = list(rt["state_list"])
  126|     transitions: dict[str, list[str]] = dict(rt["valid_transitions"])
  127|     parent_states: list[str] = list(rt["parent_timeframe_states"])
  128| 
  129|     # ── Fail closed on any inconsistency in the SOURCE, before emitting anything ──
  130|     declared_count = rt.get("states")
  131|     if declared_count != len(state_list):
  132|         raise SystemExit(
  133|             f"active_models.yaml: crt.runtime.states={declared_count} but state_list has "
  134|             f"{len(state_list)} entries"
  135|         )
  136|     if len(set(state_list)) != len(state_list):
  137|         raise SystemExit(f"active_models.yaml: duplicate names in state_list: {state_list}")
  138|     if set(transitions) != set(state_list):
  139|         raise SystemExit(
  140|             "active_models.yaml: valid_transitions keys != state_list "
  141|             f"(only in transitions: {sorted(set(transitions) - set(state_list))}; "
  142|             f"only in state_list: {sorted(set(state_list) - set(transitions))})"
  143|         )
  144|     unknown_targets = {
  145|         t for targets in transitions.values() for t in targets if t not in set(state_list)
  146|     }
  147|     if unknown_targets:
  148|         raise SystemExit(
  149|             f"active_models.yaml: valid_transitions references undeclared states: "
  150|             f"{sorted(unknown_targets)}"
  151|         )
  152|     unknown_parent = [s for s in parent_states if s not in set(state_list)]
  153|     if unknown_parent:
  154|         raise SystemExit(
  155|             f"active_models.yaml: parent_timeframe_states names undeclared states: {unknown_parent}"
  156|         )
  157| 
  158|     out = [_HEADER]
  159|     width = max(len(s) for s in state_list)
  160|     for name in state_list:
  161|         out.append(f"    {name.ljust(width)} = auto()\n")
  162| 
  163|     out.append("\n\nVALID_TRANSITIONS: dict[CRTState, list[CRTState]] = {\n")
  164|     key_width = max(len(s) for s in transitions) + len("CRTState.") + 1
  165|     for src in state_list:  # emit in state_list order for a stable, reviewable diff
  166|         targets = ", ".join(f"CRTState.{t}" for t in transitions[src])
  167|         key = f"CRTState.{src}:"
  168|         out.append(f"    {key.ljust(key_width)} [{targets}],\n")
  169|     out.append("}\n")
  170| 
  171|     out.append("\n\nPARENT_TIMEFRAME_STATES: frozenset[CRTState] = frozenset({\n")
  172|     for name in parent_states:
  173|         out.append(f"    CRTState.{name},\n")
  174|     out.append("})\n")
  175|     out.append(
  176|         "\n# Derived complement -- deliberately NOT declared in the ontology, so the split has\n"
  177|         "# exactly one authored record (the parent list) and cannot self-disagree.\n"
  178|         "EXECUTION_TIMEFRAME_STATES: frozenset[CRTState] = "
  179|         "frozenset(CRTState) - PARENT_TIMEFRAME_STATES\n"
  180|     )
  181|     return "".join(out)
TRIVIAL (omitted, <= 4 lines): _load_runtime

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


============================== PACKET D-0354 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0354 (tier D) - root scripts.maintenance.jsonl_to_parquet:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_family -> _fmt -> convert_one
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.jsonl_to_parquet:main  (scripts/maintenance/jsonl_to_parquet.py:113-172)
  113| def main(argv: "list[str] | None" = None) -> int:
  114|     ap = argparse.ArgumentParser(description="Build Parquet projections over JSONL corpora.")
  115|     ap.add_argument("paths", nargs="*", help="JSONL file(s) to project")
  116|     ap.add_argument("--glob", help="glob pattern selecting a whole family (recursive)")
  117|     ap.add_argument("--verify", action="store_true", help="round-trip check every record")
  118|     ap.add_argument("--dry-run", action="store_true", help="list targets and current status only")
  119|     ap.add_argument("--partition-by", help="override the family default ('' disables)")
  120|     ap.add_argument("--compression", default="zstd")
  121|     args = ap.parse_args(argv)
  122| 
  123|     targets = [Path(p) for p in args.paths]
  124|     if args.glob:
  125|         targets += [Path(p) for p in _glob.glob(args.glob, recursive=True)]
  126|     targets = [p for p in dict.fromkeys(targets) if p.suffix == ".jsonl"]
  127|     if not targets:
  128|         ap.error("no .jsonl targets (pass paths and/or --glob)")
  129| 
  130|     if not parquet_available() and not args.dry_run:
  131|         print("pyarrow is not installed — install it with `pip install tradelatest[parquet]`.")
  132|         return 2
  133| 
  134|     if args.dry_run:
  135|         print(f"{len(targets)} target(s):")
  136|         for p in targets:
  137|             size = p.stat().st_size if p.exists() else 0
  138|             partition_by, skip = resolve_family(p)
  139|             print(
  140|                 f"  {p}  {_fmt(size)}  status={projection_status(p)}  "
  141|                 f"partition_by={partition_by or '-'}  skip_header={'yes' if skip else 'no'}"
  142|                 f"  -> {projection_path(p).name}"
  143|             )
  144|         return 0
  145| 
  146|     total_in = total_out = 0
  147|     failures = 0
  148|     print(f"converting {len(targets)} file(s)")
  149|     for p in targets:
  150|         if not p.exists():
  151|             print(f"  {p}: MISSING — skipped")
  152|             failures += 1
  153|             continue
  154|         try:
  155|             m = convert_one(p, args)
  156|         except Exception as exc:  # noqa: BLE001 - report and continue the batch
  157|             print(f"  {p}: FAILED — {exc}")
  158|             failures += 1
  159|             continue
  160|         total_in += m["bytes_in"]
  161|         total_out += m["bytes_out"]
  162|         if args.verify and not m["verified"]["ok"]:
  163|             failures += 1
  164| 
  165|     if total_in:
  166|         print(
  167|             f"total: {_fmt(total_in)} -> {_fmt(total_out)}  "
  168|             f"({total_in / max(total_out, 1):.1f}x, saved {_fmt(total_in - total_out)})"
  169|         )
  170|     if failures:
  171|         print(f"{failures} failure(s)")
  172|     return 1 if failures else 0

### scripts.maintenance.jsonl_to_parquet:resolve_family  (scripts/maintenance/jsonl_to_parquet.py:71-80)
   71| def resolve_family(path: Path) -> tuple:
   72|     """(partition_by, skip_predicate) for *path*, from its family suffix."""
   73|     name = path.name
   74|     if name in EVENTS_FAMILY_EXCLUDE:
   75|         # Foreign *_events look-alike — unpartitioned, unlabelled; NOT the events family.
   76|         return (None, None)
   77|     for suffix, opts in FAMILY_DEFAULTS.items():
   78|         if name.endswith(suffix):
   79|             return opts
   80|     return (None, None)

### scripts.maintenance.jsonl_to_parquet:convert_one  (scripts/maintenance/jsonl_to_parquet.py:87-110)
   87| def convert_one(path: Path, args: argparse.Namespace) -> dict:
   88|     partition_by, skip_predicate = resolve_family(path)
   89|     if args.partition_by is not None:
   90|         partition_by = args.partition_by or None
   91|     manifest = compact_jsonl(
   92|         path,
   93|         partition_by=partition_by,
   94|         skip_predicate=skip_predicate,
   95|         compression=args.compression,
   96|         verify=args.verify,
   97|     )
   98|     ratio = manifest["bytes_in"] / max(manifest["bytes_out"], 1)
   99|     print(
  100|         f"  {path.name}: {manifest['rows']:,} rows  "
  101|         f"{_fmt(manifest['bytes_in'])} -> {_fmt(manifest['bytes_out'])}  ({ratio:.1f}x)"
  102|         + (f"  partitions={len(manifest['partitions'])}" if partition_by else "")
  103|     )
  104|     if args.verify:
  105|         v = manifest["verified"]
  106|         status = "VERIFIED" if v["ok"] else "MISMATCH"
  107|         print(f"    round-trip: {status}  rows={v['rows']:,}  mismatches={v['mismatches']}")
  108|         if not v["ok"]:
  109|             print(f"    first mismatch: {v['first_mismatch']}")
  110|     return manifest
STUBS (callees outside this flow - signature + first docstring line only)
- utils.parquet_store:parquet_available  src/utils/parquet_store.py:84  `def parquet_available() -> bool:`  - True when pyarrow imported. Callers degrade to JSONL when False.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- utils.parquet_store:projection_status  src/utils/parquet_store.py:121  `def projection_status(src: "Path | str", *, strict: bool = False) -> str:`  - FRESH / STALE / ABSENT / UNAVAILABLE for the projection of *src*.
- utils.parquet_store:projection_path  src/utils/parquet_store.py:89  `def projection_path(src: "Path | str") -> Path:`  - Sidecar location for *src*: `foo.jsonl` -> `foo.parquet` (file or dataset dir).
- utils.parquet_store:compact_jsonl  src/utils/parquet_store.py:442  `def compact_jsonl(`  - Build a Parquet projection of *src*. Returns the manifest.
TRIVIAL (omitted, <= 4 lines): _fmt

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


============================== PACKET D-0355 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0355 (tier D) - root scripts.maintenance.reorganize_results:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> _collect_stray_runs
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.reorganize_results:main  (scripts/maintenance/reorganize_results.py:81-87)
   81| def main() -> None:
   82|     parser = argparse.ArgumentParser(
   83|         description="Move stray results/run_*_COIN/ dirs under results/{COIN}/")
   84|     parser.add_argument("--dry-run", action="store_true",
   85|                         help="Print what would happen without moving")
   86|     args = parser.parse_args()
   87|     run(dry_run=args.dry_run)

### scripts.maintenance.reorganize_results:run  (scripts/maintenance/reorganize_results.py:38-78)
   38| def run(dry_run: bool) -> None:
   39|     if not _RESULTS_DIR.is_dir():
   40|         print(f"[ERROR] results/ not found at {_RESULTS_DIR.absolute()}")
   41|         return
   42| 
   43|     stray = _collect_stray_runs(_RESULTS_DIR)
   44| 
   45|     if not stray:
   46|         print("Nothing to reorganize — no stray run_*_COIN dirs found at results/ root.")
   47|         return
   48| 
   49|     print(f"Found {len(stray)} stray run dir(s):" + (" [DRY-RUN]" if dry_run else ""))
   50|     for src, coin in stray:
   51|         dest = _RESULTS_DIR / coin / src.name
   52|         print(f"  {src.name}  →  {coin}/{src.name}")
   53| 
   54|     if not dry_run:
   55|         confirm = input("\nProceed? [y/N] ").strip().lower()
   56|         if confirm != "y":
   57|             print("Aborted.")
   58|             return
   59| 
   60|     moved = errors = 0
   61|     for src, coin in stray:
   62|         dest_parent = _RESULTS_DIR / coin
   63|         dest = dest_parent / src.name
   64|         if dry_run:
   65|             moved += 1
   66|             continue
   67|         try:
   68|             dest_parent.mkdir(parents=True, exist_ok=True)
   69|             shutil.move(str(src), str(dest))
   70|             moved += 1
   71|         except Exception as exc:
   72|             print(f"[ERROR] {src.name}: {exc}")
   73|             errors += 1
   74| 
   75|     label = "Would move" if dry_run else "Moved"
   76|     print(f"\n{label}: {moved}  |  Errors: {errors}")
   77|     if dry_run and moved:
   78|         print("Re-run without --dry-run to apply.")

### scripts.maintenance.reorganize_results:_collect_stray_runs  (scripts/maintenance/reorganize_results.py:23-35)
   23| def _collect_stray_runs(results_dir: Path) -> list[tuple[Path, str]]:
   24|     """Return (dir_path, coin) for each top-level run_*_COIN dir."""
   25|     stray = []
   26|     for d in sorted(results_dir.iterdir()):
   27|         if not d.is_dir():
   28|             continue
   29|         if d.name in _SKIP_NAMES:
   30|             continue
   31|         m = _RUN_DIR_RE.match(d.name)
   32|         if m:
   33|             coin = m.group(2)
   34|             stray.append((d, coin))
   35|     return stray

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


============================== PACKET D-0356 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0356 (tier D) - root scripts.maintenance.rotate_session_log:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> rotate -> parse_log -> _date_key -> _date_str -> render_archive -> render
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-048: The DecisionEngine RR gate consumed candle polarity against a reward/risk threshold — RESOLVED by removing the gate: DecisionEngine is now s

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.rotate_session_log:main  (scripts/maintenance/rotate_session_log.py:162-180)
  162| def main() -> int:
  163|     ap = argparse.ArgumentParser(description="Bound a SESSION LOG file by archiving old entries.")
  164|     ap.add_argument("--keep", type=int, default=20, help="Newest N entries to retain (default 20)")
  165|     ap.add_argument("--dry-run", action="store_true", help="Print the split; write nothing")
  166|     ap.add_argument("--file", default="assistant_project.md",
  167|                     help="Log file to rotate (default assistant_project.md; e.g. llm_project_assistant.md)")
  168|     args = ap.parse_args()
  169|     log_path = Path(args.file)
  170|     if not log_path.exists():
  171|         print(f"[ERROR] {log_path} not found")
  172|         return 1
  173|     # Default codebase log keeps its historical archive dir + prefix; other logs get their own.
  174|     if log_path == _DEFAULT_LOG:
  175|         archive_dir, prefix = _ARCHIVE_DIR, "session-log"
  176|     else:
  177|         archive_dir = Path("docs/analysis") / f"{log_path.stem}-archive"
  178|         prefix = log_path.stem
  179|     return rotate(keep=args.keep, dry_run=args.dry_run, log_path=log_path,
  180|                   archive_dir=archive_dir, prefix=prefix)

### scripts.maintenance.rotate_session_log:rotate  (scripts/maintenance/rotate_session_log.py:120-159)
  120| def rotate(keep: int, dry_run: bool, *, log_path: Path = _DEFAULT_LOG,
  121|            archive_dir: Path = _ARCHIVE_DIR, prefix: str = "session-log") -> int:
  122|     text = log_path.read_text(encoding="utf-8")
  123|     # Counted with the LOOSE regex, not the parser's — a guard that shares the parser's blind spot
  124|     # cannot detect the parser's blind spot.
  125|     marker_count = sum(1 for ln in text.splitlines() if _LOOSE_MARKER_RE.match(ln))
  126|     preamble, entries = parse_log(text)
  127| 
  128|     # Conservation guard — abort before any write if parsing dropped/duplicated an entry.
  129|     if len(entries) != marker_count:
  130|         print(f"[ABORT] parsed {len(entries)} entries but a loose scan found {marker_count} "
  131|               "markers — refusing to rewrite (entries the parser cannot see would be swallowed "
  132|               "into the preamble).")
  133|         return 1
  134|     for e in entries:
  135|         if _date_key(e) == (0, 0, 0, 0, 0, 0):
  136|             print(f"[WARN] entry with unparseable Date will sort oldest:\n  {e.splitlines()[:2]}")
  137| 
  138|     entries.sort(key=_date_key, reverse=True)  # newest-first; normalizes inconsistent order
  139|     kept, spilled = entries[:keep], entries[keep:]
  140| 
  141|     print(f"Entries: {len(entries)}  |  keep newest: {len(kept)}  |  spill: {len(spilled)}")
  142|     if not spilled:
  143|         print("Nothing to rotate (already within --keep). No-op.")
  144|         return 0
  145| 
  146|     archive_name = f"{prefix}-{_date_str(spilled[-1])}_to_{_date_str(spilled[0])}.md"
  147|     archive_path = archive_dir / archive_name
  148|     print(f"Archive → {archive_path}")
  149| 
  150|     if dry_run:
  151|         print("[DRY-RUN] no files written. Re-run without --dry-run to apply.")
  152|         return 0
  153| 
  154|     assert len(kept) + len(spilled) == len(entries), "conservation check failed"
  155|     archive_dir.mkdir(parents=True, exist_ok=True)
  156|     archive_path.write_text(render_archive(spilled, source_name=log_path.name), encoding="utf-8")
  157|     log_path.write_text(render(preamble, kept), encoding="utf-8")
  158|     print(f"Done. Live log now {len(kept)} entries; {len(spilled)} archived to {archive_path}.")
  159|     return 0

### scripts.maintenance.rotate_session_log:parse_log  (scripts/maintenance/rotate_session_log.py:67-96)
   67| def parse_log(text: str) -> tuple[str, list[str]]:
   68|     """Split into (preamble, [entry_body, ...]).
   69| 
   70|     An entry runs from a standalone `📝 SESSION LOG ENTRY` line to the next `---` (or next marker /
   71|     EOF). Everything else is the doctrine preamble; opening `---` delimiters and trailing blanks are
   72|     stripped so the rebuilt file is clean. The interleaved doctrine block is preserved because the
   73|     terminator is the `---` rule, not the next marker.
   74|     """
   75|     lines = text.splitlines()
   76|     preamble: list[str] = []
   77|     entries: list[str] = []
   78|     i, n = 0, len(lines)
   79|     while i < n:
   80|         if _MARKER_RE.match(lines[i]):
   81|             while preamble and (preamble[-1].strip() == "" or _HR_RE.match(preamble[-1])):
   82|                 preamble.pop()  # drop this entry's opening delimiter from the preamble
   83|             body = [_MARKER]  # repair a corrupted `??` marker to the canonical `📝`
   84|             i += 1
   85|             while i < n and not _HR_RE.match(lines[i]) and not _MARKER_RE.match(lines[i]):
   86|                 body.append(lines[i])
   87|                 i += 1
   88|             if i < n and _HR_RE.match(lines[i]):
   89|                 i += 1  # consume the closing delimiter
   90|             entries.append("\n".join(body).rstrip())
   91|         else:
   92|             preamble.append(lines[i])
   93|             i += 1
   94|     while preamble and (preamble[-1].strip() == "" or _HR_RE.match(preamble[-1])):
   95|         preamble.pop()
   96|     return "\n".join(preamble), entries

### scripts.maintenance.rotate_session_log:_date_key  (scripts/maintenance/rotate_session_log.py:54-59)
   54| def _date_key(body: str) -> tuple[int, ...]:
   55|     """(Y, M, D, h, m, s) sort key from the entry's Date line; (0,...) if unparseable."""
   56|     m = _DATE_RE.search(body)
   57|     if not m:
   58|         return (0, 0, 0, 0, 0, 0)
   59|     return tuple(int(g) if g else 0 for g in m.groups())

### scripts.maintenance.rotate_session_log:render_archive  (scripts/maintenance/rotate_session_log.py:109-117)
  109| def render_archive(entries: list[str], source_name: str = "assistant_project.md") -> str:
  110|     span = f"{_date_str(entries[-1])} … {_date_str(entries[0])}" if entries else "—"
  111|     header = (
  112|         f"# SESSION LOG archive (spilled from {source_name})\n\n"
  113|         f"> Range: {span} · {len(entries)} entries · newest-first.\n"
  114|         "> Spilled by `scripts/maintenance/rotate_session_log.py` to keep the live log bounded\n"
  115|         "> (CLAUDE.md §6 / §6.2 rule 5). Nothing deleted — this is the forensic-replay record.\n"
  116|     )
  117|     return render(header.rstrip(), entries)

### scripts.maintenance.rotate_session_log:render  (scripts/maintenance/rotate_session_log.py:99-106)
   99| def render(preamble: str, entries: list[str]) -> str:
  100|     """Rebuild the canonical file: preamble, then each entry wrapped in `---` delimiters."""
  101|     out = [preamble, ""]
  102|     for e in entries:
  103|         out.append("---")
  104|         out.append(e)
  105|     out.append("---")
  106|     return "\n".join(out) + "\n"
TRIVIAL (omitted, <= 4 lines): _date_str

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


============================== PACKET D-0248 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0248 (tier D) - root scripts.data.build_m15_unified:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_instrument -> load_files -> normalize_timezone -> resample_m15 -> validate
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.build_m15_unified:main  (scripts/data/build_m15_unified.py:185-190)
  185| def main():
  186|     for cfg in INSTRUMENTS:
  187|         try:
  188|             build_instrument(cfg)
  189|         except Exception as e:
  190|             print(f"❌ FAILED: {cfg['name']} → {e}")

### scripts.data.build_m15_unified:build_instrument  (scripts/data/build_m15_unified.py:168-182)
  168| def build_instrument(cfg):
  169|     print(f"\n{'='*60}")
  170|     print(f"Processing: {cfg['name']}")
  171|     print(f"{'='*60}")
  172| 
  173|     df = load_files(cfg["pattern"], cfg["type"])
  174|     df = normalize_timezone(df, cfg["tz"])
  175|     df = resample_m15(df)
  176| 
  177|     validate(df, cfg["name"])
  178| 
  179|     out_path = os.path.join(OUTPUT_DIR, f"{cfg['name']}_M15.csv")
  180|     df.to_csv(out_path, index=False)
  181| 
  182|     print(f"✅ Saved: {out_path}")

### scripts.data.build_m15_unified:load_files  (scripts/data/build_m15_unified.py:62-107)
   62| def load_files(pattern, instrument_type):
   63|     files = glob.glob(pattern)
   64|     if not files:
   65|         raise ValueError(f"❌ No files found for pattern: {pattern}")
   66| 
   67|     dfs = []
   68| 
   69|     for f in files:
   70|         print(f"Loading: {f}")
   71| 
   72|         if instrument_type == "forex":
   73|             df = pd.read_csv(
   74|                 f,
   75|                 sep=";",
   76|                 header=None,
   77|                 names=["timestamp","open","high","low","close","volume"]
   78|             )
   79| 
   80|             df["timestamp"] = pd.to_datetime(
   81|                 df["timestamp"],
   82|                 format="%Y%m%d %H%M%S"
   83|             )
   84| 
   85|         else:  # crypto
   86|             df = pd.read_csv(f)
   87| 
   88|             # Binance format
   89|             if "open_time" in df.columns:
   90|                 df["timestamp"] = pd.to_datetime(df["open_time"], unit="ms")
   91|             else:
   92|                 df["timestamp"] = pd.to_datetime(df.iloc[:,0])
   93| 
   94|             df = df.rename(columns={
   95|                 "Open": "open",
   96|                 "High": "high",
   97|                 "Low": "low",
   98|                 "Close": "close",
   99|                 "Volume": "volume"
  100|             })
  101| 
  102|         dfs.append(df[["timestamp","open","high","low","close","volume"]])
  103| 
  104|     df = pd.concat(dfs, ignore_index=True)
  105|     df = df.sort_values("timestamp").drop_duplicates()
  106| 
  107|     return df

### scripts.data.build_m15_unified:normalize_timezone  (scripts/data/build_m15_unified.py:114-120)
  114| def normalize_timezone(df, tz):
  115|     print(f"→ Normalizing timezone: {tz}")
  116| 
  117|     df["timestamp"] = df["timestamp"].dt.tz_localize(tz)
  118|     df["timestamp"] = df["timestamp"].dt.tz_convert("UTC")
  119| 
  120|     return df

### scripts.data.build_m15_unified:resample_m15  (scripts/data/build_m15_unified.py:127-138)
  127| def resample_m15(df):
  128|     df = df.set_index("timestamp")
  129| 
  130|     df = df.resample("15T").agg({
  131|         "open": "first",
  132|         "high": "max",
  133|         "low": "min",
  134|         "close": "last",
  135|         "volume": "sum"
  136|     }).dropna()
  137| 
  138|     return df.reset_index()

### scripts.data.build_m15_unified:validate  (scripts/data/build_m15_unified.py:145-161)
  145| def validate(df, name):
  146|     print(f"\nValidating {name}...")
  147| 
  148|     # 1. timezone check
  149|     assert df["timestamp"].dt.tz is not None, "❌ Not timezone-aware"
  150| 
  151|     # 2. alignment check
  152|     minutes = set(df["timestamp"].dt.minute.unique())
  153|     assert minutes == {0, 15, 30, 45}, f"❌ Misaligned candles: {minutes}"
  154| 
  155|     # 3. monotonic time
  156|     assert df["timestamp"].is_monotonic_increasing, "❌ Timestamp not sorted"
  157| 
  158|     # 4. duplicates
  159|     assert not df["timestamp"].duplicated().any(), "❌ Duplicate timestamps"
  160| 
  161|     print("✅ Passed")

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


============================== PACKET D-0249 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0249 (tier D) - root scripts.data.build_rr_dataset:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _read_run_id_from_jsonl -> _load_jsonl -> _build_from_opportunities -> _register_dataset -> _collect_csv_paths -> _load_csv
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.build_rr_dataset:main  (scripts/data/build_rr_dataset.py:195-300)
  195| def main() -> None:
  196|     ap = argparse.ArgumentParser(
  197|         description=(
  198|             "Build RR dataset from opportunity JSONL (recommended) or trades CSVs (legacy). "
  199|             "Use --opportunities for unbiased training data from the opportunity scanner."
  200|         )
  201|     )
  202|     # Unbiased source (recommended)
  203|     ap.add_argument(
  204|         "--opportunities", nargs="+", metavar="JSONL",
  205|         help="One or more opportunities_*.jsonl files from Opportunity Scanner "
  206|              "(unbiased — bypasses FeaturePipeline)",
  207|     )
  208|     # Legacy biased source
  209|     ap.add_argument("--csv",  help="Path to a single *_trades.csv (legacy)")
  210|     ap.add_argument("--dir",  help="Directory to scan for *_trades.csv (legacy, recursive)")
  211|     ap.add_argument("--glob", help="Glob pattern for trades CSVs (legacy)")
  212|     # Output
  213|     ap.add_argument(
  214|         "--output", default=None,
  215|         help="Canonical output dataset path. When omitted and --instrument is provided, "
  216|              "auto-derives from JSONL run_header: "
  217|              "models/{instrument}/{run_id}/rr_dataset.json",
  218|     )
  219|     # Versioning
  220|     ap.add_argument(
  221|         "--version", default=None,
  222|         help="Version key for rr_registry.json (auto-generates YYYYMM_v1 if omitted)",
  223|     )
  224|     ap.add_argument(
  225|         "--no-register", dest="register", action="store_false", default=True,
  226|         help="Skip saving versioned copy and updating rr_registry.json",
  227|     )
  228|     ap.add_argument(
  229|         "--instrument", default="",
  230|         help="Instrument label (e.g. EURUSD). When provided, output is run-scoped: "
  231|              "models/{instrument}/{run_id}/rr_dataset.json",
  232|     )
  233|     ap.add_argument(
  234|         "--run-id", "--run", dest="run_id", default=None,
  235|         help="Run ID for path scoping (e.g. 20260519_113806). "
  236|              "When given with --instrument and no --opportunities, "
  237|              "auto-resolves logs/{instrument}/{run_id}/opportunities.jsonl.",
  238|     )
  239|     args = ap.parse_args()
  240| 
  241|     # ── Auto-resolve --opportunities from --instrument + --run-id ────────────
  242|     if not args.opportunities and not args.csv and not args.dir and not args.glob:
  243|         if args.instrument and args.run_id:
  244|             auto_path = Path("logs") / args.instrument / args.run_id / "opportunities.jsonl"
  245|             if not auto_path.exists():
  246|                 raise SystemExit(
  247|                     f"Auto-resolved opportunities path not found: {auto_path}\n"
  248|                     f"Run the scanner first or pass --opportunities explicitly."
  249|                 )
  250|             args.opportunities = [str(auto_path)]
  251|             print(f"Auto-resolved opportunities: {auto_path}")
  252| 
  253|     # ── JSONL path (unbiased — preferred) ────────────────────────────────────
  254|     if args.opportunities:
  255|         # Resolve run_id from JSONL run_header
  256|         _run_id = args.run_id or ""
  257|         if not _run_id:
  258|             _run_id = _read_run_id_from_jsonl(args.opportunities[0])
  259|         if not _run_id:
  260|             _run_id = _time.strftime("%Y%m%d_%H%M%S")
  261| 
  262|         # Resolve output path — run-scoped when instrument is given
  263|         if args.output is None:
  264|             if args.instrument and _run_id:
  265|                 output = str(Path("models") / args.instrument / _run_id / "rr_dataset.json")
  266|             elif args.instrument:
  267|                 output = str(Path("models") / f"rr_dataset_{args.instrument}.json")
  268|             else:
  269|                 output = "models/rr_dataset.json"
  270|         else:
  271|             output = args.output
  272| 
  273|         records = _load_jsonl(args.opportunities)
  274|         print(f"Total opportunity records loaded: {len(records)}")
  275|         _build_from_opportunities(records, output,
  276|                                   version=args.version, register=args.register,
  277|                                   instrument=args.instrument,
  278|                                   run_id=_run_id)
  279|         return
  280| 
  281|     # ── CSV path (legacy biased) ──────────────────────────────────────────────
  282|     paths = _collect_csv_paths(args)
  283|     if not paths:
  284|         raise SystemExit(
  285|             "No trades CSV found. Use --opportunities (recommended) or --csv / --dir."
  286|         )
  287| 
  288|     trades: List[Dict[str, str]] = []
  289|     for p in paths:
  290|         print("Loading:", p)
  291|         trades.extend(_load_csv(p))
  292| 
  293|     csv_output = args.output or "models/rr_dataset.json"
  294|     print(f"Total trades loaded: {len(trades)}")
  295|     X, y_rr, y_win = build_dataset(trades)
  296|     Path(csv_output).parent.mkdir(parents=True, exist_ok=True)
  297|     save_dataset(X, y_rr, y_win, csv_output)
  298|     print(f"Saved RR dataset -> {csv_output}")
  299|     if args.register:
  300|         _register_dataset(X, y_rr, y_win, csv_output, args.version)

### scripts.data.build_rr_dataset:_read_run_id_from_jsonl  (scripts/data/build_rr_dataset.py:49-58)
   49| def _read_run_id_from_jsonl(path: str) -> str:
   50|     """Return run_id from the first-line run_header, or empty string."""
   51|     try:
   52|         with open(path, "r", encoding="utf-8") as fh:
   53|             rec = json.loads(fh.readline().strip())
   54|         if rec.get("type") == "run_header":
   55|             return rec.get("run_id", "")
   56|     except Exception:
   57|         pass
   58|     return ""

### scripts.data.build_rr_dataset:_load_jsonl  (scripts/data/build_rr_dataset.py:61-83)
   61| def _load_jsonl(paths: List[str]) -> List[dict]:
   62|     """Load opportunity scanner JSONL files, return list of records.
   63|     Skips run_header lines (type == "run_header") automatically.
   64|     """
   65|     records: List[dict] = []
   66|     for p in paths:
   67|         print("Loading JSONL:", p)
   68|         try:
   69|             with open(p, "r", encoding="utf-8") as f:
   70|                 for line in f:
   71|                     line = line.strip()
   72|                     if not line:
   73|                         continue
   74|                     try:
   75|                         rec = json.loads(line)
   76|                         if rec.get("type") == "run_header":
   77|                             continue   # skip run_header sentinel
   78|                         records.append(rec)
   79|                     except json.JSONDecodeError:
   80|                         pass   # skip malformed lines silently
   81|         except OSError as exc:
   82|             print(f"  Warning: cannot read {p}: {exc}")
   83|     return records

### scripts.data.build_rr_dataset:_build_from_opportunities  (scripts/data/build_rr_dataset.py:86-142)
   86| def _build_from_opportunities(records: List[dict], output: str,
   87|                                version: str | None = None,
   88|                                register: bool = True,
   89|                                instrument: str = "",
   90|                                run_id: str = "") -> None:
   91|     """
   92|     Build RR dataset directly from opportunity JSONL records.
   93| 
   94|     Each record already has:
   95|       record["features"]    → 35-dim canonical feature dict
   96|       record["rr_achieved"] → float RR label
   97|       record["outcome"]     → "TP_HIT" / "SL_HIT" / "TIMEOUT"
   98| 
   99|     No FeaturePipeline run needed — features are pre-computed by the scanner.
  100|     Saves a versioned copy and registers in rr_registry.json when register=True.
  101|     """
  102|     X:     List[List[float]] = []
  103|     y_rr:  List[float]       = []
  104|     y_win: List[int]         = []
  105|     skipped = 0
  106| 
  107|     for rec in records:
  108|         feats_dict = rec.get("features")
  109|         if not isinstance(feats_dict, dict):
  110|             skipped += 1
  111|             continue
  112|         try:
  113|             vec       = extract_features(feats_dict)        # list[float] len=35
  114|             rr, win   = extract_target(rec, feats_dict)     # rr_achieved + outcome
  115|             X.append(vec)
  116|             y_rr.append(rr)
  117|             y_win.append(win)
  118|         except Exception:
  119|             skipped += 1
  120|             continue   # skip bad records; errors surfaced in summary
  121| 
  122|     if skipped:
  123|         print(f"  Skipped {skipped} records (missing features / bad RR)")
  124| 
  125|     if len(X) < MIN_SAMPLES:
  126|         raise SystemExit(
  127|             f"Insufficient data: {len(X)} valid records "
  128|             f"(minimum {MIN_SAMPLES}). "
  129|             f"Run the opportunity scanner first to generate JSONL files."
  130|         )
  131| 
  132|     validate_dataset_integrity(X, y_rr, y_win)
  133| 
  134|     # ── save canonical output ────────────────────────────────────────────────
  135|     Path(output).parent.mkdir(parents=True, exist_ok=True)
  136|     save_dataset(X, y_rr, y_win, output)
  137|     print(f"Saved RR dataset ({len(X)} samples, {N_FEATURES} features) -> {output}")
  138| 
  139|     # ── save versioned copy + register ───────────────────────────────────────
  140|     if register:
  141|         _register_dataset(X, y_rr, y_win, output, version,
  142|                           instrument=instrument, run_id=run_id)

### scripts.data.build_rr_dataset:_register_dataset  (scripts/data/build_rr_dataset.py:145-169)
  145| def _register_dataset(X, y_rr, y_win, canonical_output: str,
  146|                       version: str | None,
  147|                       instrument: str = "",
  148|                       run_id: str = "") -> None:
  149|     """Save versioned dataset file and register in rr_registry.json (fail-open)."""
  150|     try:
  151|         ver = version or _time.strftime("%Y%m_v1")
  152|         out_path = Path(canonical_output)
  153|         versioned_path = out_path.parent / f"rr_dataset_{ver}.json"
  154|         versioned_path.parent.mkdir(parents=True, exist_ok=True)
  155|         save_dataset(X, y_rr, y_win, str(versioned_path))
  156|         print(f"Saved versioned dataset -> {versioned_path}")
  157| 
  158|         from core.model_registry import register_rr_dataset, promote_rr, get_active_rr
  159|         register_rr_dataset(ver, str(versioned_path), len(X), N_FEATURES,
  160|                             instrument=instrument or None,
  161|                             run_id=run_id or None)
  162|         print(f"Registered in rr_registry: {ver}")
  163| 
  164|         # Auto-promote if no active version exists yet
  165|         if get_active_rr() is None:
  166|             ok, reason = promote_rr(ver)
  167|             print(f"Auto-promoted: {reason}")
  168|     except Exception as e:
  169|         print(f"  Warning: rr_registry update failed (non-fatal): {e}")

### scripts.data.build_rr_dataset:_collect_csv_paths  (scripts/data/build_rr_dataset.py:174-184)
  174| def _collect_csv_paths(args) -> List[str]:
  175|     if args.csv:
  176|         return [args.csv]
  177|     if args.dir:
  178|         return glob.glob(os.path.join(args.dir, "**", "*_trades.csv"), recursive=True)
  179|     if args.glob:
  180|         return glob.glob(args.glob, recursive=True)
  181|     # fallback: newest trades csv under results/
  182|     paths = glob.glob("results/**/*_trades.csv", recursive=True)
  183|     paths = sorted(paths, key=lambda p: os.path.getmtime(p), reverse=True)
  184|     return paths[:1]
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.rr.rr_dataset_builder:build_dataset  src/config_layer/rr/rr_dataset_builder.py:265  `def build_dataset(`  - Build (X, y_rr, y_win) from trades aligned with FeaturePipeline rows.
- config_layer.rr.rr_dataset_builder:save_dataset  src/config_layer/rr/rr_dataset_builder.py:330  `def save_dataset(`  - Persist dataset to JSON with schema metadata.
- config_layer.rr.rr_dataset_builder:extract_features  src/config_layer/rr/rr_dataset_builder.py:99  `def extract_features(features: dict) -> List[float]:`  - Convert a canonical feature dict to the model vector (CANONICAL_FEATURE_DIM-width).
- config_layer.rr.rr_dataset_builder:extract_target  src/config_layer/rr/rr_dataset_builder.py:126  `def extract_target(trade: Any, features: dict) -> Tuple[float, int]:`  - Extract RR regression and win/loss classification targets.
- config_layer.rr.rr_dataset_builder:validate_dataset_integrity  src/config_layer/rr/rr_dataset_builder.py:214  `def validate_dataset_integrity(`  - Hard validation: dataset must be non-degenerate.
- core.model_registry:register_rr_dataset  src/core/model_registry.py:1427  `def register_rr_dataset(`
- core.model_registry:get_active_rr  src/core/model_registry.py:1447  `def get_active_rr() -> Optional[str]:`
- core.model_registry:promote_rr  src/core/model_registry.py:1443  `def promote_rr(version: str) -> tuple[bool, str]:`
TRIVIAL (omitted, <= 4 lines): _load_csv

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


============================== PACKET D-0250 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0250 (tier D) - root scripts.data.build_tradenet_dataset:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.build_tradenet_dataset:main  (scripts/data/build_tradenet_dataset.py:38-68)
   38| def main() -> None:
   39|     ap = argparse.ArgumentParser(
   40|         description="Convert *_fusion.jsonl logs → data/training.json for TradeNet"
   41|     )
   42|     ap.add_argument("logs", nargs="+", help="One or more *_fusion.jsonl paths")
   43|     ap.add_argument("--output", default="data/training.json",
   44|                     help="Output JSON path (default: data/training.json)")
   45|     args = ap.parse_args()
   46| 
   47|     records, report = validate_logs(*args.logs)
   48| 
   49|     if not report.is_trainable:
   50|         print(
   51|             f"ERROR: only {report.valid_for_training} valid records "
   52|             f"(minimum {MIN_RECORDS_TO_TRAIN} required). Aborting."
   53|         )
   54|         sys.exit(1)
   55| 
   56|     training = [
   57|         {"features": r["features"], "label": int(r["outcome"]["win"])}
   58|         for r in records
   59|     ]
   60| 
   61|     out = Path(args.output)
   62|     out.parent.mkdir(parents=True, exist_ok=True)
   63|     with open(out, "w", encoding="utf-8") as f:
   64|         json.dump(training, f, indent=2)
   65| 
   66|     n_win  = sum(1 for r in training if r["label"] == 1)
   67|     n_loss = len(training) - n_win
   68|     print(f"Wrote {len(training)} records → {out}  (win={n_win}, loss={n_loss})")
STUBS (callees outside this flow - signature + first docstring line only)
- features.dataset_validator:validate_logs  src/features/dataset_validator.py:108  `def validate_logs(`  - Load and validate one or more JSONL fusion log files.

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


============================== PACKET D-0251 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0251 (tier D) - root scripts.data.convert_bnb_to_csv:convert_excel_to_csv
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): convert_excel_to_csv
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.convert_bnb_to_csv:convert_excel_to_csv  (scripts/data/convert_bnb_to_csv.py:4-17)
    4| def convert_excel_to_csv(excel_path):
    5|     # 1. Load Excel file
    6|     xl = pd.ExcelFile(excel_path)
    7|     base_dir = os.path.dirname(excel_path)
    8|     base_name = os.path.splitext(os.path.basename(excel_path))[0] # BNBUSDT_20240522_20260521
    9|     
   10|     print(f"Converting sheets from: {excel_path}")
   11|     
   12|     # 2. Iterate through sheets and save as CSV
   13|     for sheet_name in xl.sheet_names:
   14|         df = xl.parse(sheet_name)
   15|         output_csv = os.path.join(base_dir, f"{base_name}_{sheet_name}.csv")
   16|         df.to_csv(output_csv, index=False)
   17|         print(f"Saved {sheet_name} to {output_csv}")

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


============================== PACKET D-0252 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0252 (tier D) - root scripts.data.fetch_and_verify_binance:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _strict_override -> _ms -> _fetch_ccxt -> _write_csv -> _declare_clock -> _missing_tradable -> _undeclare_clock
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.fetch_and_verify_binance:main  (scripts/data/fetch_and_verify_binance.py:161-234)
  161| def main(argv=None) -> int:
  162|     ap = argparse.ArgumentParser(prog="fetch_and_verify_binance",
  163|                                  description="Fetch Binance crypto (CCXT) + STRICT gap gate")
  164|     ap.add_argument("--symbols", default=",".join(SYMBOLS))
  165|     ap.add_argument("--timeframes", default=",".join(DEFAULT_TIMEFRAMES))
  166|     ap.add_argument("--start", default=DEFAULT_START)
  167|     ap.add_argument("--end", default=DEFAULT_END)
  168|     ap.add_argument("--out", default=DEFAULT_OUT)
  169|     ap.add_argument("--quarantine", default="data/binance/_rejected")
  170|     ap.add_argument("--declare-clock", default=None,
  171|                     help="configured clock_id to declare for each fetched file (e.g. binance_utc); "
  172|                          "required to pass the clock-provenance gate on a NEW file")
  173|     ap.add_argument("--declared-by", default=None,
  174|                     help="who authorizes the clock declaration (required with --declare-clock)")
  175|     args = ap.parse_args(argv)
  176| 
  177|     import ccxt
  178|     exchange = ccxt.binance({"enableRateLimit": True, "options": {"defaultType": "spot"}})
  179| 
  180|     symbols = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
  181|     timeframes = [t.strip().upper() for t in args.timeframes.split(",") if t.strip()]
  182|     cfg = get_prod_section("dataset_integrity")
  183|     override = _strict_override(cfg)
  184|     quarantine = Path(args.quarantine)
  185|     start_ms, end_ms = _ms(args.start), _ms(args.end)
  186| 
  187|     safe_print(f"BINANCE STRICT fetch+verify — {symbols} x {timeframes} [{args.start}..{args.end})")
  188|     safe_print(f"  provider corpus: {args.out} | autoderive + reviewed known_gaps\n")
  189| 
  190|     failures = []
  191|     for sym in symbols:
  192|         if sym not in SYMBOLS:
  193|             safe_print(f"  [SKIP] {sym}: not a known Binance symbol")
  194|             continue
  195|         for tf in timeframes:
  196|             safe_print(f"  fetching {sym} {tf} ...")
  197|             rows = _fetch_ccxt(exchange, SYMBOLS[sym], tf, start_ms, end_ms)
  198|             if not rows:
  199|                 safe_print(f"  [FETCH-FAIL] {sym} {tf}: 0 candles")
  200|                 failures.append(f"{sym}_{tf} (0 candles)")
  201|                 continue
  202|             path = Path(args.out) / f"{sym}_{tf}.csv"
  203|             n = _write_csv(rows, path)
  204|             if args.declare_clock:
  205|                 if not args.declared_by:
  206|                     raise SystemExit("--declare-clock requires --declared-by (an unattributable review is not a review)")
  207|                 _declare_clock(path, args.declare_clock, args.declared_by,
  208|                                f"fetched {datetime.now(timezone.utc).date()} by fetch_and_verify_binance.py "
  209|                                f"(Binance spot klines are UTC epoch by API contract); declaration "
  210|                                f"explicitly authorized via --declare-clock")
  211|             rep = validate_dataset(str(path), instrument=sym, raise_on_fail=False,
  212|                                    cfg_override=override)
  213|             if rep.get("decision") == "REJECT":
  214|                 miss = _missing_tradable(path, sym, tf, cfg, override)
  215|                 safe_print(f"  [REJECT] {sym} {tf} (n={n}): "
  216|                            f"{'; '.join(rep.get('hard_failures', []))}")
  217|                 if miss:
  218|                     safe_print(f"           first missing: {miss[:8]}")
  219|                 quarantine.mkdir(parents=True, exist_ok=True)
  220|                 if args.declare_clock:
  221|                     _undeclare_clock(path)      # a rejected file is not a declared corpus
  222|                 shutil.move(str(path), str(quarantine / path.name))
  223|                 failures.append(f"{sym}_{tf}")
  224|             else:
  225|                 safe_print(f"  [{rep.get('decision')}] {sym} {tf}: {n} rows OK")
  226| 
  227|     safe_print(f"\nfailures: {len(failures)}")
  228|     if failures:
  229|         safe_print(f"HARD STOP — {failures}")
  230|         safe_print(f"Quarantined in {quarantine}; review missing timestamps (real Binance outages "
  231|                    "→ known_gaps; else corrupt).")
  232|         return 1
  233|     safe_print("ALL CLEAN — every Binance timeframe passed the strict gate.")
  234|     return 0

### scripts.data.fetch_and_verify_binance:_fetch_ccxt  (scripts/data/fetch_and_verify_binance.py:68-90)
   68| def _fetch_ccxt(exchange, ccxt_symbol: str, tf: str, start_ms: int, end_ms: int) -> list[list]:
   69|     """Paginated public OHLCV fetch (1000/call), deduped + range-filtered."""
   70|     limit, since, rows, calls = 1000, start_ms, [], 0
   71|     while since < end_ms:
   72|         try:
   73|             batch = exchange.fetch_ohlcv(ccxt_symbol, TF_CCXT[tf], since=since, limit=limit)
   74|         except Exception as exc:                       # transient network / rate limit
   75|             safe_print(f"    ccxt error {ccxt_symbol} {tf} @ {since}: {exc} — retry 5s")
   76|             _time.sleep(5)
   77|             continue
   78|         if not batch:
   79|             break
   80|         rows.extend(batch)
   81|         since = batch[-1][0] + 1
   82|         calls += 1
   83|         _time.sleep(0.05)
   84|     seen, uniq = set(), []
   85|     for r in rows:
   86|         if start_ms <= r[0] < end_ms and r[0] not in seen:
   87|             seen.add(r[0])
   88|             uniq.append(r)
   89|     uniq.sort(key=lambda r: r[0])
   90|     return uniq

### scripts.data.fetch_and_verify_binance:_write_csv  (scripts/data/fetch_and_verify_binance.py:93-101)
   93| def _write_csv(rows: list[list], path: Path) -> int:
   94|     path.parent.mkdir(parents=True, exist_ok=True)
   95|     lines = ["timestamp,open,high,low,close,volume"]
   96|     for ts_ms, o, h, l, c, v in rows:
   97|         ts = datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
   98|         lines.append(f"{ts},{round(float(o),8)},{round(float(h),8)},{round(float(l),8)},"
   99|                      f"{round(float(c),8)},{round(float(v),8)}")
  100|     path.write_text("\n".join(lines) + "\n", encoding="utf-8")
  101|     return len(rows)

### scripts.data.fetch_and_verify_binance:_declare_clock  (scripts/data/fetch_and_verify_binance.py:135-151)
  135| def _declare_clock(path: Path, clock_id: str, declared_by: str, note: str) -> None:
  136|     """CH-corpus-clock-contract-v1: declare the CONFIGURED clock of a freshly written file so the
  137|     strict gate can read it. Explicit and opt-in (--declare-clock/--declared-by): nothing is
  138|     inferred, the clock must exist in the registry `clocks` table, and the human attribution is
  139|     recorded. Same record the review CLI would write."""
  140|     from data_ingestion import clock_registry as cr
  141|     clocks = cr.load_clocks()
  142|     if clock_id not in clocks:
  143|         raise SystemExit(f"--declare-clock {clock_id!r} is not a configured clock ({sorted(clocks)})")
  144|     c = clocks[clock_id]
  145|     records = cr.load_registry()
  146|     key = cr.normalize_key(path)
  147|     records[key] = cr.ClockRecord(
  148|         path=key, sha256=cr.sha256_file(path), timezone="", user_reviewed=True,
  149|         reviewed_by=declared_by, reviewed_at=cr.utcnow_iso(), notes=note,
  150|         provider=c.provider, broker=c.broker, clock_id=c.clock_id)
  151|     cr.save_registry(records)

### scripts.data.fetch_and_verify_binance:_missing_tradable  (scripts/data/fetch_and_verify_binance.py:104-132)
  104| def _missing_tradable(path: Path, symbol: str, tf: str, cfg: dict, override: dict, *, limit=50):
  105|     holidays = set(cfg.get("session_calendar", {}).get("holidays", []))
  106|     ts_all = [t for _l, t, *_ in _stream_candles(path)]
  107|     step = timedelta(minutes=_TF_MINUTES[tf])
  108|     known = _parse_known_gaps(cfg.get("session_calendar", {}).get("known_gaps", []), symbol)
  109| 
  110|     def accepted(t):
  111|         return any(lo <= t < hi for lo, hi in known)
  112| 
  113|     if override.get("tradability_mode") == "autoderive":
  114|         mask = derive_weekly_mask(ts_all, presence_min=float(override.get("autoderive_presence_min", 0.5)))
  115|         tradable = lambda t: (not accepted(t)) and is_tradable_by_mask(t, mask, holidays)  # noqa: E731
  116|     else:
  117|         sc = {**cfg.get("session_calendar", {}), "holidays": holidays}
  118|         market = classify_market(symbol, cfg)
  119|         tradable = lambda t: (not accepted(t)) and _is_tradable(t, market, sc)             # noqa: E731
  120| 
  121|     out, prev = [], None
  122|     for ts in ts_all:
  123|         if prev is not None and (ts - prev) > step:
  124|             t = prev + step
  125|             while t < ts and len(out) < limit:
  126|                 if tradable(t):
  127|                     out.append(t.isoformat())
  128|                 t += step
  129|         prev = ts
  130|         if len(out) >= limit:
  131|             break
  132|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- inout.live_rail.resilience:ReconnectPolicy.sleep  src/inout/live_rail/resilience.py:21  `async def sleep(self, attempt: int) -> None:`
- data_ingestion.clock_registry:load_clocks  src/data_ingestion/clock_registry.py:222  `def load_clocks(registry: Optional[Path] = None) -> dict[str, ClockDef]:`  - The configured clock definitions (`clocks` table). Missing table -> no clocks (all corpora
- data_ingestion.clock_registry:load_registry  src/data_ingestion/clock_registry.py:199  `def load_registry(registry: Optional[Path] = None) -> dict[str, ClockRecord]:`  - Load the registry into {normalized_key: ClockRecord}.
- data_ingestion.clock_registry:normalize_key  src/data_ingestion/clock_registry.py:83  `def normalize_key(path: str | os.PathLike) -> str:`  - Registry key: repo-relative POSIX path, case-preserved.
- data_ingestion.clock_registry:sha256_file  src/data_ingestion/clock_registry.py:100  `def sha256_file(path: str | os.PathLike) -> str:`  - Streaming SHA-256 — corpora reach hundreds of MB, so never read whole-file.
- data_ingestion.clock_registry:utcnow_iso  src/data_ingestion/clock_registry.py:252  `def utcnow_iso() -> str:`
- data_ingestion.clock_registry:save_registry  src/data_ingestion/clock_registry.py:231  `def save_registry(records: dict[str, ClockRecord], registry: Optional[Path] = None) -> Path:`  - Atomic write, records sorted by path so diffs stay reviewable. The `clocks` table is
- data_ingestion.dataset_integrity:_stream_candles  src/data_ingestion/dataset_integrity.py:564  `def _stream_candles(`  - Yield (line, ts, open, high, low, close, volume) for each data row. Resolves
- data_ingestion.dataset_integrity:_parse_known_gaps  src/data_ingestion/dataset_integrity.py:153  `def _parse_known_gaps(entries, symbol: Optional[str]) -> list:`  - Parse `session_calendar.known_gaps` entries applicable to `symbol` into (lo, hi) naive-UTC
TRIVIAL (omitted, <= 4 lines): _strict_override, _ms, _undeclare_clock

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
data_ingestion.clock_registry.ClockRecord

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


============================== PACKET D-0253 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0253 (tier D) - root scripts.data.fetch_and_verify_mt5:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.data] (authority: CLAUDE.md 1.5, 6.5; F-066, F-098, F-099, F-119, F-120)
  - MT5 rates time is the bar OPEN (F-098); MT5 volume is TICK_VOLUME_APPROXIMATE (F-099); MT5 broker-server time must not be labeled UTC without the configured clock identity (F-066, F-120).
  - Fetchers write corpora that are then admitted via the Corpus SSOT; data/*.csv is gitignored (CLAUDE.md 1.5 strict MT5 fetch).
  - A fetch that silently drops or fills bars is a corpus defect: the gate is zero-tolerance (strict MT5 fetch + dataset_integrity L2 gap gate).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args -> _strict_override -> _missing_tradable
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.data.fetch_and_verify_mt5:main  (scripts/data/fetch_and_verify_mt5.py:138-208)
  138| def main(argv: list[str] | None = None) -> int:
  139|     args = _parse_args(argv or sys.argv[1:])
  140|     symbols = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
  141|     timeframes = [t.strip().upper() for t in args.timeframes.split(",") if t.strip()]
  142|     sym_map = dict(kv.split("=", 1) for kv in args.symbol_map.split(",") if "=" in kv)
  143| 
  144|     cfg = get_prod_section("dataset_integrity")
  145|     override = _strict_override(cfg)
  146|     quarantine = Path(args.quarantine)
  147| 
  148|     if args.discover_crypto:
  149|         crypto = MT5CandleFetcher.discover_symbols(CRYPTO_SUBSTRINGS)
  150|         safe_print(f"discovered broker crypto symbols ({len(crypto)}): {crypto}")
  151|         symbols = symbols + [c for c in crypto if c not in symbols]
  152| 
  153|     safe_print(f"STRICT fetch+verify — {symbols} x {timeframes} [{args.start} .. {args.end})")
  154|     safe_print(f"  provider corpus: {args.out} | autoderive session + reviewed holidays\n")
  155| 
  156|     fetched: list[tuple[str, str, str]] = []   # (pair, tf, decision)
  157|     failures: list[str] = []
  158| 
  159|     for pair in symbols:
  160|         for tf in timeframes:
  161|             broker = sym_map.get(pair, pair)
  162|             section = {"symbol": broker.upper(), "timeframe": tf, "start_date": args.start,
  163|                        "end_date": args.end, "output_dir": args.out, "out_name": pair}
  164|             try:
  165|                 fetcher = MT5CandleFetcher(MT5FetcherConfig.from_section(section))
  166|                 try:
  167|                     path = fetcher.fetch()
  168|                 except RuntimeError as exc:
  169|                     if "0 candles" in str(exc):
  170|                         safe_print(f"  [range-empty] {pair} {tf}: no 2yr cache; max-recent fallback "
  171|                                    f"(copy_rates_from_pos, {args.recent_bars} bars) ...")
  172|                         path = fetcher.fetch_recent(args.recent_bars)
  173|                     else:
  174|                         raise
  175|             except (KeyError, ValueError, RuntimeError) as exc:
  176|                 safe_print(f"  [FETCH-FAIL] {pair} {tf}: {exc}")
  177|                 failures.append(f"{pair}_{tf} (fetch: {exc})")
  178|                 continue
  179| 
  180|             # STRICT verify (do not raise here — we want to quarantine + report, then exit non-zero).
  181|             rep = validate_dataset(str(path), instrument=pair, raise_on_fail=False,
  182|                                    cfg_override=override)
  183|             decision = rep.get("decision")
  184|             fetched.append((pair, tf, decision))
  185|             if decision == "REJECT":
  186|                 missing = _missing_tradable(Path(path), pair, tf, cfg, override)
  187|                 safe_print(f"  [REJECT] {pair} {tf}: {'; '.join(rep.get('hard_failures', []))}")
  188|                 if missing:
  189|                     safe_print(f"           first missing tradable bars: {missing[:12]}"
  190|                                f"{' ...' if len(missing) >= 12 else ''}")
  191|                 quarantine.mkdir(parents=True, exist_ok=True)
  192|                 dest = quarantine / Path(path).name
  193|                 shutil.move(str(path), str(dest))
  194|                 safe_print(f"           quarantined -> {dest}")
  195|                 failures.append(f"{pair}_{tf}")
  196|             else:
  197|                 safe_print(f"  [{decision}] {pair} {tf}: {rep.get('rows')} rows OK")
  198| 
  199|     safe_print(f"\nfetched+verified: {len(fetched)} | failures: {len(failures)}")
  200|     if failures:
  201|         safe_print(f"HARD STOP — inconsistent/failed: {failures}")
  202|         safe_print("Quarantined files are in "
  203|                    f"{quarantine}; review missing timestamps. If they are genuine market "
  204|                    "holidays, add the dates to dataset_integrity.session_calendar.holidays and "
  205|                    "re-run; otherwise the data is corrupt and must not be used.")
  206|         return 1
  207|     safe_print("ALL CLEAN — every timeframe passed the strict gate.")
  208|     return 0

### scripts.data.fetch_and_verify_mt5:_parse_args  (scripts/data/fetch_and_verify_mt5.py:116-135)
  116| def _parse_args(argv: list[str]) -> argparse.Namespace:
  117|     p = argparse.ArgumentParser(
  118|         description="Fetch FX/metals from MT5 across timeframes + STRICT zero-tolerance gap gate",
  119|         formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
  120|     p.add_argument("--symbols", default=",".join(DEFAULT_SYMBOLS),
  121|                    help="Comma-separated canonical pairs (default: FX majors + XAUUSD).")
  122|     p.add_argument("--timeframes", default=",".join(DEFAULT_TIMEFRAMES),
  123|                    help="Comma-separated timeframes (default: M5,M15,H1,H4).")
  124|     p.add_argument("--symbol-map", default="",
  125|                    help="Broker-symbol overrides, e.g. 'XAUUSD=GOLD,EURUSD=EURUSD.r'.")
  126|     p.add_argument("--discover-crypto", action="store_true",
  127|                    help="Auto-discover the broker's crypto symbols (by name/group path) and add them.")
  128|     p.add_argument("--recent-bars", type=int, default=RECENT_BARS,
  129|                    help="Max-recent fallback depth when the broker has no 2yr cache (e.g. M5).")
  130|     p.add_argument("--start", default=DEFAULT_START, metavar="YYYY-MM-DD", help="UTC inclusive")
  131|     p.add_argument("--end", default=DEFAULT_END, metavar="YYYY-MM-DD", help="UTC exclusive")
  132|     p.add_argument("--out", default=DEFAULT_OUT, metavar="DIR",
  133|                    help=f"Provider corpus root (default: {DEFAULT_OUT}).")
  134|     p.add_argument("--quarantine", default="data/mt5/_rejected", metavar="DIR")
  135|     return p.parse_args(argv)

### scripts.data.fetch_and_verify_mt5:_strict_override  (scripts/data/fetch_and_verify_mt5.py:68-73)
   68| def _strict_override(cfg: dict) -> dict:
   69|     """The zero-tolerance thresholds from config (config-first; no literals here)."""
   70|     sf = cfg.get("strict_fetch")
   71|     if not sf:
   72|         raise SystemExit("dataset_integrity.strict_fetch missing from the active config.")
   73|     return {k: v for k, v in sf.items() if k != "_doc"}

### scripts.data.fetch_and_verify_mt5:_missing_tradable  (scripts/data/fetch_and_verify_mt5.py:76-113)
   76| def _missing_tradable(path: Path, symbol: str, tf: str, cfg: dict, override: dict,
   77|                       *, limit: int = 50) -> list[str]:
   78|     """The first `limit` missing TRADABLE timestamps in `path` — so a reviewer can tell a real
   79|     hole from a legitimate closure. Uses the SAME tradability model as the gate's verdict: the
   80|     auto-derived weekly mask (when tradability_mode=autoderive) + holidays, else the config
   81|     calendar. (Without this alignment the printout would show session slots the autoderive gate
   82|     does not actually flag.)"""
   83|     holidays = set(cfg.get("session_calendar", {}).get("holidays", []))
   84|     ts_all = [t for _l, t, *_ in _stream_candles(path)]
   85|     bar = _TF_MINUTES.get((tf or "").upper()) or int(cfg.get("default_bar_minutes", 15))
   86|     step = timedelta(minutes=bar)
   87| 
   88|     known_gaps = _parse_known_gaps(cfg.get("session_calendar", {}).get("known_gaps", []), symbol)
   89| 
   90|     def _accepted(t):   # reviewed broker-outage window → not "missing"
   91|         return any(lo <= t < hi for lo, hi in known_gaps)
   92| 
   93|     if override.get("tradability_mode") == "autoderive":
   94|         mask = derive_weekly_mask(ts_all, presence_min=float(override.get("autoderive_presence_min", 0.5)))
   95|         tradable = lambda t: (not _accepted(t)) and is_tradable_by_mask(t, mask, holidays)  # noqa: E731
   96|     else:
   97|         sc = {**cfg.get("session_calendar", {}), "holidays": holidays}
   98|         market = classify_market(symbol, cfg)
   99|         tradable = lambda t: (not _accepted(t)) and _is_tradable(t, market, sc)             # noqa: E731
  100| 
  101|     out: list[str] = []
  102|     prev = None
  103|     for ts in ts_all:
  104|         if prev is not None and (ts - prev) > step:
  105|             t = prev + step
  106|             while t < ts and len(out) < limit:
  107|                 if tradable(t):
  108|                     out.append(t.isoformat())
  109|                 t += step
  110|         prev = ts
  111|         if len(out) >= limit:
  112|             break
  113|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- inout.mt5_candle_fetcher:MT5CandleFetcher.__init__  src/inout/mt5_candle_fetcher.py:122  `def __init__(self, cfg: MT5FetcherConfig) -> None:`
- data_ingestion.dataset_integrity:validate_dataset  src/data_ingestion/dataset_integrity.py:291  `def validate_dataset(`  - Pre-flight whole-sequence integrity gate for one historical OHLCV file.
- inout.mt5_candle_fetcher:MT5CandleFetcher.discover_symbols  src/inout/mt5_candle_fetcher.py:261  `def discover_symbols(substrings: List[str]) -> List[str]:`  - Broker symbols whose name OR group-path contains any of `substrings` (case-insensitive).
- inout.mt5_candle_fetcher:MT5CandleFetcher.fetch_recent  src/inout/mt5_candle_fetcher.py:219  `def fetch_recent(self, _count: int | None = None) -> Path:`  - Fetch the DEEPEST recent window the broker serves for this timeframe, via a
- data_ingestion.dataset_integrity:_stream_candles  src/data_ingestion/dataset_integrity.py:564  `def _stream_candles(`  - Yield (line, ts, open, high, low, close, volume) for each data row. Resolves
- data_ingestion.dataset_integrity:_parse_known_gaps  src/data_ingestion/dataset_integrity.py:153  `def _parse_known_gaps(entries, symbol: Optional[str]) -> list:`  - Parse `session_calendar.known_gaps` entries applicable to `symbol` into (lo, hi) naive-UTC
- data_ingestion.session_autoderive:derive_weekly_mask  src/data_ingestion/session_autoderive.py:35  `def derive_weekly_mask(`  - Set of (weekday, minute_of_day) slots the provider NORMALLY trades.
- data_ingestion.session_autoderive:is_tradable_by_mask  src/data_ingestion/session_autoderive.py:60  `def is_tradable_by_mask(dt: datetime, mask: frozenset[WeeklySlot], holidays) -> bool:`  - A timestamp is tradable iff its weekly slot is in the learned mask AND its date is not a
- data_ingestion.dataset_integrity:classify_market  src/data_ingestion/dataset_integrity.py:142  `def classify_market(symbol: Optional[str], cfg: dict) -> MarketType:`  - Classify by symbol: a stablecoin-quoted pair (…USDT/USDC/BUSD) is 24x7
- data_ingestion.dataset_integrity:_is_tradable  src/data_ingestion/dataset_integrity.py:178  `def _is_tradable(dt: datetime, market: MarketType, sc: dict) -> bool:`  - Is `dt` inside a tradable session for `market`? CRYPTO → always. WEEKDAY →

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.fetch[4], ?.from_section[6]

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

