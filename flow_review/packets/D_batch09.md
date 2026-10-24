EPIC-86 TIER D batch 09 (wave D1): 7 flows, ~1493 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0334 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0334 (tier D) - root scripts.governance.who_numeric_dependency_census:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _iter_repo_text_files -> equivalent_authorities [i] -> eligibility_ruleset [i] -> classify_all [i] -> information_loss_for -> build_readiness [i] -> render_md [i]
- Called from: scripts.governance.who_numeric_dependency_census:discover_consumers, scripts.governance.who_numeric_dependency_census:main, scripts.governance.who_numeric_dependency_census:scan

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.who_numeric_dependency_census:_iter_repo_text_files  (scripts/governance/who_numeric_dependency_census.py:163-199)
  163| def _iter_repo_text_files() -> list[Path]:
  164|     roots = [
  165|         _REPO / "src",
  166|         _REPO / "tests",
  167|         _REPO / "scripts",
  168|         _REPO / "docs",
  169|         _REPO / "configs",
  170|         _REPO / ".github",
  171|         _REPO / "tools",
  172|         _REPO / "notebooks",
  173|     ]
  174|     files: list[Path] = []
  175|     seen: set[str] = set()
  176|     for r in roots:
  177|         if not r.exists():
  178|             continue
  179|         if r.is_file():
  180|             cand = [r]
  181|         else:
  182|             cand = [p for p in r.rglob("*") if p.is_file()]
  183|         for p in cand:
  184|             if p.suffix.lower() not in _TEXT_EXTS:
  185|                 continue
  186|             if any(x in p.parts for x in (".git", "node_modules", "__pycache__")):
  187|                 continue
  188|             rp = str(p.resolve())
  189|             if rp in seen:
  190|                 continue
  191|             seen.add(rp)
  192|             files.append(p)
  193|     for p in _REPO.iterdir():
  194|         if p.is_file() and p.suffix.lower() in _TEXT_EXTS:
  195|             rp = str(p.resolve())
  196|             if rp not in seen:
  197|                 seen.add(rp)
  198|                 files.append(p)
  199|     return files

### scripts.governance.who_numeric_dependency_census:equivalent_authorities  (scripts/governance/who_numeric_dependency_census.py:605-682)
  605| def equivalent_authorities(decls: list[dict[str, Any]]) -> dict[str, dict]:
  606|     """Phase 4 — map each declaration to HOW / CRTConfig / code counterparts."""
  607|     from config_layer.crt_engine_v2 import CRTConfig
  608|     from config_layer.production_config import get_active_version
  609| 
  610|     ver = get_active_version()
  611|     prod_path = _REPO / "configs" / "production" / f"{ver}.json"
  612|     prod = json.loads(prod_path.read_text(encoding="utf-8"))
  613|     params = prod.get("params") or {}
  614|     crt_engine = prod.get("crt_engine") or {}
  615| 
  616|     code_defaults: dict[str, Any] = {}
  617|     for f in dataclasses.fields(CRTConfig):
  618|         if f.default is not dataclasses.MISSING:
  619|             code_defaults[f.name] = f.default
  620|         elif f.default_factory is not dataclasses.MISSING:  # type: ignore[misc]
  621|             try:
  622|                 code_defaults[f.name] = f.default_factory()  # type: ignore[misc]
  623|             except Exception:
  624|                 code_defaults[f.name] = "<factory>"
  625|     code_fields = set(code_defaults)
  626| 
  627|     out: dict[str, dict] = {}
  628|     for d in decls:
  629|         k = d["yaml_key"]
  630|         on_crt = k in code_fields
  631|         crt_def = _jsonable(code_defaults.get(k)) if on_crt else None
  632|         how_params = params.get(k, None)
  633|         how_engine = crt_engine.get(k, None)
  634|         if how_params is not None:
  635|             how_path = f"params.{k}"
  636|             how_val = _jsonable(how_params)
  637|         elif how_engine is not None:
  638|             how_path = f"crt_engine.{k}"
  639|             how_val = _jsonable(how_engine)
  640|         else:
  641|             how_path = None
  642|             how_val = None
  643| 
  644|         # Strict semantic identity: NOT claimed from name/value match alone
  645|         semantic_identity_proven = "NO"
  646|         proof_basis = (
  647|             "Same key name and/or equal numeric value does not prove semantic identity "
  648|             "under census rules. Field is on CRTConfig schema" if on_crt else
  649|             "Key not present as CRTConfig field; semantic mapping unproven"
  650|         )
  651|         if not on_crt:
  652|             proof_basis = (
  653|                 f"Key {k!r} not a CRTConfig field in current schema — "
  654|                 "no proven HOW field binding via CRTConfig"
  655|             )
  656| 
  657|         out[d["declaration_id"]] = {
  658|             "equivalent_how_path": how_path,
  659|             "equivalent_how_value": how_val,
  660|             "how_params_value": _jsonable(how_params),
  661|             "how_crt_engine_value": _jsonable(how_engine),
  662|             "crtconfig_field": k if on_crt else None,
  663|             "crtconfig_default": crt_def,
  664|             "on_crtconfig": on_crt,
  665|             "equivalent_what_id": None,
  666|             "equivalent_formula_owner": None,
  667|             "equivalent_code_constant": (
  668|                 f"CRTConfig.{k} default" if on_crt else None
  669|             ),
  670|             "semantic_identity_proven": semantic_identity_proven,
  671|             "proof_basis": proof_basis,
  672|             "who_equals_crtconfig_seed": (
  673|                 on_crt
  674|                 and d["numeric_value"] is not None
  675|                 and _jsonable(d["numeric_value"]) == _jsonable(crt_def)
  676|             ),
  677|             "who_equals_active_how": (
  678|                 how_val is not None
  679|                 and _jsonable(d["numeric_value"]) == _jsonable(how_val)
  680|             ),
  681|         }
  682|     return out

### scripts.governance.who_numeric_dependency_census:eligibility_ruleset  (scripts/governance/who_numeric_dependency_census.py:754-876)
  754| def eligibility_ruleset() -> list[dict[str, Any]]:
  755|     """Phase 7 — freeze evidence-derived rules (no cleanup presumption)."""
  756|     return [
  757|         {
  758|             "rule_id": "R-01",
  759|             "rule_statement": (
  760|                 "Absence of production-runtime consumption of a WHO numeric value does not "
  761|                 "authorize removal or cleanup eligibility."
  762|             ),
  763|             "evidence_that_required_rule": (
  764|                 "OCC-09 NO_PRODUCTION_RUNTIME_VALUE_CONSUMER + OCC-04/05/07 value consumers "
  765|                 "show non-runtime information surfaces still exist"
  766|             ),
  767|             "consumer_classes_addressed": [
  768|                 "NO_PRODUCTION_RUNTIME_VALUE_CONSUMER",
  769|                 "GOVERNANCE_SURPLUS_CENSUS",
  770|                 "DOCUMENTATION_GOVERNANCE_SURFACE",
  771|             ],
  772|             "information_loss_risk_addressed": "scanner/docs/comparison loss despite runtime survival",
  773|             "counterexample_prevented": "treating IC-008 HOW-only runtime proof as deletion license",
  774|         },
  775|         {
  776|             "rule_id": "R-02",
  777|             "rule_statement": (
  778|                 "Presence of an equivalent HOW path or equal CRTConfig seed value does not "
  779|                 "prove the WHO value is redundant or safe to remove."
  780|             ),
  781|             "evidence_that_required_rule": (
  782|                 "Phase-4 semantic_identity_proven remains NO under name/value non-equivalence rules; "
  783|                 "IC-008 disposition PRESERVE_NO_ACTION for six drifts"
  784|             ),
  785|             "consumer_classes_addressed": ["GOVERNANCE_SURPLUS_CENSUS", "DRIFT_ADJUDICATION_ARTIFACT"],
  786|             "information_loss_risk_addressed": "loss of independent WHO-side comparison term",
  787|             "counterexample_prevented": "equating value equality with deletability",
  788|         },
  789|         {
  790|             "rule_id": "R-03",
  791|             "rule_statement": (
  792|                 "Key-only consumers authorize key retention analysis only; they do not prove "
  793|                 "numeric value removal safety."
  794|             ),
  795|             "evidence_that_required_rule": (
  796|                 "THRESHOLD_KEY_SET_TEST consumes keys and explicitly refuses value pins"
  797|             ),
  798|             "consumer_classes_addressed": ["THRESHOLD_KEY_SET_TEST"],
  799|             "information_loss_risk_addressed": "confusing key inventory with value authority",
  800|             "counterexample_prevented": "KEEP_KEY_REMOVE_VALUE without value-consumer closure",
  801|         },
  802|         {
  803|             "rule_id": "R-04",
  804|             "rule_statement": (
  805|                 "If any governance scanner, dependency census, or drift artifact consumes the "
  806|                 "numeric value, SAFE_TO_REMOVE_VALUE is forbidden until those surfaces are "
  807|                 "explicitly re-specified without the value (out of scope here)."
  808|             ),
  809|             "evidence_that_required_rule": (
  810|                 "OCC-04 GOVERNANCE_SURPLUS_CENSUS and OCC-05 DEPENDENCY_CENSUS_SELF read values"
  811|             ),
  812|             "consumer_classes_addressed": [
  813|                 "GOVERNANCE_SURPLUS_CENSUS",
  814|                 "DEPENDENCY_CENSUS_SELF",
  815|                 "DRIFT_ADJUDICATION_ARTIFACT",
  816|             ],
  817|             "information_loss_risk_addressed": "census continuity / comparison capability",
  818|             "counterexample_prevented": "stripping values while frozen census tests still expect them",
  819|         },
  820|         {
  821|             "rule_id": "R-05",
  822|             "rule_statement": (
  823|                 "If unknown_loss_risk is YES or any required information surface is unproven, "
  824|                 "classification must be UNPROVEN with disposition PRESERVE_NO_ACTION."
  825|             ),
  826|             "evidence_that_required_rule": (
  827|                 "Phase-5 marks unknown_loss_risk=YES for residual future readers and "
  828|                 "unproven 'reference' role of WHO numbers"
  829|             ),
  830|             "consumer_classes_addressed": ["DOCUMENTATION_GOVERNANCE_SURFACE", "WHO_WHOLE_FILE_LOADER"],
  831|             "information_loss_risk_addressed": "unknown residual information",
  832|             "counterexample_prevented": "converting incomplete evidence into cleanup permission",
  833|         },
  834|         {
  835|             "rule_id": "R-06",
  836|             "rule_statement": (
  837|                 "KEEP_AS_NONAUTHORITATIVE_REFERENCE requires proof that the WHO value is a "
  838|                 "required non-runtime information function — mere usefulness or descriptive "
  839|                 "appearance is insufficient."
  840|             ),
  841|             "evidence_that_required_rule": (
  842|                 "Docs/scanners cite values, but no repository contract declares WHO numeric "
  843|                 "defaults as a required reference surface (tests disclaim value authority)"
  844|             ),
  845|             "consumer_classes_addressed": ["DOCUMENTATION_GOVERNANCE_SURFACE"],
  846|             "information_loss_risk_addressed": "over-claiming reference necessity",
  847|             "counterexample_prevented": "inferring KEEP_AS_NONAUTHORITATIVE_REFERENCE from prose alone",
  848|         },
  849|         {
  850|             "rule_id": "R-07",
  851|             "rule_statement": (
  852|                 "MIGRATION_REQUIRED requires an identified existing destination authority and "
  853|                 "a proven need to move the information surface; this census does not invent "
  854|                 "destinations or a fourth YAML."
  855|             ),
  856|             "evidence_that_required_rule": (
  857|                 "HOW/CRTConfig already hold runtime numbers; no proven requirement to migrate "
  858|                 "WHO descriptive numbers into them"
  859|             ),
  860|             "consumer_classes_addressed": ["NO_PRODUCTION_RUNTIME_VALUE_CONSUMER"],
  861|             "information_loss_risk_addressed": "false migration pressure",
  862|             "counterexample_prevented": "creating fourth YAML or forced migration theater",
  863|         },
  864|         {
  865|             "rule_id": "R-08",
  866|             "rule_statement": (
  867|                 "IC-001 READY requires every detection.defaults declaration to have a proven "
  868|                 "mutation path with zero UNPROVEN / unresolved dynamic risk; likewise IC-002 "
  869|                 "for thresholds. Incomplete indirect-consumer search forces both to NO."
  870|             ),
  871|             "evidence_that_required_rule": "Task readiness definition + IC-008 PRESERVE_NO_ACTION precedent",
  872|             "consumer_classes_addressed": ["ALL"],
  873|             "information_loss_risk_addressed": "premature IC execution",
  874|             "counterexample_prevented": "declaring IC-001/IC-002 ready without deletion-safety proof",
  875|         },
  876|     ]

### scripts.governance.who_numeric_dependency_census:classify_all  (scripts/governance/who_numeric_dependency_census.py:879-928)
  879| def classify_all(
  880|     decls: list[dict[str, Any]],
  881|     consumers: list[dict],
  882|     eq_map: dict[str, dict],
  883|     rules: list[dict],
  884| ) -> list[dict[str, Any]]:
  885|     """Phase 8 — apply frozen rules mechanically."""
  886|     by_decl: dict[str, list[dict]] = {d["declaration_id"]: [] for d in decls}
  887|     for c in consumers:
  888|         by_decl[c["declaration_id"]].append(c)
  889| 
  890|     rule_ids = [r["rule_id"] for r in rules]
  891|     classified: list[dict[str, Any]] = []
  892| 
  893|     for d in decls:
  894|         cons = by_decl[d["declaration_id"]]
  895|         eq = eq_map[d["declaration_id"]]
  896|         loss = information_loss_for(d, eq, cons)
  897| 
  898|         # Mechanical application of R-01..R-07 → UNPROVEN default
  899|         # SAFE_TO_REMOVE blocked by R-04 (value consumers) + R-05 (unknown_loss_risk)
  900|         # KEEP_KEY_REMOVE_VALUE blocked by R-03/R-04 (value not proven removable)
  901|         # KEEP_AS_NONAUTHORITATIVE_REFERENCE blocked by R-06 (required role unproven)
  902|         # MIGRATION_REQUIRED blocked by R-07 (no proven migration need/destination)
  903|         classification = "UNPROVEN"
  904|         disposition = "PRESERVE_NO_ACTION"
  905|         applied = list(rule_ids)
  906|         rationale = (
  907|             "Value consumers exist (governance census/self/docs/drift). "
  908|             "Runtime non-consumption proven but insufficient (R-01). "
  909|             "Semantic identity unproven (R-02). "
  910|             "unknown_loss_risk=YES (R-05). "
  911|             "Required reference role unproven (R-06). "
  912|             "No migration mandate (R-07)."
  913|         )
  914| 
  915|         classified.append(
  916|             {
  917|                 **d,
  918|                 "consumer_ids": [c["consumer_id"] for c in cons],
  919|                 "consumer_classes": sorted({c["consumer_class"] for c in cons}),
  920|                 "equivalent_authority": eq,
  921|                 "information_loss": loss,
  922|                 "eligibility_rules_applied": applied,
  923|                 "classification": classification,
  924|                 "disposition": disposition,
  925|                 "classification_rationale": rationale,
  926|             }
  927|         )
  928|     return classified

### scripts.governance.who_numeric_dependency_census:information_loss_for  (scripts/governance/who_numeric_dependency_census.py:685-751)
  685| def information_loss_for(
  686|     d: dict[str, Any],
  687|     eq: dict[str, Any],
  688|     consumers_for: list[dict[str, Any]],
  689| ) -> dict[str, Any]:
  690|     """Phase 5 — what disappears if only the WHO numeric value is removed."""
  691|     value_consumers = [c for c in consumers_for if c.get("consumes_value")]
  692|     key_consumers = [c for c in consumers_for if c.get("consumes_key")]
  693| 
  694|     surfaces = {
  695|         "runtime_behavior": "SURVIVES",
  696|         "schema_validity_state_contracts": "SURVIVES",
  697|         "topology_validity": "SURVIVES",
  698|         "key_name_navigation": (
  699|             "SURVIVES_IF_KEY_RETAINED" if d["parent_block"] == "thresholds" else "N_A_OR_SEPARATE_CONFIG_KEYS"
  700|         ),
  701|         "human_readable_reference_value": "LOST_FROM_WHO",
  702|         "historical_comparison_surface": "LOST",
  703|         "test_fixture_information": "SURVIVES",  # fixtures don't pin WHO values
  704|         "scanner_input": "LOST_OR_CHANGED",
  705|         "census_continuity": "LOST_OR_CHANGED",
  706|         "artifact_generation_input": "LOST_OR_CHANGED",
  707|         "default_reference_semantics": "UNPROVEN_ROLE",
  708|         "model_description_completeness": "REDUCED_IN_WHO",
  709|         "cross_authority_comparison_capability": "LOST",
  710|         "unknown_information": "POSSIBLE",
  711|     }
  712| 
  713|     lost = [
  714|         "WHO-side numeric literal at yaml_path",
  715|         "surplus-census value comparison side for this declaration",
  716|         "dependency-census value field",
  717|         "human WHO reference number (if readers used WHO as a mirror of code seeds)",
  718|     ]
  719|     survives = []
  720|     if eq.get("on_crtconfig"):
  721|         survives.append(f"CRTConfig seed CRTConfig.{d['yaml_key']}={eq.get('crtconfig_default')}")
  722|     if eq.get("equivalent_how_path"):
  723|         survives.append(f"active HOW {eq['equivalent_how_path']}={eq.get('equivalent_how_value')}")
  724|     else:
  725|         survives.append(
  726|             "No active HOW key present for this declaration — "
  727|             "runtime uses CRTConfig seed/profile merge when field exists"
  728|         )
  729|     survives.append("state_contracts / Phase-Topology unchanged")
  730|     survives.append("production runtime path unchanged (HOW-only)")
  731| 
  732|     return {
  733|         "information_surfaces": surfaces,
  734|         "information_lost_if_value_removed": lost,
  735|         "information_survives_elsewhere": survives,
  736|         "surviving_authority": (
  737|             "HOW (when present) + CRTConfig seed (when field exists) + CODE consumers of CRTConfig"
  738|         ),
  739|         "survival_proof": (
  740|             "production_config loads HOW; CRTConfig dataclass holds seeds; "
  741|             "engine uses self.config — not WHO YAML values"
  742|         ),
  743|         "unknown_loss_risk": "YES",  # residual: future readers / session misread inverse
  744|         "value_consumer_count": len(value_consumers),
  745|         "key_consumer_count": len(key_consumers),
  746|         "notes": (
  747|             "Absence of production runtime consumption proven for WHO values; "
  748|             "non-runtime scanner/docs/comparison loss is proven if values removed. "
  749|             "Role of WHO value as required reference is NOT proven."
  750|         ),
  751|     }

### scripts.governance.who_numeric_dependency_census:build_readiness  (scripts/governance/who_numeric_dependency_census.py:931-964)
  931| def build_readiness(classified: list[dict], indirect: dict) -> dict[str, Any]:
  932|     """Phase 9."""
  933|     det = [d for d in classified if d["ic_bucket"] == "IC-001"]
  934|     thr = [d for d in classified if d["ic_bucket"] == "IC-002"]
  935| 
  936|     def ready(subset: list[dict]) -> str:
  937|         if indirect.get("status") != "COMPLETE":
  938|             return "NO"
  939|         if any(d["classification"] == "UNPROVEN" for d in subset):
  940|             return "NO"
  941|         if any(d["information_loss"].get("unknown_loss_risk") == "YES" for d in subset):
  942|             return "NO"
  943|         # would need all SAFE_TO_REMOVE or KEEP_KEY_REMOVE_VALUE with proof
  944|         if not subset:
  945|             return "NO"
  946|         if all(
  947|             d["classification"] in {"SAFE_TO_REMOVE_VALUE", "KEEP_KEY_REMOVE_VALUE"}
  948|             for d in subset
  949|         ):
  950|             return "YES"
  951|         return "NO"
  952| 
  953|     return {
  954|         "ic001_readiness": ready(det),
  955|         "ic002_readiness": ready(thr),
  956|         "ic001_declaration_count": len(det),
  957|         "ic002_declaration_count": len(thr),
  958|         "ic001_unproven_count": sum(1 for d in det if d["classification"] == "UNPROVEN"),
  959|         "ic002_unproven_count": sum(1 for d in thr if d["classification"] == "UNPROVEN"),
  960|         "rationale": (
  961|             "All 57 declarations classify UNPROVEN under evidence-derived rules R-01..R-07; "
  962|             "indirect search COMPLETE but does not grant cleanup. IC-001/IC-002 stay NO."
  963|         ),
  964|     }

### scripts.governance.who_numeric_dependency_census:render_md  (scripts/governance/who_numeric_dependency_census.py:1160-1277)
 1160| def render_md(doc: dict[str, Any]) -> str:
 1161|     s = doc["population_summary"]
 1162|     cs = doc["classification_summary"]
 1163|     css = doc["consumer_search_summary"]
 1164|     lines = [
 1165|         f"# WHO Numeric Dependency Census ({doc['date']})",
 1166|         "",
 1167|         "| Field | Value |",
 1168|         "|---|---|",
 1169|         f"| Schema | `{doc['schema']}` |",
 1170|         f"| Status | **{doc['status']}** |",
 1171|         f"| ACTIVE_VERSION | `{doc['active_version']}` |",
 1172|         f"| Machine ledger | [`{JSON_PATH.name}`]({JSON_PATH.name}) |",
 1173|         f"| Authority | {doc['authority']} |",
 1174|         "",
 1175|         "## Population",
 1176|         "",
 1177|         f"- WHO_NUMERIC_DECLARATION_COUNT = **{s['WHO_NUMERIC_DECLARATION_COUNT']}**",
 1178|         f"- DETECTION_DEFAULT_COUNT = **{s['DETECTION_DEFAULT_COUNT']}** (IC-001 bucket)",
 1179|         f"- THRESHOLD_COUNT = **{s['THRESHOLD_COUNT']}** (IC-002 bucket)",
 1180|         f"- Matches surplus census SUR-001+SUR-002 = **{s['population_matches_surplus_census']}**",
 1181|         "",
 1182|         "## Observed consumer class registry (frozen before classification)",
 1183|         "",
 1184|         "| ID | Class | Removal risk |",
 1185|         "|---|---|---|",
 1186|     ]
 1187|     for c in doc["observed_consumer_class_registry"]:
 1188|         lines.append(
 1189|             f"| {c['class_id']} | `{c['class_name']}` | {c['removal_risk']} |"
 1190|         )
 1191|     lines += [
 1192|         "",
 1193|         "## Consumer search summary",
 1194|         "",
 1195|         f"- OBSERVED_CONSUMER_CLASS_COUNT = {css['OBSERVED_CONSUMER_CLASS_COUNT']}",
 1196|         f"- DIRECT_CONSUMER_COUNT = {css['DIRECT_CONSUMER_COUNT']}",
 1197|         f"- INDIRECT_CONSUMER_COUNT = {css['INDIRECT_CONSUMER_COUNT']}",
 1198|         f"- VALUE_CONSUMING_EDGE_COUNT = {css['VALUE_CONSUMING_EDGE_COUNT']}",
 1199|         f"- NO_VALUE_CONSUMER_DECLARATION_COUNT = {css['NO_VALUE_CONSUMER_DECLARATION_COUNT']}",
 1200|         f"- UNKNOWN_DYNAMIC_CONSUMER_COUNT = {css['UNKNOWN_DYNAMIC_CONSUMER_COUNT']}",
 1201|         f"- INDIRECT_CONSUMER_SEARCH_STATUS = **{doc['indirect_consumer_search']['status']}**",
 1202|         "",
 1203|         "## Eligibility ruleset (frozen before classification)",
 1204|         "",
 1205|     ]
 1206|     for r in doc["eligibility_ruleset"]:
 1207|         lines.append(f"### {r['rule_id']}")
 1208|         lines.append("")
 1209|         lines.append(r["rule_statement"])
 1210|         lines.append("")
 1211|         lines.append(f"- Evidence: {r['evidence_that_required_rule']}")
 1212|         lines.append(f"- Counterexample prevented: {r['counterexample_prevented']}")
 1213|         lines.append("")
 1214|     lines += [
 1215|         "## Classification summary",
 1216|         "",
 1217|         f"- SAFE_TO_REMOVE_VALUE = {cs['SAFE_TO_REMOVE_VALUE']}",
 1218|         f"- KEEP_KEY_REMOVE_VALUE = {cs['KEEP_KEY_REMOVE_VALUE']}",
 1219|         f"- KEEP_AS_NONAUTHORITATIVE_REFERENCE = {cs['KEEP_AS_NONAUTHORITATIVE_REFERENCE']}",
 1220|         f"- MIGRATION_REQUIRED = {cs['MIGRATION_REQUIRED']}",
 1221|         f"- UNPROVEN = {cs['UNPROVEN']}",
 1222|         f"- PRESERVE_NO_ACTION = {cs['PRESERVE_NO_ACTION']}",
 1223|         "",
 1224|         "## Equivalent authority",
 1225|         "",
 1226|         f"- SEMANTIC_IDENTITY_PROVEN_COUNT = {doc['equivalent_authority_summary']['SEMANTIC_IDENTITY_PROVEN_COUNT']}",
 1227|         f"- SEMANTIC_IDENTITY_UNPROVEN_COUNT = {doc['equivalent_authority_summary']['SEMANTIC_IDENTITY_UNPROVEN_COUNT']}",
 1228|         "",
 1229|         "## Information-loss headline",
 1230|         "",
 1231|         doc["information_loss_summary"]["headline"],
 1232|         "",
 1233|         "## IC readiness",
 1234|         "",
 1235|         f"- IC001_READY = **{doc['ic001_readiness']}**",
 1236|         f"- IC002_READY = **{doc['ic002_readiness']}**",
 1237|         f"- Detail: {doc['readiness_detail']['rationale']}",
 1238|         "",
 1239|         "## Invariants",
 1240|         "",
 1241|     ]
 1242|     for k, v in doc["invariants"].items():
 1243|         lines.append(f"- {k} = {v}")
 1244|     lines += [
 1245|         "",
 1246|         "## Unresolved gaps",
 1247|         "",
 1248|     ]
 1249|     for g in doc["unresolved_gaps"]:
 1250|         lines.append(f"- {g}")
 1251|     lines += [
 1252|         "",
 1253|         "## Declaration index (compact)",
 1254|         "",
 1255|         "| ID | Path | Value | Class | Disposition |",
 1256|         "|---|---|---|---|---|",
 1257|     ]
 1258|     for d in doc["declarations"]:
 1259|         val = d["numeric_value"]
 1260|         if isinstance(val, (dict, list)):
 1261|             val_s = json.dumps(val, separators=(",", ":"))[:40]
 1262|         else:
 1263|             val_s = repr(val)
 1264|         lines.append(
 1265|             f"| {d['declaration_id']} | `{d['yaml_path']}` | {val_s} | "
 1266|             f"{d['classification']} | {d['disposition']} |"
 1267|         )
 1268|     lines += [
 1269|         "",
 1270|         "## Next step",
 1271|         "",
 1272|         "Stop — do not execute IC-001/IC-002. If cleanup is later desired, first redesign "
 1273|         "governance scanners/census to not require WHO numeric values, then re-run this "
 1274|         "dependency census until classifications leave UNPROVEN.",
 1275|         "",
 1276|     ]
 1277|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- scripts.governance.who_numeric_dependency_census:_jsonable  scripts/governance/who_numeric_dependency_census.py:71  `def _jsonable(v: Any) -> Any:`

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


============================== PACKET D-0335#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0335#1/2 (tier D) - root scripts.governance.who_numeric_dependency_census:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> scan -> enumerate_declarations -> _load_yaml -> _jsonable -> _find_source_line -> verify_population_vs_surplus -> discover_consumers
- Called from: scripts.governance.who_numeric_dependency_census:equivalent_authorities

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.who_numeric_dependency_census:discover_consumers  (scripts/governance/who_numeric_dependency_census.py:202-602)  [WINDOW 202-551 of a 401-line function: names defined above line 202 are out of view - list them under Need to see, do not guess]
  202| def discover_consumers(decls: list[dict[str, Any]]) -> tuple[list[dict], list[dict], dict]:
  203|     """
  204|     Phases 2–3, 6 — discover consumers then derive class registry.
  205| 
  206|     Search strategy (not key-grep alone):
  207|       - whole-file active_models loaders
  208|       - explicit thresholds / detection.defaults access
  209|       - key-set consumers
  210|       - governance scanners
  211|       - docs / artifacts
  212|       - residual dynamic patterns
  213|     """
  214|     consumers: list[dict[str, Any]] = []
  215|     cid = 0
  216| 
  217|     def add(
  218|         *,
  219|         declaration_ids: list[str] | str,
  220|         consumer_class: str,
  221|         file: str,
  222|         line: int | None,
  223|         function_or_scope: str,
  224|         access_method: str,
  225|         direct_or_indirect: str,
  226|         runtime_or_nonruntime: str,
  227|         read_or_write: str,
  228|         behavior_if_value_removed: str,
  229|         evidence: str,
  230|         consumes_value: bool,
  231|         consumes_key: bool,
  232|     ) -> None:
  233|         nonlocal cid
  234|         ids = declaration_ids if isinstance(declaration_ids, list) else [declaration_ids]
  235|         for did in ids:
  236|             cid += 1
  237|             consumers.append(
  238|                 {
  239|                     "consumer_id": f"C-{cid:04d}",
  240|                     "declaration_id": did,
  241|                     "consumer_class": consumer_class,
  242|                     "file": file,
  243|                     "line": line,
  244|                     "function_or_scope": function_or_scope,
  245|                     "access_method": access_method,
  246|                     "direct_or_indirect": direct_or_indirect,
  247|                     "runtime_or_nonruntime": runtime_or_nonruntime,
  248|                     "read_or_write": read_or_write,
  249|                     "behavior_if_value_removed": behavior_if_value_removed,
  250|                     "evidence": evidence,
  251|                     "consumes_value": consumes_value,
  252|                     "consumes_key": consumes_key,
  253|                 }
  254|             )
  255| 
  256|     all_ids = [d["declaration_id"] for d in decls]
  257|     det_ids = [d["declaration_id"] for d in decls if d["parent_block"] == "detection.defaults"]
  258|     thr_ids = [d["declaration_id"] for d in decls if d["parent_block"] == "thresholds"]
  259|     key_to_ids: dict[str, list[str]] = {}
  260|     for d in decls:
  261|         key_to_ids.setdefault(d["yaml_key"], []).append(d["declaration_id"])
  262| 
  263|     # ── Explicit known consumers (source-audited) ─────────────────────────
  264|     add(
  265|         declaration_ids=all_ids,
  266|         consumer_class="WHO_WHOLE_FILE_LOADER",
  267|         file="src/config_layer/state_contract_loader.py",
  268|         line=63,
  269|         function_or_scope="load_and_validate_state_contracts / _load_yaml",
  270|         access_method="yaml.safe_load(active_models.yaml) then select state_contracts+valid_transitions",
  271|         direct_or_indirect="indirect",
  272|         runtime_or_nonruntime="runtime",
  273|         read_or_write="read",
  274|         behavior_if_value_removed=(
  275|             "No behavior change today: loader does not read thresholds/defaults values. "
  276|             "Whole-file load still succeeds if keys remain or blocks shrink."
  277|         ),
  278|         evidence=(
  279|             "state_contract_loader.py loads full YAML then only uses "
  280|             "runtime.state_contracts, valid_transitions, model ids, schema version"
  281|         ),
  282|         consumes_value=False,
  283|         consumes_key=False,
  284|     )
  285|     add(
  286|         declaration_ids=all_ids,
  287|         consumer_class="STATE_TOPOLOGY_GRAPH_LOAD",
  288|         file="src/config_layer/state_topology.py",
  289|         line=1,
  290|         function_or_scope="build_runtime_transition_graph via StateContractBundle",
  291|         access_method="consumes validated transitions from loader bundle only",
  292|         direct_or_indirect="indirect",
  293|         runtime_or_nonruntime="runtime",
  294|         read_or_write="read",
  295|         behavior_if_value_removed="No effect: topology never reads numeric defaults/thresholds values",
  296|         evidence="state_topology.py documents WHO transitions/state_contracts only",
  297|         consumes_value=False,
  298|         consumes_key=False,
  299|     )
  300|     add(
  301|         declaration_ids=thr_ids,
  302|         consumer_class="THRESHOLD_KEY_SET_TEST",
  303|         file="tests/test_active_models_registry.py",
  304|         line=264,
  305|         function_or_scope="test_yaml_config_keys_exist_in_schema",
  306|         access_method="set((crt.get('thresholds') or {}).keys())",
  307|         direct_or_indirect="direct",
  308|         runtime_or_nonruntime="nonruntime",
  309|         read_or_write="read",
  310|         behavior_if_value_removed=(
  311|             "If threshold KEY removed: test fails. If only nested default value removed "
  312|             "but key remains: test still passes (values not pinned)."
  313|         ),
  314|         evidence=(
  315|             "test_active_models_registry.py:255-268 asserts threshold keys resolve to "
  316|             "CRTConfig/params/crt_engine; docstring forbids value equality pins"
  317|         ),
  318|         consumes_value=False,
  319|         consumes_key=True,
  320|     )
  321|     add(
  322|         declaration_ids=all_ids,
  323|         consumer_class="GOVERNANCE_SURPLUS_CENSUS",
  324|         file="scripts/governance/three_authority_surplus_census.py",
  325|         line=131,
  326|         function_or_scope="scan() detection.defaults + thresholds iteration",
  327|         access_method="block.get('defaults'); thr[k].get('default') / bare spec",
  328|         direct_or_indirect="direct",
  329|         runtime_or_nonruntime="nonruntime",
  330|         read_or_write="read",
  331|         behavior_if_value_removed=(
  332|             "Census detection_default_count / threshold_entry_count / how_drift_count "
  333|             "and SUR-001/SUR-002 details change; frozen census tests may fail"
  334|         ),
  335|         evidence="three_authority_surplus_census.py enumerates all 9+48 entries and compares values",
  336|         consumes_value=True,
  337|         consumes_key=True,
  338|     )
  339|     add(
  340|         declaration_ids=all_ids,
  341|         consumer_class="DEPENDENCY_CENSUS_SELF",
  342|         file="scripts/governance/who_numeric_dependency_census.py",
  343|         line=1,
  344|         function_or_scope="enumerate_declarations / scan",
  345|         access_method="full population enumeration of WHO numeric declarations",
  346|         direct_or_indirect="direct",
  347|         runtime_or_nonruntime="nonruntime",
  348|         read_or_write="read",
  349|         behavior_if_value_removed="This census population/value fields change; guard tests fail",
  350|         evidence="this scanner is a first-class consumer of the declaration population",
  351|         consumes_value=True,
  352|         consumes_key=True,
  353|     )
  354|     add(
  355|         declaration_ids=all_ids,
  356|         consumer_class="STATE_IDENTITY_TEST",
  357|         file="tests/test_crt_state_invariants.py",
  358|         line=21,
  359|         function_or_scope="_crt_runtime / test_crt_state_invariants",
  360|         access_method="yaml.safe_load full crt.runtime; asserts state_list/valid_transitions only",
  361|         direct_or_indirect="indirect",
  362|         runtime_or_nonruntime="nonruntime",
  363|         read_or_write="read",
  364|         behavior_if_value_removed="No effect: does not assert thresholds/defaults values",
  365|         evidence="test_crt_state_invariants.py lines 26-46 only check states/transitions",
  366|         consumes_value=False,
  367|         consumes_key=False,
  368|     )
  369|     add(
  370|         declaration_ids=all_ids,
  371|         consumer_class="DOCUMENTATION_GOVERNANCE_SURFACE",
  372|         file="docs/governance/three_authority_declaration_surplus_census-2026-07-11.md",
  373|         line=26,
  374|         function_or_scope="surplus census human report + config_authority_matrix § references",
  375|         access_method="prose + machine ledger citing counts and example values",
  376|         direct_or_indirect="direct",
  377|         runtime_or_nonruntime="nonruntime",
  378|         read_or_write="read",
  379|         behavior_if_value_removed=(
  380|             "Human navigation and historical governance narrative lose WHO-side numbers; "
  381|             "docs become stale relative to YAML"
  382|         ),
  383|         evidence=(
  384|             "docs/governance census + matrix document 9 detection defaults + 48 threshold "
  385|             "entries and cite example values (e.g. body_ratio_min 0.70 vs params 0.65)"
  386|         ),
  387|         consumes_value=True,
  388|         consumes_key=True,
  389|     )
  390|     add(
  391|         declaration_ids=all_ids,
  392|         consumer_class="DRIFT_ADJUDICATION_ARTIFACT",
  393|         file="docs/governance/three_authority_drift_adjudication-2026-07-11.json",
  394|         line=1,
  395|         function_or_scope="IC-008 ledger + tests/test_three_authority_drift_adjudication.py",
  396|         access_method="static artifact values for six drift keys; tests pin six census keys",
  397|         direct_or_indirect="direct",
  398|         runtime_or_nonruntime="nonruntime",
  399|         read_or_write="read",
  400|         behavior_if_value_removed=(
  401|             "For the six adjudicated keys, WHO side of drift ledger loses source value; "
  402|             "population-level removal also removes the drift comparison surface"
  403|         ),
  404|         evidence="IC-008 adjudicates six HOW≠WHO cases using WHO declared values as one side",
  405|         consumes_value=True,
  406|         consumes_key=True,
  407|     )
  408| 
  409|     # ── Repo-wide residual search for dynamic / generic access ────────────
  410|     residual: list[dict[str, Any]] = []
  411|     dynamic_patterns = [
  412|         (r"yaml\.safe_load", "YAML_SAFE_LOAD"),
  413|         (r"active_models\.yaml", "ACTIVE_MODELS_PATH"),
  414|         (r"\[['\"]thresholds['\"]\]|\.get\(\s*['\"]thresholds['\"]", "THRESHOLDS_KEY_ACCESS"),
  415|         (r"\[['\"]defaults['\"]\]|\.get\(\s*['\"]defaults['\"]", "DEFAULTS_KEY_ACCESS"),
  416|         (r"rglob|walk\(|os\.walk", "RECURSIVE_WALK"),
  417|         (r"getattr\(|setattr\(", "GETATTR_SETATTR"),
  418|         (r"\*\*kwargs|\*\*overrides", "KWARGS_EXPANSION"),
  419|     ]
  420|     pattern_hits: dict[str, list[str]] = {name: [] for _, name in dynamic_patterns}
  421|     files = _iter_repo_text_files()
  422|     for p in files:
  423|         try:
  424|             text = p.read_text(encoding="utf-8", errors="replace")
  425|         except Exception:
  426|             continue
  427|         if len(text) > 3_000_000:
  428|             continue
  429|         rel = str(p.relative_to(_REPO)).replace("\\", "/")
  430|         # skip self-generated large docs noise for pattern dump limits
  431|         for rx, name in dynamic_patterns:
  432|             if name in ("YAML_SAFE_LOAD", "ACTIVE_MODELS_PATH") and "active_models" not in text and name == "ACTIVE_MODELS_PATH":
  433|                 continue
  434|             if re.search(rx, text):
  435|                 # only record if file also touches active_models or thresholds context
  436|                 if name in ("GETATTR_SETATTR", "KWARGS_EXPANSION", "RECURSIVE_WALK"):
  437|                     if "active_models" not in text and "thresholds" not in text:
  438|                         continue
  439|                 if name == "YAML_SAFE_LOAD" and "active_models" not in text:
  440|                     continue
  441|                 if len(pattern_hits[name]) < 40:
  442|                     # find first line
  443|                     for i, line in enumerate(text.splitlines(), 1):
  444|                         if re.search(rx, line):
  445|                             pattern_hits[name].append(f"{rel}:{i}")
  446|                             break
  447| 
  448|     # Key-name hits outside production HOW/CRTConfig usage: already covered for WHO path.
  449|     # Explicit: production runtime does not read WHO numbers (IC-008 + loader audit).
  450|     add(
  451|         declaration_ids=all_ids,
  452|         consumer_class="NO_PRODUCTION_RUNTIME_VALUE_CONSUMER",
  453|         file="src/config_layer/production_config.py",
  454|         line=298,
  455|         function_or_scope="load_prod_config_from_registry",
  456|         access_method="reads production JSON params/crt_engine only — negative control",
  457|         direct_or_indirect="direct",
  458|         runtime_or_nonruntime="runtime",
  459|         read_or_write="read",
  460|         behavior_if_value_removed="No runtime effect: HOW path never reads WHO numerics",
  461|         evidence=(
  462|             "production_config merges params+crt_engine into ConfigBuilder; "
  463|             "src has zero thresholds/defaults path reads of active_models values "
  464|             "(IC-008 probe + this census re-verified)"
  465|         ),
  466|         consumes_value=False,
  467|         consumes_key=False,
  468|     )
  469| 
  470|     # Freeze observed consumer class registry from evidence above
  471|     class_defs = [
  472|         {
  473|             "class_id": "OCC-01",
  474|             "class_name": "WHO_WHOLE_FILE_LOADER",
  475|             "definition": (
  476|                 "Loads entire active_models.yaml via yaml.safe_load then selects "
  477|                 "non-numeric subtrees (state_contracts, valid_transitions, model ids)."
  478|             ),
  479|             "observed_examples": ["src/config_layer/state_contract_loader.py"],
  480|             "behavioral_significance": "Runtime dependency on WHO file presence; not on numeric values",
  481|             "information_significance": "Does not require numeric values",
  482|             "removal_risk": "LOW_FOR_VALUES — values unused after parse",
  483|         },
  484|         {
  485|             "class_id": "OCC-02",
  486|             "class_name": "STATE_TOPOLOGY_GRAPH_LOAD",
  487|             "definition": "Builds runtime transition graph from validated WHO transitions only.",
  488|             "observed_examples": ["src/config_layer/state_topology.py"],
  489|             "behavioral_significance": "Runtime topology; independent of threshold numbers",
  490|             "information_significance": "None for numeric values",
  491|             "removal_risk": "NONE_FOR_VALUES",
  492|         },
  493|         {
  494|             "class_id": "OCC-03",
  495|             "class_name": "THRESHOLD_KEY_SET_TEST",
  496|             "definition": (
  497|                 "Asserts thresholds keys exist and resolve to CRTConfig/params/crt_engine; "
  498|                 "explicitly does not pin numeric values."
  499|             ),
  500|             "observed_examples": ["tests/test_active_models_registry.py:test_yaml_config_keys_exist_in_schema"],
  501|             "behavioral_significance": "CI fails if threshold keys disappear",
  502|             "information_significance": "Key inventory / navigation; not value authority",
  503|             "removal_risk": "HIGH_FOR_KEYS — LOW_FOR_VALUES_ALONE if keys retained",
  504|         },
  505|         {
  506|             "class_id": "OCC-04",
  507|             "class_name": "GOVERNANCE_SURPLUS_CENSUS",
  508|             "definition": (
  509|                 "Observational scanner that enumerates detection.defaults and thresholds "
  510|                 "entries including embedded default values for surplus classification."
  511|             ),
  512|             "observed_examples": ["scripts/governance/three_authority_surplus_census.py"],
  513|             "behavioral_significance": "Non-runtime; freezes governance counts and SUR records",
  514|             "information_significance": "Cross-authority comparison surface (WHO vs HOW vs CRTConfig seed)",
  515|             "removal_risk": "HIGH_FOR_VALUES — counts/details/drift set change",
  516|         },
  517|         {
  518|             "class_id": "OCC-05",
  519|             "class_name": "DEPENDENCY_CENSUS_SELF",
  520|             "definition": "This dependency census enumerates and classifies the 57 declarations.",
  521|             "observed_examples": ["scripts/governance/who_numeric_dependency_census.py"],
  522|             "behavioral_significance": "Non-runtime governance evidence",
  523|             "information_significance": "Population continuity for IC-001/IC-002 readiness gates",
  524|             "removal_risk": "HIGH_FOR_VALUES — population identity changes",
  525|         },
  526|         {
  527|             "class_id": "OCC-06",
  528|             "class_name": "STATE_IDENTITY_TEST",
  529|             "definition": "Pins CRT state_list/valid_transitions parity with code; loads crt.runtime.",
  530|             "observed_examples": ["tests/test_crt_state_invariants.py"],
  531|             "behavioral_significance": "CI topology identity; ignores numeric defaults",
  532|             "information_significance": "None for numeric values",
  533|             "removal_risk": "NONE_FOR_VALUES",
  534|         },
  535|         {
  536|             "class_id": "OCC-07",
  537|             "class_name": "DOCUMENTATION_GOVERNANCE_SURFACE",
  538|             "definition": "Human/governance documents that cite WHO numeric paths, counts, or values.",
  539|             "observed_examples": [
  540|                 "docs/governance/three_authority_declaration_surplus_census-2026-07-11.md",
  541|                 "docs/governance/config_authority_matrix.md",
  542|             ],
  543|             "behavioral_significance": "No executable behavior",
  544|             "information_significance": "Session navigation; risk of misread as HOW",
  545|             "removal_risk": "MEDIUM — doc/YAML divergence; not runtime",
  546|         },
  547|         {
  548|             "class_id": "OCC-08",
  549|             "class_name": "DRIFT_ADJUDICATION_ARTIFACT",
  550|             "definition": "IC-008 proof ledger and tests that reference WHO values for six drifts.",
  551|             "observed_examples": [
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.who_numeric_dependency_census:render_md  scripts/governance/who_numeric_dependency_census.py:1160  `def render_md(doc: dict[str, Any]) -> str:`
- scripts.governance.who_numeric_dependency_census:equivalent_authorities  scripts/governance/who_numeric_dependency_census.py:605  `def equivalent_authorities(decls: list[dict[str, Any]]) -> dict[str, dict]:`  - Phase 4 — map each declaration to HOW / CRTConfig / code counterparts.
- scripts.governance.who_numeric_dependency_census:eligibility_ruleset  scripts/governance/who_numeric_dependency_census.py:754  `def eligibility_ruleset() -> list[dict[str, Any]]:`  - Phase 7 — freeze evidence-derived rules (no cleanup presumption).
- scripts.governance.who_numeric_dependency_census:classify_all  scripts/governance/who_numeric_dependency_census.py:879  `def classify_all(`  - Phase 8 — apply frozen rules mechanically.
- scripts.governance.who_numeric_dependency_census:build_readiness  scripts/governance/who_numeric_dependency_census.py:931  `def build_readiness(classified: list[dict], indirect: dict) -> dict[str, Any]:`  - Phase 9.
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- scripts.governance.who_numeric_dependency_census:_iter_repo_text_files  scripts/governance/who_numeric_dependency_census.py:163  `def _iter_repo_text_files() -> list[Path]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], add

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


============================== PACKET D-0335#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0335#2/2 (tier D) - root scripts.governance.who_numeric_dependency_census:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.governance] (authority: CLAUDE.md 2 (machine-readable truth sources table), 6.2, 6.3, 6.4; closure_authority_index.json)
  - GENERATED artifacts (data/findings.jsonl, hypothesis/framework/script registries, jsonl_claim_catalog, context/*.md) are regenerated from their declared PRIMARY source; the script must never hand-edit a GENERATED artifact, and must read the source listed in the CLAUDE.md 2 table (e.g. findings export reads docs/current-findings.md).
  - configs/promotion_log.jsonl and configs/research/measurement_result_log.jsonl are append-only: a script must only append, never rewrite or truncate.
  - A script that writes a registry/seed must be idempotent; running it twice must not renumber existing ids.
  - Findings are never deleted: superseded rows are marked SUPERSEDED/RETIRED and kept (CLAUDE.md 6.2 rule 4).
  - Semantic grounding returns GROUNDED/UNKNOWN/AMBIGUOUS/UNANSWERABLE/REFUSED; a non-GROUNDED verdict must make passed False (CLAUDE.md 6.7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> scan -> enumerate_declarations -> _load_yaml -> _jsonable -> _find_source_line -> verify_population_vs_surplus -> discover_consumers
- Called from: scripts.governance.who_numeric_dependency_census:equivalent_authorities

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.who_numeric_dependency_census:discover_consumers  (scripts/governance/who_numeric_dependency_census.py:202-602)  [WINDOW 522-602 of a 401-line function: names defined above line 522 are out of view - list them under Need to see, do not guess]
  202| def discover_consumers(decls: list[dict[str, Any]]) -> tuple[list[dict], list[dict], dict]:
  203|     """
  204|     Phases 2–3, 6 — discover consumers then derive class registry.
  205| 
  206|     Search strategy (not key-grep alone):
  207|       - whole-file active_models loaders
  208|       - explicit thresholds / detection.defaults access
  ...
  522|             "behavioral_significance": "Non-runtime governance evidence",
  523|             "information_significance": "Population continuity for IC-001/IC-002 readiness gates",
  524|             "removal_risk": "HIGH_FOR_VALUES — population identity changes",
  525|         },
  526|         {
  527|             "class_id": "OCC-06",
  528|             "class_name": "STATE_IDENTITY_TEST",
  529|             "definition": "Pins CRT state_list/valid_transitions parity with code; loads crt.runtime.",
  530|             "observed_examples": ["tests/test_crt_state_invariants.py"],
  531|             "behavioral_significance": "CI topology identity; ignores numeric defaults",
  532|             "information_significance": "None for numeric values",
  533|             "removal_risk": "NONE_FOR_VALUES",
  534|         },
  535|         {
  536|             "class_id": "OCC-07",
  537|             "class_name": "DOCUMENTATION_GOVERNANCE_SURFACE",
  538|             "definition": "Human/governance documents that cite WHO numeric paths, counts, or values.",
  539|             "observed_examples": [
  540|                 "docs/governance/three_authority_declaration_surplus_census-2026-07-11.md",
  541|                 "docs/governance/config_authority_matrix.md",
  542|             ],
  543|             "behavioral_significance": "No executable behavior",
  544|             "information_significance": "Session navigation; risk of misread as HOW",
  545|             "removal_risk": "MEDIUM — doc/YAML divergence; not runtime",
  546|         },
  547|         {
  548|             "class_id": "OCC-08",
  549|             "class_name": "DRIFT_ADJUDICATION_ARTIFACT",
  550|             "definition": "IC-008 proof ledger and tests that reference WHO values for six drifts.",
  551|             "observed_examples": [
  552|                 "docs/governance/three_authority_drift_adjudication-2026-07-11.json",
  553|                 "tests/test_three_authority_drift_adjudication.py",
  554|             ],
  555|             "behavioral_significance": "Non-runtime evidence chain",
  556|             "information_significance": "Preserves adjudicated WHO vs HOW comparison facts",
  557|             "removal_risk": "MEDIUM_FOR_SIX_DRIFT_KEYS — comparison source removed",
  558|         },
  559|         {
  560|             "class_id": "OCC-09",
  561|             "class_name": "NO_PRODUCTION_RUNTIME_VALUE_CONSUMER",
  562|             "definition": (
  563|                 "Negative-control class: production CRTConfig construction reads HOW JSON only; "
  564|                 "does not read WHO numeric declarations."
  565|             ),
  566|             "observed_examples": ["src/config_layer/production_config.py::load_prod_config_from_registry"],
  567|             "behavioral_significance": "Proves HOW runtime authority for CRT thresholds",
  568|             "information_significance": "Separates runtime HOW from descriptive WHO numbers",
  569|             "removal_risk": "NONE_FOR_RUNTIME — does not authorize cleanup alone",
  570|         },
  571|     ]
  572| 
  573|     indirect = {
  574|         "status": "COMPLETE",
  575|         "files_scanned": len(files),
  576|         "methods": [
  577|             "whole-file active_models YAML loader audit (state_contract_loader)",
  578|             "explicit thresholds/defaults path access search in src/tests/scripts",
  579|             "key-set test consumer audit",
  580|             "governance scanner audit",
  581|             "dynamic pattern scan (safe_load, getattr, kwargs, walk) gated on active_models/thresholds context",
  582|             "negative control: production_config HOW-only load path",
  583|         ],
  584|         "pattern_hit_samples": pattern_hits,
  585|         "unresolved_dynamic_paths": [],
  586|         "residual_notes": [
  587|             "Whole-file YAML load is intentional and audited: numeric subtrees are currently unused after parse.",
  588|             "Future code that iterates crt.runtime.thresholds values would become a new consumer; none observed in src/ today.",
  589|             "Key-name hits for body_ratio_min etc. in engines refer to CRTConfig/HOW fields, not WHO YAML values.",
  590|             "No UNKNOWN_DYNAMIC_CONSUMER instances recorded after audit.",
  591|         ],
  592|         "unknown_dynamic_consumer_count": 0,
  593|     }
  594| 
  595|     residual.append(
  596|         {
  597|             "note": "Key-name string hits across repo mostly refer to CRTConfig/production params, not WHO YAML values",
  598|             "evidence": "IC-008 + production_config load path; engine uses self.config.<field>",
  599|         }
  600|     )
  601| 
  602|     return consumers, class_defs, indirect
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.who_numeric_dependency_census:render_md  scripts/governance/who_numeric_dependency_census.py:1160  `def render_md(doc: dict[str, Any]) -> str:`
- scripts.governance.who_numeric_dependency_census:equivalent_authorities  scripts/governance/who_numeric_dependency_census.py:605  `def equivalent_authorities(decls: list[dict[str, Any]]) -> dict[str, dict]:`  - Phase 4 — map each declaration to HOW / CRTConfig / code counterparts.
- scripts.governance.who_numeric_dependency_census:eligibility_ruleset  scripts/governance/who_numeric_dependency_census.py:754  `def eligibility_ruleset() -> list[dict[str, Any]]:`  - Phase 7 — freeze evidence-derived rules (no cleanup presumption).
- scripts.governance.who_numeric_dependency_census:classify_all  scripts/governance/who_numeric_dependency_census.py:879  `def classify_all(`  - Phase 8 — apply frozen rules mechanically.
- scripts.governance.who_numeric_dependency_census:build_readiness  scripts/governance/who_numeric_dependency_census.py:931  `def build_readiness(classified: list[dict], indirect: dict) -> dict[str, Any]:`  - Phase 9.
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- scripts.governance.who_numeric_dependency_census:_iter_repo_text_files  scripts/governance/who_numeric_dependency_census.py:163  `def _iter_repo_text_files() -> list[Path]:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4], add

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


============================== PACKET D-0343 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0343 (tier D) - root scripts.maintenance._compute_hash:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance._compute_hash:main  (scripts/maintenance/_compute_hash.py:45-90)
   45| def main() -> int:
   46|     ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
   47|     ap.add_argument(
   48|         "--version", default=None,
   49|         help="config version to hash (default: whatever ACTIVE_VERSION names)",
   50|     )
   51|     ap.add_argument(
   52|         "--write", action="store_true",
   53|         help="write the computed hash into the config file's config_hash field "
   54|              "(default: print-only, never mutates)",
   55|     )
   56|     args = ap.parse_args()
   57| 
   58|     version = args.version
   59|     if version is None:
   60|         version = (ROOT / "configs" / "production" / "ACTIVE_VERSION").read_text(
   61|             encoding="utf-8"
   62|         ).strip()
   63| 
   64|     cfg_path = ROOT / "configs" / "production" / f"{version}.json"
   65|     if not cfg_path.exists():
   66|         print(f"ERROR: no such config: {cfg_path}", file=sys.stderr)
   67|         return 1
   68| 
   69|     cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
   70|     params = cfg.get("params", {})
   71|     if not params:
   72|         print(f"ERROR: {cfg_path.name} has no (or empty) 'params' -- refusing to hash "
   73|               "an empty dict silently.", file=sys.stderr)
   74|         return 1
   75| 
   76|     computed = _compute_params_hash(params)
   77|     stored = cfg.get("config_hash")
   78| 
   79|     print(f"version      : {version}")
   80|     print(f"params keys  : {len(params)}")
   81|     print(f"computed hash: {computed}")
   82|     print(f"stored hash  : {stored!r}")
   83|     print(f"match        : {'YES' if computed == stored else 'NO -- config_hash is stale/wrong'}")
   84| 
   85|     if args.write:
   86|         cfg["config_hash"] = computed
   87|         cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
   88|         print(f"wrote config_hash into {cfg_path.relative_to(ROOT)}")
   89| 
   90|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:_compute_params_hash  src/config_layer/production_config.py:90  `def _compute_params_hash(params: dict) -> str:`  - Compute SHA-256 of params dict (sorted keys for determinism).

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


============================== PACKET D-0344 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0344 (tier D) - root scripts.maintenance._promote_v4_bnb_cutover:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _fp
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance._promote_v4_bnb_cutover:main  (scripts/maintenance/_promote_v4_bnb_cutover.py:49-118)
   49| def main() -> int:
   50|     cfg = json.load(open(SRC_CFG, encoding="utf-8"))
   51|     cfg["engine_runner"]["allowed_sessions_overrides"] = {"BNBUSDT": list(BNB_ALL_SESSIONS)}
   52|     params = cfg["params"]
   53|     fp = _fp(params)
   54|     print(f"[1] candidate built from {SRC_CFG.name}; params_fingerprint={fp[:16]}…")
   55| 
   56|     # ── GOVERNED GATE: validate the changed instrument with candidate sessions ──
   57|     csv_paths = {"BNBUSDT": str(ROOT / "data" / "BNBUSDT_M15.csv")}
   58|     print(f"[2] validating BNBUSDT (override-aware) … this runs a backtest, ~minutes")
   59|     report = ConfigValidator.validate(
   60|         params=params, csv_paths=csv_paths,
   61|         config_id=f"{NEW_VERSION}_promote", engine_runner=cfg["engine_runner"],
   62|     )
   63|     decision = report.get("decision")
   64|     metrics = report.get("metrics", {})
   65|     print(f"[2] decision={decision} final_score={metrics.get('final_score')} "
   66|           f"trades={metrics.get('total_trades')} maxDD={metrics.get('max_drawdown_across')}")
   67|     if decision != "APPROVE":
   68|         print(f"ABORT — validation not APPROVE: hard_failures={report.get('hard_failures')} "
   69|               f"warnings={report.get('warnings')}. Nothing changed.")
   70|         return 1
   71| 
   72|     # ── MUTATE (only after APPROVE). Rollback = `git checkout` ACTIVE_VERSION +
   73|     #    configs/promotion_log.jsonl (both git-tracked); delete the v4 file. ──
   74|     now = datetime.now(timezone.utc).isoformat()
   75|     vs = {
   76|         "config_id": report.get("config_id"),
   77|         "final_score": metrics.get("final_score", 0.0),
   78|         "mean_score": metrics.get("mean_score", 0.0),
   79|         "total_trades": metrics.get("total_trades", 0),
   80|         "max_drawdown": metrics.get("max_drawdown_across", 0.0),
   81|         "instruments": report.get("instruments_tested", []),
   82|         "per_instrument": report.get("per_instrument", {}),
   83|         "warnings": report.get("warnings", []),
   84|         "params_fingerprint": fp,                 # freshness anchor (config_integrity)
   85|         "production_path_evidence": SWEEP_EVIDENCE,
   86|     }
   87|     notes = ("Governed cutover: running deepdeektry (ml Gaussian + its engine sections) + "
   88|              "BNBUSDT all-sessions override. SOLUSDT excluded (PF~1) per audit-2026-06-02. "
   89|              "Supersedes the ungoverned 'v2_multi_2026_04 - deepdeektry'.")
   90|     cfg.update({
   91|         "version": NEW_VERSION, "promoted_version": NEW_VERSION,
   92|         "config_id": f"{NEW_VERSION}_promote", "created_at": now, "promoted_at": now,
   93|         "config_hash": fp, "validation_summary": vs, "notes": notes,
   94|     })
   95|     out = PROD / f"{NEW_VERSION}.json"
   96|     json.dump(cfg, open(out, "w", encoding="utf-8"), indent=2)
   97|     print(f"[3] wrote {out.name}")
   98|     ACTIVE.write_text(NEW_VERSION + "\n", encoding="utf-8")
   99|     print(f"[4] flipped ACTIVE_VERSION -> {NEW_VERSION}")
  100|     with open(LOG, "a", encoding="utf-8") as f:
  101|         f.write(json.dumps({
  102|             "event": "PROMOTED", "version": NEW_VERSION, "config_id": cfg["config_id"],
  103|             "params": params, "config_hash": fp,
  104|             "score": metrics.get("final_score", 0.0), "score_std_dev": 0.0,
  105|             "timestamp": now, "notes": notes,
  106|         }) + "\n")
  107|     print(f"[5] appended PROMOTED entry to {LOG.name}")
  108| 
  109|     # ── VERIFY ──
  110|     loaded = PromotionManager.load_version(NEW_VERSION)          # raises on hash mismatch
  111|     gov_ok, gov_reason = ci.active_version_is_governed(str(PROD), log_path=str(LOG))
  112|     fresh_ok = ci.validation_summary_is_fresh(loaded)
  113|     print(f"[6] load_version integrity OK")
  114|     print(f"[6] active_version_is_governed = {gov_ok} ({gov_reason})")
  115|     print(f"[6] validation_summary_is_fresh = {fresh_ok}")
  116|     ok = gov_ok and fresh_ok
  117|     print("DONE — GOVERNED" if ok else "DONE — but guards NOT fully green (review)")
  118|     return 0 if ok else 2
STUBS (callees outside this flow - signature + first docstring line only)
- governance.config_integrity:active_version_is_governed  src/governance/config_integrity.py:48  `def active_version_is_governed(`  - True iff ACTIVE_VERSION names a clean version key that has a PROMOTED
- governance.config_integrity:validation_summary_is_fresh  src/governance/config_integrity.py:33  `def validation_summary_is_fresh(config: dict) -> bool:`  - True iff `config.validation_summary` corresponds to `config.params`.
- governance.promotion_manager:PromotionManager.load_version  src/governance/promotion_manager.py:316  `def load_version(version: str, registry_dir: str = PRODUCTION_REGISTRY_DIR) -> dict:`  - Load a production registry entry by version string.
TRIVIAL (omitted, <= 4 lines): _fp

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], ?.validate[7]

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


============================== PACKET D-0348 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0348 (tier D) - root scripts.maintenance.check_session_log_commit:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> check -> requires_log -> _norm -> has_nolog_escape -> has_valid_today_entry -> _entry_is_well_formed -> _blocks
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.check_session_log_commit:main  (scripts/maintenance/check_session_log_commit.py:122-134)
  122| def main(argv: list[str]) -> int:
  123|     commit_message = ""
  124|     if len(argv) > 1:
  125|         msg_file = Path(argv[1])
  126|         if msg_file.exists():
  127|             commit_message = msg_file.read_text(encoding="utf-8")
  128|     ok, reason = check(
  129|         _staged_paths(), commit_message, _staged_log_text(), _dt.date.today().isoformat()
  130|     )
  131|     if not ok:
  132|         sys.stderr.write("SESSION LOG commit-linkage check FAILED:\n" + reason + "\n")
  133|         return 1
  134|     return 0

### scripts.maintenance.check_session_log_commit:check  (scripts/maintenance/check_session_log_commit.py:78-96)
   78| def check(
   79|     changed_paths: list[str],
   80|     commit_message: str,
   81|     log_text: str,
   82|     today_iso: str,
   83| ) -> tuple[bool, str]:
   84|     """Pure decision. Returns (ok, reason). ok=True means allow the commit."""
   85|     if not requires_log(changed_paths):
   86|         return True, "no governed paths changed — log not required"
   87|     if has_nolog_escape(commit_message):
   88|         return True, "[nolog] escape present — log skipped by author"
   89|     if has_valid_today_entry(log_text, today_iso):
   90|         return True, f"governed change has a well-formed SESSION LOG entry dated {today_iso}"
   91|     return False, (
   92|         "governed change (src/** or configs/production/**) committed without a same-day SESSION "
   93|         f"LOG entry in {_LOG_PATH}.\n"
   94|         f"  Add a well-formed 📝 SESSION LOG ENTRY dated {today_iso} (CLAUDE.md §6/§7.4),\n"
   95|         "  or append [nolog] to the commit message for a trivial refactor."
   96|     )

### scripts.maintenance.check_session_log_commit:has_valid_today_entry  (scripts/maintenance/check_session_log_commit.py:69-75)
   69| def has_valid_today_entry(log_text: str, today_iso: str) -> bool:
   70|     """A well-formed SESSION LOG entry dated today exists somewhere in the log.
   71| 
   72|     Tolerant of the log's historically-inconsistent ordering: we require that *an* entry for
   73|     today is present and well-formed, not that it is positionally first.
   74|     """
   75|     return any(_entry_is_well_formed(b, today_iso) for b in _blocks(log_text))
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.maintenance.check_session_log_commit:_staged_paths  scripts/maintenance/check_session_log_commit.py:102  `def _staged_paths() -> list[str]:`
- scripts.maintenance.check_session_log_commit:_staged_log_text  scripts/maintenance/check_session_log_commit.py:110  `def _staged_log_text() -> str:`  - The STAGED content of the session log (what is actually being committed), with fallbacks.
TRIVIAL (omitted, <= 4 lines): requires_log, _norm, has_nolog_escape, _entry_is_well_formed, _blocks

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


============================== PACKET D-0349 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0349 (tier D) - root scripts.maintenance.cleanup_logs:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> _archive_dir
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.cleanup_logs:main  (scripts/maintenance/cleanup_logs.py:79-93)
   79| def main() -> None:
   80|     parser = argparse.ArgumentParser(description="Archive old flat log files from logs/")
   81|     parser.add_argument("--days", type=int, default=7,
   82|                         help="Files older than this many days are archived (default: 7)")
   83|     parser.add_argument("--dry-run", action="store_true",
   84|                         help="Print what would happen without moving files")
   85|     args = parser.parse_args()
   86| 
   87|     if not _LOG_DIR.is_dir():
   88|         print(f"[ERROR] logs/ directory not found at {_LOG_DIR.absolute()}")
   89|         return
   90| 
   91|     print(f"Scanning {_LOG_DIR.absolute()} — archiving files older than {args.days} days"
   92|           + (" [DRY-RUN]" if args.dry_run else ""))
   93|     run(days=args.days, dry_run=args.dry_run)

### scripts.maintenance.cleanup_logs:run  (scripts/maintenance/cleanup_logs.py:40-76)
   40| def run(days: int, dry_run: bool) -> None:
   41|     cutoff = datetime.now() - timedelta(days=days)
   42|     moved = skipped = errors = 0
   43| 
   44|     for f in sorted(_LOG_DIR.iterdir()):
   45|         # Only operate on flat files (not subdirs like run_*/ or archive/)
   46|         if not f.is_file():
   47|             continue
   48|         if f.name in _PROTECTED:
   49|             skipped += 1
   50|             continue
   51| 
   52|         mtime = datetime.fromtimestamp(f.stat().st_mtime)
   53|         if mtime >= cutoff:
   54|             skipped += 1
   55|             continue
   56| 
   57|         dest_dir = _archive_dir(mtime)
   58|         dest = dest_dir / f.name
   59| 
   60|         if dry_run:
   61|             print(f"[DRY-RUN] MOVE {f.name}  →  {dest_dir.relative_to(_LOG_DIR)}/")
   62|             moved += 1
   63|             continue
   64| 
   65|         try:
   66|             dest_dir.mkdir(parents=True, exist_ok=True)
   67|             shutil.move(str(f), str(dest))
   68|             moved += 1
   69|         except Exception as exc:
   70|             print(f"[ERROR] {f.name}: {exc}")
   71|             errors += 1
   72| 
   73|     label = "Would move" if dry_run else "Moved"
   74|     print(f"\n{label}: {moved}  |  Skipped (recent/protected): {skipped}  |  Errors: {errors}")
   75|     if dry_run and moved:
   76|         print("Re-run without --dry-run to apply.")
TRIVIAL (omitted, <= 4 lines): _archive_dir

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


============================== PACKET D-0350 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0350 (tier D) - root scripts.maintenance.g1_build_v4_crt_sot_config:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.maintenance] (authority: CLAUDE.md 1.5, 3.1 steps 3-4, 11 Phase 5, 6.5)
  - After a `params`-block edit the config hash must be recomputed (scripts/maintenance/_compute_hash.py); new top-level sections are hash-neutral (CLAUDE.md 6.5).
  - check_governance_invariants.py --all is the authoritative GREEN_FLOOR: the pre-commit hook and CI call the same script, so a wrapper must not narrow or reorder that floor (CLAUDE.md 1.5).
  - Promotion to production happens only through PromotionManager with an APPROVE ValidationReport; a maintenance script must not write configs/production/* around that gate (CLAUDE.md 1, 3.1 step 7).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_declared_params_47 -> _load_module
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.maintenance.g1_build_v4_crt_sot_config:main  (scripts/maintenance/g1_build_v4_crt_sot_config.py:75-123)
   75| def main() -> int:
   76|     active_path = ROOT / "configs" / "production" / f"{SOURCE_VERSION}.json"
   77|     out_path = ROOT / "configs" / "production" / f"{NEW_VERSION}.json"
   78| 
   79|     if out_path.exists():
   80|         raise SystemExit(f"{out_path} already exists -- refusing to overwrite. Delete it first "
   81|                           "if you intend to regenerate.")
   82| 
   83|     active_cfg = json.loads(active_path.read_text(encoding="utf-8"))
   84|     declared_params = build_declared_params_47()
   85|     print(f"declared params: {len(declared_params)} fields")
   86| 
   87|     new_cfg = json.loads(json.dumps(active_cfg))  # deep clone, preserves ALL 21 top-level sections
   88|     new_cfg["version"] = NEW_VERSION
   89|     new_cfg["config_id"] = f"{NEW_VERSION}_registered"
   90|     new_cfg["params"] = declared_params
   91|     new_cfg["config_hash"] = _compute_params_hash(declared_params)
   92|     new_cfg["created_at"] = datetime.now(timezone.utc).isoformat()
   93|     new_cfg.pop("promoted_at", None)  # this config is REGISTERED, not promoted -- no promoted_at
   94| 
   95|     new_cfg["notes"] = (
   96|         f"CH-crt-sot-2026-08-31 (Phase G). REGISTERED, NOT PROMOTED and NOT ACTIVATED -- "
   97|         f"ACTIVE_VERSION remains {SOURCE_VERSION} and was not written. Declares all 47 "
   98|         "scalar-required CRTConfig fields explicitly in `params` (Phase A-E census + parity "
   99|         "proof), replacing the 5-key params / 45-key crt_engine split-brain. `crt_engine` is "
  100|         "left intact (§6.2 rule 4: never delete truth) and is now fully redundant since "
  101|         "params wins on every shared key. Base is the ACTIVE config "
  102|         f"({SOURCE_VERSION}), NOT PromotionManager's v1_multi_2026_03 fallback -- that path was "
  103|         "measured to drop 11 top-level sections (parent_crt, feature_pipeline, "
  104|         "dataset_integrity, model_runners, regime_governor, convergence_controller, "
  105|         "acceptance_controller, live_integration, perp_funding_data, uat, "
  106|         "_comment_parent_crt) and silently revert 10 more (crt_engine 45->29 keys among them) "
  107|         "-- confirmed by direct measurement, and independently corroborated by "
  108|         "_promote_v4_bnb_cutover.py's own documented reason for bypassing PromotionManager. "
  109|         "ConfigValidator was NOT run and is NOT claimed: XAUUSD's ~4 executions across 47,275 "
  110|         "bars cannot clear config_validator.min_trades_per_instrument=10, so score/"
  111|         "score_std_dev stay null, matching the v3_unified_market_structure_2026_09 precedent. "
  112|         "Parity proof (byte-identical XAUUSD ledger vs the active config) is Phase G2, run "
  113|         "separately after this file is written."
  114|     )
  115| 
  116|     out_path.write_text(json.dumps(new_cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
  117|     print(f"wrote {out_path.relative_to(ROOT)}")
  118|     print(f"  version     : {new_cfg['version']}")
  119|     print(f"  config_id   : {new_cfg['config_id']}")
  120|     print(f"  config_hash : {new_cfg['config_hash']}")
  121|     print(f"  params keys : {len(new_cfg['params'])}")
  122|     print(f"  top-level sections: {len(new_cfg)} (source had {len(active_cfg)})")
  123|     return 0

### scripts.maintenance.g1_build_v4_crt_sot_config:build_declared_params_47  (scripts/maintenance/g1_build_v4_crt_sot_config.py:52-72)
   52| def build_declared_params_47() -> dict:
   53|     """Reuse Phase A/B's own proven functions rather than re-deriving the field set."""
   54|     census = _load_module(
   55|         "crt_threshold_authority_census",
   56|         ROOT / "scripts" / "analysis" / "crt_threshold_authority_census.py",
   57|     )
   58|     report = census.build_census()
   59|     if report["active_version"] != SOURCE_VERSION:
   60|         raise SystemExit(
   61|             f"census ran against {report['active_version']!r}, expected {SOURCE_VERSION!r} -- "
   62|             "ACTIVE_VERSION moved since this script was authored, re-verify before running."
   63|         )
   64| 
   65|     parity = _load_module(
   66|         "crt_declare_all_knobs_parity",
   67|         ROOT / "scripts" / "analysis" / "crt_declare_all_knobs_parity.py",
   68|     )
   69|     active_cfg = json.loads(
   70|         (ROOT / "configs" / "production" / f"{SOURCE_VERSION}.json").read_text(encoding="utf-8")
   71|     )
   72|     return parity.build_declared_params(active_cfg, report)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:_compute_params_hash  src/config_layer/production_config.py:90  `def _compute_params_hash(params: dict) -> str:`  - Compute SHA-256 of params dict (sorted keys for determinism).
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

