
============================== PACKET B-0086 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0086 (tier B) - root governance.script_registry:ScriptRegistry.dump
- Intended behaviour (spec):
  [governance.script_registry] (authority: src/governance/script_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ScriptRegistry — inventory / debt visibility for scripts (SITS).
  - One JSONL line per script at ``data/script_registry.jsonl`` (GENERATED), seeded from hybrid PRIMARY truth: committed stubs (``docs/governance/script_registry_stubs.jsonl``) + optional Python overlays in ``scripts/governance/seed_script_registry.py``.
  - Sibling of ``governance.hypothesis_registry`` / ``governance.framework_registry``: same persistence (``utils.jsonl_writer``), same closed-schema / pinned-authority discipline.
  - Authority (CLAUDE.md §6.5): every record's ``authority`` is the pinned literal ``"inventory"``. This registry grants **no** promote / economic / production authority.
  - Schema: ``docs/reference/schemas.md §9.8``. Design: ``docs/implementation_plan/script-implementation-traceability-sits-design.md``. Enforced by ``tests/test_script_registry.py``. Query/CI: ``python scripts/governance/query_scripts.py --validate``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ScriptRegistry.dump
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.script_registry:ScriptRegistry.dump  (src/governance/script_registry.py:707-723)
  707|     def dump(path: "Path | str", records: list[dict]) -> int:
  708|         """Validate + write all records deterministically (overwrite, sorted by id)."""
  709|         import json
  710| 
  711|         seen: set[str] = set()
  712|         for rec in records:
  713|             ScriptRegistry.validate_record(rec)
  714|             if rec["id"] in seen:
  715|                 raise ValueError(f"duplicate id in seed set: {rec['id']}")
  716|             seen.add(rec["id"])
  717|         p = Path(path)
  718|         p.parent.mkdir(parents=True, exist_ok=True)
  719|         ordered = sorted(records, key=lambda r: r["id"])
  720|         with p.open("w", encoding="utf-8") as fh:
  721|             for rec in ordered:
  722|                 fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
  723|         return len(ordered)
STUBS (callees outside this flow - signature + first docstring line only)
- governance.script_registry:ScriptRegistry.validate_record  src/governance/script_registry.py:604  `def validate_record(`  - Raise ValueError on schema / enum / authority / rule violation.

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


============================== PACKET B-0087 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0087 (tier B) - root governance.script_seed:build_records
- Intended behaviour (spec):
  [governance.script_registry] (authority: src/governance/script_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - ScriptRegistry — inventory / debt visibility for scripts (SITS).
  - One JSONL line per script at ``data/script_registry.jsonl`` (GENERATED), seeded from hybrid PRIMARY truth: committed stubs (``docs/governance/script_registry_stubs.jsonl``) + optional Python overlays in ``scripts/governance/seed_script_registry.py``.
  - Sibling of ``governance.hypothesis_registry`` / ``governance.framework_registry``: same persistence (``utils.jsonl_writer``), same closed-schema / pinned-authority discipline.
  - Authority (CLAUDE.md §6.5): every record's ``authority`` is the pinned literal ``"inventory"``. This registry grants **no** promote / economic / production authority.
  - Schema: ``docs/reference/schemas.md §9.8``. Design: ``docs/implementation_plan/script-implementation-traceability-sits-design.md``. Enforced by ``tests/test_script_registry.py``. Query/CI: ``python scripts/governance/query_scripts.py --validate``.
  [governance.script_seed] (authority: src/governance/script_seed.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SITS seed pipeline core (PR-6 extract from scripts/governance/seed_script_registry.py).
  - Applies curated overlays + control-plane reverse-map. Overlay *lists* remain PRIMARY in the seed CLI (hand-maintained); this module is the pure merge engine.
  - Inventory authority only — never import from trading spine.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_records -> apply_overlays -> apply_control_plane_links -> command_specs_by_script -> _load_core_command_specs -> command_descriptions
- Called from: scripts.governance.query_scripts:main, scripts.governance.seed_script_registry:main

CODE (only these functions are under review; STUBS are context only)
### governance.script_seed:build_records  (src/governance/script_seed.py:101-118)
  101| def build_records(
  102|     stubs_path: Path,
  103|     overlays: list[dict[str, Any]],
  104|     *,
  105|     link_control_plane: bool = True,
  106| ) -> list[dict]:
  107|     """Load stubs → overlays → optional CommandSpec reverse-map."""
  108|     if not stubs_path.exists():
  109|         return []
  110|     stubs = read_jsonl(stubs_path)
  111|     records = apply_overlays(stubs, overlays)
  112|     if link_control_plane:
  113|         records = apply_control_plane_links(
  114|             records,
  115|             command_by_script=command_specs_by_script(),
  116|             descriptions=command_descriptions(),
  117|         )
  118|     return records

### governance.script_seed:apply_overlays  (src/governance/script_seed.py:22-45)
   22| def apply_overlays(stubs: list[dict], overlays: list[dict]) -> list[dict]:
   23|     """Match overlays by path or id; overlay fields win (except id)."""
   24|     by_path: dict[str, dict] = {normalize_posix(r["path"]): dict(r) for r in stubs}
   25|     by_id: dict[str, dict] = {r["id"]: by_path[normalize_posix(r["path"])] for r in stubs}
   26| 
   27|     for ov in overlays:
   28|         target: dict | None = None
   29|         if "id" in ov and ov["id"] in by_id:
   30|             target = by_id[ov["id"]]
   31|         elif "path" in ov:
   32|             p = normalize_posix(ov["path"])
   33|             target = by_path.get(p)
   34|         if target is None:
   35|             key = ov.get("id") or ov.get("path")
   36|             print(f"WARNING: overlay target not found in stubs: {key}", file=sys.stderr)
   37|             continue
   38|         for k, v in ov.items():
   39|             if k == "id":
   40|                 continue
   41|             target[k] = v
   42|         by_path[normalize_posix(target["path"])] = target
   43|         by_id[target["id"]] = target
   44| 
   45|     return list({r["id"]: r for r in by_path.values()}.values())

### governance.script_seed:apply_control_plane_links  (src/governance/script_seed.py:48-88)
   48| def apply_control_plane_links(
   49|     records: list[dict],
   50|     *,
   51|     command_by_script: Optional[dict[str, str]] = None,
   52|     descriptions: Optional[dict[str, str]] = None,
   53|     quiet: bool = False,
   54| ) -> list[dict]:
   55|     """Mark paths that already have a CommandSpec as ACTIVE CANONICAL_CLI (PR-4)."""
   56|     if command_by_script is None:
   57|         command_by_script = command_specs_by_script()
   58|     descriptions = descriptions or {}
   59| 
   60|     out: list[dict] = []
   61|     linked = 0
   62|     for rec in records:
   63|         r = dict(rec)
   64|         path = normalize_posix(r.get("path", ""))
   65|         life = r.get("lifecycle")
   66|         if life in TERMINAL_LIFECYCLES:
   67|             out.append(r)
   68|             continue
   69|         cid = command_by_script.get(path)
   70|         if not cid:
   71|             out.append(r)
   72|             continue
   73|         r["category"] = "CANONICAL_CLI"
   74|         r["control_plane_id"] = cid
   75|         if r.get("lifecycle") not in ("ACTIVE", "EPHEMERAL"):
   76|             r["lifecycle"] = "ACTIVE"
   77|         if r.get("lifecycle") == "EPHEMERAL" and not path.startswith("scripts/probes/"):
   78|             r["lifecycle"] = "ACTIVE"
   79|         if (r.get("purpose") or "").strip() in ("", "GRANDFATHER_UNCLASSIFIED"):
   80|             desc = descriptions.get(cid) or f"Control-plane operator command `{cid}`."
   81|             r["purpose"] = desc
   82|         if not r.get("notes"):
   83|             r["notes"] = f"SITS PR-4: linked from CommandSpec {cid}"
   84|         linked += 1
   85|         out.append(r)
   86|     if linked and not quiet:
   87|         print(f"Control-plane reverse-map: linked {linked} CANONICAL_CLI rows", file=sys.stderr)
   88|     return out

### governance.script_registry:command_specs_by_script  (src/governance/script_registry.py:127-151)
  127| def command_specs_by_script(
  128|     specs: "list | tuple | None" = None,
  129| ) -> dict[str, str]:
  130|     """Reverse map CommandSpec.script → command id (unique scripts only).
  131| 
  132|     Only file-like script fields (scripts/**, src/**, root *.py) are included.
  133|     Module modes (e.g. ``inout.runner``) are skipped — not SITS inventory paths.
  134|     """
  135|     if specs is None:
  136|         specs = _load_core_command_specs()()
  137|     out: dict[str, str] = {}
  138|     for spec in specs:
  139|         script = normalize_posix(spec.script)
  140|         if not script:
  141|             continue
  142|         # Skip module mode / dotted package runners without a path segment
  143|         if not (
  144|             script.startswith("scripts/")
  145|             or script.startswith("src/")
  146|             or (script.endswith(".py") and "/" not in script)
  147|         ):
  148|             continue
  149|         # Prefer first registration if duplicates ever appear
  150|         out.setdefault(script, getattr(spec, "id"))
  151|     return out

### governance.script_registry:_load_core_command_specs  (src/governance/script_registry.py:115-124)
  115| def _load_core_command_specs():
  116|     """Import core_command_specs under either PYTHONPATH=repo or PYTHONPATH=src."""
  117|     try:
  118|         from src.control_plane.registry import core_command_specs  # type: ignore
  119| 
  120|         return core_command_specs
  121|     except ImportError:
  122|         from control_plane.registry import core_command_specs  # type: ignore
  123| 
  124|         return core_command_specs

### governance.script_seed:command_descriptions  (src/governance/script_seed.py:91-98)
   91| def command_descriptions() -> dict[str, str]:
   92|     try:
   93|         from governance.script_registry import _load_core_command_specs
   94| 
   95|         core_command_specs = _load_core_command_specs()
   96|     except Exception:  # noqa: BLE001
   97|         return {}
   98|     return {s.id: (s.description or s.title or s.id) for s in core_command_specs()}
STUBS (callees outside this flow - signature + first docstring line only)
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.
- governance.script_registry:normalize_posix  src/governance/script_registry.py:89  `def normalize_posix(path: str | Path) -> str:`  - Repo-relative POSIX path (forward slashes, no leading ./).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
core_command_specs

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


============================== PACKET B-0088 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0088 (tier B) - root governance.semantic_grounding:Grounding.to_dict
- Intended behaviour (spec):
  [governance.semantic_grounding] (authority: src/governance/semantic_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_grounding — closed-world claim grounder (Semantic OS L5 companion).
  - The LLM may reason and communicate freely. It may not introduce a repository noun, relationship, implementation claim, or evidence claim that this module did not return.
  - Claim kinds, closed:
  - NOUN a name/id that must resolve to one authority record (v1 vocabulary only) RELATIONSHIP a typed join between two already-grounded endpoints IMPLEMENTATION a path (and optional symbol) that must exist on disk EVIDENCE a finding / hypothesis / test / closure surface JSONL whether a JSONL stream may close a claim (relation = CC-* id) CONCEPT a v2 concept contract (governance.concept_grounding, spec §15) REPRESENTATION a v2 representation (`producer:key`)
  - Statuses, closed: GROUNDED | UNKNOWN | AMBIGUOUS | UNANSWERABLE
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Grounding.to_dict -> SemanticGrounder.__init__ [i] -> SemanticGrounder.load [i] -> SemanticGrounder.index [i] -> SemanticGrounder.finding_ids [i] -> SemanticGrounder.findings_rows [i] -> _read_jsonl -> SemanticGrounder.hypotheses [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_grounding:Grounding.to_dict  (src/governance/semantic_grounding.py:210-225)
  210|     def to_dict(self) -> dict:
  211|         return {
  212|             "claim_kind": self.claim_kind,
  213|             "token": self.token,
  214|             "status": self.status,
  215|             "authority": self.authority,
  216|             "record_id": self.record_id,
  217|             "record_kind": self.record_kind,
  218|             "evidence_class": self.evidence_class,
  219|             "artifacts": list(self.artifacts),
  220|             "payload": self.payload,
  221|             "caveats": list(self.caveats),
  222|             "ungrounded_reason": self.ungrounded_reason,
  223|             "refusal_class": self.refusal_class,
  224|             "catalog_stream_status": self.catalog_stream_status,
  225|         }

### governance.semantic_grounding:SemanticGrounder.__init__  (src/governance/semantic_grounding.py:339-349)
  339|     def __init__(self, registry: SemanticOSRegistry, index: Optional[SemanticIndex] = None) -> None:
  340|         self.registry = registry
  341|         self._index = index
  342|         self._ontology_ids: Optional[set[str]] = None
  343|         self._ontology_id_sources: Optional[dict] = None
  344|         self._finding_ids: Optional[set[str]] = None
  345|         self._findings_rows: Optional[dict[str, dict]] = None
  346|         self._hypotheses: Optional[dict[str, dict]] = None
  347|         self._closure_ids: Optional[set[str]] = None
  348|         self._change_classes: Optional[set[str]] = None
  349|         self._meaning_plane = None

### governance.semantic_grounding:SemanticGrounder.findings_rows  (src/governance/semantic_grounding.py:384-389)
  384|     def findings_rows(self) -> dict[str, dict]:
  385|         if self._findings_rows is None:
  386|             self._findings_rows = {
  387|                 r["id"]: r for r in _read_jsonl(_FINDINGS_JSONL) if r.get("id") and r.get("kind") != "meta"
  388|             }
  389|         return self._findings_rows

### governance.semantic_grounding:_read_jsonl  (src/governance/semantic_grounding.py:138-151)
  138| def _read_jsonl(path: Path) -> list[dict]:
  139|     out: list[dict] = []
  140|     try:
  141|         for line in path.read_text(encoding="utf-8").splitlines():
  142|             line = line.strip()
  143|             if not line:
  144|                 continue
  145|             try:
  146|                 out.append(json.loads(line))
  147|             except Exception:  # noqa: BLE001
  148|                 continue
  149|     except Exception:  # noqa: BLE001
  150|         return []
  151|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- governance.framework_registry:valid_finding_ids  src/governance/framework_registry.py:80  `def valid_finding_ids(findings_doc: "Path | str" = _FINDINGS_DOC) -> set[str]:`  - All F-NNN ids declared in the living findings doc (terminal included; existence only).
TRIVIAL (omitted, <= 4 lines): SemanticGrounder.load, SemanticGrounder.index, SemanticGrounder.finding_ids, SemanticGrounder.hypotheses

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
cls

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


============================== PACKET B-0090 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0090 (tier B) - root governance.semantic_grounding:SemanticGrounder.ontology_id_sources
- Intended behaviour (spec):
  [governance.semantic_grounding] (authority: src/governance/semantic_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_grounding — closed-world claim grounder (Semantic OS L5 companion).
  - The LLM may reason and communicate freely. It may not introduce a repository noun, relationship, implementation claim, or evidence claim that this module did not return.
  - Claim kinds, closed:
  - NOUN a name/id that must resolve to one authority record (v1 vocabulary only) RELATIONSHIP a typed join between two already-grounded endpoints IMPLEMENTATION a path (and optional symbol) that must exist on disk EVIDENCE a finding / hypothesis / test / closure surface JSONL whether a JSONL stream may close a claim (relation = CC-* id) CONCEPT a v2 concept contract (governance.concept_grounding, spec §15) REPRESENTATION a v2 representation (`producer:key`)
  - Statuses, closed: GROUNDED | UNKNOWN | AMBIGUOUS | UNANSWERABLE
  [governance.semantic_os] (authority: src/governance/semantic_os.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SemanticOSRegistry — the hand-authored semantic layer (Concepts / Boundaries / Journeys).
  - The Semantic OS answers the questions code cannot: *why does this exist*, *what invariant must never break*, *why this design*, *why was the alternative rejected*, *which finding justifies it*. Everything code CAN answer — imports, consumers, package, ownership, size, tests, reachability — is GENERATED by ``src/governance/semantic_objects.py`` and is a **schema violation** if hand-written here (see ``_FORBIDDEN_HAND_FIELDS`` + ``validate_no_derived_in_source``).
  - Five hand-authored record kinds, one generated:
  - ============ ============== ============================================================== Kind Id Role ============ ============== ============================================================== Concept ``CN-`` Stable meaning. REFERENCES miar / closure / ontology / book / findings by validated foreign key; owns none of them. Boundary ``BD-`` An architectural seam, **not a file list**. Owner + member GLOBS + consumers + the invariant it protects. Survives churn. Journey ``JN-`` An ordered semantic path across concepts. Machine twin of ``docs/architecture/signal-flow.md``. Contract ``CT-`` First
  - Authority (CLAUDE.md §6.5): every record pins ``authority = "advisory"``. Concept ownership and boundary membership grant *navigability*, never *production authority* — only demonstrated G001 improvement does. ``validate_record`` rejects ``"production"`` outright.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticGrounder.ontology_id_sources -> ontology_id_sources -> load_ontology -> _walk_ids
- Called from: governance.semantic_os:ontology_ids
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_grounding:SemanticGrounder.ontology_id_sources  (src/governance/semantic_grounding.py:370-375)
  370|     def ontology_id_sources(self) -> dict[str, str]:
  371|         """id -> declaring file. RC-9: ids span the ontology + its external sections."""
  372|         if self._ontology_id_sources is None:
  373|             from governance.semantic_os import ontology_id_sources as _srcs
  374|             self._ontology_id_sources = _srcs()
  375|         return self._ontology_id_sources

### governance.semantic_os:ontology_id_sources  (src/governance/semantic_os.py:273-299)
  273| def ontology_id_sources(path: Path = _ONTOLOGY) -> dict[str, str]:
  274|     """Map every declared id -> the repo-relative path of the file that declares it.
  275| 
  276|     RC-9 (2026-08-19): ids no longer live in one file. ``spec_schema.semantic_registry.
  277|     external_sections`` points at sibling declaration files (structure_profiles.yaml holds the
  278|     SPP-* founding profiles), and a grounding hit must name the file that ACTUALLY declares the
  279|     id — reporting market_ontology.yaml for an SPP-* would be a false citation.
  280| 
  281|     Fail-closed: a pointer whose file is missing contributes nothing here (the owning validator
  282|     reports the problem); it never raises.
  283|     """
  284|     sources: dict[str, str] = {}
  285|     main = load_ontology(path)
  286|     _walk_ids(main, sources, "configs/formulas/market_ontology.yaml")
  287| 
  288|     sr = (main.get("spec_schema") or {}).get("semantic_registry") or {}
  289|     for rel in (sr.get("external_sections") or {}).values():
  290|         if not isinstance(rel, str) or not rel:
  291|             continue
  292|         sibling = (Path(path).resolve().parents[2] / rel).resolve()
  293|         if not sibling.exists():
  294|             continue
  295|         try:
  296|             _walk_ids(load_ontology(sibling), sources, rel)
  297|         except Exception:
  298|             continue
  299|     return sources

### governance.semantic_os:load_ontology  (src/governance/semantic_os.py:251-257)
  251| def load_ontology(path: Path = _ONTOLOGY) -> dict:
  252|     import yaml  # lazy: keeps the pure-validation path PyYAML-free until first use
  253| 
  254|     try:
  255|         return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
  256|     except Exception:  # noqa: BLE001
  257|         return {}

### governance.semantic_os:_walk_ids  (src/governance/semantic_os.py:260-270)
  260| def _walk_ids(node: Any, into: dict, source: str) -> None:
  261|     """Collect every ``id:`` in a loaded YAML tree, recording which file declared it."""
  262|     if isinstance(node, dict):
  263|         rid = node.get("id")
  264|         if isinstance(rid, str) and rid:
  265|             into.setdefault(rid, source)
  266|         for value in node.values():
  267|             _walk_ids(value, into, source)
  268|     elif isinstance(node, list):
  269|         for value in node:
  270|             _walk_ids(value, into, source)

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


============================== PACKET B-0091 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0091 (tier B) - root governance.semantic_grounding:SemanticGrounder.closure_ids
- Intended behaviour (spec):
  [governance.semantic_grounding] (authority: src/governance/semantic_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_grounding — closed-world claim grounder (Semantic OS L5 companion).
  - The LLM may reason and communicate freely. It may not introduce a repository noun, relationship, implementation claim, or evidence claim that this module did not return.
  - Claim kinds, closed:
  - NOUN a name/id that must resolve to one authority record (v1 vocabulary only) RELATIONSHIP a typed join between two already-grounded endpoints IMPLEMENTATION a path (and optional symbol) that must exist on disk EVIDENCE a finding / hypothesis / test / closure surface JSONL whether a JSONL stream may close a claim (relation = CC-* id) CONCEPT a v2 concept contract (governance.concept_grounding, spec §15) REPRESENTATION a v2 representation (`producer:key`)
  - Statuses, closed: GROUNDED | UNKNOWN | AMBIGUOUS | UNANSWERABLE
  [governance.semantic_os] (authority: src/governance/semantic_os.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - SemanticOSRegistry — the hand-authored semantic layer (Concepts / Boundaries / Journeys).
  - The Semantic OS answers the questions code cannot: *why does this exist*, *what invariant must never break*, *why this design*, *why was the alternative rejected*, *which finding justifies it*. Everything code CAN answer — imports, consumers, package, ownership, size, tests, reachability — is GENERATED by ``src/governance/semantic_objects.py`` and is a **schema violation** if hand-written here (see ``_FORBIDDEN_HAND_FIELDS`` + ``validate_no_derived_in_source``).
  - Five hand-authored record kinds, one generated:
  - ============ ============== ============================================================== Kind Id Role ============ ============== ============================================================== Concept ``CN-`` Stable meaning. REFERENCES miar / closure / ontology / book / findings by validated foreign key; owns none of them. Boundary ``BD-`` An architectural seam, **not a file list**. Owner + member GLOBS + consumers + the invariant it protects. Survives churn. Journey ``JN-`` An ordered semantic path across concepts. Machine twin of ``docs/architecture/signal-flow.md``. Contract ``CT-`` First
  - Authority (CLAUDE.md §6.5): every record pins ``authority = "advisory"``. Concept ownership and boundary membership grant *navigability*, never *production authority* — only demonstrated G001 improvement does. ``validate_record`` rejects ``"production"`` outright.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticGrounder.closure_ids -> closure_surface_ids
- Called from: governance.semantic_os:SemanticOSRegistry.validate_fk_resolution, governance.semantic_os:foreign_id_namespace
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_os:closure_surface_ids  (src/governance/semantic_os.py:331-338)
  331| def closure_surface_ids(path: Path = _CLOSURE) -> set[str]:
  332|     data = _read_json(path) or {}
  333|     surfaces = data.get("surfaces")
  334|     if isinstance(surfaces, list):
  335|         return {s.get("surface_id") for s in surfaces if isinstance(s, dict) and s.get("surface_id")}
  336|     if isinstance(surfaces, dict):
  337|         return set(surfaces)
  338|     return set()
STUBS (callees outside this flow - signature + first docstring line only)
- governance.semantic_os:_read_json  src/governance/semantic_os.py:229  `def _read_json(path: Path) -> Any:`
TRIVIAL (omitted, <= 4 lines): SemanticGrounder.closure_ids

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


============================== PACKET B-0093 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0093 (tier B) - root governance.semantic_grounding:SemanticGrounder.meaning_plane
- Intended behaviour (spec):
  [governance.semantic_grounding] (authority: src/governance/semantic_grounding.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - semantic_grounding — closed-world claim grounder (Semantic OS L5 companion).
  - The LLM may reason and communicate freely. It may not introduce a repository noun, relationship, implementation claim, or evidence claim that this module did not return.
  - Claim kinds, closed:
  - NOUN a name/id that must resolve to one authority record (v1 vocabulary only) RELATIONSHIP a typed join between two already-grounded endpoints IMPLEMENTATION a path (and optional symbol) that must exist on disk EVIDENCE a finding / hypothesis / test / closure surface JSONL whether a JSONL stream may close a claim (relation = CC-* id) CONCEPT a v2 concept contract (governance.concept_grounding, spec §15) REPRESENTATION a v2 representation (`producer:key`)
  - Statuses, closed: GROUNDED | UNKNOWN | AMBIGUOUS | UNANSWERABLE
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SemanticGrounder.meaning_plane
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-079: A skipped measurement and an absent one look identical in two governance-adjacent surfaces — screenshot reconciliation and Semantic OS groun

CODE (only these functions are under review; STUBS are context only)
### governance.semantic_grounding:SemanticGrounder.meaning_plane  (src/governance/semantic_grounding.py:410-416)
  410|     def meaning_plane(self):
  411|         """The v2 registries (§15). Loaded on first CONCEPT / REPRESENTATION / meaning relation."""
  412|         if self._meaning_plane is None:
  413|             from governance.concept_grounding import MeaningPlane
  414| 
  415|             self._meaning_plane = MeaningPlane.load()
  416|         return self._meaning_plane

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

