EPIC-86 TIER D batch 16 (wave D1): 5 flows, ~1277 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0040 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0040 (tier D) - root scripts.analysis.corpus_read_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _build_parent_map -> _classify_call [i] -> _referenced_names -> _classify_path_text -> _enclosing_qualname [i] -> _durable_key [i]
- Called from: scripts.analysis.corpus_read_census:scan_file

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.corpus_read_census:_build_parent_map  (scripts/analysis/corpus_read_census.py:257-262)
  257| def _build_parent_map(tree: ast.AST) -> dict:
  258|     parents: dict = {}
  259|     for n in ast.walk(tree):
  260|         for c in ast.iter_child_nodes(n):
  261|             parents[c] = n
  262|     return parents

### scripts.analysis.corpus_read_census:_classify_call  (scripts/analysis/corpus_read_census.py:340-378)
  340| def _classify_call(node: ast.Call, module_consts: dict[str, str]) -> tuple[str, str]:
  341|     """Return (classification, evidence)."""
  342|     args: list[ast.AST] = list(node.args) + [kw.value for kw in node.keywords if kw.value]
  343|     if not args:
  344|         return CLASS_UNKNOWN, "no positional/keyword argument to inspect"
  345| 
  346|     target = args[0]
  347| 
  348|     # 1. A gated locator anywhere in the argument expression wins outright.
  349|     called = _called_names(target)
  350|     if called & CORPUS_CALLABLES:
  351|         return CLASS_GATED, f"path from gated locator: {sorted(called & CORPUS_CALLABLES)}"
  352|     if called & GATED_CALLS:
  353|         return CLASS_GATED, f"path from seam call: {sorted(called & GATED_CALLS)}"
  354| 
  355|     # 2. Known corpus constants.
  356|     names = _referenced_names(target)
  357|     hit = names & CORPUS_CONSTANTS
  358|     if hit:
  359|         return CLASS_CORPUS, f"corpus constant: {sorted(hit)}"
  360| 
  361|     # 3. Literal strings in the expression (covers f-strings and os.path.join).
  362|     lits = _literal_strings(target)
  363|     verdicts = {v for v in (_classify_path_text(s) for s in lits) if v}
  364|     if verdicts == {CLASS_CORPUS}:
  365|         return CLASS_CORPUS, f"literal path: {lits!r}"
  366|     if verdicts == {CLASS_DERIVED}:
  367|         return CLASS_DERIVED, f"literal path: {lits!r}"
  368|     if verdicts:
  369|         return CLASS_UNKNOWN, f"ambiguous literals {sorted(verdicts)}: {lits!r}"
  370| 
  371|     # 4. Module-level constant assigned a literal path.
  372|     for n in sorted(names):
  373|         if n in module_consts:
  374|             v = _classify_path_text(module_consts[n])
  375|             if v:
  376|                 return v, f"module constant {n} = {module_consts[n]!r}"
  377| 
  378|     return CLASS_UNKNOWN, f"unresolvable path expression (names={sorted(names)[:6]})"

### scripts.analysis.corpus_read_census:_referenced_names  (scripts/analysis/corpus_read_census.py:147-154)
  147| def _referenced_names(node: ast.AST) -> set[str]:
  148|     names: set[str] = set()
  149|     for sub in ast.walk(node):
  150|         if isinstance(sub, ast.Name):
  151|             names.add(sub.id)
  152|         elif isinstance(sub, ast.Attribute):
  153|             names.add(sub.attr)
  154|     return names

### scripts.analysis.corpus_read_census:_classify_path_text  (scripts/analysis/corpus_read_census.py:318-337)
  318| def _classify_path_text(text: str) -> str | None:
  319|     """CORPUS / DERIVED for a resolvable path-ish string, else None (undecided)."""
  320|     norm = text.replace("\\", "/")
  321|     stem = norm.rsplit("/", 1)[-1]
  322|     if _DERIVED_DIR_RE.search(norm):
  323|         return CLASS_DERIVED
  324|     if _CORPUS_NAME_RE.search(stem):
  325|         # A corpus-shaped name still loses to a derived stem marker
  326|         # (`XAUUSD_M15_second_low_events.csv` is an events file, not a corpus).
  327|         if _DERIVED_STEM_RE.search(stem):
  328|             return CLASS_DERIVED
  329|         return CLASS_CORPUS
  330|     if norm.startswith("data/") or "/data/" in norm:
  331|         if _DERIVED_STEM_RE.search(stem):
  332|             return CLASS_DERIVED
  333|         if stem.endswith((".csv", ".xlsx", ".xlsm")):
  334|             return CLASS_CORPUS
  335|     if stem.endswith((".json", ".jsonl", ".yaml", ".yml", ".md", ".txt", ".parquet")):
  336|         return CLASS_DERIVED
  337|     return None

### scripts.analysis.corpus_read_census:_enclosing_qualname  (scripts/analysis/corpus_read_census.py:265-273)
  265| def _enclosing_qualname(node: ast.AST, parents: dict) -> str:
  266|     """module->class->function path enclosing `node` (e.g. 'CandleLoader.stream')."""
  267|     names: list[str] = []
  268|     cur = parents.get(node)
  269|     while cur is not None:
  270|         if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
  271|             names.append(cur.name)
  272|         cur = parents.get(cur)
  273|     return ".".join(reversed(names)) or "<module>"

### scripts.analysis.corpus_read_census:_durable_key  (scripts/analysis/corpus_read_census.py:276-282)
  276| def _durable_key(rel: str, qualname: str, call_name: str, call_node: ast.Call) -> str:
  277|     """Location-independent, content-sensitive finding identity. Editing the call's arguments
  278|     (AST dump) OR moving it to another function/class (qualname) changes the key -> an allowlist
  279|     entry keyed on this goes stale exactly when it should (the site genuinely changed), and never
  280|     goes stale merely because an unrelated line was inserted above it."""
  281|     payload = "\0".join([rel, qualname, call_name, ast.dump(call_node, annotate_fields=False)])
  282|     return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.corpus_read_census:_called_names  scripts/analysis/corpus_read_census.py:157  `def _called_names(node: ast.AST) -> set[str]:`
- scripts.analysis.corpus_read_census:_literal_strings  scripts/analysis/corpus_read_census.py:138  `def _literal_strings(node: ast.AST) -> list[str]:`  - Every string literal reachable inside `node` (covers f-strings and joins).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], ?.sha256[2]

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


============================== PACKET D-0044 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0044 (tier D) - root scripts.analysis.crt_declare_all_knobs_parity:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_module -> build_declared_params -> _undeclared_field_literal
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_declare_all_knobs_parity:main  (scripts/analysis/crt_declare_all_knobs_parity.py:123-196)
  123| def main() -> int:
  124|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  125|     ap.add_argument("--instrument", default="XAUUSD")
  126|     ap.add_argument("--csv", default=None,
  127|                      help="corpus path RELATIVE to the repo root; default data/mt5/<INSTRUMENT>_M15.csv")
  128|     ap.add_argument("--keep", action="store_true", help="keep the scratch roots for inspection")
  129|     args = ap.parse_args()
  130| 
  131|     corpus_rel = args.csv or f"data/mt5/{args.instrument}_M15.csv"
  132|     if not (ROOT / corpus_rel).exists():
  133|         raise SystemExit(f"corpus not found: {ROOT / corpus_rel}")
  134| 
  135|     version = ACTIVE_VERSION_FILE.read_text(encoding="utf-8").strip()
  136|     print(f"ACTIVE_VERSION (read-only, never written) : {version}")
  137| 
  138|     census = _load_module(
  139|         "crt_threshold_authority_census",
  140|         ROOT / "scripts" / "analysis" / "crt_threshold_authority_census.py",
  141|     )
  142|     report = census.build_census()
  143|     if report["active_version"] != version:
  144|         raise SystemExit(
  145|             f"census ran against {report['active_version']!r} but ACTIVE_VERSION is now "
  146|             f"{version!r} -- re-run the census before this script."
  147|         )
  148| 
  149|     active_config_path = ROOT / "configs" / "production" / f"{version}.json"
  150|     active_config = json.loads(active_config_path.read_text(encoding="utf-8"))
  151|     declared_params = build_declared_params(active_config, report)
  152|     print(f"declared params: {len(declared_params)} keys "
  153|           f"(was {len(active_config.get('params', {}))})")
  154| 
  155|     from config_layer.production_config import _compute_params_hash  # noqa: E402
  156| 
  157|     def _mutate_declare_all(cfg: dict) -> None:
  158|         cfg["params"] = copy.deepcopy(declared_params)
  159|         cfg["config_hash"] = _compute_params_hash(cfg["params"])
  160| 
  161|     v3_parity = _load_module(
  162|         "v3_config_parity", ROOT / "scripts" / "analysis" / "v3_config_parity.py"
  163|     )
  164| 
  165|     tmp = Path(tempfile.mkdtemp(prefix="crt_declare_all_knobs_"))
  166|     print(f"scratch roots: {tmp}")
  167|     print(f"corpus       : {corpus_rel} (via junctioned data/)")
  168|     try:
  169|         baseline_root = build_config_root(ROOT, tmp / "baseline", version)
  170|         declared_root = build_config_root(
  171|             ROOT, tmp / "declared", version, mutate_config=_mutate_declare_all
  172|         )
  173| 
  174|         print("\nrunning baseline (unmodified active config) ...", flush=True)
  175|         baseline_out = run_backtest(ROOT, baseline_root, corpus_rel, args.instrument)
  176|         print(f"  -> {baseline_out}")
  177| 
  178|         print("\nrunning declared (all 53 knobs in params) ...", flush=True)
  179|         declared_out = run_backtest(ROOT, declared_root, corpus_rel, args.instrument)
  180|         print(f"  -> {declared_out}")
  181| 
  182|         ok = v3_parity.compare(
  183|             baseline_out, declared_out, args.instrument,
  184|             "Phase B: baseline params (5 keys) vs declared params (47 keys)",
  185|             expect_version_stamp_differs=False,
  186|         )
  187| 
  188|         print("\n" + "=" * 68)
  189|         print(f"  PHASE B PARITY: {'PASS' if ok else 'FAIL'}")
  190|         print("=" * 68)
  191|         return 0 if ok else 1
  192|     finally:
  193|         if args.keep:
  194|             print(f"\nscratch roots kept at {tmp}")
  195|         else:
  196|             shutil.rmtree(tmp, ignore_errors=True)

### scripts.analysis.crt_declare_all_knobs_parity:build_declared_params  (scripts/analysis/crt_declare_all_knobs_parity.py:100-120)
  100| def build_declared_params(active_config: dict, census_report: dict) -> dict:
  101|     """Return the params dict for the 'declare everything (scalar-safe)' arm -- 47 of 53 fields.
  102|     Excluded: the 5 in _EXCLUDED_NONSCALAR_FIELDS (stay declared via crt_engine only) and the 1 in
  103|     EXTERNALLY_OWNED_FIELDS (allowed_sessions -- declaring it here would be an inert write,
  104|     unconditionally overwritten by engine_runner.allowed_sessions after this merge; see module
  105|     docstring, CR-1)."""
  106|     crt_engine = active_config.get("crt_engine", {})
  107|     params = active_config.get("params", {})
  108| 
  109|     declared: dict = {}
  110|     for row in census_report["rows"]:
  111|         field = row["field"]
  112|         if field in _EXCLUDED_NONSCALAR_FIELDS or field in EXTERNALLY_OWNED_FIELDS:
  113|             continue
  114|         if field in crt_engine:
  115|             declared[field] = crt_engine[field]
  116|         elif field in params:
  117|             declared[field] = params[field]
  118|         else:
  119|             declared[field] = _undeclared_field_literal(field, row["code_default"])
  120|     return declared

### scripts.analysis.crt_declare_all_knobs_parity:_undeclared_field_literal  (scripts/analysis/crt_declare_all_knobs_parity.py:80-97)
   80| def _undeclared_field_literal(field: str, jsonable_default) -> object:
   81|     """JSON-native literal for a field that has no crt_engine/params entry yet.
   82| 
   83|     `jsonable_default` is the census's own `_jsonable(bare_CRTConfig_default)` -- already run
   84|     through the same tuple->list / time->isoformat coercion production_config.py's loader expects
   85|     on the way IN (via `_coerce_crt_engine`), so for these 2 fields (neither time-typed) it is
   86|     already the correct on-disk shape. Hand-checked against the known bare defaults below -- do
   87|     not derive this generically; these are the only 2 fields this applies to. (`allowed_sessions`
   88|     was a 3rd entry here before Phase E0 / CR-1 -- removed, it is externally owned, never
   89|     undeclared; see EXTERNALLY_OWNED_FIELDS.)"""
   90|     expected = {
   91|         "displacement_origin_kill_enabled": False,
   92|         "displacement_origin_kill_precedence": "after_resting_fills",
   93|     }
   94|     if field not in expected:
   95|         raise AssertionError(f"unexpected undeclared field {field!r} -- census drifted, re-verify")
   96|     assert jsonable_default == expected[field], (field, jsonable_default, expected[field])
   97|     return jsonable_default
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:_compute_params_hash  src/config_layer/production_config.py:90  `def _compute_params_hash(params: dict) -> str:`  - Compute SHA-256 of params dict (sorted keys for determinism).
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


============================== PACKET D-0047 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0047 (tier D) - root scripts.analysis.crt_episode_number_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_ftr_context -> replay -> ExecutionLogCapture.__init__ -> state_snapshot -> _build_geometry -> _zone_gate_eval -> find_episodes
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_episode_number_trace:main  (scripts/analysis/crt_episode_number_trace.py:1061-1196)
 1061| def main(argv: list[str] | None = None) -> int:
 1062|     ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
 1063|     ap.add_argument("--instrument", default=DEFAULT_INSTRUMENT,
 1064|                     help="instrument symbol; picks the default corpus data/mt5/<INST>_M15.csv")
 1065|     ap.add_argument("--xlsx", type=Path, default=None)
 1066|     ap.add_argument("--csv", type=Path, default=None, help="use a CSV corpus instead of --xlsx")
 1067|     ap.add_argument("--feature-csv", type=Path, default=None,
 1068|                     help="CSV twin for the ontology-rendered feature side "
 1069|                          "(defaults to the corpus itself when the corpus is a CSV)")
 1070|     ap.add_argument("--arms", default="A0,A3")
 1071|     ap.add_argument("--context-bars", type=int, default=5)
 1072|     ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
 1073|     args = ap.parse_args(argv or sys.argv[1:])
 1074| 
 1075|     instrument = args.instrument.upper()
 1076|     if args.csv or args.xlsx:
 1077|         source = (args.csv or args.xlsx).resolve()
 1078|     elif instrument == DEFAULT_INSTRUMENT and DEFAULT_XLSX.exists():
 1079|         source = DEFAULT_XLSX.resolve()
 1080|     else:
 1081|         source = (ROOT / "data" / "mt5" / f"{instrument}_M15.csv").resolve()
 1082|     if not source.exists():
 1083|         raise SystemExit(f"corpus not found for {instrument}: {source}")
 1084|     if source.suffix.lower() in (".xlsx", ".xlsm"):
 1085|         candles, _ = load_from_xlsx(source)
 1086|     else:
 1087|         candles, _ = load_from_csv(source)
 1088|     logger.info("loaded %d candles from %s", len(candles), source)
 1089| 
 1090|     # The FTR renderers read a CSV. When the corpus IS a CSV, use it — the XAUUSD xlsx/CSV
 1091|     # twin was a special case, not the general shape. The same-corpus assert below still runs.
 1092|     if args.feature_csv is not None:
 1093|         feature_csv = args.feature_csv.resolve()
 1094|     elif source.suffix.lower() == ".csv":
 1095|         feature_csv = source
 1096|     else:
 1097|         feature_csv = DEFAULT_FEATURE_CSV.resolve()
 1098|     ctx = build_ftr_context(feature_csv, len(candles))
 1099|     # The feature side is rendered from the CSV twin; prove it is the same corpus, bar for bar.
 1100|     if len(ctx["df"]) != len(candles):
 1101|         raise SystemExit(
 1102|             f"feature CSV {feature_csv.name} has {len(ctx['df'])} rows but corpus "
 1103|             f"{source.name} has {len(candles)} — not the same corpus"
 1104|         )
 1105|     ftr_first = pd.Timestamp(ctx["df"].iloc[0]["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
 1106|     if ftr_first != candles[0].timestamp.strftime("%Y-%m-%d %H:%M:%S"):
 1107|         raise SystemExit(f"feature CSV starts {ftr_first}, corpus starts {candles[0].timestamp}")
 1108|     ftr_offset = 0
 1109| 
 1110|     stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
 1111|     out_dir = args.output_dir / stamp
 1112|     out_dir.mkdir(parents=True, exist_ok=True)
 1113| 
 1114|     all_eps: list[dict[str, Any]] = []
 1115|     bar_rows: list[dict[str, Any]] = []
 1116|     operand_rows: list[dict[str, Any]] = []
 1117|     inverted_episodes: dict[str, set[str]] = {}
 1118|     for arm in build_arms([a.strip() for a in args.arms.split(",") if a.strip()]):
 1119|         logger.info("replaying arm %s (%s) ...", arm.name, arm.label)
 1120|         bars, builds = replay(candles, arm, instrument)
 1121|         eps = find_episodes(bars, args.context_bars)
 1122|         logger.info("  arm %s: %d episode(s), %d build_trade call(s)", arm.name, len(eps), len(builds))
 1123| 
 1124|         for ep in eps:
 1125|             ep["_arm"] = arm
 1126|             ep["journey"] = build_journey(ep, arm.name, arm)
 1127|             tag = f"{ep['terminal_ts'].replace(' ', '_').replace(':', '')}_{ep['direction'] or 'NA'}"
 1128|             path = out_dir / f"episode_{tag}_{arm.name}.md"
 1129|             path.write_text(render_episode(ep, arm.name, ctx, ftr_offset), encoding="utf-8")
 1130|             (out_dir / f"proof_{tag}_{arm.name}.md").write_text(
 1131|                 render_proof(ep, arm.name, ctx), encoding="utf-8"
 1132|             )
 1133|             # GUARD 1 audit trail: every displayed SL operand, with its class.
 1134|             g_term = ep["bars"][-1].get("geometry")
 1135|             if g_term:
 1136|                 if g_term.get("inverted"):
 1137|                     inverted_episodes.setdefault(arm.name, set()).add(tag)
 1138|                 for op in geometry_operands(g_term, ep, ep["terminal_ts"]):
 1139|                     operand_rows.append({"arm": arm.name, "episode": tag, **op})
 1140|             all_eps.append({"arm": arm.name, "file": path.name, **{k: v for k, v in ep.items() if k != "bars"},
 1141|                             "bars": ep["bars"]})
 1142|             for b in ep["bars"]:
 1143|                 row = {"arm": arm.name, "episode": tag, "bar_index": b["bar_index"],
 1144|                        "timestamp": b["timestamp"], **{f"ohlcv_{k}": v for k, v in b["ohlcv"].items()},
 1145|                        "state_before": b["state_before"], "action": b["action"]}
 1146|                 for f in consumed_features(ctx, b["bar_index"] + ftr_offset):
 1147|                     row[f"feat_{f['name']}"] = f["value"]
 1148|                 for k, v in b["state"].items():
 1149|                     if isinstance(v, dict):
 1150|                         for kk, vv in v.items():
 1151|                             row[f"state_{k}_{kk}"] = vv
 1152|                     else:
 1153|                         row[f"state_{k}"] = v
 1154|                 bar_rows.append(row)
 1155| 
 1156|     pd.DataFrame(bar_rows).to_csv(out_dir / "bars.csv", index=False)
 1157|     (out_dir / "journeys.md").write_text(render_journeys(all_eps), encoding="utf-8")
 1158|     if operand_rows:
 1159|         od = pd.DataFrame(operand_rows)
 1160|         # GUARD 1 enforcement at the artifact boundary: no operand may reach disk unclassed.
 1161|         blank = od[od["class"].isna() | (od["class"].astype(str).str.strip() == "")]
 1162|         if len(blank):
 1163|             raise RuntimeError(f"{len(blank)} operand row(s) reached output without a "
 1164|                                f"provenance class — instrumentation error, not a display gap")
 1165|         # DERIVED and ENGINE must BOTH be present as distinct rows for every inverted-SL
 1166|         # rejection — never collapsed, and never silently missing. Phrased as a positive
 1167|         # requirement on the known rejection set: an `if "sl_engine" in names` guard would be
 1168|         # vacuous exactly when the ENGINE row went missing, which is the failure it must catch.
 1169|         for (arm_, ep_), grp in od.groupby(["arm", "episode"]):
 1170|             names = set(grp["name"])
 1171|             if ep_ in inverted_episodes.get(arm_, set()):
 1172|                 missing = {"sl_trace", "sl_engine"} - names
 1173|                 assert not missing, (
 1174|                     f"{arm_}/{ep_}: inverted-SL episode is missing {sorted(missing)} — DERIVED "
 1175|                     f"and ENGINE must both be rendered, as distinct rows"
 1176|                 )
 1177|         od.to_csv(out_dir / "operands.csv", index=False)
 1178|     with open(out_dir / "episodes.json", "w", encoding="utf-8") as fh:
 1179|         json.dump(
 1180|             {
 1181|                 "generated_utc": datetime.now(timezone.utc).isoformat(),
 1182|                 "source": {"path": str(source.relative_to(ROOT)), "sha256": _sha256(source)},
 1183|                 "active_version": get_active_version(),
 1184|                 "schema_version": SCHEMA_VERSION,
 1185|                 "episodes": all_eps,
 1186|             },
 1187|             fh, indent=2, default=str,
 1188|         )
 1189| 
 1190|     logger.info("wrote -> %s", out_dir.relative_to(ROOT))
 1191|     print()
 1192|     for e in all_eps:
 1193|         print(f"  {e['arm']}  {e['terminal_ts']}  {e['direction'] or '?':5}  "
 1194|               f"{e['terminal_action']:20}  -> {e['file']}")
 1195|     print(f"\n-> {out_dir.relative_to(ROOT)}")
 1196|     return 0

### scripts.analysis.crt_episode_number_trace:build_ftr_context  (scripts/analysis/crt_episode_number_trace.py:177-221)
  177| def build_ftr_context(csv_path: Path, n_bars: int) -> dict[str, Any]:
  178|     """Reproduce feature_trace_report.main()'s setup so its renderers can be called directly.
  179| 
  180|     Mirrors feature_trace_report.py:996-1040 — same stages, same snapshots, finalize() skipped.
  181|     """
  182|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  183|     raw = _corpus_load(csv_path, sequence_check=False).frame()
  184|     fp_cfg = get_prod_section("feature_pipeline")
  185|     pipe = FeaturePipeline(raw, cfg=fp_cfg)
  186|     raw_cols = set(pipe.df.columns)
  187| 
  188|     snap_vol_seed = None
  189|     snap_pre_norm_trend = None
  190|     col_sets, window_snaps = [], []
  191|     for stage in FTR.PIPELINE_STAGES:
  192|         getattr(pipe, stage)()
  193|         if stage == "compute_volume_features":
  194|             snap_vol_seed = pipe.df["volume_spike"].iloc[:n_bars].copy()
  195|         elif stage == "compute_trend_features":
  196|             snap_pre_norm_trend = pipe.df["trend_strength_z"].iloc[:n_bars].copy()
  197|         col_sets.append(set(pipe.df.columns))
  198|         window_snaps.append(pipe.df.iloc[:n_bars].copy())
  199| 
  200|     df = pipe.df
  201|     stage_provenance = FTR._build_stage_provenance(raw_cols, col_sets, window_snaps)
  202|     del window_snaps
  203| 
  204|     ont = load_ontology()
  205|     numeric_cols = [n for n in CANONICAL_FEATURES if n not in FTR.RAW_OHLCV_NOTES]
  206|     return {
  207|         "df": df,
  208|         "ont": ont,
  209|         "ontology_index": FTR._build_ontology_index(ont),
  210|         "lineage": FTR._build_lineage_index(ont),
  211|         "fp_cfg": fp_cfg,
  212|         "first_valid": {n: df[n].first_valid_index() for n in CANONICAL_FEATURES},
  213|         "col_first_valid": {c: df[c].first_valid_index() for c in df.columns},
  214|         "rank_df": df[numeric_cols].rank(pct=True),
  215|         "snap_vol_seed": snap_vol_seed,
  216|         "snap_pre_norm_trend": snap_pre_norm_trend,
  217|         "stage_provenance": stage_provenance,
  218|         "csv_path": csv_path,
  219|         "csv_sha256": _sha256(csv_path),
  220|         "prod_version": get_active_version(),
  221|     }

### scripts.analysis.crt_episode_number_trace:replay  (scripts/analysis/crt_episode_number_trace.py:306-467)
  306| def replay(candles: list[Candle], arm, instrument: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
  307|     base = load_prod_config_from_registry(get_active_version(), instrument)
  308|     over: dict[str, Any] = {}
  309|     if arm.allowed_sessions is not None:
  310|         over["allowed_sessions"] = arm.allowed_sessions
  311|     if arm.session_windows is not None:
  312|         over["session_windows"] = arm.session_windows
  313|     cfg = dataclasses.replace(base, **over) if over else base
  314| 
  315|     engine = CRTEngine.from_production(cfg)
  316|     engine._session_ts_basis = arm.ts_basis
  317|     htf = HTFBuilder(4, instrument)
  318|     initialized = False
  319| 
  320|     cap = ExecutionLogCapture()
  321|     exec_logger = logging.getLogger("CRT.Execution")
  322|     exec_logger.addHandler(cap)
  323| 
  324|     bar_reasons: list[tuple[str, str | None]] = []
  325|     pre_reset: list[dict[str, Any]] = []
  326|     orig_record = engine.ev_log.record
  327| 
  328|     def record(event, candle, **kwargs):  # type: ignore[no-untyped-def]
  329|         name = str(getattr(event, "name", event))
  330|         if name in ("FILTER_REJECTED", "CONFIRMATION_FAILED"):
  331|             meta = kwargs.get("metadata") or {}
  332|             bar_reasons.append(
  333|                 (str(kwargs.get("reason") or name),
  334|                  meta.get("session_name") if isinstance(meta, dict) else None)
  335|             )
  336|             # Snapshot HERE, not after process_candle: record() fires BEFORE reset_to_range
  337|             # (crt_engine_v2.py:3117 then :3122), which clears retest/displacement/sweep. A
  338|             # post-call snapshot would render an empty state on the very bar being explained.
  339|             pre_reset.append(state_snapshot(engine))
  340|         return orig_record(event, candle, **kwargs)
  341| 
  342|     engine.ev_log.record = record  # type: ignore[method-assign]
  343| 
  344|     builds: list[dict[str, Any]] = []
  345|     pending_build: list[dict[str, Any]] = []
  346|     # ── GUARD 2 rung 2: score gate, OBSERVED (not inferred) ───────────────
  347|     # approve_with_soft_conf returns (approved, reason, final_S) — crt_engine_v2.py:1953.
  348|     # Capturing the engine's own return values makes this rung OBSERVED rather than assumed
  349|     # from the absence of a rejection.
  350|     score_gate: list[dict[str, Any]] = []
  351|     orig_approve = engine.risk.approve_with_soft_conf
  352| 
  353|     def approve_traced(state, conf_candle):  # type: ignore[no-untyped-def]
  354|         approved, reason, final_S = orig_approve(state, conf_candle)
  355|         score_gate.append(
  356|             {
  357|                 "approved": bool(approved),
  358|                 "reason": (getattr(reason, "value", None) or getattr(reason, "name", None)
  359|                            if reason is not None else None),
  360|                 "final_S": float(final_S),
  361|                 "tier_1_threshold": float(cfg.tier_1_threshold),
  362|                 "tier_2_threshold": float(cfg.tier_2_threshold),
  363|             }
  364|         )
  365|         return approved, reason, final_S
  366| 
  367|     engine.risk.approve_with_soft_conf = approve_traced  # type: ignore[method-assign]
  368| 
  369|     orig_build = engine.executor.build_trade
  370| 
  371|     def build_trade_traced(state, risk_engine=None):  # type: ignore[no-untyped-def]
  372|         # Snapshot the operands BEFORE the call, then recompute the engine's own formula
  373|         # (crt_engine_v2.py:2213-2242) so every number in the report has a named source.
  374|         geom = _build_geometry(engine, state)
  375|         trade = orig_build(state, risk_engine)
  376|         geom["trade_built"] = trade is not None
  377|         if trade is not None:
  378|             geom["actual"] = {
  379|                 "entry": float(trade.entry_price), "sl": float(trade.sl_price),
  380|                 "tp1": float(trade.tp1_price), "tp2": float(trade.tp2_price),
  381|                 "risk_pct": float(trade.risk_pct),
  382|             }
  383|         builds.append(geom)
  384|         pending_build.append(geom)
  385|         return trade
  386| 
  387|     engine.executor.build_trade = build_trade_traced  # type: ignore[method-assign]
  388| 
  389|     bars: list[dict[str, Any]] = []
  390|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  391|     _bar_frame = BarFeatureFrame.from_candles(candles)
  392|     for candle in candles:
  393|         completed = htf.push(candle)
  394|         if not initialized:
  395|             if completed:
  396|                 engine.initialise_range(htf.seed_candles(), htf.current_htf_id, "UNKNOWN")
  397|                 initialized = True
  398|             continue
  399| 
  400|         bar_reasons.clear()
  401|         pending_build.clear()
  402|         pre_reset.clear()
  403|         score_gate.clear()
  404|         before = engine.state.current_state.name
  405|         result = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
  406|         action = result.get("action") if isinstance(result, dict) else str(result)
  407| 
  408|         # Prefer the pre-reset snapshot when the bar rejected — see the record() comment.
  409|         snap = pre_reset[0] if pre_reset else state_snapshot(engine)
  410|         # Reference, NOT a copy: the anti-drift loop below attaches the ENGINE-class values and
  411|         # parity result to these same dicts after the replay finishes. A dict() copy here would
  412|         # silently strand the bar with a DERIVED-only geometry and no parity block.
  413|         geom = pending_build[0] if pending_build else None
  414|         bars.append(
  415|             {
  416|                 "bar_index": candle.index,
  417|                 "timestamp": candle.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
  418|                 "ohlcv": {"open": candle.open, "high": candle.high, "low": candle.low,
  419|                           "close": candle.close, "volume": candle.volume},
  420|                 "state_before": before,
  421|                 "action": action,
  422|                 "state": snap,
  423|                 "state_is_pre_reset": bool(pre_reset),
  424|                 "state_after_name": engine.state.current_state.name,
  425|                 "reasons": [{"reason": r, "session_name": s} for r, s in bar_reasons],
  426|                 "geometry": geom,
  427|                 "score_gate": dict(score_gate[-1]) if score_gate else None,
  428|                 "feature_cluster_similarity": _zone_gate_eval(snap, bar_reasons),
  429|             }
  430|         )
  431| 
  432|     engine.ev_log.record = orig_record  # type: ignore[method-assign]
  433|     engine.executor.build_trade = orig_build  # type: ignore[method-assign]
  434|     engine.risk.approve_with_soft_conf = orig_approve  # type: ignore[method-assign]
  435|     exec_logger.removeHandler(cap)
  436| 
  437|     # ── ANTI-DRIFT ASSERT ────────────────────────────────────────────────
  438|     # Our recomputed entry/sl must equal the engine's own logged numbers. If a formula here
  439|     # ever drifts from crt_engine_v2, this fails instead of rendering a plausible wrong value.
  440|     rejected = [g for g in builds if not g["trade_built"] and g.get("inverted")]
  441|     assert len(rejected) == len(cap.inverted), (
  442|         f"arm {arm.name}: recomputed {len(rejected)} inverted-SL rejections but the engine "
  443|         f"logged {len(cap.inverted)}"
  444|     )
  445|     for mine, theirs in zip(rejected, cap.inverted):
  446|         assert round(mine["entry"], 5) == round(theirs["entry"], 5), (
  447|             f"arm {arm.name}: entry drift — script {mine['entry']} vs engine {theirs['entry']}"
  448|         )
  449|         assert round(mine["sl"], 5) == round(theirs["sl"], 5), (
  450|             f"arm {arm.name}: SL drift — script {mine['sl']} vs engine {theirs['sl']} "
  451|             f"(recompute has diverged from crt_engine_v2.py:2213-2222)"
  452|         )
  453|         # GUARD 3: carry the ENGINE-class values alongside the DERIVED ones so the report can
  454|         # show both. They are NEVER collapsed into one row, even though they agree here.
  455|         mine["engine"] = {
  456|             "entry": theirs["entry"], "sl": theirs["sl"], "sweep": theirs["sweep"],
  457|             "source": "CRT.Execution log — 'Trade REJECTED: inverted SL'",
  458|         }
  459|         mine["parity"] = {
  460|             "delta_entry": abs(mine["entry"] - theirs["entry"]),
  461|             "delta_sl": abs(mine["sl"] - theirs["sl"]),
  462|             "tolerance_dp": 5,
  463|             "verdict": "PASS",
  464|         }
  465|     logger.info("arm %s: engine-parity assert passed on %d rejection(s)", arm.name, len(rejected))
  466| 
  467|     return bars, builds

### scripts.analysis.crt_episode_number_trace:state_snapshot  (scripts/analysis/crt_episode_number_trace.py:259-300)
  259| def state_snapshot(engine: CRTEngine) -> dict[str, Any]:
  260|     st = engine.state
  261|     rng, sw = st.active_range, st.sweep_event
  262|     disp, rt, rs = st.displacement_candle, st.retest_candle, st.risk_score
  263|     snap: dict[str, Any] = {
  264|         "current_state": st.current_state.name,
  265|         "direction": st.direction.name if st.direction is not None else None,
  266|         "atr_abs": float(st.atr_abs),
  267|         "ema_fast_val": float(st.ema_fast_val),
  268|         "ema_slow_val": float(st.ema_slow_val),
  269|         "soft_conf_candles": getattr(st, "soft_conf_candles", None),
  270|         "evaluating_soft_conf": getattr(st, "evaluating_soft_conf", None),
  271|         "came_from_shadow": getattr(st, "_came_from_shadow", None),
  272|     }
  273|     snap["active_range"] = (
  274|         {"h_ref": rng.h_ref, "l_ref": rng.l_ref, "equilibrium": rng.equilibrium,
  275|          "size": rng.size, "htf_candle_id": rng.htf_candle_id, "session": rng.session}
  276|         if rng else None
  277|     )
  278|     snap["sweep_event"] = (
  279|         {"price": sw.price, "direction": sw.direction.name if sw.direction else None,
  280|          "sweep_type": sw.sweep_type, "double_confirmed": sw.double_confirmed,
  281|          "candle_index": sw.candle_index}
  282|         if sw else None
  283|     )
  284|     snap["displacement_candle"] = (
  285|         {"index": disp.index, "open": disp.open, "high": disp.high,
  286|          "low": disp.low, "close": disp.close} if disp else None
  287|     )
  288|     snap["retest_candle"] = (
  289|         {"index": rt.index, "open": rt.open, "high": rt.high,
  290|          "low": rt.low, "close": rt.close} if rt else None
  291|     )
  292|     snap["risk_score"] = (
  293|         {"sweep_score": rs.sweep_score, "breakout_score": rs.breakout_score,
  294|          "retest_score": rs.retest_score, "time_score": rs.time_score,
  295|          "decay_factor": rs.decay_factor, "score_override": rs.score_override,
  296|          "weights": list(rs.weights), "final": float(rs.final)}
  297|         if rs else None
  298|     )
  299|     snap["cached_features"] = dict(st.cached_features) if st.cached_features else None
  300|     return snap

### scripts.analysis.crt_episode_number_trace:_build_geometry  (scripts/analysis/crt_episode_number_trace.py:600-658)
  600| def _build_geometry(engine: CRTEngine, state) -> dict[str, Any]:
  601|     """Recompute crt_engine_v2.py:2201-2258 with every operand named. Asserted against the
  602|     engine's own log above — never trusted on its own."""
  603|     cfg = engine.config
  604|     disp, rt = state.displacement_candle, state.retest_candle
  605|     direction = state.direction
  606|     atr = float(state.atr_abs)
  607|     buf = float(cfg.sl_atr_buffer)
  608|     entry = float(rt.close) if rt is not None else None
  609|     dir_name = direction.name if direction is not None else None
  610| 
  611|     g: dict[str, Any] = {
  612|         "direction": dir_name,
  613|         "entry": entry,
  614|         "entry_source": "state.retest_candle.close",
  615|         "atr_abs": atr,
  616|         "atr_source": "state.atr_abs (value on THIS bar — the soft-conf bar, not the RETEST bar)",
  617|         "sl_atr_buffer": buf,
  618|         "disp_high": float(disp.high) if disp else None,
  619|         "disp_low": float(disp.low) if disp else None,
  620|         "sweep_price": float(state.sweep_event.price) if state.sweep_event else None,
  621|     }
  622|     if disp is None or entry is None or dir_name not in ("LONG", "SHORT"):
  623|         g.update({"sl": None, "inverted": None, "sl_expr": "(insufficient state)"})
  624|         return g
  625| 
  626|     if direction == Direction.LONG:
  627|         sl = float(disp.low) - buf * atr
  628|         g["sl_expr"] = f"disp_low - sl_atr_buffer*atr = {disp.low} - {buf}*{atr:.6f}"
  629|         g["guard"] = "LONG requires sl < entry"
  630|         inverted = sl >= entry
  631|     else:
  632|         sl = float(disp.high) + buf * atr
  633|         g["sl_expr"] = f"disp_high + sl_atr_buffer*atr = {disp.high} + {buf}*{atr:.6f}"
  634|         g["guard"] = "SHORT requires sl > entry"
  635|         inverted = sl <= entry
  636| 
  637|     g["sl"] = sl
  638|     g["inverted"] = inverted
  639|     g["guard_passed"] = not inverted
  640|     g["guard_site"] = "crt_engine_v2.py:2231" if direction == Direction.LONG else "crt_engine_v2.py:2237"
  641| 
  642|     if not inverted:
  643|         risk_dist = abs(entry - sl)
  644|         intent = engine.executor._derive_trade_intent(
  645|             state.cached_features, cfg.breakout_disp_threshold, direction   # EPIC-84 A3b
  646|         )
  647|         tp1_mult = getattr(cfg, f"tp1_atr_multiplier_{intent}", cfg.tp1_atr_multiplier)
  648|         tp2_mult = cfg.tp2_atr_multiplier
  649|         sign = 1.0 if direction == Direction.LONG else -1.0
  650|         g.update(
  651|             {
  652|                 "risk_dist": risk_dist, "intent": intent,
  653|                 "tp1_mult": float(tp1_mult), "tp2_mult": float(tp2_mult),
  654|                 "tp1": entry + sign * tp1_mult * risk_dist,
  655|                 "tp2": entry + sign * tp2_mult * risk_dist,
  656|             }
  657|         )
  658|     return g

### scripts.analysis.crt_episode_number_trace:_zone_gate_eval  (scripts/analysis/crt_episode_number_trace.py:473-494)
  473| def _zone_gate_eval(snap: dict[str, Any], bar_reasons: list[tuple[str, str | None]]) -> dict[str, Any] | None:
  474|     """Rung 4. OBSERVED on reject (the engine emits the reason); DERIVED on pass —
  475|     recomputed from crt_engine_v2.py:3075-3078 with operands named."""
  476|     observed = next((r for r, _ in bar_reasons if r in ZONE_REASONS), None)
  477|     rng = snap.get("active_range")
  478|     rt = snap.get("retest_candle")
  479|     direction = snap.get("direction")
  480|     if observed:
  481|         return {"how": "OBSERVED", "passed": False, "reason": observed,
  482|                 "mid": None, "entry": None}
  483|     if not rng or not rt or direction not in ("LONG", "SHORT"):
  484|         return None
  485|     mid = (float(rng["h_ref"]) + float(rng["l_ref"])) / 2.0
  486|     entry = float(rt["close"])
  487|     passed = (entry <= mid) if direction == "LONG" else (entry >= mid)
  488|     return {
  489|         "how": "DERIVED", "passed": passed, "reason": None,
  490|         "h_ref": float(rng["h_ref"]), "l_ref": float(rng["l_ref"]),
  491|         "mid": mid, "entry": entry, "direction": direction,
  492|         "rule": ("LONG requires entry <= mid (discount)" if direction == "LONG"
  493|                  else "SHORT requires entry >= mid (premium)"),
  494|     }

### scripts.analysis.crt_episode_number_trace:find_episodes  (scripts/analysis/crt_episode_number_trace.py:664-705)
  664| def find_episodes(bars: list[dict[str, Any]], context: int) -> list[dict[str, Any]]:
  665|     """Every terminal decision, sliced back to the SWEEP that opened it (+ context bars).
  666| 
  667|     A build_trade failure is terminal too, even though the engine leaves action="NONE" on that
  668|     bar: `if trade:` simply never fires, so no action token is written (crt_engine_v2.py:3153).
  669|     Keying on TERMINAL_ACTIONS alone silently misses exactly the case this script exists for.
  670|     """
  671|     episodes = []
  672|     for i, b in enumerate(bars):
  673|         is_build_failure = bool(b["geometry"]) and not b["geometry"].get("trade_built")
  674|         if b["action"] not in TERMINAL_ACTIONS and not is_build_failure:
  675|             continue
  676|         # Restrict to episodes that actually reached RETEST. The state may already be reset on
  677|         # this bar, so look BACKWARD for the RETEST_CONFIRMED rather than at current state.
  678|         start = i
  679|         saw_retest = False
  680|         for j in range(i, -1, -1):
  681|             if bars[j]["action"] == "RETEST_CONFIRMED":
  682|                 saw_retest = True
  683|             if bars[j]["action"] in EPISODE_START_ACTIONS:
  684|                 start = j
  685|                 break
  686|         if not saw_retest and b["action"] != "TRADE_OPENED":
  687|             continue
  688|         lo = max(0, start - context)
  689|         episodes.append(
  690|             {
  691|                 "terminal_index": b["bar_index"],
  692|                 "terminal_ts": b["timestamp"],
  693|                 "terminal_action": (
  694|                     "TRADE_BUILD_FAILED" if is_build_failure else b["action"]
  695|                 ),
  696|                 "direction": (
  697|                     b["state"].get("direction")
  698|                     or (b["geometry"] or {}).get("direction")
  699|                     or next((bars[j]["state"].get("direction")
  700|                              for j in range(i, -1, -1) if bars[j]["state"].get("direction")), None)
  701|                 ),
  702|                 "bars": bars[lo: i + 1],
  703|             }
  704|         )
  705|     return episodes
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.crt_episode_number_trace:build_journey  scripts/analysis/crt_episode_number_trace.py:506  `def build_journey(ep: dict[str, Any], arm_name: str, arm=None) -> list[dict[str, Any]]:`  - GUARD 2 — the ordered gate ladder, each rung tagged with HOW it is known.
- scripts.analysis.crt_episode_number_trace:render_episode  scripts/analysis/crt_episode_number_trace.py:854  `def render_episode(ep: dict[str, Any], arm_name: str, ctx: dict[str, Any], ftr_offset: int) -> str:`
- scripts.analysis.crt_episode_number_trace:render_proof  scripts/analysis/crt_episode_number_trace.py:788  `def render_proof(ep: dict[str, Any], arm_name: str, ctx: dict[str, Any]) -> str:`  - proof.md — the compact evidence chain, one provenance class per line.
- scripts.analysis.crt_episode_number_trace:geometry_operands  scripts/analysis/crt_episode_number_trace.py:937  `def geometry_operands(g: dict[str, Any], ep: dict[str, Any], terminal_ts: str) -> list[dict[str, Any]]:`  - GUARD 1 — every SL operand as a classed, sourced row.
- scripts.analysis.crt_episode_number_trace:consumed_features  scripts/analysis/crt_episode_number_trace.py:234  `def consumed_features(ctx: dict[str, Any], bar_index0: int) -> list[dict[str, Any]]:`  - The CRT-consumed subset: name, value, FM id, formula.
- scripts.analysis.crt_episode_number_trace:render_journeys  scripts/analysis/crt_episode_number_trace.py:740  `def render_journeys(all_eps: list[dict[str, Any]]) -> str:`  - journeys.md — the two arms of each setup side by side.
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
TRIVIAL (omitted, <= 4 lines): ExecutionLogCapture.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.__init__[314], ?.frame[2], ?.from_production[2], ?.push[6], ?.rank[2], _sha256, build_arms, load_from_csv, load_from_xlsx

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


============================== PACKET D-0048 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0048 (tier D) - root scripts.analysis.crt_fail_reason_diagnostic:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_once
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_fail_reason_diagnostic:main  (scripts/analysis/crt_fail_reason_diagnostic.py:83-111)
   83| def main() -> int:
   84|     max_p = DEFAULT_MAX_PROCESS
   85|     seq_off, _ = run_once(enable_counters=False, max_process=max_p)
   86|     seq_on, counts = run_once(enable_counters=True, max_process=max_p)
   87|     parity = seq_off == seq_on
   88| 
   89|     report = {
   90|         "_doc": "CRT fail-reason diagnostic (OBSERVATION_ONLY)",
   91|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
   92|         "task_class": "OBSERVATION_ONLY",
   93|         "policy_ref": "docs/governance/TASK_CLASSIFICATION_BEHAVIOR_POLICY.md",
   94|         "max_process_candles": max_p,
   95|         "on_off_action_parity": parity,
   96|         "processed_off": len(seq_off),
   97|         "processed_on": len(seq_on),
   98|         "fail_reason_counts": counts,
   99|         "baseline_hash_parity_required": False,
  100|         "note": (
  101|             "Full 47k historical hash equality not required. "
  102|             "Neutrality validated on smallest sufficient deterministic prefix."
  103|         ),
  104|     }
  105|     out = OUT / "crt_fail_reason_diagnostic-2026-07-14.json"
  106|     out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
  107|     print("parity", parity)
  108|     print("evaluations", counts.get("evaluations"))
  109|     print("top fails", (counts.get("raw_counts") or [])[:15])
  110|     print("WROTE", out)
  111|     return 0 if parity else 1

### scripts.analysis.crt_fail_reason_diagnostic:run_once  (scripts/analysis/crt_fail_reason_diagnostic.py:36-80)
   36| def run_once(*, enable_counters: bool, max_process: int) -> tuple[list[tuple], dict]:
   37|     """Return list of (state_before, state_after, action) + counter dict."""
   38|     csv_path = guard_xauusd_csv_path(str(ROOT / "data/XAUUSD_M15.csv"), "XAUUSD")
   39|     crt_cfg = load_prod_config_from_registry(PROD_VERSION, "XAUUSD")
   40|     bt_cfg = BacktestConfig.from_prod_config(instrument="XAUUSD", crt_config=crt_cfg, pip_size=0.0001, scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
   41|     engine = CRTEngine.from_production(crt_cfg)
   42|     counters = CRTFailReasonCounters()
   43|     if enable_counters:
   44|         engine.baseline_trace = counters
   45|         counters.enabled = True
   46|     htf = HTFBuilder(bt_cfg.htf_candles_per_range, "XAUUSD")
   47|     loader = CandleLoader(str(csv_path), "XAUUSD")
   48| 
   49|     seq = []
   50|     candle_idx = 0
   51|     warmup_done = False
   52|     initialised = False
   53|     processed = 0
   54| 
   55|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
   56|     _bar_frame = BarFeatureFrame.from_csv(str(loader.filepath))
   57|     for candle in loader.stream():
   58|         candle_idx += 1
   59|         htf.push(candle)
   60|         if not warmup_done:
   61|             if candle_idx < bt_cfg.warmup_candles:
   62|                 continue
   63|             warmup_done = True
   64|         if not initialised:
   65|             if htf.seed_candles():
   66|                 engine.initialise_range(htf.seed_candles(), htf.current_htf_id, "UNKNOWN")
   67|                 initialised = True
   68|             continue
   69| 
   70|         if enable_counters:
   71|             counters.enabled = True
   72|         sb = engine.state.current_state.name
   73|         result = engine.process_candle(candle, htf.current_htf_id, bar_features=_bar_frame.for_candle(candle))
   74|         sa = engine.state.current_state.name
   75|         seq.append((sb, sa, result.get("action", "NONE")))
   76|         processed += 1
   77|         if processed >= max_process:
   78|             break
   79| 
   80|     return seq, counters.as_dict()
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- features.bar_feature_frame:BarFeatureFrame.from_csv  src/features/bar_feature_frame.py:45  `def from_csv(cls, csv_path: str) -> "BarFeatureFrame":`  - Build the frame from an OHLCV CSV exactly as BacktestRunner does (same header
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10], ?.from_prod_config[33], ?.from_production[2], ?.push[6], ?.stream[2], runtime.backtest_v2.guard_xauusd_csv_path, runtime.crt_fail_reason_counters.CRTFailReasonCounters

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


============================== PACKET D-0049 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0049 (tier D) - root scripts.analysis.crt_funnel_diagnostic:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> analyze_run -> load_jsonl -> pct -> summarize_numeric -> to_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_funnel_diagnostic:main  (scripts/analysis/crt_funnel_diagnostic.py:509-537)
  509| def main() -> int:
  510|     ap = argparse.ArgumentParser(description="CRT funnel diagnostic (measure only)")
  511|     ap.add_argument(
  512|         "--run-dir",
  513|         type=Path,
  514|         default=DEFAULT_RUN,
  515|         help="Backtest run directory containing summary + telemetry + events",
  516|     )
  517|     args = ap.parse_args()
  518|     run_dir = args.run_dir if args.run_dir.is_absolute() else ROOT / args.run_dir
  519|     rep = analyze_run(run_dir)
  520|     out_dir = ROOT / "docs" / "governance"
  521|     out_json = out_dir / "crt_xauusd_funnel_diagnostic-2026-07-14.json"
  522|     out_md = out_dir / "crt_xauusd_funnel_diagnostic-2026-07-14.md"
  523|     out_json.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
  524|     out_md.write_text(to_md(rep), encoding="utf-8")
  525|     print("WROTE", out_json)
  526|     print("WROTE", out_md)
  527|     print("CLOSURE")
  528|     for k, v in rep["closure_statement"].items():
  529|         print(f"  {k} = {v}")
  530|     f = rep["funnel_conversion"]
  531|     print(
  532|         f"FUNNEL: SWEEP={f['RANGE_TO_SWEEP']} DISP={f['SWEEP_TO_DISPLACEMENT']} "
  533|         f"EXP_ep={f['unique_EXPANSION_episodes']} RETEST={f['EXPANSION_TO_RETEST']} "
  534|         f"EXEC={f['RETEST_TO_EXECUTION']} RESOL={f['EXECUTION_TO_RESOLUTION']} "
  535|         f"TRADE={f['TRADE_OPENED_events']}"
  536|     )
  537|     return 0

### scripts.analysis.crt_funnel_diagnostic:analyze_run  (scripts/analysis/crt_funnel_diagnostic.py:72-417)
   72| def analyze_run(run_dir: Path) -> dict:
   73|     summary_path = next(run_dir.glob("*_summary.json"), None)
   74|     tel_path = next(run_dir.glob("*_crt_telemetry.jsonl"), None)
   75|     ev_path = next(run_dir.glob("*_events.jsonl"), None)
   76|     if not summary_path:
   77|         raise FileNotFoundError(f"no *_summary.json in {run_dir}")
   78| 
   79|     summary = json.loads(summary_path.read_text(encoding="utf-8"))
   80|     telemetry = load_jsonl(tel_path) if tel_path else []
   81|     events = load_jsonl(ev_path) if ev_path else []
   82| 
   83|     # ── Occupancy (candle-time in state) from summary ──
   84|     occupancy = dict(summary.get("state_distribution") or summary.get("funnel_counts") or {})
   85| 
   86|     # ── Transition edges from events ──
   87|     edges: Counter = Counter()
   88|     resets_from: Counter = Counter()
   89|     reset_reasons: Counter = Counter()
   90|     reset_reason_classes: Counter = Counter()
   91|     filter_reasons: Counter = Counter()
   92|     trade_events: Counter = Counter()
   93|     begin_soft = 0
   94| 
   95|     for o in events:
   96|         ev = o.get("event")
   97|         if ev == "STATE_TRANSITION":
   98|             edges[(o.get("state_from"), o.get("state_to"))] += 1
   99|         elif ev == "RESET":
  100|             resets_from[o.get("state_from")] += 1
  101|             reason = o.get("reason") or ""
  102|             reset_reasons[reason[:120]] += 1
  103|             if "HTF" in reason:
  104|                 reset_reason_classes["HTF"] += 1
  105|             elif "retrace" in reason.lower():
  106|                 reset_reason_classes["RETRACE"] += 1
  107|             elif "extension" in reason.lower() or "Extension" in reason:
  108|                 reset_reason_classes["EXTENSION"] += 1
  109|             elif "off_session" in reason.lower():
  110|                 reset_reason_classes["OFF_SESSION"] += 1
  111|             elif "Post-resolution" in reason:
  112|                 reset_reason_classes["POST_RESOLUTION"] += 1
  113|             else:
  114|                 reset_reason_classes["OTHER"] += 1
  115|         elif ev == "FILTER_REJECTED":
  116|             filter_reasons[o.get("reason") or ""] += 1
  117|         elif ev and ev.startswith("TRADE_"):
  118|             trade_events[ev] += 1
  119|         elif ev == "BEGIN_SOFT_CONF":
  120|             begin_soft += 1
  121| 
  122|     def edge(a: str, b: str) -> int:
  123|         return int(edges.get((a, b), 0))
  124| 
  125|     # ── Telemetry records ──
  126|     transition_counter = None
  127|     expansions = []
  128|     candidates = []
  129|     decisions = []
  130|     retest_replays = []
  131|     for o in telemetry:
  132|         k = o.get("kind")
  133|         if k == "TRANSITION_COUNTER":
  134|             transition_counter = o
  135|         elif k == "EXPANSION_RETRACE_CHECK":
  136|             expansions.append(o)
  137|         elif k == "CANDIDATE_LIFECYCLE":
  138|             candidates.append(o)
  139|         elif k == "DECISION_DISTANCE":
  140|             decisions.append(o)
  141|         elif k == "RETEST_REPLAY":
  142|             retest_replays.append(o)
  143| 
  144|     state_entries = dict((transition_counter or {}).get("state_entry_counts") or {})
  145|     dwell_stats = dict((transition_counter or {}).get("expansion_dwell_stats") or {})
  146| 
  147|     # Expansion episode stats (prefer per-record; dwell mean may be buggy if negative)
  148|     exp_ended = Counter(e.get("ended_by") for e in expansions)
  149|     exp_qualified = Counter(bool(e.get("qualified")) for e in expansions)
  150|     durs_raw = [e.get("duration_candles") for e in expansions]
  151|     durs = [d for d in durs_raw if isinstance(d, (int, float)) and 0 <= d < 50_000]
  152|     depths = [
  153|         float(e["max_retrace_depth_abs"])
  154|         for e in expansions
  155|         if e.get("max_retrace_depth_abs") is not None
  156|     ]
  157|     ceilings = [
  158|         float(e["ceiling_at_max"])
  159|         for e in expansions
  160|         if e.get("ceiling_at_max") is not None
  161|     ]
  162|     # distance-to-ceiling when both present
  163|     dist_to_ceil = []
  164|     for e in expansions:
  165|         d = e.get("max_retrace_depth_abs")
  166|         c = e.get("ceiling_at_max")
  167|         if d is not None and c is not None:
  168|             dist_to_ceil.append(float(c) - float(d))
  169| 
  170|     # Candidate lifecycle
  171|     death = Counter(c.get("death_reason") for c in candidates)
  172|     path_counts = Counter(tuple(c.get("entered_states") or []) for c in candidates)
  173|     cand_ages = [
  174|         int(c["age_candles"])
  175|         for c in candidates
  176|         if isinstance(c.get("age_candles"), (int, float))
  177|     ]
  178| 
  179|     # Soft-conf / decisions
  180|     dec_acc = Counter(
  181|         (d.get("accepted"), d.get("rejection_reason")) for d in decisions
  182|     )
  183|     soft_scores = [
  184|         float(d["score_actual"])
  185|         for d in decisions
  186|         if d.get("score_actual") is not None
  187|     ]
  188|     replay = Counter(
  189|         (r.get("accepted"), r.get("reject_reason")) for r in retest_replays
  190|     )
  191| 
  192|     # Derived funnel (ENTRY counts from events — authoritative transitions)
  193|     funnel_transitions = {
  194|         "RANGE_TO_SWEEP": edge("RANGE", "SWEEP"),
  195|         "RANGE_TO_SHADOW_PENDING": edge("RANGE", "SHADOW_PENDING"),
  196|         "SHADOW_PENDING_TO_SWEEP": edge("SHADOW_PENDING", "SWEEP"),
  197|         "SWEEP_TO_DISPLACEMENT": edge("SWEEP", "DISPLACEMENT"),
  198|         "SWEEP_TO_EXPANSION_SHADOW": edge("SWEEP", "EXPANSION"),  # shadow resume
  199|         "DISPLACEMENT_TO_EXPANSION": edge("DISPLACEMENT", "EXPANSION"),
  200|         "EXPANSION_TO_RETEST": edge("EXPANSION", "RETEST"),
  201|         "RETEST_TO_EXECUTION": edge("RETEST", "EXECUTION"),
  202|         "EXECUTION_TO_RESOLUTION": edge("EXECUTION", "RESOLUTION"),
  203|     }
  204|     # Unique expansion episode starts ≈ DISP→EXP + SWEEP→EXP (shadow)
  205|     expansion_episode_starts = (
  206|         funnel_transitions["DISPLACEMENT_TO_EXPANSION"]
  207|         + funnel_transitions["SWEEP_TO_EXPANSION_SHADOW"]
  208|     )
  209| 
  210|     # Failures estimated from path structure (not geometry sub-reasons)
  211|     sweep_entries = state_entries.get("SWEEP", funnel_transitions["RANGE_TO_SWEEP"])
  212|     disp_entries = state_entries.get("DISPLACEMENT", funnel_transitions["SWEEP_TO_DISPLACEMENT"])
  213|     # SWEEP that never entered DISPLACEMENT or shadow EXPANSION
  214|     # Approximate: candidates with entered_states == (SWEEP,)
  215|     sweep_only_deaths = path_counts.get(("SWEEP",), 0)
  216|     disp_only_deaths = path_counts.get(("SWEEP", "DISPLACEMENT"), 0)
  217| 
  218|     # Geometry fail reasons: NOT in telemetry → explicit gap
  219|     geometry_fail_gap = {
  220|         "SWEEP_TO_DISPLACEMENT_fail_by_body_ratio": "NOT_INSTRUMENTED",
  221|         "SWEEP_TO_DISPLACEMENT_fail_by_atr_move": "NOT_INSTRUMENTED",
  222|         "SWEEP_TO_DISPLACEMENT_fail_by_wick_atr": "NOT_INSTRUMENTED",
  223|         "SWEEP_TO_DISPLACEMENT_fail_by_sweep_age": "NOT_INSTRUMENTED",
  224|         "DISPLACEMENT_TO_EXPANSION_fail_by_direction": "NOT_INSTRUMENTED",
  225|         "DISPLACEMENT_TO_EXPANSION_fail_by_extension": "NOT_INSTRUMENTED",
  226|         "DISPLACEMENT_TO_EXPANSION_fail_by_atr_distance": "NOT_INSTRUMENTED",
  227|         "EXPANSION_TO_RETEST_fail_by_min_depth": "NOT_INSTRUMENTED_PER_BAR",
  228|         "EXPANSION_TO_RETEST_fail_by_ceiling": "NOT_INSTRUMENTED_PER_BAR",
  229|         "note": (
  230|             "Per-bar fail-reason counters require optional diagnostic hooks on try_* "
  231|             "(similar to baseline trace). Existing telemetry records successful transitions, "
  232|             "resets, expansion episode outcomes, and candidate deaths."
  233|         ),
  234|     }
  235| 
  236|     report = {
  237|         "_doc": "CRT funnel diagnostic — MEASURE ONLY; no threshold changes authorized",
  238|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  239|         "run_dir": str(run_dir.relative_to(ROOT)).replace("\\", "/"),
  240|         "artifacts": {
  241|             "summary": str(summary_path.relative_to(ROOT)).replace("\\", "/"),
  242|             "telemetry": str(tel_path.relative_to(ROOT)).replace("\\", "/") if tel_path else None,
  243|             "events": str(ev_path.relative_to(ROOT)).replace("\\", "/") if ev_path else None,
  244|         },
  245|         "run_headline": {
  246|             "instrument": summary.get("instrument"),
  247|             "total_candles": summary.get("total_candles"),
  248|             "gap_resets": summary.get("gap_resets"),
  249|             "total_setups": summary.get("total_setups"),
  250|             "approved_trades": summary.get("approved_trades"),
  251|             "rejected_trades": summary.get("rejected_trades"),
  252|             "rejection_reasons": summary.get("rejection_reasons"),
  253|             "config_version": summary.get("config_version"),
  254|         },
  255|         "CAUTION": {
  256|             "state_distribution_is": "CANDLE_OCCUPANCY_not_transition_counts",
  257|             "state_entry_counts_are": "TRANSITION_ENTRY_counts_from_TelemetryCollector",
  258|             "edges_are": "STATE_TRANSITION events from events.jsonl",
  259|         },
  260|         "occupancy_state_distribution": occupancy,
  261|         "occupancy_vs_entries": {
  262|             "note": "Occupancy >> entries for long-dwell states (esp. EXPANSION)",
  263|             "SWEEP": {"occupancy": occupancy.get("SWEEP"), "entries": state_entries.get("SWEEP")},
  264|             "DISPLACEMENT": {
  265|                 "occupancy": occupancy.get("DISPLACEMENT"),
  266|                 "entries": state_entries.get("DISPLACEMENT"),
  267|             },
  268|             "EXPANSION": {
  269|                 "occupancy": occupancy.get("EXPANSION"),
  270|                 "entries": state_entries.get("EXPANSION"),
  271|                 "unique_episodes_telemetry": len(expansions),
  272|                 "unique_episode_starts_from_edges": expansion_episode_starts,
  273|             },
  274|             "RETEST": {"occupancy": occupancy.get("RETEST"), "entries": state_entries.get("RETEST")},
  275|             "EXECUTION": {
  276|                 "occupancy": occupancy.get("EXECUTION"),
  277|                 "entries": state_entries.get("EXECUTION"),
  278|             },
  279|         },
  280|         "funnel_transitions_exact": funnel_transitions,
  281|         "funnel_conversion": {
  282|             "RANGE_TO_SWEEP": funnel_transitions["RANGE_TO_SWEEP"],
  283|             "SWEEP_TO_DISPLACEMENT": funnel_transitions["SWEEP_TO_DISPLACEMENT"],
  284|             "SWEEP_TO_DISP_rate_pct": pct(
  285|                 funnel_transitions["SWEEP_TO_DISPLACEMENT"],
  286|                 funnel_transitions["RANGE_TO_SWEEP"],
  287|             ),
  288|             "DISPLACEMENT_TO_EXPANSION": funnel_transitions["DISPLACEMENT_TO_EXPANSION"],
  289|             "DISP_TO_EXP_rate_pct": pct(
  290|                 funnel_transitions["DISPLACEMENT_TO_EXPANSION"],
  291|                 funnel_transitions["SWEEP_TO_DISPLACEMENT"],
  292|             ),
  293|             "shadow_SWEEP_TO_EXPANSION": funnel_transitions["SWEEP_TO_EXPANSION_SHADOW"],
  294|             "unique_EXPANSION_episodes": expansion_episode_starts,
  295|             "EXPANSION_TO_RETEST": funnel_transitions["EXPANSION_TO_RETEST"],
  296|             "EXP_TO_RETEST_rate_pct_of_episodes": pct(
  297|                 funnel_transitions["EXPANSION_TO_RETEST"], expansion_episode_starts
  298|             ),
  299|             "RETEST_TO_EXECUTION": funnel_transitions["RETEST_TO_EXECUTION"],
  300|             "RETEST_TO_EXEC_rate_pct": pct(
  301|                 funnel_transitions["RETEST_TO_EXECUTION"],
  302|                 funnel_transitions["EXPANSION_TO_RETEST"],
  303|             ),
  304|             "EXECUTION_TO_RESOLUTION": funnel_transitions["EXECUTION_TO_RESOLUTION"],
  305|             "TRADE_OPENED_events": trade_events.get("TRADE_OPENED", 0),
  306|             "summary_total_setups": summary.get("total_setups"),
  307|         },
  308|         "SWEEP_TO_DISPLACEMENT_outcome": {
  309|             "qualified_transitions": funnel_transitions["SWEEP_TO_DISPLACEMENT"],
  310|             "candidates_ending_SWEEP_only": sweep_only_deaths,
  311|             "candidates_ending_after_DISPLACEMENT_only": disp_only_deaths,
  312|             "fail_by_geometry_reason": geometry_fail_gap,
  313|             "primary_observable_death_class_for_sweep_only": "RESET (mostly HTF) — see reset/candidate death tables",
  314|         },
  315|         "DISPLACEMENT_TO_EXPANSION_outcome": {
  316|             "qualified_transitions": funnel_transitions["DISPLACEMENT_TO_EXPANSION"],
  317|             "displacement_entries": disp_entries,
  318|             "implied_non_expansion": disp_entries - funnel_transitions["DISPLACEMENT_TO_EXPANSION"],
  319|             "resets_from_DISPLACEMENT": resets_from.get("DISPLACEMENT", 0),
  320|             "fail_by_geometry_reason": geometry_fail_gap,
  321|         },
  322|         "unique_EXPANSION_episodes": {
  323|             "count": len(expansions),
  324|             "ended_by": dict(exp_ended),
  325|             "qualified_retest": dict(exp_qualified),
  326|             "ended_by_retest": exp_ended.get("retest", 0),
  327|             "ended_by_reset": exp_ended.get("reset", 0),
  328|             "ended_by_expired": exp_ended.get("expired", 0),
  329|             "ended_by_eof": exp_ended.get("eof", 0),
  330|             "dwell_candles_sane": summarize_numeric([float(d) for d in durs]),
  331|             "dwell_stats_from_counter": dwell_stats,
  332|             "max_retrace_depth_abs": summarize_numeric(depths),
  333|             "ceiling_at_max": summarize_numeric(ceilings),
  334|             "distance_to_ceiling_ceiling_minus_depth": summarize_numeric(dist_to_ceil),
  335|             "interpretation": (
  336|                 f"Of {len(expansions)} expansion episodes, "
  337|                 f"{exp_ended.get('retest', 0)} qualified retest, "
  338|                 f"{exp_ended.get('reset', 0)} ended by reset, "
  339|                 f"{exp_ended.get('expired', 0)} by TTL EXPIRED. "
  340|                 "Zero TTL expiry implies candidates die by HTF/retrace reset or qualify before TTL."
  341|             ),
  342|         },
  343|         "candidate_lifecycles": {
  344|             "count": len(candidates),
  345|             "death_reasons": dict(death),
  346|             "path_prefix_counts_top": [
  347|                 {"entered_states": list(k), "count": v}
  348|                 for k, v in path_counts.most_common(20)
  349|             ],
  350|             "age_candles": summarize_numeric([float(a) for a in cand_ages]),
  351|             "single_active_candidate": True,
  352|             "evidence": "TelemetryCollector._active_candidate is singular",
  353|         },
  354|         "RETEST_TO_EXECUTION": {
  355|             "BEGIN_SOFT_CONF_events": begin_soft,
  356|             "RETEST_entries": state_entries.get("RETEST"),
  357|             "RETEST_TO_EXECUTION_transitions": funnel_transitions["RETEST_TO_EXECUTION"],
  358|             "soft_conf_decision_records": len(decisions),
  359|             "soft_conf_decision_breakdown": {
  360|                 str(k): v for k, v in dec_acc.items()
  361|             },
  362|             "soft_conf_score_actual": summarize_numeric(soft_scores),
  363|             "retest_replay_breakdown": {str(k): v for k, v in replay.items()},
  364|             "FILTER_REJECTED": dict(filter_reasons),
  365|             "resets_from_RETEST": resets_from.get("RETEST", 0),
  366|             "resets_from_EXECUTION": resets_from.get("EXECUTION", 0),
  367|             "interpretation": (
  368|                 "17 RETEST entries and 17 soft-conf decision records (all APPROVED at score gate) "
  369|                 "but only 5 RETEST→EXECUTION transitions and 1 TRADE_OPENED. "
  370|                 "12 FILTER_REJECTED off_session + retest_replay OFF_SESSION explain most non-trades; "
  371|                 "4 EXECUTION resets without RESOLUTION remain secondary residual."
  372|             ),
  373|         },
  374|         "EXECUTION_episodes": {
  375|             "EXECUTION_entries": state_entries.get("EXECUTION"),
  376|             "EXECUTION_occupancy_candles": occupancy.get("EXECUTION"),
  377|             "EXECUTION_TO_RESOLUTION": funnel_transitions["EXECUTION_TO_RESOLUTION"],
  378|             "TRADE_events": dict(trade_events),
  379|             "unique_setups_summary": summary.get("total_setups"),
  380|             "gap": (
  381|                 "5 EXECUTION state entries vs 1 RESOLUTION/TRADE_OPENED — "
  382|                 "execution occupancy includes failed/aborted execution episodes; "
  383|                 "not 5 independent counted setups."
  384|             ),
  385|         },
  386|         "resets": {
  387|             "total_RESET_events": sum(resets_from.values()),
  388|             "from_state": dict(resets_from),
  389|             "reason_classes": dict(reset_reason_classes),
  390|             "reason_top": [
  391|                 {"reason": r, "count": c} for r, c in reset_reasons.most_common(25)
  392|             ],
  393|             "gap_resets_summary": summary.get("gap_resets"),
  394|         },
  395|         "downstream_engine_rejection": {
  396|             "rejected_trades": summary.get("rejected_trades"),
  397|             "rejection_reasons": summary.get("rejection_reasons"),
  398|             "verdict": "NOT_PRIMARY",
  399|             "evidence": "summary rejected_trades=0 and empty rejection_reasons; collapse is upstream",
  400|         },
  401|         "closure_statement": {
  402|             "ROOT_CAUSE_CLASS": "UPSTREAM_CRT_CANDIDATE_COLLAPSE",
  403|             "PRIMARY_VISIBLE_BOUNDARY": "EXPANSION_TO_RETEST",
  404|             "SECONDARY_VISIBLE_BOUNDARY": "SWEEP_TO_DISPLACEMENT",
  405|             "TERTIARY_VISIBLE_BOUNDARY": "RETEST_SOFTCONF_TO_TRADE_OPENED_SESSION_FILTER",
  406|             "DOWNSTREAM_ENGINE_REJECTION": "NOT_PRIMARY",
  407|             "ARCHITECTURAL_SUPPRESSION_RISK": "SINGLE_ACTIVE_CANDIDATE + LONG_EXPANSION_DWELL + HTF_RESET",
  408|             "THRESHOLD_CHANGE_AUTHORIZED": "NO — MEASURE COMPLETE; geometry fail-reasons still NOT_INSTRUMENTED",
  409|             "NEXT_AUTHORIZED_MEASUREMENT": (
  410|                 "Optional diagnostic hooks on try_sweep_to_displacement / "
  411|                 "try_displacement_to_expansion / try_expansion_to_retest fail branches "
  412|                 "for per-reason counts (behavior-preserving, default off)"
  413|             ),
  414|         },
  415|         "authority": "research/governance diagnostic only — no production authority; no threshold change",
  416|     }
  417|     return report

### scripts.analysis.crt_funnel_diagnostic:load_jsonl  (scripts/analysis/crt_funnel_diagnostic.py:31-38)
   31| def load_jsonl(path: Path) -> list[dict]:
   32|     rows = []
   33|     if not path.exists():
   34|         return rows
   35|     for ln in path.read_text(encoding="utf-8").splitlines():
   36|         if ln.strip():
   37|             rows.append(json.loads(ln))
   38|     return rows

### scripts.analysis.crt_funnel_diagnostic:summarize_numeric  (scripts/analysis/crt_funnel_diagnostic.py:47-69)
   47| def summarize_numeric(vals: list[float]) -> dict:
   48|     if not vals:
   49|         return {"count": 0}
   50|     s = sorted(vals)
   51|     n = len(s)
   52| 
   53|     def q(p: float) -> float:
   54|         if n == 1:
   55|             return s[0]
   56|         i = min(n - 1, max(0, int(p * (n - 1))))
   57|         return s[i]
   58| 
   59|     return {
   60|         "count": n,
   61|         "min": s[0],
   62|         "p25": q(0.25),
   63|         "median": stats.median(s),
   64|         "p75": q(0.75),
   65|         "p90": q(0.90),
   66|         "p99": q(0.99) if n >= 10 else s[-1],
   67|         "max": s[-1],
   68|         "mean": round(stats.mean(s), 6),
   69|     }

### scripts.analysis.crt_funnel_diagnostic:to_md  (scripts/analysis/crt_funnel_diagnostic.py:420-506)
  420| def to_md(rep: dict) -> str:
  421|     f = rep["funnel_conversion"]
  422|     lines = [
  423|         "# CRT XAUUSD Funnel Diagnostic",
  424|         "",
  425|         f"_Generated {rep['generated_at_utc']}_  ",
  426|         f"**Run:** `{rep['run_dir']}`  ",
  427|         f"**Mode:** MEASURE ONLY — no threshold changes",
  428|         "",
  429|         "## Closure statement",
  430|         "",
  431|         "```text",
  432|     ]
  433|     for k, v in rep["closure_statement"].items():
  434|         lines.append(f"{k} = {v}")
  435|     lines += [
  436|         "```",
  437|         "",
  438|         "## Headline",
  439|         "",
  440|         f"- candles: **{rep['run_headline']['total_candles']}**",
  441|         f"- setups/approved: **{rep['run_headline']['total_setups']}** / **{rep['run_headline']['approved_trades']}**",
  442|         f"- rejected_trades: **{rep['run_headline']['rejected_trades']}** reasons={rep['run_headline']['rejection_reasons']}",
  443|         f"- gap_resets: **{rep['run_headline']['gap_resets']}**",
  444|         f"- config: `{rep['run_headline']['config_version']}`",
  445|         "",
  446|         "## Occupancy vs entries (caution)",
  447|         "",
  448|         "| State | Occupancy (candles) | Entries (transitions) |",
  449|         "|---|---:|---:|",
  450|     ]
  451|     for st in ["RANGE", "SWEEP", "DISPLACEMENT", "SHADOW_PENDING", "EXPANSION", "RETEST", "EXECUTION"]:
  452|         occ = rep["occupancy_state_distribution"].get(st)
  453|         ent = (rep.get("occupancy_vs_entries") or {}).get(st, {})
  454|         if isinstance(ent, dict):
  455|             e = ent.get("entries")
  456|         else:
  457|             e = None
  458|         lines.append(f"| {st} | {occ} | {e} |")
  459|     lines += [
  460|         "",
  461|         "## Exact transition funnel (from STATE_TRANSITION events)",
  462|         "",
  463|         "```text",
  464|         f"RANGE → SWEEP                 {f['RANGE_TO_SWEEP']}",
  465|         f"SWEEP → DISPLACEMENT          {f['SWEEP_TO_DISPLACEMENT']}  ({f['SWEEP_TO_DISP_rate_pct']}% of RANGE→SWEEP)",
  466|         f"DISPLACEMENT → EXPANSION      {f['DISPLACEMENT_TO_EXPANSION']}  ({f['DISP_TO_EXP_rate_pct']}% of SWEEP→DISP)",
  467|         f"SWEEP → EXPANSION (shadow)    {f['shadow_SWEEP_TO_EXPANSION']}",
  468|         f"unique EXPANSION episodes     {f['unique_EXPANSION_episodes']}",
  469|         f"EXPANSION → RETEST            {f['EXPANSION_TO_RETEST']}  ({f['EXP_TO_RETEST_rate_pct_of_episodes']}% of episodes)",
  470|         f"RETEST → EXECUTION            {f['RETEST_TO_EXECUTION']}  ({f['RETEST_TO_EXEC_rate_pct']}% of RETEST)",
  471|         f"EXECUTION → RESOLUTION        {f['EXECUTION_TO_RESOLUTION']}",
  472|         f"TRADE_OPENED                  {f['TRADE_OPENED_events']}",
  473|         "```",
  474|         "",
  475|         "## EXPANSION episodes",
  476|         "",
  477|         f"- count: **{rep['unique_EXPANSION_episodes']['count']}**",
  478|         f"- ended_by: `{rep['unique_EXPANSION_episodes']['ended_by']}`",
  479|         f"- dwell (sane durations): `{rep['unique_EXPANSION_episodes']['dwell_candles_sane']}`",
  480|         f"- max_retrace_depth_abs: `{rep['unique_EXPANSION_episodes']['max_retrace_depth_abs']}`",
  481|         f"- distance_to_ceiling: `{rep['unique_EXPANSION_episodes']['distance_to_ceiling_ceiling_minus_depth']}`",
  482|         f"- {rep['unique_EXPANSION_episodes']['interpretation']}",
  483|         "",
  484|         "## Candidate deaths (single active lifecycle)",
  485|         "",
  486|         f"- candidates: **{rep['candidate_lifecycles']['count']}**",
  487|         f"- death_reasons: `{rep['candidate_lifecycles']['death_reasons']}`",
  488|         "",
  489|         "## RETEST → trade residual",
  490|         "",
  491|         f"- {rep['RETEST_TO_EXECUTION']['interpretation']}",
  492|         f"- FILTER_REJECTED: `{rep['RETEST_TO_EXECUTION']['FILTER_REJECTED']}`",
  493|         f"- retest_replay: `{rep['RETEST_TO_EXECUTION']['retest_replay_breakdown']}`",
  494|         "",
  495|         "## Downstream",
  496|         "",
  497|         f"- verdict: **{rep['downstream_engine_rejection']['verdict']}**",
  498|         f"- {rep['downstream_engine_rejection']['evidence']}",
  499|         "",
  500|         "## Measurement gaps",
  501|         "",
  502|         "Per-guard geometry fail reasons (body_ratio / ATR move / wick / age / retest floor-ceiling) are "
  503|         "**NOT_INSTRUMENTED** in this telemetry set. Next optional step: default-off fail counters on try_*.",
  504|         "",
  505|     ]
  506|     return "\n".join(lines) + "\n"
TRIVIAL (omitted, <= 4 lines): pct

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

