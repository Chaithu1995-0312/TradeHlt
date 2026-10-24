
============================== PACKET A-0195 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0195 (tier A) - root features.registry:validate_registry
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_registry -> _validate_spec_schema -> build_lineage_graph [i] -> _iter_entries -> validate_semantic_registry [i] -> _semantic_field_empty
- Called from: features.registry:_declared_ontology_ids, scripts.analysis.feature_dag_layers:build_dag, scripts.analysis.feature_trace_report:_build_lineage_index
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### features.registry:validate_registry  (src/features/registry/__init__.py:59-157)
   59| def validate_registry(ontology: dict | None = None) -> list[str]:
   60|     """
   61|     Return a list of consistency problems between the ontology and the registry.
   62|     Empty list == the WHAT authority and the executor agree. Used by the parity/lineage tests.
   63| 
   64|     Checks: every impl resolves; primitives/derived carry a formula; compositions carry
   65|     numerator+denominator that resolve to primitives; ids unique; version is an int; lifecycle valid.
   66| 
   67|     EPIC-84 KEPT (every `spec.get(key, "")`/`spec.get(key)` below, this function and
   68|     `_validate_spec_schema`): this is a VALIDATOR — every safe-navigation default
   69|     below is immediately followed by an explicit `problems.append(...)` completeness
   70|     check. The `.get(key, default)` is dict-navigation safety against a genuinely
   71|     incomplete ontology entry (the exact thing this function exists to catch), never
   72|     a silently-applied behavioral value — confirmed by re-reading every branch.
   73|     """
   74|     ont = ontology or load_ontology()
   75|     problems: list[str] = []
   76|     seen_ids: dict[str, str] = {}
   77| 
   78|     for section, name, spec in _iter_entries(ont):
   79|         # id uniqueness + presence
   80|         fid = spec.get("id")
   81|         if not fid:
   82|             problems.append(f"{section} '{name}': missing id")
   83|         elif fid in seen_ids:
   84|             problems.append(f"{section} '{name}': duplicate id {fid!r} (also {seen_ids[fid]!r})")
   85|         else:
   86|             seen_ids[fid] = name
   87|         # version
   88|         if not isinstance(spec.get("version"), int):
   89|             problems.append(f"{section} '{name}': version must be an int")
   90|         # lifecycle
   91|         lc = spec.get("lifecycle")
   92|         if lc not in _VALID_LIFECYCLE:
   93|             problems.append(f"{section} '{name}': invalid lifecycle {lc!r}")
   94| 
   95|         if section == "feature_compositions":
   96|             for side in ("numerator", "denominator"):
   97|                 ref = spec.get(side)
   98|                 if ref not in PRIMITIVE_SHORTNAME:
   99|                     problems.append(f"composition '{name}': {side} {ref!r} not a known primitive")
  100|         elif section == "source_inputs":
  101|             # SOURCE-impl exemption (2026-09-16, FEATURE-NAME-IDENTITY-BINDING Step 1): raw
  102|             # OHLCV columns as ingested. No scalar callable exists (there is nothing to compute),
  103|             # so like rolling_indicators/temporal_context/structural_states these are exempt from
  104|             # FORMULA_REGISTRY resolution; `impl` names the ingestion authority.
  105|             if not str(spec.get("formula", "")).strip():
  106|                 problems.append(f"source_inputs '{name}': missing formula declaration")
  107|             if not str(spec.get("impl", "")).strip():
  108|                 problems.append(f"source_inputs '{name}': missing impl (ingestion authority)")
  109|             if spec.get("computation_class") != "source":
  110|                 problems.append(f"source_inputs '{name}': missing computation_class source")
  111|         elif section == "rolling_indicators":
  112|             # WINDOWED-impl exemption: no scalar callable exists (the pipeline is the computation
  113|             # authority). Require a formula + a named computation authority + the class marker.
  114|             if not str(spec.get("formula", "")).strip():
  115|                 problems.append(f"rolling_indicators '{name}': missing formula declaration")
  116|             if not str(spec.get("impl", "")).strip():
  117|                 problems.append(f"rolling_indicators '{name}': missing impl (pipeline computation authority)")
  118|             if spec.get("computation_class") not in ("rolling", "rolling_stateful"):
  119|                 problems.append(f"rolling_indicators '{name}': missing computation_class rolling/rolling_stateful")
  120|         elif section == "temporal_context":
  121|             # CALENDAR-impl exemption (Item-2, 2026-07-19): per-bar projections of the bar's own
  122|             # timestamp. No scalar market-math callable exists (and derived_math.py is explicitly
  123|             # scalar float->float ATR/price-relative), so like rolling_indicators these are exempt
  124|             # from FORMULA_REGISTRY resolution; `impl` names the pipeline computation authority.
  125|             if not str(spec.get("formula", "")).strip():
  126|                 problems.append(f"temporal_context '{name}': missing formula declaration")
  127|             if not str(spec.get("impl", "")).strip():
  128|                 problems.append(f"temporal_context '{name}': missing impl (pipeline computation authority)")
  129|             if spec.get("computation_class") != "calendar":
  130|                 problems.append(f"temporal_context '{name}': missing computation_class calendar")
  131|         elif section == "structural_states":
  132|             # EVENT/CLASSIFICATION-impl exemption (v1.4, 2026-07-24): these emit a small enumerated
  133|             # domain (a detection event or a classification), not a magnitude. Like
  134|             # rolling_indicators/temporal_context there is no scalar market-math callable, so they
  135|             # are exempt from FORMULA_REGISTRY resolution; `impl` names the pipeline authority.
  136|             # UNLIKE those two, a non-empty `states` block is REQUIRED — recording the legal values
  137|             # without recording what they MEAN is the gap this section exists to close.
  138|             if not str(spec.get("formula", "")).strip():
  139|                 problems.append(f"structural_states '{name}': missing formula declaration")
  140|             if not str(spec.get("impl", "")).strip():
  141|                 problems.append(f"structural_states '{name}': missing impl (pipeline computation authority)")
  142|             if spec.get("computation_class") != "structural_state":
  143|                 problems.append(f"structural_states '{name}': missing computation_class structural_state")
  144|             if not spec.get("states"):
  145|                 problems.append(f"structural_states '{name}': requires a non-empty `states` block")
  146|         else:
  147|             impl = spec.get("impl")
  148|             if impl not in FORMULA_REGISTRY:
  149|                 problems.append(f"{section} '{name}': impl {impl!r} not in FORMULA_REGISTRY")
  150|             if not str(spec.get("formula", "")).strip():
  151|                 problems.append(f"{section} '{name}': missing formula declaration")
  152|         # registered+ must resolve its impl (compositions resolve via primitives, handled above)
  153|         if lc in ("registered", "parity_verified", "consumable", "deprecated") and not fid:
  154|             problems.append(f"{section} '{name}': lifecycle {lc!r} requires an id")
  155| 
  156|     problems.extend(_validate_spec_schema(ont))
  157|     return problems

### features.registry:_validate_spec_schema  (src/features/registry/__init__.py:178-240)
  178| def _validate_spec_schema(ont: dict) -> list[str]:
  179|     """Validate the v1.4 Feature Specification blocks. Returns a list of problems."""
  180|     schema = ont.get("spec_schema") or {}
  181|     categories = set(schema.get("category_vocabulary") or ())
  182|     knowledge_classes = set(schema.get("knowledge_class_vocabulary") or ())
  183|     if not categories or not knowledge_classes:
  184|         return ["spec_schema: missing category_vocabulary / knowledge_class_vocabulary"]
  185| 
  186|     known = {name for _s, name, _sp in _iter_entries(ont)}
  187|     known |= set(ont.get("base_inputs") or ())
  188| 
  189|     problems: list[str] = []
  190|     for section, name, spec in _iter_entries(ont):
  191|         where = f"{section} '{name}'"
  192| 
  193|         for block in _SPEC_BLOCKS:
  194|             if block not in spec:
  195|                 problems.append(f"{where}: missing required spec block {block!r}")
  196|         # `states` is the one block whose EMPTY form is meaningful (continuous features), so it
  197|         # must be a list — never None. A YAML `null` here would deserialize to None and make
  198|         # `spec.get("states", [])` return None, breaking every downstream iteration.
  199|         if "states" in spec and not isinstance(spec["states"], list):
  200|             problems.append(
  201|                 f"{where}: `states` must be a list (use [] for continuous features, never null)"
  202|             )
  203| 
  204|         tax = spec.get("taxonomy") or {}
  205|         cat, kcls = tax.get("category"), tax.get("knowledge_class")
  206|         if cat not in categories:
  207|             problems.append(f"{where}: taxonomy.category {cat!r} not in category_vocabulary")
  208|         if kcls not in knowledge_classes:
  209|             problems.append(
  210|                 f"{where}: taxonomy.knowledge_class {kcls!r} not in knowledge_class_vocabulary"
  211|             )
  212| 
  213|         sem = spec.get("semantics") or {}
  214|         for field in ("description", "why_it_exists", "interpretation"):
  215|             if not sem.get(field):
  216|                 problems.append(f"{where}: semantics.{field} is empty")
  217| 
  218|         lin = spec.get("lineage") or {}
  219|         for field in ("derivation_depth", "produced_by", "consumed_by", "vector_key", "vector_index"):
  220|             if field not in lin:
  221|                 problems.append(f"{where}: lineage.{field} is absent (declare [] when unbound)")
  222|         if lin.get("consumed_by") is None:
  223|             problems.append(f"{where}: lineage.consumed_by is null — use [] or [UNKNOWN]")
  224| 
  225|         # An ENUMERATED domain ("{0, 1}") carries meaning per value, so it must name its states.
  226|         # A RANGE ("[0, 100]") does not — rsi_14 has no meaningful per-value semantics.
  227|         bounds = str(spec.get("bounds") or "").strip()
  228|         if bounds.startswith("{") and not spec.get("states"):
  229|             problems.append(
  230|                 f"{where}: declares an enumerated domain {bounds} but has no `states` block"
  231|             )
  232| 
  233|         # Referential integrity ONLY — set inclusion, no traversal (see scope limit above).
  234|         for dep in (spec.get("depends_on") or ()):
  235|             if dep not in known:
  236|                 problems.append(
  237|                     f"{where}: depends_on {dep!r} is neither a registered entry nor a base_input"
  238|                 )
  239| 
  240|     return problems

### features.registry:build_lineage_graph  (src/features/registry/__init__.py:243-276)
  243| def build_lineage_graph(ontology: dict | None = None) -> dict:
  244|     """
  245|     Build the feature dependency DAG from the ontology's `depends_on` edges.
  246| 
  247|     Returns {"depends_on": {name: [deps]}, "used_by": {name: [users]}, "nodes": [...],
  248|              "base_inputs": [...]}. `used_by` is COMPUTED as the transpose of `depends_on`
  249|     (never stored). Nodes include registered features and declared base_inputs.
  250| 
  251|     EPIC-84 KEPT: an entry declaring no `depends_on` legitimately has no
  252|     dependencies (empty is meaningful here, same as the `states` block
  253|     elsewhere in this file) — not a masked required value.
  254|     """
  255|     ont = ontology or load_ontology()
  256|     base_inputs = list(ont.get("base_inputs") or [])
  257| 
  258|     depends_on: dict[str, list[str]] = {}
  259|     for _section, name, spec in _iter_entries(ont):
  260|         depends_on[name] = list(spec.get("depends_on") or [])
  261| 
  262|     nodes = set(depends_on) | set(base_inputs)
  263|     for deps in depends_on.values():
  264|         nodes |= set(deps)
  265| 
  266|     used_by: dict[str, list[str]] = {n: [] for n in nodes}
  267|     for name, deps in depends_on.items():
  268|         for d in deps:
  269|             used_by.setdefault(d, []).append(name)
  270| 
  271|     return {
  272|         "depends_on": depends_on,
  273|         "used_by": {k: sorted(v) for k, v in used_by.items()},
  274|         "nodes": sorted(nodes),
  275|         "base_inputs": base_inputs,
  276|     }

### features.registry:_iter_entries  (src/features/registry/__init__.py:46-56)
   46| def _iter_entries(ont: dict):
   47|     """Yield (section, name, spec) for every governed feature across the iterated sections.
   48| 
   49|     `rolling_indicators` (windowed ATR/RSI/EMA/... first-class since 2026-07-12) are iterated for
   50|     lineage + id/version/lifecycle governance, but are EXEMPT from the scalar-FORMULA_REGISTRY
   51|     impl-resolution in validate_registry (they carry `computation_class: rolling` and are computed by
   52|     the pipeline — no scalar callable exists; a SERIES-level parity probe binds them instead).
   53|     """
   54|     for section in _ITERATED_SECTIONS:
   55|         for name, spec in (ont.get(section) or {}).items():
   56|             yield section, name, spec

### features.registry:validate_semantic_registry  (src/features/registry/__init__.py:306-416)
  306| def validate_semantic_registry(ontology: dict | None = None) -> list[str]:
  307|     """
  308|     Enforce the Canonical Market Ontology Evolution Contract over the non-frozen semantic sections.
  309|     Returns a list of problems; empty list == contract satisfied.
  310| 
  311|     Checks (per node): every required field PRESENT (value may be UNKNOWN/[] — never fabricated);
  312|     id present + globally unique across ALL sections (FM-0NN and SEM-/UNK- ids); version is int;
  313|     semantic_category in vocabulary; knowledge_status in the ladder; evidence + origin non-empty
  314|     once knowledge_status is above UNKNOWN; canonical_unknowns nodes stay UNKNOWN/OBSERVED (they
  315|     graduate IN PLACE into a typed section, never duplicate); list fields are [] not null.
  316|     """
  317|     ont = ontology or load_ontology()
  318|     sr = (ont.get("spec_schema") or {}).get("semantic_registry") or {}
  319|     sections = tuple(sr.get("sections") or ())
  320|     ladder = tuple(sr.get("knowledge_status_ladder") or ())
  321|     categories = set(sr.get("semantic_category_vocabulary") or ())
  322|     required = tuple(sr.get("semantic_node_required_fields") or ())
  323|     epistemic_fields = tuple(sr.get("epistemic_fields") or ())
  324|     unknown = sr.get("unknown_token", "UNKNOWN")
  325| 
  326|     if not sections or not ladder or not categories or not required or not epistemic_fields:
  327|         return [
  328|             "spec_schema.semantic_registry: missing sections / knowledge_status_ladder / "
  329|             "semantic_category_vocabulary / semantic_node_required_fields / epistemic_fields "
  330|             "declaration"
  331|         ]
  332|     ladder_set = set(ladder)
  333| 
  334|     # Global id namespace: seed with the FROZEN FM ids so semantic ids can never collide with them.
  335|     seen_ids: dict[str, str] = {}
  336|     for _s, name, spec in _iter_entries(ont):
  337|         fid = spec.get("id")
  338|         if fid:
  339|             seen_ids[fid] = name
  340| 
  341|     problems: list[str] = []
  342|     for section in sections:
  343|         block = ont.get(section)
  344|         if block is None:
  345|             continue  # a declared section may be empty until seeded
  346|         if not isinstance(block, dict):
  347|             problems.append(f"semantic section {section!r}: must be a mapping (got {type(block).__name__})")
  348|             continue
  349|         for name, spec in block.items():
  350|             where = f"{section} '{name}'"
  351|             if not isinstance(spec, dict):
  352|                 problems.append(f"{where}: node must be a mapping")
  353|                 continue
  354| 
  355|             for field in required:
  356|                 if field not in spec:
  357|                     problems.append(
  358|                         f"{where}: missing required field {field!r} "
  359|                         f"(declare {unknown}/[] if undiscovered — never omit)"
  360|                     )
  361| 
  362|             fid = spec.get("id")
  363|             if not fid or fid == unknown:
  364|                 problems.append(f"{where}: id must be present and not {unknown}")
  365|             elif fid in seen_ids:
  366|                 problems.append(f"{where}: duplicate id {fid!r} (also {seen_ids[fid]!r})")
  367|             else:
  368|                 seen_ids[fid] = name
  369| 
  370|             if not isinstance(spec.get("version"), int):
  371|                 problems.append(f"{where}: version must be an int")
  372| 
  373|             cat = spec.get("semantic_category")
  374|             if cat not in categories:
  375|                 problems.append(f"{where}: semantic_category {cat!r} not in semantic_category_vocabulary")
  376| 
  377|             ks = spec.get("knowledge_status")
  378|             if ks not in ladder_set:
  379|                 problems.append(f"{where}: knowledge_status {ks!r} not in knowledge_status_ladder")
  380|             elif ks != "UNKNOWN":
  381|                 if _semantic_field_empty(spec.get("evidence"), unknown):
  382|                     problems.append(f"{where}: evidence must be non-empty once knowledge_status is above UNKNOWN")
  383|                 if _semantic_field_empty(spec.get("origin"), unknown):
  384|                     problems.append(f"{where}: origin must be non-empty once knowledge_status is above UNKNOWN")
  385| 
  386|             if section == "canonical_unknowns" and ks not in ("UNKNOWN", "OBSERVED"):
  387|                 problems.append(
  388|                     f"{where}: canonical_unknowns node must be UNKNOWN/OBSERVED — graduate its "
  389|                     "knowledge_status IN PLACE and move it into a typed section on refinement"
  390|                 )
  391| 
  392|             for lf in _SEMANTIC_LIST_FIELDS:
  393|                 if lf in spec and spec[lf] is None:
  394|                     problems.append(f"{where}: {lf} is null — use [] (absent-means-empty is a trap)")
  395| 
  396|             # Epistemic-block discipline: separate epistemic LEVELS so a hypothesis cannot become a
  397|             # "fact" by repetition. MANDATORY when knowledge_status == UNKNOWN; validated whenever
  398|             # present (any status). `observation` = the node's observed_behaviour; not re-checked.
  399|             epi = spec.get("epistemic")
  400|             if ks == "UNKNOWN" and not isinstance(epi, dict):
  401|                 problems.append(
  402|                     f"{where}: knowledge_status UNKNOWN requires an `epistemic` block "
  403|                     f"(known_invariants / unknown_mechanism / candidate_hypotheses / "
  404|                     f"resolution_metric / falsification_conditions)"
  405|                 )
  406|             elif isinstance(epi, dict):
  407|                 for ef in epistemic_fields:
  408|                     if ef not in epi:
  409|                         problems.append(
  410|                             f"{where}: epistemic.{ef} missing (declare {unknown}/[] if undiscovered)"
  411|                         )
  412|                 for lf in ("known_invariants", "candidate_hypotheses", "falsification_conditions"):
  413|                     if lf in epi and epi[lf] is None:
  414|                         problems.append(f"{where}: epistemic.{lf} is null — use []")
  415| 
  416|     return problems

### features.registry:_semantic_field_empty  (src/features/registry/__init__.py:289-297)
  289| def _semantic_field_empty(value, unknown_token: str) -> bool:
  290|     """A field counts as 'not filled in' when it is UNKNOWN, empty, or the UNKNOWN sentinel list."""
  291|     if value is None:
  292|         return True
  293|     if value == unknown_token or value == [unknown_token] or value == []:
  294|         return True
  295|     if isinstance(value, str) and not value.strip():
  296|         return True
  297|     return False
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.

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


============================== PACKET A-0196 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0196 (tier A) - root features.registry:validate_structural_profiles
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_structural_profiles -> _external_section_path -> load_structural_profiles -> _declared_ontology_ids -> validate_crt_threshold_refs [i] -> _load_market_crt_states
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### features.registry:validate_structural_profiles  (src/features/registry/__init__.py:479-562)
  479| def validate_structural_profiles(ontology: dict | None = None) -> list:
  480|     """Validate structure profiles against their own closed contract. [] == satisfied."""
  481|     ont = ontology if ontology is not None else load_ontology()
  482|     path = _external_section_path(ont, "structural_profiles")
  483|     if path is None:
  484|         return []                                # no pointer declared: nothing to validate
  485|     if not path.exists():
  486|         return [
  487|             f"external_sections.structural_profiles points at {path}, which does not exist "
  488|             "(fail-closed: a problem here, never an import-time raise)"
  489|         ]
  490| 
  491|     doc = load_structural_profiles(ont)
  492|     problems: list = []
  493|     if doc.get("schema") != "structure_profiles/v1":
  494|         problems.append(f"structure_profiles: unsupported schema {doc.get('schema')!r}")
  495| 
  496|     block = doc.get("structural_profiles")
  497|     if not isinstance(block, dict) or not block:
  498|         problems.append("structure_profiles: `structural_profiles` must be a non-empty mapping")
  499|         return problems
  500| 
  501|     known_ids = _declared_ontology_ids(ont)
  502|     seen: dict = {}
  503| 
  504|     for name, prof in block.items():
  505|         where = f"structural_profiles '{name}'"
  506|         if not isinstance(prof, dict):
  507|             problems.append(f"{where}: profile must be a mapping")
  508|             continue
  509| 
  510|         for key in _PROFILE_REQUIRED_KEYS:
  511|             if key not in prof:
  512|                 problems.append(f"{where}: missing required key {key!r}")
  513| 
  514|         pid = prof.get("id")
  515|         if not isinstance(pid, str) or not _PROFILE_ID_RE.match(pid or ""):
  516|             problems.append(f"{where}: id {pid!r} must match ^SPP-<digits>$")
  517|         elif pid in seen:
  518|             problems.append(f"{where}: duplicate id {pid!r} (also {seen[pid]!r})")
  519|         else:
  520|             seen[pid] = name
  521| 
  522|         if prof.get("status") not in _PROFILE_STATUSES:
  523|             problems.append(
  524|                 f"{where}: status {prof.get('status')!r} not in {list(_PROFILE_STATUSES)} "
  525|                 "(the semantic-node `status`, never an FM `lifecycle` token)"
  526|             )
  527| 
  528|         if not isinstance(prof.get("version"), int):
  529|             problems.append(f"{where}: version must be an int")
  530| 
  531|         for list_key in ("aliases", "evidence"):
  532|             if list_key in prof and not isinstance(prof[list_key], list):
  533|                 problems.append(f"{where}: {list_key} must be a list")
  534| 
  535|         walk = prof.get("walk")
  536|         if isinstance(walk, str) and walk != "UNKNOWN" and walk not in known_ids:
  537|             problems.append(f"{where}: walk {walk!r} is not a declared ontology id")
  538| 
  539|         for pred in (prof.get("predicates") or []):
  540|             if pred != "UNKNOWN" and pred not in known_ids:
  541|                 problems.append(f"{where}: predicate {pred!r} is not a declared ontology id")
  542| 
  543|         founding = prof.get("founding")
  544|         if not isinstance(founding, dict):
  545|             problems.append(f"{where}: founding must be a mapping")
  546|             continue
  547| 
  548|         fid = founding.get("identity")
  549|         if fid is None:
  550|             problems.append(f"{where}: founding.identity absent (declare UNKNOWN if none exists)")
  551|         elif fid != "UNKNOWN" and fid not in known_ids:
  552|             problems.append(f"{where}: founding.identity {fid!r} is not a declared ontology id")
  553| 
  554|         # thresholds are NAMES, never VALUES — a number here is a second source of truth
  555|         for tname, tval in (founding.get("threshold_refs") or {}).items():
  556|             if isinstance(tval, (int, float)) and not isinstance(tval, bool):
  557|                 problems.append(
  558|                     f"{where}: threshold_refs.{tname} is a VALUE ({tval!r}); a profile carries "
  559|                     "the NAME of a CRTConfig / production-JSON / MC-* field, never its value"
  560|                 )
  561| 
  562|     return problems

### features.registry:_external_section_path  (src/features/registry/__init__.py:443-449)
  443| def _external_section_path(ontology: dict, name: str):
  444|     """Absolute path for a declared external section, or None when the pointer is absent."""
  445|     sr = (ontology.get("spec_schema") or {}).get("semantic_registry") or {}
  446|     rel = (sr.get("external_sections") or {}).get(name)
  447|     if not rel:
  448|         return None
  449|     return (_Path(_ONTOLOGY_PATH).resolve().parents[2] / rel).resolve()

### features.registry:load_structural_profiles  (src/features/registry/__init__.py:452-462)
  452| def load_structural_profiles(ontology: dict | None = None) -> dict:
  453|     """Load the structure-profiles sibling. Returns {} when the pointer or file is absent.
  454| 
  455|     Reuses `load_ontology(path)` — already a generic, mtime-keyed YAML cache — so the sibling
  456|     gets its own independent cache entry with no new caching machinery.
  457|     """
  458|     ont = ontology if ontology is not None else load_ontology()
  459|     path = _external_section_path(ont, "structural_profiles")
  460|     if path is None or not path.exists():
  461|         return {}
  462|     return load_ontology(path)

### features.registry:_declared_ontology_ids  (src/features/registry/__init__.py:465-476)
  465| def _declared_ontology_ids(ont: dict) -> set:
  466|     """Every id a profile is allowed to reference (frozen + semantic sections)."""
  467|     ids = set()
  468|     for _sec, _name, spec in _iter_entries(ont):
  469|         if spec.get("id"):
  470|             ids.add(spec["id"])
  471|     sr = (ont.get("spec_schema") or {}).get("semantic_registry") or {}
  472|     for section in tuple(sr.get("sections") or ()):
  473|         for spec in (ont.get(section) or {}).values():
  474|             if isinstance(spec, dict) and spec.get("id"):
  475|                 ids.add(spec["id"])
  476|     return ids

### features.registry:validate_crt_threshold_refs  (src/features/registry/__init__.py:607-702)
  607| def validate_crt_threshold_refs(
  608|     doc: dict | None = None, *, repo_root: _Path | None = None
  609| ) -> list[str]:
  610|     """Validate market_crt_states.yaml's `threshold_refs` block against its own closed contract.
  611| 
  612|     [] == satisfied. Checks:
  613|       1. every `thresholds` key (including `lifecycle.<subkey>`, dot-qualified) has EXACTLY one
  614|          `threshold_refs.refs` entry -- no silent gap, no orphaned ref for a retired key;
  615|       2. every entry's `kind` is one of the declared values;
  616|       3. every entry naming a `ref` under kind crtconfig_duplicate / crtconfig_duplicate_dead
  617|          / crtconfig_read names a REAL CRTConfig field (cross-checked against
  618|          config_layer.crt_config_completeness.all_crtconfig_fields(), not hand-maintained twice);
  619|       3b. a crtconfig_read key is absent from `thresholds:` (the literal must not come back);
  620|       4. no `resolver_only` / `dead_unconsumed` entry carries a non-null `ref` (that would be a
  621|          fabricated reference to nothing);
  622|       5. `crtconfig_duplicate` / `crtconfig_duplicate_dead` / `name_alias_documented` entries
  623|          carry a non-null `ref`.
  624| 
  625|     Does NOT validate that `consumed` matches actual resolver source code — that is a source-code
  626|     fact re-verified by hand when the resolver changes, not mechanically derivable from this
  627|     validator without parsing crt_state_resolver.py itself (out of scope here).
  628|     """
  629|     d = doc if doc is not None else _load_market_crt_states(repo_root)
  630|     problems: list[str] = []
  631| 
  632|     # EPIC-84 KEPT: this validator's whole job is checking a YAML doc that may
  633|     # genuinely be incomplete — safe navigation here, not a production default.
  634|     thresholds = d.get("thresholds") or {}
  635|     scalar_keys = {k for k in thresholds if k != "lifecycle"}
  636|     lifecycle_keys = {f"lifecycle.{k}" for k in (thresholds.get("lifecycle") or {})}
  637|     expected_keys = scalar_keys | lifecycle_keys
  638| 
  639|     tr = d.get("threshold_refs")
  640|     if not isinstance(tr, dict):
  641|         return ["threshold_refs: section absent or not a mapping"]
  642|     refs = tr.get("refs")
  643|     if not isinstance(refs, dict) or not refs:
  644|         return ["threshold_refs.refs: must be a non-empty mapping"]
  645| 
  646|     declared_keys = set(refs)
  647|     missing = expected_keys - declared_keys
  648|     orphaned = declared_keys - expected_keys
  649|     if missing:
  650|         problems.append(f"threshold_refs.refs: missing entries for {sorted(missing)}")
  651|     if orphaned:
  652|         bad_orphans = []
  653|         for name in sorted(orphaned):
  654|             entry = refs.get(name)
  655|             kind = entry.get("kind") if isinstance(entry, dict) else None
  656|             if kind != "crtconfig_read":
  657|                 bad_orphans.append(name)
  658|         if bad_orphans:
  659|             problems.append(
  660|                 f"threshold_refs.refs: entries for keys not in thresholds: {bad_orphans} "
  661|                 "(a threshold was renamed/retired without updating this section)"
  662|             )
  663| 
  664|     try:
  665|         from config_layer.crt_config_completeness import all_crtconfig_fields
  666|         crt_fields = all_crtconfig_fields()
  667|     except ImportError:
  668|         crt_fields = None  # src not importable in this context — skip ref-name cross-check
  669| 
  670|     for name, entry in refs.items():
  671|         where = f"threshold_refs.refs[{name!r}]"
  672|         if not isinstance(entry, dict):
  673|             problems.append(f"{where}: entry must be a mapping")
  674|             continue
  675|         kind = entry.get("kind")
  676|         if kind not in _VALID_THRESHOLD_REF_KINDS:
  677|             problems.append(f"{where}: kind {kind!r} not one of {sorted(_VALID_THRESHOLD_REF_KINDS)}")
  678|             continue
  679|         ref = entry.get("ref")
  680|         if kind in ("resolver_only", "dead_unconsumed"):
  681|             if ref is not None:
  682|                 problems.append(f"{where}: kind={kind} must not carry a ref, got {ref!r}")
  683|         else:
  684|             if not ref:
  685|                 problems.append(f"{where}: kind={kind} requires a non-null ref")
  686|             elif (
  687|                 kind in ("crtconfig_duplicate", "crtconfig_duplicate_dead", "crtconfig_read")
  688|                 and crt_fields is not None
  689|             ):
  690|                 if ref not in crt_fields:
  691|                     problems.append(
  692|                         f"{where}: ref {ref!r} is not a real CRTConfig field name "
  693|                         "(fabricated or renamed reference)"
  694|                     )
  695|             if kind == "crtconfig_read" and name in expected_keys:
  696|                 problems.append(
  697|                     f"{where}: kind=crtconfig_read must be absent from thresholds"
  698|                 )
  699|         if "consumed" not in entry or not isinstance(entry.get("consumed"), bool):
  700|             problems.append(f"{where}: consumed must be present and a bool")
  701| 
  702|     return problems

### features.registry:_load_market_crt_states  (src/features/registry/__init__.py:596-604)
  596| def _load_market_crt_states(repo_root: _Path | None = None) -> dict:
  597|     root = repo_root if repo_root is not None else _DEFAULT_REPO_ROOT
  598|     path = root / _CRT_STATES_YAML_PATH
  599|     import io as _io
  600|     import yaml as _yaml
  601|     # market_crt_states.yaml contains non-ASCII bytes that break cp1252 (Windows default) --
  602|     # force utf-8. Hit repeatedly elsewhere this session; documented here too.
  603|     with _io.open(path, encoding="utf-8") as fh:
  604|         return _yaml.safe_load(fh)
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- features.registry:_iter_entries  src/features/registry/__init__.py:46  `def _iter_entries(ont: dict):`  - Yield (section, name, spec) for every governed feature across the iterated sections.
- config_layer.crt_config_completeness:all_crtconfig_fields  src/config_layer/crt_config_completeness.py:94  `def all_crtconfig_fields() -> FrozenSet[str]:`  - Every field CRTConfig declares (53 as of schema authored 2026-08-31).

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


============================== PACKET A-0197 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0197 (tier A) - root features.registry.derived_registry:compute_derived
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute_derived
- Called from: scripts.analysis.feature_trace_report:_cross_check
KNOWN (already recorded - do NOT re-report these):
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### features.registry.derived_registry:compute_derived  (src/features/registry/derived_registry.py:84-101)
   84| def compute_derived(name: str, ontology: dict | None = None, **inputs) -> float:
   85|     """
   86|     Compute a declared derived metric by name via the registry (NO eval).
   87| 
   88|     `inputs` are matched to the impl's signature by parameter name. For a variadic impl
   89|     (e.g. liquidity_distance(close, atr, *levels)) pass the tail as `levels=[...]`.
   90|     """
   91|     ont = ontology or load_ontology()
   92|     entry = ont["derived_metrics"][name]
   93|     fn = DERIVED[entry["impl"]]
   94|     sig = inspect.signature(fn)
   95|     has_var = any(p.kind == p.VAR_POSITIONAL for p in sig.parameters.values())
   96|     if has_var:
   97|         fixed = [inputs[p.name] for p in sig.parameters.values()
   98|                  if p.kind == p.POSITIONAL_OR_KEYWORD and p.name in inputs]
   99|         return fn(*fixed, *inputs.get("levels", []))
  100|     kwargs = {p: inputs[p] for p in sig.parameters if p in inputs}
  101|     return fn(**kwargs)
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.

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


============================== PACKET A-0198 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0198 (tier A) - root features.registry.predicate_registry:evaluate_predicate
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): evaluate_predicate -> _get_node -> _walk -> _resolve_leaf -> _cmp
- Called from: features.registry.predicate_registry:validate_predicate_definitions

CODE (only these functions are under review; STUBS are context only)
### features.registry.predicate_registry:evaluate_predicate  (src/features/registry/predicate_registry.py:150-225)
  150| def evaluate_predicate(
  151|     semantic_id: str,
  152|     inputs: Mapping[str, Any],
  153|     *,
  154|     ontology: dict | None = None,
  155| ) -> dict:
  156|     """Evaluate a declared predicate's `definition` against `inputs`.
  157| 
  158|     Returns `{"hit": bool, "clauses": {...}, **emitted}`. Fail-closed on every malformed or
  159|     out-of-vocabulary construct; never returns a default on error.
  160| 
  161|     EPIC-84 KEPT (every `.get(key, default)`/`or {}` below): each one either
  162|     feeds a value that's immediately validated when actually consumed (an
  163|     out-of-vocabulary token still raises), or legitimately degrades to a
  164|     closed/null result (hit=False when no "hit" criterion is declared,
  165|     select_enum/select_input fields staying None when the winning clause has
  166|     no mapped entry) — never a substituted decision value. Ontology-wide
  167|     completeness (e.g. definition.inputs non-empty) is validate_predicate_
  168|     definitions()'s concern, checked once at CI-time, not re-derived here.
  169|     """
  170|     name, spec = _get_node(semantic_id, ontology)
  171|     definition = spec.get("definition")
  172|     if not definition:
  173|         raise PredicateDefinitionError(
  174|             f"{semantic_id} ({name}) has no `definition` block — it may be intentionally "
  175|             "deferred (see spec_schema.semantic_registry.definition_deferred), in which case it "
  176|             "cannot be evaluated"
  177|         )
  178|     if definition.get("schema") != _DEFINITION_SCHEMA:
  179|         raise PredicateDefinitionError(
  180|             f"{semantic_id}: unsupported definition schema {definition.get('schema')!r}"
  181|         )
  182| 
  183|     declared = list(definition.get("inputs") or ())
  184|     missing = [i for i in declared if i not in inputs]
  185|     if missing:
  186|         raise PredicateDefinitionError(f"{semantic_id}: missing declared input(s) {missing}")
  187|     scoped = {k: inputs[k] for k in declared}          # undeclared extras are NOT visible
  188| 
  189|     clauses: dict[str, bool] = {}
  190|     for clause_name, tree in (definition.get("clauses") or {}).items():
  191|         clauses[clause_name] = bool(_walk(tree, scoped, clauses))
  192| 
  193|     emit = definition.get("emit") or {}
  194|     if emit.get("schema") != _EMIT_SCHEMA:
  195|         raise PredicateDefinitionError(f"{semantic_id}: unsupported emit schema {emit.get('schema')!r}")
  196|     for key in emit:
  197|         if key != "schema" and key not in EMIT_OPS:
  198|             raise PredicateDefinitionError(
  199|                 f"{semantic_id}: unknown emit op {key!r} (closed set {sorted(EMIT_OPS)})"
  200|             )
  201| 
  202|     out: dict[str, Any] = {}
  203|     hit = bool(_walk(emit["hit"], scoped, clauses)) if "hit" in emit else False
  204|     out["hit"] = hit
  205|     out["clauses"] = dict(clauses)
  206| 
  207|     winner = next((c for c, v in clauses.items() if v), None) if hit else None
  208| 
  209|     for field, mapping in (emit.get("select_enum") or {}).items():
  210|         token = mapping.get(winner) if winner else None
  211|         if token is not None and token not in ENUM_TOKENS_V1:
  212|             raise PredicateDefinitionError(
  213|                 f"{semantic_id}: enum token {token!r} not in v1 set {sorted(ENUM_TOKENS_V1)}"
  214|             )
  215|         out[field] = token
  216| 
  217|     for field, mapping in (emit.get("select_input") or {}).items():
  218|         src = mapping.get(winner) if winner else None
  219|         if src is not None and src not in declared:
  220|             raise PredicateDefinitionError(
  221|                 f"{semantic_id}: select_input {field!r} names {src!r}, not a declared input"
  222|             )
  223|         out[field] = scoped[src] if src is not None else None
  224| 
  225|     return out

### features.registry.predicate_registry:_get_node  (src/features/registry/predicate_registry.py:140-147)
  140| def _get_node(semantic_id: str, ontology: dict | None) -> tuple[str, dict]:
  141|     ont = ontology if ontology is not None else load_ontology()
  142|     for name, spec in (ont.get(_SECTION) or {}).items():
  143|         if spec.get("id") == semantic_id:
  144|             return name, spec
  145|     raise PredicateDefinitionError(
  146|         f"{semantic_id!r} is not a declared {_SECTION} node — do not invent semantic ids"
  147|     )

### features.registry.predicate_registry:_walk  (src/features/registry/predicate_registry.py:99-137)
   99| def _walk(node: Any, inputs: Mapping[str, Any], clauses: Mapping[str, bool]) -> Any:
  100|     """Generic recursive evaluation. No per-predicate knowledge lives here."""
  101|     if isinstance(node, str):
  102|         return _resolve_leaf(node, inputs, clauses)
  103|     if not isinstance(node, dict):
  104|         raise PredicateDefinitionError(
  105|             f"definition node must be a mapping or a name, got {type(node).__name__}"
  106|         )
  107| 
  108|     op = node.get("op")
  109|     if op not in OPERATORS:
  110|         raise PredicateDefinitionError(
  111|             f"operator {op!r} is not in the closed v1 set {sorted(OPERATORS)} — "
  112|             "widening the vocabulary is a schema version bump, not an edit"
  113|         )
  114| 
  115|     if op in _COMPARISONS:
  116|         for side in ("left", "right"):
  117|             if side not in node:
  118|                 raise PredicateDefinitionError(f"comparison {op!r} missing {side!r}")
  119|         left = _resolve_leaf(node["left"], inputs, clauses) if isinstance(node["left"], str) else None
  120|         right = _resolve_leaf(node["right"], inputs, clauses) if isinstance(node["right"], str) else None
  121|         if left is None or right is None:
  122|             raise PredicateDefinitionError(
  123|                 f"comparison {op!r} operands must be NAMED INPUTS (v1 forbids literals and "
  124|                 "nested arithmetic)"
  125|             )
  126|         return _cmp(op, left, right)
  127| 
  128|     if op == "not":
  129|         if "arg" not in node:
  130|             raise PredicateDefinitionError("'not' requires 'arg'")
  131|         return not _walk(node["arg"], inputs, clauses)
  132| 
  133|     args = node.get("args")
  134|     if not isinstance(args, list) or not args:
  135|         raise PredicateDefinitionError(f"{op!r} requires a non-empty 'args' list")
  136|     results = [bool(_walk(a, inputs, clauses)) for a in args]
  137|     return all(results) if op == "and" else any(results)

### features.registry.predicate_registry:_resolve_leaf  (src/features/registry/predicate_registry.py:87-96)
   87| def _resolve_leaf(name: str, inputs: Mapping[str, Any], clauses: Mapping[str, bool]) -> Any:
   88|     """A bare string is a clause result first, then a declared input. Nothing else."""
   89|     if name in clauses:
   90|         return clauses[name]
   91|     if name in inputs:
   92|         return inputs[name]
   93|     raise PredicateDefinitionError(
   94|         f"name {name!r} is neither an evaluated clause nor a declared input "
   95|         f"(clauses={sorted(clauses)}, inputs={sorted(inputs)})"
   96|     )

### features.registry.predicate_registry:_cmp  (src/features/registry/predicate_registry.py:71-84)
   71| def _cmp(op: str, left: Any, right: Any) -> bool:
   72|     if op == "gt":
   73|         return left > right
   74|     if op == "lt":
   75|         return left < right
   76|     if op == "ge":
   77|         return left >= right
   78|     if op == "le":
   79|         return left <= right
   80|     if op == "eq":
   81|         return left == right
   82|     if op == "ne":
   83|         return left != right
   84|     raise PredicateDefinitionError(f"unknown comparison {op!r}")   # pragma: no cover
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.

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


============================== PACKET A-0199 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0199 (tier A) - root features.registry.predicate_registry:validate_predicate_definitions
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_predicate_definitions
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.registry.predicate_registry:validate_predicate_definitions  (src/features/registry/predicate_registry.py:228-302)
  228| def validate_predicate_definitions(ontology: dict | None = None) -> list[str]:
  229|     """Static validation of every `definition` block. Returns problems; [] == contract satisfied.
  230| 
  231|     EPIC-84 KEPT (every `.get(key, default)` below): this is a VALIDATOR —
  232|     every safe-navigation default is immediately followed by an explicit
  233|     `problems.append(...)` completeness check, same pattern as
  234|     features.registry.validate_registry. `spec.get("id", name)` at the top
  235|     is a legitimate identity fallback (the dict key itself), not a masked
  236|     required value.
  237|     """
  238|     ont = ontology if ontology is not None else load_ontology()
  239|     sr = (ont.get("spec_schema") or {}).get("semantic_registry") or {}
  240|     deferred = dict(sr.get("definition_deferred") or {})
  241|     problems: list[str] = []
  242| 
  243|     for name, spec in (ont.get(_SECTION) or {}).items():
  244|         sid = spec.get("id", name)
  245|         definition = spec.get("definition")
  246|         if not definition:
  247|             if sid not in deferred:
  248|                 problems.append(
  249|                     f"{sid} ({name}): no `definition` and not listed in "
  250|                     "spec_schema.semantic_registry.definition_deferred"
  251|                 )
  252|             continue
  253|         if sid in deferred:
  254|             problems.append(f"{sid}: has a `definition` but is still listed as deferred — remove it")
  255| 
  256|         if definition.get("schema") != _DEFINITION_SCHEMA:
  257|             problems.append(f"{sid}: definition.schema must be {_DEFINITION_SCHEMA}")
  258|         declared = list(definition.get("inputs") or ())
  259|         if not declared:
  260|             problems.append(f"{sid}: definition.inputs is empty")
  261|         for bad in sorted(set(declared) & ILLEGAL_INPUT_NAMES):
  262|             problems.append(
  263|                 f"{sid}: input {bad!r} is a HOW-policy threshold — magnitude gates are applied by "
  264|                 "the caller and must never be part of a predicate's meaning"
  265|             )
  266| 
  267|         clauses = definition.get("clauses") or {}
  268|         if not clauses:
  269|             problems.append(f"{sid}: definition.clauses is empty")
  270| 
  271|         seen: dict[str, bool] = {}
  272|         for cname, tree in clauses.items():
  273|             try:
  274|                 _walk(tree, {k: 0.0 for k in declared}, seen)
  275|                 seen[cname] = True
  276|             except PredicateDefinitionError as exc:
  277|                 problems.append(f"{sid}.clauses.{cname}: {exc}")
  278| 
  279|         emit = definition.get("emit") or {}
  280|         if emit.get("schema") != _EMIT_SCHEMA:
  281|             problems.append(f"{sid}: emit.schema must be {_EMIT_SCHEMA}")
  282|         for key in emit:
  283|             if key != "schema" and key not in EMIT_OPS:
  284|                 problems.append(f"{sid}: unknown emit op {key!r}")
  285|         for field, mapping in (emit.get("select_enum") or {}).items():
  286|             for clause, token in (mapping or {}).items():
  287|                 if clause not in clauses:
  288|                     problems.append(f"{sid}: select_enum.{field} names unknown clause {clause!r}")
  289|                 if token not in ENUM_TOKENS_V1:
  290|                     problems.append(f"{sid}: select_enum.{field} token {token!r} not in v1 set")
  291|         for field, mapping in (emit.get("select_input") or {}).items():
  292|             for clause, src in (mapping or {}).items():
  293|                 if clause not in clauses:
  294|                     problems.append(f"{sid}: select_input.{field} names unknown clause {clause!r}")
  295|                 if src not in declared:
  296|                     problems.append(f"{sid}: select_input.{field} source {src!r} is not an input")
  297| 
  298|     for sid in deferred:
  299|         if not any(spec.get("id") == sid for spec in (ont.get(_SECTION) or {}).values()):
  300|             problems.append(f"definition_deferred names {sid!r}, which is not a declared node")
  301| 
  302|     return problems
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- features.registry.predicate_registry:_walk  src/features/registry/predicate_registry.py:99  `def _walk(node: Any, inputs: Mapping[str, Any], clauses: Mapping[str, bool]) -> Any:`  - Generic recursive evaluation. No per-predicate knowledge lives here.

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


============================== PACKET A-0200 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0200 (tier A) - root features.registry.review_ledger:atlas_submitted_cells
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): atlas_submitted_cells -> extract_atlas_reviews -> _json_after -> atlas_adjudication_payload [i] -> atlas_embedded_adjudication [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.registry.review_ledger:extract_atlas_reviews  (src/features/registry/review_ledger.py:50-81)
   50| def extract_atlas_reviews(path: Path | None = None) -> dict:
   51|     """Return {"formulas": [...], "rounds": {n: [review, ...]}} exactly as the atlas stores them.
   52| 
   53|     Each review is {"reviewer", "entries": {fm_id: {"name", "formula"?, ...}}, ...source fields}.
   54|     Round 1 carries names only (the atlas records formula_submissions NOT_RECORDED)."""
   55|     lines = (path or ATLAS_PATH).read_text(encoding="utf-8").split("\n")
   56|     by_prefix = {}
   57|     for ln in lines:
   58|         for p in ("const geminiByFm=", "const chatgptByFm=", "const grokByFm=", "const deepseekByFm=",
   59|                   "archive.reviews.push(", "const round3=", "const round4="):
   60|             if ln.startswith(p):
   61|                 by_prefix[p] = ln
   62|         if ln.startswith('<script id="fm-review-round-2"'):
   63|             by_prefix["round2"] = re.sub(r"^<script[^>]*>", "", ln).replace("</script>", "")
   64|     missing = [p for p in ("const geminiByFm=", "archive.reviews.push(", "const round3=",
   65|                            "const round4=", "round2") if p not in by_prefix]
   66|     if missing:
   67|         raise ValueError(f"atlas layout changed; review blocks not found: {missing}")
   68|     r2 = json.loads(by_prefix["round2"])
   69|     push = "archive.reviews.push("
   70|     r2_reviews = list(r2["reviews"]) + [_json_after(by_prefix[push], push)]
   71|     r1 = []
   72|     for reviewer, var in _ROUND1_MAPS:
   73|         m = _json_after(by_prefix[f"const {var}="], f"const {var}=")
   74|         r1.append({"reviewer": reviewer, "entries": {k: {"name": v} for k, v in m.items()}})
   75|     r3 = _json_after(by_prefix["const round3="], "const round3=")
   76|     r4 = _json_after(by_prefix["const round4="], "const round4=")
   77|     return {"formulas": r2["formulas"], "round2_meta": {k: v for k, v in r2.items() if k not in
   78|                                                         ("formulas", "reviews")},
   79|             "rounds": {1: r1, 2: r2_reviews, 3: r3["reviews"], 4: r4["reviews"]},
   80|             "round_meta": {3: {k: v for k, v in r3.items() if k != "reviews"},
   81|                            4: {k: v for k, v in r4.items() if k != "reviews"}}}

### features.registry.review_ledger:atlas_adjudication_payload  (src/features/registry/review_ledger.py:91-114)
   91| def atlas_adjudication_payload(ledger: dict) -> dict:
   92|     """The compact adjudication view the atlas embeds as `<script id="fm-review-adjudication">`.
   93| 
   94|     cells["<round>|<reviewer>|<fm_id>"] = [semantic, bound_id, blocker_index | None]"""
   95|     blockers: list[str] = []
   96|     index: dict[str, int] = {}
   97| 
   98|     def bix(text):
   99|         if not text:
  100|             return None
  101|         if text not in index:
  102|             index[text] = len(blockers)
  103|             blockers.append(text)
  104|         return index[text]
  105| 
  106|     cells = {}
  107|     counts: dict[str, int] = {}
  108|     for r in ledger["records"]:
  109|         counts[r["semantic"]] = counts.get(r["semantic"], 0) + 1
  110|         cells[f"{r['round']}|{r['reviewer']}|{r['fm_id']}"] = [
  111|             r["semantic"], r.get("bound_id"), bix(r.get("blocker") or r.get("rationale"))]
  112|     return {"source": "configs/formulas/fm_review_ledger.yaml", "adjudicated": ledger.get("adjudicated"),
  113|             "counts": counts, "blockers": blockers, "cells": cells,
  114|             "unkeyed": [[u["id"], u["text"], u["blocker"]] for u in ledger.get("unkeyed") or []]}
TRIVIAL (omitted, <= 4 lines): atlas_submitted_cells, _json_after, atlas_embedded_adjudication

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

