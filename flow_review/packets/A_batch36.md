
============================== PACKET A-0207 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0207 (tier A) - root features.semantic_equivalence:main
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): check_vector -> check_consumer -> _index_contract -> _result -> _evidence_is_source -> _normalize_implementation -> _compare_fields -> _transformation_resolves
- Called from: features.semantic_equivalence:audit, features.semantic_equivalence:change_impact, features.semantic_equivalence:evaluate_artifact_binding, features.semantic_equivalence:require_training_feature_contract

CODE (only these functions are under review; STUBS are context only)
### features.semantic_equivalence:check_vector  (src/features/semantic_equivalence.py:503-544)
  503| def check_vector(
  504|     order: Sequence[str],
  505|     *,
  506|     contract: Optional[Mapping] = None,
  507|     implementations: Optional[Mapping[str, Mapping]] = None,
  508|     evidence: Optional[Sequence[Mapping]] = None,
  509| ) -> dict:
  510|     """Width or order equality is not semantic compatibility."""
  511|     contract = contract or build_contract()
  512|     prefix = list(contract["schema_prefix_order"])
  513|     order = list(order)
  514|     if len(order) != len(prefix) or order != prefix:
  515|         return {
  516|             "status": "DRIFT",
  517|             "reason": "vector order or dimension differs from the frozen 35-feature prefix",
  518|             "expected_dim": len(prefix),
  519|             "got_dim": len(order),
  520|             "expected_order": prefix,
  521|             "got_order": order,
  522|         }
  523|     if not implementations:
  524|         return {
  525|             "status": "UNVERIFIED",
  526|             "reason": "prefix order matches; dimension equality does not establish semantic compatibility",
  527|             "expected_dim": len(prefix),
  528|             "got_dim": len(order),
  529|         }
  530|     per_slot = []
  531|     for name in prefix:
  532|         item = check_consumer(
  533|             name,
  534|             contract=contract,
  535|             implementation=(implementations or {}).get(name),
  536|             evidence=evidence,
  537|         )
  538|         per_slot.append(item)
  539|     return {
  540|         "status": _aggregate_status(item["status"] for item in per_slot),
  541|         "slots": per_slot,
  542|         "expected_dim": len(prefix),
  543|         "got_dim": len(order),
  544|     }

### features.semantic_equivalence:check_consumer  (src/features/semantic_equivalence.py:378-479)
  378| def check_consumer(
  379|     surface_name: str,
  380|     *,
  381|     contract: Optional[Mapping] = None,
  382|     implementation: Optional[Mapping] = None,
  383|     evidence: Optional[Sequence[Mapping]] = None,
  384|     concept_id: Optional[str] = None,
  385|     transformation: Optional[Mapping] = None,
  386| ) -> dict:
  387|     """Return exactly one conformance status for one consumer or producer claim."""
  388|     contract = contract or build_contract()
  389|     index = _index_contract(contract)
  390|     aliases = contract.get("aliases_are_not_equivalence") or _READ_ALIASES
  391|     alias_target = aliases.get(surface_name)
  392|     named = index["by_name"].get(surface_name)
  393|     target = None
  394|     alias_used = False
  395| 
  396|     if concept_id:
  397|         declared = index["by_id"].get(concept_id)
  398|         if declared is None:
  399|             return _result("UNMAPPED", surface_name, concept_id, "declared concept_id is not in the contract")
  400|         if named and named.get("concept_id") not in (UNMAPPED, AMBIGUOUS_TOKEN, concept_id):
  401|             return _result(
  402|                 "AMBIGUOUS",
  403|                 surface_name,
  404|                 concept_id,
  405|                 f"surface {surface_name} binds to {named.get('concept_id')} but the claim declares {concept_id}",
  406|             )
  407|         target = declared
  408|     elif named is not None:
  409|         if named.get("binding") == "AMBIGUOUS" or named.get("concept_id") == AMBIGUOUS_TOKEN:
  410|             return _result(
  411|                 "AMBIGUOUS",
  412|                 surface_name,
  413|                 AMBIGUOUS_TOKEN,
  414|                 f"slot {surface_name} has multiple ontology claimants",
  415|                 extra={"claimants": named.get("claimants")},
  416|             )
  417|         if named.get("concept_id") == UNMAPPED:
  418|             return _result("UNMAPPED", surface_name, UNMAPPED, f"no ontology concept for {surface_name}")
  419|         target = named
  420|     elif alias_target:
  421|         alias_used = True
  422|         target = index["by_name"].get(alias_target)
  423|         if target is None or target.get("concept_id") in (UNMAPPED, AMBIGUOUS_TOKEN):
  424|             return _result(
  425|                 "UNMAPPED",
  426|                 surface_name,
  427|                 UNMAPPED,
  428|                 f"alias {surface_name}->{alias_target} has no contracted target",
  429|                 extra={"alias_used": True, "alias_is_not_proof": True},
  430|             )
  431|     else:
  432|         return _result("UNMAPPED", surface_name, UNMAPPED, f"{surface_name} is not a contracted slot")
  433| 
  434|     if not _evidence_is_source(evidence):
  435|         return _result(
  436|             "UNVERIFIED",
  437|             surface_name,
  438|             target.get("concept_id"),
  439|             "no source evidence; name, width, manifest row, or alias is not equivalence",
  440|             extra={"alias_used": alias_used, "alias_is_not_proof": True},
  441|         )
  442| 
  443|     if not implementation:
  444|         return _result(
  445|             "UNVERIFIED",
  446|             surface_name,
  447|             target.get("concept_id"),
  448|             "source cited but no implementation fields were declared",
  449|             extra={"alias_used": alias_used, "alias_is_not_proof": True},
  450|         )
  451| 
  452|     normalized = _normalize_implementation(implementation)
  453|     status = _compare_fields(target, normalized)
  454|     resolved_by = None
  455|     transformed = _transformation_resolves(transformation, target)
  456|     if transformed == "MATCH":
  457|         status = "MATCH"
  458|         resolved_by = transformation.get("transformation_id")
  459|     elif alias_used and status not in ("DRIFT", "AMBIGUOUS"):
  460|         # An alias is not proof. A concrete mismatch stays DRIFT. A copied
  461|         # definition, including one that is still UNMAPPED, stays UNVERIFIED
  462|         # until a reviewed transformation's output equals the target.
  463|         status = "UNVERIFIED"
  464| 
  465|     return _result(
  466|         status,
  467|         surface_name,
  468|         target.get("concept_id"),
  469|         "field comparison against the contracted definition",
  470|         extra={
  471|             "alias_used": alias_used,
  472|             "alias_is_not_proof": True,
  473|             "resolved_by": resolved_by,
  474|             "definition_hash": target.get("definition_hash"),
  475|             "implementation_hash": feature_definition_hash(
  476|                 {"concept_id": target.get("concept_id"), **normalized}
  477|             ),
  478|         },
  479|     )

### features.semantic_equivalence:_index_contract  (src/features/semantic_equivalence.py:297-309)
  297| def _index_contract(contract: Mapping) -> dict:
  298|     by_name = {}
  299|     by_id = {}
  300|     for feature in contract["features"]:
  301|         by_name[feature["slot_name"]] = feature
  302|         concept_id = feature.get("concept_id")
  303|         if isinstance(concept_id, str) and concept_id not in (UNMAPPED, AMBIGUOUS_TOKEN):
  304|             by_id[concept_id] = feature
  305|     for feature in contract.get("adjacent_concepts") or []:
  306|         concept_id = feature.get("concept_id")
  307|         if isinstance(concept_id, str) and concept_id not in by_id:
  308|             by_id[concept_id] = feature
  309|     return {"by_name": by_name, "by_id": by_id}

### features.semantic_equivalence:_result  (src/features/semantic_equivalence.py:547-558)
  547| def _result(status: str, surface_name: str, concept_id: Any, reason: str, extra: Optional[dict] = None) -> dict:
  548|     if status not in STATUSES:
  549|         raise RuntimeError(f"checker produced {status!r}")
  550|     out = {
  551|         "status": status,
  552|         "surface_name": surface_name,
  553|         "concept_id": concept_id,
  554|         "reason": reason,
  555|     }
  556|     if extra:
  557|         out.update(extra)
  558|     return out

### features.semantic_equivalence:_normalize_implementation  (src/features/semantic_equivalence.py:318-331)
  318| def _normalize_implementation(implementation: Optional[Mapping]) -> dict:
  319|     base = _blank_behavior()
  320|     if not implementation:
  321|         return base
  322|     for field in BEHAVIOR_FIELDS:
  323|         if field not in implementation or implementation[field] in (None, ""):
  324|             continue
  325|         value = implementation[field]
  326|         if field == "formula" and isinstance(value, str):
  327|             value = _norm_text(value)
  328|         if field == "source_inputs":
  329|             value = _as_inputs(value)
  330|         base[field] = value
  331|     return base

### features.semantic_equivalence:_compare_fields  (src/features/semantic_equivalence.py:334-358)
  334| def _compare_fields(canonical: Mapping, implementation: Mapping) -> str:
  335|     """One status for a field-by-field comparison. DRIFT outranks gaps."""
  336|     saw_unmapped = False
  337|     saw_unverified = False
  338|     for field in BEHAVIOR_FIELDS:
  339|         left = canonical.get(field, UNMAPPED)
  340|         right = implementation.get(field, UNMAPPED)
  341|         if left == AMBIGUOUS_TOKEN or right == AMBIGUOUS_TOKEN:
  342|             return "AMBIGUOUS"
  343|         if left == UNMAPPED and right == UNMAPPED:
  344|             saw_unmapped = True
  345|             continue
  346|         if left == UNMAPPED and right != UNMAPPED:
  347|             saw_unmapped = True
  348|             continue
  349|         if left != UNMAPPED and right == UNMAPPED:
  350|             saw_unverified = True
  351|             continue
  352|         if left != right:
  353|             return "DRIFT"
  354|     if saw_unverified:
  355|         return "UNVERIFIED"
  356|     if saw_unmapped:
  357|         return "UNMAPPED"
  358|     return "MATCH"

### features.semantic_equivalence:_transformation_resolves  (src/features/semantic_equivalence.py:361-375)
  361| def _transformation_resolves(transformation: Optional[Mapping], canonical: Mapping) -> Optional[str]:
  362|     """A reviewed, versioned transformation may resolve a difference.
  363| 
  364|     An alias string is not a transformation. An unreviewed block is ignored.
  365|     """
  366|     if not transformation:
  367|         return None
  368|     if transformation.get("reviewed") is not True:
  369|         return None
  370|     if not transformation.get("transformation_id") or not transformation.get("version"):
  371|         return None
  372|     output = transformation.get("output")
  373|     if not isinstance(output, Mapping):
  374|         return "DRIFT"
  375|     return _compare_fields(canonical, _normalize_implementation(output))
STUBS (callees outside this flow - signature + first docstring line only)
- features.semantic_equivalence:build_contract  src/features/semantic_equivalence.py:182  `def build_contract() -> dict:`  - Build the versioned contract from the ontology. Does not invent formulas.
- features.semantic_equivalence:_aggregate_status  src/features/semantic_equivalence.py:493  `def _aggregate_status(statuses: Sequence[str]) -> str:`
- features.semantic_equivalence:feature_definition_hash  src/features/semantic_equivalence.py:174  `def feature_definition_hash(definition: Mapping) -> str:`  - Hash behavior fields and concept_id. Names and sibling order are excluded.
- features.semantic_equivalence:_blank_behavior  src/features/semantic_equivalence.py:152  `def _blank_behavior() -> dict:`
- features.semantic_equivalence:_norm_text  src/features/semantic_equivalence.py:92  `def _norm_text(value: Any) -> Any:`
- features.semantic_equivalence:_as_inputs  src/features/semantic_equivalence.py:98  `def _as_inputs(value: Any) -> Any:`
TRIVIAL (omitted, <= 4 lines): _evidence_is_source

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


============================== PACKET A-0208 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0208 (tier A) - root features.semantic_equivalence:main
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> write_reports -> build_contract -> _definition_from_spec -> _behavior -> _formula_of -> _norm_text -> _as_inputs
- Called from: features.semantic_equivalence:_normalize_implementation, features.semantic_equivalence:_present, features.semantic_equivalence:audit, features.semantic_equivalence:change_impact, features.semantic_equivalence:check_consumer

CODE (only these functions are under review; STUBS are context only)
### features.semantic_equivalence:write_reports  (src/features/semantic_equivalence.py:838-903)
  838| def write_reports(dest: Optional[Path] = None) -> dict:
  839|     """Write the audit, the consumer graph, and the change-impact report."""
  840|     dest = dest or _REPORT_DIR
  841|     dest.mkdir(parents=True, exist_ok=True)
  842|     contract = build_contract()
  843|     report = audit(contract=contract)
  844|     impact = change_impact(report, contract)
  845|     graph = {
  846|         "graph_id": "feature-semantic-consumer-graph-v1",
  847|         "preserves": str(_MANIFEST_PATH.relative_to(_REPO)).replace("\\", "/"),
  848|         "contract_hash": contract["contract_hash"],
  849|         "architecture_semantically_consistent": report["architecture_semantically_consistent"],
  850|         "nodes": sorted({edge.get("parent_consumer") or edge["branch_id"] for edge in report["edges"]}),
  851|         "edges": report["edges"],
  852|     }
  853|     (dest / "feature_semantic_contract_v1.json").write_text(
  854|         json.dumps(contract, indent=2, sort_keys=False) + "\n", encoding="utf-8"
  855|     )
  856|     (dest / "feature_semantic_equivalence_audit.json").write_text(
  857|         json.dumps(report, indent=2) + "\n", encoding="utf-8"
  858|     )
  859|     (dest / "feature_semantic_change_impact.json").write_text(
  860|         json.dumps(impact, indent=2) + "\n", encoding="utf-8"
  861|     )
  862|     (dest / "feature_semantic_consumer_graph_v1.json").write_text(
  863|         json.dumps(graph, indent=2) + "\n", encoding="utf-8"
  864|     )
  865|     lines = [
  866|         "# Feature semantic equivalence audit",
  867|         "",
  868|         f"Contract `{contract['contract_id']}` version `{contract['contract_version']}`.",
  869|         f"Contract hash `{contract['contract_hash']}`.",
  870|         "",
  871|         "The frozen 35-feature prefix order is unchanged. This audit does not migrate it.",
  872|         "Name equality, vector length, read-side aliases, and schema hashes are not semantic equivalence.",
  873|         "Semantic conformance is not model quality, execution correctness, or profitability.",
  874|         "",
  875|         f"Architecture semantically consistent: **{report['architecture_semantically_consistent']}**.",
  876|         "",
  877|         "| Status | Edges |",
  878|         "|---|---:|",
  879|     ]
  880|     for status in STATUSES:
  881|         lines.append(f"| {status} | {report['counts'][status]} |")
  882|     lines.extend(["", "| Branch | Concept | Status | Evidence |", "|---|---|---|---|"])
  883|     for edge in report["edges"]:
  884|         evidence = edge.get("evidence") or []
  885|         cite = ""
  886|         if evidence:
  887|             first = evidence[0]
  888|             cite = f"`{first.get('path')}`"
  889|             if first.get("lines"):
  890|                 cite += f" {first.get('lines')}"
  891|         lines.append(
  892|             f"| `{edge['branch_id']}` | {edge.get('concept_id') or edge.get('surface_name') or ''} | {edge['status']} | {cite} |"
  893|         )
  894|     lines.extend(
  895|         [
  896|             "",
  897|             "Unresolved edges stay UNMAPPED, AMBIGUOUS, or UNVERIFIED. They are not promoted to MATCH.",
  898|             "No production formula, model artifact, or config was edited to produce this report.",
  899|             "",
  900|         ]
  901|     )
  902|     (dest / "feature_semantic_equivalence_audit.md").write_text("\n".join(lines), encoding="utf-8")
  903|     return {"audit": report, "impact": impact, "contract_hash": contract["contract_hash"]}

### features.semantic_equivalence:build_contract  (src/features/semantic_equivalence.py:182-273)
  182| def build_contract() -> dict:
  183|     """Build the versioned contract from the ontology. Does not invent formulas."""
  184|     ont = load_ontology()
  185|     prefix = list(CANONICAL_FEATURES[:SCHEMA_V2_FEATURE_DIM])
  186|     if len(prefix) != SCHEMA_V2_FEATURE_DIM:
  187|         raise RuntimeError("35-feature prefix length drifted from SCHEMA_V2_FEATURE_DIM")
  188| 
  189|     by_vector_key: dict[str, list] = {}
  190|     by_id: dict[str, dict] = {}
  191|     for section in _ITERATED_SECTIONS:
  192|         for entry_name, spec in (ont.get(section) or {}).items():
  193|             if not isinstance(spec, dict):
  194|                 continue
  195|             lineage = spec.get("lineage") or {}
  196|             raw_index = lineage.get("vector_index")
  197|             vector_index = raw_index if isinstance(raw_index, int) else None
  198|             definition = _definition_from_spec(section, entry_name, spec, vector_index)
  199|             concept_id = definition["concept_id"]
  200|             if concept_id != UNMAPPED:
  201|                 if concept_id in by_id:
  202|                     definition = {
  203|                         **definition,
  204|                         "concept_id": AMBIGUOUS_TOKEN,
  205|                         "formula": AMBIGUOUS_TOKEN,
  206|                         "collides_with": by_id[concept_id]["entry_name"],
  207|                     }
  208|                     definition["definition_hash"] = feature_definition_hash(definition)
  209|                 else:
  210|                     by_id[concept_id] = definition
  211|             key = lineage.get("vector_key")
  212|             if isinstance(key, str) and key:
  213|                 by_vector_key.setdefault(key, []).append(definition)
  214| 
  215|     features = []
  216|     for index, name in enumerate(CANONICAL_FEATURES):
  217|         claimants = by_vector_key.get(name, [])
  218|         if len(claimants) == 1:
  219|             slot = dict(claimants[0])
  220|             slot["slot_name"] = name
  221|             slot["vector_index"] = index
  222|             slot["binding"] = "UNIQUE"
  223|         elif len(claimants) == 0:
  224|             slot = {
  225|                 "concept_id": UNMAPPED,
  226|                 "entry_name": UNMAPPED,
  227|                 "ontology_section": UNMAPPED,
  228|                 "ontology_version": UNMAPPED,
  229|                 "vector_index": index,
  230|                 "vector_key": name,
  231|                 "slot_name": name,
  232|                 "binding": "UNMAPPED",
  233|                 **_blank_behavior(),
  234|             }
  235|             slot["definition_hash"] = feature_definition_hash(slot)
  236|         else:
  237|             slot = {
  238|                 "concept_id": AMBIGUOUS_TOKEN,
  239|                 "entry_name": AMBIGUOUS_TOKEN,
  240|                 "ontology_section": AMBIGUOUS_TOKEN,
  241|                 "ontology_version": AMBIGUOUS_TOKEN,
  242|                 "vector_index": index,
  243|                 "vector_key": name,
  244|                 "slot_name": name,
  245|                 "binding": "AMBIGUOUS",
  246|                 "claimants": [item["concept_id"] for item in claimants],
  247|                 **_blank_behavior(),
  248|             }
  249|             slot["formula"] = AMBIGUOUS_TOKEN
  250|             slot["definition_hash"] = feature_definition_hash(slot)
  251|         features.append(slot)
  252| 
  253|     adjacent = []
  254|     for concept_id, definition in sorted(by_id.items()):
  255|         if definition.get("vector_index") in (None, [], ""):
  256|             adjacent.append(definition)
  257| 
  258|     contract = {
  259|         "contract_id": CONTRACT_ID,
  260|         "contract_version": CONTRACT_VERSION,
  261|         "schema_prefix_dim": SCHEMA_V2_FEATURE_DIM,
  262|         "schema_prefix_order": prefix,
  263|         "prefix_frozen": True,
  264|         "full_vector_order": list(CANONICAL_FEATURES),
  265|         "full_vector_dim": len(CANONICAL_FEATURES),
  266|         "economic_claims_allowed": False,
  267|         "production_formulas_changed": False,
  268|         "aliases_are_not_equivalence": dict(_READ_ALIASES),
  269|         "features": features,
  270|         "adjacent_concepts": adjacent,
  271|     }
  272|     contract["contract_hash"] = contract_hash(contract)
  273|     return contract

### features.semantic_equivalence:_definition_from_spec  (src/features/semantic_equivalence.py:156-171)
  156| def _definition_from_spec(section: str, entry_name: str, spec: Mapping, vector_index: Optional[int]) -> dict:
  157|     behavior = _behavior(spec)
  158|     concept_id = spec.get("id")
  159|     if not isinstance(concept_id, str) or not concept_id:
  160|         concept_id = UNMAPPED
  161|     definition = {
  162|         "concept_id": concept_id,
  163|         "entry_name": entry_name,
  164|         "ontology_section": section,
  165|         "ontology_version": spec.get("version", UNMAPPED),
  166|         "vector_index": vector_index,
  167|         "vector_key": (spec.get("lineage") or {}).get("vector_key") or entry_name,
  168|         **behavior,
  169|     }
  170|     definition["definition_hash"] = feature_definition_hash(definition)
  171|     return definition

### features.semantic_equivalence:_behavior  (src/features/semantic_equivalence.py:126-149)
  126| def _behavior(spec: Mapping) -> dict:
  127|     """Copy only fields the ontology actually states. Missing stays UNMAPPED."""
  128|     inputs = spec.get("depends_on")
  129|     if inputs is None:
  130|         inputs = spec.get("source_inputs")
  131|     return {
  132|         "formula": _formula_of(spec),
  133|         "source_inputs": _as_inputs(inputs) if inputs not in (None, "", []) else UNMAPPED,
  134|         "lookback": _present(spec, "lookback"),
  135|         "warmup": _present(spec, "warmup"),
  136|         "timing": _present(spec, "timing") if spec.get("timing") is not None else (
  137|             _present(spec, "value_timestamp") if spec.get("value_timestamp") is not None else UNMAPPED
  138|         ),
  139|         "units": _present(spec, "units"),
  140|         "normalization": _present(spec, "normalization")
  141|         if spec.get("normalization") is not None
  142|         else _present(spec, "normalization_policy"),
  143|         "encoding": _present(spec, "bounds") if spec.get("bounds") is not None else _present(spec, "encoding"),
  144|         "missing_value_policy": _present(spec, "missing_value_policy"),
  145|         "edge_cases": _present(spec, "edge_cases"),
  146|         "causal_availability": _present(spec, "causal_availability")
  147|         if spec.get("causal_availability") is not None
  148|         else _present(spec, "available_at_timestamp"),
  149|     }

### features.semantic_equivalence:_formula_of  (src/features/semantic_equivalence.py:115-123)
  115| def _formula_of(spec: Mapping) -> Any:
  116|     formula = spec.get("formula")
  117|     if isinstance(formula, str) and formula.strip():
  118|         return _norm_text(formula)
  119|     numerator = spec.get("numerator")
  120|     denominator = spec.get("denominator")
  121|     if isinstance(numerator, str) and isinstance(denominator, str) and numerator and denominator:
  122|         return _norm_text(f"{numerator} / {denominator}")
  123|     return UNMAPPED

### features.semantic_equivalence:_as_inputs  (src/features/semantic_equivalence.py:98-103)
   98| def _as_inputs(value: Any) -> Any:
   99|     if value == UNMAPPED or value is None:
  100|         return UNMAPPED
  101|     if isinstance(value, (list, tuple)):
  102|         return sorted(str(v) for v in value)
  103|     return value
STUBS (callees outside this flow - signature + first docstring line only)
- features.semantic_equivalence:audit  src/features/semantic_equivalence.py:705  `def audit(*, contract: Optional[Mapping] = None) -> dict:`  - Per-edge status. Manifest consumers are preserved as their own edges.
- features.semantic_equivalence:change_impact  src/features/semantic_equivalence.py:787  `def change_impact(audit_report: Mapping, contract: Optional[Mapping] = None) -> dict:`  - Which branches a change to each concept would touch. Not a migration.
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- features.semantic_equivalence:feature_definition_hash  src/features/semantic_equivalence.py:174  `def feature_definition_hash(definition: Mapping) -> str:`  - Hash behavior fields and concept_id. Names and sibling order are excluded.
- features.semantic_equivalence:_blank_behavior  src/features/semantic_equivalence.py:152  `def _blank_behavior() -> dict:`
- features.semantic_equivalence:contract_hash  src/features/semantic_equivalence.py:276  `def contract_hash(contract: Mapping) -> str:`  - Deterministic hash of order plus every behavior field. Not a name hash.
- features.semantic_equivalence:_present  src/features/semantic_equivalence.py:106  `def _present(spec: Mapping, key: str) -> Any:`
TRIVIAL (omitted, <= 4 lines): main, _norm_text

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


============================== PACKET A-0209 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0209 (tier A) - root features.session_classifier:classify_session_feature
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): classify_session_feature -> resolve_session_window [i]
- Called from: semantics.market.conditions:session

CODE (only these functions are under review; STUBS are context only)
### features.session_classifier:classify_session_feature  (src/features/session_classifier.py:177-199)
  177| def classify_session_feature(hour, cfg: Optional[Mapping] = None) -> int:
  178|     """FM-052: classify a UTC hour into the canonical session ordinal {0..4}.
  179| 
  180|     Total by construction — every hour maps to exactly one value, CLOSED included.
  181|     """
  182|     windows = resolve_feature_windows(cfg)
  183|     h = int(hour)
  184|     if not 0 <= h <= 23:
  185|         raise ValueError(f"hour_of_day must be in [0, 23], got {h}")
  186| 
  187|     in_london = windows["LONDON"][0] <= h < windows["LONDON"][1]
  188|     in_ny = windows["NEWYORK"][0] <= h < windows["NEWYORK"][1]
  189|     in_asia = windows["ASIA"][0] <= h < windows["ASIA"][1]
  190| 
  191|     if in_london and in_ny:
  192|         return int(SessionOrdinal.OVERLAP)
  193|     if in_ny:
  194|         return int(SessionOrdinal.NEWYORK)
  195|     if in_london:
  196|         return int(SessionOrdinal.LONDON)
  197|     if in_asia:
  198|         return int(SessionOrdinal.ASIA)
  199|     return int(SessionOrdinal.CLOSED)

### features.session_classifier:resolve_session_window  (src/features/session_classifier.py:243-256)
  243| def resolve_session_window(t: time, windows: Mapping[str, tuple]) -> str:
  244|     """Which named TRADING window contains `t`? `OFF_SESSION` when none does.
  245| 
  246|     NOTE the deliberate differences from `classify_session_feature`:
  247|       * inclusive bounds (`start <= t <= end`), preserving the incumbent filter behavior;
  248|       * `time` granularity, not whole hours;
  249|       * windows come from `CRTConfig.session_windows` (narrow bands), not the feature's windows;
  250|       * returns a NAME, and can legitimately return OFF_SESSION.
  251|     Do not "unify" these two functions — see the module docstring.
  252|     """
  253|     for name, (start, end) in windows.items():
  254|         if start <= t <= end:
  255|             return name
  256|     return OFF_SESSION
STUBS (callees outside this flow - signature + first docstring line only)
- features.session_classifier:resolve_feature_windows  src/features/session_classifier.py:138  `def resolve_feature_windows(cfg: Optional[Mapping] = None) -> dict[str, tuple[int, int]]:`  - Resolve the FEATURE's session windows from a `feature_pipeline` config section.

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


============================== PACKET A-0210 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0210 (tier A) - root features.feature_pipeline:FeaturePipeline.run
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): classify_session_feature_series -> resolve_feature_windows -> CalendarSpec.wall_series [i] -> FeaturePipeline.compute_structure_liquidity [i] -> FeaturePipeline.compute_normalization [i] -> FeaturePipeline.compute_canonical_price_features [i] -> FeaturePipeline.compute_canonical_volatility_features [i] -> FeaturePipeline.compute_canonical_ema_features [i]
- Called from: features.feature_pipeline:FeaturePipeline.compute_context, features.feature_pipeline:FeaturePipeline.run, features.session_classifier:classify_session_feature, research.secondlow_v1.detector:daily_low, scripts.analysis.feature_semantic_adjudication_pass_a:_run_pipeline
KNOWN (already recorded - do NOT re-report these):
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-061: The FM-022/023 dimensional mix is a DECISION-surface defect on crypto, not a representational one — four consumers degenerate to constants a
- F-063: [FIX SHIPPED 2026-07-31] Two canonical vector slots (`trend_strength`, `candles_since_retest`) had no ontology identity because a same-name 
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated
- F-065: The participation (volume) channel is declared in two places on the live decision path and consumed by neither — `gate_intelligence`'s liqui
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-046: `wick_size`/`body_ratio` had a divergent (dead) definition; canonical = body/candle_range, now unified behind one primitive
- F-047: The market ontology is now the AUTHORITATIVE source for feature mathematics (geometry + deterministic derived metrics), mechanically enforce
- F-051: Centered-swing production binding is non-PIT and contaminates 10 canonical dims + model inputs; final-ledger structural importance remains I
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP
- F-072: `atr` is close-relative in the canonical vector but `compute_crt_levels` requires price-unit ATR — RESOLVED: all 3 sites now pass FM-074 `at

CODE (only these functions are under review; STUBS are context only)
### features.session_classifier:classify_session_feature_series  (src/features/session_classifier.py:202-221)
  202| def classify_session_feature_series(hours):
  203|     """Vectorized `classify_session_feature` over a pandas Series of UTC hours.
  204| 
  205|     Kept beside the scalar so the batch pipeline and any scalar consumer cannot drift apart — the
  206|     same single-source discipline `candle_math` / `derived_math` use.
  207|     """
  208|     import numpy as np
  209| 
  210|     windows = resolve_feature_windows(_SERIES_CFG_HOLDER.get("cfg"))
  211|     h = np.asarray(hours, dtype=np.int16)
  212|     in_london = (h >= windows["LONDON"][0]) & (h < windows["LONDON"][1])
  213|     in_ny = (h >= windows["NEWYORK"][0]) & (h < windows["NEWYORK"][1])
  214|     in_asia = (h >= windows["ASIA"][0]) & (h < windows["ASIA"][1])
  215| 
  216|     out = np.full(h.shape, int(SessionOrdinal.CLOSED), dtype=np.int8)
  217|     out = np.where(in_asia, int(SessionOrdinal.ASIA), out)
  218|     out = np.where(in_london, int(SessionOrdinal.LONDON), out)
  219|     out = np.where(in_ny, int(SessionOrdinal.NEWYORK), out)
  220|     out = np.where(in_london & in_ny, int(SessionOrdinal.OVERLAP), out)
  221|     return out.astype(np.int8)

### features.session_classifier:resolve_feature_windows  (src/features/session_classifier.py:138-174)
  138| def resolve_feature_windows(cfg: Optional[Mapping] = None) -> dict[str, tuple[int, int]]:
  139|     """Resolve the FEATURE's session windows from a `feature_pipeline` config section.
  140| 
  141|     `cfg=None` means "use the registered defaults" — this function is also called from tests and
  142|     standalone tooling. The PIPELINE always passes its strict-resolved config, so the live path has
  143|     no silent default (CLAUDE.md 6.5).
  144|     """
  145|     if cfg is None:
  146|         return dict(DEFAULT_SESSION_WINDOWS_UTC)
  147|     raw = cfg.get(_CONFIG_KEY)
  148|     if raw is None:
  149|         raise KeyError(
  150|             f"Required config key 'feature_pipeline.{_CONFIG_KEY}' missing. It replaces the v3.0 "
  151|             f"session_asia_end_hour / session_london_end_hour pair, which defined a different "
  152|             f"(3-value partition) identity and must not be reused."
  153|         )
  154|     out: dict[str, tuple[int, int]] = {}
  155|     for name, bounds in raw.items():
  156|         cname = canonical_session_name(name)
  157|         if cname not in ("ASIA", "LONDON", "NEWYORK"):
  158|             raise ValueError(
  159|                 f"feature_pipeline.{_CONFIG_KEY} names {name!r}; only ASIA/LONDON/NEWYORK carry "
  160|                 f"windows (OVERLAP and CLOSED are DERIVED, never configured)."
  161|             )
  162|         if not isinstance(bounds, Sequence) or len(bounds) != 2:
  163|             raise ValueError(f"{_CONFIG_KEY}[{name!r}] must be [start_hour, end_hour], got {bounds!r}")
  164|         start, end = int(bounds[0]), int(bounds[1])
  165|         if not (0 <= start < 24 and 0 < end <= 24 and start < end):
  166|             raise ValueError(
  167|                 f"{_CONFIG_KEY}[{name!r}] = [{start}, {end}) is not a valid half-open UTC hour "
  168|                 f"window (0 <= start < end <= 24). Wrap-around windows are not supported."
  169|             )
  170|         out[cname] = (start, end)
  171|     missing = {"ASIA", "LONDON", "NEWYORK"} - set(out)
  172|     if missing:
  173|         raise ValueError(f"feature_pipeline.{_CONFIG_KEY} is missing window(s): {sorted(missing)}")
  174|     return out

### features.feature_pipeline:FeaturePipeline.compute_structure_liquidity  (src/features/feature_pipeline.py:768-888)
  768|     def compute_structure_liquidity(self) -> None:
  769|         """Structure + liquidity with explicit swing identity split (FC1-A).
  770| 
  771|         Pivot *math* is unchanged (local max/min over ``w=2·k+1``, center=True).
  772|         **Publication** for production columns is CAUSAL DELAYED: flags and last
  773|         swing prices are the centered pivot shifted by ``k=SWING_WINDOW`` so bar
  774|         ``t`` only uses information through ``t`` (available_at = t+k relative
  775|         to the pivot event). Centered-batch identities remain on explicit
  776|         ``*_centered_batch`` columns for research/legacy. The full structure
  777|         graph (HH/LL/BOS/sweep/liquidity/retest secondaries) binds only to the
  778|         causal last-swing prices — no hybrid centered→causal graph.
  779| 
  780|         Env ``TRUST_SWING_CAUSAL`` must NOT mutate either identity; it may only
  781|         dual-emit research_view columns.
  782|         """
  783|         df = self.df
  784|         # TUNABLE STRUCTURAL — from this instance's config, NOT the module attribute, so an
  785|         # injected cfg is honoured. k sets the pivot width (2k+1) AND the FC1-A causal delay.
  786|         _s = self._fp_cfg["swing_window"]
  787|         w = 2 * _s + 1
  788| 
  789|         # ── CENTERED_BATCH swing (research / legacy identity; may leak) ─
  790|         roll_high = df["high"].rolling(w, center=True, min_periods=w).max()
  791|         roll_low  = df["low"].rolling(w, center=True, min_periods=w).min()
  792| 
  793|         swing_high_centered = (df["high"] == roll_high).astype(np.int8)
  794|         swing_low_centered  = (df["low"]  == roll_low).astype(np.int8)
  795| 
  796|         if swing_high_centered.equals(swing_low_centered):
  797|             raise AssertionError(
  798|                 "compute_structure_liquidity: swing_high and swing_low are "
  799|                 "bit-for-bit identical — column reference bug detected."
  800|             )
  801| 
  802|         df["swing_high_centered_batch"] = swing_high_centered
  803|         df["swing_low_centered_batch"] = swing_low_centered
  804| 
  805|         last_high_centered = df["high"].where(swing_high_centered == 1).ffill()
  806|         last_low_centered = df["low"].where(swing_low_centered == 1).ffill()
  807|         df["last_swing_high_price_centered_batch"] = last_high_centered
  808|         df["last_swing_low_price_centered_batch"] = last_low_centered
  809| 
  810|         # ── CAUSAL_CONFIRMED swing (production publication; shift by k) ─
  811|         swing_high_causal = swing_high_centered.shift(_s).fillna(0).astype(np.int8)
  812|         swing_low_causal = swing_low_centered.shift(_s).fillna(0).astype(np.int8)
  813|         last_high_causal = last_high_centered.shift(_s)
  814|         last_low_causal = last_low_centered.shift(_s)
  815| 
  816|         df["swing_high_causal_confirmed"] = swing_high_causal
  817|         df["swing_low_causal_confirmed"] = swing_low_causal
  818|         df["last_swing_high_price_causal"] = last_high_causal
  819|         df["last_swing_low_price_causal"] = last_low_causal
  820| 
  821|         # Production vector columns → CAUSAL delayed publication (FC1-A)
  822|         df["swing_high"] = swing_high_causal
  823|         df["swing_low"] = swing_low_causal
  824|         df["last_swing_high_price"] = last_high_causal
  825|         df["last_swing_low_price"] = last_low_causal
  826| 
  827|         # Research dual-emit only — never mutate production or centered_batch.
  828|         import os as _os
  829|         if _os.environ.get("TRUST_SWING_CAUSAL") == "1":
  830|             df["swing_high_research_view"] = swing_high_causal
  831|             df["swing_low_research_view"] = swing_low_causal
  832| 
  833|         # Structure graph: causal refs only (coherent closure; no hybrid)
  834|         ref_high = df["last_swing_high_price"].shift(1)
  835|         ref_low  = df["last_swing_low_price"].shift(1)
  836| 
  837|         # Bullish structure: current HIGH exceeds previous swing high
  838|         df["higher_high"] = (df["high"] > ref_high).astype(np.int8)
  839|         # Bearish structure: current LOW undercuts previous swing low — must use LOW/ref_low
  840|         df["lower_low"]   = (df["low"]  < ref_low).astype(np.int8)
  841| 
  842|         # Guard against copy-paste regression
  843|         if df["higher_high"].equals(df["lower_low"]):
  844|             raise AssertionError(
  845|                 "compute_structure_liquidity: higher_high and lower_low are "
  846|                 "bit-for-bit identical — column reference bug detected."
  847|             )
  848| 
  849|         # FM-121..123: swing-sequence states. Not the pierce columns above. Raw last-swing
  850|         # prices (NaN until the first confirmation) are the inputs; do not fill them first.
  851|         from features.structure_sequence import swing_sequence_states
  852|         _hl, _lh, _side = swing_sequence_states(
  853|             df["swing_high"].to_numpy(),
  854|             df["swing_low"].to_numpy(),
  855|             df["last_swing_high_price"].to_numpy(),
  856|             df["last_swing_low_price"].to_numpy(),
  857|         )
  858|         df["higher_low"] = _hl
  859|         df["lower_high"] = _lh
  860|         df["sideways"] = _side
  861| 
  862|         df["break_of_structure"] = np.where(
  863|             df["close"] > ref_high,  1,
  864|             np.where(df["close"] < ref_low, -1, 0)
  865|         ).astype(np.int8)
  866| 
  867|         sweep_high = (df["high"] > ref_high) & (df["close"] <= ref_high)
  868|         sweep_low  = (df["low"]  < ref_low)  & (df["close"] >= ref_low)
  869| 
  870|         if self._fp_cfg["sweep_semantics"] == SWEEP_E01_LIFECYCLE:
  871|             # FM-090: MKT-E01 on every ACTIVE swing level, consumed once SWEPT or BROKEN; the one
  872|             # lifecycle implementation (features.level_lifecycle). Per-side flags are kept as
  873|             # internal (non-vector) columns so FM-092 double_sweep reads events, not the signed
  874|             # slot. UPPER-first projection into the slot (declared encoding).
  875|             from features.level_lifecycle import swing_level_sweeps
  876|             up, down = swing_level_sweeps(df["high"].to_numpy(), df["low"].to_numpy(),
  877|                                           df["close"].to_numpy(), df["swing_high"].to_numpy(),
  878|                                           df["swing_low"].to_numpy(), k=_s)
  879|             df["_e01_sweep_upper"] = up
  880|             df["_e01_sweep_lower"] = down
  881|             df["liquidity_sweep"] = np.where(up == 1, 1, np.where(down == 1, -1, 0)).astype(np.int8)
  882|         else:
  883|             df["liquidity_sweep"] = np.where(
  884|                 sweep_high,  1,
  885|                 np.where(sweep_low, -1, 0)
  886|             ).astype(np.int8)
  887| 
  888|         self.df = df

### features.feature_pipeline:FeaturePipeline.compute_normalization  (src/features/feature_pipeline.py:893-921)
  893|     def compute_normalization(self) -> None:
  894|         df = self.df
  895|         for col in NORMALIZE_COLS:
  896|             if col not in df.columns:
  897|                 raise ValueError(
  898|                     f"compute_normalization: column '{col}' not found. "
  899|                     "Ensure indicators and trend features are computed first."
  900|                 )
  901|             # TUNABLE STRUCTURAL — config-driven, but this window is written into FM-049's
  902|             # formula (macd_hist's emitted value is the z-scored one) and it is what sets the
  903|             # ~78-row canonical warmup. Changing it moves BOTH (see T-5: the fixed
  904|             # _warmup_budget=300 does not track this value).
  905|             _z_win = self._fp_cfg["zscore_window"]
  906|             rolling_mean = df[col].rolling(_z_win).mean()
  907|             rolling_std  = df[col].rolling(_z_win).std(ddof=1)
  908|             df[col] = (df[col] - rolling_mean) / (rolling_std + 1e-9)
  909| 
  910|         # v4.0: z-score into a SEPARATE column so the source keeps its declared meaning.
  911|         _z_win = self._fp_cfg["zscore_window"]
  912|         for src_col, dst_col in NORMALIZE_TO_NEW_COL.items():
  913|             if src_col not in df.columns:
  914|                 raise ValueError(
  915|                     f"compute_normalization: column '{src_col}' not found. "
  916|                     "Ensure indicators and trend features are computed first."
  917|                 )
  918|             rolling_mean = df[src_col].rolling(_z_win).mean()
  919|             rolling_std  = df[src_col].rolling(_z_win).std(ddof=1)
  920|             df[dst_col] = (df[src_col] - rolling_mean) / (rolling_std + 1e-9)
  921|         self.df = df

### features.feature_pipeline:FeaturePipeline.compute_canonical_price_features  (src/features/feature_pipeline.py:927-954)
  927|     def compute_canonical_price_features(self) -> None:
  928|         """Compute body_ratio, candle_range, body_size, price_position from OHLC.
  929| 
  930|         Canonical definitions live in src/features/candle_math.py (body_size,
  931|         candle_range, body_ratio). These vectorized numpy forms MUST equal the scalar
  932|         primitives — enforced by tests/test_candle_math.py (parity battery).
  933| 
  934|         v4.0: the column formerly named `wick_size` is now `candle_range`. Pure rename, zero math
  935|         change — it always held `high - low`, never a wick magnitude (those are upper_wick /
  936|         lower_wick). The ontology already declared FM-002 `candle_range` with
  937|         `misnomer_alias: wick_size`; the vector now agrees with the ontology.
  938|         """
  939|         df = self.df
  940| 
  941|         df["body_size"] = (df["close"] - df["open"]).abs()         # == candle_math.body_size
  942|         df["candle_range"] = df["high"] - df["low"]                 # == candle_math.candle_range
  943| 
  944|         df["body_ratio"] = np.where(                               # == candle_math.body_ratio
  945|             df["candle_range"] > 0,
  946|             df["body_size"] / df["candle_range"],
  947|             0.0
  948|         ).astype(np.float32)
  949| 
  950|         df["price_position"] = np.where(
  951|             df["candle_range"] > 0,
  952|             (df["close"] - df["low"]) / df["candle_range"],
  953|             0.5
  954|         ).astype(np.float32)

### features.feature_pipeline:FeaturePipeline.compute_canonical_volatility_features  (src/features/feature_pipeline.py:956-981)
  956|     def compute_canonical_volatility_features(self) -> None:
  957|         """Compute atr, range_size, volatility_ratio."""
  958|         df = self.df
  959| 
  960|         df["atr"] = np.where(
  961|             df["close"] > 0,
  962|             df["atr_14_raw"] / df["close"],
  963|             0.0
  964|         ).astype(np.float32)
  965| 
  966|         # Window: config feature_pipeline.range_size_window (Tier 3 — `range_size` is
  967|         # non-canonical, no FM id).
  968|         _rng_win = self._fp_cfg["range_size_window"]
  969|         range_high = df["high"].rolling(_rng_win).max()
  970|         range_low = df["low"].rolling(_rng_win).min()
  971|         df["range_size"] = np.where(
  972|             df["close"] > 0,
  973|             (range_high - range_low) / df["close"],
  974|             0.0
  975|         ).astype(np.float32)
  976| 
  977|         df["volatility_ratio"] = np.where(
  978|             (df["atr"] > 0) & (df["close"] > 0),
  979|             (df["high"] - df["low"]) / (df["atr"] * df["close"]),
  980|             1.0
  981|         ).astype(np.float32)

### features.feature_pipeline:FeaturePipeline.compute_canonical_ema_features  (src/features/feature_pipeline.py:1003-1056)
 1003|     def compute_canonical_ema_features(self) -> None:
 1004|         """Compute ema_fast, ema_slow, ema_spread, momentum_score.
 1005| 
 1006|         Spans are config-driven (feature_pipeline.ema_fast_span/ema_slow_span,
 1007|         CLAUDE.md Section 6.5 exception 2026-07-18). NOTE: unrelated to
 1008|         crt_engine.ema_fast/ema_slow (a different EMA pair, soft-confirmation logic,
 1009|         default 2/5) -- same bare names, different modules, do not conflate.
 1010| 
 1011|         `ema_spread` / `momentum_score` emit ONE of two registered identities, selected by
 1012|         `feature_pipeline.normalization_basis` (2026-07-22, program
 1013|         FM-030-031-DIMENSIONAL-MIX-MIGRATION):
 1014| 
 1015|           atr_relative (DEFAULT)  FM-022 / FM-023 -- numerator / `atr`. `atr` is close-relative
 1016|                                   (atr_14_raw/close), so an ABSOLUTE-price numerator over it
 1017|                                   scales with price level. This arm is the pre-2026-07-22
 1018|                                   expression verbatim; the freeze-pin vector SHA is its proof.
 1019|           atr_absolute            FM-030 / FM-031 -- numerator / (`atr` * `close`), i.e.
 1020|                                   divided by absolute-price ATR. Scale-invariant. Identical to
 1021|                                   the legacy arm divided by `close`.
 1022| 
 1023|         Scalar equivalents: derived_math.ema_spread / momentum_score (legacy) and
 1024|         derived_math.ema_spread_atr / momentum_score_atr (corrected). Column NAMES and the
 1025|         canonical vector (48-dim, schema v6.0) are the same under either basis -- this selects
 1026|         the math, not the schema.
 1027|         """
 1028|         df = self.df
 1029|         _ema_fast_span = self._fp_cfg["ema_fast_span"]
 1030|         _ema_slow_span = self._fp_cfg["ema_slow_span"]
 1031|         _basis = self._fp_cfg["normalization_basis"]
 1032| 
 1033|         df["ema_fast"] = df["close"].ewm(span=_ema_fast_span, adjust=False).mean().astype(np.float32)
 1034|         df["ema_slow"] = df["close"].ewm(span=_ema_slow_span, adjust=False).mean().astype(np.float32)
 1035| 
 1036|         # Use np.nan (not 0.0) when the denominator is unavailable so finalize() drops the
 1037|         # warmup rows instead of silently injecting 0.0 into training samples. Both arms share
 1038|         # this discipline, so warm-up drop semantics are basis-independent.
 1039|         if _basis == "atr_relative":
 1040|             _denom = df["atr"]
 1041|             _valid = df["atr"] > 0
 1042|         else:  # "atr_absolute" -- validated in _resolve_feature_pipeline_cfg
 1043|             _denom = df["atr"] * df["close"]
 1044|             _valid = (df["atr"] > 0) & (df["close"] > 0)
 1045| 
 1046|         df["ema_spread"] = np.where(
 1047|             _valid,
 1048|             (df["ema_fast"] - df["ema_slow"]) / _denom,
 1049|             np.nan
 1050|         ).astype(np.float32)
 1051| 
 1052|         df["momentum_score"] = np.where(
 1053|             _valid,
 1054|             df["close"].diff() / _denom,
 1055|             np.nan
 1056|         ).astype(np.float32)
STUBS (callees outside this flow - signature + first docstring line only)
- features.session_classifier:canonical_session_name  src/features/session_classifier.py:100  `def canonical_session_name(raw) -> Optional[str]:`  - Normalize any spelling to a canonical name, or None if unrecognised.
- data_ingestion.clock_contract:from_utc_series  src/data_ingestion/clock_contract.py:223  `def from_utc_series(utc, clock: ClockDef):`  - Vectorized inverse (naive UTC Series -> source-clock wall Series).
- features.structure_sequence:swing_sequence_states  src/features/structure_sequence.py:17  `def swing_sequence_states(swing_high, swing_low, last_swing_high_price, last_swing_low_price):`  - Return int8 arrays (higher_low, lower_high, sideways), each 0 or 1, never NaN.
- features.level_lifecycle:swing_level_sweeps  src/features/level_lifecycle.py:131  `def swing_level_sweeps(high: Sequence[float], low: Sequence[float], close: Sequence[float],`  - Per-bar MKT-E01 events on swing_pivot(k) levels, by side.
TRIVIAL (omitted, <= 4 lines): CalendarSpec.wall_series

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


============================== PACKET A-0211 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0211 (tier A) - root features.feature_pipeline:FeaturePipeline.run
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): breaker_present -> mitigation_block_present [i] -> pdh_pdl_distance [i] -> eqh_eql_distance [i] -> find_equal_clusters -> collect_causal_swings -> _nearest_equal_cluster -> eqh_eql_present [i]
- Called from: features.feature_pipeline:FeaturePipeline.compute_smc_features, runtime.bar_structure_snapshot:BarStructureEmitter._level_block, scripts.research.smc_visual_verification:scan, semantics.market.levels:equal_cluster_level
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### features.smc.breaker:breaker_present  (src/features/smc/breaker.py:74-80)
   74| def breaker_present(
   75|     window: "Sequence[Candle]", k: int,
   76|     break_events: Optional[list[tuple[int, bool]]] = None,
   77| ) -> float:
   78|     """FM-099 (schema v7.0): 1.0 if an un-retested breaker exists as of `window[-1]`, else 0.0
   79|     (breaker_distance reports "none" and "on the edge" identically as 0.0)."""
   80|     return 1.0 if find_active_breaker(window, k, break_events) is not None else 0.0

### features.smc.mitigation:mitigation_block_present  (src/features/smc/mitigation.py:67-73)
   67| def mitigation_block_present(
   68|     window: "Sequence[Candle]", k: int,
   69|     break_events: Optional[list[tuple[int, bool]]] = None,
   70| ) -> float:
   71|     """FM-100 (schema v7.0): 1.0 if a live mitigation block exists as of `window[-1]`, else 0.0
   72|     (mitigation_block_distance reports "none" and "on the edge" identically as 0.0)."""
   73|     return 1.0 if find_active_mitigation_block(window, k, break_events) is not None else 0.0

### features.smc.levels:pdh_pdl_distance  (src/features/smc/levels.py:26-36)
   26| def pdh_pdl_distance(close: float, d1_parent_history: "Sequence[Candle]", atr: float) -> tuple[float, float]:
   27|     """(pdh_distance, pdl_distance) — signed, ATR-normalized, tanh-bounded distances from
   28|     `close` to the most recently closed D1 parent's high/low. `(0.0, 0.0)` if no D1 parent has
   29|     closed yet (empty history)."""
   30|     hist = list(d1_parent_history)
   31|     if not hist:
   32|         return 0.0, 0.0
   33|     prev_day = hist[-1]
   34|     pdh_dist = signed_atr_distance(close, prev_day.high, atr, favorable_sign=-1)   # below PDH = inside
   35|     pdl_dist = signed_atr_distance(close, prev_day.low, atr, favorable_sign=1)     # above PDL = inside
   36|     return pdh_dist, pdl_dist

### features.smc.levels:eqh_eql_distance  (src/features/smc/levels.py:77-87)
   77| def eqh_eql_distance(
   78|     window: "Sequence[Candle]", k: int, atr: float, *, tolerance_atr: float = 0.1, max_swings: int = 8,
   79| ) -> tuple[float, float]:
   80|     """(eqh_distance, eql_distance) — signed, ATR-normalized, tanh-bounded distances from
   81|     `window[-1].close` to the nearest equal-highs cluster above / equal-lows cluster below.
   82|     `0.0` component when no cluster of that kind exists yet."""
   83|     close = window[-1].close
   84|     eqh, eql = find_equal_clusters(window, k, atr, tolerance_atr=tolerance_atr, max_swings=max_swings)
   85|     eqh_dist = signed_atr_distance(close, eqh.price, atr, favorable_sign=-1) if eqh is not None else 0.0
   86|     eql_dist = signed_atr_distance(close, eql.price, atr, favorable_sign=1) if eql is not None else 0.0
   87|     return eqh_dist, eql_dist

### features.smc.levels:find_equal_clusters  (src/features/smc/levels.py:55-64)
   55| def find_equal_clusters(
   56|     window: "Sequence[Candle]", k: int, atr: float, *, tolerance_atr: float = 0.1, max_swings: int = 8,
   57| ) -> tuple[Optional[SwingPoint], Optional[SwingPoint]]:
   58|     """(eqh, eql) — the most recent member of an equal-highs / equal-lows cluster, or None.
   59|     The ONE place EQH/EQL existence is decided: `eqh_eql_distance` measures to these, and the
   60|     `eqh_present` / `eql_present` vector slots (schema v7.0) report whether they exist."""
   61|     highs = collect_causal_swings(window, k, "high", max_count=max_swings)
   62|     lows = collect_causal_swings(window, k, "low", max_count=max_swings)
   63|     return (_nearest_equal_cluster(highs, atr, tolerance_atr),
   64|             _nearest_equal_cluster(lows, atr, tolerance_atr))

### features.smc._geometry:collect_causal_swings  (src/features/smc/_geometry.py:79-101)
   79| def collect_causal_swings(window: "Sequence[Candle]", k: int, kind: str, max_count: int = 8) -> list[SwingPoint]:
   80|     """All CONFIRMED swings of `kind` ("high"|"low") visible in `window`, most-recent-first,
   81|     up to `max_count`. Unlike `detect_causal_swings` (which returns only the single latest
   82|     high AND low), this collects a short history of ONE kind — needed for equal-highs/lows
   83|     clustering, which requires comparing several recent swings to each other."""
   84|     bars = list(window)
   85|     n = len(bars)
   86|     out: list[SwingPoint] = []
   87|     if n < 2 * k + 1:
   88|         return out
   89|     for j in range(n - 1 - k, k - 1, -1):
   90|         lo, hi = j - k, j + k + 1
   91|         if kind == "high":
   92|             seg = [b.high for b in bars[lo:hi]]
   93|             if bars[j].high == max(seg):
   94|                 out.append(SwingPoint(index=bars[j].index, price=bars[j].high, kind="high"))
   95|         else:
   96|             seg = [b.low for b in bars[lo:hi]]
   97|             if bars[j].low == min(seg):
   98|                 out.append(SwingPoint(index=bars[j].index, price=bars[j].low, kind="low"))
   99|         if len(out) >= max_count:
  100|             break
  101|     return out

### features.smc.levels:_nearest_equal_cluster  (src/features/smc/levels.py:39-52)
   39| def _nearest_equal_cluster(
   40|     swings: list[SwingPoint], atr: float, tolerance_atr: float,
   41| ) -> Optional[SwingPoint]:
   42|     """The most recent swing that has at least one OTHER swing (any recency) within
   43|     `tolerance_atr * atr` of its price — i.e. the most recent member of an equal-highs/lows
   44|     cluster. `swings` is most-recent-first (from `collect_causal_swings`)."""
   45|     if atr is None or atr <= 0 or len(swings) < 2:
   46|         return None
   47|     band = tolerance_atr * atr
   48|     for i, s in enumerate(swings):
   49|         for other in swings[i + 1:]:
   50|             if abs(s.price - other.price) <= band:
   51|                 return s   # s is the more recent of the pair (swings is most-recent-first)
   52|     return None

### features.smc.levels:eqh_eql_present  (src/features/smc/levels.py:67-74)
   67| def eqh_eql_present(
   68|     window: "Sequence[Candle]", k: int, atr: float, *, tolerance_atr: float = 0.1, max_swings: int = 8,
   69| ) -> tuple[float, float]:
   70|     """FM-101 / FM-102 (schema v7.0): (eqh_present, eql_present) — 1.0 where an equal-highs /
   71|     equal-lows cluster exists (same finder as eqh_eql_distance), else 0.0. Separates "no cluster"
   72|     from "price on the level", which the distances report identically as 0.0."""
   73|     eqh, eql = find_equal_clusters(window, k, atr, tolerance_atr=tolerance_atr, max_swings=max_swings)
   74|     return (1.0 if eqh is not None else 0.0), (1.0 if eql is not None else 0.0)
STUBS (callees outside this flow - signature + first docstring line only)
- features.smc.breaker:find_active_breaker  src/features/smc/breaker.py:25  `def find_active_breaker(`  - The most recent un-retested breaker as of `window[-1]`. A breaker exists once an OB's
- features.smc.mitigation:find_active_mitigation_block  src/features/smc/mitigation.py:25  `def find_active_mitigation_block(`  - The body-only inner zone of the most recent OB origin whose OUTER zone has already been
- features.smc._geometry:signed_atr_distance  src/features/smc/_geometry.py:104  `def signed_atr_distance(close: float, zone_edge: float, atr: float, *, favorable_sign: int) -> float:`  - ATR-normalized, tanh-bounded signed distance from `close` to `zone_edge`.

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


============================== PACKET A-0212 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0212 (tier A) - root features.feature_pipeline:FeaturePipeline.run
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): find_active_fvg -> _find_fvg_events -> breaker_distance [i] -> find_active_breaker -> mitigation_block_distance [i] -> find_active_mitigation_block -> order_block_present [i] -> fvg_present [i]
- Called from: features.feature_pipeline:FeaturePipeline.compute_smc_features, features.smc.breaker:breaker_present, features.smc.fvg:fvg_distance, features.smc.mitigation:mitigation_block_present, runtime.bar_structure_snapshot:BarStructureEmitter._smc_block
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### features.smc.fvg:find_active_fvg  (src/features/smc/fvg.py:40-57)
   40| def find_active_fvg(window: "Sequence[Candle]") -> Optional[Zone]:
   41|     """The most recent UNFILLED FVG as of `window[-1]`. Pure; only inspects `window`."""
   42|     bars = list(window)
   43|     if len(bars) < 3:
   44|         return None
   45|     zones = _find_fvg_events(bars)
   46|     for zone in reversed(zones):
   47|         # Bars strictly after the gap's formation (the zone forms once bars[i+1] exists, so
   48|         # mitigation can only come from bars[i+2:] onward relative to the middle candle — find
   49|         # that position by index).
   50|         formed_pos = next((p for p, b in enumerate(bars) if b.index == zone.formed_at_index), None)
   51|         if formed_pos is None:
   52|             continue
   53|         later = bars[formed_pos + 2:]   # the gap-closing candle itself (i+1) does not "fill" it
   54|         mitigated = any(is_mitigated(zone, b) for b in later)
   55|         if not mitigated:
   56|             return zone
   57|     return None

### features.smc.fvg:_find_fvg_events  (src/features/smc/fvg.py:23-37)
   23| def _find_fvg_events(bars: "Sequence[Candle]") -> list[Zone]:
   24|     """All FVG zones formed in `bars`, oldest-first, regardless of fill status. A 3-candle
   25|     test evaluated at every interior position — no lookahead beyond the candle immediately
   26|     after the middle one, which by construction is already CLOSED once the middle candle's own
   27|     gap becomes detectable (the test needs `bars[i+1]` to exist)."""
   28|     zones: list[Zone] = []
   29|     n = len(bars)
   30|     for i in range(1, n - 1):
   31|         prev_high, prev_low = bars[i - 1].high, bars[i - 1].low
   32|         next_high, next_low = bars[i + 1].high, bars[i + 1].low
   33|         if prev_high < next_low:
   34|             zones.append(Zone(high=next_low, low=prev_high, formed_at_index=bars[i].index, bullish=True))
   35|         elif prev_low > next_high:
   36|             zones.append(Zone(high=prev_low, low=next_high, formed_at_index=bars[i].index, bullish=False))
   37|     return zones

### features.smc.breaker:breaker_distance  (src/features/smc/breaker.py:83-95)
   83| def breaker_distance(
   84|     window: "Sequence[Candle]", k: int, atr: float,
   85|     break_events: Optional[list[tuple[int, bool]]] = None,
   86| ) -> float:
   87|     """Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
   88|     active (un-retested) breaker's near edge. `0.0` if none exists."""
   89|     zone = find_active_breaker(window, k, break_events)
   90|     if zone is None:
   91|         return 0.0
   92|     close = window[-1].close
   93|     if zone.bullish:
   94|         return signed_atr_distance(close, zone.high, atr, favorable_sign=1)
   95|     return signed_atr_distance(close, zone.low, atr, favorable_sign=-1)

### features.smc.breaker:find_active_breaker  (src/features/smc/breaker.py:25-71)
   25| def find_active_breaker(
   26|     window: "Sequence[Candle]", k: int,
   27|     break_events: Optional[list[tuple[int, bool]]] = None,
   28| ) -> Optional[Zone]:
   29|     """The most recent un-retested breaker as of `window[-1]`. A breaker exists once an OB's
   30|     far edge is fully closed-through by a LATER bar (not the origin's own break bar); it stays
   31|     "active" until price retests (mitigates) the flipped zone. Pure; only inspects `window`.
   32| 
   33|     `break_events` is an optional PRECOMPUTED `_find_break_events(window, k)` result. It exists
   34|     only so a caller that needs several of the three break-event families on the SAME window
   35|     (order block / breaker / mitigation block) can pay for that scan once instead of three
   36|     times — `_find_break_events` is pure, so passing its own output back in is by construction
   37|     identical to recomputing it. Omitting it (the default) reproduces the original behaviour
   38|     bit-for-bit; `tests/test_smc_break_event_memo.py` pins that equivalence.
   39|     """
   40|     bars = list(window)
   41|     if not bars:
   42|         return None
   43|     events = _find_break_events(bars, k) if break_events is None else break_events
   44|     for break_pos, bullish in reversed(events):
   45|         origin_pos = _origin_candle(bars, break_pos, bullish)
   46|         if origin_pos is None:
   47|             continue
   48|         origin = bars[origin_pos]
   49|         ob_zone = Zone(high=origin.high, low=origin.low, formed_at_index=origin.index, bullish=bullish)
   50|         # Full violation: a later bar CLOSES beyond the OB's far edge (opposite of the OB's
   51|         # own favorable side) -- for a bullish OB the far edge is its low; for a bearish OB
   52|         # the far edge is its high.
   53|         violated_at: Optional[int] = None
   54|         for p in range(origin_pos + 1, len(bars)):
   55|             c = bars[p]
   56|             if bullish and c.close < ob_zone.low:
   57|                 violated_at = p
   58|                 break
   59|             if (not bullish) and c.close > ob_zone.high:
   60|                 violated_at = p
   61|                 break
   62|         if violated_at is None:
   63|             continue   # never broken -> not a breaker (still a live OB, order_block.py's domain)
   64|         breaker_zone = Zone(
   65|             high=ob_zone.high, low=ob_zone.low, formed_at_index=ob_zone.formed_at_index,
   66|             bullish=not bullish,   # polarity flip
   67|         )
   68|         retested = any(is_mitigated(breaker_zone, b) for b in bars[violated_at + 1:])
   69|         if not retested:
   70|             return breaker_zone
   71|     return None

### features.smc.mitigation:mitigation_block_distance  (src/features/smc/mitigation.py:76-88)
   76| def mitigation_block_distance(
   77|     window: "Sequence[Candle]", k: int, atr: float,
   78|     break_events: Optional[list[tuple[int, bool]]] = None,
   79| ) -> float:
   80|     """Signed, ATR-normalized, tanh-bounded distance from `window[-1].close` to the nearest
   81|     live mitigation block's near edge. `0.0` if none exists."""
   82|     zone = find_active_mitigation_block(window, k, break_events)
   83|     if zone is None:
   84|         return 0.0
   85|     close = window[-1].close
   86|     if zone.bullish:
   87|         return signed_atr_distance(close, zone.high, atr, favorable_sign=1)
   88|     return signed_atr_distance(close, zone.low, atr, favorable_sign=-1)

### features.smc.mitigation:find_active_mitigation_block  (src/features/smc/mitigation.py:25-64)
   25| def find_active_mitigation_block(
   26|     window: "Sequence[Candle]", k: int,
   27|     break_events: Optional[list[tuple[int, bool]]] = None,
   28| ) -> Optional[Zone]:
   29|     """The body-only inner zone of the most recent OB origin whose OUTER zone has already been
   30|     touched at least once (mitigation "in progress") and whose INNER (body) zone has not yet
   31|     itself been fully entered. Pure; only inspects `window`.
   32| 
   33|     `break_events` is an optional PRECOMPUTED `_find_break_events(window, k)` result. It exists
   34|     only so a caller that needs several of the three break-event families on the SAME window
   35|     (order block / breaker / mitigation block) can pay for that scan once instead of three
   36|     times — `_find_break_events` is pure, so passing its own output back in is by construction
   37|     identical to recomputing it. Omitting it (the default) reproduces the original behaviour
   38|     bit-for-bit; `tests/test_smc_break_event_memo.py` pins that equivalence.
   39|     """
   40|     bars = list(window)
   41|     if not bars:
   42|         return None
   43|     events = _find_break_events(bars, k) if break_events is None else break_events
   44|     for break_pos, bullish in reversed(events):
   45|         origin_pos = _origin_candle(bars, break_pos, bullish)
   46|         if origin_pos is None:
   47|             continue
   48|         origin = bars[origin_pos]
   49|         outer = Zone(high=origin.high, low=origin.low, formed_at_index=origin.index, bullish=bullish)
   50|         # Scan from the CONFIRMING BREAK, not the origin — see order_block.py's identical
   51|         # fix: the break candle itself almost always overlaps the origin's range.
   52|         later = bars[break_pos + 1:]
   53|         outer_touched = any(is_mitigated(outer, b) for b in later)
   54|         if not outer_touched:
   55|             continue   # outer zone not yet touched -> mitigation block not yet "live"
   56|         body_high = max(origin.open, origin.close)
   57|         body_low = min(origin.open, origin.close)
   58|         if body_high <= body_low:
   59|             continue   # degenerate (doji with open==close) -- no usable inner zone
   60|         inner = Zone(high=body_high, low=body_low, formed_at_index=origin.index, bullish=bullish)
   61|         inner_touched = any(is_mitigated(inner, b) for b in later)
   62|         if not inner_touched:
   63|             return inner
   64|     return None

### features.smc.order_block:order_block_present  (src/features/smc/order_block.py:91-98)
   91| def order_block_present(
   92|     window: "Sequence[Candle]", k: int,
   93|     break_events: Optional[list[tuple[int, bool]]] = None,
   94| ) -> float:
   95|     """FM-097 (schema v7.0): 1.0 if an active (unmitigated) order block exists as of `window[-1]`,
   96|     else 0.0. Separates "no zone" from "price on the zone edge", which order_block_distance
   97|     reports identically as 0.0. Same finder, so present == 0.0 implies distance == 0.0."""
   98|     return 1.0 if find_active_order_block(window, k, break_events) is not None else 0.0
STUBS (callees outside this flow - signature + first docstring line only)
- features.smc._geometry:is_mitigated  src/features/smc/_geometry.py:118  `def is_mitigated(zone: Zone, candle: "Candle") -> bool:`  - A zone is mitigated once price has traded back INTO it (any overlap), regardless of
- features.smc._geometry:signed_atr_distance  src/features/smc/_geometry.py:104  `def signed_atr_distance(close: float, zone_edge: float, atr: float, *, favorable_sign: int) -> float:`  - ATR-normalized, tanh-bounded signed distance from `close` to `zone_edge`.
- features.smc.order_block:_find_break_events  src/features/smc/order_block.py:40  `def _find_break_events(bars: "Sequence[Candle]", k: int) -> list[tuple[int, bool]]:`  - All (position, bullish) structural-break events in `bars`, oldest-first. A break at
- features.smc.order_block:_origin_candle  src/features/smc/order_block.py:25  `def _origin_candle(bars: "Sequence[Candle]", break_pos: int, bullish: bool) -> Optional[int]:`  - Scan backward from `break_pos - 1` for the nearest opposite-colored candle (the OB
- features.smc.order_block:find_active_order_block  src/features/smc/order_block.py:55  `def find_active_order_block(`  - The most recent UNMITIGATED order block as of `window[-1]`. Pure; only inspects
TRIVIAL (omitted, <= 4 lines): fvg_present

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
features.smc._geometry.Zone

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

