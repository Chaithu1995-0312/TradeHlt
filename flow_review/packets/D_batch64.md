EPIC-86 TIER D batch 64 (wave D2): 11 flows, ~1375 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0041 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0041 (tier D) - root scripts.analysis.corpus_read_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _iter_py_files -> scan_file -> _unparseable_key -> _module_constants -> _literal_strings -> _TaintVisitor.__init__ -> _collect_class_self_gated
- Called from: scripts.analysis.corpus_read_census:_classify_call, scripts.analysis.corpus_read_lint:_live_findings

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.corpus_read_census:main  (scripts/analysis/corpus_read_census.py:524-563)
  524| def main(argv: list[str] | None = None) -> int:
  525|     ap = argparse.ArgumentParser(description=__doc__)
  526|     ap.add_argument("--json", type=Path, default=None, help="write the full manifest here")
  527|     ap.add_argument("--class", dest="klass", default=None,
  528|                     choices=[CLASS_CORPUS, CLASS_DERIVED, CLASS_GATED, CLASS_UNKNOWN],
  529|                     help="print only sites of this class")
  530|     args = ap.parse_args(argv)
  531| 
  532|     files = _iter_py_files()
  533|     findings: list[dict] = []
  534|     for f in files:
  535|         findings.extend(scan_file(f))
  536|     findings.sort(key=lambda r: (r["file"], r["line"], r["call"]))
  537| 
  538|     counts = {c: 0 for c in (CLASS_CORPUS, CLASS_DERIVED, CLASS_GATED, CLASS_UNKNOWN)}
  539|     for r in findings:
  540|         counts[r["class"]] = counts.get(r["class"], 0) + 1
  541| 
  542|     manifest = {
  543|         "script_version": SCRIPT_VERSION,
  544|         "files_scanned": len(files),
  545|         "counts": counts,
  546|         "findings": findings,
  547|     }
  548| 
  549|     if args.json:
  550|         args.json.parent.mkdir(parents=True, exist_ok=True)
  551|         args.json.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
  552| 
  553|     shown = [r for r in findings if args.klass is None or r["class"] == args.klass]
  554|     for r in shown:
  555|         print(f"{r['class']:<8} {r['file']}:{r['line']}  {r['call']}()  -- {r['evidence']}")
  556| 
  557|     print()
  558|     print(f"files scanned : {len(files)}")
  559|     for c in (CLASS_CORPUS, CLASS_UNKNOWN, CLASS_GATED, CLASS_DERIVED):
  560|         print(f"  {c:<8} {counts[c]}")
  561|     print()
  562|     print(f"MIGRATION SURFACE (CORPUS + UNKNOWN) = {counts[CLASS_CORPUS] + counts[CLASS_UNKNOWN]}")
  563|     return 0

### scripts.analysis.corpus_read_census:_iter_py_files  (scripts/analysis/corpus_read_census.py:111-125)
  111| def _iter_py_files() -> list[Path]:
  112|     out: list[Path] = []
  113|     for root_name in SCAN_ROOTS:
  114|         root = _ROOT / root_name
  115|         if not root.is_dir():
  116|             continue
  117|         for p in root.rglob("*.py"):
  118|             if EXCLUDE_PARTS & set(p.parts):
  119|                 continue
  120|             out.append(p)
  121|     for p in sorted(_ROOT.glob("*.py")):
  122|         if p.is_file():
  123|             out.append(p)
  124|     # Deterministic order: repo-relative posix path.
  125|     return sorted(set(out), key=lambda q: q.relative_to(_ROOT).as_posix())

### scripts.analysis.corpus_read_census:scan_file  (scripts/analysis/corpus_read_census.py:408-521)
  408| def scan_file(path: Path) -> list[dict]:
  409|     try:
  410|         if path.resolve().relative_to(_ROOT).as_posix() in _SSOT_AUTHORITY_FILES:
  411|             return []
  412|     except ValueError:
  413|         pass
  414|     try:
  415|         # utf-8-sig, not utf-8: CPython's own tokenizer accepts a leading BOM in source, so a
  416|         # BOM'd file is valid Python and must be ANALYSED, not reported. Reading it as plain
  417|         # utf-8 made ast.parse raise on the U+FEFF and the file surfaced as a <syntax-error>
  418|         # UNKNOWN -- i.e. as an unresolved corpus read -- when the scanner had in fact never
  419|         # looked inside it. 56 tracked files carry a BOM (PowerShell's Out-File default), so
  420|         # that false-positive class was large. This is a scanner-correctness fix and is NOT
  421|         # the taint-precision fix (with-statement / argparse resolution) that the Phase 3 plan
  422|         # deliberately declined: that one re-classifies REAL reads, this one stops inventing
  423|         # findings for files that were never parsed. A genuine SyntaxError still reports.
  424|         src = path.read_text(encoding="utf-8-sig")
  425|     except (OSError, UnicodeDecodeError) as exc:
  426|         rel = path.relative_to(_ROOT).as_posix()
  427|         evidence = f"read error: {exc}"
  428|         return [{
  429|             "file": rel, "line": 0, "call": "<unreadable>", "qualname": "<module>",
  430|             "durable_key": _unparseable_key(rel, "<unreadable>", evidence),
  431|             "class": CLASS_UNKNOWN, "evidence": evidence,
  432|         }]
  433|     try:
  434|         tree = ast.parse(src, filename=str(path))
  435|     except SyntaxError as exc:
  436|         rel = path.relative_to(_ROOT).as_posix()
  437|         evidence = str(exc)
  438|         return [{
  439|             "file": rel, "line": exc.lineno or 0, "call": "<syntax-error>",
  440|             "qualname": "<module>",
  441|             "durable_key": _unparseable_key(rel, "<syntax-error>", evidence),
  442|             "class": CLASS_UNKNOWN, "evidence": evidence,
  443|         }]
  444| 
  445|     consts = _module_constants(tree)
  446|     rel = path.relative_to(_ROOT).as_posix()
  447| 
  448|     # ── Pass 1: taint trace, one fresh scope per function (never shared across
  449|     # functions -- a name tainted in one function must not leak into another's). ──
  450|     # A node classified GATED here is authoritative; it is excluded from pass 2 so
  451|     # the literal/module-constant fallback never overrides a traced-through gate.
  452|     gated_lines: dict[int, str] = {}  # lineno -> evidence (adequate: reader calls
  453|                                        # essentially never share a line in this codebase)
  454| 
  455|     def _run_scope(node: ast.AST, self_gated: set[str]) -> None:
  456|         tv = _TaintVisitor(consts, self_gated)
  457|         tv.visit(node)
  458|         for call_node, _klass, evidence in tv.findings:
  459|             gated_lines[call_node.lineno] = evidence
  460| 
  461|     # Direct children of the module only (not ast.walk) -- each top-level def/class
  462|     # gets its own scope; a nested def inside one is picked up by that scope's
  463|     # `generic_visit` recursion (a reasonable approximation: a closure's locals get
  464|     # folded into its enclosing function's taint set rather than isolated, which
  465|     # only ever makes tracing MORE permissive within one already-related function).
  466|     top_level_only = [
  467|         n for n in tree.body
  468|         if not isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
  469|     ]
  470|     _run_scope(ast.Module(body=top_level_only, type_ignores=[]), set())
  471| 
  472|     for node in tree.body:
  473|         if isinstance(node, ast.ClassDef):
  474|             self_gated = _collect_class_self_gated(node)
  475|             for item in node.body:
  476|                 if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
  477|                     _run_scope(item, self_gated)
  478|         elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
  479|             _run_scope(node, set())
  480| 
  481|     # ── Pass 2: every reader call, GATED trace wins, else literal/module-const rules ──
  482|     parents = _build_parent_map(tree)
  483|     findings: list[dict] = []
  484|     for node in ast.walk(tree):
  485|         if not isinstance(node, ast.Call):
  486|             continue
  487|         name = _call_name(node)
  488|         if name not in READER_CALLS:
  489|             continue
  490|         if node.lineno in gated_lines:
  491|             klass, evidence = CLASS_GATED, gated_lines[node.lineno]
  492|         else:
  493|             klass, evidence = _classify_call(node, consts)
  494|         # `open()` is overwhelmingly non-corpus; only report it when it resolves to a corpus
  495|         # or is traced GATED (an ungated open() that turns out to read a corpus after admission
  496|         # would be worth seeing, but a GATED open() is not worth reporting as a finding).
  497|         if name == "open" and klass not in (CLASS_CORPUS,):
  498|             continue
  499|         qualname = _enclosing_qualname(node, parents)
  500|         findings.append({
  501|             "file": rel, "line": node.lineno, "call": name,
  502|             "qualname": qualname,
  503|             "durable_key": _durable_key(rel, qualname, name, node),
  504|             "class": klass, "evidence": evidence,
  505|         })
  506| 
  507|     # Disambiguate genuine content-collisions: two textually-identical reader calls (same
  508|     # qualname + call name + argument AST) in one function hash to the same durable_key --
  509|     # e.g. `DictReader(f)` opened twice in one loop body. Findings are already in ast.walk's
  510|     # (stable, source-order) traversal order, so numbering repeats in that order is stable
  511|     # across runs on an unchanged file. The FIRST occurrence's key is left untouched (only
  512|     # actual duplicates change), so a file with no collisions is byte-identical to before
  513|     # this existed.
  514|     seen: dict[str, int] = {}
  515|     for f in findings:
  516|         base = f["durable_key"]
  517|         idx = seen.get(base, 0)
  518|         seen[base] = idx + 1
  519|         if idx > 0:
  520|             f["durable_key"] = f"{base}-occ{idx}"
  521|     return findings

### scripts.analysis.corpus_read_census:_unparseable_key  (scripts/analysis/corpus_read_census.py:394-400)
  394| def _unparseable_key(rel: str, marker: str, evidence: str) -> str:
  395|     """Fallback durable_key for a file this census cannot even parse into an AST (no Call
  396|     node exists to hash). Content-based on the error message itself: a file whose syntax
  397|     error changes (fixed, or changed differently) gets a new key, same staleness semantics
  398|     as the AST-based `_durable_key` -- it just has no AST to hash instead."""
  399|     payload = "\0".join([rel, marker, evidence])
  400|     return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

### scripts.analysis.corpus_read_census:_module_constants  (scripts/analysis/corpus_read_census.py:381-391)
  381| def _module_constants(tree: ast.Module) -> dict[str, str]:
  382|     """Module-level `NAME = "literal"` assignments, for one hop of resolution."""
  383|     out: dict[str, str] = {}
  384|     for node in tree.body:
  385|         if isinstance(node, ast.Assign) and len(node.targets) == 1:
  386|             tgt = node.targets[0]
  387|             if isinstance(tgt, ast.Name):
  388|                 lits = _literal_strings(node.value)
  389|                 if len(lits) == 1:
  390|                     out[tgt.id] = lits[0]
  391|     return out

### scripts.analysis.corpus_read_census:_literal_strings  (scripts/analysis/corpus_read_census.py:138-144)
  138| def _literal_strings(node: ast.AST) -> list[str]:
  139|     """Every string literal reachable inside `node` (covers f-strings and joins)."""
  140|     out: list[str] = []
  141|     for sub in ast.walk(node):
  142|         if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
  143|             out.append(sub.value)
  144|     return out

### scripts.analysis.corpus_read_census:_collect_class_self_gated  (scripts/analysis/corpus_read_census.py:285-315)
  285| def _collect_class_self_gated(class_node: ast.ClassDef) -> set[str]:
  286|     """First pass over every method: which `self.<attr>` names are ever assigned
  287|     from a seam call or from something already known to trace to one, within that
  288|     same method's local taint (single pass per method, ignores cross-method locals
  289|     other than `self.*` -- matches the pattern actually used here)."""
  290|     gated: set[str] = set()
  291|     for item in ast.walk(class_node):
  292|         if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
  293|             continue
  294|         local_gated: set[str] = set()
  295|         for stmt in ast.walk(item):
  296|             if not isinstance(stmt, ast.Assign):
  297|                 continue
  298|             is_gated = _expr_is_gated(stmt.value)
  299|             if not is_gated:
  300|                 ref = _root_ref(stmt.value)
  301|                 if ref is not None and (ref in local_gated or ref in gated):
  302|                     is_gated = True
  303|             for tgt in stmt.targets:
  304|                 ref = _root_ref(tgt)
  305|                 if ref is None:
  306|                     continue
  307|                 if ref.startswith("self."):
  308|                     if is_gated:
  309|                         gated.add(ref)
  310|                 else:
  311|                     if is_gated:
  312|                         local_gated.add(ref)
  313|                     else:
  314|                         local_gated.discard(ref)
  315|     return gated
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.corpus_read_census:_build_parent_map  scripts/analysis/corpus_read_census.py:257  `def _build_parent_map(tree: ast.AST) -> dict:`
- scripts.analysis.corpus_read_census:_call_name  scripts/analysis/corpus_read_census.py:128  `def _call_name(node: ast.Call) -> str:`  - `pd.read_csv(...)` -> 'read_csv'; `open(...)` -> 'open'; `Foo.bar.baz()` -> 'baz'.
- scripts.analysis.corpus_read_census:_classify_call  scripts/analysis/corpus_read_census.py:340  `def _classify_call(node: ast.Call, module_consts: dict[str, str]) -> tuple[str, str]:`  - Return (classification, evidence).
- scripts.analysis.corpus_read_census:_enclosing_qualname  scripts/analysis/corpus_read_census.py:265  `def _enclosing_qualname(node: ast.AST, parents: dict) -> str:`  - module->class->function path enclosing `node` (e.g. 'CandleLoader.stream').
- scripts.analysis.corpus_read_census:_durable_key  scripts/analysis/corpus_read_census.py:276  `def _durable_key(rel: str, qualname: str, call_name: str, call_node: ast.Call) -> str:`  - Location-independent, content-sensitive finding identity. Editing the call's arguments
- scripts.analysis.corpus_read_census:_expr_is_gated  scripts/analysis/corpus_read_census.py:187  `def _expr_is_gated(node: ast.AST) -> bool:`  - True if a seam/locator call appears anywhere in `node` (e.g. the RHS of
- scripts.analysis.corpus_read_census:_root_ref  scripts/analysis/corpus_read_census.py:167  `def _root_ref(node: ast.AST) -> str | None:`  - Reduce `x`, `self.csv_path`, `guarded.filepath` to a single taint-lookup key.
TRIVIAL (omitted, <= 4 lines): _TaintVisitor.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], _run_scope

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


============================== PACKET D-0042 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0042 (tier D) - root scripts.analysis.corpus_read_lint:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> regenerate -> _live_findings -> _load_allowlist -> _display_path -> check
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.corpus_read_lint:main  (scripts/analysis/corpus_read_lint.py:183-188)
  183| def main(argv: list[str] | None = None) -> int:
  184|     ap = argparse.ArgumentParser(description=__doc__)
  185|     ap.add_argument("--regenerate", action="store_true",
  186|                      help="re-snapshot the allowlist to the current live CORPUS/UNKNOWN set")
  187|     args = ap.parse_args(argv)
  188|     return regenerate() if args.regenerate else check()

### scripts.analysis.corpus_read_lint:regenerate  (scripts/analysis/corpus_read_lint.py:124-180)
  124| def regenerate() -> int:
  125|     from datetime import datetime, timezone
  126| 
  127|     live = _live_findings()
  128|     entries = [
  129|         {"durable_key": r["durable_key"], "file": r["file"], "line": r["line"],
  130|          "qualname": r["qualname"], "call": r["call"], "class": r["class"]}
  131|         for r in live
  132|     ]
  133|     entries.sort(key=lambda e: (e["file"], e["line"]))
  134|     dupes = len(entries) - len({e["durable_key"] for e in entries})
  135|     if dupes:
  136|         raise SystemExit(f"corpus_read_lint --regenerate: {dupes} duplicate durable_key "
  137|                           "collision(s) in the live scan -- census bug, not a data problem.")
  138| 
  139|     old = _load_allowlist() if ALLOWLIST_PATH.is_file() else None
  140|     old_count = old["entry_count"] if old else 0
  141|     # Carry forward any per-entry `note` (a deliberate-exception rationale, e.g.
  142|     # "independent oracle, do not migrate") for a durable_key that survives the
  143|     # re-snapshot. --regenerate rebuilds every OTHER field from the live scan; a note is
  144|     # documentation about a DECISION already made, not derived data, and must not be
  145|     # silently erased just because the site's line number moved.
  146|     old_notes = {e["durable_key"]: e["note"] for e in (old or {}).get("entries", []) if "note" in e}
  147|     for e in entries:
  148|         if e["durable_key"] in old_notes:
  149|             e["note"] = old_notes[e["durable_key"]]
  150|     frozen_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
  151|     date_stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
  152|     out = {
  153|         "version": 2,
  154|         "description": (old or {}).get("description", (
  155|             "Shrink-only ratchet allowlist for scripts/analysis/corpus_read_lint.py. "
  156|             "Matched by durable_key (file + enclosing qualname + call name + "
  157|             "argument-expression AST dump, with a stable -occN suffix disambiguating "
  158|             "textually-identical duplicate calls in one function). The lint fails on "
  159|             "any CORPUS/UNKNOWN finding whose durable_key is not listed here -- growing "
  160|             "this list is never legitimate; shrinking it (migrate to "
  161|             "corpus_store.read(), or reclassify to GATED/DERIVED with evidence in the "
  162|             "same commit) is the only permitted edit. GATED and DERIVED sites are never "
  163|             "listed -- they are always permitted regardless of this file."
  164|         )),
  165|         "frozen_at": frozen_at,
  166|         "source_census": SOURCE_CENSUS_TEMPLATE.format(date=date_stamp),
  167|         "match_key": "durable_key",
  168|         "entry_count": len(entries),
  169|         "entries": entries,
  170|     }
  171|     ALLOWLIST_PATH.write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")
  172|     print(f"Regenerated {_display_path(ALLOWLIST_PATH)}: "
  173|           f"{old_count} -> {len(entries)} entries "
  174|           f"({'shrunk' if len(entries) < old_count else 'grew' if len(entries) > old_count else 'unchanged'} "
  175|           f"by {abs(len(entries) - old_count)}).")
  176|     if len(entries) > old_count:
  177|         print("WARNING: the allowlist GREW. --regenerate is meant to record a shrink after "
  178|               "a real migration/reclassification -- confirm this growth is legitimate "
  179|               "(new files added to the repo, not a laundered violation) before committing it.")
  180|     return 0

### scripts.analysis.corpus_read_lint:_load_allowlist  (scripts/analysis/corpus_read_lint.py:67-74)
   67| def _load_allowlist() -> dict:
   68|     if not ALLOWLIST_PATH.is_file():
   69|         raise SystemExit(
   70|             f"corpus_read_lint: {ALLOWLIST_PATH} does not exist. The ratchet has never been "
   71|             "armed for this checkout -- run with --regenerate once to create it (only after "
   72|             "confirming the current CORPUS/UNKNOWN set is the intended starting point)."
   73|         )
   74|     return json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))

### scripts.analysis.corpus_read_lint:_display_path  (scripts/analysis/corpus_read_lint.py:56-64)
   56| def _display_path(p: Path) -> str:
   57|     """`p` relative to `_ROOT` when possible, else the absolute path. Display-only formatting
   58|     must never be able to raise -- `relative_to` throws ValueError when `p` isn't under
   59|     `_ROOT` (e.g. a test monkeypatches `_ROOT` to an unrelated tmp dir), and a crash inside a
   60|     print statement is a worse failure mode than an ugly absolute path."""
   61|     try:
   62|         return p.relative_to(_ROOT).as_posix()
   63|     except ValueError:
   64|         return str(p)

### scripts.analysis.corpus_read_lint:check  (scripts/analysis/corpus_read_lint.py:84-121)
   84| def check() -> int:
   85|     allowlist = _load_allowlist()
   86|     pinned = {e["durable_key"]: e for e in allowlist["entries"]}
   87|     live = _live_findings()
   88|     live_by_key = {r["durable_key"]: r for r in live}
   89| 
   90|     new_violations = [r for r in live if r["durable_key"] not in pinned]
   91|     shrunk = [e for e in allowlist["entries"] if e["durable_key"] not in live_by_key]
   92| 
   93|     if shrunk:
   94|         print(f"INFO: {len(shrunk)} pinned site(s) no longer read a corpus directly "
   95|               "(migrated or reclassified) -- allowlist can be shrunk:")
   96|         for e in shrunk[:20]:
   97|             print(f"  [SHRUNK ] {e['file']}:{e['line']} {e['qualname']} {e['call']}()")
   98|         if len(shrunk) > 20:
   99|             print(f"  ... and {len(shrunk) - 20} more")
  100|         print(f"  Run with --regenerate to re-snapshot the allowlist to the current set.\n")
  101| 
  102|     if new_violations:
  103|         print(f"FAIL: {len(new_violations)} NEW direct corpus read(s) not in "
  104|               f"{_display_path(ALLOWLIST_PATH)}:")
  105|         for r in new_violations:
  106|             print(f"  [{r['class']:8s}] {r['file']}:{r['line']} {r['qualname']} "
  107|                   f"{r['call']}()  -- {r['evidence']}")
  108|         print(
  109|             "\nEvery corpus read must resolve through "
  110|             "data_ingestion.corpus_store.read()/corpus_gate.admit_corpus() (or one of the "
  111|             "two annotated exceptions: corpus_store.build itself, and "
  112|             "data_ingestion.clock_detector.py, which must inspect raw bytes to establish "
  113|             "clock provenance before any gate that requires it can run). If this site is "
  114|             "provably already gated or is not actually a corpus read, reclassify it with "
  115|             "evidence rather than adding it here — growing this list is never legitimate."
  116|         )
  117|         return 1
  118| 
  119|     print(f"PASS: 0 new direct corpus reads (allowlist: {len(pinned)} pinned, "
  120|           f"{len(shrunk)} shrinkable, {len(live)} live).")
  121|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.corpus_read_census:_iter_py_files  scripts/analysis/corpus_read_census.py:111  `def _iter_py_files() -> list[Path]:`
- scripts.analysis.corpus_read_census:scan_file  scripts/analysis/corpus_read_census.py:408  `def scan_file(path: Path) -> list[dict]:`
TRIVIAL (omitted, <= 4 lines): _live_findings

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


============================== PACKET D-0043 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0043 (tier D) - root scripts.analysis.crt_config_completeness_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_census
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_config_completeness_census:main  (scripts/analysis/crt_config_completeness_census.py:93-113)
   93| def main() -> int:
   94|     report = build_census()
   95|     print(f"total files            : {report['total_files']}")
   96|     print(f"COMPLETE (47/47)        : {report['complete']}")
   97|     print(f"INCOMPLETE              : {report['incomplete']}")
   98|     print(f"skipped / unreadable    : {report['skipped_or_unreadable']}")
   99|     print()
  100|     header = f"{'file':56s} {'engine':>7s} {'params':>7s} {'missing':>8s}  status"
  101|     print(header)
  102|     print("-" * len(header))
  103|     for r in report["results"]:
  104|         if r["status"] in ("COMPLETE", "INCOMPLETE"):
  105|             print(f"{r['file']:56s} {r['crt_engine_count']:>7d} {r['params_count']:>7d} "
  106|                   f"{r['missing_scalar_count']:>8d}  {r['status']}")
  107|         else:
  108|             print(f"{r['file']:56s} {'--':>7s} {'--':>7s} {'--':>8s}  {r['status']}")
  109| 
  110|     OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  111|     OUT_JSON.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
  112|     print(f"\nwrote {OUT_JSON.relative_to(ROOT)}")
  113|     return 0

### scripts.analysis.crt_config_completeness_census:build_census  (scripts/analysis/crt_config_completeness_census.py:44-90)
   44| def build_census() -> dict:
   45|     prod_dir = ROOT / "configs" / "production"
   46|     results = []
   47|     for path in sorted(prod_dir.glob("*.json")):
   48|         if path.name == "config_hash":
   49|             continue
   50|         try:
   51|             cfg = json.loads(path.read_text(encoding="utf-8"))
   52|         except (json.JSONDecodeError, OSError) as exc:
   53|             results.append({"file": path.name, "status": "UNREADABLE", "error": str(exc)})
   54|             continue
   55|         if not isinstance(cfg, dict):
   56|             results.append({"file": path.name, "status": "NOT_A_CRT_CONFIG_SHAPE"})
   57|             continue
   58|         crt_engine = cfg.get("crt_engine", {})
   59|         params = cfg.get("params", {})
   60|         engine_runner = cfg.get("engine_runner", {})
   61|         if _SKIP_IF_BOTH_EMPTY and not crt_engine and not params:
   62|             results.append({"file": path.name, "status": "SKIPPED_NOT_CRT_SHAPED"})
   63|             continue
   64| 
   65|         missing_scalar = sorted(missing_scalar_fields(crt_engine, params))
   66|         missing_nonscalar = sorted(missing_nonscalar_fields(crt_engine))
   67|         missing_external = sorted(missing_externally_owned_fields(engine_runner))
   68|         total_missing = len(missing_scalar) + len(missing_external)
   69|         results.append({
   70|             "file": path.name,
   71|             "status": "COMPLETE" if not (missing_scalar or missing_nonscalar or missing_external)
   72|                       else "INCOMPLETE",
   73|             "crt_engine_count": len(crt_engine),
   74|             "params_count": len(params),
   75|             "missing_scalar_count": total_missing,
   76|             "missing_scalar_fields": missing_scalar,
   77|             "missing_nonscalar_fields": missing_nonscalar,
   78|             "missing_externally_owned_fields": missing_external,
   79|         })
   80| 
   81|     n_complete = sum(1 for r in results if r["status"] == "COMPLETE")
   82|     n_incomplete = sum(1 for r in results if r["status"] == "INCOMPLETE")
   83|     n_skipped = sum(1 for r in results if r["status"] not in ("COMPLETE", "INCOMPLETE"))
   84|     return {
   85|         "total_files": len(results),
   86|         "complete": n_complete,
   87|         "incomplete": n_incomplete,
   88|         "skipped_or_unreadable": n_skipped,
   89|         "results": results,
   90|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_config_completeness:missing_scalar_fields  src/config_layer/crt_config_completeness.py:112  `def missing_scalar_fields(crt_engine: dict, params: dict) -> FrozenSet[str]:`  - Scalar-required fields declared in NEITHER `crt_engine` nor `params` -- these silently
- config_layer.crt_config_completeness:missing_nonscalar_fields  src/config_layer/crt_config_completeness.py:119  `def missing_nonscalar_fields(crt_engine: dict) -> FrozenSet[str]:`  - The 5 coercion-sensitive fields not declared via `crt_engine` -- declaring them via
- config_layer.crt_config_completeness:missing_externally_owned_fields  src/config_layer/crt_config_completeness.py:126  `def missing_externally_owned_fields(*sections: dict) -> FrozenSet[str]:`  - The externally-owned fields (currently just `allowed_sessions`) not declared in ANY of the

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


============================== PACKET D-0045 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0045 (tier D) - root scripts.analysis.crt_episode_number_trace:ExecutionLogCapture.emit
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExecutionLogCapture.emit -> render_parity -> full_feature_record [i] -> render_proof [i] -> render_journeys [i]
- Called from: scripts.analysis.crt_episode_number_trace:main, scripts.analysis.crt_episode_number_trace:render_episode

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_episode_number_trace:ExecutionLogCapture.emit  (scripts/analysis/crt_episode_number_trace.py:161-171)
  161|     def emit(self, record: logging.LogRecord) -> None:
  162|         m = _INVERTED_RE.search(record.getMessage())
  163|         if m:
  164|             self.inverted.append(
  165|                 {
  166|                     "direction": m.group("dir"),
  167|                     "entry": float(m.group("entry")),
  168|                     "sl": float(m.group("sl")),
  169|                     "sweep": float(m.group("sweep")),
  170|                 }
  171|             )

### scripts.analysis.crt_episode_number_trace:render_parity  (scripts/analysis/crt_episode_number_trace.py:990-1018)
  990| def render_parity(g: dict[str, Any]) -> str:
  991|     """GUARD 3 — parity promoted from an internal assert to reader-visible evidence."""
  992|     if not g.get("engine") or not g.get("parity"):
  993|         return ""
  994|     e, p = g["engine"], g["parity"]
  995|     L = [f"### Engine-parity proof — {g['direction']}", "", "```"]
  996|     L.append("ENGINE")
  997|     L.append(f"  entry     = {e['entry']}")
  998|     L.append(f"  sl_engine = {e['sl']}")
  999|     L.append(f"  source    : {e['source']}")
 1000|     L.append("")
 1001|     L.append("DERIVED")
 1002|     L.append(f"  sl_trace  = {g['sl_expr']}")
 1003|     L.append(f"            = {g['sl']:.7f}")
 1004|     L.append("")
 1005|     L.append("PARITY")
 1006|     L.append(f"  |delta_entry| = {p['delta_entry']:.3e}")
 1007|     L.append(f"  |delta_sl|    = {p['delta_sl']:.3e}")
 1008|     L.append(f"  -> {p['verdict']} @ {p['tolerance_dp']}dp")
 1009|     L.append("")
 1010|     L.append("ENGINE INVARIANT")
 1011|     L.append(f"  {g['guard']}")
 1012|     L.append(f"  {e['sl']} {'>' if g['direction'] == 'SHORT' else '<'} {e['entry']}  ->  FALSE")
 1013|     L.append("")
 1014|     L.append("CONCLUSION")
 1015|     L.append("  inverted SL -> build_trade returns None -> no Trade object")
 1016|     L.append("```")
 1017|     L.append("")
 1018|     return "\n".join(L)

### scripts.analysis.crt_episode_number_trace:full_feature_record  (scripts/analysis/crt_episode_number_trace.py:224-231)
  224| def full_feature_record(ctx: dict[str, Any], bar_index0: int) -> dict[str, Any]:
  225|     """All 39 features with ontology formula/source/value/interpretation for one bar."""
  226|     return FTR._build_bar_record(
  227|         bar_index0 + 1, ctx["df"].iloc[bar_index0], ctx["ontology_index"],
  228|         ctx["rank_df"].iloc[bar_index0], ctx["fp_cfg"], ctx["ont"], ctx["first_valid"],
  229|         ctx["snap_vol_seed"], ctx["snap_pre_norm_trend"], ctx["csv_path"], ctx["csv_sha256"],
  230|         ctx["prod_version"], ctx["lineage"], ctx["stage_provenance"], ctx["col_first_valid"],
  231|     )

### scripts.analysis.crt_episode_number_trace:render_proof  (scripts/analysis/crt_episode_number_trace.py:788-851)
  788| def render_proof(ep: dict[str, Any], arm_name: str, ctx: dict[str, Any]) -> str:
  789|     """proof.md — the compact evidence chain, one provenance class per line."""
  790|     bars = ep["bars"]
  791|     terminal = bars[-1]
  792|     g = terminal.get("geometry")
  793|     retest_bar = next((b for b in bars if b["action"] == "RETEST_CONFIRMED"), None)
  794|     sg = next((b["score_gate"] for b in reversed(bars) if b.get("score_gate")), None)
  795|     zg = next((b["feature_cluster_similarity"] for b in reversed(bars) if b.get("feature_cluster_similarity")), None)
  796|     st = (retest_bar or terminal)["state"]
  797|     sess = next((r for r in terminal["reasons"] if str(r["reason"]).startswith("off_session:")), None)
  798| 
  799|     L = [f"# Numerical proof — {ep['terminal_ts']} {ep['direction']} — arm {arm_name}", ""]
  800|     L.append("| link | class | value |")
  801|     L.append("|---|---|---|")
  802| 
  803|     if retest_bar:
  804|         o = retest_bar["ohlcv"]
  805|         L.append(f"| OHLC (retest bar {retest_bar['timestamp']}) | `OHLC` | "
  806|                  f"o={_f(o['open'],2)} h={_f(o['high'],2)} l={_f(o['low'],2)} c={_f(o['close'],2)} |")
  807|         feats = {f["name"]: f for f in consumed_features(ctx, retest_bar["bar_index"])}
  808|         br, at = feats.get("body_ratio"), feats.get("atr")
  809|         L.append(f"| feature | `FEATURE` | body_ratio={_f((br or {}).get('value'))} "
  810|                  f"({(br or {}).get('fm_id')}), atr={_f((at or {}).get('value'))} "
  811|                  f"({(at or {}).get('fm_id')}) |")
  812|     rng = st.get("active_range")
  813|     if rng:
  814|         L.append(f"| CRT state | `STATE` | active_range h_ref={_f(rng['h_ref'])} "
  815|                  f"l_ref={_f(rng['l_ref'])} |")
  816|     L.append(f"| RETEST | `ENGINE` | RETEST_CONFIRMED @ "
  817|              f"{retest_bar['timestamp'] if retest_bar else '—'} |")
  818|     if sg:
  819|         L.append(f"| score | `ENGINE` | approve_with_soft_conf -> approved={sg['approved']}, "
  820|                  f"final_S={sg['final_S']:.6f} |")
  821|     if zg:
  822|         L.append(f"| zone | `ENGINE/DERIVED` | {zg['how']}: "
  823|                  + (f"mid={_f(zg.get('mid'))} vs entry={_f(zg.get('entry'))} -> "
  824|                     f"{'PASS' if zg['passed'] else 'STOP'}" if zg["how"] == "DERIVED"
  825|                     else str(zg.get("reason"))) + " |")
  826|     if sess:
  827|         L.append(f"| session | `ENGINE` (OBSERVED) | {sess['reason']} -> STOP |")
  828|     elif g:
  829|         L.append("| session | INFERRED_BY_ORDER | no rejection emitted; build_trade was called |")
  830| 
  831|     if g:
  832|         L.append(f"| entry | `STATE` | state.retest_candle.close = {_f(g['entry'])} |")
  833|         ext = "disp_high" if g["direction"] == "SHORT" else "disp_low"
  834|         L.append(f"| displacement extreme | `STATE` | state.displacement_candle."
  835|                  f"{'high' if g['direction']=='SHORT' else 'low'} = {_f(g[ext])} |")
  836|         L.append(f"| ATR | `STATE` | atr_abs @ soft-conf bar {terminal['timestamp']} = "
  837|                  f"{_f(g['atr_abs'])} |")
  838|         L.append(f"| buffer | `CONFIG` | crt_engine.sl_atr_buffer = {_f(g['sl_atr_buffer'])} |")
  839|         L.append(f"| SL | `DERIVED` | {g['sl_expr']} = {g['sl']:.7f} |")
  840|         if g.get("engine"):
  841|             L.append(f"| engine SL | `ENGINE` | {g['engine']['sl']} |")
  842|             L.append(f"| parity | `DERIVED`↔`ENGINE` | |delta|="
  843|                      f"{g['parity']['delta_sl']:.3e} -> {g['parity']['verdict']} @5dp |")
  844|         L.append(f"| invariant | `ENGINE` | {g['guard']} -> "
  845|                  f"{'FALSE' if g.get('inverted') else 'TRUE'} |")
  846|         L.append("| conclusion | | build_trade -> None -> no Trade object |")
  847|     L.append("")
  848|     if g:
  849|         L.append(render_parity(g))
  850|     L.append(SCOPE_NOTE)
  851|     return "\n".join(L)

### scripts.analysis.crt_episode_number_trace:render_journeys  (scripts/analysis/crt_episode_number_trace.py:740-776)
  740| def render_journeys(all_eps: list[dict[str, Any]]) -> str:
  741|     """journeys.md — the two arms of each setup side by side."""
  742|     L = ["# Causal journeys — A0 (observed production path) vs A3 (counterfactual)", ""]
  743|     L.append("Each rung carries **how it is known**, ordered strongest first: "
  744|              "`OBSERVED` > `DERIVED` > `INFERRED_BY_ORDER`.")
  745|     L.append("")
  746|     L.append("A session **rejection** is OBSERVED — the engine emits the reason and "
  747|              "`session_name`. A session **pass** is INFERRED_BY_ORDER — nothing is emitted; it is "
  748|              "known only because `build_trade` was subsequently called. These are not "
  749|              "interchangeable and the report never renders the second as the first.")
  750|     L.append("")
  751| 
  752|     by_setup: dict[str, dict[str, Any]] = {}
  753|     for e in all_eps:
  754|         by_setup.setdefault(e["terminal_ts"], {})[e["arm"]] = e
  755| 
  756|     for ts, arms in sorted(by_setup.items()):
  757|         any_ep = next(iter(arms.values()))
  758|         L.append(f"## {ts} — {any_ep['direction']}")
  759|         L.append("")
  760|         for arm_name in sorted(arms):
  761|             ep = arms[arm_name]
  762|             L.append(f"**{arm_name}** — terminal: `{ep['terminal_action']}`")
  763|             L.append("")
  764|             L.append(render_ladder(ep, arm_name, ep.get("_arm")))
  765|         L.append("")
  766| 
  767|     L.append("---")
  768|     L.append("")
  769|     L.append("## The point")
  770|     L.append("")
  771|     L.append("**A3 did not turn the RETEST into a trade. It moved the same episode to the next "
  772|              "binding gate.** Opening the session gate exposed `build_trade`, where the stop "
  773|              "geometry is inverted and no `Trade` object is produced.")
  774|     L.append("")
  775|     L.append(SCOPE_NOTE)
  776|     return "\n".join(L)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.crt_episode_number_trace:_f  scripts/analysis/crt_episode_number_trace.py:711  `def _f(v: Any, nd: int = 6) -> str:`
- scripts.analysis.crt_episode_number_trace:consumed_features  scripts/analysis/crt_episode_number_trace.py:234  `def consumed_features(ctx: dict[str, Any], bar_index0: int) -> list[dict[str, Any]]:`  - The CRT-consumed subset: name, value, FM id, formula.
- scripts.analysis.crt_episode_number_trace:render_ladder  scripts/analysis/crt_episode_number_trace.py:722  `def render_ladder(ep: dict[str, Any], arm_name: str, arm=None) -> str:`  - GUARD 2 — the causal journey as a ladder, every rung showing HOW it is known.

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


============================== PACKET D-0052 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0052 (tier D) - root scripts.analysis.crt_local_math_authority_probe:main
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
### scripts.analysis.crt_local_math_authority_probe:main  (scripts/analysis/crt_local_math_authority_probe.py:25-175)
   25| def main() -> int:
   26|     csv = _ROOT / "data" / "mt5" / "XAUUSD_M15.csv"
   27|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   28|     df = _corpus_load(csv, sequence_check=False).frame()
   29|     df.columns = [c.lower() for c in df.columns]
   30|     if "timestamp" not in df.columns:
   31|         df = df.rename(columns={df.columns[0]: "timestamp"})
   32|     df = df.iloc[:2000].copy()
   33| 
   34|     body_errs = []
   35|     wick_errs = []
   36|     for _, r in df.iterrows():
   37|         o, h, l, c = map(float, (r.open, r.high, r.low, r.close))
   38|         candle = Candle(
   39|             timestamp=str(r.timestamp), open=o, high=h, low=l, close=c, volume=0.0
   40|         )
   41|         body_errs.append(abs(candle.body_ratio - cm.body_ratio(o, h, l, c)))
   42|         wick_errs.append(abs(candle.wick_size - cm.candle_range(h, l)))
   43| 
   44|     # Pipeline absolute ATR raw + relative atr
   45|     work = df.copy()
   46|     tr1 = work["high"] - work["low"]
   47|     tr2 = (work["high"] - work["close"].shift(1)).abs()
   48|     tr3 = (work["low"] - work["close"].shift(1)).abs()
   49|     work["true_range"] = np.maximum(tr1, np.maximum(tr2, tr3))
   50|     work["atr_14_raw"] = work["true_range"].rolling(14).mean()
   51| 
   52|     # CRT-style expanding absolute ATR on full series (SMA last 14 TRs)
   53|     closes = work["close"].astype(float).values
   54|     highs = work["high"].astype(float).values
   55|     lows = work["low"].astype(float).values
   56|     trs = []
   57|     for i in range(1, len(work)):
   58|         trs.append(
   59|             max(
   60|                 highs[i] - lows[i],
   61|                 abs(highs[i] - closes[i - 1]),
   62|                 abs(lows[i] - closes[i - 1]),
   63|             )
   64|         )
   65|     crt_abs = [np.nan]
   66|     for i in range(len(trs)):
   67|         w = trs[max(0, i + 1 - 14) : i + 1]
   68|         crt_abs.append(float(np.mean(w)))
   69|     work["crt_atr_abs_fullseries"] = crt_abs
   70| 
   71|     # Compare atr_14_raw vs crt absolute full-series
   72|     both = work.dropna(subset=["atr_14_raw"]).copy()
   73|     abs_err = (both["atr_14_raw"] - both["crt_atr_abs_fullseries"]).abs()
   74|     rel_from_abs = both["crt_atr_abs_fullseries"] / both["close"]
   75| 
   76|     pipe = FeaturePipeline(df.copy())
   77|     en, _ = pipe.run()
   78|     en = en.copy()
   79|     en["timestamp"] = en["timestamp"].astype(str)
   80|     work["timestamp"] = work["timestamp"].astype(str)
   81|     # merge relative atr vs abs/close
   82|     m = en.merge(
   83|         work[["timestamp", "atr_14_raw", "crt_atr_abs_fullseries"]],
   84|         on="timestamp",
   85|         how="inner",
   86|     )
   87|     m["crt_abs_over_close"] = m["crt_atr_abs_fullseries"] / m["close"]
   88|     m["pipe_times_close"] = m["atr"] * m["close"]
   89| 
   90|     # EMA CRT 2/5 vs pipeline 9/21
   91|     ef = es = 0.0
   92|     crt_ef, crt_es = [], []
   93|     for i, cl in enumerate(closes):
   94|         if i == 0 or ef == 0.0:
   95|             ef = es = float(cl)
   96|         else:
   97|             af, as_ = 2.0 / 3.0, 2.0 / 6.0
   98|             ef = float(cl) * af + ef * (1 - af)
   99|             es = float(cl) * as_ + es * (1 - as_)
  100|         crt_ef.append(ef)
  101|         crt_es.append(es)
  102|     work["crt_ema2"] = crt_ef
  103|     work["crt_ema5"] = crt_es
  104|     m2 = en.merge(work[["timestamp", "crt_ema2", "crt_ema5"]], on="timestamp", how="inner")
  105| 
  106|     # pandas ewm 9/21 check
  107|     e9 = pd.Series(closes).ewm(span=9, adjust=False).mean().values
  108|     e21 = pd.Series(closes).ewm(span=21, adjust=False).mean().values
  109|     ts_i = {str(t): i for i, t in enumerate(work["timestamp"].astype(str))}
  110|     idx = [ts_i[str(t)] for t in en["timestamp"].astype(str)]
  111|     pipe_vs_ewm9 = np.max(np.abs(en["ema_fast"].values - e9[idx]))
  112|     pipe_vs_ewm21 = np.max(np.abs(en["ema_slow"].values - e21[idx]))
  113| 
  114|     out = {
  115|         "schema_id": "CRT_LOCAL_MATH_AUTHORITY_PROBE_V1",
  116|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  117|         "task_class": "OBSERVATION_ONLY",
  118|         "corpus": "data/mt5/XAUUSD_M15.csv",
  119|         "sample_bars": int(len(df)),
  120|         "body_ratio": {
  121|             "crt_vs_candle_math_max_abs_err": float(max(body_errs)),
  122|             "interpretation": "CRT Candle.body_ratio already FM-010/candle_math bound",
  123|         },
  124|         "wick_size": {
  125|             "crt_vs_candle_math_max_abs_err": float(max(wick_errs)),
  126|             "interpretation": "CRT Candle.wick_size already FM-002/candle_range bound",
  127|         },
  128|         "atr": {
  129|             "pipeline_feature_atr_semantics": "close_relative = atr_14_raw / close",
  130|             "pipeline_atr_14_raw_semantics": "absolute SMA of true_range window 14",
  131|             "crt_atr_semantics": "absolute SMA of TR over last atr_period (default 14) on engine buffer",
  132|             "fullseries_atr_14_raw_vs_crt_abs_max_err": float(abs_err.max()),
  133|             "fullseries_atr_14_raw_vs_crt_abs_mean_err": float(abs_err.mean()),
  134|             "pipe_atr_vs_crt_abs_over_close_max_err": float(
  135|                 (m["atr"] - m["crt_abs_over_close"]).abs().max()
  136|             ),
  137|             "pipe_atr_times_close_vs_crt_abs_max_err": float(
  138|                 (m["pipe_times_close"] - m["crt_atr_abs_fullseries"]).abs().max()
  139|             ),
  140|             "note": (
  141|                 "Full-series absolute SMA-TR14 matches atr_14_raw exactly by construction "
  142|                 "when TR definitions align; CRT engine buffer may still diverge from full-series. "
  143|                 "Canonical feature name 'atr' is relative — not CRT absolute."
  144|             ),
  145|         },
  146|         "ema": {
  147|             "crt_defaults": {"ema_fast": 2, "ema_slow": 5, "alpha": "2/(N+1)"},
  148|             "pipeline": {"ema_fast_span": 9, "ema_slow_span": 21, "adjust": False},
  149|             "pipe_ema_fast_vs_ewm9_max_err": float(pipe_vs_ewm9),
  150|             "pipe_ema_slow_vs_ewm21_max_err": float(pipe_vs_ewm21),
  151|             "pipe_ema_fast_vs_crt_ema2_max_err": float(
  152|                 (m2["ema_fast"] - m2["crt_ema2"]).abs().max()
  153|             ),
  154|             "pipe_ema_slow_vs_crt_ema5_max_err": float(
  155|                 (m2["ema_slow"] - m2["crt_ema5"]).abs().max()
  156|             ),
  157|             "note": "Period mismatch is intentional product difference, not a failed equality proof",
  158|         },
  159|     }
  160|     out_path = (
  161|         _ROOT
  162|         / "docs"
  163|         / "governance"
  164|         / "crt_local_math_authority_resolution_v1"
  165|         / "CRT_LOCAL_MATH_AUTHORITY_PROBE_V1.json"
  166|     )
  167|     out_path.parent.mkdir(parents=True, exist_ok=True)
  168|     out_path.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
  169|     print(json.dumps({"wrote": str(out_path), "summary": {
  170|         "body_max_err": out["body_ratio"]["crt_vs_candle_math_max_abs_err"],
  171|         "wick_max_err": out["wick_size"]["crt_vs_candle_math_max_abs_err"],
  172|         "atr_raw_vs_crt_fullseries_max": out["atr"]["fullseries_atr_14_raw_vs_crt_abs_max_err"],
  173|         "ema_pipe9_vs_crt2_max": out["ema"]["pipe_ema_fast_vs_crt_ema2_max_err"],
  174|     }}, indent=2))
  175|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], config_layer.crt_engine_v2.Candle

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


============================== PACKET D-0057 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0057 (tier D) - root scripts.analysis.daily_crypto_structure:analyse_daily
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): analyse_daily -> load_opportunities
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.daily_crypto_structure:analyse_daily  (scripts/analysis/daily_crypto_structure.py:15-96)
   15| def analyse_daily(log_path: Path, output_csv: Path = None):
   16|     daily = defaultdict(lambda: {
   17|         "date": None,
   18|         "long": 0, "short": 0,
   19|         "tp_hits": 0, "sl_hits": 0, "timeouts": 0,
   20|         "sum_rr": 0.0,
   21|         "sweep": 0,
   22|         "double_sweep": 0,
   23|         "displacement": 0,      # disp_strength > 0.8
   24|         "retest_depth_sum": 0.0,
   25|         "retest_count": 0,
   26|         "regime_sum": 0.0,
   27|         "volatility_ratio_sum": 0.0,
   28|         "trend_bias_sum": 0.0
   29|     })
   30| 
   31|     for rec in load_opportunities(log_path):
   32|         ts = datetime.fromisoformat(rec["timestamp"])
   33|         date = ts.date()
   34|         d = daily[date]
   35|         d["date"] = date
   36|         d["long" if rec["direction"] == "long" else "short"] += 1
   37|         outcome = rec["outcome"]
   38|         if outcome == "TP_HIT":
   39|             d["tp_hits"] += 1
   40|         elif outcome == "SL_HIT":
   41|             d["sl_hits"] += 1
   42|         else:
   43|             d["timeouts"] += 1
   44|         d["sum_rr"] += rec["rr_achieved"]
   45| 
   46|         feats = rec.get("features", {})
   47|         if feats:
   48|             if feats.get("sweep_detected", 0) > 0:
   49|                 d["sweep"] += 1
   50|             if feats.get("double_sweep", 0) > 0:
   51|                 d["double_sweep"] += 1
   52|             if feats.get("disp_strength", 0) > 0.8:
   53|                 d["displacement"] += 1
   54|             retest = feats.get("retest_depth", 0)
   55|             if retest > 0:
   56|                 d["retest_depth_sum"] += retest
   57|                 d["retest_count"] += 1
   58|             d["regime_sum"] += feats.get("volatility_regime", 0)
   59|             d["volatility_ratio_sum"] += feats.get("volatility_ratio", 0)
   60|             d["trend_bias_sum"] += feats.get("trend_bias", 0)
   61| 
   62|     rows = []
   63|     for date, d in sorted(daily.items()):
   64|         total = d["long"] + d["short"]
   65|         wins = d["tp_hits"]
   66|         losses = d["sl_hits"]
   67|         win_rate = wins / (wins + losses) if (wins+losses) > 0 else 0
   68|         avg_rr = d["sum_rr"] / total if total > 0 else 0
   69|         retest_avg = d["retest_depth_sum"] / d["retest_count"] if d["retest_count"] > 0 else 0
   70|         regime_avg = d["regime_sum"] / total if total > 0 else 0
   71|         vol_avg = d["volatility_ratio_sum"] / total if total > 0 else 0
   72|         trend_avg = d["trend_bias_sum"] / total if total > 0 else 0
   73| 
   74|         rows.append({
   75|             "date": date,
   76|             "total_opps": total,
   77|             "long": d["long"],
   78|             "short": d["short"],
   79|             "win_rate": round(win_rate, 3),
   80|             "avg_rr": round(avg_rr, 3),
   81|             "tp_hits": wins,
   82|             "sl_hits": losses,
   83|             "timeouts": d["timeouts"],
   84|             "sweep_count": d["sweep"],
   85|             "double_sweep": d["double_sweep"],
   86|             "displacement_count": d["displacement"],
   87|             "retest_avg_depth": round(retest_avg, 4),
   88|             "avg_regime": round(regime_avg, 2),
   89|             "avg_volatility_ratio": round(vol_avg, 3),
   90|             "avg_trend_bias": round(trend_avg, 3)
   91|         })
   92|     df = pd.DataFrame(rows)
   93|     if output_csv:
   94|         df.to_csv(output_csv, index=False)
   95|         print(f"Saved {len(df)} days to {output_csv}")
   96|     return df
TRIVIAL (omitted, <= 4 lines): load_opportunities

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


============================== PACKET D-0060 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0060 (tier D) - root scripts.analysis.early_invalidation_exectrade_ab:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> _equity_curve -> _return_metrics -> _risk_metrics -> _print
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.early_invalidation_exectrade_ab:main  (scripts/analysis/early_invalidation_exectrade_ab.py:189-209)
  189| def main(argv=None) -> int:
  190|     ap = argparse.ArgumentParser(description=__doc__)
  191|     ap.add_argument("--trades", required=True, type=Path)
  192|     ap.add_argument("--csv", required=True, type=Path)
  193|     ap.add_argument("--instrument", required=True)
  194|     ap.add_argument("--k", type=int, default=3)
  195|     ap.add_argument("--risk-pct", type=float, default=0.01)
  196|     ap.add_argument("--trail-mult", type=float, default=0.5)
  197|     ap.add_argument("--horizon", type=int, default=40)
  198|     ap.add_argument("--output", type=Path, default=None)
  199|     args = ap.parse_args(argv)
  200| 
  201|     out = args.output or (Path("results/analysis") /
  202|                           f"early_invalidation_exectrade_ab_{args.instrument}.json")
  203|     out.parent.mkdir(parents=True, exist_ok=True)
  204|     d = run(args.trades, args.csv, k=args.k, risk_pct=args.risk_pct,
  205|             trail_mult=args.trail_mult, horizon=max(args.horizon, args.k + 1))
  206|     out.write_text(json.dumps(d, indent=2), encoding="utf-8")
  207|     _print(args.instrument, d)
  208|     print(f"\nOUTPUT:exectrade_ab:{out.resolve()}")
  209|     return 0

### scripts.analysis.early_invalidation_exectrade_ab:run  (scripts/analysis/early_invalidation_exectrade_ab.py:101-162)
  101| def run(trades_csv: Path, candle_csv: Path, *, k: int, risk_pct: float,
  102|         trail_mult: float, horizon: int) -> dict:
  103|     ts, highs, lows, closes = load_candles(candle_csv)
  104|     idx = {t: i for i, t in enumerate(ts)}
  105|     rows = list(_csv.DictReader(trades_csv.open(encoding="utf-8")))
  106| 
  107|     control_rr, treat_rr = [], []
  108|     n_cut = cut_winners = cut_losers = ts_miss = 0
  109|     saved = forgone = 0.0
  110| 
  111|     for r in rows:
  112|         direction = r["direction"].strip().lower()
  113|         entry = float(r["entry_fill"]); sl = float(r["sl"])
  114|         rd = abs(entry - sl)
  115|         natural_net = float(r["pnl_rr_net"])
  116|         dur_actual = int(float(r.get("duration_candles", 0)))
  117|         tp = float(r.get("tp2") or r.get("tp1") or (entry + 2 * rd if direction == "long" else entry - 2 * rd))
  118|         t = r["opened_at"].strip().replace("T", " ")
  119|         i = idx.get(t)
  120|         treat_net = natural_net
  121|         if i is not None and rd > 0:
  122|             end = min(i + 1 + horizon, len(highs))
  123|             bars = [(highs[j], lows[j], closes[j]) for j in range(i + 1, end)]
  124|             nat = simulate_with_timing(direction, entry, sl, tp, bars, rd, trail_mult=trail_mult)
  125|             reached_by_k = nat["time_to_025R"] is not None and nat["time_to_025R"] <= k
  126|             # Rule fires iff the (actual) trade survived past K and never +0.25R by K.
  127|             if dur_actual > k and not reached_by_k:
  128|                 ei = i + k
  129|                 if ei < len(closes):
  130|                     ec = closes[ei]
  131|                     exit_raw = (ec - entry) / rd if direction == "long" else (entry - ec) / rd
  132|                     delta = exit_raw - nat["rr_achieved"]
  133|                     treat_net = natural_net + delta
  134|                     n_cut += 1
  135|                     if natural_net > 0:
  136|                         cut_winners += 1; forgone += -delta
  137|                     else:
  138|                         cut_losers += 1; saved += delta
  139|         else:
  140|             ts_miss += 1
  141|         control_rr.append(natural_net)
  142|         treat_rr.append(treat_net)
  143| 
  144|     ctrl_curve = _equity_curve(control_rr, risk_pct)
  145|     treat_curve = _equity_curve(treat_rr, risk_pct)
  146|     return {
  147|         "schema": "early_invalidation_exectrade_ab_v1",
  148|         "status": "DIRECTIONAL EVIDENCE — NOT PRODUCTION EVIDENCE (research-complete / production-pending)",
  149|         "generated_at": datetime.now(timezone.utc).isoformat(),
  150|         "trades_csv": str(trades_csv), "candle_csv": str(candle_csv),
  151|         "params": {"k": k, "risk_pct": risk_pct, "trail_mult": trail_mult,
  152|                    "horizon": horizon, "method": "offline direct-effect; ignores capital recycling"},
  153|         "counts": {"n_trades": len(rows), "ts_miss": ts_miss, "n_cut": n_cut,
  154|                    "cut_winners": cut_winners, "cut_losers": cut_losers},
  155|         "headline_net_rr": {
  156|             "rr_saved_on_cut_losers": round(saved, 4),
  157|             "rr_forgone_on_cut_winners": round(forgone, 4),
  158|             "net_rr_impact": round(saved - forgone, 4),
  159|         },
  160|         "control": {**_return_metrics(control_rr), **_risk_metrics(ctrl_curve)},
  161|         "treatment": {**_return_metrics(treat_rr), **_risk_metrics(treat_curve)},
  162|     }

### scripts.analysis.early_invalidation_exectrade_ab:_equity_curve  (scripts/analysis/early_invalidation_exectrade_ab.py:49-55)
   49| def _equity_curve(rrs: list, risk_pct: float, initial: float = 100_000.0) -> list:
   50|     cap = initial
   51|     curve = [cap]
   52|     for rr in rrs:
   53|         cap *= (1.0 + risk_pct * rr)
   54|         curve.append(cap)
   55|     return curve

### scripts.analysis.early_invalidation_exectrade_ab:_return_metrics  (scripts/analysis/early_invalidation_exectrade_ab.py:88-98)
   88| def _return_metrics(rrs: list) -> dict:
   89|     n = len(rrs)
   90|     wins = [r for r in rrs if r > 0]
   91|     losses = [r for r in rrs if r <= 0]
   92|     return {
   93|         "n": n,
   94|         "expectancy_R": round(sum(rrs) / n, 4) if n else 0.0,
   95|         "win_rate": round(len(wins) / n, 4) if n else 0.0,
   96|         "winner_avg_R": round(sum(wins) / len(wins), 4) if wins else 0.0,
   97|         "loser_avg_R": round(sum(losses) / len(losses), 4) if losses else 0.0,
   98|     }

### scripts.analysis.early_invalidation_exectrade_ab:_risk_metrics  (scripts/analysis/early_invalidation_exectrade_ab.py:58-85)
   58| def _risk_metrics(curve: list) -> dict:
   59|     initial, final = curve[0], curve[-1]
   60|     peak = curve[0]
   61|     max_dd = 0.0
   62|     dd_sq_sum = 0.0
   63|     under = 0
   64|     longest = cur = 0
   65|     for eq in curve:
   66|         peak = max(peak, eq)
   67|         dd = (peak - eq) / peak if peak > 0 else 0.0
   68|         max_dd = max(max_dd, dd)
   69|         dd_sq_sum += (dd * 100.0) ** 2
   70|         if dd > 1e-9:
   71|             under += 1
   72|             cur += 1
   73|             longest = max(longest, cur)
   74|         else:
   75|             cur = 0
   76|     total_return = (final - initial) / initial
   77|     ulcer = math.sqrt(dd_sq_sum / len(curve))
   78|     return {
   79|         "total_return_pct": round(total_return, 4),
   80|         "max_drawdown_pct": round(max_dd, 4),
   81|         "recovery_factor": round(total_return / max_dd, 3) if max_dd > 1e-9 else None,
   82|         "ulcer_index": round(ulcer, 3),
   83|         "time_under_water_frac": round(under / len(curve), 4),
   84|         "longest_underwater_run": longest,
   85|     }

### scripts.analysis.early_invalidation_exectrade_ab:_print  (scripts/analysis/early_invalidation_exectrade_ab.py:165-186)
  165| def _print(inst: str, d: dict):
  166|     c, t, h, cc = d["control"], d["treatment"], d["headline_net_rr"], d["counts"]
  167|     print(f"\n############ {inst}  EXECUTED-TRADE A/B (k={d['params']['k']}, N={cc['n_trades']}) ############")
  168|     print(f"** {d['status']} **")
  169|     print(f"Cut {cc['n_cut']} trades ({cc['cut_losers']} losers, {cc['cut_winners']} winners) | ts_miss={cc['ts_miss']}")
  170|     print(f"  RR saved on cut losers   = {h['rr_saved_on_cut_losers']:>+8.3f}R")
  171|     print(f"  RR forgone on cut winners= {-h['rr_forgone_on_cut_winners']:>+8.3f}R")
  172|     print(f"  NET RR impact            = {h['net_rr_impact']:>+8.3f}R")
  173|     def line(name, kc, kt, fmt="{:>+9.4f}"):
  174|         cv, tv = c.get(kc), t.get(kt)
  175|         sc = fmt.format(cv) if isinstance(cv, (int, float)) else str(cv)
  176|         st = fmt.format(tv) if isinstance(tv, (int, float)) else str(tv)
  177|         print(f"  {name:<24} {sc} -> {st}")
  178|     print("control -> treatment:")
  179|     line("Expectancy_R", "expectancy_R", "expectancy_R")
  180|     line("Win rate", "win_rate", "win_rate")
  181|     line("Winner avg RR (guard)", "winner_avg_R", "winner_avg_R")
  182|     line("Total return", "total_return_pct", "total_return_pct")
  183|     line("Max drawdown (PRIMARY)", "max_drawdown_pct", "max_drawdown_pct")
  184|     line("Recovery factor", "recovery_factor", "recovery_factor", "{:>9.3f}")
  185|     line("Ulcer index", "ulcer_index", "ulcer_index", "{:>9.3f}")
  186|     line("Time under water", "time_under_water_frac", "time_under_water_frac")
STUBS (callees outside this flow - signature + first docstring line only)
- replay.timing_reconstructor:load_candles  src/replay/timing_reconstructor.py:175  `def load_candles(csv_path: "str | Path") -> Tuple[List[str], List[float],`  - Load an M15 OHLCV CSV the same way the scanner does (lowercased headers,
- replay.timing_reconstructor:simulate_with_timing  src/replay/timing_reconstructor.py:71  `def simulate_with_timing(direction: str, entry: float, sl: float, tp: float,`  - Forward-walk a single trade with a trailing stop, returning the legacy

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


============================== PACKET D-0061 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0061 (tier D) - root scripts.analysis.exit_model_band:main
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
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.exit_model_band:main  (scripts/analysis/exit_model_band.py:29-57)
   29| def main() -> int:
   30|     ap = argparse.ArgumentParser(description="Dual-bound exit-model band report")
   31|     ap.add_argument("--instrument", default="BNBUSDT")
   32|     ap.add_argument("--csv", default=None, help="OHLCV CSV (default: data/<instrument>_M15.csv)")
   33|     ap.add_argument("--output", default=str(_ROOT / "reports" / "exit_model_band.json"))
   34|     args = ap.parse_args()
   35| 
   36|     csv_path = args.csv or str(_ROOT / "data" / f"{args.instrument}_M15.csv")
   37|     band = compute_exit_model_band(csv_path, args.instrument)
   38| 
   39|     out = Path(args.output)
   40|     out.parent.mkdir(parents=True, exist_ok=True)
   41|     out.write_text(json.dumps(band, indent=2, sort_keys=True), encoding="utf-8")
   42| 
   43|     ir = band.get("inflation_ratio")
   44|     safe_print(f"  {args.instrument}  governing=intrabar_touch")
   45|     safe_print(f"    PF        close_only={band['pf_close_only']:.3f}  "
   46|                f"intrabar={band['pf_intrabar']:.3f}  "
   47|                f"inflation_ratio={ir if ir is not None else band.get('note')}")
   48|     safe_print(f"    expectancy close_only={band['expectancy_close_only']:.4f}  "
   49|                f"intrabar={band['expectancy_intrabar']:.4f}")
   50|     safe_print(f"    win_rate  close_only={band['win_rate_close_only']:.3f}  "
   51|                f"intrabar={band['win_rate_intrabar']:.3f}")
   52|     safe_print(f"    trades    close_only={band['trade_count_close_only']}  "
   53|                f"intrabar={band['trade_count_intrabar']}")
   54|     safe_print(f"    total_ret close_only={band['total_return_close_only']:.4f}  "
   55|                f"intrabar={band['total_return_intrabar']:.4f}")
   56|     safe_print(f"\n  band report -> {out}")
   57|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.exit_model_band:compute_exit_model_band  src/runtime/exit_model_band.py:111  `def compute_exit_model_band(`  - Run the backtest under both exit models and return the oracle-verified band.
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.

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


============================== PACKET D-0062 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0062 (tier D) - root scripts.analysis.export_xauusd_window:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> export_window -> _guarded_csv -> _out_name
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.export_xauusd_window:main  (scripts/analysis/export_xauusd_window.py:131-148)
  131| def main() -> None:
  132|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  133|     ap.add_argument(
  134|         "--months", type=int, default=DEFAULT_MONTHS,
  135|         help=f"trailing window length in calendar months (default: {DEFAULT_MONTHS})",
  136|     )
  137|     ap.add_argument(
  138|         "--output-dir", type=Path, default=Path(DEFAULT_OUTPUT_DIR),
  139|         help=f"destination directory (default: {DEFAULT_OUTPUT_DIR})",
  140|     )
  141|     ap.add_argument(
  142|         "--format", choices=("xlsx", "csv", "both"), default="xlsx",
  143|         help="output format; csv is the backtest-ingestible one (default: xlsx)",
  144|     )
  145|     args = ap.parse_args()
  146|     if args.months < 1:
  147|         raise SystemExit("--months must be >= 1")
  148|     export_window(args.months, args.output_dir, args.format)

### scripts.analysis.export_xauusd_window:export_window  (scripts/analysis/export_xauusd_window.py:87-128)
   87| def export_window(months: int, output_dir: Path, fmt: str = "xlsx") -> list[Path]:
   88|     """Slice the trailing *months* of the frozen candidate and write it out.
   89| 
   90|     Returns the written paths. The filename carries the ACTUAL first/last dates present
   91|     in the slice, not the requested cutoff — gold has weekend/holiday gaps, so the two
   92|     differ and the data bounds are what a reader needs.
   93|     """
   94|     csv_path = _guarded_csv()
   95|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   96|     df = _corpus_load(csv_path, sequence_check=False).frame(parse_dates=["timestamp"])
   97| 
   98|     last_ts = df["timestamp"].max()
   99|     cutoff = last_ts - pd.DateOffset(months=months)
  100|     window = df[df["timestamp"] >= cutoff].reset_index(drop=True)
  101|     if window.empty:
  102|         raise SystemExit(f"empty window: no rows at/after {cutoff} (corpus ends {last_ts})")
  103| 
  104|     first_ts = window["timestamp"].min()
  105|     out_dir = output_dir if output_dir.is_absolute() else _ROOT / output_dir
  106|     out_dir.mkdir(parents=True, exist_ok=True)
  107| 
  108|     written: list[Path] = []
  109|     for one_fmt in (("xlsx", "csv") if fmt == "both" else (fmt,)):
  110|         out_path = out_dir / _out_name(one_fmt, first_ts, last_ts)
  111|         if one_fmt == "csv":
  112|             window.to_csv(out_path, index=False)
  113|         else:
  114|             window.to_excel(out_path, index=False)
  115|         written.append(out_path)
  116| 
  117|     safe_print(f"source      : {Path(csv_path).as_posix()}")
  118|     safe_print(f"parent sha  : {PHASE1_SHA256}")
  119|     safe_print(f"corpus rows : {len(df)}  ({df['timestamp'].min()} -> {last_ts})")
  120|     safe_print(f"window      : trailing {months} month(s), cutoff {cutoff}")
  121|     safe_print(f"exported    : {len(window)} rows  ({first_ts} -> {last_ts})")
  122|     for p in written:
  123|         safe_print(f"output      : {p.relative_to(_ROOT).as_posix()}")
  124|     safe_print(
  125|         f"STATUS      : {PHASE1_STATUS} - NOT AUTHORITATIVE / NOT VALIDATED / "
  126|         "NOT APPROVED / NOT ECONOMICALLY_ADMISSIBLE"
  127|     )
  128|     return written

### scripts.analysis.export_xauusd_window:_out_name  (scripts/analysis/export_xauusd_window.py:51-84)
   51| def _out_name(fmt: str, first_ts, last_ts) -> str:
   52|     """Filename for the export. The two formats deliberately use DIFFERENT shapes.
   53| 
   54|     xlsx (human-readable copy):  XAUUSD_M15_<first>_to_<last>.xlsx
   55|     csv  (machine/backtest):     XAUUSD_W<first>-to-<last>.csv
   56| 
   57|     The csv name is constrained by two independent consumers and must satisfy both:
   58| 
   59|     * `is_xauusd_m15_request` (xauusd_phase1_candidate.py:200) rewrites any XAUUSD M15
   60|       request to the frozen corpus. It matches a `XAUUSD_M15` filename prefix AND,
   61|       separately, `instrument="XAUUSD"` + `"M15"` anywhere in the name. A csv named the
   62|       xlsx way would be silently swapped for the full 47,275-row corpus, so the csv name
   63|       carries NO `M15` token. This bypass is deliberate and declared (the file is a
   64|       verified tail slice of the frozen corpus) — see the SF-001 findings entry.
   65|     * `_parse_symbol_tf` (dataset_integrity.py:456) does `stem.rsplit("_", 1)`, so the
   66|       text before the LAST underscore must be exactly `XAUUSD`. CORRECTED 2026-07-18:
   67|       the earlier reason given here ("else the L2 gate misdetects the market class and
   68|       applies the wrong session calendar") was WRONG for gold -- `classify_market`
   69|       (:114) only tests for a crypto quote suffix (USDT/USDC/BUSD), so a garbled XAUUSD
   70|       symbol still resolves to WEEKDAY. The real enforcement is
   71|       `_check_path_consistency` (:516): `instrument.upper() != symbol.upper()` is a HARD
   72|       failure -> REJECT, and backtest_v2 exits 1 on a rejected dataset. (The
   73|       wrong-calendar failure mode is real, but only for CRYPTO symbols, where garbling
   74|       breaks the USDT suffix test.) The unparseable TF token falls back to
   75|       `default_bar_minutes: 15`, which matches the real modal delta, so the
   76|       timeframe-consistency check still passes.
   77| 
   78|     NOTE the L2 gate ALSO requires the file to live under a canonical data root
   79|     (`roots: ['data']`, :506) -- an export written under `results/` is REJECTED before
   80|     any candle is read. See the `--for-backtest` flag.
   81|     """
   82|     if fmt == "csv":
   83|         return f"{INSTRUMENT}_W{first_ts.date()}-to-{last_ts.date()}.csv"
   84|     return f"{INSTRUMENT}_{TIMEFRAME}_{first_ts.date()}_to_{last_ts.date()}.xlsx"
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
TRIVIAL (omitted, <= 4 lines): _guarded_csv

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


============================== PACKET D-0064 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0064 (tier D) - root scripts.analysis.feature_38_lineage_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _grep_consumers
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_38_lineage_census:main  (scripts/analysis/feature_38_lineage_census.py:740-922)
  740| def main() -> int:
  741|     # De-literalized 2026-07-31 (Semantic Layer Certification Audit, Tier 1 items 1-3): was
  742|     # `== 38`, pinned to schema v3.0. Schema v4.0 (2026-07-22) raised the dim to 39
  743|     # (feature_schema.py:114); this assertion now tracks the live schema instead of the literal.
  744|     assert len(CANONICAL_FEATURES) == CANONICAL_FEATURE_DIM
  745|     missing = [f for f in CANONICAL_FEATURES if f not in LINEAGE]
  746|     extra = [f for f in LINEAGE if f not in CANONICAL_FEATURES]
  747|     if missing or extra:
  748|         raise SystemExit(f"LINEAGE table mismatch missing={missing} extra={extra}")
  749| 
  750|     # Optional smoke: build features on frozen XAU
  751|     # CORPUS-READ-SEAM P3: migrated off `require_phase1_frozen_candidate` + bare `pd.read_csv`
  752|     # (identity-only, no L2 sequence/D-1 plausibility) onto `corpus_store` (the full
  753|     # admit_corpus chain: R3 identity + L2 sequence + D-1 plausibility, cached). Same XAUUSD
  754|     # M15 corpus either way -- verified: row count matches (47,275) and the resulting
  755|     # `enriched`/`present`/`missing_columns` are unchanged (see migration verification note
  756|     # in the session log).
  757|     smoke = {"status": "SKIPPED"}
  758|     try:
  759|         from data_ingestion import corpus_store
  760|         from features.feature_pipeline import FeaturePipeline
  761|         import pandas as pd
  762| 
  763|         corpus_store.ensure_fresh("XAUUSD", "M15")
  764|         read = corpus_store.read("XAUUSD", "M15")
  765|         df = pd.DataFrame({
  766|             "timestamp": [c.timestamp for c in read.candles],
  767|             "open":      [c.open for c in read.candles],
  768|             "high":      [c.high for c in read.candles],
  769|             "low":       [c.low for c in read.candles],
  770|             "close":     [c.close for c in read.candles],
  771|             "volume":    [c.volume for c in read.candles],
  772|         })
  773|         pipe = FeaturePipeline(df)
  774|         enriched, vectors = pipe.run()
  775|         present = [f for f in CANONICAL_FEATURES if f in enriched.columns]
  776|         smoke = {
  777|             "status": "PASS",
  778|             "corpus": read.csv_path,
  779|             "corpus_sha256": read.csv_sha256,
  780|             "corpus_dataset_id": read.dataset_id,
  781|             "rows_out": len(enriched),
  782|             "vector_rows": len(vectors) if vectors is not None else 0,
  783|             "canonical_columns_present": f"{len(present)}/{CANONICAL_FEATURE_DIM}",
  784|             "missing_columns": [f for f in CANONICAL_FEATURES if f not in enriched.columns],
  785|         }
  786|     except Exception as e:
  787|         smoke = {"status": "FAIL", "error": repr(e)}
  788| 
  789|     features_out = []
  790|     for i, name in enumerate(CANONICAL_FEATURES):
  791|         meta = dict(LINEAGE[name])
  792|         meta["index"] = i
  793|         meta["name"] = name
  794|         meta["static_consumers_sample"] = _grep_consumers(name)
  795|         features_out.append(meta)
  796| 
  797|     pit_classes = Counter = __import__("collections").Counter(
  798|         f["pit_class"] for f in features_out
  799|     )
  800| 
  801|     report = {
  802|         "_doc": f"Canonical-feature lineage census ({CANONICAL_FEATURE_DIM}-dim, schema "
  803|                 f"v{SCHEMA_VERSION}). Source-verified table + optional frozen-XAU smoke. "
  804|                 "Dim/version are read from the live schema, never re-declared here — the "
  805|                 "hardcoded '39-dim, schema v4.0' text survived the v5.0 bump and described "
  806|                 "an artifact that no longer existed (corrected 2026-09-05).",
  807|         "generated_at_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
  808|         "schema": {
  809|             "canonical_feature_dim": CANONICAL_FEATURE_DIM,
  810|             "schema_hash_md5": SCHEMA_HASH,
  811|             "feature_order_hash": FEATURE_ORDER_HASH
  812|             if isinstance(FEATURE_ORDER_HASH, str)
  813|             else str(FEATURE_ORDER_HASH),
  814|             "n_features": len(CANONICAL_FEATURES),
  815|         },
  816|         "pit_class_counts": dict(pit_classes),
  817|         "smoke_on_frozen_xauusd": smoke,
  818|         "features": features_out,
  819|         "chain_template": "source_ohlcv → formula → impl → pit_class → consumers",
  820|         "authority": "Research/architecture only. No economic claims. No formula changes.",
  821|     }
  822|     # feature_order_hash may be a function in some versions — fix
  823|     try:
  824|         from features.feature_schema import _feature_order_hash
  825| 
  826|         report["schema"]["feature_order_hash"] = _feature_order_hash(CANONICAL_FEATURES)
  827|     except Exception:
  828|         pass
  829| 
  830|     report["resync_notes"] = [
  831|         "2026-07-11: FC1-A structure family PIT classes updated to causal delayed publication",
  832|         "2026-07-11: FC1-D volatility_regime production → rolling causal N=200",
  833|         "2026-07-11: wick_size documented as exact FM-002 candle_range alias",
  834|         "2026-07-31 (Semantic Layer Certification Audit, Tier 1 items 1-3): re-synced to "
  835|         "schema v4.0 (39-dim) -- wick_size renamed to candle_range (its own entry, not an "
  836|         "alias, since v4.0 made candle_range the canonical name); macd_hist split into "
  837|         "macd_hist_raw (index 18) + macd_hist_z (index 19); dim assertion de-literalized "
  838|         "38 -> CANONICAL_FEATURE_DIM.",
  839|     ]
  840|     payload = json.dumps(report, indent=2) + "\n"
  841|     OUT_JSON.write_text(payload, encoding="utf-8")
  842|     # Stable pointer (item 5, 2026-07-11 hardening): consumers resolve THROUGH this,
  843|     # dated files are never rewritten after their day.
  844|     import hashlib as _hashlib
  845|     OUT_LATEST_PTR.write_text(json.dumps({
  846|         "_doc": "Stable pointer to the freshest lineage census. Dated artifacts are "
  847|                 "immutable; resolve via this pointer (verify sha256) or embedded "
  848|                 "generated_at_utc — never by filename date.",
  849|         "path": str(OUT_JSON.relative_to(ROOT)).replace("\\", "/"),
  850|         "generated_at": report["generated_at_utc"],
  851|         "schema_hash": report.get("schema_hash") or SCHEMA_HASH,
  852|         "feature_order_hash": FEATURE_ORDER_HASH,
  853|         "sha256": _hashlib.sha256(payload.encode("utf-8")).hexdigest(),
  854|     }, indent=2) + "\n", encoding="utf-8")
  855| 
  856|     lines = [
  857|         f"# Canonical-Feature Lineage Census ({CANONICAL_FEATURE_DIM}-dim, schema v{SCHEMA_VERSION})",
  858|         "",
  859|         f"Generated (UTC): `{report['generated_at_utc']}`",
  860|         "",
  861|         f"Schema dim: **{CANONICAL_FEATURE_DIM}** · smoke: **{smoke.get('status')}**",
  862|         "",
  863|         f"_Resync: FC1-A structure + FC1-D volregime + wick_size↔candle_range alias._",
  864|         "",
  865|         "## PIT class rollup",
  866|         "",
  867|         "```json",
  868|         json.dumps(report["pit_class_counts"], indent=2),
  869|         "```",
  870|         "",
  871|         "## Per-feature chain",
  872|         "",
  873|         "| # | Feature | Source OHLCV | Formula ID | PIT class | Primary impl |",
  874|         "|---:|---|---|---|---|---|",
  875|     ]
  876|     for f in features_out:
  877|         lines.append(
  878|             f"| {f['index']} | `{f['name']}` | {', '.join(f['source_ohlcv'])} | "
  879|             f"{f.get('formula_id','')} | `{f['pit_class']}` | `{f['impl_refs'][0] if f.get('impl_refs') else ''}` |"
  880|         )
  881|     lines += [
  882|         "",
  883|         "### Detail blocks",
  884|         "",
  885|     ]
  886|     for f in features_out:
  887|         lines += [
  888|             f"#### {f['index']}. `{f['name']}`",
  889|             "",
  890|             f"- **Source OHLCV:** {f['source_ohlcv']}",
  891|             f"- **Formula:** {f['formula']}",
  892|             f"- **Impl:** {f['impl']} — {f.get('impl_refs')}",
  893|             f"- **PIT:** {f['pit']} (`{f['pit_class']}`)",
  894|             f"- **Consumers (curated):** {f.get('consumers')}",
  895|             f"- **Consumers (static sample):** {f.get('static_consumers_sample')}",
  896|         ]
  897|         if f.get("pit_caveat"):
  898|             lines.append(f"- **Caveat:** {f['pit_caveat']}")
  899|         if f.get("mutation_risk"):
  900|             lines.append(f"- **Mutation risk:** {f['mutation_risk']}")
  901|         if f.get("note"):
  902|             lines.append(f"- **Note:** {f['note']}")
  903|         lines.append("")
  904| 
  905|     lines += [
  906|         "## Smoke (frozen XAUUSD)",
  907|         "",
  908|         "```json",
  909|         json.dumps(smoke, indent=2),
  910|         "```",
  911|         "",
  912|         f"Machine twin: `{OUT_JSON.name}` (also refreshed stable `feature_38_lineage_census-2026-07-10.json`)",
  913|         "",
  914|     ]
  915|     md_text = "\n".join(lines)
  916|     OUT_MD.write_text(md_text, encoding="utf-8")
  917|     print(f"Wrote {OUT_JSON}")
  918|     print(f"Wrote {OUT_MD}")
  919|     print(f"Wrote pointer {OUT_LATEST_PTR.name}")
  920|     print("smoke", smoke)
  921|     print("pit_classes", dict(pit_classes))
  922|     return 0 if smoke.get("status") in ("PASS", "SKIPPED") else 1

### scripts.analysis.feature_38_lineage_census:_grep_consumers  (scripts/analysis/feature_38_lineage_census.py:722-737)
  722| def _grep_consumers(name: str) -> list[str]:
  723|     """Cheap static consumer hits in src/ for feature name string."""
  724|     hits = []
  725|     pat = re.compile(rf"\b{re.escape(name)}\b")
  726|     for p in (ROOT / "src").rglob("*.py"):
  727|         try:
  728|             t = p.read_text(encoding="utf-8", errors="replace")
  729|         except Exception:
  730|             continue
  731|         if pat.search(t):
  732|             rel = str(p.relative_to(ROOT)).replace("\\", "/")
  733|             # skip schema self
  734|             if rel.endswith("feature_schema.py"):
  735|                 continue
  736|             hits.append(rel)
  737|     return sorted(set(hits))[:12]
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:ensure_fresh  src/data_ingestion/corpus_store.py:291  `def ensure_fresh(`  - `build()` only if the cache is not already FRESH; returns the resulting `status()`
- data_ingestion.corpus_store:read  src/data_ingestion/corpus_store.py:323  `def read(`  - Serve candles from the Parquet cache. Fails closed on ABSENT/STALE/UNAVAILABLE —
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_schema:_feature_order_hash  src/features/feature_schema.py:261  `def _feature_order_hash(features: tuple) -> str:`  - Stable SHA-256[:16] of feature name ordering. Changes if order or names change.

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


============================== PACKET D-0067 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0067 (tier D) - root scripts.analysis.feature_dag_rolling_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_report -> _synthetic -> _series_parity -> _run -> _independent -> _load -> _prefix_invariance
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_dag_rolling_certification:main  (scripts/analysis/feature_dag_rolling_certification.py:180-189)
  180| def main() -> int:
  181|     ap = argparse.ArgumentParser()
  182|     ap.add_argument("--limit", type=int, default=8000)
  183|     args = ap.parse_args()
  184|     rep = build_report(args.limit)
  185|     oj, sha = _write(rep)
  186|     print(f"probe → {oj.relative_to(_ROOT)} (sha {sha[:12]})  overall={rep['overall']}")
  187|     for c, v in rep["verdicts"].items():
  188|         print(f"  {c:12s} {v}")
  189|     return 0 if rep["overall"].startswith("CERTIFIED") else 2

### scripts.analysis.feature_dag_rolling_certification:build_report  (scripts/analysis/feature_dag_rolling_certification.py:126-159)
  126| def build_report(limit: int, include_corpus: bool = True) -> dict:
  127|     synth = _synthetic()
  128|     arms = [_series_parity(synth, "synthetic_1200")]
  129|     if include_corpus:
  130|         for s in _MAJORS:
  131|             c = _load(s, limit)
  132|             if c is not None:
  133|                 arms.append(_series_parity(c, f"{s}_M15"))
  134|     pit = _prefix_invariance(synth)
  135| 
  136|     verdicts = {}
  137|     for col in _NUMERIC:
  138|         parity_ok = all(a["per_indicator"][col]["parity"] for a in arms)
  139|         verdicts[col] = "CERTIFIED" if (parity_ok and pit[col]) else "REJECT"
  140|     # swings certified by reference to the FC1-A PIT floor
  141|     verdicts["swing_high"] = "CERTIFIED_BY_REFERENCE"
  142|     verdicts["swing_low"] = "CERTIFIED_BY_REFERENCE"
  143| 
  144|     fmap = {"true_range": "FM-040", "atr": "FM-041", "rsi_14": "FM-042", "ema_fast": "FM-043",
  145|             "ema_slow": "FM-044", "swing_high": "FM-045", "swing_low": "FM-046"}
  146|     return {
  147|         "probe": "feature_dag_rolling_certification",
  148|         "generated_at": datetime.now(timezone.utc).isoformat(),
  149|         "authority": ("research/governance only — SERIES-parity + PIT certification of windowed "
  150|                       "rolling indicators; grants no activation authority (§6.5)."),
  151|         "formula_id_map": fmap,
  152|         "arms": arms,
  153|         "prefix_invariance": pit,
  154|         "swing_certification": "by reference to tests/test_pit_prefix_invariance.py (FC1-A causal "
  155|                                "delayed publication — swing_high/swing_low prefix-invariant in the 38-vector)",
  156|         "verdicts": verdicts,
  157|         "overall": "CERTIFIED" if all(v.startswith("CERTIFIED") for v in verdicts.values()) else "REJECT",
  158|         "permanent_floor": "tests/test_feature_dag_rolling_certification.py",
  159|     }

### scripts.analysis.feature_dag_rolling_certification:_synthetic  (scripts/analysis/feature_dag_rolling_certification.py:43-51)
   43| def _synthetic(n=1200, seed=11) -> pd.DataFrame:
   44|     rng = np.random.default_rng(seed)
   45|     close = 100 + np.cumsum(rng.normal(0, 0.5, n))
   46|     open_ = close + rng.normal(0, 0.1, n)
   47|     high = np.maximum(open_, close) + rng.uniform(0.05, 0.8, n)
   48|     low = np.minimum(open_, close) - rng.uniform(0.05, 0.8, n)
   49|     ts = pd.date_range("2024-01-01", periods=n, freq="15min")
   50|     return pd.DataFrame({"timestamp": ts, "open": open_, "high": high, "low": low,
   51|                          "close": close, "volume": rng.uniform(100, 1000, n)})

### scripts.analysis.feature_dag_rolling_certification:_series_parity  (scripts/analysis/feature_dag_rolling_certification.py:96-109)
   96| def _series_parity(raw, label) -> dict:
   97|     pipe = _run(raw)
   98|     indep = _independent(raw)
   99|     shared = pipe.index.intersection(indep.index)
  100|     res = {}
  101|     for col in _NUMERIC:
  102|         a = indep.loc[shared, col].to_numpy("float64")
  103|         b = pipe.loc[shared, col].to_numpy("float64")
  104|         m = np.isfinite(a) & np.isfinite(b)
  105|         agree = bool(np.allclose(a[m], b[m], rtol=RTOL, atol=ATOL)) if m.any() else False
  106|         res[col] = {"parity": agree,
  107|                     "max_resid": float(np.max(np.abs(a[m] - b[m]))) if m.any() else None,
  108|                     "rows": int(m.sum())}
  109|     return {"corpus": label, "per_indicator": res}

### scripts.analysis.feature_dag_rolling_certification:_independent  (scripts/analysis/feature_dag_rolling_certification.py:69-90)
   69| def _independent(raw: pd.DataFrame) -> pd.DataFrame:
   70|     """Causal float64 recompute of the numeric rolling indicators from OHLC alone."""
   71|     df = raw.copy()
   72|     df.columns = [c.strip().lower() for c in df.columns]
   73|     close = df["close"].astype("float64")
   74|     high, low = df["high"].astype("float64"), df["low"].astype("float64")
   75|     pc = close.shift(1)
   76|     tr = np.maximum(high - low, np.maximum((high - pc).abs(), (low - pc).abs()))
   77|     atr_raw = tr.rolling(14).mean()
   78|     atr = np.where(close > 0, atr_raw / close, 0.0)
   79|     delta = close.diff()
   80|     gain = delta.clip(lower=0).rolling(14).mean()
   81|     loss = (-delta.clip(upper=0)).rolling(14).mean()
   82|     rsi = (100.0 - 100.0 / (1.0 + gain / (loss + 1e-9))).clip(0.0, 100.0)
   83|     out = pd.DataFrame({
   84|         "true_range": tr, "atr": atr,
   85|         "ema_fast": close.ewm(span=9, adjust=False).mean(),
   86|         "ema_slow": close.ewm(span=21, adjust=False).mean(),
   87|         "rsi_14": rsi,
   88|     })
   89|     out.index = pd.Index(pd.to_datetime(df["timestamp"]), name="timestamp")
   90|     return out

### scripts.analysis.feature_dag_rolling_certification:_load  (scripts/analysis/feature_dag_rolling_certification.py:54-61)
   54| def _load(sym, limit):
   55|     csv = _ROOT / "data" / f"{sym}_M15.csv"
   56|     if not csv.exists():
   57|         return None
   58|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   59|     df = _corpus_load(csv, sequence_check=False).frame()
   60|     df.columns = [c.strip().lower() for c in df.columns]
   61|     return df.head(limit).copy() if limit else df

### scripts.analysis.feature_dag_rolling_certification:_prefix_invariance  (scripts/analysis/feature_dag_rolling_certification.py:112-123)
  112| def _prefix_invariance(raw, cuts=(0.5, 0.8)) -> dict:
  113|     full = _independent(raw)
  114|     per = {c: True for c in _NUMERIC}
  115|     for frac in cuts:
  116|         pref = _independent(raw.head(int(len(raw) * frac)))
  117|         shared = pref.index.intersection(full.index)
  118|         for c in _NUMERIC:
  119|             a, b = pref.loc[shared, c].to_numpy(), full.loc[shared, c].to_numpy()
  120|             eq = (a == b) | (pd.isna(a) & pd.isna(b))
  121|             if not eq.all():
  122|                 per[c] = False
  123|     return per
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_dag_rolling_certification:_write  scripts/analysis/feature_dag_rolling_certification.py:162  `def _write(rep) -> tuple[Path, str]:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
TRIVIAL (omitted, <= 4 lines): _run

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

