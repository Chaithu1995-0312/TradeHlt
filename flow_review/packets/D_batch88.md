EPIC-86 TIER D batch 88 (wave D3): 8 flows, ~1203 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0211 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0211 (tier D) - root scripts.analysis.test_functionality_excel:analyze_grok_methods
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): analyze_grok_methods -> analyze_suite_methods -> extract_imports -> _resolve_module_to_file -> family_from_filename -> parse_grok_docstring -> _humanize_token -> _label_fields_from_doc
- Called from: scripts.analysis.test_functionality_excel:analyze_file, scripts.analysis.test_functionality_excel:build_intent_rows, scripts.analysis.test_functionality_excel:class_intent, scripts.analysis.test_functionality_excel:family_from_grok_filename, scripts.analysis.test_functionality_excel:method_intent

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.test_functionality_excel:analyze_suite_methods  (scripts/analysis/test_functionality_excel.py:625-651)
  625| def analyze_suite_methods(path: Path) -> list[dict]:
  626|     """AST: each def test_* plus docstring fields and referred files."""
  627|     src = path.read_text(encoding="utf-8", errors="replace")
  628|     tree = ast.parse(src, filename=str(path))
  629|     refs = extract_imports(tree, path)
  630|     refs_str = "; ".join(refs) if refs else "(no project file imports)"
  631|     rel = str(path.relative_to(REPO)).replace("\\", "/")
  632|     family = family_from_filename(path.name)
  633|     layer = _FAMILY_LAYER.get(family, "UNMAPPED")
  634|     out: list[dict] = []
  635|     for node in tree.body:
  636|         if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
  637|             continue
  638|         if not node.name.startswith("test"):
  639|             continue
  640|         fields = parse_grok_docstring(ast.get_docstring(node), node.name)
  641|         out.append(
  642|             {
  643|                 "Family": family,
  644|                 "Topic layer": layer,
  645|                 "File": rel,
  646|                 "Method": node.name,
  647|                 "Referred files": refs_str,
  648|                 **fields,
  649|             }
  650|         )
  651|     return out

### scripts.analysis.test_functionality_excel:extract_imports  (scripts/analysis/test_functionality_excel.py:293-333)
  293| def extract_imports(tree: ast.AST, file_path: Path) -> list[str]:
  294|     refs: list[str] = []
  295|     seen: set[str] = set()
  296| 
  297|     def add(mod: str | None) -> None:
  298|         if not mod:
  299|             return
  300|         resolved = _resolve_module_to_file(mod, file_path)
  301|         if resolved and resolved not in seen:
  302|             seen.add(resolved)
  303|             refs.append(resolved)
  304|         elif not resolved:
  305|             # keep project-looking dotted names as-is if root is project-ish
  306|             root = mod.lstrip(".").split(".", 1)[0]
  307|             if root in _PROJECT_ROOTS and mod not in seen:
  308|                 seen.add(mod)
  309|                 refs.append(mod.replace(".", "/") + ".py")
  310| 
  311|     for node in ast.walk(tree):
  312|         if isinstance(node, ast.Import):
  313|             for alias in node.names:
  314|                 add(alias.name)
  315|         elif isinstance(node, ast.ImportFrom):
  316|             if node.module:
  317|                 base = (
  318|                     ("." * node.level + node.module)
  319|                     if node.level
  320|                     else node.module
  321|                 )
  322|                 add(base)
  323|                 # also try package.submodule when `from pkg import submod`
  324|                 for alias in node.names:
  325|                     if alias.name == "*":
  326|                         continue
  327|                     add(f"{base}.{alias.name}")
  328|             elif node.level and node.level > 0:
  329|                 add("." * node.level)
  330|                 for alias in node.names:
  331|                     if alias.name != "*":
  332|                         add("." * node.level + alias.name)
  333|     return sorted(refs)

### scripts.analysis.test_functionality_excel:_resolve_module_to_file  (scripts/analysis/test_functionality_excel.py:243-290)
  243| def _resolve_module_to_file(mod: str, file_path: Path) -> str | None:
  244|     """Map import module string to a project-relative path if it looks local."""
  245|     if not mod:
  246|         return None
  247|     root = mod.split(".", 1)[0]
  248|     if root in _NON_PROJECT_ROOTS:
  249|         return None
  250|     # relative package under tests
  251|     if root in _PROJECT_ROOTS or mod.startswith("."):
  252|         # handle relative
  253|         if mod.startswith("."):
  254|             # count dots
  255|             dots = len(mod) - len(mod.lstrip("."))
  256|             remainder = mod.lstrip(".")
  257|             base = file_path.parent
  258|             for _ in range(dots - 1):
  259|                 base = base.parent
  260|             if remainder:
  261|                 candidate = base / Path(*remainder.split("."))
  262|             else:
  263|                 candidate = base
  264|         else:
  265|             candidate = REPO / Path(*mod.split("."))
  266| 
  267|         py = candidate.with_suffix(".py")
  268|         init = candidate / "__init__.py"
  269|         if py.is_file():
  270|             return str(py.relative_to(REPO)).replace("\\", "/")
  271|         if init.is_file():
  272|             return str(init.relative_to(REPO)).replace("\\", "/")
  273|         # best-effort path even if missing (still a referred target)
  274|         rel = str(Path(*mod.split(".")).with_suffix(".py")).replace("\\", "/")
  275|         if root in _PROJECT_ROOTS:
  276|             return rel
  277|         return rel
  278| 
  279|     # bare local import from same package (e.g. conftest helpers)
  280|     sibling = file_path.parent / f"{root}.py"
  281|     if sibling.is_file():
  282|         return str(sibling.relative_to(REPO)).replace("\\", "/")
  283|     # package under tests
  284|     for base in (TESTS, REPO / "src", REPO / "scripts"):
  285|         cand = base / root
  286|         if (cand.with_suffix(".py")).is_file():
  287|             return str(cand.with_suffix(".py").relative_to(REPO)).replace("\\", "/")
  288|         if (cand / "__init__.py").is_file():
  289|             return str((cand / "__init__.py").relative_to(REPO)).replace("\\", "/")
  290|     return None

### scripts.analysis.test_functionality_excel:parse_grok_docstring  (scripts/analysis/test_functionality_excel.py:561-622)
  561| def parse_grok_docstring(doc: str | None, fn_name: str) -> dict[str, str]:
  562|     """Extract Intent / Trying-to-do / labeled fields per design §4."""
  563|     inferred = f"verifies {_humanize_token(fn_name)}"
  564|     if not doc or not doc.strip():
  565|         return {
  566|             "Intent": inferred,
  567|             "Trying to do": inferred,
  568|             "Source contract": "",
  569|             "Failure mode": "",
  570|             "Why ordinary tests miss it": "",
  571|             "Intent quality": "INTENT_INFERRED",
  572|         }
  573| 
  574|     labels = _label_fields_from_doc(doc)
  575|     unlabeled: list[str] = []
  576|     buf: list[str] = []
  577|     seen_label = False
  578| 
  579|     def flush() -> None:
  580|         nonlocal buf
  581|         if buf:
  582|             unlabeled.append(re.sub(r"\s+", " ", " ".join(buf)).strip())
  583|             buf = []
  584| 
  585|     for raw in doc.strip().splitlines():
  586|         stripped = raw.strip()
  587|         if not stripped:
  588|             flush()
  589|             continue
  590|         if any(stripped.startswith(lab) for lab in _GROK_LABELS):
  591|             seen_label = True
  592|             flush()
  593|             continue
  594|         if seen_label:
  595|             # continuation of a labeled field — already harvested
  596|             continue
  597|         buf.append(stripped)
  598|     flush()
  599| 
  600|     intent = unlabeled[0] if unlabeled else ""
  601|     trying = " ".join(unlabeled[1:]).strip()
  602|     source = labels["Source:"]
  603|     fail = labels["Failure mode:"]
  604|     why = labels["Why ordinary tests miss it:"]
  605| 
  606|     if not intent:
  607|         intent = inferred
  608|         quality = "INTENT_PARTIAL"
  609|     elif source and fail:
  610|         quality = "FROM_DOCSTRING"
  611|     else:
  612|         quality = "INTENT_PARTIAL"
  613|     if not trying:
  614|         trying = intent
  615|     return {
  616|         "Intent": intent,
  617|         "Trying to do": trying,
  618|         "Source contract": source,
  619|         "Failure mode": fail,
  620|         "Why ordinary tests miss it": why,
  621|         "Intent quality": quality,
  622|     }

### scripts.analysis.test_functionality_excel:_humanize_token  (scripts/analysis/test_functionality_excel.py:219-230)
  219| def _humanize_token(name: str) -> str:
  220|     """test_foo_bar / TestFooBar → readable phrase."""
  221|     s = name
  222|     if s.startswith("test_"):
  223|         s = s[5:]
  224|     elif s.startswith("Test"):
  225|         s = s[4:]
  226|     # CamelCase split
  227|     s = re.sub(r"(?<!^)(?=[A-Z])", " ", s)
  228|     s = s.replace("_", " ").strip()
  229|     s = re.sub(r"\s+", " ", s)
  230|     return s.lower() if s else name

### scripts.analysis.test_functionality_excel:_label_fields_from_doc  (scripts/analysis/test_functionality_excel.py:534-558)
  534| def _label_fields_from_doc(doc: str) -> dict[str, str]:
  535|     """Line-oriented Source / Failure mode / Why / Numbers harvest."""
  536|     fields = {lab: [] for lab in _GROK_LABELS}
  537|     current: str | None = None
  538|     for raw in doc.splitlines():
  539|         line = raw.strip()
  540|         if not line:
  541|             continue
  542|         hit = None
  543|         for lab in _GROK_LABELS:
  544|             if line.startswith(lab):
  545|                 hit = lab
  546|                 break
  547|         if hit:
  548|             current = hit
  549|             rest = line[len(hit) :].lstrip()
  550|             if rest:
  551|                 fields[hit].append(rest)
  552|             continue
  553|         if current:
  554|             fields[current].append(line)
  555|     return {
  556|         lab: re.sub(r"\s+", " ", " ".join(parts)).strip()
  557|         for lab, parts in fields.items()
  558|     }
TRIVIAL (omitted, <= 4 lines): analyze_grok_methods, family_from_filename

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
add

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


============================== PACKET D-0212 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0212 (tier D) - root scripts.analysis.test_functionality_excel:build_grok_intent_rows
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_grok_intent_rows -> build_intent_rows -> _suite -> collect_nodeids -> _file_from_nodeid -> _method_from_nodeid -> _case_id_from_nodeid
- Called from: scripts.analysis.test_functionality_excel:_pointer, scripts.analysis.test_functionality_excel:collect_grok_nodeids, scripts.analysis.test_functionality_excel:emit_intent, scripts.analysis.test_functionality_excel:write_collect_failed_stub, scripts.analysis.test_functionality_excel:write_intent_excel

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.test_functionality_excel:build_intent_rows  (scripts/analysis/test_functionality_excel.py:714-758)
  714| def build_intent_rows(
  715|     suite: str | Suite = "Grok", nodeids: list[str] | None = None
  716| ) -> list[dict]:
  717|     """Join collected nodeids to AST function metadata."""
  718|     sui = _suite(suite)
  719|     if nodeids is None:
  720|         nodeids = collect_nodeids(sui)
  721|     by_file_method: dict[tuple[str, str], dict] = {}
  722|     arity: dict[tuple[str, str], int] = {}
  723|     for nid in nodeids:
  724|         key = (_file_from_nodeid(nid), _method_from_nodeid(nid))
  725|         arity[key] = arity.get(key, 0) + 1
  726|     for path in sorted(sui.directory.glob("test_*.py")):
  727|         for rec in analyze_suite_methods(path):
  728|             by_file_method[(rec["File"], rec["Method"])] = rec
  729|     rows: list[dict] = []
  730|     for nid in nodeids:
  731|         rel = _file_from_nodeid(nid)
  732|         method = _method_from_nodeid(nid)
  733|         meta = by_file_method.get((rel, method))
  734|         if meta is None:
  735|             family = family_from_filename(Path(rel).name)
  736|             meta = {
  737|                 "Family": family,
  738|                 "Topic layer": _FAMILY_LAYER.get(family, "UNMAPPED"),
  739|                 "File": rel,
  740|                 "Method": method,
  741|                 "Intent": f"verifies {_humanize_token(method)}",
  742|                 "Trying to do": f"verifies {_humanize_token(method)}",
  743|                 "Source contract": "",
  744|                 "Failure mode": "",
  745|                 "Why ordinary tests miss it": "",
  746|                 "Intent quality": "INTENT_INFERRED",
  747|                 "Referred files": "",
  748|             }
  749|         rows.append(
  750|             {
  751|                 **meta,
  752|                 "Nodeid": nid,
  753|                 "Case id": _case_id_from_nodeid(nid),
  754|                 "Parametrize arity": arity.get((rel, method), 1),
  755|                 "Added by": sui.name,
  756|             }
  757|         )
  758|     return rows

### scripts.analysis.test_functionality_excel:collect_nodeids  (scripts/analysis/test_functionality_excel.py:658-692)
  658| def collect_nodeids(suite: str | Suite = "Grok") -> list[str]:
  659|     """Collector contract: sys.executable -m pytest --collect-only -q tests/<Suite>."""
  660|     sui = _suite(suite)
  661|     rel_dir = str(sui.directory.relative_to(REPO)).replace("\\", "/")
  662|     try:
  663|         proc = subprocess.run(
  664|             [sys.executable, "-m", "pytest", "--collect-only", "-q", rel_dir],
  665|             cwd=REPO,
  666|             timeout=120,
  667|             capture_output=True,
  668|             text=True,
  669|             encoding="utf-8",
  670|             errors="replace",
  671|         )
  672|     except subprocess.TimeoutExpired as exc:
  673|         raise CollectFailed(f"collect timed out after 120s: {exc}") from exc
  674|     except OSError as exc:
  675|         raise CollectFailed(f"collect could not start: {exc}") from exc
  676|     if proc.returncode not in (0,):
  677|         tail = (proc.stderr or proc.stdout or "")[-800:]
  678|         raise CollectFailed(f"collect exit {proc.returncode}: {tail}")
  679|     nodeids: list[str] = []
  680|     for line in (proc.stdout or "").splitlines():
  681|         s = line.strip().replace("\\", "/")
  682|         if "::" not in s:
  683|             continue
  684|         prefix = f"{rel_dir}/"
  685|         if s.startswith(prefix) or f"/{prefix}" in s:
  686|             # keep repo-relative form
  687|             if not s.startswith(prefix):
  688|                 s = s[s.find(prefix):]
  689|             nodeids.append(s)
  690|     if not nodeids:
  691|         raise CollectFailed("collect produced 0 nodeids")
  692|     return nodeids
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.test_functionality_excel:analyze_suite_methods  scripts/analysis/test_functionality_excel.py:625  `def analyze_suite_methods(path: Path) -> list[dict]:`  - AST: each def test_* plus docstring fields and referred files.
- scripts.analysis.test_functionality_excel:family_from_filename  scripts/analysis/test_functionality_excel.py:524  `def family_from_filename(name: str) -> str:`  - test_I_parent_htf_journeys.py → I; test_J_directional_displacement.py → J.
- scripts.analysis.test_functionality_excel:_humanize_token  scripts/analysis/test_functionality_excel.py:219  `def _humanize_token(name: str) -> str:`  - test_foo_bar / TestFooBar → readable phrase.
TRIVIAL (omitted, <= 4 lines): build_grok_intent_rows, _suite, _file_from_nodeid, _method_from_nodeid, _case_id_from_nodeid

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


============================== PACKET D-0213 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0213 (tier D) - root scripts.analysis.test_functionality_excel:emit_grok_intent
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): emit_grok_intent -> emit_intent -> write_intent_excel -> _style_header_row -> _pointer -> _utc_now -> write_collect_failed_stub -> openpyxl_load
- Called from: scripts.analysis.test_functionality_excel:main, scripts.analysis.test_functionality_excel:write_excel, scripts.analysis.test_functionality_excel:write_grok_collect_failed_stub, scripts.analysis.test_functionality_excel:write_grok_intent_excel

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.test_functionality_excel:emit_intent  (scripts/analysis/test_functionality_excel.py:1068-1093)
 1068| def emit_intent(suite: str | Suite = "Grok", *, require: bool) -> tuple[dict[str, str], int]:
 1069|     """Write one suite's sibling workbook. Returns (pointer, exit_extra)."""
 1070|     sui = _suite(suite)
 1071|     rel_out = str(sui.out.relative_to(REPO)).replace("\\", "/")
 1072|     tag = f"{sui.name.lower()}_intent"
 1073|     try:
 1074|         nodeids = collect_nodeids(sui)
 1075|         rows = build_intent_rows(sui, nodeids)
 1076|         write_intent_excel(rows, sui.out, sui)
 1077|         families = sorted({r["Family"] for r in rows if r["Family"] not in {"-", "?"}})
 1078|         functions = {(r["File"], r["Method"]) for r in rows}
 1079|         ptr = _pointer(
 1080|             "OK",
 1081|             families=len(families),
 1082|             functions=len(functions),
 1083|             nodeids=len(rows),
 1084|             note=rel_out,
 1085|             suite=sui,
 1086|         )
 1087|         print(f"{tag} nodeids={len(rows)} functions={len(functions)} out={sui.out}")
 1088|         return ptr, 0
 1089|     except CollectFailed as exc:
 1090|         write_collect_failed_stub(sui.out, str(exc), sui)
 1091|         ptr = _pointer("COLLECT_FAILED", note=str(exc)[:300], suite=sui)
 1092|         print(f"{tag} COLLECT_FAILED: {exc}", file=sys.stderr)
 1093|         return ptr, (1 if require else 0)

### scripts.analysis.test_functionality_excel:write_intent_excel  (scripts/analysis/test_functionality_excel.py:776-849)
  776| def write_intent_excel(
  777|     rows: list[dict], out: Path, suite: str | Suite = "Grok"
  778| ) -> None:
  779|     """Sibling workbook: <Suite> Method Intent + By Method + README."""
  780|     sui = _suite(suite)
  781|     out.parent.mkdir(parents=True, exist_ok=True)
  782|     wb = Workbook()
  783|     ws = wb.active
  784|     ws.title = sui.sheet
  785|     headers = _INTENT_HEADERS
  786|     _style_header_row(ws, headers)
  787|     wrap = Alignment(wrap_text=True, vertical="top")
  788|     for r_i, row in enumerate(rows, 2):
  789|         for c_i, h in enumerate(headers, 1):
  790|             val = row.get(h, "")
  791|             cell = ws.cell(r_i, c_i, val)
  792|             cell.alignment = wrap
  793|     widths = {
  794|         "A": 10, "B": 36, "C": 44, "D": 48, "E": 70,
  795|         "F": 28, "G": 55, "H": 55, "I": 48, "J": 48,
  796|         "K": 40, "L": 18, "M": 16, "N": 12, "O": 50,
  797|     }
  798|     for letter, w in widths.items():
  799|         ws.column_dimensions[letter].width = w
  800|     last = max(len(rows) + 1, 2)
  801|     ws.auto_filter.ref = f"A1:O{last}"
  802|     ws.freeze_panes = "A2"
  803| 
  804|     # By Method rollup
  805|     ws2 = wb.create_sheet("By Method")
  806|     by_headers = [h for h in headers]
  807|     _style_header_row(ws2, by_headers)
  808|     grouped: dict[tuple[str, str], list[dict]] = {}
  809|     for row in rows:
  810|         grouped.setdefault((row["File"], row["Method"]), []).append(row)
  811|     r = 2
  812|     for (_file, _method), group in grouped.items():
  813|         first = group[0]
  814|         case_ids = [g["Case id"] for g in group]
  815|         case_cell = (
  816|             "(unparametrized)"
  817|             if case_ids == ["-"]
  818|             else "; ".join(case_ids)
  819|         )
  820|         values = {
  821|             **first,
  822|             "Nodeid": "",
  823|             "Case id": case_cell,
  824|             "Parametrize arity": len(group),
  825|         }
  826|         for c_i, h in enumerate(by_headers, 1):
  827|             cell = ws2.cell(r, c_i, values.get(h, ""))
  828|             cell.alignment = wrap
  829|         r += 1
  830|     for letter, w in widths.items():
  831|         ws2.column_dimensions[letter].width = w
  832|     ws2.auto_filter.ref = f"A1:O{max(r - 1, 2)}"
  833|     ws2.freeze_panes = "A2"
  834| 
  835|     ws3 = wb.create_sheet("README")
  836|     rel_dir = str(sui.directory.relative_to(REPO)).replace("\\", "/")
  837|     notes = [
  838|         f"{sui.name} auditor suite — one row per pytest nodeid (test case)",
  839|         "Generated by scripts/analysis/test_functionality_excel.py (SCR-359)",
  840|         "Regenerate: python scripts/analysis/test_functionality_excel.py",
  841|         f"Intent is extracted from {rel_dir} docstrings. Do not hand-edit this book.",
  842|         "INTENT_INFERRED = no docstring. INTENT_PARTIAL = docstring missing Source: or Failure mode:.",
  843|         f"Nodeid rows: {len(rows)}",
  844|         f"Function rows: {len(grouped)}",
  845|     ]
  846|     for i, line in enumerate(notes, 1):
  847|         ws3.cell(i, 1, line)
  848|     ws3.column_dimensions["A"].width = 120
  849|     wb.save(out)

### scripts.analysis.test_functionality_excel:_style_header_row  (scripts/analysis/test_functionality_excel.py:766-773)
  766| def _style_header_row(ws, headers: list[str]) -> None:
  767|     header_fill = PatternFill("solid", fgColor="1F4E79")
  768|     header_font = Font(color="FFFFFF", bold=True)
  769|     for col, h in enumerate(headers, 1):
  770|         cell = ws.cell(1, col, h)
  771|         cell.fill = header_fill
  772|         cell.font = header_font
  773|         cell.alignment = Alignment(wrap_text=True, vertical="center")

### scripts.analysis.test_functionality_excel:_pointer  (scripts/analysis/test_functionality_excel.py:1049-1065)
 1049| def _pointer(
 1050|     status: str,
 1051|     families: int | str = "",
 1052|     functions: int | str = "",
 1053|     nodeids: int | str = "",
 1054|     note: str = "",
 1055|     suite: str | Suite = "Grok",
 1056| ) -> dict[str, str]:
 1057|     return {
 1058|         "Sibling path": str(_suite(suite).out.relative_to(REPO)).replace("\\", "/"),
 1059|         "Status": status,
 1060|         "Generated-at UTC": _utc_now(),
 1061|         "Family count": str(families),
 1062|         "Function count": str(functions),
 1063|         "Nodeid count": str(nodeids),
 1064|         "Note": note,
 1065|     }

### scripts.analysis.test_functionality_excel:write_collect_failed_stub  (scripts/analysis/test_functionality_excel.py:857-885)
  857| def write_collect_failed_stub(out: Path, detail: str, suite: str | Suite = "Grok") -> None:
  858|     """Overwrite sibling so a stale good run cannot sit next to a failed collect."""
  859|     from datetime import datetime, timezone
  860| 
  861|     sui = _suite(suite)
  862|     stub = {
  863|         "Family": "-",
  864|         "Topic layer": "UNMAPPED",
  865|         "File": str(sui.directory.relative_to(REPO)).replace("\\", "/"),
  866|         "Method": "-",
  867|         "Nodeid": "",
  868|         "Case id": "-",
  869|         "Intent": "COLLECT_FAILED",
  870|         "Trying to do": "COLLECT_FAILED",
  871|         "Source contract": "",
  872|         "Failure mode": detail[:500],
  873|         "Why ordinary tests miss it": "",
  874|         "Intent quality": "INTENT_INFERRED",
  875|         "Parametrize arity": 0,
  876|         "Added by": sui.name,
  877|         "Referred files": "",
  878|     }
  879|     write_intent_excel([stub], out, sui)
  880|     # stamp README with UTC + detail
  881|     wb = openpyxl_load(out)
  882|     ws = wb["README"]
  883|     ws.cell(8, 1, f"COLLECT_FAILED at {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}")
  884|     ws.cell(9, 1, detail[:1500])
  885|     wb.save(out)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.test_functionality_excel:_suite  scripts/analysis/test_functionality_excel.py:59  `def _suite(suite: str | Suite) -> Suite:`
- scripts.analysis.test_functionality_excel:collect_nodeids  scripts/analysis/test_functionality_excel.py:658  `def collect_nodeids(suite: str | Suite = "Grok") -> list[str]:`  - Collector contract: sys.executable -m pytest --collect-only -q tests/<Suite>.
- scripts.analysis.test_functionality_excel:build_intent_rows  scripts/analysis/test_functionality_excel.py:714  `def build_intent_rows(`  - Join collected nodeids to AST function metadata.
TRIVIAL (omitted, <= 4 lines): emit_grok_intent, _utc_now, openpyxl_load

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7]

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


============================== PACKET D-0214 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0214 (tier D) - root scripts.analysis.test_functionality_excel:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> iter_py_files -> analyze_file -> module_summary -> _doc_first_line -> class_intent -> method_intent -> write_excel
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.test_functionality_excel:main  (scripts/analysis/test_functionality_excel.py:1101-1179)
 1101| def main(argv: list[str] | None = None) -> int:
 1102|     parser = argparse.ArgumentParser(
 1103|         description=(
 1104|             "Inventory tests/**/*.py and emit the Grok + Claude test-intent Excels. "
 1105|             "Default: class-grain book always, both siblings best-effort. "
 1106|             "--grok-only and --claude-only are separate groups, so passing both means "
 1107|             "'both siblings, no class-grain book'."
 1108|         )
 1109|     )
 1110|     grok = parser.add_mutually_exclusive_group()
 1111|     grok.add_argument(
 1112|         "--grok-only",
 1113|         action="store_true",
 1114|         help="Write only the sibling grok_test_intent.xlsx (non-zero if collect fails).",
 1115|     )
 1116|     grok.add_argument(
 1117|         "--skip-grok-intent",
 1118|         action="store_true",
 1119|         help="Do not invoke pytest for tests/Grok. Do not touch the Grok sibling.",
 1120|     )
 1121|     grok.add_argument(
 1122|         "--require-grok-intent",
 1123|         action="store_true",
 1124|         help="Non-zero exit if the tests/Grok collect fails.",
 1125|     )
 1126|     claude = parser.add_mutually_exclusive_group()
 1127|     claude.add_argument(
 1128|         "--claude-only",
 1129|         action="store_true",
 1130|         help="Write only the sibling claude_test_intent.xlsx (non-zero if collect fails).",
 1131|     )
 1132|     claude.add_argument(
 1133|         "--skip-claude-intent",
 1134|         action="store_true",
 1135|         help="Do not invoke pytest for tests/Claude. Do not touch the Claude sibling.",
 1136|     )
 1137|     claude.add_argument(
 1138|         "--require-claude-intent",
 1139|         action="store_true",
 1140|         help="Non-zero exit if the tests/Claude collect fails.",
 1141|     )
 1142|     args = parser.parse_args(argv)
 1143| 
 1144|     # Sibling-only mode: write the named sibling(s) and nothing else.
 1145|     if args.grok_only or args.claude_only:
 1146|         extra = 0
 1147|         if args.grok_only:
 1148|             _ptr, code = emit_intent("Grok", require=True)
 1149|             extra |= code
 1150|         if args.claude_only:
 1151|             _ptr, code = emit_intent("Claude", require=True)
 1152|             extra |= code
 1153|         return extra
 1154| 
 1155|     rows: list[dict[str, str]] = []
 1156|     files = list(iter_py_files(TESTS))
 1157|     for p in files:
 1158|         rows.extend(analyze_file(p))
 1159| 
 1160|     extra = 0
 1161|     if args.skip_grok_intent:
 1162|         grok_ptr = _pointer(
 1163|             "SKIPPED", note="--skip-grok-intent; sibling not touched", suite="Grok"
 1164|         )
 1165|     else:
 1166|         grok_ptr, code = emit_intent("Grok", require=args.require_grok_intent)
 1167|         extra |= code
 1168| 
 1169|     if args.skip_claude_intent:
 1170|         claude_ptr = _pointer(
 1171|             "SKIPPED", note="--skip-claude-intent; sibling not touched", suite="Claude"
 1172|         )
 1173|     else:
 1174|         claude_ptr, code = emit_intent("Claude", require=args.require_claude_intent)
 1175|         extra |= code
 1176| 
 1177|     write_excel(rows, OUT, grok_pointer=grok_ptr, claude_pointer=claude_ptr)
 1178|     print(f"files={len(files)} rows={len(rows)} out={OUT}")
 1179|     return extra

### scripts.analysis.test_functionality_excel:analyze_file  (scripts/analysis/test_functionality_excel.py:416-521)
  416| def analyze_file(path: Path) -> list[dict[str, str]]:
  417|     rel = str(path.relative_to(REPO)).replace("\\", "/")
  418|     name = path.name
  419|     try:
  420|         src = path.read_text(encoding="utf-8", errors="replace")
  421|         tree = ast.parse(src, filename=str(path))
  422|     except SyntaxError as e:
  423|         return [
  424|             {
  425|                 "File Name": name,
  426|                 "Relative Path": rel,
  427|                 "Summary of functionality": f"Could not parse ({e})",
  428|                 "Referred files": "",
  429|                 "Test Class": "",
  430|                 "Intent of test class": "",
  431|             }
  432|         ]
  433| 
  434|     assert isinstance(tree, ast.Module)
  435|     refs = extract_imports(tree, path)
  436|     refs_str = "; ".join(refs) if refs else "(no project file imports)"
  437| 
  438|     classes: list[ast.ClassDef] = [
  439|         n for n in tree.body if isinstance(n, ast.ClassDef)
  440|     ]
  441|     free_tests: list[ast.FunctionDef | ast.AsyncFunctionDef] = [
  442|         n
  443|         for n in tree.body
  444|         if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
  445|         and n.name.startswith("test")
  446|     ]
  447|     summary = module_summary(tree, path, classes, free_tests)
  448| 
  449|     rows: list[dict[str, str]] = []
  450|     test_classes = [
  451|         c
  452|         for c in classes
  453|         if c.name.startswith("Test")
  454|         or any(
  455|             isinstance(i, (ast.FunctionDef, ast.AsyncFunctionDef))
  456|             and i.name.startswith("test")
  457|             for i in c.body
  458|         )
  459|     ]
  460|     # if no explicit Test* classes but has other classes with test methods
  461|     if not test_classes and classes:
  462|         # still report non-test helper classes? only if they have test_* methods
  463|         test_classes = [
  464|             c
  465|             for c in classes
  466|             if any(
  467|                 isinstance(i, (ast.FunctionDef, ast.AsyncFunctionDef))
  468|                 and i.name.startswith("test")
  469|                 for i in c.body
  470|             )
  471|         ]
  472| 
  473|     for cls in test_classes:
  474|         rows.append(
  475|             {
  476|                 "File Name": name,
  477|                 "Relative Path": rel,
  478|                 "Summary of functionality": summary,
  479|                 "Referred files": refs_str,
  480|                 "Test Class": cls.name,
  481|                 "Intent of test class": class_intent(cls),
  482|             }
  483|         )
  484| 
  485|     if free_tests:
  486|         intents = [method_intent(f) for f in free_tests]
  487|         seen: set[str] = set()
  488|         uniq: list[str] = []
  489|         for m in intents:
  490|             k = m.lower()
  491|             if k not in seen:
  492|                 seen.add(k)
  493|                 uniq.append(m)
  494|         rows.append(
  495|             {
  496|                 "File Name": name,
  497|                 "Relative Path": rel,
  498|                 "Summary of functionality": summary,
  499|                 "Referred files": refs_str,
  500|                 "Test Class": "(module-level tests)",
  501|                 "Intent of test class": "Methods cover: " + "; ".join(uniq),
  502|             }
  503|         )
  504| 
  505|     if not rows:
  506|         # support / conftest / helpers without tests
  507|         helper_classes = [c.name for c in classes]
  508|         extra = (
  509|             f" Classes: {', '.join(helper_classes)}." if helper_classes else ""
  510|         )
  511|         rows.append(
  512|             {
  513|                 "File Name": name,
  514|                 "Relative Path": rel,
  515|                 "Summary of functionality": summary + extra,
  516|                 "Referred files": refs_str,
  517|                 "Test Class": "(no test class)",
  518|                 "Intent of test class": "Support/fixture module — no test methods defined.",
  519|             }
  520|         )
  521|     return rows

### scripts.analysis.test_functionality_excel:module_summary  (scripts/analysis/test_functionality_excel.py:375-406)
  375| def module_summary(
  376|     tree: ast.Module,
  377|     file_path: Path,
  378|     classes: list[ast.ClassDef],
  379|     free_tests: list[ast.FunctionDef | ast.AsyncFunctionDef],
  380| ) -> str:
  381|     doc = _doc_first_line(tree)
  382|     if doc:
  383|         return doc
  384|     # infer from filename
  385|     stem = file_path.stem
  386|     base = _humanize_token(stem if stem.startswith("test_") else f"test_{stem}")
  387|     if classes:
  388|         class_bits = ", ".join(c.name for c in classes[:6])
  389|         more = f" (+{len(classes)-6} more)" if len(classes) > 6 else ""
  390|         return (
  391|             f"Pytest module covering {base}. "
  392|             f"Defines test class(es): {class_bits}{more}."
  393|         )
  394|     if free_tests:
  395|         return (
  396|             f"Pytest module covering {base} via "
  397|             f"{len(free_tests)} module-level test function(s)."
  398|         )
  399|     # helpers / fixtures / conftest / __init__
  400|     if file_path.name == "conftest.py":
  401|         return "Shared pytest fixtures and hooks for this package."
  402|     if file_path.name == "__init__.py":
  403|         return "Package marker / re-exports for the test package."
  404|     if "fixture" in stem or "helper" in stem or "oracle" in stem:
  405|         return f"Test support module: {base}."
  406|     return f"Python test/support module for {base}."

### scripts.analysis.test_functionality_excel:_doc_first_line  (scripts/analysis/test_functionality_excel.py:233-240)
  233| def _doc_first_line(node: ast.AST | None) -> str:
  234|     if node is None:
  235|         return ""
  236|     doc = ast.get_docstring(node) or ""
  237|     if not doc:
  238|         return ""
  239|     line = doc.strip().splitlines()[0].strip()
  240|     return re.sub(r"\s+", " ", line)

### scripts.analysis.test_functionality_excel:class_intent  (scripts/analysis/test_functionality_excel.py:343-372)
  343| def class_intent(cls: ast.ClassDef) -> str:
  344|     """Combine all test methods' intents into one class intent."""
  345|     class_doc = _doc_first_line(cls)
  346|     methods: list[str] = []
  347|     for item in cls.body:
  348|         if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
  349|             if item.name.startswith("test") or item.name in {
  350|                 "setup_method",
  351|                 "teardown_method",
  352|                 "setup_class",
  353|                 "teardown_class",
  354|             }:
  355|                 if item.name.startswith("test"):
  356|                     methods.append(method_intent(item))
  357|     if not methods and not class_doc:
  358|         return f"Test suite for {_humanize_token(cls.name)}"
  359|     parts: list[str] = []
  360|     if class_doc:
  361|         parts.append(class_doc)
  362|     if methods:
  363|         # de-dupe while preserving order
  364|         seen: set[str] = set()
  365|         uniq: list[str] = []
  366|         for m in methods:
  367|             key = m.lower()
  368|             if key not in seen:
  369|                 seen.add(key)
  370|                 uniq.append(m)
  371|         parts.append("Methods cover: " + "; ".join(uniq))
  372|     return " | ".join(parts)

### scripts.analysis.test_functionality_excel:write_excel  (scripts/analysis/test_functionality_excel.py:899-1040)
  899| def write_excel(
  900|     rows: list[dict[str, str]],
  901|     out: Path,
  902|     grok_pointer: dict[str, str] | None = None,
  903|     claude_pointer: dict[str, str] | None = None,
  904| ) -> None:
  905|     out.parent.mkdir(parents=True, exist_ok=True)
  906|     wb = Workbook()
  907|     ws = wb.active
  908|     ws.title = "Test Functionality"
  909| 
  910|     headers = [
  911|         "File Name",
  912|         "Relative Path",
  913|         "Summary of functionality",
  914|         "Referred files",
  915|         "Test Class",
  916|         "Intent of test class",
  917|     ]
  918|     header_fill = PatternFill("solid", fgColor="1F4E79")
  919|     header_font = Font(color="FFFFFF", bold=True)
  920|     wrap = Alignment(wrap_text=True, vertical="top")
  921| 
  922|     for col, h in enumerate(headers, 1):
  923|         cell = ws.cell(1, col, h)
  924|         cell.fill = header_fill
  925|         cell.font = header_font
  926|         cell.alignment = Alignment(wrap_text=True, vertical="center")
  927| 
  928|     for r_i, row in enumerate(rows, 2):
  929|         for c_i, h in enumerate(headers, 1):
  930|             cell = ws.cell(r_i, c_i, row.get(h, ""))
  931|             cell.alignment = wrap
  932| 
  933|     widths = {
  934|         "A": 42,
  935|         "B": 48,
  936|         "C": 55,
  937|         "D": 55,
  938|         "E": 36,
  939|         "F": 70,
  940|     }
  941|     for letter, w in widths.items():
  942|         ws.column_dimensions[letter].width = w
  943| 
  944|     ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(rows)+1}"
  945|     ws.freeze_panes = "A2"
  946|     ws.row_dimensions[1].height = 22
  947| 
  948|     # second sheet: one row per file (classes collapsed)
  949|     ws2 = wb.create_sheet("By File")
  950|     for col, h in enumerate(
  951|         ["File Name", "Relative Path", "Summary of functionality", "Referred files", "Test Classes", "Intent of test class"],
  952|         1,
  953|     ):
  954|         cell = ws2.cell(1, col, h)
  955|         cell.fill = header_fill
  956|         cell.font = header_font
  957|         cell.alignment = Alignment(wrap_text=True, vertical="center")
  958| 
  959|     by_file: dict[str, list[dict[str, str]]] = {}
  960|     for row in rows:
  961|         by_file.setdefault(row["Relative Path"], []).append(row)
  962| 
  963|     r = 2
  964|     for rel, group in sorted(by_file.items()):
  965|         first = group[0]
  966|         classes = " | ".join(
  967|             g["Test Class"] for g in group if g["Test Class"]
  968|         )
  969|         intents = " || ".join(
  970|             f"[{g['Test Class']}] {g['Intent of test class']}" for g in group
  971|         )
  972|         values = [
  973|             first["File Name"],
  974|             rel,
  975|             first["Summary of functionality"],
  976|             first["Referred files"],
  977|             classes,
  978|             intents,
  979|         ]
  980|         for c, v in enumerate(values, 1):
  981|             cell = ws2.cell(r, c, v)
  982|             cell.alignment = wrap
  983|         r += 1
  984| 
  985|     for letter, w in {"A": 42, "B": 48, "C": 55, "D": 55, "E": 40, "F": 80}.items():
  986|         ws2.column_dimensions[letter].width = w
  987|     ws2.auto_filter.ref = f"A1:F{r-1}"
  988|     ws2.freeze_panes = "A2"
  989| 
  990|     # readme sheet
  991|     ws3 = wb.create_sheet("README")
  992|     notes = [
  993|         "tests/ Python inventory — business functionality (direct imports only)",
  994|         f"Generated from: {TESTS}",
  995|         "Scope: every .py under tests/ (excluding __pycache__)",
  996|         "Summary of functionality: module docstring first line, else inferred from file/class names",
  997|         "Referred files: direct import targets resolved to project-relative paths (stdlib/third-party omitted)",
  998|         "Intent of test class: class docstring + combined intents of all test_* methods (docstring or humanized name)",
  999|         "Sheet 'Test Functionality': one row per test class (or module-level tests / support module)",
 1000|         "Sheet 'By File': one row per file with classes collapsed",
 1001|         "No nested/transitive dependency analysis — only imports written in each file",
 1002|     ]
 1003|     for i, line in enumerate(notes, 1):
 1004|         ws3.cell(i, 1, line)
 1005|     ws3.column_dimensions["A"].width = 120
 1006| 
 1007|     ptr_headers = [
 1008|         "Sibling path",
 1009|         "Status",
 1010|         "Generated-at UTC",
 1011|         "Family count",
 1012|         "Function count",
 1013|         "Nodeid count",
 1014|         "Note",
 1015|     ]
 1016|     # One pointer sheet per auditor suite. These are NEW sheets, never new columns
 1017|     # on "Test Functionality" / "By File" — the A-F positional contract pinned by
 1018|     # tests/test_semantic_identity_workbooks.py stays untouched.
 1019|     for suite_name, pointer in (("Grok", grok_pointer), ("Claude", claude_pointer)):
 1020|         sui = _SUITES[suite_name]
 1021|         ws_ptr = wb.create_sheet(sui.pointer_sheet)
 1022|         _style_header_row(ws_ptr, ptr_headers)
 1023|         ptr = pointer or {
 1024|             "Sibling path": str(sui.out.relative_to(REPO)).replace("\\", "/"),
 1025|             "Status": "NOT_RUN",
 1026|             "Generated-at UTC": "",
 1027|             "Family count": "",
 1028|             "Function count": "",
 1029|             "Nodeid count": "",
 1030|             "Note": f"{sui.name} intent not generated in this run",
 1031|         }
 1032|         for c, h in enumerate(ptr_headers, 1):
 1033|             ws_ptr.cell(2, c, ptr.get(h, ""))
 1034|         for letter, w in {
 1035|             "A": 42, "B": 16, "C": 22, "D": 14, "E": 16, "F": 14, "G": 70,
 1036|         }.items():
 1037|             ws_ptr.column_dimensions[letter].width = w
 1038|         ws_ptr.freeze_panes = "A2"
 1039| 
 1040|     wb.save(out)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.test_functionality_excel:emit_intent  scripts/analysis/test_functionality_excel.py:1068  `def emit_intent(suite: str | Suite = "Grok", *, require: bool) -> tuple[dict[str, str], int]:`  - Write one suite's sibling workbook. Returns (pointer, exit_extra).
- scripts.analysis.test_functionality_excel:_pointer  scripts/analysis/test_functionality_excel.py:1049  `def _pointer(`
- scripts.analysis.test_functionality_excel:extract_imports  scripts/analysis/test_functionality_excel.py:293  `def extract_imports(tree: ast.AST, file_path: Path) -> list[str]:`
- scripts.analysis.test_functionality_excel:_humanize_token  scripts/analysis/test_functionality_excel.py:219  `def _humanize_token(name: str) -> str:`  - test_foo_bar / TestFooBar → readable phrase.
- scripts.analysis.test_functionality_excel:_style_header_row  scripts/analysis/test_functionality_excel.py:766  `def _style_header_row(ws, headers: list[str]) -> None:`
TRIVIAL (omitted, <= 4 lines): iter_py_files, method_intent

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.save[7]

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


============================== PACKET D-0216 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0216 (tier D) - root scripts.analysis.trend_strength_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _pass -> _finite_equal [i] -> production_formula_trend_strength [i] -> oracle_independence_ok [i] -> build_artifact [i]
- Called from: scripts.analysis.trend_strength_certification:main, scripts.analysis.trend_strength_certification:run_battery

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.trend_strength_certification:_finite_equal  (scripts/analysis/trend_strength_certification.py:198-205)
  198| def _finite_equal(a: np.ndarray, b: np.ndarray, atol: float = FLOAT64_SMA_ATOL) -> bool:
  199|     ma = np.isfinite(a)
  200|     mb = np.isfinite(b)
  201|     if not np.array_equal(ma, mb):
  202|         return False
  203|     if not ma.any():
  204|         return True
  205|     return bool(np.allclose(a[ma], b[ma], rtol=0.0, atol=atol, equal_nan=False))

### scripts.analysis.trend_strength_certification:production_formula_trend_strength  (scripts/analysis/trend_strength_certification.py:80-93)
   80| def production_formula_trend_strength(close: np.ndarray) -> np.ndarray:
   81|     """
   82|     Exact production formula lines (feature_pipeline.py:249,307-308):
   83|       ma_20 = close.rolling(20).mean()
   84|       ma_slope_20 = ma_20.diff()
   85|       trend_strength_raw = ma_slope_20.rolling(10).mean()
   86| 
   87|     Used for NaN/Inf mask parity of the formula. FeaturePipeline rejects NaN OHLCV
   88|     at input validation; formula semantics still govern the rolling implementation.
   89|     """
   90|     s = pd.Series(np.asarray(close, dtype=np.float64))
   91|     ma20 = s.rolling(20, min_periods=20).mean()
   92|     slope = ma20.diff()
   93|     return slope.rolling(10, min_periods=10).mean().to_numpy(dtype=np.float64)

### scripts.analysis.trend_strength_certification:oracle_independence_ok  (scripts/analysis/trend_strength_certification.py:208-234)
  208| def oracle_independence_ok() -> dict:
  209|     src = (
  210|         inspect.getsource(oracle_trend_strength)
  211|         + inspect.getsource(independent_sma)
  212|         + inspect.getsource(independent_first_diff)
  213|     )
  214|     # strip docstrings/comments for token fence
  215|     body_lines = []
  216|     for line in src.splitlines():
  217|         s = line.strip()
  218|         if s.startswith("#") or s.startswith('"""') or s.startswith("'''"):
  219|             continue
  220|         body_lines.append(line)
  221|     body = "\n".join(body_lines)
  222|     forbidden = [
  223|         ".rolling",
  224|         ".diff(",
  225|         "FeaturePipeline",
  226|         "ema_spread",
  227|         "trend_bias",
  228|         "detect_regime",
  229|         "ma_slope_20",
  230|         '["ma_20"]',
  231|         '["trend_strength_z"]',
  232|     ]
  233|     hits = [t for t in forbidden if t in body]
  234|     return {"ok": len(hits) == 0, "hits": hits}

### scripts.analysis.trend_strength_certification:build_artifact  (scripts/analysis/trend_strength_certification.py:520-564)
  520| def build_artifact(checkpoint: dict, battery: dict) -> dict:
  521|     return {
  522|         "_doc": "M13B trend_strength_raw nested rolling certification.",
  523|         "schema_version": "1.0",
  524|         "generated_at": datetime.now(timezone.utc).isoformat(),
  525|         "session_program": "M13B",
  526|         # v6.0: this probe stops before compute_normalization, so its subject is the RAW chain
  527|         # (FM-084). Pre-v6.0 this field read "trend_strength", the bare name that then carried
  528|         # the raw value at this point in the call order.
  529|         "TARGET_FEATURE": "trend_strength_raw",
  530|         "TARGET_IDENTITY": "NESTED_ROLLING_CAUSAL_METRIC",
  531|         "FORMULA": "SMA10(diff(SMA20(close)))",
  532|         "ROOT_DEPENDENCY": "close",
  533|         "CURRENT_DAG_DEPS": ["close"],
  534|         "WINDOWS": {
  535|             "SMA20": {"window": 20, "min_periods": 20},
  536|             "diff_lag": 1,
  537|             "SMA10_slopes": {"window": 10, "min_periods": 10},
  538|         },
  539|         "FIRST_FINITE_INDEX_FINITE_INPUT": 29,
  540|         "NORMALIZATION": "NONE",
  541|         "CLIPPING": "NONE",
  542|         "COLUMN_DTYPE": "float64",
  543|         "VECTOR_DTYPE": "float32",
  544|         "UNITS": "signed price-scale smoothed MA change",
  545|         "INDEPENDENT_ORACLE": "explicit trailing-window recurrences from raw close",
  546|         "ORACLE_INDEPENDENCE": "no pandas rolling/diff; no pipeline intermediates",
  547|         "IMPLEMENTATION_INTERMEDIATES": ["ma_20", "ma_slope_20"],
  548|         "INTERMEDIATES_PUBLISHED_AS_DAG_NODES": "NO",
  549|         "CERTIFICATION_AUTHORITY_DEPENDENCY": "close only",
  550|         "checkpoint": checkpoint["counts"],
  551|         "probes": battery,
  552|         "KNOWN_DEBT": [
  553|             "dual_engine local variable trend_strength_z derives from abs(ema_spread)",
  554|             "scale-dependent consumer thresholds (s07/s08)",
  555|             "no ontology/FM registration",
  556|         ],
  557|         "PER_NODE_VERDICT": battery["overall_verdict"],
  558|         "PRODUCTION_BEHAVIOR_CHANGED": "NO",
  559|         "CANONICAL_VECTOR_DIMENSION": 38,
  560|         "authority": (
  561|             "research/governance only — descriptive certification; grants no runtime authority (§6.5)"
  562|         ),
  563|         "scope_boundary": "trend_strength_z only; volatility_regime untouched",
  564|     }
TRIVIAL (omitted, <= 4 lines): _pass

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


============================== PACKET D-0220 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0220 (tier D) - root scripts.analysis.volatility_regime_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _pass -> independent_rolling_rank_pct -> pandas_reference_rank_pct [i] -> _finite_match [i] -> oracle_tercile -> oracle_volatility_regime [i] -> oracle_independence [i] -> build_artifact [i]
- Called from: scripts.analysis.volatility_regime_certification:main, scripts.analysis.volatility_regime_certification:run_battery

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.volatility_regime_certification:independent_rolling_rank_pct  (scripts/analysis/volatility_regime_certification.py:76-102)
   76| def independent_rolling_rank_pct(values: np.ndarray, window: int) -> np.ndarray:
   77|     """
   78|     Trailing rank(pct=True, method=average), min_periods=1, current included.
   79|     For current value v among valid finite window observations:
   80|       average_rank = count(x < v) + (count(x == v) + 1) / 2
   81|       pct = average_rank / valid_count
   82|     Current non-finite → NaN pct.
   83|     Empty valid set → NaN.
   84|     """
   85|     n = len(values)
   86|     out = np.full(n, np.nan, dtype=np.float64)
   87|     buf: deque[float] = deque(maxlen=window)
   88|     for t in range(n):
   89|         buf.append(float(values[t]))
   90|         cur = float(values[t])
   91|         if not _valid(cur):
   92|             out[t] = np.nan
   93|             continue
   94|         valid = [v for v in buf if _valid(v)]
   95|         if not valid:
   96|             out[t] = np.nan
   97|             continue
   98|         less = sum(1 for v in valid if v < cur)
   99|         equal = sum(1 for v in valid if v == cur)
  100|         avg_rank = less + (equal + 1) / 2.0
  101|         out[t] = avg_rank / len(valid)
  102|     return out

### scripts.analysis.volatility_regime_certification:pandas_reference_rank_pct  (scripts/analysis/volatility_regime_certification.py:152-158)
  152| def pandas_reference_rank_pct(atr: np.ndarray, window: int = W_RANK) -> np.ndarray:
  153|     return (
  154|         pd.Series(atr)
  155|         .rolling(window, min_periods=1)
  156|         .rank(pct=True, method="average")
  157|         .to_numpy(dtype=np.float64)
  158|     )

### scripts.analysis.volatility_regime_certification:_finite_match  (scripts/analysis/volatility_regime_certification.py:555-561)
  555| def _finite_match(a, b, atol=1e-12) -> bool:
  556|     ma, mb = np.isfinite(a), np.isfinite(b)
  557|     if not np.array_equal(ma, mb):
  558|         return False
  559|     if not ma.any():
  560|         return True
  561|     return bool(np.allclose(a[ma], b[ma], rtol=0, atol=atol))

### scripts.analysis.volatility_regime_certification:oracle_tercile  (scripts/analysis/volatility_regime_certification.py:105-117)
  105| def oracle_tercile(pct: np.ndarray) -> np.ndarray:
  106|     out = np.empty(len(pct), dtype=np.int8)
  107|     for i, p in enumerate(pct):
  108|         pf = float(p)
  109|         if pf != pf:  # NaN
  110|             out[i] = 2
  111|         elif pf < EDGE_LO:
  112|             out[i] = 0
  113|         elif pf < EDGE_HI:
  114|             out[i] = 1
  115|         else:
  116|             out[i] = 2
  117|     return out

### scripts.analysis.volatility_regime_certification:oracle_independence  (scripts/analysis/volatility_regime_certification.py:222-248)
  222| def oracle_independence() -> dict:
  223|     src = (
  224|         inspect.getsource(oracle_volatility_regime)
  225|         + inspect.getsource(oracle_true_range)
  226|         + inspect.getsource(independent_sma)
  227|         + inspect.getsource(independent_rolling_rank_pct)
  228|         + inspect.getsource(oracle_tercile)
  229|     )
  230|     body = "\n".join(
  231|         ln
  232|         for ln in src.splitlines()
  233|         if not ln.strip().startswith("#")
  234|         and not ln.strip().startswith('"""')
  235|         and not ln.strip().startswith("'''")
  236|     )
  237|     forbidden = [
  238|         ".rolling",
  239|         ".rank(",
  240|         "FeaturePipeline",
  241|         '["atr_14"]',
  242|         '["atr"]',
  243|         "global_batch",
  244|         "expanding_causal",
  245|         "percentileofscore",
  246|     ]
  247|     hits = [t for t in forbidden if t in body]
  248|     return {"ok": len(hits) == 0, "hits": hits}

### scripts.analysis.volatility_regime_certification:build_artifact  (scripts/analysis/volatility_regime_certification.py:564-603)
  564| def build_artifact(checkpoint: dict, battery: dict) -> dict:
  565|     return {
  566|         "_doc": "M14B volatility_regime certification — absolute ATR14 rolling tercile.",
  567|         "schema_version": "1.0",
  568|         "generated_at": datetime.now(timezone.utc).isoformat(),
  569|         "session_program": "M14B",
  570|         "feature": "volatility_regime",
  571|         "checkpoint_before": checkpoint["counts"],
  572|         "governed_identity": (
  573|             "int8 tercile of trailing rank(pct=True,average) over absolute ATR14 "
  574|             "from TR(high,low,close); N=200 min_periods=1; edges 0.33/0.66; NaN pct=>2"
  575|         ),
  576|         "previous_dependency_contract": ["atr"],
  577|         "corrected_dependency_contract": ["close", "high", "low"],
  578|         "dependency_correction_reason": (
  579|             "production ranks atr_14 absolute SMA14(TR), not published relative atr"
  580|         ),
  581|         "raw_roots": ["high", "low", "close"],
  582|         "TR_identity": "max(H-L,|H-Cprev|,|L-Cprev|); TR[0]=NaN",
  583|         "ATR14_identity": "SMA14(TR) min_periods=14; first finite index 14",
  584|         "rank_identity": "rolling(200,min_periods=1).rank(pct=True, method=average)",
  585|         "tie_semantics": "average rank",
  586|         "NaN_semantics": "NaN excluded from rank set; NaN pct => regime 2",
  587|         "bin_boundaries": {"0": "pct<0.33", "1": "0.33<=pct<0.66", "2": "else incl NaN"},
  588|         "column_dtype": "int8",
  589|         "vector_dtype": "float32",
  590|         "oracle_description": "independent TR + SMA14 + average-tie pct rank + tercile",
  591|         "oracle_independence": "no pandas rolling/rank; no pipeline atr columns",
  592|         "probes": battery,
  593|         "sidecar_isolation": "global_batch and expanding_causal are non-production",
  594|         "consumer_collision_note": "s05_grid string TRENDING is external debt",
  595|         "authoritative_producer_census": 1,
  596|         "PER_NODE_VERDICT": battery["overall_verdict"],
  597|         "PRODUCTION_BEHAVIOR_CHANGED": "NO",
  598|         "FEATURE_PROGRAM_CLOSED": "NO",
  599|         "CANONICAL_VECTOR_DIMENSION": 38,
  600|         "authority": (
  601|             "research/governance only — descriptive certification; grants no runtime authority (§6.5)"
  602|         ),
  603|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.volatility_regime_certification:_valid  scripts/analysis/volatility_regime_certification.py:34  `def _valid(x: float) -> bool:`
- scripts.analysis.volatility_regime_certification:oracle_true_range  scripts/analysis/volatility_regime_certification.py:40  `def oracle_true_range(high, low, close) -> np.ndarray:`  - Match pipeline: tr = max(h-l, |h-c_prev|, |l-c_prev|).
- scripts.analysis.volatility_regime_certification:independent_sma  scripts/analysis/volatility_regime_certification.py:62  `def independent_sma(values: np.ndarray, window: int) -> np.ndarray:`  - SMA with min_periods=window: need `window` valid finite values in trailing window.
TRIVIAL (omitted, <= 4 lines): _pass, oracle_volatility_regime

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.rank[2]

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


============================== PACKET D-0222 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0222 (tier D) - root scripts.analysis.xauusd_corpus_timestamp_gap_analysis:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _is_weekend_slot -> _is_daily_break [i] -> compare_corpora [i] -> strip_heavy [i] -> verdict_for [i]
- Called from: scripts.analysis.xauusd_corpus_timestamp_gap_analysis:classify_missing_slot, scripts.analysis.xauusd_corpus_timestamp_gap_analysis:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.xauusd_corpus_timestamp_gap_analysis:_is_weekend_slot  (scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:58-75)
   58| def _is_weekend_slot(ts: datetime, sc: dict) -> bool:
   59|     """FX/metals session: closed Fri close_hour → Sun open_hour (config-driven)."""
   60|     open_wd = int(sc.get("weekday_open_weekday", 6))  # Sun=6
   61|     open_h = int(sc.get("weekday_open_hour", 22))
   62|     close_wd = int(sc.get("weekday_close_weekday", 4))  # Fri=4
   63|     close_h = int(sc.get("weekday_close_hour", 21))
   64|     wd = ts.weekday()
   65|     h = ts.hour
   66|     # Friday from close_hour onward
   67|     if wd == close_wd and h >= close_h:
   68|         return True
   69|     # Saturday all day
   70|     if wd == 5:
   71|         return True
   72|     # Sunday before open
   73|     if wd == open_wd and h < open_h:
   74|         return True
   75|     return False

### scripts.analysis.xauusd_corpus_timestamp_gap_analysis:compare_corpora  (scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:323-384)
  323| def compare_corpora(root: dict, legacy: dict) -> dict:
  324|     rset, lset = root["ts_set"], legacy["ts_set"]
  325|     only_root = sorted(rset - lset)
  326|     only_legacy = sorted(lset - rset)
  327|     overlap = sorted(rset & lset)
  328|     # OHLCV equality on overlap
  329|     ohlcv_mismatch = []
  330|     for ts in overlap:
  331|         a, b = root["by_ts"][ts], legacy["by_ts"][ts]
  332|         if (a["open"], a["high"], a["low"], a["close"], a["volume"]) != (
  333|             b["open"], b["high"], b["low"], b["close"], b["volume"]
  334|         ):
  335|             if len(ohlcv_mismatch) < 30:
  336|                 ohlcv_mismatch.append({
  337|                     "timestamp": ts.isoformat(sep=" "),
  338|                     "root": {k: a[k] for k in ("open", "high", "low", "close", "volume")},
  339|                     "legacy": {k: b[k] for k in ("open", "high", "low", "close", "volume")},
  340|                 })
  341|     # Extension after legacy last
  342|     legacy_last = legacy["ts_list"][-1]
  343|     added_after = [ts for ts in only_root if ts > legacy_last]
  344|     # Rows before legacy first that root has extra
  345|     legacy_first = legacy["ts_list"][0]
  346|     added_before = [ts for ts in only_root if ts < legacy_first]
  347|     # Within overlap window but missing from one side
  348|     only_root_in_overlap_window = [
  349|         ts for ts in only_root if legacy_first <= ts <= legacy_last
  350|     ]
  351|     only_legacy_in_overlap_window = [
  352|         ts for ts in only_legacy if root["ts_list"][0] <= ts <= root["ts_list"][-1]
  353|     ]
  354| 
  355|     return {
  356|         "n_overlap_timestamps": len(overlap),
  357|         "n_only_in_root": len(only_root),
  358|         "n_only_in_legacy": len(only_legacy),
  359|         "n_ohlcv_mismatches_on_shared_ts": len(ohlcv_mismatch) if len(ohlcv_mismatch) < 30 else ">=30",
  360|         "ohlcv_mismatch_sample": ohlcv_mismatch,
  361|         "n_rows_added_after_legacy_last": len(added_after),
  362|         "extension_first": added_after[0].isoformat(sep=" ") if added_after else None,
  363|         "extension_last": added_after[-1].isoformat(sep=" ") if added_after else None,
  364|         "n_rows_only_root_before_legacy_first": len(added_before),
  365|         "n_only_root_inside_legacy_window": len(only_root_in_overlap_window),
  366|         "n_only_legacy_inside_root_window": len(only_legacy_in_overlap_window),
  367|         "only_root_inside_legacy_window_sample": [
  368|             t.isoformat(sep=" ") for t in only_root_in_overlap_window[:40]
  369|         ],
  370|         "only_legacy_inside_root_window_sample": [
  371|             t.isoformat(sep=" ") for t in only_legacy_in_overlap_window[:40]
  372|         ],
  373|         "added_after_legacy_sample_head": [
  374|             t.isoformat(sep=" ") for t in added_after[:20]
  375|         ],
  376|         "added_after_legacy_sample_tail": [
  377|             t.isoformat(sep=" ") for t in added_after[-20:]
  378|         ],
  379|         "byte_identical": root["sha256"] == legacy["sha256"],
  380|         "hashes": {
  381|             "root": root["sha256"],
  382|             "legacy": legacy["sha256"],
  383|         },
  384|     }

### scripts.analysis.xauusd_corpus_timestamp_gap_analysis:verdict_for  (scripts/analysis/xauusd_corpus_timestamp_gap_analysis.py:387-407)
  387| def verdict_for(corpus_id: str, gaps: dict, compare: dict | None = None) -> list[str]:
  388|     flags = []
  389|     # COMPLETE_15M_SEQUENCE: no wall-clock missing slots at all (almost never for FX)
  390|     if gaps.get("n_missing_15m_slots_wall_clock", 1) == 0:
  391|         flags.append("COMPLETE_15M_SEQUENCE")
  392|     # EXPECTED_MARKET_CLOSURES_ONLY: every missing slot is calendar OR observed broker pattern
  393|     if gaps.get("n_unexplained_missing_slots", 0) == 0 and gaps.get(
  394|         "n_missing_15m_slots_wall_clock", 0
  395|     ) > 0:
  396|         flags.append("EXPECTED_MARKET_CLOSURES_ONLY")
  397|     if gaps.get("n_unexplained_missing_slots", 0) > 0:
  398|         flags.append("UNEXPLAINED_MISSING_BARS")
  399|     if compare is not None:
  400|         if (
  401|             compare["n_only_in_root"]
  402|             or compare["n_only_in_legacy"]
  403|             or compare["ohlcv_mismatch_sample"]
  404|             or not compare["byte_identical"]
  405|         ):
  406|             flags.append("CORPUS_DIVERGENCE")
  407|     return flags
TRIVIAL (omitted, <= 4 lines): _is_daily_break, strip_heavy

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


============================== PACKET D-0238 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0238 (tier D) - root scripts.backtest.manual_backtest:run
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): gaussian -> detect_regime [i] -> risk_multiplier_for [i] -> soft_conf_score [i] -> fusion_score [i]
- Called from: scripts.backtest.manual_backtest:ema_momentum_kernel_score, scripts.backtest.manual_backtest:run

CODE (only these functions are under review; STUBS are context only)
### scripts.backtest.manual_backtest:detect_regime  (scripts/backtest/manual_backtest.py:168-177)
  168| def detect_regime(atr_val: float, price: float, prev_close: float, close: float) -> str:
  169|     if price == 0 or atr_val == 0:
  170|         return "NEUTRAL"
  171|     vol = atr_val / price
  172|     trend = abs(close - prev_close) / atr_val
  173|     if vol > VOL_HIGH and trend > TREND_STR_HIGH:
  174|         return "EXPANSION"
  175|     if vol < VOL_LOW:
  176|         return "DEAD"
  177|     return "NEUTRAL"

### scripts.backtest.manual_backtest:soft_conf_score  (scripts/backtest/manual_backtest.py:132-162)
  132| def soft_conf_score(
  133|     candle_ohlcv, direction: str,
  134|     ema_fast: float, ema_slow: float, atr_val: float,
  135|     h_ref: float, l_ref: float, range_size: float,
  136|     disp_body: float
  137| ) -> float:
  138|     o, h, l, c, v = candle_ohlcv
  139|     w_body, w_mom, w_dist, w_disp = CONF_WEIGHTS
  140| 
  141|     # 1. Body ratio
  142|     f_body = min(1.0, body_ratio(o, h, l, c) / CONF_BODY_MIN)
  143| 
  144|     # 2. EMA momentum
  145|     dir_mult = 1.0 if direction == "LONG" else -1.0
  146|     mom_delta = (ema_fast - ema_slow) * dir_mult
  147|     f_mom = max(0.0, min(1.0, mom_delta / atr_val)) if atr_val > 0 else 0.0
  148| 
  149|     # 3. Non-linear distance from retest boundary
  150|     static_ceil = RETEST_RANGE_FRAC * range_size
  151|     atr_ceil    = RETEST_ATR_FRAC * atr_val
  152|     ceiling     = min(static_ceil, atr_ceil)
  153|     depth = abs(c - l_ref) if direction == "LONG" else abs(h_ref - c)
  154|     f_dist = math.exp(-((depth / ceiling) ** 2)) if ceiling > 0 else 0.0
  155| 
  156|     # 4. Displacement strength inheritance
  157|     f_disp = min(1.0, disp_body / (1.5 * atr_val)) if atr_val > 0 else 0.0
  158| 
  159|     C_lin = w_body*f_body + w_mom*f_mom + w_dist*f_dist + w_disp*f_disp
  160|     weak  = min(f_body, f_mom)
  161|     C     = (1.0 - WEAK_LINK_WT) * C_lin + WEAK_LINK_WT * weak
  162|     return max(CONF_FLOOR, C)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.backtest.manual_backtest:body_ratio  scripts/backtest/manual_backtest.py:108  `def body_ratio(o: float, h: float, l: float, c: float) -> float:`
TRIVIAL (omitted, <= 4 lines): gaussian, risk_multiplier_for, fusion_score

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

