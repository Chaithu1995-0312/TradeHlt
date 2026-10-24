
============================== PACKET B-0080 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0080 (tier B) - root governance.script_census:discover_paths
- Intended behaviour (spec):
  [governance.script_census] (authority: src/governance/script_census.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SITS script census core (PR-6 extract from scripts/analysis/script_census.py).
  - Library API for discovery + path-stable stub merge. CLI wrapper remains at ``scripts/analysis/script_census.py`` (thin). Inventory authority only — never import from trading spine (engine_runner / live_engine_hook / backtest_v2).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): discover_paths -> _is_excluded -> _file_has_main -> _hygiene_env_access -> default_category -> default_lifecycle
- Called from: scripts.analysis.script_census:main

CODE (only these functions are under review; STUBS are context only)
### governance.script_census:discover_paths  (src/governance/script_census.py:124-185)
  124| def discover_paths(
  125|     repo_root: Path | None = None,
  126|     *,
  127|     include_src_cli: bool = False,
  128| ) -> list[DiscoveredFile]:
  129|     """Walk scripts/** + root *.py; optional src/** with __main__."""
  130|     root = (repo_root or _REPO_ROOT).resolve()
  131|     found: list[DiscoveredFile] = []
  132| 
  133|     scripts_dir = root / "scripts"
  134|     if scripts_dir.is_dir():
  135|         for path in sorted(scripts_dir.rglob("*.py")):
  136|             if _is_excluded(path):
  137|                 continue
  138|             rel = normalize_posix(path.relative_to(root))
  139|             found.append(
  140|                 DiscoveredFile(
  141|                     path=rel,
  142|                     has_main=_file_has_main(path),
  143|                     hygiene_env_access=_hygiene_env_access(path),
  144|                     suggested_category=default_category(rel),
  145|                     suggested_lifecycle=default_lifecycle(rel),
  146|                 )
  147|             )
  148| 
  149|     for path in sorted(root.glob("*.py")):
  150|         if _is_excluded(path):
  151|             continue
  152|         rel = normalize_posix(path.name)
  153|         found.append(
  154|             DiscoveredFile(
  155|                 path=rel,
  156|                 has_main=_file_has_main(path),
  157|                 hygiene_env_access=_hygiene_env_access(path),
  158|                 suggested_category=default_category(rel),
  159|                 suggested_lifecycle=default_lifecycle(rel),
  160|             )
  161|         )
  162| 
  163|     if include_src_cli:
  164|         src_dir = root / "src"
  165|         if src_dir.is_dir():
  166|             for path in sorted(src_dir.rglob("*.py")):
  167|                 if _is_excluded(path):
  168|                     continue
  169|                 if not _file_has_main(path):
  170|                     continue
  171|                 rel = normalize_posix(path.relative_to(root))
  172|                 found.append(
  173|                     DiscoveredFile(
  174|                         path=rel,
  175|                         has_main=True,
  176|                         hygiene_env_access=_hygiene_env_access(path),
  177|                         suggested_category="ORPHAN",
  178|                         suggested_lifecycle="ACTIVE",
  179|                     )
  180|                 )
  181| 
  182|     by_path: dict[str, DiscoveredFile] = {}
  183|     for f in found:
  184|         by_path[f.path] = f
  185|     return [by_path[k] for k in sorted(by_path)]

### governance.script_census:_file_has_main  (src/governance/script_census.py:53-73)
   53| def _file_has_main(path: Path) -> bool:
   54|     try:
   55|         src = path.read_text(encoding="utf-8", errors="replace")
   56|         tree = ast.parse(src, filename=str(path))
   57|     except (OSError, SyntaxError):
   58|         return False
   59|     for node in tree.body:
   60|         if not isinstance(node, ast.If):
   61|             continue
   62|         test = node.test
   63|         if isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq):
   64|             left, comps = test.left, test.comparators
   65|             if (
   66|                 isinstance(left, ast.Name)
   67|                 and left.id == "__name__"
   68|                 and len(comps) == 1
   69|                 and isinstance(comps[0], ast.Constant)
   70|                 and comps[0].value == "__main__"
   71|             ):
   72|                 return True
   73|     return False

### governance.script_census:_hygiene_env_access  (src/governance/script_census.py:76-83)
   76| def _hygiene_env_access(path: Path) -> bool:
   77|     """Report-only: dotenv / os.environ / os.getenv presence."""
   78|     try:
   79|         text = path.read_text(encoding="utf-8", errors="replace")
   80|     except OSError:
   81|         return False
   82|     needles = ("os.environ", "os.getenv", "dotenv", "load_dotenv")
   83|     return any(n in text for n in needles)

### governance.script_census:default_category  (src/governance/script_census.py:86-112)
   86| def default_category(rel_posix: str) -> str:
   87|     """Directory heuristic — never returns CANONICAL_CLI (K17)."""
   88|     p = rel_posix
   89|     name = Path(p).name
   90|     if "/" not in p:
   91|         return "PROBE" if name.startswith("_") else "ORPHAN"
   92|     if p.startswith("scripts/probes/") or p.startswith("scripts/tmp/"):
   93|         return "PROBE"
   94|     if p.startswith("scripts/analysis/"):
   95|         return "DIAGNOSTIC"
   96|     if p.startswith("scripts/research/") or p.startswith("scripts/backtest/"):
   97|         return "RESEARCH_RUNNER"
   98|     if p.startswith("scripts/evaluation/") or p.startswith("scripts/portfolio/"):
   99|         return "RESEARCH_RUNNER"
  100|     if p.startswith("scripts/training/"):
  101|         return "TRAINING"
  102|     if p.startswith("scripts/governance/"):
  103|         return "GOVERNANCE"
  104|     if p.startswith("scripts/data/"):
  105|         return "DATA"
  106|     if p.startswith("scripts/maintenance/") or p.startswith("scripts/export/"):
  107|         return "MAINTENANCE"
  108|     if p.startswith("scripts/context/") or p.startswith("scripts/multi_llm/"):
  109|         return "GOVERNANCE"
  110|     if p.startswith("scripts/control_plane/") or p.startswith("scripts/groq_bridge/"):
  111|         return "GOVERNANCE"
  112|     return "ORPHAN"

### governance.script_census:default_lifecycle  (src/governance/script_census.py:115-121)
  115| def default_lifecycle(rel_posix: str) -> str:
  116|     name = Path(rel_posix).name
  117|     if "/" not in rel_posix and name.startswith("_"):
  118|         return "EPHEMERAL"
  119|     if rel_posix.startswith("scripts/probes/") or rel_posix.startswith("scripts/tmp/"):
  120|         return "EPHEMERAL"
  121|     return "ACTIVE"
STUBS (callees outside this flow - signature + first docstring line only)
- governance.script_registry:normalize_posix  src/governance/script_registry.py:89  `def normalize_posix(path: str | Path) -> str:`  - Repo-relative POSIX path (forward slashes, no leading ./).
TRIVIAL (omitted, <= 4 lines): _is_excluded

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


============================== PACKET B-0081 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0081 (tier B) - root governance.script_census:write_stubs
- Intended behaviour (spec):
  [governance.script_census] (authority: src/governance/script_census.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SITS script census core (PR-6 extract from scripts/analysis/script_census.py).
  - Library API for discovery + path-stable stub merge. CLI wrapper remains at ``scripts/analysis/script_census.py`` (thin). Inventory authority only — never import from trading spine (engine_runner / live_engine_hook / backtest_v2).
  [governance.script_registry] (authority: src/governance/script_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ScriptRegistry — inventory / debt visibility for scripts (SITS).
  - One JSONL line per script at ``data/script_registry.jsonl`` (GENERATED), seeded from hybrid PRIMARY truth: committed stubs (``docs/governance/script_registry_stubs.jsonl``) + optional Python overlays in ``scripts/governance/seed_script_registry.py``.
  - Sibling of ``governance.hypothesis_registry`` / ``governance.framework_registry``: same persistence (``utils.jsonl_writer``), same closed-schema / pinned-authority discipline.
  - Authority (CLAUDE.md §6.5): every record's ``authority`` is the pinned literal ``"inventory"``. This registry grants **no** promote / economic / production authority.
  - Schema: ``docs/reference/schemas.md §9.8``. Design: ``docs/implementation_plan/script-implementation-traceability-sits-design.md``. Enforced by ``tests/test_script_registry.py``. Query/CI: ``python scripts/governance/query_scripts.py --validate``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_stubs -> scr_num -> ScriptRegistry.new_stub_record [i]
- Called from: scripts.analysis.script_census:main

CODE (only these functions are under review; STUBS are context only)
### governance.script_census:write_stubs  (src/governance/script_census.py:188-243)
  188| def write_stubs(
  189|     out_path: Path,
  190|     discovered: Iterable[DiscoveredFile],
  191|     *,
  192|     timestamp: str = DEFAULT_STUB_TS,
  193| ) -> list[dict]:
  194|     """Path-stable merge (K14/K19). Preserve SCR ids; max+1 only for new paths."""
  195|     out_path = Path(out_path)
  196|     existing_by_path: dict[str, dict] = {}
  197|     if out_path.exists():
  198|         for rec in read_jsonl(out_path):
  199|             p = normalize_posix(rec.get("path", ""))
  200|             if p:
  201|                 existing_by_path[p] = rec
  202| 
  203|     max_n = 0
  204|     for rec in existing_by_path.values():
  205|         try:
  206|             max_n = max(max_n, scr_num(rec["id"]))
  207|         except (ValueError, KeyError):
  208|             continue
  209| 
  210|     disc_list = sorted(discovered, key=lambda x: x.path)
  211|     out: list[dict] = []
  212|     seen_paths: set[str] = set()
  213| 
  214|     for f in disc_list:
  215|         path = normalize_posix(f.path)
  216|         seen_paths.add(path)
  217|         if path in existing_by_path:
  218|             rec = dict(existing_by_path[path])
  219|             rec["path"] = path
  220|             rec["has_main"] = f.has_main
  221|             out.append(rec)
  222|         else:
  223|             max_n += 1
  224|             rec = ScriptRegistry.new_stub_record(
  225|                 script_id=f"SCR-{max_n:03d}",
  226|                 path=path,
  227|                 has_main=f.has_main,
  228|                 category=f.suggested_category,
  229|                 lifecycle=f.suggested_lifecycle,
  230|                 timestamp=timestamp,
  231|             )
  232|             out.append(rec)
  233| 
  234|     for path, rec in existing_by_path.items():
  235|         if path not in seen_paths:
  236|             out.append(dict(rec))
  237| 
  238|     out.sort(key=lambda r: r["id"])
  239|     out_path.parent.mkdir(parents=True, exist_ok=True)
  240|     with out_path.open("w", encoding="utf-8") as fh:
  241|         for rec in out:
  242|             fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
  243|     return out

### governance.script_registry:ScriptRegistry.new_stub_record  (src/governance/script_registry.py:726-759)
  726|     def new_stub_record(
  727|         *,
  728|         script_id: str,
  729|         path: str,
  730|         has_main: bool,
  731|         category: str = "ORPHAN",
  732|         lifecycle: str = "ACTIVE",
  733|         timestamp: str = "2026-08-02T00:00:00Z",
  734|     ) -> dict:
  735|         """Grandfather defaults (K18): always LOGIC_IN_SCRIPT, never auto N_A."""
  736|         return {
  737|             "id": script_id,
  738|             "path": normalize_posix(path),
  739|             "category": category,
  740|             "lifecycle": lifecycle,
  741|             "implementation_status": "LOGIC_IN_SCRIPT",
  742|             "owner_kind": "UNKNOWN",
  743|             "owner_ref": "",
  744|             "purpose": "GRANDFATHER_UNCLASSIFIED",
  745|             "task_refs": [],
  746|             "dest_modules": [],
  747|             "tests": [],
  748|             "config_keys": [],
  749|             "control_plane_id": None,
  750|             "agent_tool_id": None,
  751|             "has_main": has_main,
  752|             "superseded_by": None,
  753|             "created": timestamp,
  754|             "last_validated": timestamp,
  755|             "ttl_days": None,
  756|             "logic_in_script": True,
  757|             "notes": "",
  758|             "authority": AUTHORITY,
  759|         }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.
- governance.script_registry:normalize_posix  src/governance/script_registry.py:89  `def normalize_posix(path: str | Path) -> str:`  - Repo-relative POSIX path (forward slashes, no leading ./).
TRIVIAL (omitted, <= 4 lines): scr_num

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


============================== PACKET B-0082 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0082 (tier B) - root governance.script_census:census_report
- Intended behaviour (spec):
  [governance.script_census] (authority: src/governance/script_census.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SITS script census core (PR-6 extract from scripts/analysis/script_census.py).
  - Library API for discovery + path-stable stub merge. CLI wrapper remains at ``scripts/analysis/script_census.py`` (thin). Inventory authority only — never import from trading spine (engine_runner / live_engine_hook / backtest_v2).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): census_report
- Called from: scripts.analysis.script_census:main

CODE (only these functions are under review; STUBS are context only)
### governance.script_census:census_report  (src/governance/script_census.py:246-262)
  246| def census_report(discovered: list[DiscoveredFile]) -> dict:
  247|     by_cat: dict[str, int] = {}
  248|     env_hits = 0
  249|     main_hits = 0
  250|     for f in discovered:
  251|         by_cat[f.suggested_category] = by_cat.get(f.suggested_category, 0) + 1
  252|         if f.hygiene_env_access:
  253|             env_hits += 1
  254|         if f.has_main:
  255|             main_hits += 1
  256|     return {
  257|         "total": len(discovered),
  258|         "by_suggested_category": dict(sorted(by_cat.items())),
  259|         "has_main_count": main_hits,
  260|         "hygiene_env_access_count": env_hits,
  261|         "note": "hygiene_env_access is report-only; never fails --validate",
  262|     }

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


============================== PACKET B-0083 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0083 (tier B) - root governance.script_registry:load_canonical_allowlist
- Intended behaviour (spec):
  [governance.script_registry] (authority: src/governance/script_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ScriptRegistry — inventory / debt visibility for scripts (SITS).
  - One JSONL line per script at ``data/script_registry.jsonl`` (GENERATED), seeded from hybrid PRIMARY truth: committed stubs (``docs/governance/script_registry_stubs.jsonl``) + optional Python overlays in ``scripts/governance/seed_script_registry.py``.
  - Sibling of ``governance.hypothesis_registry`` / ``governance.framework_registry``: same persistence (``utils.jsonl_writer``), same closed-schema / pinned-authority discipline.
  - Authority (CLAUDE.md §6.5): every record's ``authority`` is the pinned literal ``"inventory"``. This registry grants **no** promote / economic / production authority.
  - Schema: ``docs/reference/schemas.md §9.8``. Design: ``docs/implementation_plan/script-implementation-traceability-sits-design.md``. Enforced by ``tests/test_script_registry.py``. Query/CI: ``python scripts/governance/query_scripts.py --validate``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_canonical_allowlist -> ScriptRegistry.__init__ [i] -> ScriptRegistry.load [i] -> ScriptRegistry.records [i] -> ScriptRegistry.get [i] -> ScriptRegistry.filter [i] -> ScriptRegistry.summary [i] -> ScriptRegistry.missing_impl_queue_lines [i]
- Called from: scripts.governance.query_scripts:main

CODE (only these functions are under review; STUBS are context only)
### governance.script_registry:load_canonical_allowlist  (src/governance/script_registry.py:104-112)
  104| def load_canonical_allowlist(path: "Path | str") -> set[str]:
  105|     """Load script_canonical_allowlist.json → set of POSIX paths."""
  106|     import json
  107| 
  108|     p = Path(path)
  109|     if not p.exists():
  110|         return set()
  111|     data = json.loads(p.read_text(encoding="utf-8"))
  112|     return {normalize_posix(x) for x in (data.get("paths") or [])}

### governance.script_registry:ScriptRegistry.load  (src/governance/script_registry.py:163-173)
  163|     def load(self, path: "Path | str | None" = None) -> int:
  164|         if path is not None:
  165|             self.path = Path(path)
  166|         if self.path is None:
  167|             raise ValueError("ScriptRegistry.load: no path given")
  168|         self._records = {}
  169|         for rec in read_jsonl(self.path):
  170|             sid = rec.get("id")
  171|             if sid:
  172|                 self._records[sid] = rec
  173|         return len(self._records)

### governance.script_registry:ScriptRegistry.filter  (src/governance/script_registry.py:184-208)
  184|     def filter(
  185|         self,
  186|         *,
  187|         category: Optional[str] = None,
  188|         lifecycle: Optional[str] = None,
  189|         implementation_status: Optional[str] = None,
  190|         task: Optional[str] = None,
  191|         path_substr: Optional[str] = None,
  192|         owner_kind: Optional[str] = None,
  193|     ) -> list[dict]:
  194|         out = self.records
  195|         if category is not None:
  196|             out = [r for r in out if r.get("category") == category]
  197|         if lifecycle is not None:
  198|             out = [r for r in out if r.get("lifecycle") == lifecycle]
  199|         if implementation_status is not None:
  200|             out = [r for r in out if r.get("implementation_status") == implementation_status]
  201|         if task is not None:
  202|             out = [r for r in out if task in (r.get("task_refs") or [])]
  203|         if path_substr is not None:
  204|             needle = path_substr.replace("\\", "/")
  205|             out = [r for r in out if needle in normalize_posix(r.get("path", ""))]
  206|         if owner_kind is not None:
  207|             out = [r for r in out if r.get("owner_kind") == owner_kind]
  208|         return sorted(out, key=lambda r: r.get("id", ""))

### governance.script_registry:ScriptRegistry.summary  (src/governance/script_registry.py:210-224)
  210|     def summary(self) -> dict:
  211|         def _tally(key: str) -> dict:
  212|             out: dict = {}
  213|             for r in self.records:
  214|                 out[r.get(key)] = out.get(r.get(key), 0) + 1
  215|             return dict(sorted(out.items(), key=lambda kv: str(kv[0])))
  216| 
  217|         return {
  218|             "total": len(self._records),
  219|             "by_category": _tally("category"),
  220|             "by_lifecycle": _tally("lifecycle"),
  221|             "by_implementation_status": _tally("implementation_status"),
  222|             "by_owner_kind": _tally("owner_kind"),
  223|             "authority": AUTHORITY,
  224|         }

### governance.script_registry:ScriptRegistry.missing_impl_queue_lines  (src/governance/script_registry.py:327-346)
  327|     def missing_impl_queue_lines(self) -> list[dict]:
  328|         """Machine lines for Orient / optional multi_llm build_queue helpers (no auto-mutate)."""
  329|         lines: list[dict] = []
  330|         for r in self.missing_impl():
  331|             lines.append({
  332|                 "kind": "SITS_MISSING_IMPL",
  333|                 "script_id": r.get("id"),
  334|                 "path": r.get("path"),
  335|                 "category": r.get("category"),
  336|                 "implementation_status": r.get("implementation_status"),
  337|                 "purpose": r.get("purpose"),
  338|                 "task_refs": r.get("task_refs") or [],
  339|                 "ttl_days": r.get("ttl_days"),
  340|                 "authority": AUTHORITY,
  341|                 "suggested_action": (
  342|                     "set dest_modules + notes (promotion plan) OR notes=wontfix:reason=… "
  343|                     "OR reclassify CLOSED_EPHEMERAL; extract only via user-gated PR-6"
  344|                 ),
  345|             })
  346|         return lines
STUBS (callees outside this flow - signature + first docstring line only)
- governance.script_registry:normalize_posix  src/governance/script_registry.py:89  `def normalize_posix(path: str | Path) -> str:`  - Repo-relative POSIX path (forward slashes, no leading ./).
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.
- governance.script_registry:ScriptRegistry.missing_impl  src/governance/script_registry.py:314  `def missing_impl(self) -> list[dict]:`  - logic_in_script with no valid promotion plan (visibility backlog; not a CI fail).
TRIVIAL (omitted, <= 4 lines): ScriptRegistry.__init__, ScriptRegistry.records, ScriptRegistry.get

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


============================== PACKET B-0084 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0084 (tier B) - root governance.script_registry:ScriptRegistry.debt_report_markdown
- Intended behaviour (spec):
  [governance.script_registry] (authority: src/governance/script_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ScriptRegistry — inventory / debt visibility for scripts (SITS).
  - One JSONL line per script at ``data/script_registry.jsonl`` (GENERATED), seeded from hybrid PRIMARY truth: committed stubs (``docs/governance/script_registry_stubs.jsonl``) + optional Python overlays in ``scripts/governance/seed_script_registry.py``.
  - Sibling of ``governance.hypothesis_registry`` / ``governance.framework_registry``: same persistence (``utils.jsonl_writer``), same closed-schema / pinned-authority discipline.
  - Authority (CLAUDE.md §6.5): every record's ``authority`` is the pinned literal ``"inventory"``. This registry grants **no** promote / economic / production authority.
  - Schema: ``docs/reference/schemas.md §9.8``. Design: ``docs/implementation_plan/script-implementation-traceability-sits-design.md``. Enforced by ``tests/test_script_registry.py``. Query/CI: ``python scripts/governance/query_scripts.py --validate``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ScriptRegistry.debt_report_markdown -> ScriptRegistry.promotion_debt -> ScriptRegistry.age_days -> ScriptRegistry.parse_created -> ScriptRegistry.is_valid_promotion_plan -> ScriptRegistry.missing_impl
- Called from: governance.script_registry:ScriptRegistry.missing_impl_queue_lines, scripts.governance.query_scripts:main

CODE (only these functions are under review; STUBS are context only)
### governance.script_registry:ScriptRegistry.debt_report_markdown  (src/governance/script_registry.py:348-433)
  348|     def debt_report_markdown(
  349|         self,
  350|         *,
  351|         now: Optional[datetime] = None,
  352|     ) -> str:
  353|         """Human report: TTL debt (CI-binding) + missing-impl counts (visibility)."""
  354|         if now is None:
  355|             now = datetime.now(timezone.utc)
  356|         debt = self.promotion_debt(now=now)
  357|         missing = self.missing_impl()
  358|         with_ttl = [
  359|             r for r in self.records
  360|             if r.get("ttl_days") is not None
  361|             and r.get("lifecycle") not in TERMINAL_LIFECYCLES
  362|         ]
  363|         lines = [
  364|             "# Script promotion debt (SITS Phase 4)",
  365|             "",
  366|             f"Generated: {now.strftime('%Y-%m-%dT%H:%M:%SZ')}",
  367|             f"Authority: **inventory only** — no auto-extract; no promote power.",
  368|             "",
  369|             "## Summary",
  370|             "",
  371|             f"| Metric | Count |",
  372|             f"|---|---|",
  373|             f"| Total registry rows | {len(self.records)} |",
  374|             f"| Rows with `ttl_days` set | {len(with_ttl)} |",
  375|             f"| **TTL debt (CI-binding)** | **{len(debt)}** |",
  376|             f"| Missing-impl (visibility) | {len(missing)} |",
  377|             "",
  378|             "### TTL debt (expired `ttl_days`, no valid promotion plan)",
  379|             "",
  380|             "CI fails when this list is non-empty (`tests/test_script_registry.py`).",
  381|             "",
  382|         ]
  383|         if not debt:
  384|             lines.append("_None — floor green._")
  385|             lines.append("")
  386|         else:
  387|             lines.append("| ID | Path | ttl_days | Purpose |")
  388|             lines.append("|---|---|---|---|")
  389|             for r in debt:
  390|                 purpose = (r.get("purpose") or "").replace("|", "\\|")[:60]
  391|                 lines.append(
  392|                     f"| `{r.get('id')}` | `{r.get('path')}` | {r.get('ttl_days')} | {purpose} |"
  393|                 )
  394|             lines.append("")
  395| 
  396|         lines.extend([
  397|             "### Missing-impl (top 30 by id — visibility only)",
  398|             "",
  399|             "Not a CI fail. Export: `query_scripts.py --missing-impl --jsonl`.",
  400|             "",
  401|         ])
  402|         if not missing:
  403|             lines.append("_None._")
  404|             lines.append("")
  405|         else:
  406|             lines.append("| ID | Category | Path |")
  407|             lines.append("|---|---|---|")
  408|             for r in missing[:30]:
  409|                 lines.append(
  410|                     f"| `{r.get('id')}` | {r.get('category')} | `{r.get('path')}` |"
  411|                 )
  412|             if len(missing) > 30:
  413|                 lines.append(f"| … | … | *{len(missing) - 30} more* |")
  414|             lines.append("")
  415| 
  416|         lines.extend([
  417|             "### Curated TTL rows (tracked)",
  418|             "",
  419|             "| ID | Path | ttl_days | Plan OK |",
  420|             "|---|---|---|---|",
  421|         ])
  422|         for r in sorted(with_ttl, key=lambda x: x.get("id", "")):
  423|             plan = "yes" if self.is_valid_promotion_plan(r) else "NO"
  424|             lines.append(
  425|                 f"| `{r.get('id')}` | `{r.get('path')}` | {r.get('ttl_days')} | {plan} |"
  426|             )
  427|         lines.append("")
  428|         lines.append(
  429|             "*Generator: `ScriptRegistry.debt_report_markdown` · "
  430|             "schema §9.8 · design SITS PR-5*"
  431|         )
  432|         lines.append("")
  433|         return "\n".join(lines)

### governance.script_registry:ScriptRegistry.promotion_debt  (src/governance/script_registry.py:266-312)
  266|     def promotion_debt(
  267|         self,
  268|         *,
  269|         now: Optional[datetime] = None,
  270|         now_days: Optional[int] = None,
  271|     ) -> list[dict]:
  272|         """LOGIC_IN_SCRIPT with ttl expired and invalid plan (Phase-4 debt gate).
  273| 
  274|         Excludes ``ACCEPTED_COLOCATED``, terminal lifecycles, and ``ttl_days is null``
  275|         (grandfather/default: no debt until a curator sets TTL).
  276| 
  277|         Age resolution (first match wins):
  278|         1. ``now_days`` — test injection (days since created, integer)
  279|         2. calendar: ``now`` (default UTC now) vs parsed ``created``
  280|         """
  281|         if now is None and now_days is None:
  282|             now = datetime.now(timezone.utc)
  283| 
  284|         debt: list[dict] = []
  285|         for r in self.records:
  286|             if r.get("lifecycle") in TERMINAL_LIFECYCLES:
  287|                 continue
  288|             if r.get("implementation_status") == "ACCEPTED_COLOCATED":
  289|                 continue
  290|             if r.get("implementation_status") != "LOGIC_IN_SCRIPT":
  291|                 continue
  292|             if not r.get("logic_in_script", True):
  293|                 continue
  294|             ttl = r.get("ttl_days")
  295|             if ttl is None:
  296|                 continue
  297|             ttl_i = int(ttl)
  298| 
  299|             if now_days is not None:
  300|                 age = float(now_days)
  301|             else:
  302|                 age_opt = self.age_days(r, now=now)
  303|                 if age_opt is None:
  304|                     continue
  305|                 age = age_opt
  306| 
  307|             if age <= ttl_i:
  308|                 continue
  309|             if self.is_valid_promotion_plan(r):
  310|                 continue
  311|             debt.append(r)
  312|         return sorted(debt, key=lambda r: r.get("id", ""))

### governance.script_registry:ScriptRegistry.age_days  (src/governance/script_registry.py:255-264)
  255|     def age_days(rec: dict, *, now: Optional[datetime] = None) -> Optional[float]:
  256|         """Days since ``created`` (float); None if created missing/unparseable."""
  257|         created = ScriptRegistry.parse_created(rec)
  258|         if created is None:
  259|             return None
  260|         if now is None:
  261|             now = datetime.now(timezone.utc)
  262|         elif now.tzinfo is None:
  263|             now = now.replace(tzinfo=timezone.utc)
  264|         return (now - created).total_seconds() / 86400.0

### governance.script_registry:ScriptRegistry.parse_created  (src/governance/script_registry.py:240-252)
  240|     def parse_created(rec: dict) -> Optional[datetime]:
  241|         """Parse record ``created`` ISO-8601 to aware UTC datetime; None if unparseable."""
  242|         raw = rec.get("created")
  243|         if not raw or not isinstance(raw, str):
  244|             return None
  245|         text = raw.strip().replace("Z", "+00:00")
  246|         try:
  247|             dt = datetime.fromisoformat(text)
  248|         except ValueError:
  249|             return None
  250|         if dt.tzinfo is None:
  251|             dt = dt.replace(tzinfo=timezone.utc)
  252|         return dt.astimezone(timezone.utc)

### governance.script_registry:ScriptRegistry.is_valid_promotion_plan  (src/governance/script_registry.py:229-237)
  229|     def is_valid_promotion_plan(rec: dict) -> bool:
  230|         """True if notes non-empty AND (dest_modules non-empty OR wontfix:reason=…)."""
  231|         notes = (rec.get("notes") or "").strip()
  232|         if not notes:
  233|             return False
  234|         dest = rec.get("dest_modules") or []
  235|         if isinstance(dest, list) and len(dest) >= 1:
  236|             return True
  237|         return bool(_WONTFIX_RE.search(notes))

### governance.script_registry:ScriptRegistry.missing_impl  (src/governance/script_registry.py:314-325)
  314|     def missing_impl(self) -> list[dict]:
  315|         """logic_in_script with no valid promotion plan (visibility backlog; not a CI fail)."""
  316|         out = [
  317|             r for r in self.records
  318|             if r.get("logic_in_script")
  319|             and r.get("implementation_status") not in (
  320|                 "CLOSED_EPHEMERAL", "N_A", "ACCEPTED_COLOCATED",
  321|             )
  322|             and r.get("lifecycle") not in TERMINAL_LIFECYCLES
  323|             and not self.is_valid_promotion_plan(r)
  324|         ]
  325|         return sorted(out, key=lambda r: r.get("id", ""))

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


============================== PACKET B-0085 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0085 (tier B) - root governance.script_registry:ScriptRegistry.coverage_against_disk
- Intended behaviour (spec):
  [governance.script_registry] (authority: src/governance/script_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ScriptRegistry — inventory / debt visibility for scripts (SITS).
  - One JSONL line per script at ``data/script_registry.jsonl`` (GENERATED), seeded from hybrid PRIMARY truth: committed stubs (``docs/governance/script_registry_stubs.jsonl``) + optional Python overlays in ``scripts/governance/seed_script_registry.py``.
  - Sibling of ``governance.hypothesis_registry`` / ``governance.framework_registry``: same persistence (``utils.jsonl_writer``), same closed-schema / pinned-authority discipline.
  - Authority (CLAUDE.md §6.5): every record's ``authority`` is the pinned literal ``"inventory"``. This registry grants **no** promote / economic / production authority.
  - Schema: ``docs/reference/schemas.md §9.8``. Design: ``docs/implementation_plan/script-implementation-traceability-sits-design.md``. Enforced by ``tests/test_script_registry.py``. Query/CI: ``python scripts/governance/query_scripts.py --validate``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ScriptRegistry.coverage_against_disk -> ScriptRegistry.grandfather_ratchet [i] -> ScriptRegistry.validate_all [i] -> ScriptRegistry.validate_paths -> ScriptRegistry.validate_colocated -> ScriptRegistry.validate_control_plane_parity -> ScriptRegistry.append [i] -> ScriptRegistry.validate_record
- Called from: governance.script_registry:ScriptRegistry.dump, scripts.governance.query_scripts:main

CODE (only these functions are under review; STUBS are context only)
### governance.script_registry:ScriptRegistry.coverage_against_disk  (src/governance/script_registry.py:486-502)
  486|     def coverage_against_disk(self, discovered_paths: set[str]) -> dict:
  487|         """Compare discovered disk paths vs non-terminal registry paths."""
  488|         disc = {normalize_posix(p) for p in discovered_paths}
  489|         reg_non_terminal: set[str] = set()
  490|         for r in self.records:
  491|             if r.get("lifecycle") in TERMINAL_LIFECYCLES:
  492|                 continue
  493|             reg_non_terminal.add(normalize_posix(r.get("path", "")))
  494|         unregistered = sorted(disc - reg_non_terminal)
  495|         missing_on_disk = sorted(reg_non_terminal - disc)
  496|         return {
  497|             "discovered": len(disc),
  498|             "registered_non_terminal": len(reg_non_terminal),
  499|             "unregistered": unregistered,
  500|             "missing_on_disk": missing_on_disk,
  501|             "ok": not unregistered,
  502|         }

### governance.script_registry:ScriptRegistry.grandfather_ratchet  (src/governance/script_registry.py:504-546)
  504|     def grandfather_ratchet(
  505|         self,
  506|         discovered_paths: set[str],
  507|         grandfather_paths: set[str],
  508|         *,
  509|         stub_purpose: str = "GRANDFATHER_UNCLASSIFIED",
  510|     ) -> dict:
  511|         """Phase-2 ENFORCE_NEW: paths outside the grandfather pin must be classified.
  512| 
  513|         For each path in ``discovered - grandfather``:
  514|         - must appear on a non-terminal registry row, and
  515|         - ``purpose`` must not be the auto-stub sentinel (overlay required).
  516| 
  517|         Grandfathered paths may keep ``purpose=GRANDFATHER_UNCLASSIFIED``.
  518|         """
  519|         disc = {normalize_posix(p) for p in discovered_paths}
  520|         gf = {normalize_posix(p) for p in grandfather_paths}
  521|         new_paths = sorted(disc - gf)
  522| 
  523|         by_path: dict[str, dict] = {}
  524|         for r in self.records:
  525|             if r.get("lifecycle") in TERMINAL_LIFECYCLES:
  526|                 continue
  527|             by_path[normalize_posix(r.get("path", ""))] = r
  528| 
  529|         unregistered: list[str] = []
  530|         unclassified: list[str] = []
  531|         for path in new_paths:
  532|             rec = by_path.get(path)
  533|             if rec is None:
  534|                 unregistered.append(path)
  535|                 continue
  536|             purpose = (rec.get("purpose") or "").strip()
  537|             if purpose == stub_purpose or purpose == "":
  538|                 unclassified.append(path)
  539| 
  540|         return {
  541|             "new_path_count": len(new_paths),
  542|             "new_paths": new_paths,
  543|             "unregistered": unregistered,
  544|             "unclassified": unclassified,
  545|             "ok": not unregistered and not unclassified,
  546|         }

### governance.script_registry:ScriptRegistry.validate_all  (src/governance/script_registry.py:569-590)
  569|     def validate_all(
  570|         self,
  571|         repo_root: "Path | str | None" = None,
  572|         *,
  573|         colocated_allowlist: Optional[set[str]] = None,
  574|         command_ids: Optional[set[str]] = None,
  575|         canonical_allowlist: Optional[set[str]] = None,
  576|         check_control_plane: bool = False,
  577|     ) -> list[ValidationError]:
  578|         errors: list[ValidationError] = []
  579|         if repo_root is not None:
  580|             errors.extend(self.validate_paths(repo_root))
  581|         if colocated_allowlist is not None:
  582|             errors.extend(self.validate_colocated(colocated_allowlist))
  583|         if check_control_plane:
  584|             errors.extend(
  585|                 self.validate_control_plane_parity(
  586|                     command_ids or set(),
  587|                     canonical_allowlist or set(),
  588|                 )
  589|             )
  590|         return errors

### governance.script_registry:ScriptRegistry.validate_paths  (src/governance/script_registry.py:437-455)
  437|     def validate_paths(self, repo_root: "Path | str") -> list[ValidationError]:
  438|         """Non-terminal lifecycle ⇒ path must exist under repo_root; terminal ⇒ optional."""
  439|         root = Path(repo_root)
  440|         errors: list[ValidationError] = []
  441|         for r in self.records:
  442|             sid = r.get("id", "?")
  443|             life = r.get("lifecycle")
  444|             rel = normalize_posix(r.get("path", ""))
  445|             if not rel:
  446|                 errors.append(ValidationError(sid, "path", "empty path"))
  447|                 continue
  448|             exists = (root / rel).is_file()
  449|             if life in TERMINAL_LIFECYCLES:
  450|                 continue
  451|             if not exists:
  452|                 errors.append(
  453|                     ValidationError(sid, "path", f"path not found for non-terminal lifecycle: {rel}")
  454|                 )
  455|         return errors

### governance.script_registry:ScriptRegistry.validate_colocated  (src/governance/script_registry.py:548-567)
  548|     def validate_colocated(
  549|         self,
  550|         allowlist: set[str],
  551|     ) -> list[ValidationError]:
  552|         """R6: ACCEPTED_COLOCATED paths must appear on the colocated allowlist."""
  553|         allow_norm = {normalize_posix(p) for p in allowlist}
  554|         errors: list[ValidationError] = []
  555|         for r in self.records:
  556|             if r.get("implementation_status") != "ACCEPTED_COLOCATED":
  557|                 continue
  558|             path = normalize_posix(r.get("path", ""))
  559|             if path not in allow_norm:
  560|                 errors.append(
  561|                     ValidationError(
  562|                         r.get("id", "?"),
  563|                         "colocated",
  564|                         f"ACCEPTED_COLOCATED path not on allowlist: {path}",
  565|                     )
  566|                 )
  567|         return errors

### governance.script_registry:ScriptRegistry.validate_control_plane_parity  (src/governance/script_registry.py:457-484)
  457|     def validate_control_plane_parity(
  458|         self,
  459|         command_ids: set[str],
  460|         allowlist: set[str],
  461|     ) -> list[ValidationError]:
  462|         """ACTIVE CANONICAL_CLI ⇒ control_plane_id in command_ids or path in allowlist."""
  463|         errors: list[ValidationError] = []
  464|         allow_norm = {normalize_posix(p) for p in allowlist}
  465|         for r in self.records:
  466|             if r.get("category") != "CANONICAL_CLI":
  467|                 continue
  468|             if r.get("lifecycle") != "ACTIVE":
  469|                 continue
  470|             sid = r.get("id", "?")
  471|             cp = r.get("control_plane_id")
  472|             path = normalize_posix(r.get("path", ""))
  473|             if cp and cp in command_ids:
  474|                 continue
  475|             if path in allow_norm:
  476|                 continue
  477|             errors.append(
  478|                 ValidationError(
  479|                     sid,
  480|                     "control_plane",
  481|                     f"ACTIVE CANONICAL_CLI lacks control_plane_id in catalog and path not allowlisted: {path}",
  482|                 )
  483|             )
  484|         return errors

### governance.script_registry:ScriptRegistry.append  (src/governance/script_registry.py:594-599)
  594|     def append(self, record: dict) -> None:
  595|         self.validate_record(record)
  596|         if self.path is None:
  597|             raise ValueError("ScriptRegistry.append: no path set (call load() or pass path=)")
  598|         append_jsonl(self.path, record)
  599|         self._records[record["id"]] = record

### governance.script_registry:ScriptRegistry.validate_record  (src/governance/script_registry.py:604-701)
  604|     def validate_record(
  605|         record: dict,
  606|         *,
  607|         colocated_allowlist: Optional[set[str]] = None,
  608|     ) -> None:
  609|         """Raise ValueError on schema / enum / authority / rule violation.
  610| 
  611|         Unknown keys are REJECTED so authority-granting fields cannot enter the schema.
  612|         """
  613|         missing = [f for f in _REQUIRED_FIELDS if f not in record]
  614|         if missing:
  615|             raise ValueError(f"record {record.get('id')!r} missing fields: {missing}")
  616|         unknown = [k for k in record if k not in _REQUIRED_FIELDS]
  617|         if unknown:
  618|             raise ValueError(
  619|                 f"{record.get('id')!r}: unknown keys {unknown} — the script schema is closed "
  620|                 "(§6.5: inventory authority only; no promote/threshold fields)"
  621|             )
  622| 
  623|         sid = record["id"]
  624|         if not isinstance(sid, str) or not _ID_RE.match(sid):
  625|             raise ValueError(f"id must match SCR-NNN, got {sid!r}")
  626| 
  627|         path = record["path"]
  628|         if not isinstance(path, str) or not path.strip():
  629|             raise ValueError(f"{sid}: path must be a non-empty string")
  630|         if "\\" in path:
  631|             raise ValueError(f"{sid}: path must be POSIX (got backslash): {path!r}")
  632| 
  633|         cat = record["category"]
  634|         if cat not in CATEGORY_ENUM:
  635|             raise ValueError(f"{sid}: category {cat!r} not in {sorted(CATEGORY_ENUM)}")
  636| 
  637|         life = record["lifecycle"]
  638|         if life not in LIFECYCLE_ENUM:
  639|             raise ValueError(f"{sid}: lifecycle {life!r} not in {sorted(LIFECYCLE_ENUM)}")
  640| 
  641|         impl = record["implementation_status"]
  642|         if impl not in IMPL_STATUS_ENUM:
  643|             raise ValueError(
  644|                 f"{sid}: implementation_status {impl!r} not in {sorted(IMPL_STATUS_ENUM)}"
  645|             )
  646| 
  647|         owner = record["owner_kind"]
  648|         if owner not in OWNER_KIND_ENUM:
  649|             raise ValueError(f"{sid}: owner_kind {owner!r} not in {sorted(OWNER_KIND_ENUM)}")
  650| 
  651|         if record["authority"] != AUTHORITY:
  652|             raise ValueError(f"{sid}: authority must be the pinned literal {AUTHORITY!r} (§6.5)")
  653| 
  654|         for list_field in _LIST_FIELDS:
  655|             if not isinstance(record[list_field], list):
  656|                 raise ValueError(f"{sid}: {list_field} must be a list")
  657| 
  658|         if not isinstance(record["has_main"], bool):
  659|             raise ValueError(f"{sid}: has_main must be bool")
  660|         if not isinstance(record["logic_in_script"], bool):
  661|             raise ValueError(f"{sid}: logic_in_script must be bool")
  662| 
  663|         if record["ttl_days"] is not None and not isinstance(record["ttl_days"], int):
  664|             raise ValueError(f"{sid}: ttl_days must be int or null")
  665| 
  666|         # agent_tool_id reserved for v1.1 — reject non-null in v1
  667|         if record["agent_tool_id"] is not None:
  668|             raise ValueError(
  669|                 f"{sid}: agent_tool_id must be null in v1 (reserved for v1.1 agent-tool parity)"
  670|             )
  671| 
  672|         purpose = record["purpose"]
  673|         if not isinstance(purpose, str) or not purpose.strip():
  674|             raise ValueError(f"{sid}: purpose must be a non-empty string")
  675| 
  676|         # R2: DEAD requires non-empty notes
  677|         notes = record.get("notes")
  678|         if not isinstance(notes, str):
  679|             raise ValueError(f"{sid}: notes must be a string")
  680|         if life == "DEAD" and not notes.strip():
  681|             raise ValueError(f"{sid}: lifecycle=DEAD requires non-empty notes")
  682| 
  683|         # R3: SUPERSEDED requires superseded_by
  684|         if life == "SUPERSEDED":
  685|             sb = record.get("superseded_by")
  686|             if not sb or not isinstance(sb, str):
  687|                 raise ValueError(f"{sid}: lifecycle=SUPERSEDED requires superseded_by SCR-id")
  688|             if not _ID_RE.match(sb):
  689|                 raise ValueError(f"{sid}: superseded_by must match SCR-NNN, got {sb!r}")
  690| 
  691|         # R5: N_A cannot claim logic_in_script
  692|         if impl == "N_A" and record["logic_in_script"] is True:
  693|             raise ValueError(f"{sid}: implementation_status=N_A cannot have logic_in_script=true")
  694| 
  695|         # R6: ACCEPTED_COLOCATED path on allowlist when provided
  696|         if impl == "ACCEPTED_COLOCATED" and colocated_allowlist is not None:
  697|             p = normalize_posix(path)
  698|             if p not in {normalize_posix(x) for x in colocated_allowlist}:
  699|                 raise ValueError(
  700|                     f"{sid}: ACCEPTED_COLOCATED path {p!r} not on colocated allowlist"
  701|                 )
STUBS (callees outside this flow - signature + first docstring line only)
- governance.script_registry:normalize_posix  src/governance/script_registry.py:89  `def normalize_posix(path: str | Path) -> str:`  - Repo-relative POSIX path (forward slashes, no leading ./).
- utils.jsonl_writer:append_jsonl  src/utils/jsonl_writer.py:23  `def append_jsonl(path: "Path | str", record: dict, *, fail_silent: bool = False) -> None:`  - Append one JSON record as a line to *path* (creating parent dirs).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
governance.framework_registry.ValidationError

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

