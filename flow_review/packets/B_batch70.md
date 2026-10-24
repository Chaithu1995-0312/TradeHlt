
============================== PACKET B-0449 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0449 (tier B) - root semantics.registry:validate_all
- Intended behaviour (spec):
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_execution_source -> validate_exit_reasons [i] -> validate_proposed_unbound [i] -> validate_proposed_unbound_source -> warn_open_deferred_decisions [i]
- Called from: semantics.registry:validate_all, semantics.registry:validate_execution_never_moves_a_thesis

CODE (only these functions are under review; STUBS are context only)
### semantics.registry:validate_execution_source  (src/semantics/registry.py:885-903)
  885| def validate_execution_source(source: str, *, name: str = "<source>") -> list[str]:
  886|     """V-17 on one source string: no thesis transition, no attribute assignment, no replace/setattr."""
  887|     tree = ast.parse(source)
  888|     problems = []
  889|     for node in ast.walk(tree):
  890|         if isinstance(node, ast.Call):
  891|             func = node.func
  892|             called = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
  893|             if called in _THESIS_TRANSITIONS:
  894|                 problems.append(f"{name}:{node.lineno}: thesis transition {called}( in execution (I-3)")
  895|             elif called in _MUTATORS:
  896|                 problems.append(f"{name}:{node.lineno}: {called}( in execution mutates an object (I-3)")
  897|         if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
  898|             targets = node.targets if isinstance(node, ast.Assign) else [node.target]
  899|             for target in targets:
  900|                 for sub in ast.walk(target):
  901|                     if isinstance(sub, ast.Attribute) and isinstance(sub.ctx, ast.Store):
  902|                         problems.append(f"{name}:{node.lineno}: attribute assignment .{sub.attr} in execution (I-3)")
  903|     return problems

### semantics.registry:validate_exit_reasons  (src/semantics/registry.py:918-941)
  918| def validate_exit_reasons(concepts: Mapping[str, Any]) -> list[str]:
  919|     """V-18. lifecycle.exit_reasons are unique upper-case tokens; DEX-05's equal position.ExitReason."""
  920|     from semantics.execution.position import POSITION, ExitReason   # lazy: execution imports this module
  921| 
  922|     problems = []
  923|     for cid, rec in concepts.items():
  924|         if not isinstance(rec, dict) or rec.get("layer") != Layer.DECISION_EXECUTION.value:
  925|             continue
  926|         lifecycle = rec.get("lifecycle")
  927|         if not isinstance(lifecycle, dict) or "exit_reasons" not in lifecycle:
  928|             continue
  929|         reasons = lifecycle["exit_reasons"]
  930|         where = f"concept {cid}"
  931|         if not isinstance(reasons, list) or not all(isinstance(r, str) and r and r == r.upper() for r in reasons):
  932|             problems.append(f"{where}: lifecycle.exit_reasons must be a list of upper-case tokens (I-9)")
  933|             continue
  934|         if len(set(reasons)) != len(reasons):
  935|             problems.append(f"{where}: lifecycle.exit_reasons repeats a token (I-9)")
  936|         if cid == POSITION and reasons != [m.value for m in ExitReason]:
  937|             problems.append(f"{where}: lifecycle.exit_reasons {reasons} != position.ExitReason (I-9)")
  938|     position = concepts.get(POSITION)
  939|     if isinstance(position, dict) and "exit_reasons" not in (position.get("lifecycle") or {}):
  940|         problems.append(f"concept {POSITION}: lifecycle.exit_reasons is missing (I-9)")
  941|     return problems

### semantics.registry:validate_proposed_unbound  (src/semantics/registry.py:991-1002)
  991| def validate_proposed_unbound(concepts: Mapping[str, Any], root: Optional[Path] = None) -> list[str]:
  992|     """V-19 (spec §15 G-5). Scan src/semantics: no code binds to a PROPOSED concept (I-18, A-6)."""
  993|     proposed = {
  994|         cid for cid, rec in concepts.items()
  995|         if isinstance(rec, dict) and rec.get("status") == ContractStatus.PROPOSED.value
  996|     }
  997|     base = (Path(root) if root else ROOT) / "src" / "semantics"
  998|     problems = []
  999|     for path in sorted(base.rglob("*.py")):
 1000|         relative = path.relative_to(base.parents[1]).as_posix()
 1001|         problems.extend(validate_proposed_unbound_source(path.read_text(encoding="utf-8"), proposed, name=relative))
 1002|     return problems

### semantics.registry:validate_proposed_unbound_source  (src/semantics/registry.py:981-988)
  981| def validate_proposed_unbound_source(source: str, proposed: Iterable[str], *, name: str = "<source>") -> list[str]:
  982|     """V-19 on one source string: a PROPOSED concept id never appears as a string constant."""
  983|     ids = set(proposed)
  984|     problems = []
  985|     for node in ast.walk(ast.parse(source)):
  986|         if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in ids:
  987|             problems.append(f"{name}:{node.lineno}: PROPOSED concept {node.value} is bound in code (I-18)")
  988|     return problems

### semantics.registry:warn_open_deferred_decisions  (src/semantics/registry.py:1019-1032)
 1019| def warn_open_deferred_decisions(concepts: Mapping[str, Any]) -> list[dict]:
 1020|     """Emit one UserWarning listing every open slice_3 decision. Returns the same rows."""
 1021|     pending = open_deferred_decisions(concepts)
 1022|     if pending:
 1023|         lines = [
 1024|             f"{item['concept_id']} decide_in={item['decide_in']}: {item.get('decision')}"
 1025|             for item in pending
 1026|         ]
 1027|         warnings.warn(
 1028|             "open deferred decisions (D2-2): " + "; ".join(lines),
 1029|             UserWarning,
 1030|             stacklevel=2,
 1031|         )
 1032|     return pending
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.registry:open_deferred_decisions  src/semantics/registry.py:944  `def open_deferred_decisions(concepts: Mapping[str, Any]) -> list[dict]:`  - Divergences that still say decide_in slice_3 (D2-2). Loud until a later slice settles them.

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


============================== PACKET B-0450 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0450 (tier B) - root semantics.registry:validate_all
- Intended behaviour (spec):
  [semantics.registry] (authority: src/semantics/registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Loaders and validators for the Semantic OS v2 slice-1 registries.
  - Checks V-1..V-12 from docs/implementation_plan/semantic-os-v2-slice1-handoff.md. Problems are strings. An empty list means the check passed. Mutation tests pass altered documents in; this module does not write the registries.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_all -> validate_concepts -> tracked_paths -> _alias_problems_for -> _v13_thesis_roles -> validate_representations -> _param_problems -> _parameter_spec
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.registry:validate_all  (src/semantics/registry.py:1035-1049)
 1035| def validate_all() -> list[str]:
 1036|     concepts_doc = load_concept_contracts()
 1037|     concepts = concepts_doc.get("concepts") or {}
 1038|     shards = load_representation_shards()
 1039|     problems = validate_concepts(concepts_doc)
 1040|     problems.extend(validate_representations(concepts, shards))
 1041|     problems.extend(validate_terminal_reasons(load_terminal_reason_map()))
 1042|     problems.extend(validate_role_status_untouched())
 1043|     problems.extend(validate_deferred_decisions(concepts))
 1044|     problems.extend(validate_settled_decisions(concepts))
 1045|     problems.extend(validate_execution_never_moves_a_thesis())
 1046|     problems.extend(validate_exit_reasons(concepts))
 1047|     problems.extend(validate_proposed_unbound(concepts))
 1048|     warn_open_deferred_decisions(concepts)
 1049|     return problems

### semantics.registry:validate_concepts  (src/semantics/registry.py:204-292)
  204| def validate_concepts(doc: Mapping[str, Any], *, tracked: Optional[set[str]] = None) -> list[str]:
  205|     """V-1..V-5."""
  206|     problems: list[str] = []
  207|     concepts = doc.get("concepts")
  208|     if not isinstance(concepts, dict) or not concepts:
  209|         return ["concept_contracts: `concepts` must be a non-empty mapping"]
  210|     files = tracked if tracked is not None else tracked_paths()
  211|     for cid, rec in concepts.items():
  212|         where = f"concept {cid}"
  213|         if not isinstance(rec, dict):
  214|             problems.append(f"{where}: record must be a mapping")
  215|             continue
  216|         for key in _REQUIRED:
  217|             if key not in rec:
  218|                 problems.append(f"{where}: missing required field {key!r}")
  219|         ident = rec.get("identity")
  220|         if isinstance(ident, dict):
  221|             for key in _IDENTITY_KEYS:
  222|                 if key not in ident:
  223|                     problems.append(f"{where}: identity missing {key!r}")
  224|         elif "identity" in rec:
  225|             problems.append(f"{where}: identity must be a mapping")
  226|         layer_name = rec.get("layer")
  227|         kind_name = rec.get("kind")
  228|         status_name = rec.get("status")
  229|         try:
  230|             layer = Layer(layer_name)
  231|         except ValueError:
  232|             problems.append(f"{where}: unknown layer {layer_name!r}")
  233|             layer = None
  234|         if kind_name not in {k.value for k in Kind}:
  235|             problems.append(f"{where}: unknown kind {kind_name!r}")
  236|         if status_name not in {s.value for s in ContractStatus}:
  237|             problems.append(f"{where}: unknown status {status_name!r}")
  238|         if type(rec.get("version")) is not int:
  239|             problems.append(f"{where}: version must be an int")
  240|         params = rec.get("parameterization")
  241|         if isinstance(params, dict):
  242|             for name, spec in params.items():
  243|                 if not isinstance(spec, dict):
  244|                     problems.append(f"{where}: parameter {name} must be a mapping")
  245|                     continue
  246|                 if "domain" not in spec:
  247|                     problems.append(f"{where}: parameter {name} has no domain")
  248|                 if "identity_bearing" not in spec or type(spec.get("identity_bearing")) is not bool:
  249|                     problems.append(f"{where}: parameter {name} must declare identity_bearing")
  250|         elif "parameterization" in rec:
  251|             problems.append(f"{where}: parameterization must be a mapping")
  252|         if kind_name == Kind.MEASUREMENT.value:
  253|             units = rec.get("units") if isinstance(rec.get("units"), dict) else {}
  254|             if "unit" not in units or "normalization_basis" not in units:
  255|                 problems.append(f"{where}: MEASUREMENT requires units.unit and units.normalization_basis")
  256|         inputs = rec.get("inputs")
  257|         if isinstance(inputs, list) and layer is not None:
  258|             for src in inputs:
  259|                 if src not in concepts:
  260|                     problems.append(f"{where}: input {src!r} is not a concept")
  261|                     continue
  262|                 try:
  263|                     src_layer = Layer(concepts[src].get("layer"))
  264|                 except ValueError:
  265|                     problems.append(f"{where}: input {src!r} has no known layer")
  266|                     continue
  267|                 if LAYER_RANK[src_layer] > LAYER_RANK[layer]:
  268|                     problems.append(
  269|                         f"{where}: input {src} is layer {src_layer.value}, above {layer.value} (I-12)"
  270|                     )
  271|         elif "inputs" in rec and not isinstance(inputs, list):
  272|             problems.append(f"{where}: inputs must be a list")
  273|         problems.extend(_alias_problems_for(cid, rec, concepts))
  274|         if status_name in (ContractStatus.ACCEPTED.value, ContractStatus.FROZEN.value):
  275|             authority = rec.get("authority") if isinstance(rec.get("authority"), dict) else {}
  276|             evidence = authority.get("evidence")
  277|             if not isinstance(evidence, list) or not evidence or any(e not in _ACCEPTED_EVIDENCE for e in evidence):
  278|                 problems.append(
  279|                     f"{where}: ACCEPTED evidence must be a non-empty subset of {sorted(_ACCEPTED_EVIDENCE)}"
  280|                 )
  281|             sources = authority.get("sources")
  282|             if not isinstance(sources, list) or not sources:
  283|                 problems.append(f"{where}: ACCEPTED authority.sources must be a non-empty list")
  284|             else:
  285|                 for src in sources:
  286|                     norm = str(src).replace("\\", "/")
  287|                     if norm not in files:
  288|                         problems.append(f"{where}: source {norm} is not git-tracked")
  289|         if "divergences" in rec and not isinstance(rec.get("divergences"), list):
  290|             problems.append(f"{where}: divergences must be a list")
  291|     problems.extend(_v13_thesis_roles(concepts))
  292|     return problems

### semantics.registry:tracked_paths  (src/semantics/registry.py:109-115)
  109| def tracked_paths() -> set[str]:
  110|     """Git-tracked paths relative to the repo root, forward-slashed."""
  111|     global _TRACKED
  112|     if _TRACKED is None:
  113|         out = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True)
  114|         _TRACKED = {line.strip().replace("\\", "/") for line in out.splitlines() if line.strip()}
  115|     return _TRACKED

### semantics.registry:_alias_problems_for  (src/semantics/registry.py:760-790)
  760| def _alias_problems_for(cid: str, rec: Mapping[str, Any], concepts: Mapping[str, dict]) -> list[str]:
  761|     """V-1 extension: an alias equals no canonical_name and no other concept's alias."""
  762|     aliases = rec.get("aliases")
  763|     if aliases is None:
  764|         return []
  765|     if not isinstance(aliases, list):
  766|         return [f"concept {cid}: aliases must be a list"]
  767|     names = {
  768|         other.get("canonical_name"): other_id
  769|         for other_id, other in concepts.items()
  770|         if isinstance(other, dict) and isinstance(other.get("canonical_name"), str)
  771|     }
  772|     problems = []
  773|     seen: set[str] = set()
  774|     for alias in aliases:
  775|         if not isinstance(alias, str) or not alias:
  776|             problems.append(f"concept {cid}: alias {alias!r} must be a non-empty string")
  777|             continue
  778|         owner = names.get(alias)
  779|         if owner is not None:
  780|             problems.append(f"concept {cid}: alias {alias!r} equals canonical_name of {owner}")
  781|         if alias in seen:
  782|             problems.append(f"concept {cid}: alias {alias!r} is repeated")
  783|         seen.add(alias)
  784|         for other_id, other in concepts.items():
  785|             if other_id == cid or not isinstance(other, dict):
  786|                 continue
  787|             other_aliases = other.get("aliases") or []
  788|             if isinstance(other_aliases, list) and alias in other_aliases:
  789|                 problems.append(f"concept {cid}: alias {alias!r} is also declared by {other_id}")
  790|     return problems

### semantics.registry:_v13_thesis_roles  (src/semantics/registry.py:793-812)
  793| def _v13_thesis_roles(concepts: Mapping[str, dict]) -> list[str]:
  794|     """V-13. A THESIS has an INVALIDATION and a STOP, and every role id exists (I-11)."""
  795|     problems = []
  796|     for cid, rec in concepts.items():
  797|         if not isinstance(rec, dict) or rec.get("kind") != Kind.THESIS.value:
  798|             continue
  799|         roles = rec.get("roles")
  800|         where = f"concept {cid}"
  801|         if not isinstance(roles, dict):
  802|             problems.append(f"{where}: THESIS requires roles.invalidation and roles.stop (I-11)")
  803|             continue
  804|         for role_name, expected in (("invalidation", Kind.INVALIDATION.value), ("stop", Kind.STOP.value)):
  805|             role_id = roles.get(role_name)
  806|             role = concepts.get(role_id) if isinstance(role_id, str) else None
  807|             if not isinstance(role, dict) or role.get("kind") != expected:
  808|                 problems.append(f"{where}: roles.{role_name} must be a {expected} concept (I-11)")
  809|         for role_name, role_id in roles.items():
  810|             if role_id not in concepts:
  811|                 problems.append(f"{where}: roles.{role_name} {role_id!r} is not a concept (I-11)")
  812|     return problems

### semantics.registry:validate_representations  (src/semantics/registry.py:352-393)
  352| def validate_representations(concepts: Mapping[str, dict], shards: Mapping[str, dict],
  353|                              canonical: Sequence[str] = CANONICAL_FEATURES) -> list[str]:
  354|     """V-6..V-10."""
  355|     problems: list[str] = []
  356|     seen: dict[tuple, str] = {}
  357|     canonical_list = list(canonical)
  358|     for shard_name, shard in shards.items():
  359|         producer = shard.get("producer_id")
  360|         reps = shard.get("representations") or {}
  361|         if not isinstance(reps, dict):
  362|             problems.append(f"{shard_name}: representations must be a mapping")
  363|             continue
  364|         for key, rep in reps.items():
  365|             where = f"{producer}:{key}"
  366|             if not isinstance(rep, dict):
  367|                 problems.append(f"{where}: representation must be a mapping")
  368|                 continue
  369|             cid = rep.get("concept_id")
  370|             concept = concepts.get(cid)
  371|             if concept is None:
  372|                 problems.append(f"{where}: concept_id {cid!r} does not exist")
  373|                 continue
  374|             if concept.get("status") == ContractStatus.PROPOSED.value:
  375|                 problems.append(f"{where}: concept {cid} is PROPOSED (I-18)")
  376|                 continue
  377|             problems.extend(_param_problems(where, rep, concept, concepts))
  378|             if concept.get("kind") == Kind.OUTCOME.value:
  379|                 problems.extend(_v14_outcome(where, rep))
  380|             if "encoding" not in rep:
  381|                 problems.append(f"{where}: encoding is required")
  382|             ident = _identity_tuple(cid, rep, shard)
  383|             if ident in seen:
  384|                 problems.append(f"{where}: duplicate representation identity with {seen[ident]}")
  385|             else:
  386|                 seen[ident] = where
  387|         if producer == "feature_pipeline":
  388|             problems.extend(_v9(shard, canonical_list))
  389|         elif producer == "crt_engine":
  390|             problems.extend(_v10_crt(shard))
  391|         elif producer == "parent_crt":
  392|             problems.extend(_v10_parent(shard))
  393|     return problems

### semantics.registry:_param_problems  (src/semantics/registry.py:313-340)
  313| def _param_problems(where: str, rep: Mapping[str, Any], concept: Mapping[str, Any],
  314|                     concepts: Mapping[str, dict]) -> list[str]:
  315|     problems = []
  316|     given = rep.get("parameterization") or {}
  317|     if not isinstance(given, dict):
  318|         return [f"{where}: parameterization must be a mapping"]
  319|     for name, value in given.items():
  320|         spec = _parameter_spec(concept, concepts, name)
  321|         if not isinstance(spec, dict):
  322|             problems.append(f"{where}: parameter {name!r} is not on the concept contract")
  323|             continue
  324|         domain = _resolve_domain(spec.get("domain"), concepts)
  325|         bound = _bound_value(value)
  326|         if bound is _MISSING:
  327|             problems.append(f"{where}: parameter {name}={value!r} does not resolve")
  328|             continue
  329|         if _in_domain(bound, domain):
  330|             continue
  331|         legacy = spec.get("legacy_values") or []
  332|         if bound in legacy and rep.get("divergence_ref"):
  333|             continue
  334|         resolved = "" if bound == value else f" (resolved {bound!r})"
  335|         problems.append(
  336|             f"{where}: parameter {name}={value!r} is outside domain {domain!r} "
  337|             "and is not a legacy value with divergence_ref"
  338|             f"{resolved}"
  339|         )
  340|     return problems

### semantics.registry:_parameter_spec  (src/semantics/registry.py:295-310)
  295| def _parameter_spec(concept: Mapping[str, Any], concepts: Mapping[str, dict], name: str) -> Optional[dict]:
  296|     """Parameter declaration on this concept, or on the concept named by identity.reference.
  297| 
  298|     Episode stages declare no parameters of their own. Their representations carry the
  299|     episode's `founding` (identity.reference is the episode id).
  300|     """
  301|     declared = concept.get("parameterization") or {}
  302|     spec = declared.get(name) if isinstance(declared, dict) else None
  303|     if isinstance(spec, dict):
  304|         return spec
  305|     ref = (concept.get("identity") or {}).get("reference") if isinstance(concept.get("identity"), dict) else None
  306|     if isinstance(ref, str) and ref in concepts:
  307|         parent = (concepts[ref].get("parameterization") or {}).get(name)
  308|         if isinstance(parent, dict):
  309|             return parent
  310|     return None
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.registry:load_concept_contracts  src/semantics/registry.py:96  `def load_concept_contracts(path: Optional[Path] = None) -> dict:`
- semantics.registry:load_representation_shards  src/semantics/registry.py:100  `def load_representation_shards(directory: Optional[Path] = None) -> dict[str, dict]:`
- semantics.registry:validate_terminal_reasons  src/semantics/registry.py:720  `def validate_terminal_reasons(doc: Mapping[str, Any], *, root: Optional[Path] = None) -> list[str]:`  - Map shape plus V-12 (AST coverage of reset reasons).
- semantics.registry:load_terminal_reason_map  src/semantics/registry.py:105  `def load_terminal_reason_map(path: Optional[Path] = None) -> dict:`
- semantics.registry:validate_role_status_untouched  src/semantics/registry.py:866  `def validate_role_status_untouched(root: Optional[Path] = None) -> list[str]:`  - V-15. Scan src/semantics/trading and (slice 3) src/semantics/execution. A missing package is an error.
- semantics.registry:validate_deferred_decisions  src/semantics/registry.py:961  `def validate_deferred_decisions(concepts: Mapping[str, Any]) -> list[str]:`  - V-16. slice_3 deferrals are an error once an ACCEPTED DECISION_EXECUTION concept exists.
- semantics.registry:validate_settled_decisions  src/semantics/registry.py:1005  `def validate_settled_decisions(concepts: Mapping[str, Any]) -> list[str]:`  - V-16 ext (A-10). A divergence that says decided_in must name its resolution.
- semantics.registry:validate_execution_never_moves_a_thesis  src/semantics/registry.py:906  `def validate_execution_never_moves_a_thesis(root: Optional[Path] = None) -> list[str]:`  - V-17. Scan src/semantics/execution. A missing package is an error.
- semantics.registry:validate_exit_reasons  src/semantics/registry.py:918  `def validate_exit_reasons(concepts: Mapping[str, Any]) -> list[str]:`  - V-18. lifecycle.exit_reasons are unique upper-case tokens; DEX-05's equal position.ExitReason.
- semantics.registry:validate_proposed_unbound  src/semantics/registry.py:991  `def validate_proposed_unbound(concepts: Mapping[str, Any], root: Optional[Path] = None) -> list[str]:`  - V-19 (spec §15 G-5). Scan src/semantics: no code binds to a PROPOSED concept (I-18, A-6).
- semantics.registry:warn_open_deferred_decisions  src/semantics/registry.py:1019  `def warn_open_deferred_decisions(concepts: Mapping[str, Any]) -> list[dict]:`  - Emit one UserWarning listing every open slice_3 decision. Returns the same rows.
- semantics.registry:_v14_outcome  src/semantics/registry.py:815  `def _v14_outcome(where: str, rep: Mapping[str, Any]) -> list[str]:`  - V-14. An OUTCOME representation names walk and basis (I-15). walk_params are not required.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
semantics.types.Layer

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


============================== PACKET B-0451 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0451 (tier B) - root semantics.trading.outcome:measure_outcome
- Intended behaviour (spec):
  [semantics.trading.outcome] (authority: src/semantics/trading/outcome.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-08 outcome. Identity is walk + basis + cost_model + walk_params (I-15).
  - On a net basis the identity also names cost_source. gross_r is the walk's own R. net_r subtracts a TRS-07 cost_r computed after the walk, from the exit the walk took. An empty future is absence (the contract's missing rule), not a manufactured timeout.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): measure_outcome -> _identity_params -> _direction -> _target -> _exit_bar -> _charge -> _exit_kind -> _stop_exit
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.trading.outcome:measure_outcome  (src/semantics/trading/outcome.py:146-228)
  146| def measure_outcome(
  147|     *,
  148|     walk: str,
  149|     basis: str,
  150|     walk_params: Mapping[str, object],
  151|     entry: float,
  152|     stop: float,
  153|     targets: Sequence[Target],
  154|     direction: Bias,
  155|     future: Sequence,
  156|     instrument: str,
  157|     timestamp: datetime,
  158|     entry_index: int,
  159|     cost_model: object = None,
  160|     cost_source: Optional[str] = None,
  161|     plan_bar: Optional[int] = None,
  162| ) -> Optional[Outcome]:
  163|     """Refuse a gross outcome that carries a cost, and a net outcome that does not (I-15).
  164| 
  165|     A net charge is computed after the walk, from the exit the walk actually took.
  166|     walk_params are passed through as the walk's keyword arguments, original objects
  167|     included. They are not filled with the walk's own defaults.
  168|     """
  169|     if walk not in _WALKS:
  170|         raise ValueError(f"TRS-08 walk {walk!r} is outside {_WALKS}")
  171|     if basis not in ("gross", "net"):
  172|         raise ValueError(f"TRS-08 basis {basis!r} is outside ['gross', 'net']")
  173|     if basis == "gross" and cost_model is not None:
  174|         raise ValueError("I-15: a gross outcome cannot carry a cost model")
  175|     if basis == "net" and cost_model is None:
  176|         raise ValueError("I-15: a net outcome requires a cost model other than none")
  177|     if not future:
  178|         return None
  179|     identity_params = _identity_params(walk_params)
  180|     side = _direction(direction)
  181|     risk = abs(entry - stop)
  182|     if risk <= 0:
  183|         raise ValueError(f"TRS-08 non-positive risk distance ({risk})")
  184|     tp1 = _target(targets, 1)
  185|     tp2 = _target(targets, 2)
  186|     if walk == "forward_walk" and tp1 is None:
  187|         raise ValueError("TRS-08 forward_walk requires a target of ordinal 1")
  188|     if walk == "multi_tp_walk" and (tp1 is None or tp2 is None):
  189|         raise ValueError("TRS-08 multi_tp_walk requires targets of ordinal 1 and 2")
  190|     call = dict(walk_params)
  191|     if walk == "multi_tp_walk":
  192|         if "entry_index" not in call:
  193|             call["entry_index"] = entry_index
  194|         result = multi_tp_walk(entry, side, stop, tp1.price, tp2.price, future, **call)
  195|         gross = float(result.rr_gross)
  196|     else:
  197|         reward = abs(tp1.price - entry) / risk
  198|         signal = Signal(
  199|             instrument, timestamp, entry_index, side, float(entry),
  200|             1.0, float(reward), float(risk),
  201|         )
  202|         result = forward_walk(signal, future, **call)
  203|         gross = float(result.rr_achieved)
  204|     exit_bar = _exit_bar(result, future, entry_index)
  205|     built_at = entry_index if plan_bar is None else int(plan_bar)
  206|     charged: Optional[Cost] = None
  207|     model_name = "none"
  208|     bearing = ["walk", "basis", "cost_model", "walk_params"]
  209|     params: dict = {
  210|         "walk": walk, "basis": basis, "cost_model": model_name, "walk_params": identity_params,
  211|     }
  212|     net = None
  213|     if basis == "net":
  214|         charged = _charge(
  215|             cost_model, cost_source=cost_source, entry=float(entry), risk=risk,
  216|             exit_kind=_exit_kind(walk, result), direction=side,
  217|             exit_bar=exit_bar, plan_bar=built_at,
  218|         )
  219|         model_name = charged.cost_model
  220|         params["cost_model"] = model_name
  221|         params["cost_source"] = charged.cost_source
  222|         bearing.append("cost_source")
  223|         net = gross - charged.cost_r
  224|     pid = parameterization_id(OUTCOME, params, bearing)
  225|     return Outcome(
  226|         OUTCOME, pid, exit_bar, gross, net, walk, basis, model_name,
  227|         MappingProxyType(dict(walk_params)), exit_bar, charged,
  228|     )

### semantics.trading.outcome:_identity_params  (src/semantics/trading/outcome.py:52-66)
   52| def _identity_params(walk_params: Mapping[str, object]) -> dict:
   53|     """JSON-safe copy. A dataclass (SEM-016 AdverseFill) keeps its type name and fields."""
   54|     if not isinstance(walk_params, dict):
   55|         raise TypeError("walk_params must be a dict")
   56|     encoded: dict = {}
   57|     for key, value in walk_params.items():
   58|         if dataclasses.is_dataclass(value) and not isinstance(value, type):
   59|             encoded[key] = {"__type__": type(value).__name__, **dataclasses.asdict(value)}
   60|         else:
   61|             encoded[key] = value
   62|     try:
   63|         json.dumps(encoded)
   64|     except (TypeError, ValueError) as exc:
   65|         raise TypeError(f"walk_params must be JSON-safe so the identity is canonical: {exc}") from exc
   66|     return encoded

### semantics.trading.outcome:_direction  (src/semantics/trading/outcome.py:76-81)
   76| def _direction(direction: Bias) -> str:
   77|     if direction is Bias.LONG:
   78|         return "long"
   79|     if direction is Bias.SHORT:
   80|         return "short"
   81|     raise ValueError(f"TRS-08 direction {direction!r} is not LONG or SHORT")

### semantics.trading.outcome:_exit_bar  (src/semantics/trading/outcome.py:84-91)
   84| def _exit_bar(result, future: Sequence, entry_index: int) -> int:
   85|     duration = int(result.duration_candles)
   86|     if duration <= 0:
   87|         return entry_index
   88|     consumed = list(future)[:duration]
   89|     if not consumed:
   90|         return entry_index
   91|     return int(consumed[-1].index)

### semantics.trading.outcome:_charge  (src/semantics/trading/outcome.py:110-143)
  110| def _charge(
  111|     model: object,
  112|     *,
  113|     cost_source: Optional[str],
  114|     entry: float,
  115|     risk: float,
  116|     exit_kind: str,
  117|     direction: str,
  118|     exit_bar: int,
  119|     plan_bar: int,
  120| ) -> Cost:
  121|     if isinstance(model, ComponentCostModel):
  122|         source = model.source
  123|         if not isinstance(source, str) or not source:
  124|             raise ValueError("TRS-07 cost_source is empty")
  125|         if cost_source is not None and cost_source != source:
  126|             raise ValueError("TRS-08 cost_source must be the component model's source")
  127|         charged = component_cost(
  128|             model, entry=entry, risk_distance=risk, exit_kind=exit_kind,
  129|             direction=direction, exit_bar=exit_bar,
  130|         )
  131|         if charged is None:
  132|             raise ValueError("TRS-07 cost model status UNKNOWN yields no cost")
  133|         return charged
  134|     if isinstance(model, CostModel):
  135|         if not isinstance(cost_source, str) or not cost_source:
  136|             raise ValueError("TRS-07 flat_bps requires a non-empty cost_source")
  137|         charged = flat_cost(
  138|             model, entry=entry, risk_distance=risk, cost_source=cost_source, plan_bar=plan_bar,
  139|         )
  140|         if charged is None:
  141|             raise ValueError("TRS-07 flat_bps yielded no cost")
  142|         return charged
  143|     raise TypeError(f"TRS-08 cost model {type(model).__name__} is not a TRS-07 model")

### semantics.trading.outcome:_exit_kind  (src/semantics/trading/outcome.py:101-107)
  101| def _exit_kind(walk: str, result) -> str:
  102|     """Cost-model exit kind. A stop exit is SL_HIT; otherwise the walk's own non-stop label."""
  103|     if _stop_exit(walk, result):
  104|         return "SL_HIT"
  105|     if walk == "multi_tp_walk":
  106|         return result.exit_kind
  107|     return result.outcome
STUBS (callees outside this flow - signature + first docstring line only)
- research.oracle.multi_tp_walk:multi_tp_walk  src/research/oracle/multi_tp_walk.py:143  `def multi_tp_walk(`  - Walk `future` under the SEM-017 two-target partial-exit geometry.
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- semantics.trading.cost:component_cost  src/semantics/trading/cost.py:35  `def component_cost(`  - None when status is UNKNOWN, before cost_r (that call raises unless MEASURED).
- semantics.trading.cost:flat_cost  src/semantics/trading/cost.py:66  `def flat_cost(`  - CostModel has no status. cost_source is required (identity-bearing, domain str).
- research.oracle.multi_tp_walk:is_stop_exit  src/research/oracle/multi_tp_walk.py:559  `def is_stop_exit(outcome: str) -> bool:`  - Whether this outcome closed on a stop order (charges stop slippage, SEM-015).
TRIVIAL (omitted, <= 4 lines): _target, _stop_exit

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0453 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0453 (tier B) - root semantics.trading.roles:objective_role
- Intended behaviour (spec):
  [semantics.trading.roles] (authority: src/semantics/trading/roles.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-02 objective and TRS-03 invalidation.
  - A role names a market level. It never calls Level.with_status and never writes a level's status (I-10). Whether an invalidation closes an open position is slice 3.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): objective_role -> _engine_direction
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.trading.roles:objective_role  (src/semantics/trading/roles.py:74-103)
   74| def objective_role(
   75|     upper: Level,
   76|     lower: Level,
   77|     bias: Bias,
   78|     last_close: Optional[float],
   79|     bar: int,
   80|     *,
   81|     scope: str = _SCOPE,
   82| ) -> Objective:
   83|     """TRS-02 from resolve_objective. Scope other than parent_range is PROPOSED and raises.
   84| 
   85|     When the range is not yet knowable, status is NONE and the close is not given to
   86|     the authority (I-6).
   87|     """
   88|     if scope != _SCOPE:
   89|         raise ValueError(f"TRS-02 scope {scope!r} is not accepted (an M15 objective is PROPOSED)")
   90|     pid = parameterization_id(OBJECTIVE, {"scope": scope}, ("scope",))
   91|     level = upper if bias is Bias.LONG else lower
   92|     available = max(bar, upper.available_at, lower.available_at)
   93|     if bar < upper.available_at or bar < lower.available_at:
   94|         return Objective(OBJECTIVE, pid, available, scope, "NONE", None, level)
   95|     rng = ParentRange(
   96|         h_ref=upper.price,
   97|         l_ref=lower.price,
   98|         formed_at_index=max(upper.formed_at, lower.formed_at),
   99|     )
  100|     resolved = resolve_objective(_engine_direction(bias), rng, last_close)
  101|     return Objective(
  102|         OBJECTIVE, pid, available, scope, resolved.status.name, resolved.target, level,
  103|     )

### semantics.trading.roles:_engine_direction  (src/semantics/trading/roles.py:66-71)
   66| def _engine_direction(bias: Bias) -> Direction:
   67|     if bias is Bias.LONG:
   68|         return Direction.LONG
   69|     if bias is Bias.SHORT:
   70|         return Direction.SHORT
   71|     raise ValueError(f"TRS-02 bias {bias!r} is not LONG or SHORT")
STUBS (callees outside this flow - signature + first docstring line only)
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- config_layer.htf_state:resolve_objective  src/config_layer/htf_state.py:116  `def resolve_objective(`  - NONE until C3 bias exists. Then EXISTS / ACHIEVED / INVALIDATED vs C1 bounds.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
config_layer.parent_crt.ParentRange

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


============================== PACKET B-0454 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0454 (tier B) - root semantics.trading.stop:place_stop
- Intended behaviour (spec):
  [semantics.trading.stop] (authority: src/semantics/trading/stop.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-05 stop. The price is ExecutionEngine.stop_price. This module does not recompute it.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): place_stop
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.trading.stop:place_stop  (src/semantics/trading/stop.py:27-49)
   27| def place_stop(
   28|     config,
   29|     state: EngineState,
   30|     *,
   31|     sl_anchor: str,
   32|     target_policy: str,
   33|     plan_bar: int,
   34| ) -> Optional[Stop]:
   35|     """None when stop_price cannot derive a stop. target_policy is required by the
   36|     engine constructor and is not read by stop_price; the caller supplies it."""
   37|     engine = ExecutionEngine(config, sl_anchor=sl_anchor, target_policy=target_policy)
   38|     price = engine.stop_price(state)
   39|     if price is None:
   40|         return None
   41|     buffer = float(config.sl_atr_buffer)
   42|     pid = parameterization_id(STOP, {"anchor": sl_anchor, "buffer_atr": buffer}, ("anchor", "buffer_atr"))
   43|     available = plan_bar
   44|     if state.displacement_candle is not None:
   45|         available = max(available, int(state.displacement_candle.index))
   46|     sweep = state.sweep_event
   47|     if sweep is not None and sweep.candle is not None:
   48|         available = max(available, int(sweep.candle.index))
   49|     return Stop(STOP, pid, available, float(price), sl_anchor, buffer)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:ExecutionEngine.__init__  src/config_layer/crt_engine_v2.py:2486  `def __init__(`
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
- config_layer.crt_engine_v2:ExecutionEngine.stop_price  src/config_layer/crt_engine_v2.py:2533  `def stop_price(self, state: EngineState) -> Optional[float]:`  - The stop `build_trade` would place for the CURRENT state, or None when it cannot be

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


============================== PACKET B-0455 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0455 (tier B) - root semantics.trading.target:intent_r_multiple
- Intended behaviour (spec):
  [semantics.trading.target] (authority: src/semantics/trading/target.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - TRS-06 target.
  - fixed_r arithmetic is the contract rule (no callable authority owns it). structural_tp2 rejection reasons match ExecutionEngine.build_trade. Intent is ExecutionEngine._derive_trade_intent. CRTEngine does not define that method (crt_engine_v2.py); the brief names CRTEngine, the callable authority is ExecutionEngine.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): intent_r_multiple -> derive_intent -> _engine_direction -> fixed_r_target [i] -> _pid -> structural_tp2_target [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### semantics.trading.target:_engine_direction  (src/semantics/trading/target.py:63-68)
   63| def _engine_direction(direction: Bias) -> Direction:
   64|     if direction is Bias.LONG:
   65|         return Direction.LONG
   66|     if direction is Bias.SHORT:
   67|         return Direction.SHORT
   68|     raise ValueError(f"TRS-06 direction {direction!r} is not LONG or SHORT")

### semantics.trading.target:fixed_r_target  (src/semantics/trading/target.py:84-103)
   84| def fixed_r_target(
   85|     entry: float,
   86|     stop: float,
   87|     *,
   88|     ordinal: int,
   89|     r_multiple: float,
   90|     direction: Bias,
   91|     plan_bar: int,
   92|     intent: Optional[str] = None,
   93|     target_policy: Optional[str] = None,
   94|     available_floor: int = 0,
   95| ) -> Target:
   96|     """entry ± r_multiple · |entry − stop|, on the thesis side."""
   97|     risk = abs(entry - stop)
   98|     price = entry + r_multiple * risk if direction is Bias.LONG else entry - r_multiple * risk
   99|     available = max(plan_bar, available_floor)
  100|     return Target(
  101|         TARGET, _pid(ordinal, r_multiple, intent, target_policy), available,
  102|         float(price), int(ordinal), float(r_multiple), target_policy, intent,
  103|     )

### semantics.trading.target:_pid  (src/semantics/trading/target.py:41-60)
   41| def _pid(ordinal: int, r_multiple: float, intent: Optional[str], target_policy: Optional[str]) -> str:
   42|     params: dict = {"ordinal": int(ordinal)}
   43|     bearing = ["ordinal"]
   44|     # structural_tp2 prices the range edge. r_multiple is unused and not identity (TRS-06).
   45|     if not (ordinal == 2 and target_policy == "structural_tp2"):
   46|         params["r_multiple"] = float(r_multiple)
   47|         bearing.append("r_multiple")
   48|     if ordinal == 1:
   49|         if intent is None:
   50|             raise KeyError("TRS-06: identity-bearing parameter(s) missing: ['intent']")
   51|         params["intent"] = intent
   52|         bearing.append("intent")
   53|     elif ordinal == 2:
   54|         if target_policy is None:
   55|             raise KeyError("TRS-06: identity-bearing parameter(s) missing: ['target_policy']")
   56|         params["target_policy"] = target_policy
   57|         bearing.append("target_policy")
   58|     else:
   59|         raise ValueError(f"TRS-06 ordinal {ordinal!r} is outside [1, 2]")
   60|     return parameterization_id(TARGET, params, bearing)

### semantics.trading.target:structural_tp2_target  (src/semantics/trading/target.py:106-137)
  106| def structural_tp2_target(
  107|     entry: float,
  108|     stop: float,
  109|     upper: Level,
  110|     lower: Level,
  111|     *,
  112|     direction: Bias,
  113|     r_multiple: float,
  114|     plan_bar: int,
  115| ) -> tuple[Optional[Target], Optional[str]]:
  116|     """Ordinal-2 TARGET on the founding range's opposite edge. The levels are not modified.
  117| 
  118|     Behind entry (LONG edge <= entry, SHORT edge >= entry) is structural_tp2_inverted.
  119|     A distance strictly under 1R is structural_tp2_too_close. Exactly 1R is accepted.
  120|     """
  121|     level = upper if direction is Bias.LONG else lower
  122|     edge = float(level.price)
  123|     risk = abs(entry - stop)
  124|     if direction is Bias.LONG:
  125|         inverted = edge <= entry
  126|         too_close = (edge - entry) < risk
  127|     else:
  128|         inverted = edge >= entry
  129|         too_close = (entry - edge) < risk
  130|     if inverted or too_close:
  131|         return None, STRUCTURAL_INVERTED if inverted else STRUCTURAL_TOO_CLOSE
  132|     available = max(plan_bar, level.available_at)
  133|     target = Target(
  134|         TARGET, _pid(2, r_multiple, None, "structural_tp2"), available,
  135|         edge, 2, float(r_multiple), "structural_tp2", None,
  136|     )
  137|     return target, None
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:ExecutionEngine._derive_trade_intent  src/config_layer/crt_engine_v2.py:2588  `def _derive_trade_intent(inputs: dict, breakout_disp_threshold: float,`  - Classify trade intent for TP1 multiplier selection (EPIC-84 A3b).
- semantics.identity:parameterization_id  src/semantics/identity.py:44  `def parameterization_id(`  - Hash of the identity-bearing parameter VALUES only.
TRIVIAL (omitted, <= 4 lines): intent_r_multiple, derive_intent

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

