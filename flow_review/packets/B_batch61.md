
============================== PACKET B-0100 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0100 (tier B) - root governance.semantic_query:SemanticIndex.load
- Intended behaviour (spec):
  [governance.semantic_identity] (authority: src/governance/semantic_identity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_identity — Tier-3 derivation for the Semantic File Identity Layer.
  - Pure, dependency-light module. Computes the machine-derived (Tier 3, LOW confidence) slice of ``file_identity`` records for every code-universe path NOT already claimed by a curated (Tier 1/2) record in ``docs/governance/semantic_os/file_identities.yaml``.
  - Why Tier 3 is generated here rather than materialized in the YAML: a Tier-3 row asserts nothing a human decided — it is a pure path transform. Writing ~700+ of them into a tracked, hand-authored file is exactly the "generated content in a hand-authored source" anti-pattern ``SemanticOSRegistry.validate_no_derived_in_source`` exists to prevent; a deleted file would leave a dangling ``physical_path`` if materialized; and ``git diff`` on the curated YAML then shows only human decisions. See ``docs/governance/SEMANTIC_FILE_IDENTITY_REPORT.md`` §3.
  - Importable only by ``governance.semantic_os`` and ``governance.semantic_objects`` — this module is never on the runtime spine (enforced by ``tests/test_semantic_identity.py:: test_identity_layer_touches_no_runtime_module``).
  [governance.semantic_objects] (authority: src/governance/semantic_objects.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_objects — the GENERATED Object layer of the Semantic OS.
  - Every Python file in the repository becomes one Object record. **Nothing here is hand-authored.** Purpose, dependencies, consumers, config keys, tests, ownership, and entry points are all computed by joining artifacts that already exist, and every emitted field carries an explicit evidence class so a reader can tell a proven edge from a name-match.
  - PROVEN derived from the artifact that owns the fact (AST, an exact-path registry join) HEURISTIC a curated classification, or a name-based match that could be wrong TEXT_REFERENCE a textual hit — evidence that a string appears, nothing more
  - The universe is **disk enumeration**, never an artifact's row count. Artifacts are *enrichments*. This matters: the encyclopedia's 813 rows are stale against 844 code files on disk, and ``module_attribution`` covers 463 of 472 ``src/`` modules. Taking any of them as the denominator would silently under-report. ``coverage_report()`` publishes each gap instead of hiding it.
  - Import edges come from a fresh ``ast`` walk (``ast_import_census``), NOT from ``graph.dot``. ``graph.dot`` is ``src/``-scoped AND independently stale (measured 2026-08-08: 347 nodes vs 472 files), so it is kept only as a corroborating cross-check in ``graph_dot_agreement``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _read_json -> _citation_index [i] -> _findings_evidence_index [i] -> _framework_evidence_index [i] -> _test_text_index [i] -> derive_tier3_identities [i] -> derive_slug -> _normalize_segment
- Called from: governance.semantic_objects:_config_index, governance.semantic_objects:build_objects, scripts.governance.seed_semantic_os:build_records

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_objects:_citation_index  (src/governance/semantic_objects.py:399-416)
  399| def _citation_index() -> dict[str, list[str]]:
  400|     """path-or-basename -> citing docs. HEURISTIC: several rows store a bare basename."""
  401|     out: dict[str, set[str]] = {}
  402|     try:
  403|         text = _CITATION_MAP.read_text(encoding="utf-8")
  404|     except Exception:  # noqa: BLE001
  405|         return {}
  406|     for line in text.splitlines():
  407|         if not line.startswith("| `") or line.startswith("| ---"):
  408|             continue
  409|         cells = [c.strip() for c in line.strip().strip("|").split("|")]
  410|         if len(cells) < 3:
  411|             continue
  412|         path = cells[1].strip("` ")
  413|         docs = re.findall(r"`([^`]+\.md)`", cells[2])
  414|         if path:
  415|             out.setdefault(path.replace("\\", "/"), set()).update(docs)
  416|     return {k: sorted(v) for k, v in out.items()}

### governance.semantic_objects:_findings_evidence_index  (src/governance/semantic_objects.py:422-449)
  422| def _findings_evidence_index() -> dict[str, list[str]]:
  423|     """repo path -> finding ids citing it as evidence (exact path match only)."""
  424|     out: dict[str, set[str]] = {}
  425|     rows = _read_jsonl(_FINDINGS_JSONL)
  426|     if rows:
  427|         for row in rows:
  428|             fid = row.get("id")
  429|             if not fid or row.get("kind") == "meta":
  430|                 continue
  431|             for path in row.get("evidence_paths") or []:
  432|                 out.setdefault(str(path).replace("\\", "/"), set()).add(fid)
  433|         if out:
  434|             return {k: sorted(v) for k, v in out.items()}
  435|     # Fallback: the tracked findings doc is the source the export derives from anyway.
  436|     try:
  437|         text = _FINDINGS_DOC.read_text(encoding="utf-8")
  438|     except Exception:  # noqa: BLE001
  439|         return {}
  440|     current = None
  441|     for line in text.splitlines():
  442|         header = re.match(r"^###\s+(F-\d{3})\b", line)
  443|         if header:
  444|             current = header.group(1)
  445|             continue
  446|         if current:
  447|             for path in _PATH_IN_PROSE.findall(line):
  448|                 out.setdefault(path, set()).add(current)
  449|     return {k: sorted(v) for k, v in out.items()}

### governance.semantic_objects:_framework_evidence_index  (src/governance/semantic_objects.py:452-462)
  452| def _framework_evidence_index() -> dict[str, list[str]]:
  453|     out: dict[str, set[str]] = {}
  454|     for row in _read_jsonl(_FRAMEWORK_JSONL):
  455|         cid = row.get("id")
  456|         if not cid:
  457|             continue
  458|         for ev in row.get("evidence") or []:
  459|             path = str((ev or {}).get("path", "")).replace("\\", "/")
  460|             if path:
  461|                 out.setdefault(path, set()).add(cid)
  462|     return {k: sorted(v) for k, v in out.items()}

### governance.semantic_objects:_test_text_index  (src/governance/semantic_objects.py:465-480)
  465| def _test_text_index(paths: Iterable[str], root: Path = _ROOT) -> dict[str, list[str]]:
  466|     """basename -> test files whose TEXT mentions it. Textual evidence only, never coverage."""
  467|     test_files = sorted(p for p in paths if p.startswith("tests/"))
  468|     if not test_files:
  469|         test_files = sorted(_posix(p, root) for p in (root / "tests").rglob("*.py"))
  470|     bodies: list[tuple[str, str]] = []
  471|     for rel in test_files:
  472|         try:
  473|             bodies.append((rel, (root / rel).read_text(encoding="utf-8", errors="replace")))
  474|         except Exception:  # noqa: BLE001
  475|             continue
  476|     out: dict[str, set[str]] = {}
  477|     for rel, text in bodies:
  478|         for token in set(re.findall(r"\b([\w\-]+\.py)\b", text)):
  479|             out.setdefault(token, set()).add(rel)
  480|     return {k: sorted(v) for k, v in out.items()}

### governance.semantic_identity:derive_tier3_identities  (src/governance/semantic_identity.py:119-150)
  119| def derive_tier3_identities(paths: Iterable[str], curated: dict[str, dict]) -> list[dict]:
  120|     """Machine-derived identities for every path in ``paths`` not already claimed by ``curated``.
  121| 
  122|     Deterministic AND order-invariant: the result is a pure function of the *set* of remaining
  123|     paths, computed by sorting before grouping and before assigning dedup suffixes — calling this
  124|     twice, or once on a shuffled input, produces byte-identical output (required for
  125|     ``tests/test_semantic_os.py::test_seed_runs_and_is_byte_identical_on_rerun``).
  126| 
  127|     Collision handling: multiple paths that normalize to the same slug are grouped, sorted by
  128|     path, and every member after the first gets a visible ``__2``, ``__3``... suffix recorded in
  129|     ``derivation`` as ``path_slug/v1#dedup2`` — never silently renamed.
  130|     """
  131|     curated_paths = {
  132|         str(r.get("physical_path") or "").replace("\\", "/") for r in curated.values()
  133|     }
  134|     remaining = sorted({p.replace("\\", "/") for p in paths} - curated_paths)
  135| 
  136|     by_slug: dict[str, list[str]] = {}
  137|     for path in remaining:
  138|         by_slug.setdefault(derive_slug(path), []).append(path)
  139| 
  140|     records: list[dict] = []
  141|     for slug, group_paths in sorted(by_slug.items()):
  142|         group_paths = sorted(group_paths)
  143|         for idx, path in enumerate(group_paths):
  144|             if idx == 0:
  145|                 rid, derivation = slug, DERIVATION_VERSION
  146|             else:
  147|                 rid = f"{slug}__{idx + 1}"
  148|                 derivation = f"{DERIVATION_VERSION}#dedup{idx + 1}"
  149|             records.append(_tier3_record(rid, path, derivation))
  150|     return records

### governance.semantic_identity:derive_slug  (src/governance/semantic_identity.py:42-77)
   42| def derive_slug(rel_path: str) -> str:
   43|     """Deterministic, pure function of a repo-relative path -> a dotted lowercase slug.
   44| 
   45|     ``src/config_layer/crt_engine_v2.py``      -> ``config_layer.crt_engine_v2``
   46|     ``scripts/governance/seed_semantic_os.py`` -> ``scripts.governance.seed_semantic_os``
   47|     ``_scripts_functionality_export.py``       -> ``root.scripts_functionality_export``
   48| 
   49|     Always at least 2 segments (the id regex requires >=1 dot — see ``semantic_os._ID_RE``),
   50|     which is what guarantees disjointness from single-token MIAR entry ids like ``crt``.
   51|     """
   52|     posix = rel_path.replace("\\", "/")
   53|     trimmed = posix[: -len(".py")] if posix.endswith(".py") else posix
   54|     if trimmed.endswith("/__init__"):
   55|         trimmed = trimmed[: -len("/__init__")]
   56|     if trimmed in ("", "__init__"):
   57|         trimmed = "init"
   58| 
   59|     if trimmed.startswith("src/"):
   60|         segments = trimmed[len("src/"):].split("/")
   61|     elif trimmed.startswith("scripts/"):
   62|         segments = ["scripts"] + trimmed[len("scripts/"):].split("/")
   63|     else:
   64|         segments = ["root"] + trimmed.split("/")
   65| 
   66|     segments = [_normalize_segment(s) for s in segments if s]
   67|     if not segments:
   68|         segments = ["root", "unknown"]
   69|     if len(segments) == 1:
   70|         prefix = "src" if posix.startswith("src/") else ("scripts" if posix.startswith("scripts/") else "root")
   71|         segments = [prefix, segments[0]]
   72|     if len(segments) > 5:
   73|         # Deterministic elision: keep the top-level package plus the last two segments — enough
   74|         # to stay readable and to keep the id a pure function of the path.
   75|         segments = [segments[0]] + segments[-2:]
   76| 
   77|     return ".".join(segments)

### governance.semantic_identity:_normalize_segment  (src/governance/semantic_identity.py:31-39)
   31| def _normalize_segment(raw: str) -> str:
   32|     """Lowercase; non-alphanumeric runs -> single ``_``; strip edges; guard empty/leading-digit."""
   33|     s = _NON_ALNUM_RE.sub("_", raw.lower()).strip("_")
   34|     s = re.sub(r"_+", "_", s)
   35|     if not s:
   36|         return "x"
   37|     if s[0].isdigit():
   38|         s = "x_" + s
   39|     return s
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_objects:_read_jsonl  src/governance/semantic_objects.py:126  `def _read_jsonl(path: Path) -> list[dict]:`
- governance.semantic_objects:_posix  src/governance/semantic_objects.py:148  `def _posix(path: Path, root: Path = _ROOT) -> str:`
- governance.semantic_identity:_tier3_record  src/governance/semantic_identity.py:88  `def _tier3_record(rid: str, path: str, derivation: str) -> dict:`
TRIVIAL (omitted, <= 4 lines): _read_json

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


============================== PACKET B-0101 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0101 (tier B) - root governance.semantic_query:SemanticIndex.load
- Intended behaviour (spec):
  [governance.semantic_objects] (authority: src/governance/semantic_objects.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_objects — the GENERATED Object layer of the Semantic OS.
  - Every Python file in the repository becomes one Object record. **Nothing here is hand-authored.** Purpose, dependencies, consumers, config keys, tests, ownership, and entry points are all computed by joining artifacts that already exist, and every emitted field carries an explicit evidence class so a reader can tell a proven edge from a name-match.
  - PROVEN derived from the artifact that owns the fact (AST, an exact-path registry join) HEURISTIC a curated classification, or a name-based match that could be wrong TEXT_REFERENCE a textual hit — evidence that a string appears, nothing more
  - The universe is **disk enumeration**, never an artifact's row count. Artifacts are *enrichments*. This matters: the encyclopedia's 813 rows are stale against 844 code files on disk, and ``module_attribution`` covers 463 of 472 ``src/`` modules. Taking any of them as the denominator would silently under-report. ``coverage_report()`` publishes each gap instead of hiding it.
  - Import edges come from a fresh ``ast`` walk (``ast_import_census``), NOT from ``graph.dot``. ``graph.dot`` is ``src/``-scoped AND independently stale (measured 2026-08-08: 347 nodes vs 472 files), so it is kept only as a corroborating cross-check in ``graph_dot_agreement``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _read_source -> _imported_names [i] -> _package_for -> _encyclopedia_index [i] -> _read_jsonl -> _module_attribution_index [i] -> _script_registry_index [i] -> _config_index [i]
- Called from: governance.semantic_objects:_findings_evidence_index, governance.semantic_objects:_framework_evidence_index, governance.semantic_objects:_parse, governance.semantic_objects:ast_import_census, governance.semantic_objects:build_objects

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_objects:_read_source  (src/governance/semantic_objects.py:222-229)
  222| def _read_source(rel_path: str, root: Path = _ROOT) -> str:
  223|     """Read a .py file the way the interpreter does — ``utf-8-sig`` strips a leading BOM.
  224| 
  225|     Reading BOM'd files as plain ``utf-8`` leaves a U+FEFF that ``ast.parse`` rejects even though
  226|     CPython runs the file fine, which would report a false syntax error (real case in this repo:
  227|     ``scripts/governance/build_g001_consumer_attribution.py``).
  228|     """
  229|     return (root / rel_path).read_text(encoding="utf-8-sig", errors="replace")

### governance.semantic_objects:_imported_names  (src/governance/semantic_objects.py:243-264)
  243| def _imported_names(tree: ast.Module, rel_path: str) -> set[str]:
  244|     """Dotted names this module imports, including ``from X import Y`` -> ``X.Y`` candidates."""
  245|     names: set[str] = set()
  246|     package = _package_for(rel_path) or ""
  247|     for node in ast.walk(tree):
  248|         if isinstance(node, ast.Import):
  249|             for alias in node.names:
  250|                 names.add(alias.name)
  251|         elif isinstance(node, ast.ImportFrom):
  252|             if node.level:  # relative import — resolve against this file's package
  253|                 parts = package.split(".") if package else []
  254|                 base = ".".join(parts[: len(parts) - node.level + 1]) if parts else ""
  255|                 module = f"{base}.{node.module}" if node.module and base else (node.module or base)
  256|             else:
  257|                 module = node.module or ""
  258|             if not module:
  259|                 continue
  260|             names.add(module)
  261|             for alias in node.names:
  262|                 if alias.name != "*":
  263|                     names.add(f"{module}.{alias.name}")
  264|     return names

### governance.semantic_objects:_package_for  (src/governance/semantic_objects.py:177-186)
  177| def _package_for(rel_path: str) -> Optional[str]:
  178|     """Dotted package, with ``src/`` stripped so it joins against ``graph.dot`` node names."""
  179|     trimmed = rel_path[:-len(".py")] if rel_path.endswith(".py") else rel_path
  180|     if trimmed.endswith("/__init__"):
  181|         trimmed = trimmed[: -len("/__init__")]
  182|     if trimmed.startswith("src/"):
  183|         trimmed = trimmed[len("src/"):]
  184|     if "/" not in trimmed:
  185|         return None
  186|     return trimmed.rsplit("/", 1)[0].replace("/", ".")

### governance.semantic_objects:_encyclopedia_index  (src/governance/semantic_objects.py:361-366)
  361| def _encyclopedia_index() -> dict[str, dict]:
  362|     return {
  363|         str(r.get("path", "")).replace("\\", "/"): r
  364|         for r in _read_jsonl(_ENCYCLOPEDIA)
  365|         if r.get("path")
  366|     }

### governance.semantic_objects:_read_jsonl  (src/governance/semantic_objects.py:126-138)
  126| def _read_jsonl(path: Path) -> list[dict]:
  127|     out: list[dict] = []
  128|     try:
  129|         for line in path.read_text(encoding="utf-8").splitlines():
  130|             line = line.strip()
  131|             if line:
  132|                 try:
  133|                     out.append(json.loads(line))
  134|                 except Exception:  # noqa: BLE001
  135|                     continue
  136|     except Exception:  # noqa: BLE001
  137|         return []
  138|     return out

### governance.semantic_objects:_module_attribution_index  (src/governance/semantic_objects.py:369-374)
  369| def _module_attribution_index() -> dict[str, dict]:
  370|     return {
  371|         str(r.get("module_path", "")).replace("\\", "/"): r
  372|         for r in _read_jsonl(_MODULE_STUBS)
  373|         if r.get("module_path")
  374|     }

### governance.semantic_objects:_config_index  (src/governance/semantic_objects.py:382-396)
  382| def _config_index() -> tuple[dict[str, list[str]], dict[str, str]]:
  383|     """file path -> config keys it consumes, plus each key's reachability verdict."""
  384|     loaded = _read_json(_CONFIG_GRAPH)
  385|     graph = loaded if isinstance(loaded, dict) else {}
  386|     verdicts: dict[str, str] = {}
  387|     for node in graph.get("nodes") or []:
  388|         if node.get("type") == "config_key" and node.get("id"):
  389|             verdicts[node["id"][len("cfg:"):]] = str(node.get("verdict") or "UNKNOWN")
  390|     by_file: dict[str, set[str]] = {}
  391|     for edge in graph.get("edges") or []:
  392|         src, dst = str(edge.get("from", "")), str(edge.get("to", ""))
  393|         if not src.startswith("cfg:") or not dst.startswith("file:"):
  394|             continue
  395|         by_file.setdefault(dst[len("file:"):].replace("\\", "/"), set()).add(src[len("cfg:"):])
  396|     return {k: sorted(v) for k, v in by_file.items()}, verdicts
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_objects:_read_json  src/governance/semantic_objects.py:141  `def _read_json(path: Path) -> Any:`
TRIVIAL (omitted, <= 4 lines): _script_registry_index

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


============================== PACKET B-0102 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0102 (tier B) - root governance.semantic_objects:coverage_report
- Intended behaviour (spec):
  [governance.semantic_objects] (authority: src/governance/semantic_objects.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_objects — the GENERATED Object layer of the Semantic OS.
  - Every Python file in the repository becomes one Object record. **Nothing here is hand-authored.** Purpose, dependencies, consumers, config keys, tests, ownership, and entry points are all computed by joining artifacts that already exist, and every emitted field carries an explicit evidence class so a reader can tell a proven edge from a name-match.
  - PROVEN derived from the artifact that owns the fact (AST, an exact-path registry join) HEURISTIC a curated classification, or a name-based match that could be wrong TEXT_REFERENCE a textual hit — evidence that a string appears, nothing more
  - The universe is **disk enumeration**, never an artifact's row count. Artifacts are *enrichments*. This matters: the encyclopedia's 813 rows are stale against 844 code files on disk, and ``module_attribution`` covers 463 of 472 ``src/`` modules. Taking any of them as the denominator would silently under-report. ``coverage_report()`` publishes each gap instead of hiding it.
  - Import edges come from a fresh ``ast`` walk (``ast_import_census``), NOT from ``graph.dot``. ``graph.dot`` is ``src/``-scoped AND independently stale (measured 2026-08-08: 347 nodes vs 472 files), so it is kept only as a corroborating cross-check in ``graph_dot_agreement``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): coverage_report
- Called from: scripts.governance.coverage_dashboard:compute_dashboard, scripts.governance.seed_semantic_os:main

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_objects:coverage_report  (src/governance/semantic_objects.py:657-713)
  657| def coverage_report(objects: list[dict]) -> dict:
  658|     """Publish every denominator gap rather than adopting an artifact's stale row count."""
  659|     total = len(objects)
  660|     by_kind: dict[str, int] = {}
  661|     for obj in objects:
  662|         by_kind[obj["kind"]] = by_kind.get(obj["kind"], 0) + 1
  663| 
  664|     missing_enc = sorted(o["path"] for o in objects if "encyclopedia" not in o["present_in"])
  665|     src_objects = [o for o in objects if o["kind"] == "module"]
  666|     missing_attr = sorted(
  667|         o["path"] for o in src_objects if "module_attribution" not in o["present_in"]
  668|     )
  669|     unattributed = sum(1 for o in src_objects if (o.get("owner_surface") or "UNATTRIBUTED") == "UNATTRIBUTED")
  670|     stale_graph = sorted(o["path"] for o in objects if o["graph_dot_agreement"] == "ABSENT_STALE_GRAPH")
  671| 
  672|     return {
  673|         "total_objects": total,
  674|         "by_kind": dict(sorted(by_kind.items())),
  675|         "encyclopedia": {
  676|             "covered": total - len(missing_enc),
  677|             "missing_count": len(missing_enc),
  678|             "missing_sample": missing_enc[:10],
  679|             "note": "encyclopedia_rows.jsonl is a stale enrichment, never the denominator",
  680|         },
  681|         "module_attribution": {
  682|             "src_modules": len(src_objects),
  683|             "missing_count": len(missing_attr),
  684|             "missing_sample": missing_attr[:10],
  685|             "unattributed_owner_surface": unattributed,
  686|             "note": (
  687|                 "owner_surface is UNATTRIBUTED across the whole attribution registry today; "
  688|                 "the answerable ownership question is owner_boundary"
  689|             ),
  690|         },
  691|         "graph_dot": {
  692|             "absent_count": len(stale_graph),
  693|             "absent_sample": stale_graph[:10],
  694|             "note": "graph.dot is src/-scoped and stale; import edges come from ast_import_census",
  695|         },
  696|         "boundary_claimed": sum(1 for o in objects if o.get("owner_boundary")),
  697|         "parse_errors": sorted(o["path"] for o in objects if o.get("parse_error")),
  698|         "identity": {
  699|             "curated": sum(1 for o in objects if o.get("identity_provenance") == "CURATED"),
  700|             "tier1": sum(1 for o in objects if o.get("identity_tier") == 1),
  701|             "tier2": sum(1 for o in objects if o.get("identity_tier") == 2),
  702|             "derived": sum(1 for o in objects if o.get("identity_provenance") == "DERIVED"),
  703|             "misleading": sum(1 for o in objects if o.get("filename_semantic_status") == "MISLEADING"),
  704|             "compatibility": sum(1 for o in objects if o.get("filename_semantic_status") == "COMPATIBILITY"),
  705|             "historical": sum(1 for o in objects if o.get("filename_semantic_status") == "HISTORICAL"),
  706|             "split": sum(1 for o in objects if o.get("filename_semantic_status") == "SPLIT"),
  707|             "unknown": sum(1 for o in objects if o.get("filename_semantic_status") == "UNKNOWN"),
  708|             "note": (
  709|                 "Tier 3 identities are path-derived with filename_semantic_status UNKNOWN — a "
  710|                 "slug, not a reviewed claim. See docs/governance/SEMANTIC_FILE_IDENTITY_REPORT.md"
  711|             ),
  712|         },
  713|     }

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


============================== PACKET B-0103 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0103 (tier B) - root governance.semantic_os:hypothesis_ids
- Intended behaviour (spec):
  [governance.semantic_os] (authority: src/governance/semantic_os.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SemanticOSRegistry — the hand-authored semantic layer (Concepts / Boundaries / Journeys).
  - The Semantic OS answers the questions code cannot: *why does this exist*, *what invariant must never break*, *why this design*, *why was the alternative rejected*, *which finding justifies it*. Everything code CAN answer — imports, consumers, package, ownership, size, tests, reachability — is GENERATED by ``src/governance/semantic_objects.py`` and is a **schema violation** if hand-written here (see ``_FORBIDDEN_HAND_FIELDS`` + ``validate_no_derived_in_source``).
  - Five hand-authored record kinds, one generated:
  - ============ ============== ============================================================== Kind Id Role ============ ============== ============================================================== Concept ``CN-`` Stable meaning. REFERENCES miar / closure / ontology / book / findings by validated foreign key; owns none of them. Boundary ``BD-`` An architectural seam, **not a file list**. Owner + member GLOBS + consumers + the invariant it protects. Survives churn. Journey ``JN-`` An ordered semantic path across concepts. Machine twin of ``docs/architecture/signal-flow.md``. Contract ``CT-`` First
  - Authority (CLAUDE.md §6.5): every record pins ``authority = "advisory"``. Concept ownership and boundary membership grant *navigability*, never *production authority* — only demonstrated G001 improvement does. ``validate_record`` rejects ``"production"`` outright.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): hypothesis_ids -> framework_ids [i] -> SemanticOSRegistry.__init__ [i] -> SemanticOSRegistry.load [i] -> SemanticOSRegistry.records [i] -> SemanticOSRegistry.get [i] -> SemanticOSRegistry.filter [i] -> SemanticOSRegistry.boundary_for_object [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_os:SemanticOSRegistry.__init__  (src/governance/semantic_os.py:505-518)
  505|     def __init__(
  506|         self,
  507|         concepts: list[dict],
  508|         boundaries: list[dict],
  509|         journeys: list[dict],
  510|         contracts: list[dict] | None = None,
  511|         file_identities: list[dict] | None = None,
  512|     ) -> None:
  513|         self.concepts = {r["id"]: r for r in concepts if r.get("id")}
  514|         self.boundaries = {r["id"]: r for r in boundaries if r.get("id")}
  515|         self.journeys = {r["id"]: r for r in journeys if r.get("id")}
  516|         self.contracts = {r["id"]: r for r in (contracts or []) if r.get("id")}
  517|         self.file_identities = {r["id"]: r for r in (file_identities or []) if r.get("id")}
  518|         self._root = _ROOT

### governance.semantic_os:SemanticOSRegistry.load  (src/governance/semantic_os.py:523-542)
  523|     def load(cls, directory: "Path | str | None" = None) -> "SemanticOSRegistry":
  524|         import yaml
  525| 
  526|         base = Path(directory) if directory else _SEMANTIC_DIR
  527| 
  528|         def _load(name: str, key: str) -> list[dict]:
  529|             path = base / name
  530|             if not path.exists():
  531|                 return []
  532|             data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
  533|             records = data.get(key) or []
  534|             return [r for r in records if isinstance(r, dict)]
  535| 
  536|         return cls(
  537|             _load("concepts.yaml", "concepts"),
  538|             _load("boundaries.yaml", "boundaries"),
  539|             _load("journeys.yaml", "journeys"),
  540|             _load("contracts.yaml", "contracts"),
  541|             _load("file_identities.yaml", "file_identities"),
  542|         )

### governance.semantic_os:SemanticOSRegistry.records  (src/governance/semantic_os.py:545-552)
  545|     def records(self) -> list[dict]:
  546|         return (
  547|             sorted(self.concepts.values(), key=lambda r: r["id"])
  548|             + sorted(self.boundaries.values(), key=lambda r: r["id"])
  549|             + sorted(self.journeys.values(), key=lambda r: r["id"])
  550|             + sorted(self.contracts.values(), key=lambda r: r["id"])
  551|             + sorted(self.file_identities.values(), key=lambda r: r["id"])
  552|         )

### governance.semantic_os:SemanticOSRegistry.filter  (src/governance/semantic_os.py:571-590)
  571|     def filter(
  572|         self,
  573|         kind: Optional[str] = None,
  574|         miar_stage: Optional[str] = None,
  575|         closure_surface_id: Optional[str] = None,
  576|         status: Optional[str] = None,
  577|         tag: Optional[str] = None,
  578|     ) -> list[dict]:
  579|         out = self.records
  580|         if kind is not None:
  581|             out = [r for r in out if r.get("kind") == kind]
  582|         if miar_stage is not None:
  583|             out = [r for r in out if r.get("miar_stage") == miar_stage]
  584|         if closure_surface_id is not None:
  585|             out = [r for r in out if r.get("closure_surface_id") == closure_surface_id]
  586|         if status is not None:
  587|             out = [r for r in out if r.get("status") == status]
  588|         if tag is not None:
  589|             out = [r for r in out if tag in (r.get("semantic_tags") or [])]
  590|         return sorted(out, key=lambda r: r.get("id", ""))

### governance.semantic_os:SemanticOSRegistry.boundary_for_object  (src/governance/semantic_os.py:601-610)
  601|     def boundary_for_object(self, rel_path: str) -> Optional[str]:
  602|         """Which boundary claims this file (single-ownership is enforced by validator 7)."""
  603|         rel_path = rel_path.replace("\\", "/")
  604|         for bid, boundary in sorted(self.boundaries.items()):
  605|             members = resolve_members(
  606|                 boundary.get("members") or [], boundary.get("members_exclude") or [], self._root
  607|             )
  608|             if rel_path in members:
  609|                 return bid
  610|         return None
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_os:foreign_id_namespace  src/governance/semantic_os.py:369  `def foreign_id_namespace() -> dict[str, set[str]]:`  - Every id owned by another registry — CN/BD/JN must be disjoint from all of these.
- governance.semantic_os:resolve_members  src/governance/semantic_os.py:465  `def resolve_members(`  - Resolve member globs/paths to sorted repo-relative POSIX paths (deterministic).
TRIVIAL (omitted, <= 4 lines): hypothesis_ids, framework_ids, SemanticOSRegistry.get

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_load, cls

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


============================== PACKET B-0104 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0104 (tier B) - root governance.semantic_os:SemanticOSRegistry.summary
- Intended behaviour (spec):
  [governance.semantic_os] (authority: src/governance/semantic_os.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SemanticOSRegistry — the hand-authored semantic layer (Concepts / Boundaries / Journeys).
  - The Semantic OS answers the questions code cannot: *why does this exist*, *what invariant must never break*, *why this design*, *why was the alternative rejected*, *which finding justifies it*. Everything code CAN answer — imports, consumers, package, ownership, size, tests, reachability — is GENERATED by ``src/governance/semantic_objects.py`` and is a **schema violation** if hand-written here (see ``_FORBIDDEN_HAND_FIELDS`` + ``validate_no_derived_in_source``).
  - Five hand-authored record kinds, one generated:
  - ============ ============== ============================================================== Kind Id Role ============ ============== ============================================================== Concept ``CN-`` Stable meaning. REFERENCES miar / closure / ontology / book / findings by validated foreign key; owns none of them. Boundary ``BD-`` An architectural seam, **not a file list**. Owner + member GLOBS + consumers + the invariant it protects. Survives churn. Journey ``JN-`` An ordered semantic path across concepts. Machine twin of ``docs/architecture/signal-flow.md``. Contract ``CT-`` First
  - Authority (CLAUDE.md §6.5): every record pins ``authority = "advisory"``. Concept ownership and boundary membership grant *navigability*, never *production authority* — only demonstrated G001 improvement does. ``validate_record`` rejects ``"production"`` outright.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticOSRegistry.summary -> SemanticOSRegistry.steps -> SemanticOSRegistry.validate_identity_paths [i] -> SemanticOSRegistry.validate_identity_canonicality [i] -> SemanticOSRegistry.validate_identity_spine_coverage [i] -> _validate_file_identity [i] -> _resolve_repo_path
- Called from: governance.semantic_objects:build_objects, governance.semantic_os:SemanticOSRegistry.validate_all, governance.semantic_os:SemanticOSRegistry.validate_evidence, governance.semantic_os:SemanticOSRegistry.validate_fk_resolution, governance.semantic_os:SemanticOSRegistry.validate_journey_step_fks

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_os:SemanticOSRegistry.summary  (src/governance/semantic_os.py:612-641)
  612|     def summary(self) -> dict:
  613|         claimed: set[str] = set()
  614|         for boundary in self.boundaries.values():
  615|             claimed |= set(
  616|                 resolve_members(
  617|                     boundary.get("members") or [],
  618|                     boundary.get("members_exclude") or [],
  619|                     self._root,
  620|                 )
  621|             )
  622|         tier1_paths = {
  623|             str(r.get("physical_path") or "").replace("\\", "/")
  624|             for r in self.file_identities.values() if r.get("tier") == 1
  625|         }
  626|         return {
  627|             "concepts": len(self.concepts),
  628|             "boundaries": len(self.boundaries),
  629|             "journeys": len(self.journeys),
  630|             "contracts": len(self.contracts),
  631|             "journey_steps": len(self.steps()),
  632|             "claimed_objects": len(claimed),
  633|             "spine_files": len(SPINE_FILES),
  634|             "spine_claimed": sum(1 for f in SPINE_FILES if f in claimed),
  635|             "file_identities": len(self.file_identities),
  636|             "file_identities_tier1": sum(1 for r in self.file_identities.values() if r.get("tier") == 1),
  637|             "file_identities_tier2": sum(1 for r in self.file_identities.values() if r.get("tier") == 2),
  638|             "spine_identified": sum(1 for f in SPINE_FILES if f in tier1_paths),
  639|             "authority": AUTHORITY,
  640|             "schema_version": SCHEMA_VERSION,
  641|         }

### governance.semantic_os:SemanticOSRegistry.steps  (src/governance/semantic_os.py:592-599)
  592|     def steps(self) -> list[tuple[dict, dict]]:
  593|         """Flat ``(journey, step)`` pairs across every journey."""
  594|         out: list[tuple[dict, dict]] = []
  595|         for journey in sorted(self.journeys.values(), key=lambda r: r["id"]):
  596|             for step in journey.get("steps") or []:
  597|                 if isinstance(step, dict):
  598|                     out.append((journey, step))
  599|         return out

### governance.semantic_os:SemanticOSRegistry.validate_identity_paths  (src/governance/semantic_os.py:1229-1252)
 1229|     def validate_identity_paths(self) -> list[ValidationError]:
 1230|         """(15) Every file_identity.physical_path exists on disk, is a .py, not under tests/."""
 1231|         errors: list[ValidationError] = []
 1232|         for rid, identity in sorted(self.file_identities.items()):
 1233|             path = str(identity.get("physical_path") or "").replace("\\", "/")
 1234|             if not path:
 1235|                 continue  # missing-field already reported by validate_schema
 1236|             if not path.endswith(".py"):
 1237|                 errors.append(
 1238|                     ValidationError(rid, "identity_path", f"physical_path must end in .py: {path}")
 1239|                 )
 1240|                 continue
 1241|             if path.startswith("tests/"):
 1242|                 errors.append(
 1243|                     ValidationError(
 1244|                         rid, "identity_path",
 1245|                         f"physical_path may not be under tests/ — file identities cover code, "
 1246|                         f"not tests (decision 3): {path}",
 1247|                     )
 1248|                 )
 1249|                 continue
 1250|             if _resolve_repo_path(path) is None:
 1251|                 errors.append(ValidationError(rid, "identity_path", f"physical_path does not exist: {path}"))
 1252|         return errors

### governance.semantic_os:SemanticOSRegistry.validate_identity_canonicality  (src/governance/semantic_os.py:1254-1275)
 1254|     def validate_identity_canonicality(self) -> list[ValidationError]:
 1255|         """(16) Exactly one canonical file_identity per physical_path."""
 1256|         errors: list[ValidationError] = []
 1257|         by_path: dict[str, list[str]] = {}
 1258|         for rid, identity in sorted(self.file_identities.items()):
 1259|             path = str(identity.get("physical_path") or "").replace("\\", "/")
 1260|             if path:
 1261|                 by_path.setdefault(path, []).append(rid)
 1262|         for path, ids in sorted(by_path.items()):
 1263|             canonical_ids = [rid for rid in ids if self.file_identities[rid].get("canonical") is True]
 1264|             if len(canonical_ids) == 0:
 1265|                 errors.append(
 1266|                     ValidationError(",".join(ids), "identity_canonical", f"no canonical file_identity for {path}")
 1267|                 )
 1268|             elif len(canonical_ids) > 1:
 1269|                 errors.append(
 1270|                     ValidationError(
 1271|                         ",".join(canonical_ids), "identity_canonical",
 1272|                         f"multiple canonical file_identities compete for {path}: {canonical_ids}",
 1273|                     )
 1274|                 )
 1275|         return errors

### governance.semantic_os:SemanticOSRegistry.validate_identity_spine_coverage  (src/governance/semantic_os.py:1277-1297)
 1277|     def validate_identity_spine_coverage(self) -> list[ValidationError]:
 1278|         """(17) Every SPINE_FILES module carries a Tier-1 HIGH curated file_identity (ratchet)."""
 1279|         errors: list[ValidationError] = []
 1280|         tier1_paths = {
 1281|             str(r.get("physical_path") or "").replace("\\", "/")
 1282|             for r in self.file_identities.values() if r.get("tier") == 1
 1283|         }
 1284|         covered = [f for f in SPINE_FILES if f in tier1_paths]
 1285|         for path in SPINE_FILES:
 1286|             if path not in tier1_paths:
 1287|                 errors.append(
 1288|                     ValidationError("SPINE", "identity_coverage", f"spine module has no Tier-1 file_identity: {path}")
 1289|                 )
 1290|         if len(covered) < _IDENTITY_TIER1_FLOOR and not errors:
 1291|             errors.append(
 1292|                 ValidationError(
 1293|                     "SPINE", "identity_coverage",
 1294|                     f"Tier-1 identity spine coverage regressed: {len(covered)} < floor {_IDENTITY_TIER1_FLOOR}",
 1295|                 )
 1296|             )
 1297|         return errors

### governance.semantic_os:_validate_file_identity  (src/governance/semantic_os.py:1543-1636)
 1543| def _validate_file_identity(rid: str, record: dict) -> None:
 1544|     """Schema for a FileIdentity: ``semantic_id -> semantic_name -> physical_path``.
 1545| 
 1546|     Advisory-only rename-stable naming layer. See the module docstring's kind table and
 1547|     ``docs/governance/SEMANTIC_FILE_IDENTITY_REPORT.md``. Grants no rename or production
 1548|     authority — physical filenames are never touched by this layer (CLAUDE.md §6.5).
 1549|     """
 1550|     tier = record.get("tier")
 1551|     provenance = record.get("provenance")
 1552|     is_derived = provenance == "DERIVED"
 1553| 
 1554|     for field in ("semantic_name", "physical_path", "filename_status_reason", "summary_50"):
 1555|         _require_str(rid, record, field, allow_empty=is_derived)
 1556|     for field in ("aliases", "concept_ids", "evidence"):
 1557|         _require_list(rid, record, field)
 1558| 
 1559|     if tier not in IDENTITY_TIER_ENUM:
 1560|         raise ValueError(f"{rid}: tier {tier!r} not in {sorted(IDENTITY_TIER_ENUM)}")
 1561|     confidence = record.get("confidence")
 1562|     if confidence not in IDENTITY_CONFIDENCE_ENUM:
 1563|         raise ValueError(f"{rid}: confidence {confidence!r} not in {sorted(IDENTITY_CONFIDENCE_ENUM)}")
 1564|     if provenance not in IDENTITY_PROVENANCE_ENUM:
 1565|         raise ValueError(f"{rid}: provenance {provenance!r} not in {sorted(IDENTITY_PROVENANCE_ENUM)}")
 1566|     role = record.get("role")
 1567|     if role not in IDENTITY_ROLE_ENUM:
 1568|         raise ValueError(f"{rid}: role {role!r} not in {sorted(IDENTITY_ROLE_ENUM)}")
 1569|     layer = record.get("semantic_layer")
 1570|     if layer not in SEMANTIC_LAYER_ENUM:
 1571|         raise ValueError(f"{rid}: semantic_layer {layer!r} not in {sorted(SEMANTIC_LAYER_ENUM)}")
 1572|     fss = record.get("filename_semantic_status")
 1573|     if fss not in FILENAME_SEMANTIC_STATUS_ENUM:
 1574|         raise ValueError(
 1575|             f"{rid}: filename_semantic_status {fss!r} not in {sorted(FILENAME_SEMANTIC_STATUS_ENUM)}"
 1576|         )
 1577|     if not isinstance(record.get("canonical"), bool):
 1578|         raise ValueError(f"{rid}: canonical must be a bool")
 1579| 
 1580|     expect_conf, expect_prov = _IDENTITY_TIER_COHERENCE[tier]
 1581|     if confidence != expect_conf or provenance != expect_prov:
 1582|         raise ValueError(
 1583|             f"{rid}: tier {tier} requires confidence={expect_conf!r} provenance={expect_prov!r} "
 1584|             f"(got confidence={confidence!r} provenance={provenance!r})"
 1585|         )
 1586| 
 1587|     derivation = record.get("derivation")
 1588|     if provenance == "CURATED" and derivation is not None:
 1589|         raise ValueError(f"{rid}: derivation must be null for CURATED provenance (got {derivation!r})")
 1590|     if is_derived:
 1591|         if not (isinstance(derivation, str) and derivation.startswith("path_slug/")):
 1592|             raise ValueError(
 1593|                 f"{rid}: derivation must start with 'path_slug/' for DERIVED provenance (got {derivation!r})"
 1594|             )
 1595|         if record.get("why_this_identity"):
 1596|             raise ValueError(f"{rid}: DERIVED rows must carry an empty why_this_identity (unreviewed)")
 1597|         if record.get("aliases"):
 1598|             raise ValueError(f"{rid}: DERIVED rows must carry empty aliases (no reviewed alias claim)")
 1599| 
 1600|     if tier == 1 and fss == "UNKNOWN":
 1601|         raise ValueError(f"{rid}: Tier-1 identity may not carry filename_semantic_status UNKNOWN — it must be reviewed")
 1602|     if fss not in ("ALIGNED", "UNKNOWN") and not (record.get("filename_status_reason") or "").strip():
 1603|         raise ValueError(f"{rid}: filename_semantic_status {fss!r} requires a non-empty filename_status_reason")
 1604| 
 1605|     path = record.get("physical_path") or ""
 1606|     posix = str(path).replace("\\", "/")
 1607|     if not posix.endswith(".py"):
 1608|         raise ValueError(f"{rid}: physical_path must end in .py: {path!r}")
 1609|     if posix.startswith("tests/"):
 1610|         raise ValueError(
 1611|             f"{rid}: physical_path may not be under tests/ — file identities cover code, not tests: {path!r}"
 1612|         )
 1613|     if _resolve_repo_path(posix) is None:
 1614|         raise ValueError(f"{rid}: physical_path does not exist on disk: {path!r}")
 1615| 
 1616|     if len(record["summary_50"]) > SUMMARY_50_MAX:
 1617|         raise ValueError(f"{rid}: summary_50 is {len(record['summary_50'])} chars > {SUMMARY_50_MAX}")
 1618| 
 1619|     for cid in record["concept_ids"]:
 1620|         if not isinstance(cid, str) or not _ID_RE["concept"].match(cid):
 1621|             raise ValueError(f"{rid}: concept_ids entry {cid!r} must match CN-NNN")
 1622| 
 1623|     for ev in record["evidence"]:
 1624|         if not isinstance(ev, dict) or "path" not in ev:
 1625|             raise ValueError(f"{rid}: evidence entry missing 'path': {ev!r}")
 1626|         if ev.get("type") not in EVIDENCE_TYPE_ENUM:
 1627|             raise ValueError(f"{rid}: evidence type {ev.get('type')!r} not in {sorted(EVIDENCE_TYPE_ENUM)}")
 1628| 
 1629|     # C6 — owner_boundary/encyclopedia_id/script_registry_id/imports are DERIVED exact-path
 1630|     # joins computed in semantic_objects.py; hand-authoring them here would duplicate (and could
 1631|     # silently contradict) that join. owner_boundary is deliberately NOT in the global
 1632|     # _FORBIDDEN_HAND_FIELDS (concepts legitimately carry it), so this identity-specific
 1633|     # rejection is the only thing that catches the mistake on this kind.
 1634|     present = sorted(set(record) & _IDENTITY_ONLY_FORBIDDEN_FIELDS)
 1635|     if present:
 1636|         raise ValueError(f"{rid}: derived field(s) may not be hand-authored on a file_identity: {present}")
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_os:resolve_members  src/governance/semantic_os.py:465  `def resolve_members(`  - Resolve member globs/paths to sorted repo-relative POSIX paths (deterministic).
- governance.semantic_os:_require_str  src/governance/semantic_os.py:1347  `def _require_str(rid: str, record: dict, field: str, *, allow_empty: bool = False) -> None:`
- governance.semantic_os:_require_list  src/governance/semantic_os.py:1342  `def _require_list(rid: str, record: dict, field: str) -> None:`
TRIVIAL (omitted, <= 4 lines): _resolve_repo_path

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


============================== PACKET B-0105 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0105 (tier B) - root governance.semantic_os:SemanticOSRegistry.validate_all
- Intended behaviour (spec):
  [governance.semantic_os] (authority: src/governance/semantic_os.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SemanticOSRegistry — the hand-authored semantic layer (Concepts / Boundaries / Journeys).
  - The Semantic OS answers the questions code cannot: *why does this exist*, *what invariant must never break*, *why this design*, *why was the alternative rejected*, *which finding justifies it*. Everything code CAN answer — imports, consumers, package, ownership, size, tests, reachability — is GENERATED by ``src/governance/semantic_objects.py`` and is a **schema violation** if hand-written here (see ``_FORBIDDEN_HAND_FIELDS`` + ``validate_no_derived_in_source``).
  - Five hand-authored record kinds, one generated:
  - ============ ============== ============================================================== Kind Id Role ============ ============== ============================================================== Concept ``CN-`` Stable meaning. REFERENCES miar / closure / ontology / book / findings by validated foreign key; owns none of them. Boundary ``BD-`` An architectural seam, **not a file list**. Owner + member GLOBS + consumers + the invariant it protects. Survives churn. Journey ``JN-`` An ordered semantic path across concepts. Machine twin of ``docs/architecture/signal-flow.md``. Contract ``CT-`` First
  - Authority (CLAUDE.md §6.5): every record pins ``authority = "advisory"``. Concept ownership and boundary membership grant *navigability*, never *production authority* — only demonstrated G001 improvement does. ``validate_record`` rejects ``"production"`` outright.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticOSRegistry.validate_no_cyclic_ownership -> SemanticOSRegistry.validate_bidirectional_consistency [i] -> SemanticOSRegistry.validate_fk_resolution [i] -> miar_stages -> book_toc_chapters -> SemanticOSRegistry.validate_boundary_members [i] -> SemanticOSRegistry.validate_spine_coverage [i] -> SemanticOSRegistry.validate_journey_dag [i]
- Called from: governance.semantic_os:SemanticOSRegistry.validate_all

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_os:SemanticOSRegistry.validate_no_cyclic_ownership  (src/governance/semantic_os.py:730-778)
  730|     def validate_no_cyclic_ownership(self) -> list[ValidationError]:
  731|         """(4) The boundary CONSUMER graph (BD -> consumers -> BD) must be acyclic.
  732| 
  733|         Deliberately NOT over the CN<->BD membership relation: ``validate_bidirectional_consistency``
  734|         (validator 5) *requires* ``CN.owner_boundary == BD`` and ``CN in BD.concepts``, so that pair
  735|         is a 2-cycle by construction on every correctly-authored concept. Membership is a symmetric
  736|         declaration, not a dependency.
  737| 
  738|         Consumer cycles are the real defect: if A consumes B consumes A, "what breaks if I change
  739|         A" has no well-defined answer and L6's blast radius would not terminate.
  740|         """
  741|         errors: list[ValidationError] = []
  742|         graph: dict[str, list[str]] = {}
  743|         for bid, boundary in self.boundaries.items():
  744|             edges: list[str] = []
  745|             for consumer in boundary.get("consumers") or []:
  746|                 if not isinstance(consumer, str) or not consumer.startswith("BD-"):
  747|                     continue  # explicit paths are not boundary edges
  748|                 if consumer == bid:
  749|                     errors.append(
  750|                         ValidationError(bid, "cycle", "boundary lists itself as a consumer")
  751|                     )
  752|                     continue
  753|                 edges.append(consumer)
  754|             graph[bid] = edges
  755| 
  756|         WHITE, GREY, BLACK = 0, 1, 2
  757|         colour: dict[str, int] = {n: WHITE for n in graph}
  758| 
  759|         def _visit(node: str, trail: list[str]) -> None:
  760|             colour[node] = GREY
  761|             for nxt in graph.get(node, []):
  762|                 if nxt not in colour:
  763|                     continue  # dangling FK — reported by validator 6, not here
  764|                 if colour[nxt] == GREY:
  765|                     cycle = trail[trail.index(nxt):] if nxt in trail else [nxt]
  766|                     errors.append(
  767|                         ValidationError(
  768|                             node, "cycle", f"consumer cycle: {' -> '.join(cycle + [nxt])}"
  769|                         )
  770|                     )
  771|                 elif colour[nxt] == WHITE:
  772|                     _visit(nxt, trail + [nxt])
  773|             colour[node] = BLACK
  774| 
  775|         for node in sorted(graph):
  776|             if colour[node] == WHITE:
  777|                 _visit(node, [node])
  778|         return errors

### governance.semantic_os:SemanticOSRegistry.validate_bidirectional_consistency  (src/governance/semantic_os.py:780-811)
  780|     def validate_bidirectional_consistency(self) -> list[ValidationError]:
  781|         """(5) ``CN.owner_boundary == BD`` iff ``CN in BD.concepts``."""
  782|         errors: list[ValidationError] = []
  783|         for cid, concept in sorted(self.concepts.items()):
  784|             owner = concept.get("owner_boundary")
  785|             if not owner:
  786|                 continue
  787|             boundary = self.boundaries.get(owner)
  788|             if boundary is None:
  789|                 continue  # dangling FK — validator 6
  790|             if cid not in (boundary.get("concepts") or []):
  791|                 errors.append(
  792|                     ValidationError(
  793|                         cid, "bidirectional",
  794|                         f"owner_boundary {owner} does not list {cid} in its concepts",
  795|                     )
  796|                 )
  797|         for bid, boundary in sorted(self.boundaries.items()):
  798|             for cid in boundary.get("concepts") or []:
  799|                 concept = self.concepts.get(cid)
  800|                 if concept is None:
  801|                     continue
  802|                 owner = concept.get("owner_boundary")
  803|                 related = concept.get("related_boundaries") or []
  804|                 if owner != bid and bid not in related:
  805|                     errors.append(
  806|                         ValidationError(
  807|                             bid, "bidirectional",
  808|                             f"lists concept {cid}, but {cid} names neither it as owner_boundary nor in related_boundaries",
  809|                         )
  810|                     )
  811|         return errors

### governance.semantic_os:SemanticOSRegistry.validate_fk_resolution  (src/governance/semantic_os.py:813-940)
  813|     def validate_fk_resolution(self) -> list[ValidationError]:
  814|         """(6) Every foreign key resolves against its owning authority."""
  815|         errors: list[ValidationError] = []
  816|         stages = miar_stages()
  817|         entries = miar_entry_ids()
  818|         surfaces = closure_surface_ids()
  819|         onto = ontology_ids()
  820|         findings = valid_finding_ids(_FINDINGS_DOC)
  821|         classes = change_class_names()
  822|         foreign = foreign_id_namespace()
  823|         hyps = foreign["hypotheses"]
  824|         fws = foreign["framework"]
  825|         toc = book_toc_chapters()
  826| 
  827|         def _check_set(rid: str, values: Iterable[str], known: set[str], label: str) -> None:
  828|             if not known:
  829|                 return  # authority unavailable — validator 13 reports missing artifacts
  830|             for value in values or []:
  831|                 if value not in known:
  832|                     errors.append(ValidationError(rid, "fk", f"unknown {label}: {value}"))
  833| 
  834|         def _check_path(rid: str, value: Optional[str], label: str) -> None:
  835|             if not value:
  836|                 return
  837|             if _resolve_repo_path(value) is None:
  838|                 errors.append(ValidationError(rid, "fk", f"{label} path does not exist: {value}"))
  839| 
  840|         for rid, concept in sorted(self.concepts.items()):
  841|             if concept.get("miar_stage") and stages and concept["miar_stage"] not in stages:
  842|                 errors.append(
  843|                     ValidationError(rid, "fk", f"unknown miar_stage: {concept['miar_stage']}")
  844|                 )
  845|             if concept.get("miar_entry") and entries and concept["miar_entry"] not in entries:
  846|                 errors.append(
  847|                     ValidationError(rid, "fk", f"unknown miar_entry: {concept['miar_entry']}")
  848|                 )
  849|             if concept.get("closure_surface_id") and surfaces and concept["closure_surface_id"] not in surfaces:
  850|                 errors.append(
  851|                     ValidationError(rid, "fk", f"unknown closure_surface_id: {concept['closure_surface_id']}")
  852|                 )
  853|             _check_set(rid, concept.get("ontology_ids"), onto, "ontology id")
  854|             _check_set(rid, concept.get("research_findings"), findings, "finding")
  855|             _check_set(rid, concept.get("hypotheses"), hyps, "hypothesis")
  856|             _check_set(rid, concept.get("framework_ids"), fws, "framework id")
  857|             for bid in [concept.get("owner_boundary")] + list(concept.get("related_boundaries") or []):
  858|                 if bid and bid not in self.boundaries:
  859|                     errors.append(ValidationError(rid, "fk", f"unknown boundary: {bid}"))
  860|             for other in concept.get("related_concepts") or []:
  861|                 if other not in self.concepts:
  862|                     errors.append(ValidationError(rid, "fk", f"unknown related concept: {other}"))
  863|             for assumption in concept.get("assumptions") or []:
  864|                 fid = (assumption or {}).get("falsified_by")
  865|                 if fid and findings and fid not in findings:
  866|                     errors.append(ValidationError(rid, "fk", f"unknown finding in assumption: {fid}"))
  867|             for mode in concept.get("failure_modes") or []:
  868|                 fid = (mode or {}).get("finding")
  869|                 if fid and findings and fid not in findings:
  870|                     errors.append(ValidationError(rid, "fk", f"unknown finding in failure_mode: {fid}"))
  871|             _check_path(rid, concept.get("canonical_source"), "canonical_source")
  872|             _check_path(rid, concept.get("topic_doc"), "topic_doc")
  873|             _check_path(rid, concept.get("intent_domain_doc"), "intent_domain_doc")
  874|             chapter = concept.get("book_chapter")
  875|             if chapter:
  876|                 if _resolve_repo_path(chapter) is None:
  877|                     errors.append(ValidationError(rid, "fk", f"book_chapter does not exist: {chapter}"))
  878|                 elif toc and chapter.replace("\\", "/") not in toc:
  879|                     errors.append(
  880|                         ValidationError(rid, "fk", f"book_chapter not linked from docs/book/README.md TOC: {chapter}")
  881|                     )
  882| 
  883|         for rid, boundary in sorted(self.boundaries.items()):
  884|             if boundary.get("miar_stage") and stages and boundary["miar_stage"] not in stages:
  885|                 errors.append(
  886|                     ValidationError(rid, "fk", f"unknown miar_stage: {boundary['miar_stage']}")
  887|                 )
  888|             if boundary.get("closure_surface_id") and surfaces and boundary["closure_surface_id"] not in surfaces:
  889|                 errors.append(
  890|                     ValidationError(rid, "fk", f"unknown closure_surface_id: {boundary['closure_surface_id']}")
  891|                 )
  892|             _check_set(rid, boundary.get("change_classes"), classes, "change class")
  893|             _check_set(rid, boundary.get("findings"), findings, "finding")
  894|             for cid in boundary.get("concepts") or []:
  895|                 if cid not in self.concepts:
  896|                     errors.append(ValidationError(rid, "fk", f"unknown concept: {cid}"))
  897|             for consumer in boundary.get("consumers") or []:
  898|                 if isinstance(consumer, str) and consumer.startswith("BD-") and consumer not in self.boundaries:
  899|                     errors.append(ValidationError(rid, "fk", f"unknown consumer boundary: {consumer}"))
  900|             for ctid in boundary.get("contract_ids") or []:
  901|                 if ctid not in self.contracts:
  902|                     errors.append(ValidationError(rid, "fk", f"unknown contract_ids entry: {ctid}"))
  903|             _check_path(rid, boundary.get("owner"), "owner")
  904|             for test_path in (boundary.get("contract") or {}).get("enforced_by_tests") or []:
  905|                 _check_path(rid, test_path, "enforced_by_tests")
  906| 
  907|         for rid, journey in sorted(self.journeys.items()):
  908|             _check_path(rid, journey.get("source_doc"), "source_doc")
  909| 
  910|         for rid, contract in sorted(self.contracts.items()):
  911|             if contract.get("status") in TERMINAL_STATUS:
  912|                 continue
  913|             governed = contract.get("governs_concepts")
  914|             for cid in governed if isinstance(governed, list) else []:
  915|                 if cid not in self.concepts:
  916|                     errors.append(ValidationError(rid, "fk", f"unknown governs_concepts entry: {cid}"))
  917|             bounds = contract.get("governs_boundaries")
  918|             for bid in bounds if isinstance(bounds, list) else []:
  919|                 if bid not in self.boundaries:
  920|                     errors.append(ValidationError(rid, "fk", f"unknown governs_boundaries entry: {bid}"))
  921|             _check_set(rid, contract.get("findings"), findings, "finding")
  922|             tests = contract.get("enforced_by_tests")
  923|             for test_path in tests if isinstance(tests, list) else []:
  924|                 _check_path(rid, test_path, "enforced_by_tests")
  925|             if contract.get("closure_surface_id") and surfaces and contract["closure_surface_id"] not in surfaces:
  926|                 errors.append(
  927|                     ValidationError(rid, "fk", f"unknown closure_surface_id: {contract['closure_surface_id']}")
  928|                 )
  929| 
  930|         for rid, identity in sorted(self.file_identities.items()):
  931|             if identity.get("status") in TERMINAL_STATUS:
  932|                 continue
  933|             entry = identity.get("miar_entry")
  934|             if entry and entries and entry not in entries:
  935|                 errors.append(ValidationError(rid, "fk", f"unknown miar_entry: {entry}"))
  936|             _check_set(rid, identity.get("concept_ids"), set(self.concepts), "concept")
  937|             sup = identity.get("superseded_by")
  938|             if sup and sup not in self.file_identities:
  939|                 errors.append(ValidationError(rid, "fk", f"unknown superseded_by: {sup}"))
  940|         return errors

### governance.semantic_os:miar_stages  (src/governance/semantic_os.py:307-316)
  307| def miar_stages(path: Path = _MIAR) -> set[str]:
  308|     data = _read_json(path) or {}
  309|     stages = data.get("stages")
  310|     if isinstance(stages, dict):
  311|         return set(stages)
  312|     if isinstance(stages, list):
  313|         return {str(s) for s in stages}
  314|     if isinstance(stages, str):
  315|         return {s.strip() for s in stages.split(",") if s.strip()}
  316|     return set()

### governance.semantic_os:book_toc_chapters  (src/governance/semantic_os.py:411-427)
  411| def book_toc_chapters(path: Path = _BOOK_README) -> set[str]:
  412|     """Chapter paths linked from the book README's table of contents."""
  413|     try:
  414|         text = path.read_text(encoding="utf-8")
  415|     except Exception:  # noqa: BLE001
  416|         return set()
  417|     out: set[str] = set()
  418|     for target in re.findall(r"\]\(([^)]+\.md)\)", text):
  419|         target = target.split("#", 1)[0].strip()
  420|         if not target:
  421|             continue
  422|         rel = (path.parent / target).resolve()
  423|         try:
  424|             out.add(rel.relative_to(_ROOT).as_posix())
  425|         except ValueError:
  426|             continue
  427|     return out

### governance.semantic_os:SemanticOSRegistry.validate_boundary_members  (src/governance/semantic_os.py:942-964)
  942|     def validate_boundary_members(self) -> list[ValidationError]:
  943|         """(7) Globs resolve, explicit paths exist, and no file is claimed by two boundaries."""
  944|         errors: list[ValidationError] = []
  945|         owner_of: dict[str, str] = {}
  946|         for bid, boundary in sorted(self.boundaries.items()):
  947|             excludes = boundary.get("members_exclude") or []
  948|             for pattern in boundary.get("members") or []:
  949|                 resolved = resolve_members([pattern], excludes, self._root)
  950|                 if not resolved:
  951|                     errors.append(
  952|                         ValidationError(bid, "members", f"member pattern matches no file: {pattern}")
  953|                     )
  954|             for path in resolve_members(boundary.get("members") or [], excludes, self._root):
  955|                 if path in owner_of and owner_of[path] != bid:
  956|                     errors.append(
  957|                         ValidationError(
  958|                             bid, "members",
  959|                             f"{path} is already claimed by {owner_of[path]} — single-ownership violated",
  960|                         )
  961|                     )
  962|                 else:
  963|                     owner_of[path] = bid
  964|         return errors

### governance.semantic_os:SemanticOSRegistry.validate_spine_coverage  (src/governance/semantic_os.py:966-991)
  966|     def validate_spine_coverage(self) -> list[ValidationError]:
  967|         """(8) Every load-bearing spine module is boundary-claimed (monotonic ratchet)."""
  968|         errors: list[ValidationError] = []
  969|         claimed: set[str] = set()
  970|         for boundary in self.boundaries.values():
  971|             claimed |= set(
  972|                 resolve_members(
  973|                     boundary.get("members") or [],
  974|                     boundary.get("members_exclude") or [],
  975|                     self._root,
  976|                 )
  977|             )
  978|         covered = [f for f in SPINE_FILES if f in claimed]
  979|         for path in SPINE_FILES:
  980|             if path not in claimed:
  981|                 errors.append(
  982|                     ValidationError("SPINE", "coverage", f"spine module not claimed by any boundary: {path}")
  983|                 )
  984|         if len(covered) < _BOUNDARY_COVERAGE_FLOOR and not errors:
  985|             errors.append(
  986|                 ValidationError(
  987|                     "SPINE", "coverage",
  988|                     f"spine coverage regressed: {len(covered)} < floor {_BOUNDARY_COVERAGE_FLOOR}",
  989|                 )
  990|             )
  991|         return errors

### governance.semantic_os:SemanticOSRegistry.validate_journey_dag  (src/governance/semantic_os.py:993-1055)
  993|     def validate_journey_dag(self) -> list[ValidationError]:
  994|         """(9) Contiguous order, in-journey targets, acyclic, all reachable, forward-only, terminal."""
  995|         errors: list[ValidationError] = []
  996|         for jid, journey in sorted(self.journeys.items()):
  997|             steps = [s for s in (journey.get("steps") or []) if isinstance(s, dict)]
  998|             if not steps:
  999|                 continue
 1000|             orders = [s.get("order") for s in steps]
 1001|             if sorted(orders) != list(range(1, len(steps) + 1)):
 1002|                 errors.append(
 1003|                     ValidationError(jid, "journey", f"order must be contiguous 1..{len(steps)}, got {sorted(orders)}")
 1004|                 )
 1005|             ids = [s.get("step_id") for s in steps]
 1006|             if len(set(ids)) != len(ids):
 1007|                 errors.append(ValidationError(jid, "journey", "duplicate step_id within journey"))
 1008|             by_id = {s.get("step_id"): s for s in steps}
 1009|             order_of = {s.get("step_id"): s.get("order") for s in steps}
 1010| 
 1011|             for step in steps:
 1012|                 sid = step.get("step_id")
 1013|                 for nxt in step.get("next") or []:
 1014|                     if nxt not in by_id:
 1015|                         errors.append(
 1016|                             ValidationError(jid, "journey", f"{sid} -> unknown step {nxt}")
 1017|                         )
 1018|                         continue
 1019|                     a, b = order_of.get(sid), order_of.get(nxt)
 1020|                     if isinstance(a, int) and isinstance(b, int) and b <= a:
 1021|                         errors.append(
 1022|                             ValidationError(
 1023|                                 jid, "journey",
 1024|                                 f"{sid} (order {a}) -> {nxt} (order {b}) is not strictly forward",
 1025|                             )
 1026|                         )
 1027|             # reachability from order 1
 1028|             start = next((s.get("step_id") for s in steps if s.get("order") == 1), None)
 1029|             if start is None:
 1030|                 errors.append(ValidationError(jid, "journey", "no step with order 1"))
 1031|             else:
 1032|                 reached = {start}
 1033|                 frontier = [start]
 1034|                 while frontier:
 1035|                     cur = frontier.pop()
 1036|                     for nxt in (by_id.get(cur) or {}).get("next") or []:
 1037|                         if nxt in by_id and nxt not in reached:
 1038|                             reached.add(nxt)
 1039|                             frontier.append(nxt)
 1040|                 for sid in ids:
 1041|                     if sid not in reached:
 1042|                         errors.append(
 1043|                             ValidationError(jid, "journey", f"step {sid} is unreachable from order 1")
 1044|                         )
 1045|             if not any(not (s.get("next") or []) for s in steps):
 1046|                 errors.append(ValidationError(jid, "journey", "no terminal step (every step has a successor)"))
 1047|             if not (journey.get("terminal_outcomes") or []):
 1048|                 errors.append(ValidationError(jid, "journey", "terminal_outcomes is empty"))
 1049|             for feeder in journey.get("async_feeders") or []:
 1050|                 joins = (feeder or {}).get("joins_at_step")
 1051|                 if joins and joins not in by_id:
 1052|                     errors.append(
 1053|                         ValidationError(jid, "journey", f"async feeder joins unknown step {joins}")
 1054|                     )
 1055|         return errors
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_os:miar_entry_ids  src/governance/semantic_os.py:319  `def miar_entry_ids(path: Path = _MIAR) -> set[str]:`
- governance.semantic_os:closure_surface_ids  src/governance/semantic_os.py:331  `def closure_surface_ids(path: Path = _CLOSURE) -> set[str]:`
- governance.semantic_os:ontology_ids  src/governance/semantic_os.py:302  `def ontology_ids(path: Path = _ONTOLOGY) -> set[str]:`  - Every ``id:`` declared in the ontology or any declared external section.
- governance.framework_registry:valid_finding_ids  src/governance/framework_registry.py:80  `def valid_finding_ids(findings_doc: "Path | str" = _FINDINGS_DOC) -> set[str]:`  - All F-NNN ids declared in the living findings doc (terminal included; existence only).
- governance.semantic_os:change_class_names  src/governance/semantic_os.py:341  `def change_class_names(path: Path = _CONTRACTS) -> set[str]:`
- governance.semantic_os:foreign_id_namespace  src/governance/semantic_os.py:369  `def foreign_id_namespace() -> dict[str, set[str]]:`  - Every id owned by another registry — CN/BD/JN must be disjoint from all of these.
- governance.semantic_os:_resolve_repo_path  src/governance/semantic_os.py:493  `def _resolve_repo_path(path_str: str, root: Path = _ROOT) -> Optional[Path]:`
- governance.semantic_os:_read_json  src/governance/semantic_os.py:229  `def _read_json(path: Path) -> Any:`
- governance.semantic_os:resolve_members  src/governance/semantic_os.py:465  `def resolve_members(`  - Resolve member globs/paths to sorted repo-relative POSIX paths (deterministic).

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

