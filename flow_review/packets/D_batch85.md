EPIC-86 TIER D batch 85 (wave D3): 12 flows, ~1131 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0030 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0030 (tier D) - root scripts.analysis.config_fallback_census:_Visitor.visit_ClassDef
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _Visitor.visit_ClassDef -> _Visitor.visit_FunctionDef [i] -> _Visitor.visit_Call [i] -> _is_none -> _is_environ -> _Visitor.visit_Dict [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.config_fallback_census:_Visitor.visit_ClassDef  (scripts/analysis/config_fallback_census.py:138-157)
  138|     def visit_ClassDef(self, node: ast.ClassDef):
  139|         self._class_stack.append(node.name)
  140|         is_dc = any("dataclass" in _text(d) for d in node.decorator_list)
  141|         if is_dc and CLASS_RX.search(node.name):
  142|             for stmt in node.body:
  143|                 if isinstance(stmt, ast.AnnAssign) and stmt.value is not None \
  144|                         and isinstance(stmt.target, ast.Name):
  145|                     val = stmt.value
  146|                     if isinstance(val, ast.Call) and _leaf_name(val.func) == "field":
  147|                         kws = {k.arg: k.value for k in val.keywords}
  148|                         if "default" in kws:
  149|                             val = kws["default"]
  150|                         elif "default_factory" in kws:
  151|                             val = kws["default_factory"]
  152|                         else:
  153|                             continue
  154|                     self._add(stmt, "FIELD_DEFAULT", "PARAM_DEFAULT", stmt.target.id,
  155|                               _text(val), node.name)
  156|         self.generic_visit(node)
  157|         self._class_stack.pop()

### scripts.analysis.config_fallback_census:_Visitor.visit_Call  (scripts/analysis/config_fallback_census.py:166-192)
  166|     def visit_Call(self, node: ast.Call):
  167|         f = node.func
  168|         # x.get("k", default)
  169|         if isinstance(f, ast.Attribute) and f.attr == "get" and len(node.args) >= 2 \
  170|                 and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str) \
  171|                 and not _is_none(node.args[1]):
  172|             key = node.args[0].value
  173|             if _is_environ(f.value):
  174|                 self._add(node, "ENV_DEFAULT", "ENV", key, _text(node.args[1]), _text(f.value))
  175|             else:
  176|                 self._add(node, "GET_DEFAULT", _classify_receiver(f.value), key,
  177|                           _text(node.args[1]), _text(f.value))
  178|         # os.getenv("X", default)
  179|         elif _text(f) in {"os.getenv", "getenv"} and len(node.args) >= 2 \
  180|                 and not _is_none(node.args[1]):
  181|             key = node.args[0].value if isinstance(node.args[0], ast.Constant) else _text(node.args[0])
  182|             self._add(node, "ENV_DEFAULT", "ENV", str(key), _text(node.args[1]), "os.getenv")
  183|         # getattr(x, "k", default)
  184|         elif isinstance(f, ast.Name) and f.id == "getattr" and len(node.args) == 3 \
  185|                 and isinstance(node.args[1], ast.Constant) and not _is_none(node.args[2]):
  186|             self._add(node, "GETATTR_DEFAULT", _classify_receiver(node.args[0]),
  187|                       str(node.args[1].value), _text(node.args[2]), _text(node.args[0]))
  188|         # dict(DEFAULT_*)
  189|         elif isinstance(f, ast.Name) and f.id == "dict" and node.args \
  190|                 and _leaf_name(node.args[0]).upper().startswith("DEFAULT"):
  191|             self._add(node, "DEFAULT_MERGE", "CONFIG", "*", _text(node.args[0]), "dict()")
  192|         self.generic_visit(node)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.config_fallback_census:_text  scripts/analysis/config_fallback_census.py:61  `def _text(node: ast.AST) -> str:`
- scripts.analysis.config_fallback_census:_leaf_name  scripts/analysis/config_fallback_census.py:68  `def _leaf_name(node: ast.AST) -> str:`  - Rightmost identifier of a receiver: self.cfg -> cfg, get_prod_section('x') -> get_prod_section.
- scripts.analysis.config_fallback_census:_Visitor._add  scripts/analysis/config_fallback_census.py:126  `def _add(self, node, pattern, cls, key, default, receiver):`
- scripts.analysis.config_fallback_census:_classify_receiver  scripts/analysis/config_fallback_census.py:100  `def _classify_receiver(recv: ast.AST) -> str:`
TRIVIAL (omitted, <= 4 lines): _Visitor.visit_FunctionDef, _is_none, _is_environ, _Visitor.visit_Dict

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


============================== PACKET D-0031 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0031 (tier D) - root scripts.analysis.config_fallback_census:_Visitor.visit_BoolOp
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _Visitor.visit_BoolOp -> _is_literal -> _Visitor._add -> _classify_receiver -> _leaf_name -> _text
- Called from: scripts.analysis.config_fallback_census:_Visitor.visit_Call, scripts.analysis.config_fallback_census:_Visitor.visit_ClassDef, scripts.analysis.config_fallback_census:_Visitor.visit_Dict, scripts.analysis.config_fallback_census:_is_environ

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.config_fallback_census:_Visitor.visit_BoolOp  (scripts/analysis/config_fallback_census.py:200-215)
  200|     def visit_BoolOp(self, node: ast.BoolOp):
  201|         if isinstance(node.op, ast.Or) and len(node.values) >= 2 and _is_literal(node.values[-1]):
  202|             left = node.values[0]
  203|             if isinstance(left, (ast.Call, ast.Subscript, ast.Attribute)):
  204|                 recv = left.func.value if (isinstance(left, ast.Call)
  205|                                            and isinstance(left.func, ast.Attribute)) else left
  206|                 key = ""
  207|                 if isinstance(left, ast.Call) and left.args and isinstance(left.args[0], ast.Constant):
  208|                     key = str(left.args[0].value)
  209|                 elif isinstance(left, ast.Subscript) and isinstance(left.slice, ast.Constant):
  210|                     key = str(left.slice.value)
  211|                 elif isinstance(left, ast.Attribute):
  212|                     key = left.attr
  213|                 self._add(node, "OR_LITERAL", _classify_receiver(recv), key,
  214|                           _text(node.values[-1]), _text(left))
  215|         self.generic_visit(node)

### scripts.analysis.config_fallback_census:_is_literal  (scripts/analysis/config_fallback_census.py:86-97)
   86| def _is_literal(node: ast.AST) -> bool:
   87|     if isinstance(node, ast.Constant):
   88|         return node.value is not None
   89|     if isinstance(node, (ast.List, ast.Tuple, ast.Dict, ast.Set)):
   90|         return True
   91|     if isinstance(node, ast.UnaryOp) and isinstance(node.operand, ast.Constant):
   92|         return True
   93|     if isinstance(node, ast.Name) and node.id.isupper():
   94|         return True  # module constant
   95|     if isinstance(node, ast.Attribute) and node.attr.isupper():
   96|         return True
   97|     return False

### scripts.analysis.config_fallback_census:_Visitor._add  (scripts/analysis/config_fallback_census.py:126-136)
  126|     def _add(self, node, pattern, cls, key, default, receiver):
  127|         self.hits.append({
  128|             "file": self.rel,
  129|             "line": node.lineno,
  130|             "pattern": pattern,
  131|             "class": cls,
  132|             "key": key,
  133|             "default": default[:60],
  134|             "receiver": receiver[:60],
  135|             "scope": ".".join(self._class_stack + self._func_stack) or "<module>",
  136|         })

### scripts.analysis.config_fallback_census:_classify_receiver  (scripts/analysis/config_fallback_census.py:100-111)
  100| def _classify_receiver(recv: ast.AST) -> str:
  101|     name = _leaf_name(recv)
  102|     full = _text(recv)
  103|     if name in {"get_prod_section", "get_prod_config", "load_prod_config", "_section"}:
  104|         return "CONFIG"
  105|     if name.upper().startswith("DEFAULT"):
  106|         return "CONFIG"
  107|     if CONFIG_RX.search(name) or re.search(r"(cfg|config|section|params|settings)", full, re.I):
  108|         return "CONFIG"
  109|     if DATA_RX.search(name):
  110|         return "DATA"
  111|     return "UNCLASSIFIED"

### scripts.analysis.config_fallback_census:_leaf_name  (scripts/analysis/config_fallback_census.py:68-79)
   68| def _leaf_name(node: ast.AST) -> str:
   69|     """Rightmost identifier of a receiver: self.cfg -> cfg, get_prod_section('x') -> get_prod_section."""
   70|     if isinstance(node, ast.Name):
   71|         return node.id
   72|     if isinstance(node, ast.Attribute):
   73|         return node.attr
   74|     if isinstance(node, ast.Call):
   75|         return _leaf_name(node.func)
   76|     if isinstance(node, ast.Subscript):
   77|         # cfg["section"] -> treat the subscripted object as the receiver
   78|         return _leaf_name(node.value)
   79|     return ""
TRIVIAL (omitted, <= 4 lines): _text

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


============================== PACKET D-0036 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0036 (tier D) - root scripts.analysis.consensus_sweep:_patched_get_prod_section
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _patched_get_prod_section
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.consensus_sweep:_patched_get_prod_section  (scripts/analysis/consensus_sweep.py:61-66)
   61| def _patched_get_prod_section(section: str, version=None):
   62|     d = _orig_get_prod_section(section, version=version)
   63|     if section == "fusion_engine" and _sweep_overrides:
   64|         d = dict(d)        # shallow copy — never mutate the cached/returned dict
   65|         d.update(_sweep_overrides)
   66|     return d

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


============================== PACKET D-0038 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0038 (tier D) - root scripts.analysis.corpus_read_census:_TaintVisitor.visit_Assign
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _TaintVisitor.visit_Assign -> _expr_is_gated -> _called_names -> _call_name -> _TaintVisitor._taint_of -> _root_ref
- Called from: scripts.analysis.corpus_read_census:_TaintVisitor.visit_Call, scripts.analysis.corpus_read_census:_classify_call, scripts.analysis.corpus_read_census:_collect_class_self_gated, scripts.analysis.corpus_read_census:scan_file

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.corpus_read_census:_TaintVisitor.visit_Assign  (scripts/analysis/corpus_read_census.py:229-239)
  229|     def visit_Assign(self, node: ast.Assign) -> None:
  230|         self.generic_visit(node)
  231|         gated = _expr_is_gated(node.value) or self._taint_of(node.value) is not None
  232|         for tgt in node.targets:
  233|             ref = _root_ref(tgt)
  234|             if ref is None:
  235|                 continue
  236|             if gated:
  237|                 self.local_gated.add(ref)
  238|             else:
  239|                 self.local_gated.discard(ref)

### scripts.analysis.corpus_read_census:_expr_is_gated  (scripts/analysis/corpus_read_census.py:187-192)
  187| def _expr_is_gated(node: ast.AST) -> bool:
  188|     """True if a seam/locator call appears anywhere in `node` (e.g. the RHS of
  189|     `csv_path = admit_csv_path(csv_path, symbol_hint).filepath` -- the Call sits
  190|     one `.filepath` Attribute hop below the top of the expression, so a top-level
  191|     `isinstance(node, ast.Call)` check alone misses it)."""
  192|     return bool(_called_names(node) & (GATED_CALLS | CORPUS_CALLABLES))

### scripts.analysis.corpus_read_census:_called_names  (scripts/analysis/corpus_read_census.py:157-164)
  157| def _called_names(node: ast.AST) -> set[str]:
  158|     out: set[str] = set()
  159|     for sub in ast.walk(node):
  160|         if isinstance(sub, ast.Call):
  161|             n = _call_name(sub)
  162|             if n:
  163|                 out.add(n)
  164|     return out

### scripts.analysis.corpus_read_census:_call_name  (scripts/analysis/corpus_read_census.py:128-135)
  128| def _call_name(node: ast.Call) -> str:
  129|     """`pd.read_csv(...)` -> 'read_csv'; `open(...)` -> 'open'; `Foo.bar.baz()` -> 'baz'."""
  130|     fn = node.func
  131|     if isinstance(fn, ast.Attribute):
  132|         return fn.attr
  133|     if isinstance(fn, ast.Name):
  134|         return fn.id
  135|     return ""

### scripts.analysis.corpus_read_census:_TaintVisitor._taint_of  (scripts/analysis/corpus_read_census.py:221-227)
  221|     def _taint_of(self, node: ast.AST) -> str | None:
  222|         ref = _root_ref(node)
  223|         if ref is None:
  224|             return None
  225|         if ref in self.local_gated or ref in self.class_self_gated:
  226|             return ref
  227|         return None

### scripts.analysis.corpus_read_census:_root_ref  (scripts/analysis/corpus_read_census.py:167-184)
  167| def _root_ref(node: ast.AST) -> str | None:
  168|     """Reduce `x`, `self.csv_path`, `guarded.filepath` to a single taint-lookup key.
  169| 
  170|     `self.csv_path` -> 'self.csv_path' (class-attr key). A bare Name -> its id.
  171|     Anything else (calls, subscripts, joins) -> None; those are handled by
  172|     `_classify_call`'s literal/call-based paths instead.
  173|     """
  174|     if isinstance(node, ast.Name):
  175|         return node.id
  176|     if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
  177|         return f"self.{node.attr}"
  178|     if isinstance(node, ast.Attribute):
  179|         # `guarded.filepath` -- taint follows the base object, not the attr name,
  180|         # since admit_csv_path()/admit_corpus() results expose their path via
  181|         # `.filepath`. Look through one `.attr` hop onto the base.
  182|         base = _root_ref(node.value)
  183|         return base
  184|     return None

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


============================== PACKET D-0039 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0039 (tier D) - root scripts.analysis.corpus_read_census:_TaintVisitor.visit_Call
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _TaintVisitor.visit_Call
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.corpus_read_census:_TaintVisitor.visit_Call  (scripts/analysis/corpus_read_census.py:241-249)
  241|     def visit_Call(self, node: ast.Call) -> None:
  242|         name = _call_name(node)
  243|         if name in READER_CALLS:
  244|             args = list(node.args) + [kw.value for kw in node.keywords if kw.value]
  245|             if args:
  246|                 t = self._taint_of(args[0])
  247|                 if t is not None and not (name == "open" and False):
  248|                     self.findings.append((node, CLASS_GATED, f"traced to seam via {t!r}"))
  249|         self.generic_visit(node)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.corpus_read_census:_call_name  scripts/analysis/corpus_read_census.py:128  `def _call_name(node: ast.Call) -> str:`  - `pd.read_csv(...)` -> 'read_csv'; `open(...)` -> 'open'; `Foo.bar.baz()` -> 'baz'.
- scripts.analysis.corpus_read_census:_TaintVisitor._taint_of  scripts/analysis/corpus_read_census.py:221  `def _taint_of(self, node: ast.AST) -> str | None:`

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


============================== PACKET D-0046 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0046 (tier D) - root scripts.analysis.crt_episode_number_trace:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_journey -> render_episode [i] -> render_ladder -> _f -> consumed_features -> geometry_operands -> _operand -> render_geometry
- Called from: scripts.analysis.crt_episode_number_trace:main, scripts.analysis.crt_episode_number_trace:render_journeys, scripts.analysis.crt_episode_number_trace:render_proof

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.crt_episode_number_trace:build_journey  (scripts/analysis/crt_episode_number_trace.py:506-597)
  506| def build_journey(ep: dict[str, Any], arm_name: str, arm=None) -> list[dict[str, Any]]:
  507|     """GUARD 2 — the ordered gate ladder, each rung tagged with HOW it is known.
  508| 
  509|     OBSERVED > DERIVED > INFERRED_BY_ORDER. The error this exists to prevent is calling
  510|     something OBSERVED when it was only inferred from control flow: a session REJECT is
  511|     observed (the engine emits reason + session_name), a session PASS is not — nothing is
  512|     emitted, and we know it only because build_trade was subsequently called.
  513|     """
  514|     bars = ep["bars"]
  515|     terminal = bars[-1]
  516|     retest_bar = next((b for b in bars if b["action"] == "RETEST_CONFIRMED"), None)
  517|     sg = next((b["score_gate"] for b in reversed(bars) if b.get("score_gate")), None)
  518|     zg = next((b["feature_cluster_similarity"] for b in reversed(bars) if b.get("feature_cluster_similarity")), None)
  519|     geom = terminal.get("geometry")
  520|     sess_reject = next(
  521|         (r for r in terminal["reasons"] if str(r["reason"]).startswith("off_session:")), None
  522|     )
  523|     came_from_shadow = bool((retest_bar or terminal)["state"].get("came_from_shadow"))
  524| 
  525|     rungs: list[dict[str, Any]] = []
  526| 
  527|     rungs.append({
  528|         "gate": "RETEST_CONFIRMED", "how": "OBSERVED", "status": "PASS",
  529|         "detail": f"action token at {retest_bar['timestamp']}" if retest_bar else "—",
  530|     })
  531| 
  532|     if sg is not None:
  533|         detail = (f"approve_with_soft_conf -> approved={sg['approved']}, "
  534|                   f"final_S={sg['final_S']:.6f}, reason={sg['reason']}, "
  535|                   f"tier_2={sg['tier_2_threshold']}")
  536|         if arm is not None and getattr(arm, "session_windows", None) is not None:
  537|             detail += f"\n{'':41}!! {SCORE_CONFOUND_NOTE}"
  538|         rungs.append({
  539|             "gate": "soft-conf score", "how": "OBSERVED",
  540|             "status": "PASS" if sg["approved"] else "STOP",
  541|             "detail": detail,
  542|         })
  543|     else:
  544|         rungs.append({"gate": "soft-conf score", "how": "INFERRED_BY_ORDER", "status": "PASS",
  545|                       "detail": "not captured on this bar; a later gate was reached"})
  546| 
  547|     rungs.append({
  548|         "gate": "shadow age-decay", "how": "OBSERVED" if came_from_shadow else "N/A",
  549|         "status": "PASS" if came_from_shadow else "N/A",
  550|         "detail": "episode is not a shadow candidate" if not came_from_shadow else "shadow decay applied",
  551|     })
  552| 
  553|     if zg is None:
  554|         rungs.append({"gate": "zone", "how": "INFERRED_BY_ORDER", "status": "PASS",
  555|                       "detail": "no zone rejection emitted and a later gate was reached"})
  556|     elif zg["how"] == "OBSERVED":
  557|         rungs.append({"gate": "zone", "how": "OBSERVED", "status": "STOP",
  558|                       "detail": zg["reason"]})
  559|     else:
  560|         rungs.append({
  561|             "gate": "zone", "how": "DERIVED",
  562|             "status": "PASS" if zg["passed"] else "STOP",
  563|             "detail": (f"mid=(h_ref {zg['h_ref']} + l_ref {zg['l_ref']})/2 = {zg['mid']:.5f} "
  564|                        f"vs entry {zg['entry']} — {zg['rule']}"),
  565|         })
  566| 
  567|     if sess_reject:
  568|         rungs.append({
  569|             "gate": "SESSION", "how": "OBSERVED", "status": "STOP",
  570|             "detail": f"{sess_reject['reason']} (session_name={sess_reject['session_name']})",
  571|         })
  572|         return rungs
  573| 
  574|     if geom is not None:
  575|         rungs.append({
  576|             "gate": "SESSION", "how": "INFERRED_BY_ORDER", "status": "PASS",
  577|             "detail": "no rejection emitted; known only because build_trade was subsequently called",
  578|         })
  579|         rungs.append({
  580|             "gate": "shadow advisory", "how": "N/A" if not came_from_shadow else "OBSERVED",
  581|             "status": "N/A" if not came_from_shadow else "PASS",
  582|             "detail": "episode is not a shadow candidate" if not came_from_shadow else "",
  583|         })
  584|         rungs.append({"gate": "build_trade", "how": "OBSERVED", "status": "CALLED",
  585|                       "detail": "executor.build_trade invoked (crt_engine_v2.py:3152)"})
  586|         rungs.append({
  587|             "gate": "SL guard", "how": "OBSERVED + DERIVED",
  588|             "status": "STOP" if geom.get("inverted") else "PASS",
  589|             "detail": (f"{geom.get('guard')}: sl {geom.get('sl'):.6f} vs entry {geom.get('entry')} "
  590|                        f"-> {'FALSE' if geom.get('inverted') else 'TRUE'}"
  591|                        + (f"  [{geom.get('guard_site')}]" if geom.get("inverted") else "")),
  592|         })
  593|         return rungs
  594| 
  595|     rungs.append({"gate": "SESSION", "how": "INFERRED_BY_ORDER", "status": "UNKNOWN",
  596|                   "detail": "no rejection and no build_trade call on the terminal bar"})
  597|     return rungs

### scripts.analysis.crt_episode_number_trace:render_episode  (scripts/analysis/crt_episode_number_trace.py:854-934)
  854| def render_episode(ep: dict[str, Any], arm_name: str, ctx: dict[str, Any], ftr_offset: int) -> str:
  855|     L: list[str] = []
  856|     L.append(f"# Episode {ep['terminal_ts']} — {ep['direction'] or '?'} — arm {arm_name}")
  857|     L.append("")
  858|     L.append(f"Terminal action: **{ep['terminal_action']}** at bar {ep['terminal_index']} "
  859|              f"({ep['terminal_ts']}, broker time). {len(ep['bars'])} bars rendered.")
  860|     L.append("")
  861|     L.append(render_ladder(ep, arm_name, ep.get("_arm")))
  862| 
  863|     for b in ep["bars"]:
  864|         o = b["ohlcv"]
  865|         st = b["state"]
  866|         decision = b["action"] in DECISION_ACTIONS
  867|         mark = "  ***DECISION BAR***" if decision else ""
  868|         L.append("---")
  869|         L.append(f"## BAR {b['bar_index']}  {b['timestamp']}  "
  870|                  f"[{b['state_before']} → {st['current_state']}]  action={b['action']}{mark}")
  871|         L.append("")
  872|         L.append(f"    OHLC   o={_f(o['open'],2)}  h={_f(o['high'],2)}  l={_f(o['low'],2)}  "
  873|                  f"c={_f(o['close'],2)}  v={_f(o['volume'],0)}")
  874|         L.append("")
  875| 
  876|         L.append("### CRT-consumed features")
  877|         L.append("")
  878|         L.append("| feature | value | FM id | formula |")
  879|         L.append("|---|---|---|---|")
  880|         for f in consumed_features(ctx, b["bar_index"] + ftr_offset):
  881|             L.append(f"| `{f['name']}` | {_f(f['value'])} | {f['fm_id'] or '—'} | "
  882|                      f"{(f['formula'] or '')[:70]} |")
  883|         L.append("")
  884| 
  885|         L.append("### CRT state (named values)")
  886|         L.append("")
  887|         L.append("| variable | value |")
  888|         L.append("|---|---|")
  889|         for k in ("current_state", "direction", "atr_abs", "ema_fast_val", "ema_slow_val",
  890|                   "soft_conf_candles", "evaluating_soft_conf", "came_from_shadow"):
  891|             L.append(f"| `state.{k}` | {_f(st.get(k))} |")
  892|         for grp in ("active_range", "sweep_event", "displacement_candle", "retest_candle",
  893|                     "risk_score"):
  894|             sub = st.get(grp)
  895|             if not sub:
  896|                 L.append(f"| `state.{grp}` | — |")
  897|                 continue
  898|             for k, v in sub.items():
  899|                 L.append(f"| `state.{grp}.{k}` | {_f(v)} |")
  900|         if st.get("cached_features"):
  901|             for k, v in sorted(st["cached_features"].items()):
  902|                 L.append(f"| `state.cached_features['{k}']` | {_f(v)} |")
  903|         L.append("")
  904| 
  905|         if b["reasons"]:
  906|             L.append("### Rejection")
  907|             L.append("")
  908|             for r in b["reasons"]:
  909|                 extra = f" (session_name=`{r['session_name']}`)" if r["session_name"] else ""
  910|                 L.append(f"- `{r['reason']}`{extra}")
  911|             L.append("")
  912| 
  913|         if b["geometry"]:
  914|             L.append("### SL operands (provenance-classed)")
  915|             L.append("")
  916|             L.append("| operand | value | class | source | note |")
  917|             L.append("|---|---|---|---|---|")
  918|             for op in geometry_operands(b["geometry"], ep, b["timestamp"]):
  919|                 L.append(f"| `{op['name']}` | {_f(op['value'])} | **{op['class']}** | "
  920|                          f"`{op['source']}` | {op['note']} |")
  921|             L.append("")
  922|             L.append(render_geometry(b["geometry"]))
  923|             L.append(render_parity(b["geometry"]))
  924| 
  925|         if decision:
  926|             L.append("<details><summary>All 39 canonical features (ontology formula + value + "
  927|                      "interpretation)</summary>")
  928|             L.append("")
  929|             rec = full_feature_record(ctx, b["bar_index"] + ftr_offset)
  930|             L.append(FTR._render_bar_markdown(rec))
  931|             L.append("")
  932|             L.append("</details>")
  933|             L.append("")
  934|     return "\n".join(L)

### scripts.analysis.crt_episode_number_trace:render_ladder  (scripts/analysis/crt_episode_number_trace.py:722-737)
  722| def render_ladder(ep: dict[str, Any], arm_name: str, arm=None) -> str:
  723|     """GUARD 2 — the causal journey as a ladder, every rung showing HOW it is known."""
  724|     rungs = ep.get("journey") or build_journey(ep, arm_name, arm)
  725|     L = [f"### Causal journey — arm {arm_name}", "", "```"]
  726|     for i, r in enumerate(rungs):
  727|         mark = _STATUS_MARK.get(r["status"], r["status"])
  728|         L.append(f"{r['gate']:<20} {r['how']:<18} {mark}")
  729|         if r["detail"]:
  730|             L.append(f"{'':20} {'':18}    {r['detail']}")
  731|         if i < len(rungs) - 1:
  732|             L.append(f"{'':<8}v")
  733|     L.append(f"{'':<8}v")
  734|     L.append("       STOP" if rungs[-1]["status"] == "STOP" else "       (continues)")
  735|     L.append("```")
  736|     L.append("")
  737|     return "\n".join(L)

### scripts.analysis.crt_episode_number_trace:_f  (scripts/analysis/crt_episode_number_trace.py:711-716)
  711| def _f(v: Any, nd: int = 6) -> str:
  712|     if v is None:
  713|         return "—"
  714|     if isinstance(v, float):
  715|         return f"{v:.{nd}f}".rstrip("0").rstrip(".") if abs(v) < 1e7 else f"{v:.6g}"
  716|     return str(v)

### scripts.analysis.crt_episode_number_trace:consumed_features  (scripts/analysis/crt_episode_number_trace.py:234-253)
  234| def consumed_features(ctx: dict[str, Any], bar_index0: int) -> list[dict[str, Any]]:
  235|     """The CRT-consumed subset: name, value, FM id, formula."""
  236|     row = ctx["df"].iloc[bar_index0]
  237|     out = []
  238|     for name in CRT_CONSUMED:
  239|         if name not in ctx["df"].columns:
  240|             out.append({"name": name, "value": None, "fm_id": None, "formula": "(not emitted)"})
  241|             continue
  242|         v = row[name]
  243|         cit = FTR._citation_for(name, ctx["ontology_index"]) if name in CANONICAL_FEATURES else None
  244|         spec = (cit or {}).get("spec") or {}
  245|         out.append(
  246|             {
  247|                 "name": name,
  248|                 "value": None if v != v else float(v),
  249|                 "fm_id": (cit or {}).get("fm_id"),
  250|                 "formula": spec.get("formula") or spec.get("description") or "",
  251|             }
  252|         )
  253|     return out

### scripts.analysis.crt_episode_number_trace:geometry_operands  (scripts/analysis/crt_episode_number_trace.py:937-987)
  937| def geometry_operands(g: dict[str, Any], ep: dict[str, Any], terminal_ts: str) -> list[dict[str, Any]]:
  938|     """GUARD 1 — every SL operand as a classed, sourced row.
  939| 
  940|     The ATR pair is rendered TOGETHER at the point of use so a reader cannot substitute the
  941|     visually-closest ATR: the RETEST bar's atr_abs is shown and marked UNUSED.
  942|     """
  943|     retest_bar = next((b for b in ep["bars"] if b["action"] == "RETEST_CONFIRMED"), None)
  944|     retest_atr = retest_bar["state"]["atr_abs"] if retest_bar else None
  945|     retest_ts = retest_bar["timestamp"] if retest_bar else "?"
  946| 
  947|     # The SL operand must be the SOFT-CONF bar's atr_abs, never the RETEST bar's. They differ
  948|     # (07-22: 9.562143 vs 10.473571) and substituting the visually-closest one reproduces
  949|     # neither the engine's SL nor its rejection.
  950|     terminal_bar = ep["bars"][-1]
  951|     if terminal_bar.get("geometry") is g:
  952|         assert round(g["atr_abs"], 9) == round(float(terminal_bar["state"]["atr_abs"]), 9), (
  953|             f"ATR provenance: SL operand {g['atr_abs']} != soft-conf bar atr_abs "
  954|             f"{terminal_bar['state']['atr_abs']} @ {terminal_bar['timestamp']}"
  955|         )
  956|         if retest_atr is not None:
  957|             assert round(g["atr_abs"], 9) != round(float(retest_atr), 9) or retest_bar is terminal_bar, (
  958|                 "ATR provenance: SL operand equals the RETEST-bar ATR; the pair must be "
  959|                 "distinguishable for this episode or the guard proves nothing"
  960|             )
  961| 
  962|     ops = [
  963|         _operand("direction", g["direction"], "STATE", "state.direction", f"@ {terminal_ts}"),
  964|         _operand("entry", g["entry"], "STATE", "state.retest_candle.close",
  965|                  f"retest candle @ {retest_ts}"),
  966|     ]
  967|     if retest_atr is not None:
  968|         ops.append(_operand("atr_abs @ RETEST bar", retest_atr, "STATE", "state.atr_abs",
  969|                             f"@ {retest_ts} — NOT the operand"))
  970|     ops.append(_operand("atr_abs @ soft-conf bar", g["atr_abs"], "STATE", "state.atr_abs",
  971|                         f"@ {terminal_ts} — <<< build_trade operand"))
  972|     ops.append(_operand("sl_atr_buffer", g["sl_atr_buffer"], "CONFIG",
  973|                         "crt_engine.sl_atr_buffer", "CRTConfig field"))
  974|     if g.get("disp_high") is not None:
  975|         ops.append(_operand("disp_high", g["disp_high"], "STATE",
  976|                             "state.displacement_candle.high", ""))
  977|     if g.get("disp_low") is not None:
  978|         ops.append(_operand("disp_low", g["disp_low"], "STATE",
  979|                             "state.displacement_candle.low", ""))
  980|     if g.get("sweep_price") is not None:
  981|         ops.append(_operand("sweep", g["sweep_price"], "STATE", "state.sweep_event.price", ""))
  982|     ops.append(_operand("sl_trace", g["sl"], "DERIVED", g["sl_expr"], "recomputed by this script"))
  983|     if g.get("engine"):
  984|         ops.append(_operand("sl_engine", g["engine"]["sl"], "ENGINE", g["engine"]["source"],
  985|                             "engine's own value — NOT collapsed with sl_trace"))
  986|         ops.append(_operand("entry_engine", g["engine"]["entry"], "ENGINE", g["engine"]["source"], ""))
  987|     return ops

### scripts.analysis.crt_episode_number_trace:_operand  (scripts/analysis/crt_episode_number_trace.py:138-148)
  138| def _operand(name: str, value: Any, cls: str, source: str, note: str = "") -> dict[str, Any]:
  139|     """The single constructor for a displayed number. Raises on missing/unknown provenance."""
  140|     if cls not in PROVENANCE_CLASSES:
  141|         raise ValueError(
  142|             f"operand {name!r}: provenance class {cls!r} is missing or unknown. "
  143|             f"Known: {sorted(PROVENANCE_CLASSES)}. A number without provenance is an "
  144|             f"instrumentation error."
  145|         )
  146|     if not source:
  147|         raise ValueError(f"operand {name!r}: empty source. Name the field/expression it came from.")
  148|     return {"name": name, "value": value, "class": cls, "source": source, "note": note}

### scripts.analysis.crt_episode_number_trace:render_geometry  (scripts/analysis/crt_episode_number_trace.py:1021-1055)
 1021| def render_geometry(g: dict[str, Any]) -> str:
 1022|     L = ["### Execution geometry — `executor.build_trade` (crt_engine_v2.py:2191-2258)", "", "```"]
 1023|     L.append(f"direction  = state.direction                     = {g['direction']}")
 1024|     L.append(f"entry      = {g['entry_source']:<28} = {_f(g['entry'])}")
 1025|     L.append(f"atr        = state.atr_abs                       = {_f(g['atr_abs'])}")
 1026|     L.append(f"             ^ {g['atr_source']}")
 1027|     L.append(f"buffer     = config.sl_atr_buffer                = {_f(g['sl_atr_buffer'])}")
 1028|     if g.get("disp_high") is not None:
 1029|         L.append(f"disp_high  = state.displacement_candle.high      = {_f(g['disp_high'])}")
 1030|     if g.get("disp_low") is not None:
 1031|         L.append(f"disp_low   = state.displacement_candle.low       = {_f(g['disp_low'])}")
 1032|     if g.get("sweep_price") is not None:
 1033|         L.append(f"sweep      = state.sweep_event.price             = {_f(g['sweep_price'])}")
 1034|     L.append("")
 1035|     L.append(f"sl         = {g['sl_expr']}")
 1036|     L.append(f"           = {_f(g['sl'])}")
 1037|     L.append("")
 1038|     if g.get("inverted") is None:
 1039|         L.append("GUARD      : not evaluated (insufficient state)")
 1040|     elif g["inverted"]:
 1041|         L.append(f"GUARD ({g['guard']}): {_f(g['sl'])} vs entry {_f(g['entry'])}  ->  FALSE")
 1042|         L.append(f"  => build_trade returns None  [INVERTED SL]   {g['guard_site']}")
 1043|         L.append("  => no trade. TP1/TP2/risk_dist are never computed.")
 1044|     else:
 1045|         L.append(f"GUARD ({g['guard']}): PASSED")
 1046|         L.append(f"risk_dist  = |entry - sl|                        = {_f(g.get('risk_dist'))}")
 1047|         L.append(f"intent     = _derive_trade_intent(cached_features)= {g.get('intent')}")
 1048|         L.append(f"tp1        = entry ± tp1_mult*risk_dist ({_f(g.get('tp1_mult'))})   = {_f(g.get('tp1'))}")
 1049|         L.append(f"tp2        = entry ± tp2_mult*risk_dist ({_f(g.get('tp2_mult'))})   = {_f(g.get('tp2'))}")
 1050|     if g.get("actual"):
 1051|         L.append("")
 1052|         L.append(f"ENGINE Trade object: {json.dumps(g['actual'])}")
 1053|     L.append("```")
 1054|     L.append("")
 1055|     return "\n".join(L)
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.crt_episode_number_trace:render_parity  scripts/analysis/crt_episode_number_trace.py:990  `def render_parity(g: dict[str, Any]) -> str:`  - GUARD 3 — parity promoted from an internal assert to reader-visible evidence.
- scripts.analysis.crt_episode_number_trace:full_feature_record  scripts/analysis/crt_episode_number_trace.py:224  `def full_feature_record(ctx: dict[str, Any], bar_index0: int) -> dict[str, Any]:`  - All 39 features with ontology formula/source/value/interpretation for one bar.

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


============================== PACKET D-0071 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0071 (tier D) - root scripts.analysis.feature_math_decision_flip_probe:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _decile -> _stats [i] -> _to_md [i]
- Called from: scripts.analysis.feature_math_decision_flip_probe:_summarize, scripts.analysis.feature_math_decision_flip_probe:main
KNOWN (already recorded - do NOT re-report these):
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_math_decision_flip_probe:_decile  (scripts/analysis/feature_math_decision_flip_probe.py:138-143)
  138| def _decile(score, sorted_scores):
  139|     import bisect
  140|     if not sorted_scores:
  141|         return 0
  142|     rank = bisect.bisect_left(sorted_scores, score)
  143|     return min(9, int(10 * rank / len(sorted_scores)))  # 0..9

### scripts.analysis.feature_math_decision_flip_probe:_stats  (scripts/analysis/feature_math_decision_flip_probe.py:130-135)
  130| def _stats(xs):
  131|     if not xs:
  132|         return {"n": 0}
  133|     s = sorted(xs)
  134|     return {"n": len(s), "median": statistics.median(s),
  135|             "p95": s[min(len(s) - 1, int(0.95 * len(s)))], "max": s[-1]}

### scripts.analysis.feature_math_decision_flip_probe:_to_md  (scripts/analysis/feature_math_decision_flip_probe.py:279-308)
  279| def _to_md(r: dict) -> str:
  280|     ad, fr = r["adaptive"], r["frozen"]
  281|     d = r["distance_to_threshold_among_adaptive_flips"]
  282|     lines = [
  283|         "# Feature-Math Decision-Flip Probe — GD-001/GD-002 (Gate-2 Step 7c)",
  284|         "",
  285|         f"_Generated {r['generated_at']} · {r['symbol']} · {r['config_version']} · {r['events']} events · read-only._",
  286|         "",
  287|         "Branch A = current (body/total_wick) vs Branch B = canonical (body/candle_range), all else fixed;"
  288|         " decision = real EngineRunner.run() APPROVE(execute)/REJECT.",
  289|         "",
  290|         "## Decision flips",
  291|         "| mode | approve A (current) | approve B (canonical) | flips | flip rate | canonicalizing ADDS | REMOVES |",
  292|         "|---|---|---|---|---|---|---|",
  293|         f"| adaptive (real boundary) | {ad['approve_current_A']} | {ad['approve_canonical_B']} | "
  294|         f"**{ad['flips']}** | **{ad['flip_rate']:.3%}** | {ad['canonicalizing_adds_trade']} | {ad['canonicalizing_removes_trade']} |",
  295|         f"| frozen (fixed thresholds) | {fr['approve_current_A']} | {fr['approve_canonical_B']} | "
  296|         f"{fr['flips']} | {fr['flip_rate']:.3%} | {fr['canonicalizing_adds_trade']} | {fr['canonicalizing_removes_trade']} |",
  297|         "",
  298|         f"Distance-to-threshold among adaptive flips — |final−0.25| median {d['abs_fusion_gap_final_minus_0.25'].get('median',0):.4f} p95 {d['abs_fusion_gap_final_minus_0.25'].get('p95',0):.4f}; "
  299|         f"|final−dyn| median {d['abs_decision_gap_final_minus_dyn'].get('median',0):.4f} p95 {d['abs_decision_gap_final_minus_dyn'].get('p95',0):.4f}",
  300|         "",
  301|         f"Flip by reject-stage: {r['adaptive_flip_by_reject_stage']}",
  302|         f"Flip rate by regime: { {k: round(v['rate'],4) for k,v in r['adaptive_flip_rate_by_regime'].items()} }",
  303|         f"Flip rate by session: { {k: round(v['rate'],4) for k,v in r['adaptive_flip_rate_by_session'].items()} }",
  304|         f"Flip rate by score-decile: { {k: round(v['rate'],4) for k,v in r['adaptive_flip_rate_by_score_decile'].items()} }",
  305|         "",
  306|         f"> {r['scope_caveat']}",
  307|     ]
  308|     return "\n".join(lines)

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


============================== PACKET D-0085 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0085 (tier D) - root scripts.analysis.feature_trace_report:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _tree_fm_ids -> _tree_depth [i] -> _render_bar_markdown [i] -> _fmt_value -> _render_dep_tree_lines
- Called from: scripts.analysis.feature_trace_report:_build_feature_entry, scripts.analysis.feature_trace_report:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_trace_report:_tree_fm_ids  (scripts/analysis/feature_trace_report.py:251-269)
  251| def _tree_fm_ids(node: dict) -> list:
  252|     """Flat, de-duplicated FM-id list for every node BELOW the root (discovery order)."""
  253|     out, seen = [], set()
  254| 
  255|     def walk(n, is_root):
  256|         if not is_root:
  257|             key = n["name"]
  258|             if key not in seen:
  259|                 seen.add(key)
  260|                 out.append({
  261|                     "name": key,
  262|                     "fm_id": n["fm_id"] or ("[base]" if n["is_base_input"] else None),
  263|                     "is_base_input": n["is_base_input"],
  264|                 })
  265|         for c in n["children"]:
  266|             walk(c, False)
  267| 
  268|     walk(node, True)
  269|     return out

### scripts.analysis.feature_trace_report:_render_bar_markdown  (scripts/analysis/feature_trace_report.py:794-864)
  794| def _render_bar_markdown(record: dict) -> str:
  795|     lines = []
  796|     lines.append(f"## Bar {record['bar_number']} -- {record['timestamp']} UTC "
  797|                  f"(schema v{record['schema_version']}, PROD_VERSION={record['prod_config_version']})")
  798|     lines.append("")
  799|     o = record["ohlcv"]
  800|     lines.append("### Raw OHLCV")
  801|     lines.append(f"open={_fmt_value(o['open'])}  high={_fmt_value(o['high'])}  "
  802|                  f"low={_fmt_value(o['low'])}  close={_fmt_value(o['close'])}  volume={_fmt_value(o['volume'])}")
  803|     lines.append("")
  804|     lines.append("### Stage trace: OHLCV -> primitive -> derived -> normalization -> semantic -> canonical")
  805|     lines.append("(grouped by the REAL pipeline execution stage that materializes each column -- see "
  806|                  "the Pipeline Stage Column Ledger in the header for the full stage-by-stage picture)")
  807|     lines.append("")
  808| 
  809|     by_stage: dict = {}
  810|     for name, entry in record["features"].items():
  811|         idx = entry["created_by"]["stage_index"] or 0
  812|         by_stage.setdefault(idx, []).append((name, entry))
  813| 
  814|     for idx in sorted(by_stage):
  815|         lines.append(f"**{_stage_group_title(idx)}**")
  816|         for name, entry in by_stage[idx]:
  817|             val = _fmt_value(entry["value"]) if entry["warmup_gap"] is None else entry["warmup_gap"]
  818|             lines.append(f"  {name} = {val}")
  819|         lines.append("")
  820| 
  821|     lines.append("### Full per-feature ledger (all 39, CANONICAL_FEATURES order)")
  822|     lines.append("")
  823|     for name, entry in record["features"].items():
  824|         idx = entry["vector_index"]
  825|         oid = f" ({entry['ontology_id']})" if entry["ontology_id"] else ""
  826|         lines.append(f"[{idx:02d}] {name}{oid}")
  827|         lines.append(f"  formula:        {entry['formula']}")
  828|         lines.append(f"  created by:     {entry['created_by']['function']}"
  829|                      + (f" (pipeline stage {entry['created_by']['stage_index']}/{len(PIPELINE_STAGES)})"
  830|                         if entry['created_by']['stage_index'] else "")
  831|                      + f" -> writes column `{entry['created_by']['column']}`")
  832|         if entry["modified_by_stages"]:
  833|             mods = ", ".join(f"{m['stage_name']}() (stage {m['stage_index']})"
  834|                              for m in entry["modified_by_stages"])
  835|             lines.append(f"  rewritten by:   {mods} (detected across the rendered bars)")
  836|         val_str = entry["warmup_gap"] if entry["warmup_gap"] else _fmt_value(entry["value"])
  837|         lines.append(f"  value:          {val_str}")
  838|         lines.append(f"  dependency tree (declared depth {entry['declared_derivation_depth']}, "
  839|                      f"computed depth {entry['computed_tree_depth']}):")
  840|         for tree_line in _render_dep_tree_lines(entry["dependency_tree"]):
  841|             lines.append(f"    {tree_line}")
  842|         if entry["dependency_fm_ids"]:
  843|             fm_parts = [f"{d['name']}={d['fm_id']}" for d in entry["dependency_fm_ids"]]
  844|             lines.append(f"  depends on (FM-IDs): {', '.join(fm_parts)}")
  845|         if "pre_normalization_raw_value" in entry:
  846|             lines.append(f"  pre-zscore raw: {_fmt_value(entry['pre_normalization_raw_value'])}")
  847|         if "pre_normalization_seed_value" in entry:
  848|             lines.append(f"  pre-adaptive fixed-threshold seed: {_fmt_value(entry['pre_normalization_seed_value'])}")
  849|         lines.append(f"  normalization:  {entry['normalization_method']}")
  850|         if entry["cross_check_value"] is not None:
  851|             match_str = "MATCH" if entry["cross_check_matches"] else "MISMATCH"
  852|             lines.append(f"  cross-check:    {_fmt_value(entry['cross_check_value'])} ({match_str} vs pipeline column)")
  853|         bc = entry["birth_certificate"]
  854|         lines.append(f"  birth certificate: first available bar {bc['first_available_bar']} -- {bc['reason_text']}")
  855|         lines.append(f"  interpretation: [{entry['interpretation_class']}] {entry['interpretation']}")
  856|         lines.append("")
  857| 
  858|     lines.append(f"### Canonical feature vector (39-dim, CANONICAL_FEATURES order, schema v{record['schema_version']})")
  859|     vec_str = "[" + ", ".join(_fmt_value(v) for v in record["canonical_vector"]) + "]"
  860|     lines.append(vec_str)
  861|     lines.append("")
  862|     lines.append("---")
  863|     lines.append("")
  864|     return "\n".join(lines)

### scripts.analysis.feature_trace_report:_fmt_value  (scripts/analysis/feature_trace_report.py:786-791)
  786| def _fmt_value(v) -> str:
  787|     if v is None:
  788|         return "NOT_YET_AVAILABLE"
  789|     if isinstance(v, float):
  790|         return f"{v:.6g}"
  791|     return str(v)

### scripts.analysis.feature_trace_report:_render_dep_tree_lines  (scripts/analysis/feature_trace_report.py:282-296)
  282| def _render_dep_tree_lines(node: dict, indent: int = 0, is_root: bool = True) -> list:
  283|     """ASCII indented DAG with values substituted. Root line is the feature itself."""
  284|     lines = []
  285|     fm = f" [{node['fm_id']}]" if node["fm_id"] else (" [base input]" if node["is_base_input"] else "")
  286|     if node["value"] is not None:
  287|         val = _fmt_value(node["value"])
  288|     elif node["note"]:
  289|         val = f"({node['note']})"
  290|     else:
  291|         val = "NOT_YET_AVAILABLE"
  292|     prefix = "" if is_root else "|  " * (indent - 1) + "+- "
  293|     lines.append(f"{prefix}{node['name']} = {val}{fm}")
  294|     for child in node["children"]:
  295|         lines.extend(_render_dep_tree_lines(child, indent + 1, False))
  296|     return lines
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_trace_report:_stage_group_title  scripts/analysis/feature_trace_report.py:645  `def _stage_group_title(stage_index) -> str:`
TRIVIAL (omitted, <= 4 lines): _tree_depth

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
walk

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


============================== PACKET D-0086 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0086 (tier D) - root scripts.analysis.feature_trace_report:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _dependency_value -> _to_native -> _cross_check [i] -> _build_dep_tree [i] -> _tree_unresolved_leaves [i] -> _birth_certificate [i] -> _transitive_deps -> _declared_window_keys
- Called from: scripts.analysis.feature_trace_report:_build_bar_record, scripts.analysis.feature_trace_report:_build_feature_entry

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_trace_report:_dependency_value  (scripts/analysis/feature_trace_report.py:369-381)
  369| def _dependency_value(dep: str, row: "pd.Series"):
  370|     """Returns (value_or_None, note_or_None). Never fabricates -- a genuinely unrecoverable
  371|     dependency gets an explicit note instead of a number."""
  372|     if dep == "timestamp":
  373|         return None, "shown as this bar's own timestamp above, not a numeric intermediate"
  374|     if dep in row.index:
  375|         val = row[dep]
  376|         return (None if val != val else float(val)), None
  377|     if dep in _DEP_COMPUTED_INLINE:
  378|         return _DEP_COMPUTED_INLINE[dep](row), None
  379|     if dep in _DEP_UNMATERIALIZED_NOTE:
  380|         return None, _DEP_UNMATERIALIZED_NOTE[dep]
  381|     return None, f"dependency {dep!r} not found as a materialized column"

### scripts.analysis.feature_trace_report:_to_native  (scripts/analysis/feature_trace_report.py:651-660)
  651| def _to_native(v):
  652|     if v is None:
  653|         return None
  654|     if isinstance(v, np.floating):
  655|         v = float(v)
  656|     elif isinstance(v, np.integer):
  657|         v = int(v)
  658|     if isinstance(v, float) and (v != v or math.isinf(v)):
  659|         return None
  660|     return v

### scripts.analysis.feature_trace_report:_cross_check  (scripts/analysis/feature_trace_report.py:539-590)
  539| def _cross_check(name: str, citation: dict, row: "pd.Series", cfg: dict, ont: dict):
  540|     if citation["is_raw_input"]:
  541|         return None, None
  542|     o, h, l, c = float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])
  543|     try:
  544|         if name == "body_size":
  545|             val = candle_math.body_size(o, c)
  546|         elif name == "candle_range":
  547|             val = candle_math.candle_range(h, l)
  548|         elif name == "body_ratio":
  549|             val = compute_composition("body_ratio", o, h, l, c, ontology=ont)
  550|         elif citation["section"] == "derived_metrics":
  551|             atr = float(row["atr"])
  552|             if name == "disp_strength":
  553|                 val = compute_derived(
  554|                     "disp_strength", ontology=ont, body_size=float(row["body_size"]), atr=atr,
  555|                     close=c, clip_low=cfg["disp_strength_clip_low"], clip_high=cfg["disp_strength_clip_high"],
  556|                 )
  557|             elif name == "retest_depth":
  558|                 if int(row["retest_flag"]) == 0:
  559|                     val = 0.0
  560|                 else:
  561|                     val = compute_derived(
  562|                         "retest_depth", ontology=ont, close=c, ema_fast=float(row["ema_fast"]), atr=atr,
  563|                         clip_low=cfg["retest_depth_clip_low"], clip_high=cfg["retest_depth_clip_high"],
  564|                     )
  565|             elif name == "ema_spread" and cfg["normalization_basis"] == "atr_relative":
  566|                 val = compute_derived("ema_spread", ontology=ont, ema_fast=float(row["ema_fast"]),
  567|                                        ema_slow=float(row["ema_slow"]), atr=atr)
  568|             elif name == "momentum_score" and cfg["normalization_basis"] == "atr_relative":
  569|                 close_delta = float(row["close"]) - float(row["prev_close"])
  570|                 val = compute_derived("momentum_score", ontology=ont, close_delta=close_delta, atr=atr)
  571|             elif name == "volatility_ratio":
  572|                 val = compute_derived("volatility_ratio", ontology=ont, high=h, low=l, atr=atr, close=c)
  573|             elif name == "liquidity_pressure_score":
  574|                 val = compute_derived(
  575|                     "liquidity_pressure_score", ontology=ont, distance=float(row["liquidity_distance"]),
  576|                     decay_coeff=cfg["liquidity_decay_coeff"], nan_sentinel=cfg["liquidity_nan_sentinel"],
  577|                 )
  578|             else:
  579|                 return None, None
  580|         else:
  581|             return None, None
  582|     except Exception as exc:  # pragma: no cover -- defensive; a cross-check failure must not crash the report
  583|         logger.warning("cross-check failed for %s: %s", name, exc)
  584|         return None, None
  585| 
  586|     pipeline_val = row[name]
  587|     if pipeline_val != pipeline_val:  # NaN -- warmup, nothing to compare against
  588|         return float(val), None
  589|     matches = abs(float(val) - float(pipeline_val)) <= max(1e-4, 1e-4 * abs(float(pipeline_val)))
  590|     return float(val), bool(matches)

### scripts.analysis.feature_trace_report:_build_dep_tree  (scripts/analysis/feature_trace_report.py:215-244)
  215| def _build_dep_tree(name: str, row: "pd.Series", lineage: dict, _depth: int = 0,
  216|                     _ancestors: tuple = ()) -> dict:
  217|     """Recursive dependency tree with this bar's ACTUAL value substituted at every node.
  218| 
  219|     Grounds at the ontology's declared `base_inputs`. A cycle or a depth-cap hit raises rather
  220|     than silently truncating -- a quietly-truncated lineage tree is worse than no tree.
  221|     """
  222|     if name in _ancestors:
  223|         raise RuntimeError(f"dependency cycle detected: {' -> '.join(_ancestors + (name,))}")
  224|     if _depth > _TREE_DEPTH_CAP:
  225|         raise RuntimeError(
  226|             f"dependency tree exceeded depth cap {_TREE_DEPTH_CAP} at {name!r} "
  227|             f"(path: {' -> '.join(_ancestors)})"
  228|         )
  229|     value, note = _dependency_value(name, row)
  230|     is_base = name in lineage["base_inputs"]
  231|     node = {
  232|         "name": name,
  233|         "value": _to_native(value),
  234|         "note": note,
  235|         "fm_id": lineage["fm_ids"].get(name),
  236|         "is_base_input": is_base,
  237|         "children": [],
  238|     }
  239|     if not is_base:
  240|         for dep in lineage["depends_on"].get(name, []):
  241|             node["children"].append(
  242|                 _build_dep_tree(dep, row, lineage, _depth + 1, _ancestors + (name,))
  243|             )
  244|     return node

### scripts.analysis.feature_trace_report:_tree_unresolved_leaves  (scripts/analysis/feature_trace_report.py:272-279)
  272| def _tree_unresolved_leaves(node: dict) -> list:
  273|     """Leaf nodes that are NOT declared base_inputs -- i.e. the tree failed to ground."""
  274|     out = []
  275|     if not node["children"] and not node["is_base_input"]:
  276|         out.append(node["name"])
  277|     for c in node["children"]:
  278|         out.extend(_tree_unresolved_leaves(c))
  279|     return out

### scripts.analysis.feature_trace_report:_birth_certificate  (scripts/analysis/feature_trace_report.py:424-469)
  424| def _birth_certificate(name: str, citation: dict, lineage: dict, first_valid: dict,
  425|                        col_first_valid: dict, cfg: dict) -> dict:
  426|     own_fv = first_valid.get(name)
  427|     own_bar = None if own_fv is None else own_fv + 1  # 1-based
  428| 
  429|     cands = [(d, col_first_valid[d]) for d in _transitive_deps(name, lineage)
  430|              if col_first_valid.get(d) is not None]
  431|     binding_dep, binding_fv = max(cands, key=lambda kv: kv[1]) if cands else (None, 0)
  432| 
  433|     own_window_bars = None if own_fv is None else own_fv - binding_fv
  434|     keys = _declared_window_keys(name, citation)
  435|     config_keys = {}
  436|     for k in keys:
  437|         short = k.split(".", 1)[1] if k.startswith("feature_pipeline.") else k
  438|         if short in cfg:
  439|             config_keys[k] = cfg[short]
  440| 
  441|     declared_lookback = (citation.get("spec") or {}).get("lookback")
  442| 
  443|     if own_fv is None or own_fv == 0:
  444|         reason = "Available from bar 1 -- no rolling history required."
  445|     elif own_window_bars == 0 and binding_dep:
  446|         reason = (f"Inherited entirely from `{binding_dep}` (first valid at bar {binding_fv + 1}); "
  447|                   f"this feature adds no rolling window of its own.")
  448|     else:
  449|         base = (f"`{binding_dep}` is valid from bar {binding_fv + 1}; this feature adds "
  450|                 f"{own_window_bars} more bar(s) of its own"
  451|                 if binding_dep else
  452|                 f"Requires {own_window_bars} bar(s) of rolling history")
  453|         if name in _EXTRA_WINDOW_CONFIG_KEYS:
  454|             base += (" via a MULTI-STAGE rolling chain (the ontology's declared dependency is "
  455|                      "semantic and skips the materialized intermediates -- see the Pipeline "
  456|                      "Stage Column Ledger for actual materialization)")
  457|         if config_keys:
  458|             base += " (config: " + ", ".join(f"{k}={v}" for k, v in config_keys.items()) + ")"
  459|         reason = base + "."
  460| 
  461|     return {
  462|         "first_available_bar": own_bar,
  463|         "binding_dependency": binding_dep,
  464|         "binding_dep_first_bar": None if binding_dep is None else binding_fv + 1,
  465|         "own_window_bars": own_window_bars,
  466|         "declared_lookback": declared_lookback,
  467|         "config_keys": config_keys,
  468|         "reason_text": reason,
  469|     }

### scripts.analysis.feature_trace_report:_transitive_deps  (scripts/analysis/feature_trace_report.py:202-212)
  202| def _transitive_deps(name: str, lineage: dict) -> list:
  203|     """Every transitive dependency of `name`, de-duplicated, in discovery order."""
  204|     out, seen, stack = [], set(), list(lineage["depends_on"].get(name, []))
  205|     while stack:
  206|         node = stack.pop(0)
  207|         if node in seen:
  208|             continue
  209|         seen.add(node)
  210|         out.append(node)
  211|         stack.extend(lineage["depends_on"].get(node, []))
  212|     return out

### scripts.analysis.feature_trace_report:_declared_window_keys  (scripts/analysis/feature_trace_report.py:409-421)
  409| def _declared_window_keys(name: str, citation: dict) -> list:
  410|     spec = citation.get("spec") or {}
  411|     keys = []
  412|     if spec.get("config_key"):
  413|         keys.append(spec["config_key"])
  414|     keys.extend(spec.get("config_keys") or [])
  415|     keys.extend(f"feature_pipeline.{k}" for k in _EXTRA_WINDOW_CONFIG_KEYS.get(name, ()))
  416|     seen, out = set(), []
  417|     for k in keys:
  418|         if k not in seen:
  419|             seen.add(k)
  420|             out.append(k)
  421|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- features.registry.composition_registry:compute_composition  src/features/registry/composition_registry.py:19  `def compute_composition(name: str, open_: float, high: float, low: float, close: float,`  - Compute a declared feature composition (e.g. body_ratio) from OHLC via the registry.
- features.registry.derived_registry:compute_derived  src/features/registry/derived_registry.py:84  `def compute_derived(name: str, ontology: dict | None = None, **inputs) -> float:`  - Compute a declared derived metric by name via the registry (NO eval).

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


============================== PACKET D-0089 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0089 (tier D) - root scripts.analysis.fm021_retest_depth_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): pipeline_retest_depth_from_arrays -> _pass [i] -> oracle_kernel_independent [i] -> representative_ohlcv [i] -> build_artifact [i]
- Called from: scripts.analysis.fm021_retest_depth_certification:main, scripts.analysis.fm021_retest_depth_certification:run_battery

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.fm021_retest_depth_certification:pipeline_retest_depth_from_arrays  (scripts/analysis/fm021_retest_depth_certification.py:225-256)
  225| def pipeline_retest_depth_from_arrays(
  226|     close: np.ndarray,
  227|     ema_fast: np.ndarray,
  228|     atr: np.ndarray,
  229|     liquidity_sweep: np.ndarray,
  230| ) -> tuple[np.ndarray, np.ndarray]:
  231|     """Reproduce pipeline vectors with pandas (reference production path)."""
  232|     df = pd.DataFrame(
  233|         {
  234|             "close": close,
  235|             "ema_fast": ema_fast,
  236|             "atr": atr,
  237|             "liquidity_sweep": liquidity_sweep,
  238|         }
  239|     )
  240|     recent_sweep = (
  241|         (df["liquidity_sweep"] != 0)
  242|         .rolling(window=GATE_WINDOW, min_periods=1)
  243|         .max()
  244|         .astype(bool)
  245|     )
  246|     near_fast_ema = (df["close"] - df["ema_fast"]).abs() <= (
  247|         GATE_BAND * df["atr"] * df["close"]
  248|     )
  249|     flag = (recent_sweep & near_fast_ema).astype(np.int8)
  250|     rd = np.where(
  251|         (flag == 1) & (df["atr"] > 0) & (df["close"] > 0),
  252|         (df["close"] - df["ema_fast"]).abs() / (df["atr"] * df["close"]),
  253|         0.0,
  254|     ).astype(np.float32)
  255|     rd = np.clip(rd, 0.0, 1.0).astype(np.float32)
  256|     return flag.to_numpy(), rd

### scripts.analysis.fm021_retest_depth_certification:oracle_kernel_independent  (scripts/analysis/fm021_retest_depth_certification.py:35-40)
   35| def oracle_kernel_independent(close: float, ema_fast: float, atr: float) -> float:
   36|     """Independent FM-021 kernel (scalar arithmetic only)."""
   37|     if atr > 0 and close > 0:
   38|         val = abs(close - ema_fast) / (atr * close)
   39|         return min(1.0, max(0.0, val))
   40|     return 0.0

### scripts.analysis.fm021_retest_depth_certification:representative_ohlcv  (scripts/analysis/fm021_retest_depth_certification.py:259-280)
  259| def representative_ohlcv(n: int = 600, seed: int = 11) -> pd.DataFrame:
  260|     rng = np.random.default_rng(seed)
  261|     t0 = datetime(2024, 1, 1)
  262|     price = 100.0
  263|     rows = []
  264|     for i in range(n):
  265|         o = price
  266|         c = price + float(rng.normal(0, 0.25))
  267|         h = max(o, c) + abs(float(rng.normal(0, 0.15)))
  268|         l = min(o, c) - abs(float(rng.normal(0, 0.15)))
  269|         rows.append(
  270|             dict(
  271|                 timestamp=t0 + timedelta(minutes=15 * i),
  272|                 open=o,
  273|                 high=h,
  274|                 low=l,
  275|                 close=c,
  276|                 volume=1000.0,
  277|             )
  278|         )
  279|         price = c
  280|     return pd.DataFrame(rows)

### scripts.analysis.fm021_retest_depth_certification:build_artifact  (scripts/analysis/fm021_retest_depth_certification.py:569-629)
  569| def build_artifact(checkpoint: dict, battery: dict) -> dict:
  570|     return {
  571|         "_doc": "M10 / F-054-RD retest_depth GATED production composition certification.",
  572|         "schema_version": "1.0",
  573|         "generated_at": datetime.now(timezone.utc).isoformat(),
  574|         "session": "M10",
  575|         "program": "F-054-RD",
  576|         "TARGET_FEATURE": "retest_depth",
  577|         "TARGET_IDENTITY": "GATED_PRODUCTION_COMPOSITION",
  578|         "COMPONENT_FORMULA_IDENTITY": "FM-021",
  579|         "FORMULA_IDENTITY": (
  580|             "canonical retest_depth has no standalone FM scalar identity for its full gated composition"
  581|         ),
  582|         "COMPOSITION_RELATION": (
  583|             "canonical retest_depth uses FM-021 as its on-gate mathematical kernel only; "
  584|             "FM-021 != full canonical series"
  585|         ),
  586|         "FULL_DEPENDENCIES": ["atr", "close", "ema_fast", "liquidity_sweep"],
  587|         "GATE_WINDOW": 10,
  588|         "GATE_WINDOW_SEMANTICS": "trailing causal, current bar included, min_periods=1",
  589|         "NEAR_BAND": "abs(close-ema_fast) <= 1.0 * atr * close (INCLUSIVE)",
  590|         "OFF_GATE_VALUE": 0.0,
  591|         "CANONICAL_DTYPE": "float32",
  592|         "CANONICAL_INDEX": 33,
  593|         "EXACT_EMISSION_ORDERING": [
  594|             "where(retest_flag==1 & atr>0 & close>0, abs(close-ema_fast)/(atr*close), 0.0)",
  595|             "astype(float32)",
  596|             "clip(0.0, 1.0)",
  597|             "astype(float32)",
  598|         ],
  599|         "source_of_truth": "src/features/feature_pipeline.py:599-610,648-653",
  600|         "checkpoint_start": {
  601|             "frontier": checkpoint["counts"],
  602|             "retest_depth": {
  603|                 "effective_state": checkpoint["retest_depth"]["effective_state"],
  604|                 "deps": checkpoint["dag_deps"],
  605|                 "blocking": checkpoint["retest_depth"].get("blocking_dependencies"),
  606|             },
  607|             "ledger_bytes": checkpoint["ledger_bytes"],
  608|             "ledger_sha256": checkpoint["ledger_sha256"],
  609|         },
  610|         "dag_correction": {
  611|             "before": ["atr", "ema_fast", "liquidity_sweep"],
  612|             "after": checkpoint["dag_deps"],
  613|             "mechanism": (
  614|                 "Authoritative _NODES in scripts/analysis/feature_dag_layers.py updated; "
  615|                 "live build_dag() supplies deps to resolver; historical SEEDED line NOT rewritten"
  616|             ),
  617|             "LEDGER_HISTORY_REWRITTEN": "NO",
  618|         },
  619|         "probes": battery,
  620|         "PER_NODE_VERDICT": battery["overall_verdict"],
  621|         "PRODUCTION_BEHAVIOR_CHANGED": "NO",
  622|         "authority": (
  623|             "research/governance only — descriptive certification; grants no runtime/production authority (§6.5)"
  624|         ),
  625|         "scope_boundary": (
  626|             "retest_depth only. FM-021 formula/derived_math unchanged. No new FM-ID. "
  627|             "No L4. No production math change."
  628|         ),
  629|     }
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


============================== PACKET D-0101 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0101 (tier D) - root scripts.analysis.gen_code_map:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _mid -> emit_dot [i] -> emit_mermaid_doc [i] -> _l0_mermaid -> emit_module_roles [i] -> _module_role -> _module_path
- Called from: scripts.analysis.gen_code_map:_package_mermaid, scripts.analysis.gen_code_map:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.gen_code_map:emit_dot  (scripts/analysis/gen_code_map.py:151-167)
  151| def emit_dot(modules, edges) -> str:
  152|     pkgs: dict[str, list[str]] = {}
  153|     for m in sorted(modules):
  154|         pkgs.setdefault(_pkg(m), []).append(m)
  155|     lines = ["digraph code_map {", '    rankdir=LR;', '    node [shape=box, fontsize=10];', ""]
  156|     for pkg in sorted(pkgs):
  157|         lines.append(f'    subgraph "cluster_{pkg}" {{')
  158|         lines.append(f'        label="{pkg}"; style="rounded";')
  159|         for m in pkgs[pkg]:
  160|             lines.append(f'        "{m}";')
  161|         lines.append("    }")
  162|     lines.append("")
  163|     for src in sorted(edges):
  164|         for dst in edges[src]:
  165|             lines.append(f'    "{src}" -> "{dst}";')
  166|     lines.append("}")
  167|     return "\n".join(lines) + "\n"

### scripts.analysis.gen_code_map:emit_mermaid_doc  (scripts/analysis/gen_code_map.py:209-233)
  209| def emit_mermaid_doc(modules, edges) -> str:
  210|     pkgs = sorted({_pkg(m) for m in modules})
  211|     parts = [
  212|         "# code-map.generated.md",
  213|         "",
  214|         "> **GENERATED — do not edit by hand.** Regenerate with "
  215|         "`python scripts/analysis/gen_code_map.py`. Narrative + how-to-navigate lives in "
  216|         "[`code-map.md`](code-map.md); module roles in "
  217|         "[`codebase-state-map.md`](codebase-state-map.md).",
  218|         "",
  219|         f"`src/` module-level import graph — {len(modules)} modules across "
  220|         f"{len(pkgs)} packages. Each per-package slice shows that package's modules and "
  221|         "everything they import (a loadable unit).",
  222|         "",
  223|         "## L0 — package dependency overview",
  224|         "",
  225|         _l0_mermaid(modules, edges),
  226|         "",
  227|     ]
  228|     for pkg in pkgs:
  229|         parts.append(f"## {pkg}")
  230|         parts.append("")
  231|         parts.append(_package_mermaid(pkg, modules, edges))
  232|         parts.append("")
  233|     return "\n".join(parts) + "\n"

### scripts.analysis.gen_code_map:_l0_mermaid  (scripts/analysis/gen_code_map.py:170-184)
  170| def _l0_mermaid(modules, edges) -> str:
  171|     pkg_edges: set[tuple[str, str]] = set()
  172|     for src in edges:
  173|         for dst in edges[src]:
  174|             a, b = _pkg(src), _pkg(dst)
  175|             if a != b:
  176|                 pkg_edges.add((a, b))
  177|     pkgs = sorted({_pkg(m) for m in modules})
  178|     out = ["```mermaid", "flowchart LR"]
  179|     for p in pkgs:
  180|         out.append(f'    {p}["{p}"]')
  181|     for a, b in sorted(pkg_edges):
  182|         out.append(f"    {a} --> {b}")
  183|     out.append("```")
  184|     return "\n".join(out)

### scripts.analysis.gen_code_map:emit_module_roles  (scripts/analysis/gen_code_map.py:259-295)
  259| def emit_module_roles(modules) -> tuple[str, int, int]:
  260|     """Per-module role table (docstring line 1). Returns (markdown, documented, total)."""
  261|     pkgs: dict[str, list[str]] = {}
  262|     for m in sorted(modules):
  263|         pkgs.setdefault(_pkg(m), []).append(m)
  264|     total = documented = 0
  265|     body: list[str] = []
  266|     for pkg in sorted(pkgs):
  267|         body += [f"### `src/{pkg}/`", "", "| Module | Role (docstring line 1) |", "| --- | --- |"]
  268|         for m in pkgs[pkg]:
  269|             total += 1
  270|             role = _module_role(_module_path(m))
  271|             if role:
  272|                 documented += 1
  273|                 cell = role.replace("|", "\\|")
  274|             else:
  275|                 cell = "_(no module docstring)_"
  276|             body.append(f"| `{m}` | {cell} |")
  277|         body.append("")
  278|     pct = (100 * documented // total) if total else 0
  279|     head = [
  280|         "# module-roles.generated.md",
  281|         "",
  282|         "> **GENERATED — do not edit by hand.** Regenerate with "
  283|         "`python scripts/analysis/gen_code_map.py`. One role line per `src/` module, taken from the "
  284|         "module docstring's first line. Package-level roles + key modules live in "
  285|         "[`codebase-state-map.md`](codebase-state-map.md) §1; the import graph is "
  286|         "[`code-map.generated.md`](code-map.generated.md).",
  287|         "",
  288|         "_`(no module docstring)` flags a module that should get a one-line docstring — that is the "
  289|         "actionable code gap, not a docs gap._",
  290|         "",
  291|         f"**Coverage: {documented}/{total} modules carry a docstring role ({pct}%).** "
  292|         f"{total - documented} flagged `(no module docstring)`.",
  293|         "",
  294|     ]
  295|     return "\n".join(head + body) + "\n", documented, total

### scripts.analysis.gen_code_map:_module_role  (scripts/analysis/gen_code_map.py:244-256)
  244| def _module_role(path: Path) -> str | None:
  245|     """First non-empty line of the module docstring, else None."""
  246|     try:
  247|         tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
  248|     except Exception:
  249|         return None
  250|     doc = ast.get_docstring(tree)
  251|     if not doc:
  252|         return None
  253|     for line in doc.splitlines():
  254|         if line.strip():
  255|             return line.strip()
  256|     return None

### scripts.analysis.gen_code_map:_module_path  (scripts/analysis/gen_code_map.py:236-241)
  236| def _module_path(dotted: str) -> Path:
  237|     """Resolve a dotted module name back to its .py file (or the package __init__.py)."""
  238|     p = _SRC.joinpath(*dotted.split(".")).with_suffix(".py")
  239|     if not p.exists():
  240|         p = _SRC.joinpath(*dotted.split(".")) / "__init__.py"
  241|     return p
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.gen_code_map:_pkg  scripts/analysis/gen_code_map.py:140  `def _pkg(mod: str) -> str:`
- scripts.analysis.gen_code_map:_package_mermaid  scripts/analysis/gen_code_map.py:187  `def _package_mermaid(pkg: str, modules, edges) -> str:`
TRIVIAL (omitted, <= 4 lines): _mid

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


============================== PACKET D-0109 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0109 (tier D) - root scripts.analysis.geometry_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _sink_targets -> _role_for [i] -> _transportish -> _subforms [i]
- Called from: scripts.analysis.geometry_census:scan_source

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.geometry_census:_sink_targets  (scripts/analysis/geometry_census.py:365-386)
  365| def _sink_targets(stmt):
  366|     """Yield (kind, symbol, value_node) for every write in an Assign/AnnAssign/AugAssign + calls."""
  367|     def tgt(t, v):
  368|         if isinstance(t, ast.Name):
  369|             yield ("name", t.id, v)
  370|         elif isinstance(t, ast.Attribute):
  371|             yield ("attribute", t.attr, v)
  372|         elif isinstance(t, ast.Subscript):
  373|             k = t.slice
  374|             if isinstance(k, ast.Constant) and isinstance(k.value, str):
  375|                 yield ("subscript", k.value, v)
  376|         elif isinstance(t, (ast.Tuple, ast.List)):
  377|             vals = v.elts if isinstance(v, (ast.Tuple, ast.List)) and len(v.elts) == len(t.elts) else [None] * len(t.elts)
  378|             for el, ev in zip(t.elts, vals):
  379|                 yield from tgt(el, ev)
  380|     if isinstance(stmt, ast.Assign):
  381|         for t in stmt.targets:
  382|             yield from tgt(t, stmt.value)
  383|     elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
  384|         yield from tgt(stmt.target, stmt.value)
  385|     elif isinstance(stmt, ast.AugAssign):
  386|         yield from tgt(stmt.target, stmt.value)

### scripts.analysis.geometry_census:_role_for  (scripts/analysis/geometry_census.py:414-436)
  414| def _role_for(vnode, env, funcmap):
  415|     """(role, _Form|None) for a governed-sink RHS — one rule for ALL sink kinds."""
  416|     ff = _resolve_form(vnode, env, funcmap)
  417|     # MD-1: a bare name/attribute/subscript READ whose form comes only from alias resolution
  418|     # TRANSPORTS an upstream derivation — it does not create new mathematics.
  419|     if ff and isinstance(_unwrap(vnode), (ast.Name, ast.Attribute, ast.Subscript)):
  420|         return "transport", _Form(ff.form, ff.flags | {"alias_of_derivation"})
  421|     if ff:
  422|         return "derivation", ff
  423|     if _transportish(vnode):
  424|         return "transport", None
  425|     v = _unwrap(vnode)
  426|     # literal data provision (test fixtures, alias tables): not a derivation
  427|     if isinstance(v, (ast.List, ast.Tuple, ast.Dict, ast.Set)) and all(
  428|         isinstance(e, ast.Constant) for e in getattr(v, "elts", []) or []
  429|     ):
  430|         return "transport", None
  431|     # ternary of transport branches (guarded read/None fallback): transport
  432|     if isinstance(v, ast.IfExp) and _transportish(v.body) and _transportish(v.orelse):
  433|         return "transport", None
  434|     if isinstance(v, (ast.BinOp, ast.UnaryOp, ast.Call, ast.IfExp)):
  435|         return "derivation", _Form("UNKNOWN_FORM")
  436|     return "unknown_write", None

### scripts.analysis.geometry_census:_transportish  (scripts/analysis/geometry_census.py:389-397)
  389| def _transportish(node) -> bool:
  390|     node = _unwrap(node)
  391|     if isinstance(node, ast.Call):
  392|         f = node.func
  393|         leaf = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
  394|         if leaf in ("get", "pop", "setdefault", "getattr") or leaf in _COERCION_LEAVES:
  395|             return True
  396|         return False
  397|     return isinstance(node, (ast.Subscript, ast.Attribute, ast.Name, ast.Constant))

### scripts.analysis.geometry_census:_subforms  (scripts/analysis/geometry_census.py:400-411)
  400| def _subforms(val, env, funcmap):
  401|     """Geometry forms appearing as SUB-expressions of an unresolved RHS (e.g. (high-low) inside
  402|     pd.concat for a true-range calc). Only consulted when the top level does not resolve, so a
  403|     resolved F6 never double-reports its own F1/F2 operands."""
  404|     found: dict = {}
  405|     for sub in ast.walk(val):
  406|         if sub is val:
  407|             continue
  408|         f = _resolve_form(sub, env, funcmap)
  409|         if f:
  410|             found.setdefault(f.form, f)
  411|     return found
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.geometry_census:_resolve_form  scripts/analysis/geometry_census.py:205  `def _resolve_form(node, env, funcmap):  # noqa: C901  (pattern matcher — deliberately explicit)`  - Return _Form for a geometry expression, else None. Single-level alias + helper resolution.
- scripts.analysis.geometry_census:_unwrap  scripts/analysis/geometry_census.py:136  `def _unwrap(node):`  - float(x) / x.clip(lower=eps) / np.where guard unwrap for denominator analysis.
- scripts.analysis.geometry_census:_Form.__init__  scripts/analysis/geometry_census.py:176  `def __init__(self, form, flags=(), weak=False):`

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

