EPIC-86 TIER D batch 21 (wave D1): 3 flows, ~1081 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0084 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0084 (tier D) - root scripts.analysis.feature_surface_closure_audit:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_audit -> _resolve_lineage_census -> _load_json -> _load_yaml -> _index_lineage -> _ontology_index -> _consumer_features
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_surface_closure_audit:main  (scripts/analysis/feature_surface_closure_audit.py:815-830)
  815| def main() -> int:
  816|     audit = run_audit()
  817|     out = _GOV
  818|     out.mkdir(parents=True, exist_ok=True)
  819|     stem = f"feature_surface_closure_audit-{_DATE}"
  820|     jp = out / f"{stem}.json"
  821|     mp = out / f"{stem}.md"
  822|     jp.write_text(json.dumps(audit, indent=2, default=str), encoding="utf-8")
  823|     mp.write_text(_to_md(audit), encoding="utf-8")
  824|     v = audit["closure_verdict"]
  825|     r = audit["rollup"]
  826|     print(f"Feature Surface Closure Audit → {jp.relative_to(_ROOT)}")
  827|     print(f"  {v['summary']}")
  828|     print(f"  statuses: {r['closure_status_counts']}")
  829|     print(f"  FC1-A: {audit['fc1a_status']['contract_status']}")
  830|     return 0

### scripts.analysis.feature_surface_closure_audit:run_audit  (scripts/analysis/feature_surface_closure_audit.py:365-624)
  365| def run_audit() -> dict:
  366|     _lineage_path = _resolve_lineage_census()
  367|     lineage_doc = _load_json(_lineage_path) or {}
  368|     graph = _load_json("docs/governance/phase1_run1_feature_producer_consumer_graph-2026-07-10.json") or {}
  369|     consumer_man = _load_json("docs/governance/feature_consumer_binding_manifest_fc05-2026-07-10.json") or {}
  370|     dep = _load_json("docs/governance/feature_dependency_graph_fc05-2026-07-10.json") or {}
  371|     contract = _load_json("docs/governance/feature_contract_v1-2026-07-10.json") or {}
  372|     identity_reg = _load_json("docs/governance/phase1_feature_identity_registry-2026-07-10.json") or {}
  373|     universe = _load_json("docs/governance/phase1_run1_feature_universe_census-2026-07-10.json") or {}
  374|     fc05_closure = _load_json("docs/governance/feature_pipeline_fc05_closure_manifest-2026-07-10.json") or {}
  375|     fc1a_contract = _load_json("docs/governance/feature_pipeline_change_contracts/FC1-A-SWING-CAUSAL.json") or {}
  376|     pit_decision = _load_json("docs/governance/pit_phaseA_centered_swing_decision_record-2026-07-11.json") or {}
  377|     grandpa = _load_json("docs/governance/feature-math-grandfather-retirements.json") or {}
  378|     geom_sum = _load_json("docs/governance/geometry_census_summary.json") or {}
  379|     ont = _load_yaml("configs/formulas/market_ontology.yaml")
  380| 
  381|     lineage_by = _index_lineage(lineage_doc.get("features") or [])
  382|     ont_idx = _ontology_index(ont)
  383|     cons_by = _consumer_features(consumer_man.get("consumers") or [])
  384|     dep_by = _dep_nodes(dep)
  385|     contract_by = _index_contract(contract)
  386|     id_by = _identity_by_name(identity_reg.get("identities") or [])
  387|     writes = _write_sites(graph)
  388|     model_exp = _rr_zone_exposure()
  389|     zero_idx = set((model_exp.get("rr") or {}).get("zero_indices") or [])
  390| 
  391|     # zone weight mass per dim
  392|     zone_mass = [0.0] * CANONICAL_FEATURE_DIM
  393|     zone_path = _ROOT / "models" / "zone_registry.json"
  394|     if zone_path.is_file():
  395|         z = json.loads(zone_path.read_text(encoding="utf-8"))
  396|         for zone in z.get("zones") or []:
  397|             w = zone.get("weights") or []
  398|             for i, wi in enumerate(w):
  399|                 if i < len(zone_mass):
  400|                     zone_mass[i] += abs(float(wi))
  401| 
  402|     rows = []
  403|     for idx, name in enumerate(CANONICAL_FEATURES):
  404|         lin = lineage_by.get(name)
  405|         pit_class = (lin or {}).get("pit_class")
  406|         overlay = _fc1a_overlay(name, pit_class)
  407|         ont_hit = None
  408|         for key in (name, name.upper(), f"FEAT-{name.upper()}", f"FM-{name}"):
  409|             if key in ont_idx:
  410|                 ont_hit = {"key": key, "section": ont_idx[key].get("_ontology_section"),
  411|                            "id": ont_idx[key].get("id") or ont_idx[key].get("feature_id")}
  412|                 break
  413|         # derived_metrics / primitives by key or aliases (e.g. wick_size → candle_range)
  414|         if not ont_hit and ont:
  415|             for section in ("derived_metrics", "feature_compositions", "primitives"):
  416|                 block = ont.get(section)
  417|                 if isinstance(block, dict):
  418|                     if name in block:
  419|                         ont_hit = {"key": name, "section": section, "id": block[name].get("id")}
  420|                         break
  421|                     for k, item in block.items():
  422|                         if not isinstance(item, dict):
  423|                             continue
  424|                         aliases = item.get("aliases") or []
  425|                         if name in aliases or item.get("vector_key") == name:
  426|                             ont_hit = {
  427|                                 "key": k,
  428|                                 "section": section,
  429|                                 "id": item.get("id"),
  430|                                 "via_alias": True,
  431|                                 "canonical_ontology_key": k,
  432|                             }
  433|                             break
  434|                     if ont_hit:
  435|                         break
  436|                 if isinstance(block, list):
  437|                     for item in block:
  438|                         if isinstance(item, dict) and item.get("name") == name:
  439|                             ont_hit = {"key": name, "section": section, "id": item.get("id")}
  440|                             break
  441| 
  442|         rr_active = idx not in zero_idx if model_exp.get("rr") else None
  443|         row = {
  444|             "index": idx,
  445|             "name": name,
  446|             "in_schema": True,
  447|             "lineage": lin is not None,
  448|             "pit_class_census": pit_class,
  449|             "pit_class_effective": overlay.get("post_fc1a_pit_class") or pit_class,
  450|             "formula_id": (lin or {}).get("formula_id"),
  451|             "impl_refs": (lin or {}).get("impl_refs") or [],
  452|             "lineage_consumers": (lin or {}).get("consumers") or [],
  453|             "binding_consumers": cons_by.get(name) or [],
  454|             "consumers": list(dict.fromkeys((lin or {}).get("consumers") or [] + (cons_by.get(name) or []))),
  455|             "has_producer": name in writes or bool((lin or {}).get("impl_refs")),
  456|             "write_sites": writes.get(name) or [],
  457|             "dependency_node": bool(name in dep_by or any(
  458|                 (n.get("name") if isinstance(n, dict) else None) == name
  459|                 for n in (dep_by.values() if isinstance(list(dep_by.values())[:1], list) else [])
  460|             ) or name in dep_by),
  461|             "ontology_hit": ont_hit,
  462|             "identity_registry": [
  463|                 {"feature_id": i.get("feature_id"), "status": i.get("status"),
  464|                  "temporal": i.get("temporal_semantics")}
  465|                 for i in id_by.get(name) or []
  466|             ],
  467|             "contract_v1": contract_by.get(name) is not None or name in (
  468|                 contract.get("vector_members") or []
  469|             ),
  470|             "fc1a_overlay": overlay,
  471|             "model_exposure": {
  472|                 "rr_active": rr_active,
  473|                 "rr_zeroed": idx in zero_idx if model_exp.get("rr") else None,
  474|                 "rr_pit_unclean": (model_exp.get("rr") or {}).get("pit_status") == "PIT_UNCLEAN_CENTERED_SWINGS",
  475|                 "zone_weight_mass_sum": zone_mass[idx] if idx < len(zone_mass) else None,
  476|                 "zone_pit_unclean": (model_exp.get("zone") or {}).get("pit_status") == "PIT_UNCLEAN_CENTERED_SWINGS",
  477|             },
  478|         }
  479|         # fix consumers list construction
  480|         row["consumers"] = list(dict.fromkeys(
  481|             list((lin or {}).get("consumers") or []) + list(cons_by.get(name) or [])
  482|         ))
  483|         # dependency: check nodes dict keys
  484|         if isinstance(dep.get("nodes"), dict):
  485|             row["dependency_node"] = name in dep["nodes"]
  486|         elif isinstance(dep.get("nodes"), list):
  487|             row["dependency_node"] = any(
  488|                 (n.get("name") or n.get("feature")) == name for n in dep["nodes"] if isinstance(n, dict)
  489|             )
  490|         row["closure"] = _closure_status(row)
  491|         row["closure_status"] = row["closure"]["code_status"]
  492|         rows.append(row)
  493| 
  494|     status_counts = Counter(r["closure_status"] for r in rows)
  495|     doc_counts = Counter(r["closure"]["doc_alignment"] for r in rows)
  496|     pit_effective = Counter(r["pit_class_effective"] for r in rows)
  497|     pit_census = Counter(r["pit_class_census"] for r in rows)
  498| 
  499|     # family rollups
  500|     families = {
  501|         "ohlcv_raw": ["open", "high", "low", "close", "volume"],
  502|         "volume_derived": ["volume_ratio", "volume_spike"],
  503|         "ema_trend": ["ema_fast", "ema_slow", "ema_spread", "trend_bias", "trend_strength_z", "momentum_score"],
  504|         "volatility": ["atr", "volatility_ratio", "volatility_regime"],
  505|         "momentum_indicators": ["rsi_14", "macd_line", "macd_signal", "macd_hist"],
  506|         "structure_fc1a": sorted(_FC1A_STRUCTURE),
  507|         "retest_secondaries": sorted(_FC1A_RETEST_SECONDARIES),
  508|         "candle_anatomy": ["body_size", "wick_size", "body_ratio", "disp_strength"],
  509|         "calendar": ["session", "hour_of_day"],
  510|     }
  511|     family_status = {}
  512|     for fam, names in families.items():
  513|         sub = [r for r in rows if r["name"] in names]
  514|         family_status[fam] = {
  515|             "n": len(sub),
  516|             "status_counts": dict(Counter(r["closure_status"] for r in sub)),
  517|             "doc_alignment": dict(Counter(r["closure"]["doc_alignment"] for r in sub)),
  518|             "members": [r["name"] for r in sub],
  519|         }
  520| 
  521|     open_remediations = {
  522|         "FC1-A": {
  523|             "status": fc1a_contract.get("status"),
  524|             "change_id": fc1a_contract.get("implementation_change_id") or "CH-fc1a-swing-causal",
  525|             "affects": sorted(_FC1A_STRUCTURE | _FC1A_RETEST_SECONDARIES),
  526|         },
  527|         "FC1-B-VOLUME": _load_json("docs/governance/feature_pipeline_change_contracts/FC1-B-VOLUME-SEMANTIC-SPLIT.json"),
  528|         "FC1-C-FM-IDENTITY": _load_json("docs/governance/feature_pipeline_change_contracts/FC1-C-FM-IDENTITY-SEPARATION.json"),
  529|         "FC1-D-VOLREGIME": _load_json("docs/governance/feature_pipeline_change_contracts/FC1-D-VOLREGIME-CAUSAL.json"),
  530|         "F-051": "registered; FC1-A implemented",
  531|         "rr_zone_provenance": {
  532|             "rr": (model_exp.get("rr") or {}).get("pit_status"),
  533|             "zone": (model_exp.get("zone") or {}).get("pit_status"),
  534|             "rule": "no promote/re-enable/economic evidence without causal revalidation",
  535|         },
  536|     }
  537|     # strip bulky contract bodies — keep status only
  538|     for k in ("FC1-B-VOLUME", "FC1-C-FM-IDENTITY", "FC1-D-VOLREGIME"):
  539|         c = open_remediations[k]
  540|         if isinstance(c, dict):
  541|             open_remediations[k] = {
  542|                 "status": c.get("status"),
  543|                 "title": c.get("title"),
  544|                 "change_id": c.get("change_id"),
  545|             }
  546| 
  547|     # grandfather residual
  548|     gd_open = []
  549|     if isinstance(grandpa, dict):
  550|         for item in grandpa.get("active") or grandpa.get("pins") or grandpa.get("retirements") or []:
  551|             if isinstance(item, dict) and item.get("status") not in ("RETIRED", "CLOSED", None):
  552|                 gd_open.append(item.get("id") or item.get("gd_id") or item)
  553|         # common shape: list under various keys
  554|         for key in ("grandfathered", "active_pins", "open"):
  555|             for item in grandpa.get(key) or []:
  556|                 if isinstance(item, dict):
  557|                     gd_open.append(item.get("id") or item)
  558| 
  559|     audit = {
  560|         "artifact": "feature_surface_closure_audit",
  561|         "generated_at": datetime.now(timezone.utc).isoformat(),
  562|         "date": _DATE,
  563|         "active_version": (_ROOT / "configs/production/ACTIVE_VERSION").read_text(encoding="utf-8").strip(),
  564|         "schema": {
  565|             "canonical_feature_dim": CANONICAL_FEATURE_DIM,
  566|             "n_features": len(CANONICAL_FEATURES),
  567|             "schema_hash_md5": SCHEMA_HASH,
  568|             "feature_order_hash": FEATURE_ORDER_HASH,
  569|             "order": list(CANONICAL_FEATURES),
  570|         },
  571|         "sources": {
  572|             "lineage_census": _lineage_path,
  573|             "producer_consumer_graph": "docs/governance/phase1_run1_feature_producer_consumer_graph-2026-07-10.json",
  574|             "consumer_binding_manifest": "docs/governance/feature_consumer_binding_manifest_fc05-2026-07-10.json",
  575|             "dependency_graph": "docs/governance/feature_dependency_graph_fc05-2026-07-10.json",
  576|             "feature_contract_v1": "docs/governance/feature_contract_v1-2026-07-10.json",
  577|             "identity_registry": "docs/governance/phase1_feature_identity_registry-2026-07-10.json",
  578|             "universe_census": "docs/governance/phase1_run1_feature_universe_census-2026-07-10.json",
  579|             "ontology": "configs/formulas/market_ontology.yaml",
  580|             "fc05_closure_manifest": "docs/governance/feature_pipeline_fc05_closure_manifest-2026-07-10.json",
  581|             "fc1a_contract": "docs/governance/feature_pipeline_change_contracts/FC1-A-SWING-CAUSAL.json",
  582|             "fc1a_impl": "docs/governance/fc1a_post_implementation_measurement-2026-07-11.md",
  583|             "pit_decision": "docs/governance/pit_phaseA_centered_swing_decision_record-2026-07-11.json",
  584|             "geometry_census_summary": "docs/governance/geometry_census_summary.json",
  585|             "rr_provenance": "models/rr_model.provenance.json",
  586|             "zone_provenance": "models/zone_registry.provenance.json",
  587|         },
  588|         "fc05_prior_status": {
  589|             "FEATURE_PIPELINE_FC05_STATUS": fc05_closure.get("FEATURE_PIPELINE_FC05_STATUS"),
  590|             "dependency_graph_status": fc05_closure.get("dependency_graph_status"),
  591|             "formula_collision_status": fc05_closure.get("formula_collision_status"),
  592|             "consumer_binding_status": fc05_closure.get("consumer_binding_status"),
  593|             "volatility_regime_verdict": fc05_closure.get("volatility_regime_verdict"),
  594|             "unresolved_unknowns": fc05_closure.get("unresolved_unknowns"),
  595|         },
  596|         "fc1a_status": {
  597|             "contract_status": fc1a_contract.get("status"),
  598|             "implementation_change_id": "CH-fc1a-swing-causal",
  599|             "finding": "F-051",
  600|             "structure_features_remapped": sorted(_FC1A_STRUCTURE),
  601|             "ledger_importance": "INCONCLUSIVE (PC-2 failed) — see F-051",
  602|         },
  603|         "model_artifact_exposure": model_exp,
  604|         "geometry_census_summary": geom_sum.get("counts") if isinstance(geom_sum, dict) else None,
  605|         "rollup": {
  606|             "closure_status_counts": dict(status_counts),
  607|             "doc_alignment_counts": dict(doc_counts),
  608|             "pit_class_census_counts": dict(pit_census),
  609|             "pit_class_effective_counts": dict(pit_effective),
  610|             "n_ontology_hits": sum(1 for r in rows if r["ontology_hit"]),
  611|             "n_identity_registry_hits": sum(1 for r in rows if r["identity_registry"]),
  612|             "n_with_write_sites": sum(1 for r in rows if r["write_sites"]),
  613|             "n_rr_active_dims": sum(1 for r in rows if r["model_exposure"].get("rr_active")),
  614|             "n_doc_stale_pit_after_fc1a": sum(
  615|                 1 for r in rows if r.get("fc1a_overlay", {}).get("doc_stale")
  616|             ),
  617|             "n_with_artifact_flags": sum(1 for r in rows if r["closure"].get("artifact_flags")),
  618|         },
  619|         "families": family_status,
  620|         "open_remediations": open_remediations,
  621|         "features": rows,
  622|         "closure_verdict": _overall_verdict(status_counts, rows),
  623|     }
  624|     return audit

### scripts.analysis.feature_surface_closure_audit:_resolve_lineage_census  (scripts/analysis/feature_surface_closure_audit.py:339-362)
  339| def _resolve_lineage_census() -> str:
  340|     """Resolve the current lineage census through the stable pointer (sha-verified),
  341|     falling back to the freshest embedded generated_at_utc — never by filename date."""
  342|     import hashlib
  343|     ptr = _ROOT / "docs/governance/feature_38_lineage_census.LATEST.json"
  344|     if ptr.is_file():
  345|         try:
  346|             meta = json.loads(ptr.read_text(encoding="utf-8"))
  347|             target = _ROOT / str(meta.get("path", ""))
  348|             if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == meta.get("sha256"):
  349|                 return str(meta["path"])
  350|         except Exception:
  351|             pass
  352|     best, best_ts = None, ""
  353|     for p in (_ROOT / "docs/governance").glob("feature_38_lineage_census-*.json"):
  354|         try:
  355|             ts = str(json.loads(p.read_text(encoding="utf-8")).get("generated_at_utc") or "")
  356|         except Exception:
  357|             continue
  358|         if ts > best_ts:
  359|             best, best_ts = p, ts
  360|     if best is None:
  361|         raise FileNotFoundError("no readable feature_38_lineage_census-*.json")
  362|     return str(best.relative_to(_ROOT)).replace("\\", "/")

### scripts.analysis.feature_surface_closure_audit:_load_yaml  (scripts/analysis/feature_surface_closure_audit.py:66-71)
   66| def _load_yaml(rel: str) -> Any:
   67|     import yaml
   68|     p = _ROOT / rel
   69|     if not p.is_file():
   70|         return None
   71|     return yaml.safe_load(p.read_text(encoding="utf-8"))

### scripts.analysis.feature_surface_closure_audit:_ontology_index  (scripts/analysis/feature_surface_closure_audit.py:74-135)
   74| def _ontology_index(ont: dict | None) -> dict[str, dict]:
   75|     """Map name / id / aliases → ontology record with section."""
   76|     out: dict[str, dict] = {}
   77|     if not ont:
   78|         return out
   79|     for section in ("primitives", "feature_compositions", "derived_metrics", "base_inputs"):
   80|         block = ont.get(section) or {}
   81|         if isinstance(block, dict):
   82|             items = block.values() if not any(isinstance(v, list) for v in block.values()) else []
   83|             # handle list-or-dict
   84|             if isinstance(block, list):
   85|                 items = block
   86|             elif all(isinstance(v, dict) for v in block.values()):
   87|                 items = list(block.values())
   88|             else:
   89|                 items = [block] if block else []
   90|         elif isinstance(block, list):
   91|             items = block
   92|         else:
   93|             continue
   94|         for item in items:
   95|             if not isinstance(item, dict):
   96|                 continue
   97|             rec = {**item, "_ontology_section": section}
   98|             names = []
   99|             for k in ("name", "id", "feature_id", "canonical_name", "key"):
  100|                 if item.get(k):
  101|                     names.append(str(item[k]))
  102|             for a in item.get("aliases") or item.get("legacy_names") or []:
  103|                 names.append(str(a))
  104|             # also index by bare formula keys used in derived_metrics
  105|             if section == "derived_metrics":
  106|                 # yaml may be list of dicts with name field
  107|                 pass
  108|             for n in names:
  109|                 out[n] = rec
  110|                 # also strip FEAT- / FM- prefixes variants
  111|                 if n.startswith("FEAT-"):
  112|                     out[n.replace("FEAT-", "").lower().replace("_", "")] = rec
  113|     # second pass: list-style sections common in this ontology
  114|     for section in ("primitives", "feature_compositions", "derived_metrics"):
  115|         block = ont.get(section)
  116|         if isinstance(block, list):
  117|             for item in block:
  118|                 if not isinstance(item, dict):
  119|                     continue
  120|                 rec = {**item, "_ontology_section": section}
  121|                 for k in ("name", "id", "feature_id", "canonical_name"):
  122|                     if item.get(k):
  123|                         out[str(item[k])] = rec
  124|                 if item.get("name"):
  125|                     out[str(item["name"])] = rec
  126|         elif isinstance(block, dict):
  127|             for key, item in block.items():
  128|                 if isinstance(item, dict):
  129|                     rec = {**item, "_ontology_section": section, "_map_key": key}
  130|                     out[str(key)] = rec
  131|                     if item.get("name"):
  132|                         out[str(item["name"])] = rec
  133|                     if item.get("id"):
  134|                         out[str(item["id"])] = rec
  135|     return out

### scripts.analysis.feature_surface_closure_audit:_consumer_features  (scripts/analysis/feature_surface_closure_audit.py:153-161)
  153| def _consumer_features(consumers: list) -> dict[str, list[str]]:
  154|     """feature → list of active consumer names."""
  155|     m: dict[str, list[str]] = defaultdict(list)
  156|     for c in consumers or []:
  157|         name = c.get("consumer") or c.get("name") or "?"
  158|         active = c.get("active", True)
  159|         for f in c.get("features") or []:
  160|             m[str(f)].append(f"{name}{'[active]' if active else '[inactive]'}")
  161|     return m
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_surface_closure_audit:_to_md  scripts/analysis/feature_surface_closure_audit.py:680  `def _to_md(audit: dict) -> str:`
- scripts.analysis.feature_surface_closure_audit:_dep_nodes  scripts/analysis/feature_surface_closure_audit.py:164  `def _dep_nodes(dep: dict | None) -> dict[str, dict]:`
- scripts.analysis.feature_surface_closure_audit:_index_contract  scripts/analysis/feature_surface_closure_audit.py:142  `def _index_contract(contract: dict | None) -> dict[str, dict]:`
- scripts.analysis.feature_surface_closure_audit:_identity_by_name  scripts/analysis/feature_surface_closure_audit.py:175  `def _identity_by_name(identities: list) -> dict[str, list[dict]]:`
- scripts.analysis.feature_surface_closure_audit:_write_sites  scripts/analysis/feature_surface_closure_audit.py:184  `def _write_sites(graph: dict | None) -> dict[str, list]:`
- scripts.analysis.feature_surface_closure_audit:_rr_zone_exposure  scripts/analysis/feature_surface_closure_audit.py:190  `def _rr_zone_exposure() -> dict[str, Any]:`
- scripts.analysis.feature_surface_closure_audit:_fc1a_overlay  scripts/analysis/feature_surface_closure_audit.py:222  `def _fc1a_overlay(name: str, pit_class: str | None) -> dict[str, Any]:`  - Post-FC1-A PIT status for structure family (code-verified binding).
- scripts.analysis.feature_surface_closure_audit:_closure_status  scripts/analysis/feature_surface_closure_audit.py:267  `def _closure_status(row: dict) -> dict:`  - Split code-surface closure from doc alignment and artifact exposure.
- scripts.analysis.feature_surface_closure_audit:_overall_verdict  scripts/analysis/feature_surface_closure_audit.py:627  `def _overall_verdict(status_counts: Counter, rows: list) -> dict:`  - Surface-level verdict — no economic claims.
TRIVIAL (omitted, <= 4 lines): _load_json, _index_lineage

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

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


============================== PACKET D-0088 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0088 (tier D) - root scripts.analysis.feature_trace_report:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args -> _assert_stage_list_matches_run_source -> _build_stage_provenance -> _build_ontology_index -> _build_lineage_index -> _build_fm_id_index -> _normalization_method
- Called from: scripts.analysis.feature_trace_report:_build_feature_entry

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_trace_report:main  (scripts/analysis/feature_trace_report.py:976-1068)
  976| def main() -> int:
  977|     args = _parse_args()
  978|     if args.start_bar < 1 or args.end_bar < args.start_bar:
  979|         print(f"ERROR: invalid bar range --start-bar {args.start_bar} --end-bar {args.end_bar}", file=sys.stderr)
  980|         return 1
  981| 
  982|     _assert_stage_list_matches_run_source()
  983| 
  984|     csv_path = Path(args.csv)
  985|     if not csv_path.is_absolute():
  986|         csv_path = ROOT / csv_path
  987|     if not csv_path.exists():
  988|         print(f"ERROR: csv not found: {csv_path}", file=sys.stderr)
  989|         return 1
  990| 
  991|     logger.info("Loading %s ...", csv_path)
  992|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  993|     raw = _corpus_load(csv_path, sequence_check=False).frame()
  994|     csv_sha256 = _sha256(csv_path)
  995| 
  996|     from config_layer.production_config import get_active_version, get_prod_section
  997|     prod_version = get_active_version()
  998|     fp_cfg = get_prod_section("feature_pipeline")
  999| 
 1000|     if args.end_bar > len(raw):
 1001|         print(f"ERROR: --end-bar {args.end_bar} exceeds dataset length {len(raw)}", file=sys.stderr)
 1002|         return 1
 1003| 
 1004|     pipe = FeaturePipeline(raw, cfg=fp_cfg)
 1005|     raw_cols = set(pipe.df.columns)  # columns present BEFORE any stage runs (predates the pipeline)
 1006|     logger.info("Running FeaturePipeline stages over %d raw bars (complete dataset; finalize() "
 1007|                 "deliberately SKIPPED so warmup bars survive) ...", len(raw))
 1008| 
 1009|     snap_vol_seed = None
 1010|     snap_pre_norm_trend = None
 1011|     col_sets = []
 1012|     window_snaps = []
 1013|     for stage in PIPELINE_STAGES:
 1014|         getattr(pipe, stage)()
 1015|         if stage == "compute_volume_features":
 1016|             snap_vol_seed = pipe.df["volume_spike"].iloc[:args.end_bar].copy()
 1017|         elif stage == "compute_trend_features":
 1018|             snap_pre_norm_trend = pipe.df["trend_strength_z"].iloc[:args.end_bar].copy()
 1019|         col_sets.append(set(pipe.df.columns))
 1020|         window_snaps.append(pipe.df.iloc[:args.end_bar].copy())
 1021| 
 1022|     df = pipe.df  # full 47,275-row (or whatever the CSV has), pre-finalize, NaN-intact frame
 1023|     stage_provenance = _build_stage_provenance(raw_cols, col_sets, window_snaps)
 1024|     del window_snaps  # no longer needed once provenance is derived
 1025| 
 1026|     ont = load_ontology()
 1027|     ontology_index = _build_ontology_index(ont)
 1028|     lineage = _build_lineage_index(ont)
 1029|     for name in CANONICAL_FEATURES:
 1030|         _normalization_method(name, fp_cfg)  # coverage assertion by call (raises if unclassified)
 1031| 
 1032|     first_valid = {name: df[name].first_valid_index() for name in CANONICAL_FEATURES}
 1033|     col_first_valid = {col: df[col].first_valid_index() for col in df.columns}
 1034|     numeric_cols = [n for n in CANONICAL_FEATURES if n not in RAW_OHLCV_NOTES]
 1035|     rank_df = df[numeric_cols].rank(pct=True)
 1036| 
 1037|     out_dir = Path(args.output_dir)
 1038|     if not out_dir.is_absolute():
 1039|         out_dir = ROOT / out_dir
 1040|     out_dir.mkdir(parents=True, exist_ok=True)
 1041|     tag = f"_{args.run_tag}" if args.run_tag else ""
 1042|     stem = f"xauusd_m15_bars_{args.start_bar:04d}_{args.end_bar:04d}{tag}"
 1043|     md_path = out_dir / f"{stem}.md"
 1044|     jsonl_path = out_dir / f"{stem}.jsonl"
 1045| 
 1046|     md_parts = [_render_header(args, csv_path, csv_sha256, prod_version, first_valid, len(df),
 1047|                                stage_provenance)]
 1048|     jsonl_lines = []
 1049| 
 1050|     for bar_number in range(args.start_bar, args.end_bar + 1):
 1051|         row_idx = bar_number - 1
 1052|         row = df.iloc[row_idx]
 1053|         rank_row = rank_df.iloc[row_idx]
 1054|         record = _build_bar_record(
 1055|             bar_number, row, ontology_index, rank_row, fp_cfg, ont, first_valid,
 1056|             snap_vol_seed, snap_pre_norm_trend, csv_path, csv_sha256, prod_version,
 1057|             lineage, stage_provenance, col_first_valid,
 1058|         )
 1059|         md_parts.append(_render_bar_markdown(record))
 1060|         jsonl_lines.append(json.dumps(record, sort_keys=False))
 1061| 
 1062|     md_path.write_text("\n".join(md_parts), encoding="utf-8")
 1063|     jsonl_path.write_text("\n".join(jsonl_lines) + "\n", encoding="utf-8")
 1064| 
 1065|     print(f"Wrote {md_path}")
 1066|     print(f"Wrote {jsonl_path}")
 1067|     print(f"Rendered bars {args.start_bar}-{args.end_bar} ({args.end_bar - args.start_bar + 1} total).")
 1068|     return 0

### scripts.analysis.feature_trace_report:_parse_args  (scripts/analysis/feature_trace_report.py:961-973)
  961| def _parse_args() -> argparse.Namespace:
  962|     p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  963|     p.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv",
  964|                     help="Path to the OHLCV CSV (default: data/mt5/XAUUSD_M15.csv)")
  965|     p.add_argument("--start-bar", type=int, default=1,
  966|                     help="First bar to render, 1-based (bar 1 = first CSV data row). Default: 1")
  967|     p.add_argument("--end-bar", type=int, default=100,
  968|                     help="Last bar to render, 1-based, inclusive. Default: 100")
  969|     p.add_argument("--output-dir", default="results/feature_trace",
  970|                     help="Output directory for the .md and .jsonl artifacts. Default: results/feature_trace")
  971|     p.add_argument("--run-tag", default=None,
  972|                     help="Optional filename suffix, for side-by-side reruns.")
  973|     return p.parse_args()

### scripts.analysis.feature_trace_report:_assert_stage_list_matches_run_source  (scripts/analysis/feature_trace_report.py:87-95)
   87| def _assert_stage_list_matches_run_source() -> None:
   88|     src = inspect.getsource(FeaturePipeline.run)
   89|     live_calls = _RUN_STAGE_RE.findall(src)
   90|     if live_calls != PIPELINE_STAGES:
   91|         raise RuntimeError(
   92|             "feature_trace_report.PIPELINE_STAGES is out of sync with FeaturePipeline.run()'s "
   93|             f"actual call sequence.\n  hardcoded : {PIPELINE_STAGES}\n  live run(): {live_calls}\n"
   94|             "Update PIPELINE_STAGES (and the stage narrative below it) to match the real pipeline."
   95|         )

### scripts.analysis.feature_trace_report:_build_stage_provenance  (scripts/analysis/feature_trace_report.py:608-637)
  608| def _build_stage_provenance(raw_cols: set, col_sets: list, window_snaps: list) -> dict:
  609|     """col_sets[i] / window_snaps[i] are the column set and rendered-window frame AFTER stage i.
  610|     `raw_cols` are the columns present BEFORE any stage runs (the raw OHLCV input) -- these are
  611|     never attributed to stage 1, they predate the pipeline entirely.
  612| 
  613|     Returns {column: {"born_stage_index", "born_stage_name", "rewritten_by"}} (1-based indices;
  614|     born_stage_index=0 means "raw input, no pipeline stage produced it").
  615|     """
  616|     prov: dict = {col: {"born_stage_index": 0, "born_stage_name": None, "rewritten_by": []}
  617|                   for col in raw_cols}
  618|     for i, cols in enumerate(col_sets):
  619|         prev = col_sets[i - 1] if i else raw_cols
  620|         for col in cols - prev:
  621|             prov[col] = {
  622|                 "born_stage_index": i + 1,
  623|                 "born_stage_name": PIPELINE_STAGES[i],
  624|                 "rewritten_by": [],
  625|             }
  626|     # Rewrite detection: same column, different values across consecutive stage snapshots.
  627|     for i in range(1, len(window_snaps)):
  628|         prev_df, cur_df = window_snaps[i - 1], window_snaps[i]
  629|         for col in set(prev_df.columns) & set(cur_df.columns):
  630|             a, b = prev_df[col], cur_df[col]
  631|             if not a.equals(b):
  632|                 prov.setdefault(col, {"born_stage_index": None, "born_stage_name": None,
  633|                                       "rewritten_by": []})
  634|                 prov[col]["rewritten_by"].append(
  635|                     {"stage_index": i + 1, "stage_name": PIPELINE_STAGES[i]}
  636|                 )
  637|     return prov

### scripts.analysis.feature_trace_report:_build_ontology_index  (scripts/analysis/feature_trace_report.py:118-132)
  118| def _build_ontology_index(ont: dict) -> dict:
  119|     index: dict = {}
  120|     for section in _ONTOLOGY_SECTIONS:
  121|         for name, spec in (ont.get(section) or {}).items():
  122|             vk = (spec.get("lineage") or {}).get("vector_key")
  123|             if vk:
  124|                 index[vk] = {"section": section, "name": name, "spec": spec}
  125|     missing = [n for n in CANONICAL_FEATURES if n not in index and n not in RAW_OHLCV_NOTES]
  126|     if missing:
  127|         raise RuntimeError(
  128|             f"feature_trace_report: no ontology citation source for canonical feature(s) {missing}. "
  129|             "Add a lineage.vector_key entry in configs/formulas/market_ontology.yaml, or extend "
  130|             "RAW_OHLCV_NOTES if this is a genuine base input."
  131|         )
  132|     return index

### scripts.analysis.feature_trace_report:_build_lineage_index  (scripts/analysis/feature_trace_report.py:193-199)
  193| def _build_lineage_index(ont: dict) -> dict:
  194|     graph = build_lineage_graph(ont)
  195|     return {
  196|         "depends_on": graph["depends_on"],
  197|         "base_inputs": set(graph["base_inputs"]),
  198|         "fm_ids": _build_fm_id_index(ont),
  199|     }

### scripts.analysis.feature_trace_report:_build_fm_id_index  (scripts/analysis/feature_trace_report.py:179-190)
  179| def _build_fm_id_index(ont: dict) -> dict:
  180|     """Map EVERY ontology node name -> its FM id (not just canonical-vector ones).
  181| 
  182|     Intermediate nodes carry ids too (true_range FM-040, retest_flag FM-061), so a dependency
  183|     tree can be annotated at every node rather than only at its canonical root.
  184|     """
  185|     fm: dict = {}
  186|     for section in _ONTOLOGY_SECTIONS:
  187|         for name, spec in (ont.get(section) or {}).items():
  188|             if spec.get("id"):
  189|                 fm[name] = spec["id"]
  190|     return fm

### scripts.analysis.feature_trace_report:_normalization_method  (scripts/analysis/feature_trace_report.py:315-350)
  315| def _normalization_method(name: str, cfg: dict) -> str:
  316|     if name in NORMALIZE_COLS or name in NORMALIZE_TO_NEW_COL.values():
  317|         return f"ROLLING_ZSCORE_{cfg['zscore_window']}"
  318|     if name == "volume_spike":
  319|         return (f"ADAPTIVE_PERCENTILE_{cfg['volume_spike_percentile']} "
  320|                 f"(fixed {cfg['volume_spike_fixed_fallback']}x fallback when window < "
  321|                 f"{cfg['volume_spike_min_samples']} samples)")
  322|     if name in ("ema_spread", "momentum_score"):
  323|         basis = cfg["normalization_basis"]
  324|         return "ATR_RELATIVE (divides by close-relative atr)" if basis == "atr_relative" \
  325|             else "ATR_ABSOLUTE (divides by atr*close, scale-invariant)"
  326|     if name in _ATR_ABSOLUTE_DIRECT:
  327|         return "ATR_ABSOLUTE (divides by atr*close directly, basis-independent)"
  328|     if name == "liquidity_pressure_score":
  329|         return "EXPONENTIAL_DECAY of ATR-normalized distance, bounded [0, 1]"
  330|     if name == "body_ratio":
  331|         return "BOUNDED_RATIO_NO_SCALING (body_size/candle_range, structurally in [0, 1])"
  332|     if name == "atr":
  333|         return "CLOSE_RELATIVE_RATIO (atr_14_raw/close), no further scaling"
  334|     if name == "rsi_14":
  335|         return "BOUNDED_OSCILLATOR_NO_SCALING (formula bounds to [0, 100])"
  336|     if name == "volatility_regime":
  337|         return f"ROLLING_RANK_TERCILE (window={cfg['volatility_percentile_window']})"
  338|     if name == "volume_ratio":
  339|         return "RATIO_TO_ROLLING_MEAN (volume / volume_ma20), not further scaled"
  340|     if name == "candles_since_sweep":
  341|         return "NONE (raw bar count since the last liquidity sweep)"
  342|     if name == "hour_of_day":
  343|         return "NONE (raw calendar integer 0-23, cyclic not linear)"
  344|     if name in _RAW_UNSCALED:
  345|         return "NONE (raw price/geometry units, not normalized)"
  346|     if name in _STRUCTURAL_ENUM:
  347|         return "NONE (enumerated/categorical state, not a scaled magnitude)"
  348|     if name in RAW_OHLCV_NOTES:
  349|         return "NONE (raw input)"
  350|     raise RuntimeError(f"feature_trace_report: '{name}' has no normalization-method classification")
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- scripts.analysis.feature_trace_report:_render_header  scripts/analysis/feature_trace_report.py:902  `def _render_header(args, csv_path: Path, csv_sha256: str, prod_version: str, first_valid: dict,`
- scripts.analysis.feature_trace_report:_build_bar_record  scripts/analysis/feature_trace_report.py:749  `def _build_bar_record(bar_number: int, row: "pd.Series", ontology_index: dict, rank_lookup: "pd.Series",`
- scripts.analysis.feature_trace_report:_render_bar_markdown  scripts/analysis/feature_trace_report.py:794  `def _render_bar_markdown(record: dict) -> str:`
- features.registry:build_lineage_graph  src/features/registry/__init__.py:243  `def build_lineage_graph(ontology: dict | None = None) -> dict:`  - Build the feature dependency DAG from the ontology's `depends_on` edges.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.rank[2]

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


============================== PACKET D-0090 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0090 (tier D) - root scripts.analysis.fm021_retest_depth_certification:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> resolve_frontier -> run_battery -> synthetic_boundary_corpus -> oracle_retest_flag -> oracle_recent_sweep_online -> oracle_near_fast_ema -> oracle_canonical_retest_depth
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.fm021_retest_depth_certification:main  (scripts/analysis/fm021_retest_depth_certification.py:632-679)
  632| def main() -> int:
  633|     if hasattr(sys.stdout, "reconfigure"):
  634|         sys.stdout.reconfigure(encoding="utf-8", errors="replace")
  635|     print("=" * 72)
  636|     print("M10 / F-054-RD — retest_depth GATED COMPOSITION CERTIFICATION")
  637|     print("=" * 72)
  638| 
  639|     print("\n--- Checkpoint ---")
  640|     cp = resolve_frontier()
  641|     print("FRONTIER", cp["counts"])
  642|     print("retest_depth", cp["retest_depth"]["effective_state"], "deps", cp["dag_deps"])
  643|     print("READY", cp["ready"])
  644|     if cp["retest_depth"]["effective_state"] != "READY_TO_CERTIFY":
  645|         print("REFUSED: not READY")
  646|         return 2
  647|     if sorted(cp["dag_deps"]) != ["atr", "close", "ema_fast", "liquidity_sweep"]:
  648|         print("REFUSED: DAG deps not corrected:", cp["dag_deps"])
  649|         return 2
  650|     if cp["retest_depth"].get("blocking_dependencies"):
  651|         print("REFUSED: blocking", cp["retest_depth"]["blocking_dependencies"])
  652|         return 2
  653| 
  654|     print("\n--- Battery ---")
  655|     battery = run_battery()
  656|     for section, val in battery.items():
  657|         if section in ("overall_verdict", "all_probes_pass"):
  658|             continue
  659|         if isinstance(val, dict):
  660|             print(f"[{section}]")
  661|             for k, v in val.items():
  662|                 if isinstance(v, str) and v in ("PASS", "FAIL"):
  663|                     print(f"  {k:45s} {v}")
  664|                 elif k in ("n_rows", "flag_rate", "max_abs_err"):
  665|                     print(f"  {k:45s} {v}")
  666|     print("OVERALL", battery["overall_verdict"])
  667|     if battery["overall_verdict"] != "CERTIFIED":
  668|         return 3
  669| 
  670|     art = build_artifact(cp, battery)
  671|     EVIDENCE.write_text(json.dumps(art, indent=2) + "\n", encoding="utf-8")
  672|     sha = hashlib.sha256(EVIDENCE.read_bytes()).hexdigest()
  673|     if not sha:
  674|         print("REFUSED: empty SHA")
  675|         return 4
  676|     print(f"\nARTIFACT {EVIDENCE.relative_to(_ROOT)}")
  677|     print(f"SHA256   {sha}")
  678|     print("ALL PROBES PASS — retest_depth GATED COMPOSITION CERTIFIABLE")
  679|     return 0

### scripts.analysis.fm021_retest_depth_certification:resolve_frontier  (scripts/analysis/fm021_retest_depth_certification.py:102-161)
  102| def resolve_frontier() -> dict:
  103|     from collections import Counter
  104| 
  105|     events = []
  106|     for ln in LEDGER.read_text(encoding="utf-8").splitlines():
  107|         if not ln.strip():
  108|             continue
  109|         e = json.loads(ln)
  110|         if e.get("feature_name") or e.get("target_feature"):
  111|             events.append(e)
  112|     # live DAG (authoritative after M10 dep correction)
  113|     
  114|     mod = load_py(_ROOT / "scripts" / "analysis" / "feature_dag_layers.py", "feature_dag_layers")
  115|     dag = mod.build_dag()
  116|     deps_of = {nd["name"]: nd["deps"] for nd in dag["nodes"]}
  117|     RAW = {"open", "high", "low", "close", "volume", "timestamp"}
  118|     explicit: dict[str, dict] = {}
  119|     for ev in events:
  120|         f = ev.get("feature_name") or ev.get("target_feature")
  121|         if not f:
  122|             continue
  123|         cur = explicit.setdefault(
  124|             f, {"feature_name": f, "deps": deps_of.get(f, []), "history": 0}
  125|         )
  126|         if "frontier_state" in ev:
  127|             cur["frontier_state"] = ev["frontier_state"]
  128|         cur["history"] += 1
  129|     promoted = {
  130|         f
  131|         for f, s in explicit.items()
  132|         if s.get("frontier_state") == "PROMOTED_PRODUCTION"
  133|     }
  134|     for f, s in explicit.items():
  135|         deps = deps_of.get(f, s.get("deps", []))
  136|         s["deps"] = deps  # live DAG contract
  137|         non_raw = [d for d in deps if d not in RAW]
  138|         blocking = sorted(d for d in non_raw if d not in promoted)
  139|         st = s.get("frontier_state", "UNKNOWN")
  140|         if st in ("PROMOTED_PRODUCTION", "SUPERSEDED", "STALE", "CERTIFIED"):
  141|             s["effective_state"] = st
  142|         elif blocking:
  143|             s["effective_state"] = "BLOCKED"
  144|         elif st == "UNKNOWN":
  145|             s["effective_state"] = "READY_TO_CERTIFY"
  146|         else:
  147|             s["effective_state"] = st
  148|         s["blocking_dependencies"] = blocking
  149|     counts = Counter(s["effective_state"] for s in explicit.values())
  150|     rd = explicit["retest_depth"]
  151|     return {
  152|         "counts": dict(sorted(counts.items())),
  153|         "retest_depth": rd,
  154|         "ready": sorted(
  155|             n for n, s in explicit.items() if s["effective_state"] == "READY_TO_CERTIFY"
  156|         ),
  157|         "ledger_bytes": len(LEDGER.read_bytes()),
  158|         "ledger_sha256": hashlib.sha256(LEDGER.read_bytes()).hexdigest(),
  159|         "dag_deps": deps_of["retest_depth"],
  160|         "dag_node": next(nd for nd in dag["nodes"] if nd["name"] == "retest_depth"),
  161|     }

### scripts.analysis.fm021_retest_depth_certification:run_battery  (scripts/analysis/fm021_retest_depth_certification.py:289-566)
  289| def run_battery() -> dict:
  290|     from features import derived_math as dm
  291|     from features.feature_pipeline import FeaturePipeline
  292| 
  293|     results: dict = {}
  294|     all_ok = True
  295| 
  296|     # ── Gate property tests on synthetic ────────────────────────────────────
  297|     corp = synthetic_boundary_corpus()
  298|     c, e, a, s = corp["close"], corp["ema_fast"], corp["atr"], corp["liquidity_sweep"]
  299|     flag_o = oracle_retest_flag(c, e, a, s)
  300|     recent = oracle_recent_sweep_online(s)
  301|     rd_o = oracle_canonical_retest_depth(c, e, a, s)
  302|     flag_p, rd_p = pipeline_retest_depth_from_arrays(c, e, a, s)
  303| 
  304|     # 1 no sweep ever (prefix before first sweep)
  305|     ok1 = (not recent[0]) and (flag_o[0] == 0) and (rd_o[0] == 0.0)
  306|     # 2 sweep on current + near
  307|     ok2 = flag_o[5] == 1
  308|     # 3 sweep at t-9 relative: index 5 active at 14 (lag 9)
  309|     ok3 = flag_o[14] == 1 and recent[14]
  310|     # 4 sweep at t-10 relative: index 5 inactive at 15 (lag 10)
  311|     ok4 = (not recent[15]) and flag_o[15] == 0
  312|     # 5 recent sweep + outside EMA → inactive at t=20
  313|     ok5 = flag_o[20] == 0 and recent[20]
  314|     # 6 no recent + inside → inactive at t=0
  315|     ok6 = flag_o[0] == 0 and oracle_near_fast_ema(float(c[0]), float(e[0]), float(a[0]))
  316|     # 7/8 consecutive + separated covered by reconstruction match
  317|     ok78 = bool(np.array_equal(flag_o, flag_p))
  318|     # 9 exact boundary inclusive: |c-e| == atr*c → near TRUE
  319|     ok9 = (
  320|         flag_o[27] == 1
  321|         and abs(abs(c[27] - e[27]) - (GATE_BAND * a[27] * c[27])) < 1e-12
  322|     )
  323|     # 10 immediately outside
  324|     ok10 = flag_o[28] == 0
  325| 
  326|     gate_props = {
  327|         "1_no_sweep_zero": _pass(ok1),
  328|         "2_sweep_current_near_active": _pass(ok2),
  329|         "3_sweep_lag9_active": _pass(ok3),
  330|         "4_sweep_lag10_inactive": _pass(ok4),
  331|         "5_recent_outside_inactive": _pass(ok5),
  332|         "6_no_recent_inside_inactive": _pass(ok6),
  333|         "7_8_recon_match_pipeline_flag": _pass(ok78),
  334|         "9_exact_boundary_inclusive": _pass(ok9),
  335|         "10_outside_boundary_inactive": _pass(ok10),
  336|     }
  337|     results["gate_semantics"] = gate_props
  338|     all_ok &= all(v == "PASS" for v in gate_props.values())
  339| 
  340|     # ── Kernel semantics ────────────────────────────────────────────────────
  341|     k_touch = oracle_kernel_independent(100.0, 100.0, 0.01)
  342|     k_one = oracle_kernel_independent(100.0, 99.0, 0.01)  # |1|/(0.01*100)=1
  343|     # >1 before clip: |close-ema|/(atr*close) = 3/(0.01*100)=3 → clip 1
  344|     k_gt = oracle_kernel_independent(103.0, 100.0, 0.01)
  345|     k_atr0 = oracle_kernel_independent(100.0, 99.0, 0.0)
  346|     k_atr_neg = oracle_kernel_independent(100.0, 99.0, -1.0)
  347|     k_close0 = oracle_kernel_independent(0.0, 0.0, 0.01)
  348|     k_close_neg = oracle_kernel_independent(-1.0, 0.0, 0.01)
  349|     # NaN paths AS-WIRED: match derived_math
  350|     nan_ok = True
  351|     for triple in [
  352|         (float("nan"), 100.0, 0.01),
  353|         (100.0, float("nan"), 0.01),
  354|         (100.0, 99.0, float("nan")),
  355|     ]:
  356|         o = oracle_kernel_independent(*triple)
  357|         d = dm.retest_depth(*triple)
  358|         if math.isnan(o) or math.isnan(d):
  359|             nan_ok &= math.isnan(o) and math.isnan(d)
  360|         else:
  361|             nan_ok &= abs(o - d) < 1e-12
  362| 
  363|     kernel_props = {
  364|         "11_exact_ema_touch_zero": _pass(k_touch == 0.0),
  365|         "12_kernel_exactly_1": _pass(abs(k_one - 1.0) < 1e-12),
  366|         "13_kernel_gt1_clips_to_1": _pass(k_gt == 1.0),
  367|         "14_atr_eq_0": _pass(k_atr0 == 0.0),
  368|         "15_atr_lt_0": _pass(k_atr_neg == 0.0),
  369|         "16_close_eq_0": _pass(k_close0 == 0.0),
  370|         "17_close_lt_0": _pass(k_close_neg == 0.0),
  371|         "18_19_20_nan_as_wired_parity": _pass(nan_ok),
  372|         "component_vs_derived_math_active": _pass(
  373|             all(
  374|                 abs(
  375|                     oracle_kernel_independent(100 + i * 0.1, 100.0, 0.01)
  376|                     - dm.retest_depth(100 + i * 0.1, 100.0, 0.01)
  377|                 )
  378|                 < 1e-12
  379|                 for i in range(15)
  380|             )
  381|         ),
  382|     }
  383|     results["kernel_semantics"] = kernel_props
  384|     all_ok &= all(v == "PASS" for v in kernel_props.values())
  385| 
  386|     # ── Full emission ───────────────────────────────────────────────────────
  387|     # 21 off-gate kernel>0 → 0
  388|     # construct row: no sweep, close far from ema
  389|     off_c = np.array([100.0, 105.0])
  390|     off_e = np.array([100.0, 100.0])
  391|     off_a = np.array([0.01, 0.01])
  392|     off_s = np.array([0, 0], dtype=np.int8)
  393|     off_rd = oracle_canonical_retest_depth(off_c, off_e, off_a, off_s)
  394|     ungated = abs(105.0 - 100.0) / (0.01 * 105.0)
  395|     ok21 = off_rd[1] == 0.0 and ungated > 0
  396| 
  397|     # 22 on-gate parity with FM-021
  398|     on_mask = flag_o == 1
  399|     ok22 = True
  400|     for t in np.where(on_mask)[0]:
  401|         k = oracle_kernel_independent(float(c[t]), float(e[t]), float(a[t]))
  402|         if abs(float(rd_o[t]) - k) > 1e-5:  # float32
  403|             ok22 = False
  404| 
  405|     # 24 domain
  406|     ok24 = bool(np.all((rd_o >= 0.0) & (rd_o <= 1.0)))
  407|     # 25 dtype
  408|     ok25 = rd_o.dtype == np.float32
  409|     # 26 no nan/inf on synthetic
  410|     ok26 = bool(np.all(np.isfinite(rd_o)))
  411|     # full series == pipeline reference
  412|     ok33 = bool(np.allclose(rd_o, rd_p, rtol=0, atol=0))
  413| 
  414|     full_props = {
  415|         "21_off_gate_zero_despite_kernel": _pass(ok21),
  416|         "22_on_gate_fm021_parity": _pass(ok22),
  417|         "23_off_gate_zero_contract": _pass(bool(np.all(rd_o[flag_o != 1] == 0.0))),
  418|         "24_domain_01": _pass(ok24),
  419|         "25_float32": _pass(ok25),
  420|         "26_finite": _pass(ok26),
  421|         "32_gate_parity_pipeline": _pass(ok78),
  422|         "33_full_series_parity_pipeline_arrays": _pass(ok33),
  423|     }
  424|     results["full_emission"] = full_props
  425|     all_ok &= all(v == "PASS" for v in full_props.values())
  426| 
  427|     # ── Temporal: prefix + future mutation + determinism ────────────────────
  428|     n = len(c)
  429|     cuts = [10, 20, 30]
  430|     prefix_ok = True
  431|     for cut in cuts:
  432|         f1 = oracle_retest_flag(c[:cut], e[:cut], a[:cut], s[:cut])
  433|         r1 = oracle_recent_sweep_online(s[:cut])
  434|         d1 = oracle_canonical_retest_depth(c[:cut], e[:cut], a[:cut], s[:cut])
  435|         if not (
  436|             np.array_equal(f1, flag_o[:cut])
  437|             and np.array_equal(r1, recent[:cut])
  438|             and np.array_equal(d1, rd_o[:cut])
  439|         ):
  440|             prefix_ok = False
  441| 
  442|     fut_ok = True
  443|     cut = 20
  444|     base_d = oracle_canonical_retest_depth(c[: cut + 1], e[: cut + 1], a[: cut + 1], s[: cut + 1])
  445|     c2, e2, a2, s2 = c.copy(), e.copy(), a.copy(), s.copy()
  446|     c2[cut + 1 :] = 999.0
  447|     s2[cut + 1 :] = 1
  448|     mut_d = oracle_canonical_retest_depth(c2[: cut + 1], e2[: cut + 1], a2[: cut + 1], s2[: cut + 1])
  449|     fut_ok = np.array_equal(base_d, mut_d)
  450| 
  451|     d_a = oracle_canonical_retest_depth(c, e, a, s)
  452|     d_b = oracle_canonical_retest_depth(c, e, a, s)
  453|     det_ok = np.array_equal(d_a, d_b)
  454| 
  455|     temporal = {
  456|         "27_28_29_prefix_invariance": _pass(prefix_ok),
  457|         "30_future_mutation": _pass(fut_ok),
  458|         "31_determinism": _pass(det_ok),
  459|     }
  460|     results["temporal"] = temporal
  461|     all_ok &= all(v == "PASS" for v in temporal.values())
  462| 
  463|     # ── Full FeaturePipeline pre-finalize parity (surviving rolling history) ─
  464|     # Compare on the FULL frame after feature compute, BEFORE finalize() dropna.
  465|     # Oracle reconstructed only from post-finalize rows would lose leading sweep
  466|     # history and falsely break recent_sweep (not a production defect).
  467|     df = representative_ohlcv()
  468|     fp = FeaturePipeline(df)
  469|     fp.compute_price_features()
  470|     fp.compute_volume_features()
  471|     fp.compute_indicators()
  472|     fp.compute_trend_features()
  473|     fp.compute_volatility_regime()
  474|     fp.compute_context()
  475|     fp.compute_structure_liquidity()
  476|     fp.compute_normalization()
  477|     fp.compute_canonical_price_features()
  478|     fp.compute_canonical_volatility_features()
  479|     fp.compute_canonical_ema_features()
  480|     fp.compute_canonical_trend_features()
  481|     fp.compute_canonical_structure_features()
  482|     fp.compute_canonical_temporal_features()
  483|     full = fp.df
  484|     need = ["close", "ema_fast", "atr", "liquidity_sweep", "retest_depth", "retest_flag"]
  485|     missing = [k for k in need if k not in full.columns]
  486|     if missing:
  487|         results["pipeline_corpus"] = {"status": "FAIL", "missing": missing}
  488|         all_ok = False
  489|     else:
  490|         # Restrict to rows with finite atr/close/ema (post-warmup comparable)
  491|         finite = (
  492|             np.isfinite(full["atr"].to_numpy(dtype=np.float64))
  493|             & np.isfinite(full["close"].to_numpy(dtype=np.float64))
  494|             & np.isfinite(full["ema_fast"].to_numpy(dtype=np.float64))
  495|             & np.isfinite(full["retest_depth"].to_numpy(dtype=np.float64))
  496|         )
  497|         sub = full.loc[finite]
  498|         cc = sub["close"].to_numpy(dtype=np.float64)
  499|         ee = sub["ema_fast"].to_numpy(dtype=np.float64)
  500|         aa = sub["atr"].to_numpy(dtype=np.float64)
  501|         ss = sub["liquidity_sweep"].to_numpy()
  502|         pipe_rd = sub["retest_depth"].to_numpy(dtype=np.float32)
  503|         pipe_fl = sub["retest_flag"].to_numpy(dtype=np.int8)
  504|         # Oracle must see FULL series history for rolling gate, then index into finite mask
  505|         cc_f = full["close"].to_numpy(dtype=np.float64)
  506|         ee_f = full["ema_fast"].to_numpy(dtype=np.float64)
  507|         aa_f = full["atr"].to_numpy(dtype=np.float64)
  508|         ss_f = full["liquidity_sweep"].to_numpy()
  509|         # NaN atr/close: oracle treats atr>0 close>0 gate; match production on finite subset
  510|         ora_rd_full = oracle_canonical_retest_depth(
  511|             np.nan_to_num(cc_f, nan=0.0),
  512|             np.nan_to_num(ee_f, nan=0.0),
  513|             np.nan_to_num(aa_f, nan=0.0),
  514|             np.nan_to_num(ss_f, nan=0).astype(np.int8),
  515|         )
  516|         ora_fl_full = oracle_retest_flag(
  517|             np.nan_to_num(cc_f, nan=0.0),
  518|             np.nan_to_num(ee_f, nan=0.0),
  519|             np.nan_to_num(aa_f, nan=0.0),
  520|             np.nan_to_num(ss_f, nan=0).astype(np.int8),
  521|         )
  522|         ora_rd = ora_rd_full[finite]
  523|         ora_fl = ora_fl_full[finite]
  524|         gate_eq = bool(np.array_equal(ora_fl, pipe_fl))
  525|         series_eq = bool(np.allclose(ora_rd, pipe_rd, rtol=0, atol=0))
  526|         act = ora_fl == 1
  527|         comp_ok = True
  528|         for t in np.where(act)[0]:
  529|             if abs(
  530|                 float(ora_rd[t])
  531|                 - dm.retest_depth(float(cc[t]), float(ee[t]), float(aa[t]))
  532|             ) > 1e-5:
  533|                 comp_ok = False
  534|         off = ora_fl != 1
  535|         off_ok = bool(np.all(ora_rd[off] == 0.0))
  536|         # finalize survivorship contract on the pre-finalize emission:
  537|         # off-flag bars have exactly 0.0 and retest_depth has no NaN (Phase 0)
  538|         fin_ok = bool(
  539|             (full["retest_depth"].isna().sum() == 0)
  540|             and (((full["retest_flag"] != 1) & (full["retest_depth"] != 0.0)).sum() == 0)
  541|         )
  542|         corpus = {
  543|             "35_synthetic_boundary_parity": _pass(ok33),
  544|             "36_representative_corpus_series_parity": _pass(series_eq),
  545|             "32_corpus_gate_parity": _pass(gate_eq),
  546|             "34_active_row_derived_math": _pass(comp_ok),
  547|             "21_corpus_off_gate_zero": _pass(off_ok),
  548|             "23_off_gate_zero_no_nan": _pass(fin_ok),
  549|             "n_rows": int(len(sub)),
  550|             "flag_rate": float(act.mean()) if len(act) else 0.0,
  551|             "max_abs_err": float(
  552|                 np.max(np.abs(ora_rd.astype(np.float64) - pipe_rd.astype(np.float64)))
  553|             )
  554|             if len(ora_rd)
  555|             else 0.0,
  556|         }
  557|         results["pipeline_corpus"] = corpus
  558|         all_ok &= all(
  559|             corpus[k] == "PASS"
  560|             for k in corpus
  561|             if isinstance(corpus[k], str) and corpus[k] in ("PASS", "FAIL")
  562|         )
  563| 
  564|     results["overall_verdict"] = "CERTIFIED" if all_ok else "REJECT"
  565|     results["all_probes_pass"] = all_ok
  566|     return results

### scripts.analysis.fm021_retest_depth_certification:synthetic_boundary_corpus  (scripts/analysis/fm021_retest_depth_certification.py:166-222)
  166| def synthetic_boundary_corpus() -> dict[str, np.ndarray]:
  167|     """Hand-crafted series exercising gate/kernel boundaries (length 40)."""
  168|     n = 40
  169|     close = np.full(n, 100.0, dtype=np.float64)
  170|     ema = np.full(n, 100.0, dtype=np.float64)
  171|     atr = np.full(n, 0.01, dtype=np.float64)  # atr*close = 1.0
  172|     sweep = np.zeros(n, dtype=np.int8)
  173| 
  174|     # t=5: sweep; near EMA → active
  175|     sweep[5] = 1
  176|     close[5] = 100.5  # |0.5| <= 1.0
  177|     # t=14: last bar where sweep@5 is still in window [5..14] (10 bars: 5..14)
  178|     close[14] = 100.5
  179|     # t=15: sweep@5 falls out of window [6..15] → inactive unless new sweep
  180|     close[15] = 100.5
  181|     # t=20: sweep + outside band
  182|     sweep[20] = 1
  183|     close[20] = 102.0  # |2| > 1.0 → inactive
  184|     # t=21: no new sweep, inside band → inactive (sweep@20 was outside so flag false;
  185|     #       but recent_sweep still true for 10 bars after 20 — near must hold)
  186|     close[21] = 100.3  # near true, recent true → ACTIVE
  187|     # t=25: kernel > 1 before clip (need flag on): force near with large atr temporarily
  188|     # Use atr=0.05 so band=5; set close=106 → |6| > 5? band=5; close=104.9 near; kernel=4.9/5=0.98
  189|     atr[25] = 0.05
  190|     sweep[25] = 1
  191|     close[25] = 104.9  # |4.9| <= 5.0 near; kernel = 4.9/(0.05*104.9) ≈ 0.934
  192|     # t=26: kernel would be >1 if ungated: close far but we need flag — expand atr for near
  193|     atr[26] = 0.1
  194|     sweep[26] = 1
  195|     close[26] = 109.0  # |9| <= 10 near; kernel = 9/(0.1*109) ≈ 0.825
  196|     # t=27: exact boundary |c-e| == atr*c  (100 vs 99, atr=0.01 → 1.0 == 1.0)
  197|     atr[27] = 0.01
  198|     sweep[27] = 1
  199|     close[27] = 100.0
  200|     ema[27] = 99.0  # near inclusive TRUE; kernel = 1.0
  201|     # t=28: immediately outside |c-e| > atr*c
  202|     close[28] = 100.0
  203|     ema[28] = 98.9  # |1.1| > 1.0
  204|     atr[28] = 0.01
  205|     sweep[28] = 1
  206|     # t=30: atr==0, flag would need sweep+near — near with atr=0: |c-e|<=0 only if equal
  207|     sweep[30] = 1
  208|     atr[30] = 0.0
  209|     close[30] = 100.0
  210|     ema[30] = 100.0  # near True (0<=0); but atr>0 gate fails → 0.0
  211|     # t=31: exact EMA touch with active gate
  212|     sweep[31] = 1
  213|     atr[31] = 0.01
  214|     close[31] = 100.0
  215|     ema[31] = 100.0  # kernel 0
  216| 
  217|     return {
  218|         "close": close,
  219|         "ema_fast": ema,
  220|         "atr": atr,
  221|         "liquidity_sweep": sweep,
  222|     }

### scripts.analysis.fm021_retest_depth_certification:oracle_retest_flag  (scripts/analysis/fm021_retest_depth_certification.py:59-70)
   59| def oracle_retest_flag(
   60|     close: np.ndarray,
   61|     ema_fast: np.ndarray,
   62|     atr: np.ndarray,
   63|     liquidity_sweep: np.ndarray,
   64| ) -> np.ndarray:
   65|     recent = oracle_recent_sweep_online(liquidity_sweep)
   66|     near = np.array(
   67|         [oracle_near_fast_ema(float(c), float(e), float(a)) for c, e, a in zip(close, ema_fast, atr)],
   68|         dtype=bool,
   69|     )
   70|     return (recent & near).astype(np.int8)

### scripts.analysis.fm021_retest_depth_certification:oracle_recent_sweep_online  (scripts/analysis/fm021_retest_depth_certification.py:48-56)
   48| def oracle_recent_sweep_online(liquidity_sweep: np.ndarray) -> np.ndarray:
   49|     """Causal trailing window: any sweep in [t-(W-1), t], W=10, min_periods=1."""
   50|     n = len(liquidity_sweep)
   51|     out = np.zeros(n, dtype=bool)
   52|     buf: deque[bool] = deque(maxlen=GATE_WINDOW)
   53|     for t in range(n):
   54|         buf.append(bool(liquidity_sweep[t] != 0))
   55|         out[t] = any(buf)
   56|     return out

### scripts.analysis.fm021_retest_depth_certification:oracle_canonical_retest_depth  (scripts/analysis/fm021_retest_depth_certification.py:73-97)
   73| def oracle_canonical_retest_depth(
   74|     close: np.ndarray,
   75|     ema_fast: np.ndarray,
   76|     atr: np.ndarray,
   77|     liquidity_sweep: np.ndarray,
   78| ) -> np.ndarray:
   79|     """
   80|     Exact production ordering (feature_pipeline.py:648-653):
   81|       1. where(flag==1 & atr>0 & close>0, abs(c-e)/(atr*c), 0.0)
   82|       2. astype(float32)
   83|       3. clip[0,1]
   84|       4. astype(float32)
   85|     Gate uses independent online reconstruction (not pipeline retest_flag column).
   86|     """
   87|     flag = oracle_retest_flag(close, ema_fast, atr, liquidity_sweep)
   88|     n = len(close)
   89|     raw = np.zeros(n, dtype=np.float64)
   90|     for t in range(n):
   91|         if flag[t] == 1 and atr[t] > 0 and close[t] > 0:
   92|             raw[t] = abs(close[t] - ema_fast[t]) / (atr[t] * close[t])
   93|         else:
   94|             raw[t] = 0.0
   95|     step1 = raw.astype(np.float32)
   96|     step2 = np.clip(step1, 0.0, 1.0).astype(np.float32)
   97|     return step2
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.fm021_retest_depth_certification:build_artifact  scripts/analysis/fm021_retest_depth_certification.py:569  `def build_artifact(checkpoint: dict, battery: dict) -> dict:`
- research.probes.scriptmod:load_py  src/research/probes/scriptmod.py:10  `def load_py(path: str | Path, name: str | None = None) -> ModuleType:`  - Load ``path`` as module ``name`` (default: stem).
- scripts.analysis.fm021_retest_depth_certification:pipeline_retest_depth_from_arrays  scripts/analysis/fm021_retest_depth_certification.py:225  `def pipeline_retest_depth_from_arrays(`  - Reproduce pipeline vectors with pandas (reference production path).
- scripts.analysis.fm021_retest_depth_certification:_pass  scripts/analysis/fm021_retest_depth_certification.py:285  `def _pass(ok: bool) -> str:`
- scripts.analysis.fm021_retest_depth_certification:oracle_kernel_independent  scripts/analysis/fm021_retest_depth_certification.py:35  `def oracle_kernel_independent(close: float, ema_fast: float, atr: float) -> float:`  - Independent FM-021 kernel (scalar arithmetic only).
- features.derived_math:retest_depth  src/features/derived_math.py:56  `def retest_depth(`  - Retest depth: clip(|close - ema_fast| / (atr * close), clip_low, clip_high), 0.0 when
- scripts.analysis.fm021_retest_depth_certification:representative_ohlcv  scripts/analysis/fm021_retest_depth_certification.py:259  `def representative_ohlcv(n: int = 600, seed: int = 11) -> pd.DataFrame:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_pipeline:FeaturePipeline.compute_price_features  src/features/feature_pipeline.py:511  `def compute_price_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_volume_features  src/features/feature_pipeline.py:536  `def compute_volume_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_indicators  src/features/feature_pipeline.py:583  `def compute_indicators(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_trend_features  src/features/feature_pipeline.py:661  `def compute_trend_features(self) -> None:`
TRIVIAL (omitted, <= 4 lines): oracle_near_fast_ema

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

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

