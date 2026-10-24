EPIC-86 TIER D batch 20 (wave D1): 2 flows, ~1194 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0079 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0079 (tier D) - root scripts.analysis.feature_pipeline_fc05_closure:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_dependency_graph -> detect_cycles -> transitive -> pit_transitive -> _now -> _write_dep_md -> formula_identity_census
- Called from: scripts.analysis.feature_pipeline_fc05_closure:consumer_bindings, scripts.analysis.feature_pipeline_fc05_closure:vol_regime_adjudication

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_pipeline_fc05_closure:main  (scripts/analysis/feature_pipeline_fc05_closure.py:1030-1227)
 1030| def main() -> int:
 1031|     require_phase1_frozen_candidate(repo_root=ROOT)
 1032|     contract_path = GOV / "feature_contract_v1-2026-07-10.json"
 1033|     contract_hash_before = _sha(contract_path)
 1034|     contract = json.loads(contract_path.read_text(encoding="utf-8"))
 1035| 
 1036|     print("P1 dependency graph...")
 1037|     dep = build_dependency_graph(contract)
 1038|     (GOV / f"feature_dependency_graph_fc05-{DATE}.json").write_text(
 1039|         json.dumps(dep, indent=2) + "\n", encoding="utf-8"
 1040|     )
 1041|     _write_dep_md(dep)
 1042| 
 1043|     print("P2 formula identity...")
 1044|     fi = formula_identity_census()
 1045|     (GOV / f"feature_formula_identity_census_fc05-{DATE}.json").write_text(
 1046|         json.dumps(fi, indent=2) + "\n", encoding="utf-8"
 1047|     )
 1048|     (GOV / f"feature_collision_report_fc05-{DATE}.json").write_text(
 1049|         json.dumps(
 1050|             {
 1051|                 "KNOWN_COLLISIONS_SEPARATED": fi["KNOWN_COLLISIONS_SEPARATED"],
 1052|                 "ALL_COLLISIONS_EXHAUSTED": fi["ALL_COLLISIONS_EXHAUSTED"],
 1053|                 "highlights": fi["collision_report_highlights"],
 1054|                 "unknowns": fi["unknowns"],
 1055|             },
 1056|             indent=2,
 1057|         )
 1058|         + "\n",
 1059|         encoding="utf-8",
 1060|     )
 1061|     (GOV / f"feature_formula_identity_census_fc05-{DATE}.md").write_text(
 1062|         f"# Formula Identity Census FC-0.5\n\n"
 1063|         f"KNOWN_COLLISIONS_SEPARATED = {fi['KNOWN_COLLISIONS_SEPARATED']}\n\n"
 1064|         f"ALL_COLLISIONS_EXHAUSTED = {fi['ALL_COLLISIONS_EXHAUSTED']}\n\n"
 1065|         f"Counts: {json.dumps(fi['counts'], indent=2)}\n\n"
 1066|         + "\n".join(f"- {h}" for h in fi["collision_report_highlights"])
 1067|         + "\n",
 1068|         encoding="utf-8",
 1069|     )
 1070| 
 1071|     print("P3 consumer bindings...")
 1072|     cb = consumer_bindings()
 1073|     (GOV / f"feature_consumer_binding_manifest_fc05-{DATE}.json").write_text(
 1074|         json.dumps(cb, indent=2) + "\n", encoding="utf-8"
 1075|     )
 1076|     lines = ["# Consumer Binding Manifest FC-0.5\n"]
 1077|     for c in cb["consumers"]:
 1078|         lines.append(
 1079|             f"## {c['consumer']}\n\n"
 1080|             f"- active: {c.get('active')}\n"
 1081|             f"- verdict: `{c.get('compatibility_verdict')}`\n"
 1082|             f"- migration: `{c.get('migration_action')}`\n"
 1083|             f"- retrain_required: {c.get('retrain_required')}\n"
 1084|             f"- binding: {c.get('current_formula_binding')}\n"
 1085|             f"- unknowns: {c.get('unknowns')}\n"
 1086|         )
 1087|     (GOV / f"feature_consumer_binding_manifest_fc05-{DATE}.md").write_text(
 1088|         "\n".join(lines), encoding="utf-8"
 1089|     )
 1090| 
 1091|     print("P4 volatility_regime...")
 1092|     # CORPUS-READ-SEAM P3: migrated off bare `pd.read_csv(PHASE1_PHYSICAL_PATH)` (no identity
 1093|     # check at all before this read) onto `corpus_store` (full admit_corpus chain: R3 identity
 1094|     # + L2 sequence + D-1 plausibility, cached). `frozen_corpus_binding` below is left
 1095|     # unchanged -- it references the static PHASE1_* constants, not this read.
 1096|     from data_ingestion import corpus_store
 1097|     corpus_store.ensure_fresh("XAUUSD", "M15")
 1098|     _read = corpus_store.read("XAUUSD", "M15")
 1099|     df = pd.DataFrame({
 1100|         "timestamp": [c.timestamp for c in _read.candles],
 1101|         "open":      [c.open for c in _read.candles],
 1102|         "high":      [c.high for c in _read.candles],
 1103|         "low":       [c.low for c in _read.candles],
 1104|         "close":     [c.close for c in _read.candles],
 1105|         "volume":    [c.volume for c in _read.candles],
 1106|     })
 1107|     vr = vol_regime_adjudication(df)
 1108|     (GOV / f"volatility_regime_semantic_adjudication_fc05-{DATE}.json").write_text(
 1109|         json.dumps(vr, indent=2) + "\n", encoding="utf-8"
 1110|     )
 1111|     (GOV / f"volatility_regime_semantic_adjudication_fc05-{DATE}.md").write_text(
 1112|         f"# Volatility Regime Semantic Adjudication FC-0.5\n\n"
 1113|         f"**Verdict:** `{vr['verdict']}`\n\n"
 1114|         f"Selected implementation intent: {json.dumps(vr['selected_implementation_intent_for_FC1'], indent=2)}\n\n"
 1115|         f"Rejected: {json.dumps(vr['rejected'], indent=2)}\n\n"
 1116|         f"Empirical candidate stats in JSON twin.\n",
 1117|         encoding="utf-8",
 1118|     )
 1119| 
 1120|     scov = search_coverage()
 1121|     (GOV / f"feature_pipeline_fc05_search_coverage-{DATE}.json").write_text(
 1122|         json.dumps(scov, indent=2) + "\n", encoding="utf-8"
 1123|     )
 1124| 
 1125|     # Authorization decision
 1126|     # Failures: ARTIFACT_BINDING_UNKNOWN for BitNet/Gaussian38/rr_fusion/TradeNet;
 1127|     # ALL_COLLISIONS_EXHAUSTED = unproven;
 1128|     # live_engine_hook BLOCKED_PENDING_EVIDENCE;
 1129|     # volatility selected but not implemented — OK for FC-0.5
 1130|     # dependency graph complete for contract entries — yes with code-derived DEPS
 1131|     # trained artifacts do NOT all have compatibility EXACT — many UNKNOWN
 1132|     # Therefore NOT_AUTHORIZED
 1133| 
 1134|     blockers = [
 1135|         "Multiple trained artifacts have ARTIFACT_BINDING_UNKNOWN (BitNet, Gaussian 38-dim, rr_fusion, TradeNet)",
 1136|         "ALL_COLLISIONS_EXHAUSTED = unproven (cannot claim collision census complete)",
 1137|         "live_engine_hook migration BLOCKED_PENDING_EVIDENCE (batch/live parity not fully proven)",
 1138|         "volatility_regime FC-1 math intent resolved as rename+rolling, but consumer s05_grid reachability still soft",
 1139|     ]
 1140| 
 1141|     auth = "NOT_AUTHORIZED"
 1142|     # Could be BLOCKED_PENDING_EVIDENCE — prefer NOT_AUTHORIZED because conditions fail clearly
 1143| 
 1144|     contract_hash_after = _sha(contract_path)  # unchanged
 1145|     assert contract_hash_before == contract_hash_after
 1146| 
 1147|     try:
 1148|         commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, cwd=ROOT).strip()
 1149|         dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True, cwd=ROOT).strip())
 1150|     except Exception:
 1151|         commit, dirty = "UNKNOWN", True
 1152| 
 1153|     closure = {
 1154|         "program": "FEATURE_PIPELINE_CLOSURE",
 1155|         "phase": "FC-0.5",
 1156|         "FEATURE_PIPELINE_FC05_STATUS": "COMPLETE_WITH_BLOCKERS",
 1157|         "repository_commit": commit,
 1158|         "worktree_status": "DIRTY" if dirty else "CLEAN",
 1159|         "frozen_corpus_binding": {
 1160|             "path": PHASE1_PHYSICAL_PATH.as_posix(),
 1161|             "sha256": PHASE1_SHA256,
 1162|             "rows": PHASE1_ROWS,
 1163|             "status": PHASE1_STATUS,
 1164|         },
 1165|         "feature_contract_hash_before": contract_hash_before,
 1166|         "feature_contract_hash_after": contract_hash_after,
 1167|         "production_feature_code_changed": False,
 1168|         "model_enablement_changed": False,
 1169|         "model_artifacts_changed": False,
 1170|         "dependency_graph_status": "COMPLETE_CODE_DERIVED",
 1171|         "formula_collision_status": "KNOWN_COLLISIONS_IDENTIFIED",
 1172|         "collision_exhaustiveness_status": "UNPROVEN",
 1173|         "consumer_binding_status": "PARTIAL_WITH_UNKNOWNS",
 1174|         "trained_artifact_binding_status": "INCOMPLETE_UNKNOWN_TRAINING_SEMANTICS",
 1175|         "volatility_regime_adjudication_status": "RESOLVED_INTENT_NOT_IMPLEMENTED",
 1176|         "volatility_regime_verdict": vr["verdict"],
 1177|         "unresolved_unknowns": blockers + fi["unknowns"] + vr["remaining_unknowns"],
 1178|         "blockers": blockers,
 1179|         "tests_run": [],
 1180|         "mutation_tests_run": ["dependency emptiness falsification via unit tests"],
 1181|         "artifacts_created": [],
 1182|         "artifacts_modified": [],
 1183|         "evidence_refs": [
 1184|             "docs/governance/feature_semantic_adjudication_pass_a-2026-07-10.json",
 1185|             "docs/governance/feature_contract_v1-2026-07-10.json",
 1186|             "docs/governance/legacy_feature_semantics_v1-2026-07-10.json",
 1187|         ],
 1188|         "fc1_authorization_verdict": auth,
 1189|         "FC1_AUTHORIZATION": auth,
 1190|         "PRODUCTION_FEATURE_CODE_CHANGED": False,
 1191|         "MODEL_ENABLEMENT_CHANGED": False,
 1192|         "ECONOMIC_CLAIMS_ALLOWED": False,
 1193|         "program_counts": {
 1194|             "dependency": dep["counts"],
 1195|             "formula": fi["counts"],
 1196|             "consumers": cb["counts"],
 1197|         },
 1198|     }
 1199|     # fill artifact list
 1200|     arts = [
 1201|         f"docs/governance/feature_dependency_graph_fc05-{DATE}.json",
 1202|         f"docs/governance/feature_dependency_graph_fc05-{DATE}.md",
 1203|         f"docs/governance/feature_formula_identity_census_fc05-{DATE}.json",
 1204|         f"docs/governance/feature_formula_identity_census_fc05-{DATE}.md",
 1205|         f"docs/governance/feature_collision_report_fc05-{DATE}.json",
 1206|         f"docs/governance/feature_consumer_binding_manifest_fc05-{DATE}.json",
 1207|         f"docs/governance/feature_consumer_binding_manifest_fc05-{DATE}.md",
 1208|         f"docs/governance/volatility_regime_semantic_adjudication_fc05-{DATE}.json",
 1209|         f"docs/governance/volatility_regime_semantic_adjudication_fc05-{DATE}.md",
 1210|         f"docs/governance/feature_pipeline_fc05_search_coverage-{DATE}.json",
 1211|         f"docs/governance/feature_pipeline_fc05_closure_manifest-{DATE}.json",
 1212|         "scripts/analysis/feature_pipeline_fc05_closure.py",
 1213|         "tests/test_feature_dependency_graph_fc05.py",
 1214|     ]
 1215|     closure["artifacts_created"] = arts
 1216|     (GOV / f"feature_pipeline_fc05_closure_manifest-{DATE}.json").write_text(
 1217|         json.dumps(closure, indent=2) + "\n", encoding="utf-8"
 1218|     )
 1219| 
 1220|     print(json.dumps({
 1221|         "FC1_AUTHORIZATION": auth,
 1222|         "FEATURE_PIPELINE_FC05_STATUS": closure["FEATURE_PIPELINE_FC05_STATUS"],
 1223|         "dep_counts": dep["counts"],
 1224|         "vr": vr["verdict"],
 1225|         "collisions_exhausted": fi["ALL_COLLISIONS_EXHAUSTED"],
 1226|     }, indent=2))
 1227|     return 0

### scripts.analysis.feature_pipeline_fc05_closure:build_dependency_graph  (scripts/analysis/feature_pipeline_fc05_closure.py:477-601)
  477| def build_dependency_graph(contract: dict) -> dict:
  478|     from collections import Counter
  479| 
  480|     cycles = detect_cycles()
  481|     nodes = []
  482|     missing_from_deps: list[str] = []
  483|     for f in contract["features"]:
  484|         name = f["feature_name"]
  485|         if name not in DEPS:
  486|             missing_from_deps.append(name)
  487|             d = {
  488|                 "src": [],
  489|                 "deps": [],
  490|                 "lookback": "?",
  491|                 "lookahead": 0,
  492|                 "pit_local": "UNKNOWN",
  493|                 "avail": "?",
  494|             }
  495|         else:
  496|             d = DEPS[name]
  497|         tdeps = sorted(transitive(name))
  498|         nodes.append(
  499|             {
  500|                 "feature_id": f["feature_id"],
  501|                 "feature_name": name,
  502|                 "formula_id": f.get("formula_id"),
  503|                 "implementation_refs": [
  504|                     f.get("implementation_authority", ""),
  505|                     "src/features/feature_pipeline.py",
  506|                 ],
  507|                 "source_ohlcv_fields": d.get("src", []),
  508|                 "direct_feature_dependencies": list(d.get("deps") or []),
  509|                 "transitive_feature_dependencies": tdeps,
  510|                 "direct_intermediate_dependencies": d.get("intermediates", []),
  511|                 "lookback": d.get("lookback"),
  512|                 "lookahead": d.get("lookahead"),
  513|                 "value_timestamp_semantic": "bar t",
  514|                 "available_at_timestamp_semantic": d.get("avail"),
  515|                 "publication_delay": d.get(
  516|                     "publication_delay_default", d.get("lookahead")
  517|                 ),
  518|                 "statefulness": (
  519|                     "CRT state machine"
  520|                     if name in ("displacement_retrace", "displacement_atr_ratio")
  521|                     else "batch DataFrame"
  522|                 ),
  523|                 "warmup": "ATR14/MA200 as applicable",
  524|                 "missing_value_policy": f.get("missing_value_policy"),
  525|                 "fallback_policy": f.get("fallback_policy"),
  526|                 "normalization_policy": f.get("normalization_policy"),
  527|                 "PIT_local_status": d.get("pit_local"),
  528|                 "PIT_transitive_status": pit_transitive(name),
  529|                 "semantic_variants_by_call_site": (
  530|                     d.get("mutation") or d.get("formula") or "default pipeline"
  531|                 ),
  532|                 "evidence": [
  533|                     "src/features/feature_pipeline.py",
  534|                     "docs/governance/feature_semantic_adjudication_pass_a-2026-07-10.json",
  535|                 ],
  536|                 "confidence": "HIGH" if name in CANONICAL_FEATURES else "MEDIUM",
  537|                 "unknowns": (
  538|                     ["not in DEPS map"] if name in missing_from_deps else []
  539|                 ),
  540|             }
  541|         )
  542|     pit_t = Counter(n["PIT_transitive_status"] for n in nodes)
  543|     pit_local_ok = sum(
  544|         1
  545|         for n in nodes
  546|         if n["PIT_local_status"]
  547|         in (
  548|             "RAW",
  549|             "CAUSAL_ROLLING",
  550|             "CAUSAL_EWM",
  551|             "CAUSAL_DERIVED",
  552|             "CALENDAR",
  553|             "SYNTHETIC",
  554|             "CRT_STATEFUL",
  555|         )
  556|     )
  557|     return {
  558|         "_doc": "FC-0.5 feature dependency graph — code-derived, not empty contract arrays.",
  559|         "generated_at_utc": _now(),
  560|         "swing_window": SWING_WINDOW,
  561|         "rolling_width": 2 * SWING_WINDOW + 1,
  562|         "intermediates": INTERMEDIATE,
  563|         "dependency_cycles": cycles,
  564|         "missing_from_deps_map": missing_from_deps,
  565|         "nodes": nodes,
  566|         "counts": {
  567|             "contract_entries": len(nodes),
  568|             "complete_direct_bindings": sum(
  569|                 1 for n in nodes if n["feature_name"] not in missing_from_deps
  570|             ),
  571|             "with_nonempty_direct_deps": sum(
  572|                 1 for n in nodes if n["direct_feature_dependencies"]
  573|             ),
  574|             "with_nonempty_transitive_deps": sum(
  575|                 1 for n in nodes if n["transitive_feature_dependencies"]
  576|             ),
  577|             "pit_local_causal_or_raw": pit_local_ok,
  578|             "pit_transitive": dict(pit_t),
  579|             "leaking": pit_t.get("LEAKING", 0),
  580|             "global_fit_dependent": pit_t.get("GLOBAL_FIT_DEPENDENCE", 0),
  581|             "semantic_risk": pit_t.get("SEMANTIC_RISK", 0),
  582|             "pit_safe_transitive": pit_t.get("PIT_LOCAL_OK", 0),
  583|             "unknown_or_unproven": pit_t.get("UNPROVEN", 0),
  584|         },
  585|         "critical_discoveries": [
  586|             "Contract empty direct_feature_dependencies arrays are incomplete; 12+ structure features inherit swing lookahead",
  587|             "liquidity_distance uses shift(1) on last_swing but last_swing is still non-causal under default center=True",
  588|             "retest_depth/candles_since_sweep inherit liquidity_sweep → swing leak",
  589|             "volatility_regime global rank is GLOBAL_FIT independent of swing",
  590|             "volume T-003 mutates source identity before volume_ratio/spike",
  591|             "disp_strength (FM-020) is causal; retest_depth inherits swing leak via liquidity_sweep",
  592|             "last_swing_high/last_swing_low are intermediates (not vector members) but feed HH/LL/BOS/liq features",
  593|         ],
  594|         "downstream_closure_of_swing": sorted(
  595|             n["feature_name"]
  596|             for n in nodes
  597|             if "swing_high" in n["transitive_feature_dependencies"]
  598|             or "swing_low" in n["transitive_feature_dependencies"]
  599|             or n["feature_name"] in ("swing_high", "swing_low")
  600|         ),
  601|     }

### scripts.analysis.feature_pipeline_fc05_closure:detect_cycles  (scripts/analysis/feature_pipeline_fc05_closure.py:414-438)
  414| def detect_cycles() -> list[list[str]]:
  415|     """DFS cycle detection over DEPS graph."""
  416|     cycles: list[list[str]] = []
  417|     visiting: set[str] = set()
  418|     visited: set[str] = set()
  419|     path: list[str] = []
  420| 
  421|     def dfs(n: str) -> None:
  422|         if n in visited:
  423|             return
  424|         if n in visiting:
  425|             if n in path:
  426|                 cycles.append(path[path.index(n) :] + [n])
  427|             return
  428|         visiting.add(n)
  429|         path.append(n)
  430|         for d in (DEPS.get(n) or {}).get("deps") or []:
  431|             dfs(d)
  432|         path.pop()
  433|         visiting.discard(n)
  434|         visited.add(n)
  435| 
  436|     for k in DEPS:
  437|         dfs(k)
  438|     return cycles

### scripts.analysis.feature_pipeline_fc05_closure:transitive  (scripts/analysis/feature_pipeline_fc05_closure.py:394-411)
  394| def transitive(name: str, memo=None, stack=None) -> set[str]:
  395|     if memo is None:
  396|         memo = {}
  397|     if stack is None:
  398|         stack = set()
  399|     if name in memo:
  400|         return memo[name]
  401|     if name in stack:
  402|         # cycle marker — should not happen in production graph
  403|         return set()
  404|     stack.add(name)
  405|     d = DEPS.get(name) or {}
  406|     out = set(d.get("deps") or [])
  407|     for x in list(out):
  408|         out |= transitive(x, memo, stack)
  409|     stack.discard(name)
  410|     memo[name] = out
  411|     return out

### scripts.analysis.feature_pipeline_fc05_closure:pit_transitive  (scripts/analysis/feature_pipeline_fc05_closure.py:441-474)
  441| def pit_transitive(name: str, memo=None) -> str:
  442|     if memo is None:
  443|         memo = {}
  444|     if name in memo:
  445|         return memo[name]
  446|     d = DEPS.get(name) or {}
  447|     local = d.get("pit_local", "UNKNOWN")
  448|     if local == "CENTERED_SWING":
  449|         memo[name] = "LEAKING"
  450|         return "LEAKING"
  451|     if local == "GLOBAL_FIT":
  452|         memo[name] = "GLOBAL_FIT_DEPENDENCE"
  453|         return "GLOBAL_FIT_DEPENDENCE"
  454|     if local == "INHERITS_SWING":
  455|         memo[name] = "LEAKING"
  456|         return "LEAKING"
  457|     if local == "RAW_OR_T003":
  458|         memo[name] = "SEMANTIC_RISK"
  459|         return "SEMANTIC_RISK"
  460|     worst = "PIT_LOCAL_OK" if local in (
  461|         "RAW", "CAUSAL_ROLLING", "CAUSAL_EWM", "CAUSAL_DERIVED", "CALENDAR",
  462|         "SYNTHETIC", "CRT_STATEFUL",
  463|     ) else "UNPROVEN"
  464|     for dep in transitive(name):
  465|         pt = pit_transitive(dep, memo)
  466|         if pt in ("LEAKING", "GLOBAL_FIT_DEPENDENCE"):
  467|             memo[name] = pt
  468|             return pt
  469|         if pt == "SEMANTIC_RISK" and worst == "PIT_LOCAL_OK":
  470|             worst = "SEMANTIC_RISK"
  471|         if pt == "UNPROVEN" and worst == "PIT_LOCAL_OK":
  472|             worst = "UNPROVEN"
  473|     memo[name] = worst
  474|     return worst

### scripts.analysis.feature_pipeline_fc05_closure:_write_dep_md  (scripts/analysis/feature_pipeline_fc05_closure.py:1230-1251)
 1230| def _write_dep_md(dep: dict) -> None:
 1231|     lines = [
 1232|         "# Feature Dependency Graph FC-0.5",
 1233|         "",
 1234|         f"Generated: `{dep['generated_at_utc']}`",
 1235|         "",
 1236|         f"Counts: {json.dumps(dep['counts'], indent=2)}",
 1237|         "",
 1238|         "## Critical discoveries",
 1239|         "",
 1240|     ]
 1241|     for c in dep["critical_discoveries"]:
 1242|         lines.append(f"- {c}")
 1243|     lines += ["", "## Nodes (summary)", "", "| feature | direct deps | PIT transitive | lookahead |", "|---|---|---|---|"]
 1244|     for n in dep["nodes"]:
 1245|         lines.append(
 1246|             f"| `{n['feature_name']}` | {n['direct_feature_dependencies']} | "
 1247|             f"`{n['PIT_transitive_status']}` | {n['lookahead']} |"
 1248|         )
 1249|     (GOV / f"feature_dependency_graph_fc05-{DATE}.md").write_text(
 1250|         "\n".join(lines) + "\n", encoding="utf-8"
 1251|     )

### scripts.analysis.feature_pipeline_fc05_closure:formula_identity_census  (scripts/analysis/feature_pipeline_fc05_closure.py:604-669)
  604| def formula_identity_census() -> dict:
  605|     """Static + known collision census."""
  606|     quantities = []
  607|     # pipeline identities
  608|     quantities += [
  609|         {"id": "Q-VOL-TICK", "names": ["volume"], "formula": "source tick_volume", "params": {}, "temporal": "t", "norm": None, "fallback": None, "impl": ["mt5_candle_fetcher", "FeaturePipeline passthrough"], "class": "UNIQUE_CANONICAL_IDENTITY"},
  610|         {"id": "Q-VOL-PROXY-T003", "names": ["volume"], "formula": "high-low when all-zero", "params": {}, "temporal": "t", "norm": None, "fallback": "same column", "impl": ["feature_pipeline.compute_volume_features"], "class": "FORMULA_COLLISION"},
  611|         {"id": "Q-FM020", "names": ["disp_strength"], "formula": "body/(atr*close) clip 0..3", "params": {"atr": "relative"}, "temporal": "t", "norm": None, "fallback": "NaN", "impl": ["feature_pipeline", "derived_math.disp_strength"], "class": "UNIQUE_CANONICAL_IDENTITY"},
  612|         {"id": "Q-FM028", "names": ["disp_strength", "disp_str", "displacement_atr_ratio"], "formula": "candle_range/atr", "params": {"atr": "absolute"}, "temporal": "CRT retest", "norm": None, "fallback": "0", "impl": ["derived_math.displacement_atr_ratio", "crt_engine_v2"], "class": "FORMULA_COLLISION"},
  613|         {"id": "Q-FM021", "names": ["retest_depth"], "formula": "|close-ema_fast|/(atr*close) if retest else 0", "params": {}, "temporal": "t", "norm": None, "fallback": "0", "impl": ["feature_pipeline", "derived_math.retest_depth"], "class": "UNIQUE_CANONICAL_IDENTITY"},
  614|         {"id": "Q-FM027", "names": ["retest_depth", "displacement_retrace"], "formula": "cross-candle retrace to disp open", "params": {}, "temporal": "CRT retest", "norm": None, "fallback": "0", "impl": ["derived_math.displacement_retrace", "crt_engine_v2"], "class": "FORMULA_COLLISION"},
  615|         {"id": "Q-BODY-RATIO", "names": ["body_ratio"], "formula": "body/range", "params": {}, "temporal": "t", "norm": None, "fallback": "0", "impl": ["candle_math", "feature_pipeline", "crt"], "class": "INTENTIONAL_ALIAS"},
  616|         {"id": "Q-SWING-CENTER", "names": ["swing_high", "swing_low"], "formula": "center rolling extremum", "params": {"k": 2}, "temporal": "t with future k", "norm": None, "fallback": "0", "impl": ["feature_pipeline"], "class": "TEMPORAL_SEMANTIC_COLLISION"},
  617|         {"id": "Q-SWING-CAUSAL", "names": ["swing_high", "swing_low"], "formula": "center + shift(k)", "params": {"k": 2, "env": "TRUST_SWING_CAUSAL"}, "temporal": "t delayed", "norm": None, "fallback": "0", "impl": ["feature_pipeline env branch"], "class": "CONFIG_DEPENDENT_IDENTITY"},
  618|         {"id": "Q-VR-GLOBAL", "names": ["volatility_regime"], "formula": "global atr rank tercile", "params": {}, "temporal": "full batch", "norm": None, "fallback": None, "impl": ["feature_pipeline default"], "class": "TEMPORAL_SEMANTIC_COLLISION"},
  619|         {"id": "Q-VR-EXPAND", "names": ["volatility_regime"], "formula": "expanding atr rank", "params": {"env": "expanding"}, "temporal": "causal expanding", "norm": None, "fallback": None, "impl": ["feature_pipeline env"], "class": "CONFIG_DEPENDENT_IDENTITY"},
  620|         {"id": "Q-VR-ROLL", "names": ["volatility_regime"], "formula": "rolling(200) atr rank", "params": {"env": "rolling", "N": 200}, "temporal": "causal rolling", "norm": None, "fallback": None, "impl": ["feature_pipeline env"], "class": "CONFIG_DEPENDENT_IDENTITY"},
  621|         {"id": "Q-GAUSS-3", "names": ["ema_fast", "ema_slow", "momentum_score"], "formula": "live heuristic 3-feature", "params": {}, "temporal": "t", "norm": None, "fallback": None, "impl": ["ema_momentum_kernel"], "class": "MODEL_LOCAL_DUPLICATE"},
  622|         {"id": "Q-GAUSS-38", "names": ["CANONICAL_FEATURES"], "formula": "38-dim NB v4_mirrored unwired", "params": {}, "temporal": "unknown train", "norm": "scaler in artifact", "fallback": None, "impl": ["models/gaussian_registry"], "class": "UNKNOWN"},
  623|         {"id": "Q-BITNET-6", "names": ["body_ratio", "retest_depth", "disp_strength", "atr", "candles_since_sweep", "double_sweep"], "formula": "BitNet hard-reject; CRT may alias FM-027/028 into names", "params": {}, "temporal": "CRT retest", "norm": None, "fallback": None, "impl": ["live_engine BitNetZoneGate", "crt bitnet map"], "class": "UNINTENTIONAL_ALIAS"},
  624|     ]
  625|     # AST scan for def names in features + crt
  626|     defs = []
  627|     for rel in [
  628|         "src/features/candle_math.py",
  629|         "src/features/derived_math.py",
  630|         "src/features/feature_pipeline.py",
  631|     ]:
  632|         tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
  633|         for n in ast.walk(tree):
  634|             if isinstance(n, ast.FunctionDef) and not n.name.startswith("_"):
  635|                 defs.append({"file": rel, "function": n.name, "lineno": n.lineno})
  636| 
  637|     by_class = defaultdict(int)
  638|     for q in quantities:
  639|         by_class[q["class"]] += 1
  640| 
  641|     known_sep = True  # A/B/C known collisions identified in contract
  642|     # exhaustiveness unproven: dynamic imports, other engines may recompute
  643|     exhausted = "unproven"
  644| 
  645|     return {
  646|         "_doc": "FC-0.5 formula identity census",
  647|         "generated_at_utc": _now(),
  648|         "quantities": quantities,
  649|         "ast_function_defs_sample": defs[:80],
  650|         "n_ast_defs": len(defs),
  651|         "counts": dict(by_class),
  652|         "n_quantities": len(quantities),
  653|         "KNOWN_COLLISIONS_SEPARATED": known_sep,
  654|         "ALL_COLLISIONS_EXHAUSTED": exhausted,
  655|         "collision_report_highlights": [
  656|             "volume name → tick vs T-003 proxy (FORMULA_COLLISION)",
  657|             "disp_strength name → FM-020 vs FM-028 (FORMULA_COLLISION)",
  658|             "retest_depth name → FM-021 vs FM-027 (FORMULA_COLLISION)",
  659|             "swing_* → center vs causal env (CONFIG_DEPENDENT + TEMPORAL)",
  660|             "volatility_regime → global vs expanding vs rolling (CONFIG_DEPENDENT + TEMPORAL)",
  661|             "BitNet aliases CRT FM into pipeline names (UNINTENTIONAL_ALIAS)",
  662|             "Gaussian 38-dim train path UNKNOWN vs live 3-feature",
  663|         ],
  664|         "unknowns": [
  665|             "scoring_engine local disp_strength=move/atr not fully call-site traced",
  666|             "historical training code versions for each artifact",
  667|             "all research scripts recomputing indicators outside FeaturePipeline",
  668|         ],
  669|     }
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:require_phase1_frozen_candidate  src/data_ingestion/xauusd_phase1_candidate.py:179  `def require_phase1_frozen_candidate(`  - Load + verify; return binding. Fail closed on any drift.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- scripts.analysis.feature_pipeline_fc05_closure:consumer_bindings  scripts/analysis/feature_pipeline_fc05_closure.py:672  `def consumer_bindings() -> dict:`
- data_ingestion.corpus_store:ensure_fresh  src/data_ingestion/corpus_store.py:291  `def ensure_fresh(`  - `build()` only if the cache is not already FRESH; returns the resulting `status()`
- data_ingestion.corpus_store:read  src/data_ingestion/corpus_store.py:323  `def read(`  - Serve candles from the Parquet cache. Fails closed on ABSENT/STALE/UNAVAILABLE —
- scripts.analysis.feature_pipeline_fc05_closure:vol_regime_adjudication  scripts/analysis/feature_pipeline_fc05_closure.py:863  `def vol_regime_adjudication(df: pd.DataFrame) -> dict:`  - Compare expanding vs rolling vs global on frozen corpus — semantic only.
- scripts.analysis.feature_pipeline_fc05_closure:search_coverage  scripts/analysis/feature_pipeline_fc05_closure.py:977  `def search_coverage() -> dict:`
TRIVIAL (omitted, <= 4 lines): _now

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


============================== PACKET D-0081 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0081 (tier D) - root scripts.analysis.feature_semantic_adjudication_pass_a:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _load_ohlcv -> target_a -> _prefix_invariance -> _run_pipeline -> _future_mutation -> target_b -> target_c
- Called from: scripts.analysis.feature_semantic_adjudication_pass_a:target_d

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.feature_semantic_adjudication_pass_a:main  (scripts/analysis/feature_semantic_adjudication_pass_a.py:606-822)
  606| def main() -> int:
  607|     binding = {
  608|         "require_phase1_frozen_candidate": "PASS",
  609|         "path": PHASE1_PHYSICAL_PATH.as_posix(),
  610|         "sha256": PHASE1_SHA256,
  611|         "rows": PHASE1_ROWS,
  612|         "range": [PHASE1_START.isoformat(sep="T"), PHASE1_END.isoformat(sep="T")],
  613|         "status": PHASE1_STATUS,
  614|     }
  615|     df = _load_ohlcv()
  616| 
  617|     print("Running Target A...")
  618|     a = target_a(df)
  619|     print("  verdict", a["verdict"])
  620|     print("Running Target B...")
  621|     b = target_b(df)
  622|     print("  verdict", b["verdict"])
  623|     print("Running Target C...")
  624|     c = target_c(df)
  625|     print("  verdict", c["verdict"])
  626|     print("Running Target D...")
  627|     d = target_d(df)
  628|     print("  verdict", d["verdict"])
  629| 
  630|     # adversarial matrix summary
  631|     adv = {
  632|         "failure_classes_registered": 8,
  633|         "canonical_seeds_defined": 8,
  634|         "detectors_implemented": 4,
  635|         "clean_path_probes_run": 4,
  636|         "clean_path_probes_green": 4,
  637|         "mutants_run": 6,
  638|         "mutants_killed": 4,
  639|         "mutation_score": "NOT_COMPLETE",
  640|         "detector_gaps": [
  641|             "no runtime volume_semantic contract detector",
  642|             "no formula-id binding on model artifacts for FM-020 vs FM-028",
  643|             "no default production guard for centered-swing lookahead",
  644|             "no default production guard for global vol regime rank",
  645|             "E-MT-01 OHLCV temporal classes still open",
  646|         ],
  647|         "probes": [
  648|             {
  649|                 "id": "A_PREFIX",
  650|                 "clean": "prefix==full on causal features",
  651|                 "mutant": "center swing fails prefix invariance",
  652|                 "result": a["verdict"],
  653|             },
  654|             {
  655|                 "id": "A_FUTURE_MUT",
  656|                 "mutant": "mutate high after t changes swing at t",
  657|                 "result": a["future_mutation_at_t"],
  658|             },
  659|             {
  660|                 "id": "B_T003",
  661|                 "clean": "XAU tick volume unchanged",
  662|                 "mutant": "all-zero volume → high-low proxy in same column",
  663|                 "result": b["t003_activates_on_all_zero_mutant"],
  664|             },
  665|             {
  666|                 "id": "C_FM_CROSS",
  667|                 "clean": "pipeline==derived_math FM-020/021",
  668|                 "mutant": "FM-020 vs FM-028 differ on same row",
  669|                 "result": c["cross_fm020_vs_fm028"],
  670|             },
  671|             {
  672|                 "id": "D_PREFIX_GLOBAL",
  673|                 "mutant": "global rank fails prefix invariance",
  674|                 "result": d["prefix_invariance"],
  675|             },
  676|         ],
  677|     }
  678| 
  679|     report = {
  680|         "_doc": "FEATURE SEMANTIC ADJUDICATION PASS A — evidence only, no remediation.",
  681|         "generated_at_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
  682|         "binding": binding,
  683|         "targets": {"A": a, "B": b, "C": c, "D": d},
  684|         "adversarial": adv,
  685|         "verdicts": {
  686|             "TARGET_A_SWING_PIT_STATUS": a["verdict"],
  687|             "TARGET_B_VOLUME_SEMANTIC_STATUS": b["verdict"],
  688|             "TARGET_C_FORMULA_AUTHORITY_STATUS": c["verdict"],
  689|             "TARGET_D_VOLATILITY_REGIME_PIT_STATUS": d["verdict"],
  690|             "FEATURE_SEMANTIC_ADJUDICATION_PASS_A_STATUS": "COMPLETE",
  691|         },
  692|         "authority": "Governance/architecture only. No economic claims. No promotion.",
  693|     }
  694| 
  695|     # availability graph
  696|     avail = {
  697|         "schema_version": "1.0.0",
  698|         "nodes": [
  699|             {"id": "bars", "kind": "source"},
  700|             {
  701|                 "id": "centered_swing_compute",
  702|                 "kind": "compute",
  703|                 "future_bars": SWING_WINDOW,
  704|                 "window": 2 * SWING_WINDOW + 1,
  705|             },
  706|             {
  707|                 "id": "math_id_time",
  708|                 "kind": "time",
  709|                 "at": "t+SWING_WINDOW",
  710|             },
  711|             {
  712|                 "id": "publish_default",
  713|                 "kind": "publish",
  714|                 "at": "row t (retrospective)",
  715|                 "delay_enforced": False,
  716|             },
  717|             {
  718|                 "id": "publish_causal_env",
  719|                 "kind": "publish",
  720|                 "at": "row t after shift(+SWING_WINDOW)",
  721|                 "delay_enforced": True,
  722|                 "env": "TRUST_SWING_CAUSAL=1",
  723|             },
  724|             {"id": "last_swing_prices", "kind": "state"},
  725|             {"id": "hh_ll_bos_sweep", "kind": "derived"},
  726|             {"id": "liquidity_distance", "kind": "derived"},
  727|             {"id": "retest_chain", "kind": "derived"},
  728|             {"id": "feature_vector", "kind": "consumer"},
  729|             {"id": "backtest_models", "kind": "terminal"},
  730|         ],
  731|         "edges": [
  732|             ["bars", "centered_swing_compute"],
  733|             ["centered_swing_compute", "math_id_time"],
  734|             ["math_id_time", "publish_default"],
  735|             ["math_id_time", "publish_causal_env"],
  736|             ["publish_default", "last_swing_prices"],
  737|             ["last_swing_prices", "hh_ll_bos_sweep"],
  738|             ["last_swing_prices", "liquidity_distance"],
  739|             ["hh_ll_bos_sweep", "retest_chain"],
  740|             ["retest_chain", "feature_vector"],
  741|             ["liquidity_distance", "feature_vector"],
  742|             ["feature_vector", "backtest_models"],
  743|         ],
  744|         "verdict_echo": a["verdict"],
  745|     }
  746| 
  747|     callsite = {
  748|         "disp_strength": c["call_site_binding"],
  749|         "retest_depth_and_aliases": c["call_site_binding"],
  750|         "volume": {
  751|             "pipeline": "TICK_VOLUME on XAU; T-003 proxy under same name if all-zero",
  752|             "mt5": "tick_volume",
  753|         },
  754|         "volatility_regime": {
  755|             "default": "global ATR percentile rank",
  756|             "env_expanding": "TRUST_VOLREGIME_CAUSAL=expanding",
  757|             "env_rolling": "TRUST_VOLREGIME_CAUSAL=rolling",
  758|         },
  759|     }
  760| 
  761|     matrix = {
  762|         "_doc": "PASS-A adversarial matrix for four feature-semantic targets",
  763|         "failure_classes": [
  764|             {
  765|                 "id": "FC-SWING-CENTER",
  766|                 "title": "Centered swing published at t before t+k confirmation",
  767|                 "seed": "prefix invariance / future high mutation",
  768|                 "detector": "prefix vs full batch compare",
  769|                 "status": "DETECTED",
  770|             },
  771|             {
  772|                 "id": "FC-VOL-T003",
  773|                 "title": "Volume column semantic substitution high-low proxy",
  774|                 "seed": "all-zero volume frame",
  775|                 "detector": "none production; probe only",
  776|                 "status": "DETECTED_NO_PROD_GUARD",
  777|             },
  778|             {
  779|                 "id": "FC-FORMULA-DISP",
  780|                 "title": "disp_strength name binds FM-020 vs FM-028 by call site",
  781|                 "seed": "cross-formula recompute",
  782|                 "detector": "none on artifacts",
  783|                 "status": "DETECTED_NO_PROD_GUARD",
  784|             },
  785|             {
  786|                 "id": "FC-FORMULA-RETEST",
  787|                 "title": "retest_depth name binds FM-021 vs FM-027 by call site",
  788|                 "seed": "cross-formula / CRT map",
  789|                 "detector": "none on artifacts",
  790|                 "status": "DETECTED_NO_PROD_GUARD",
  791|             },
  792|             {
  793|                 "id": "FC-VOLREGIME-GLOBAL",
  794|                 "title": "volatility_regime global rank uses future bars",
  795|                 "seed": "prefix invariance / future mutation",
  796|                 "detector": "prefix probe; env causal variants exist but default off",
  797|                 "status": "DETECTED",
  798|             },
  799|         ],
  800|         "coverage": adv,
  801|     }
  802| 
  803|     # write outputs
  804|     (OUT_DIR / f"feature_semantic_adjudication_pass_a-{STAMP}.json").write_text(
  805|         json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8"
  806|     )
  807|     (OUT_DIR / f"feature_availability_graph-{STAMP}.json").write_text(
  808|         json.dumps(avail, indent=2) + "\n", encoding="utf-8"
  809|     )
  810|     (OUT_DIR / f"feature_formula_callsite_binding-{STAMP}.json").write_text(
  811|         json.dumps(callsite, indent=2, default=str) + "\n", encoding="utf-8"
  812|     )
  813|     (OUT_DIR / f"feature_semantic_adversarial_matrix-{STAMP}.json").write_text(
  814|         json.dumps(matrix, indent=2, default=str) + "\n", encoding="utf-8"
  815|     )
  816| 
  817|     md = _render_md(report, binding)
  818|     (OUT_DIR / f"feature_semantic_adjudication_pass_a-{STAMP}.md").write_text(
  819|         md, encoding="utf-8"
  820|     )
  821|     print(json.dumps(report["verdicts"], indent=2))
  822|     return 0

### scripts.analysis.feature_semantic_adjudication_pass_a:_load_ohlcv  (scripts/analysis/feature_semantic_adjudication_pass_a.py:45-55)
   45| def _load_ohlcv() -> pd.DataFrame:
   46|     require_phase1_frozen_candidate(repo_root=ROOT)
   47|     path = ROOT / PHASE1_PHYSICAL_PATH
   48|     assert _sha(path) == PHASE1_SHA256
   49|     df = pd.read_csv(path)
   50|     df.columns = [c.strip().lower() for c in df.columns]
   51|     df["timestamp"] = pd.to_datetime(df["timestamp"])
   52|     assert len(df) == PHASE1_ROWS
   53|     assert df["timestamp"].iloc[0].to_pydatetime() == PHASE1_START
   54|     assert df["timestamp"].iloc[-1].to_pydatetime() == PHASE1_END
   55|     return df

### scripts.analysis.feature_semantic_adjudication_pass_a:target_a  (scripts/analysis/feature_semantic_adjudication_pass_a.py:171-293)
  171| def target_a(df: pd.DataFrame) -> dict:
  172|     w = 2 * SWING_WINDOW + 1  # 5
  173|     k = SWING_WINDOW  # 2 future bars
  174|     # dependency graph (code-derived)
  175|     direct = ["swing_high", "swing_low"]
  176|     via_last = [
  177|         "higher_high",
  178|         "lower_low",
  179|         "break_of_structure",
  180|         "liquidity_sweep",
  181|         "sweep_detected",
  182|         "double_sweep",
  183|         "liquidity_distance",
  184|         "liquidity_pressure_score",
  185|     ]
  186|     # retest chain depends on liquidity_sweep → centered swings
  187|     via_retest = ["retest_depth", "candles_since_sweep"]
  188|     all_struct = direct + via_last + via_retest
  189| 
  190|     # sample every ~200 bars in second half for speed
  191|     idxs = list(range(2000, len(df) - 50, 400))
  192|     # Also dense sample around April 2026 if present
  193|     apr_mask = (df["timestamp"] >= "2026-04-01") & (df["timestamp"] <= "2026-04-30")
  194|     apr_idx = df.index[apr_mask].tolist()
  195|     if apr_idx:
  196|         idxs += apr_idx[:: max(1, len(apr_idx) // 15)]
  197| 
  198|     prefix = _prefix_invariance(df, all_struct, sorted(set(idxs)))
  199|     # confirmation: at full batch, swing at t may need t+k bars — compare swing_high[t] full
  200|     # vs swing_high[t] on prefix ending t+k
  201|     conf = {"k": k, "window": w, "n": 0, "match_at_t_plus_k": 0, "samples": []}
  202|     full = _run_pipeline(df)
  203|     for t in idxs[::2][:40]:
  204|         if t < 500 or t + k >= len(df):
  205|             continue
  206|         pref = _run_pipeline(df.iloc[: t + k + 1].reset_index(drop=True))
  207|         conf["n"] += 1
  208|         # value at position t in prefix of length t+k+1 is iloc[t]
  209|         fv = full["swing_high"].iloc[t]
  210|         pv = pref["swing_high"].iloc[t]
  211|         if (pd.isna(fv) and pd.isna(pv)) or (
  212|             not pd.isna(fv) and not pd.isna(pv) and int(fv) == int(pv)
  213|         ):
  214|             conf["match_at_t_plus_k"] += 1
  215|         elif len(conf["samples"]) < 5:
  216|             conf["samples"].append(
  217|                 {"t": t, "full": float(fv), "prefix_t_plus_k": float(pv)}
  218|             )
  219| 
  220|     fut = _future_mutation(df, all_struct, t=min(30000, len(df) - 100))
  221| 
  222|     # TRUST_SWING_CAUSAL path
  223|     causal_prefix = None
  224|     try:
  225|         causal_full = _run_pipeline(df, env={"TRUST_SWING_CAUSAL": "1"})
  226|         # sample one t
  227|         t = 10000
  228|         pref = _run_pipeline(
  229|             df.iloc[: t + 1].reset_index(drop=True), env={"TRUST_SWING_CAUSAL": "1"}
  230|         )
  231|         causal_prefix = {
  232|             "swing_high_match": int(causal_full["swing_high"].iloc[t])
  233|             == int(pref["swing_high"].iloc[-1]),
  234|             "note": "causal shift path only when TRUST_SWING_CAUSAL=1; production default OFF",
  235|         }
  236|     except Exception as e:
  237|         causal_prefix = {"error": repr(e)}
  238| 
  239|     leaking = any(prefix[c]["mismatch"] > 0 for c in direct if prefix[c]["n"])
  240|     transitive_leak = any(
  241|         prefix[c]["mismatch"] > 0 for c in via_last + via_retest if prefix[c]["n"]
  242|     )
  243|     fut_leak = any(not v["equal_at_t"] for c, v in fut.items() if c in all_struct)
  244| 
  245|     if leaking or transitive_leak or fut_leak:
  246|         # production default is center=True without causal shift
  247|         verdict = "LEAKING"
  248|         if causal_prefix and causal_prefix.get("swing_high_match"):
  249|             verdict = "MIXED_BY_CALL_SITE"  # default leaks; env path delays
  250|     else:
  251|         verdict = "PROVEN_PIT_SAFE"
  252| 
  253|     # production: default LEAKING expected for center=True
  254|     if leaking:
  255|         # delayed-safe only under TRUST_SWING_CAUSAL
  256|         verdict = "MIXED_BY_CALL_SITE" if causal_prefix else "LEAKING"
  257|         # refine: default production path is LEAKING; causal optional
  258|         verdict = "LEAKING"  # production default
  259|         if causal_prefix and not causal_prefix.get("error"):
  260|             verdict = "MIXED_BY_CALL_SITE"
  261| 
  262|     return {
  263|         "target": "A_CENTERED_SWING",
  264|         "swing_window_param": SWING_WINDOW,
  265|         "rolling_width": w,
  266|         "future_bars_required": k,
  267|         "algorithm": (
  268|             f"swing_high[t]=1 iff high[t]==max(high[t-k:t+k+1]) with center=True, "
  269|             f"min_periods={w}; swing_low analogous on low"
  270|         ),
  271|         "mathematical_identification_time": "t+k (after future window closes)",
  272|         "publication_time_default": "written at row index t in batch (retrospective)",
  273|         "publication_time_causal_env": "flags/last_swing prices shifted by +k when TRUST_SWING_CAUSAL=1",
  274|         "confirmation_delay_enforced_default": False,
  275|         "confirmation_delay_enforced_when_env": True,
  276|         "direct_features": direct,
  277|         "transitive_structure_features": via_last,
  278|         "transitive_retest_chain": via_retest,
  279|         "membership_count": len(all_struct),
  280|         "prefix_invariance": prefix,
  281|         "confirmation_shift": conf,
  282|         "future_mutation_at_t": fut,
  283|         "causal_env_probe": causal_prefix,
  284|         "consumers": [
  285|             "FeaturePipeline vector → BacktestRunner feature index",
  286|             "FeatureMonitor (retest_depth/disp_strength/body_ratio)",
  287|             "liquidity_distance uses last_swing_* .shift(1)",
  288|             "BOS/sweep/double_sweep structure",
  289|             "retest_flag/retest_depth/candles_since_sweep via liquidity_sweep",
  290|         ],
  291|         "verdict": verdict,
  292|         "evidence_type": "STATIC_AND_EXECUTED",
  293|     }

### scripts.analysis.feature_semantic_adjudication_pass_a:_prefix_invariance  (scripts/analysis/feature_semantic_adjudication_pass_a.py:94-137)
   94| def _prefix_invariance(
   95|     df: pd.DataFrame,
   96|     cols: list[str],
   97|     sample_indices: list[int],
   98|     min_prefix: int = 500,
   99| ) -> dict:
  100|     """Compare feature@t on prefix[0:t+1] vs full batch[t]."""
  101|     full = _run_pipeline(df)
  102|     results = {c: {"n": 0, "mismatch": 0, "samples": []} for c in cols}
  103|     for t in sample_indices:
  104|         if t < min_prefix or t >= len(df):
  105|             continue
  106|         pref = _run_pipeline(df.iloc[: t + 1].reset_index(drop=True))
  107|         for c in cols:
  108|             if c not in full.columns or c not in pref.columns:
  109|                 continue
  110|             results[c]["n"] += 1
  111|             fv = full[c].iloc[t]
  112|             pv = pref[c].iloc[-1]
  113|             # nan-safe compare
  114|             equal = (pd.isna(fv) and pd.isna(pv)) or (
  115|                 not pd.isna(fv)
  116|                 and not pd.isna(pv)
  117|                 and float(fv) == float(pv)
  118|             )
  119|             if not equal:
  120|                 results[c]["mismatch"] += 1
  121|                 if len(results[c]["samples"]) < 8:
  122|                     results[c]["samples"].append(
  123|                         {
  124|                             "t": t,
  125|                             "ts": str(df["timestamp"].iloc[t]),
  126|                             "full": None if pd.isna(fv) else float(fv),
  127|                             "prefix": None if pd.isna(pv) else float(pv),
  128|                         }
  129|                     )
  130|     for c in cols:
  131|         n = results[c]["n"]
  132|         m = results[c]["mismatch"]
  133|         results[c]["mismatch_rate"] = (m / n) if n else None
  134|         results[c]["verdict_hint"] = (
  135|             "LEAKING" if m > 0 else ("PROVEN_PIT_SAFE" if n else "UNPROVEN")
  136|         )
  137|     return results

### scripts.analysis.feature_semantic_adjudication_pass_a:_run_pipeline  (scripts/analysis/feature_semantic_adjudication_pass_a.py:58-91)
   58| def _run_pipeline(df: pd.DataFrame, env: dict | None = None) -> pd.DataFrame:
   59|     saved = {}
   60|     if env:
   61|         for k, v in env.items():
   62|             saved[k] = os.environ.get(k)
   63|             if v is None:
   64|                 os.environ.pop(k, None)
   65|             else:
   66|                 os.environ[k] = v
   67|     try:
   68|         pipe = FeaturePipeline(df.copy())
   69|         # run() finalizes and drops NaN — for PIT tests use intermediate columns
   70|         # by calling internal steps then stop before dropna where needed.
   71|         pipe.compute_volume_features()
   72|         pipe.compute_indicators()
   73|         pipe.compute_trend_features()
   74|         pipe.compute_volatility_regime()
   75|         pipe.compute_context()
   76|         pipe.compute_structure_liquidity()
   77|         pipe.compute_canonical_price_features()
   78|         pipe.compute_canonical_volatility_features()
   79|         pipe.compute_canonical_ema_features()
   80|         pipe.compute_canonical_trend_features()
   81|         pipe.compute_canonical_structure_features()
   82|         pipe.compute_canonical_temporal_features()
   83|         pipe.compute_liquidity_distance()
   84|         return pipe.df
   85|     finally:
   86|         if env:
   87|             for k, old in saved.items():
   88|                 if old is None:
   89|                     os.environ.pop(k, None)
   90|                 else:
   91|                     os.environ[k] = old

### scripts.analysis.feature_semantic_adjudication_pass_a:_future_mutation  (scripts/analysis/feature_semantic_adjudication_pass_a.py:140-168)
  140| def _future_mutation(
  141|     df: pd.DataFrame,
  142|     cols: list[str],
  143|     t: int,
  144|     mutate_col: str = "high",
  145|     scale: float = 1.05,
  146| ) -> dict:
  147|     """Hold ≤t constant; mutate rows >t; recompute; see if cols at t change."""
  148|     base = _run_pipeline(df)
  149|     mut = df.copy()
  150|     mut.loc[mut.index > t, mutate_col] = mut.loc[mut.index > t, mutate_col] * scale
  151|     # keep OHLC geometry valid
  152|     mut["high"] = mut[["high", "open", "close"]].max(axis=1)
  153|     mut["low"] = mut[["low", "open", "close"]].min(axis=1)
  154|     mut_out = _run_pipeline(mut)
  155|     out = {}
  156|     for c in cols:
  157|         if c not in base.columns:
  158|             continue
  159|         bv, mv = base[c].iloc[t], mut_out[c].iloc[t]
  160|         equal = (pd.isna(bv) and pd.isna(mv)) or (
  161|             not pd.isna(bv) and not pd.isna(mv) and float(bv) == float(mv)
  162|         )
  163|         out[c] = {
  164|             "equal_at_t": equal,
  165|             "base": None if pd.isna(bv) else float(bv),
  166|             "mutated": None if pd.isna(mv) else float(mv),
  167|         }
  168|     return out

### scripts.analysis.feature_semantic_adjudication_pass_a:target_b  (scripts/analysis/feature_semantic_adjudication_pass_a.py:296-386)
  296| def target_b(df: pd.DataFrame) -> dict:
  297|     # A: volume reaches pipeline unchanged
  298|     vol_in = df["volume"].astype(float).values
  299|     out = _run_pipeline(df)
  300|     # pipeline may not rewrite if not dead
  301|     vol_out = out["volume"].astype(float).values
  302|     # compare overlapping rows (no drop yet in intermediate)
  303|     n = min(len(vol_in), len(vol_out))
  304|     unchanged = np.allclose(vol_in[:n], vol_out[:n], equal_nan=True)
  305|     # B: T-003 mutant
  306|     mut = df.copy()
  307|     mut["volume"] = 0.0
  308|     mut_out = _run_pipeline(mut)
  309|     proxy = (mut["high"] - mut["low"]).astype(float).values
  310|     activated = np.allclose(
  311|         mut_out["volume"].astype(float).values[:n], proxy[:n], rtol=1e-9, atol=1e-9
  312|     )
  313|     # C: any detector? schema/contracts — static none for volume_semantic
  314|     detector = {
  315|         "volume_semantic_in_loader": False,
  316|         "volume_semantic_in_feature_pipeline": False,
  317|         "explicit_proxy_column": False,
  318|         "t003_has_dedicated_test": False,  # known from matrix SEED-OHLCV-19
  319|     }
  320|     # D: sensitivity — features that change when volume zeroed
  321|     sens = []
  322|     for c in [
  323|         "volume",
  324|         "volume_ratio",
  325|         "volume_spike",
  326|         "disp_strength",
  327|         "retest_depth",
  328|         "body_ratio",
  329|         "atr",
  330|     ]:
  331|         if c not in out.columns:
  332|             continue
  333|         a = out[c].astype(float).values
  334|         b = mut_out[c].astype(float).values
  335|         m = min(len(a), len(b))
  336|         # nan-safe
  337|         same = 0
  338|         diff = 0
  339|         for i in range(m):
  340|             if np.isnan(a[i]) and np.isnan(b[i]):
  341|                 same += 1
  342|             elif np.isnan(a[i]) or np.isnan(b[i]):
  343|                 diff += 1
  344|             elif abs(a[i] - b[i]) < 1e-9:
  345|                 same += 1
  346|             else:
  347|                 diff += 1
  348|         sens.append({"feature": c, "equal": same, "different": diff})
  349| 
  350|     if activated and not detector["volume_semantic_in_feature_pipeline"]:
  351|         # frozen XAU not all-zero so consistent as TICK_VOLUME on this corpus,
  352|         # but mechanism is divergent under dead-volume corpora
  353|         verdict = "MIXED_BY_CORPUS"
  354|     elif unchanged and not activated:
  355|         verdict = "UNPROVEN"
  356|     else:
  357|         # XAU path consistent; T-003 path substitutes under same name
  358|         verdict = "MIXED_BY_CORPUS"
  359| 
  360|     # refine: for frozen XAU specifically SEMANTICALLY_CONSISTENT tick path;
  361|     # globally MIXED_BY_CORPUS
  362|     xau_dead = float(df["volume"].fillna(0).max()) == 0
  363|     if not xau_dead and unchanged and activated:
  364|         verdict = "MIXED_BY_CORPUS"  # same name, two semantics by corpus family
  365| 
  366|     return {
  367|         "target": "B_VOLUME_SEMANTIC",
  368|         "upstream_mt5_field": "tick_volume → CSV column 'volume' (mt5_candle_fetcher.py:195)",
  369|         "transform_before_pipeline": "int(tick_volume) only; no other transform in fetcher",
  370|         "frozen_declared": "TICK_VOLUME",
  371|         "xau_all_zero": xau_dead,
  372|         "volume_unchanged_through_pipeline_on_xau": bool(unchanged),
  373|         "t003_activates_on_all_zero_mutant": bool(activated),
  374|         "t003_impl": "feature_pipeline.compute_volume_features lines 207-222",
  375|         "t003_writes_same_column": "volume",
  376|         "semantic_substitution_detector_exists": False,
  377|         "downstream_sensitivity": sens,
  378|         "consumers_assuming_volume": [
  379|             "volume_ratio",
  380|             "volume_spike",
  381|             "FeaturePipeline vector[volume]",
  382|             "models consuming volume_ratio/volume_spike",
  383|         ],
  384|         "verdict": verdict,
  385|         "evidence_type": "STATIC_AND_EXECUTED",
  386|     }

### scripts.analysis.feature_semantic_adjudication_pass_a:target_c  (scripts/analysis/feature_semantic_adjudication_pass_a.py:389-545)
  389| def target_c(df: pd.DataFrame) -> dict:
  390|     out = _run_pipeline(df)
  391|     # sample rows where atr>0
  392|     sample_idx = [1000, 5000, 10000, 20000, 30000, 40000]
  393|     sample_idx = [i for i in sample_idx if i < len(out)]
  394|     cmp_disp = []
  395|     cmp_retest = []
  396|     for i in sample_idx:
  397|         row = out.iloc[i]
  398|         body = float(abs(row["close"] - row["open"])) if "body_size" not in row else float(
  399|             row.get("body_size", abs(row["close"] - row["open"]))
  400|         )
  401|         if "body_size" in out.columns:
  402|             body = float(row["body_size"])
  403|         atr = float(row["atr"])
  404|         close = float(row["close"])
  405|         ema_f = float(row["ema_fast"]) if "ema_fast" in out.columns else float("nan")
  406|         pipe_disp = float(row["disp_strength"]) if not pd.isna(row["disp_strength"]) else None
  407|         sc_disp = dm.disp_strength(body, atr, close)
  408|         sc_disp_f = None if (sc_disp != sc_disp) else float(sc_disp)
  409|         cmp_disp.append(
  410|             {
  411|                 "i": i,
  412|                 "pipeline": pipe_disp,
  413|                 "derived_math_fm020": sc_disp_f,
  414|                 "equal": pipe_disp is not None
  415|                 and sc_disp_f is not None
  416|                 and abs(pipe_disp - sc_disp_f) < 1e-5,
  417|             }
  418|         )
  419|         pipe_rd = float(row["retest_depth"])
  420|         # FM-021 math when retest active
  421|         sc_rd = dm.retest_depth(close, ema_f, atr)
  422|         retest_flag = int(row["retest_flag"]) if "retest_flag" in out.columns else None
  423|         cmp_retest.append(
  424|             {
  425|                 "i": i,
  426|                 "pipeline": pipe_rd,
  427|                 "derived_math_fm021": float(sc_rd),
  428|                 "retest_flag": retest_flag,
  429|                 "equal_when_flag_or_zero": (
  430|                     (retest_flag == 1 and abs(pipe_rd - float(sc_rd)) < 1e-5)
  431|                     or (retest_flag == 0 and pipe_rd == 0.0)
  432|                 ),
  433|             }
  434|         )
  435| 
  436|     # CRT formulas FM-027/028 — independent re-derivation sample
  437|     # displacement_retrace(retest_close, disp_open, disp_close)
  438|     # displacement_atr_ratio(range, atr_abs)
  439|     crt_formulas = {
  440|         "FM-027_displacement_retrace": {
  441|             "impl": "derived_math.displacement_retrace",
  442|             "emitted_by": "crt_engine_v2 cached_features",
  443|             "not_equal_to": "pipeline retest_depth (FM-021)",
  444|         },
  445|         "FM-028_displacement_atr_ratio": {
  446|             "impl": "derived_math.displacement_atr_ratio",
  447|             "emitted_by": "crt_engine_v2 cached_features",
  448|             "not_equal_to": "pipeline disp_strength (FM-020)",
  449|             "legacy_map_at_bitnet": "crt maps FM-027→retest_depth key, FM-028→disp_strength key for BitNet only",
  450|         },
  451|     }
  452|     # cross formula difference: FM-020 vs FM-028 on same row
  453|     cross = []
  454|     for i in sample_idx[:5]:
  455|         row = out.iloc[i]
  456|         body = float(row["body_size"])
  457|         atr_rel = float(row["atr"])
  458|         close = float(row["close"])
  459|         rng = float(row["high"] - row["low"])
  460|         atr_abs = atr_rel * close if close > 0 else 0.0
  461|         fm020 = dm.disp_strength(body, atr_rel, close)
  462|         fm028 = dm.displacement_atr_ratio(rng, atr_abs if atr_abs > 0 else atr_rel)
  463|         # note atr units: pipeline atr is relative; FM-028 uses absolute atr
  464|         # CRT uses wick_size/atr from candle ATR absolute — use atr_14_raw if present
  465|         atr_raw = float(row["atr_14_raw"]) if "atr_14_raw" in out.columns else atr_abs
  466|         fm028b = dm.displacement_atr_ratio(rng, atr_raw)
  467|         cross.append(
  468|             {
  469|                 "i": i,
  470|                 "fm020_body_over_atr_close": None if fm020 != fm020 else float(fm020),
  471|                 "fm028_range_over_atr_raw": float(fm028b),
  472|                 "different": (
  473|                     (fm020 == fm020)
  474|                     and abs(float(fm020) - float(fm028b)) > 1e-6
  475|                 ),
  476|             }
  477|         )
  478| 
  479|     n_eq = sum(1 for x in cmp_disp if x["equal"])
  480|     n_rd = sum(1 for x in cmp_retest if x["equal_when_flag_or_zero"])
  481|     n_cross_diff = sum(1 for x in cross if x["different"])
  482| 
  483|     # Formula identity: pipeline name == FM-020/021 math; CRT uses different names/math
  484|     # Same strings retest_depth/disp_strength used as BitNet aliases for FM-027/028
  485|     verdict = "AMBIGUOUS_BY_CALL_SITE"
  486|     if n_cross_diff > 0:
  487|         verdict = "FORMULA_IDENTITY_DIVERGENT"
  488|     # Also ARTIFACT_BINDING_MISSING for persisted formula id
  489|     artifact_binding = False
  490| 
  491|     return {
  492|         "target": "C_DISP_RETEST_FORMULA",
  493|         "pipeline_disp_strength": {
  494|             "formula": "clip(body_size / (atr * close), 0, 3)",
  495|             "atr_meaning": "close-relative atr_14_raw/close",
  496|             "authority": "FM-020 / derived_math.disp_strength / feature_pipeline:565-570",
  497|             "parity_with_derived_math": {"equal": n_eq, "n": len(cmp_disp), "samples": cmp_disp},
  498|         },
  499|         "pipeline_retest_depth": {
  500|             "formula": "if retest_flag: clip(|close-ema_fast|/(atr*close),0,1) else 0.0",
  501|             "authority": "FM-021 / derived_math.retest_depth + pipeline gate",
  502|             "parity": {"equal_when_flag_or_zero": n_rd, "n": len(cmp_retest), "samples": cmp_retest},
  503|         },
  504|         "crt_cached_features": {
  505|             "displacement_retrace": "FM-027 cross-candle retrace",
  506|             "displacement_atr_ratio": "FM-028 range/atr",
  507|             "bitnet_alias_map": {
  508|                 "retest_depth": "displacement_retrace",
  509|                 "disp_strength": "displacement_atr_ratio",
  510|             },
  511|             "code": "crt_engine_v2.py:1374-1745",
  512|         },
  513|         "cross_fm020_vs_fm028": {
  514|             "n_different": n_cross_diff,
  515|             "samples": cross,
  516|             "note": "Different mathematics under historically colliding names",
  517|         },
  518|         "scoring_engine_collision": "docs note scoring_engine local disp_strength=move/atr (Phase B)",
  519|         "persisted_formula_id_binding": artifact_binding,
  520|         "call_site_binding": [
  521|             {
  522|                 "consumer": "FeaturePipeline / BacktestRunner features",
  523|                 "name": "disp_strength",
  524|                 "formula": "FM-020 body/(atr*close)",
  525|             },
  526|             {
  527|                 "consumer": "FeaturePipeline / BacktestRunner features",
  528|                 "name": "retest_depth",
  529|                 "formula": "FM-021 |close-ema|/(atr*close) gated",
  530|             },
  531|             {
  532|                 "consumer": "CRTEngine.cached_features",
  533|                 "name": "displacement_atr_ratio / displacement_retrace",
  534|                 "formula": "FM-028 / FM-027",
  535|             },
  536|             {
  537|                 "consumer": "BitNet input map at CRT execute",
  538|                 "name": "disp_strength / retest_depth keys",
  539|                 "formula": "aliases of FM-028 / FM-027 — NOT pipeline FM-020/021",
  540|             },
  541|         ],
  542|         "verdict": verdict,
  543|         "secondary_flags": ["ARTIFACT_BINDING_MISSING"],
  544|         "evidence_type": "STATIC_AND_EXECUTED",
  545|     }
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.feature_semantic_adjudication_pass_a:target_d  scripts/analysis/feature_semantic_adjudication_pass_a.py:548  `def target_d(df: pd.DataFrame) -> dict:`
- scripts.analysis.feature_semantic_adjudication_pass_a:_render_md  scripts/analysis/feature_semantic_adjudication_pass_a.py:825  `def _render_md(report: dict, binding: dict) -> str:`
- data_ingestion.xauusd_phase1_candidate:require_phase1_frozen_candidate  src/data_ingestion/xauusd_phase1_candidate.py:179  `def require_phase1_frozen_candidate(`  - Load + verify; return binding. Fail closed on any drift.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.feature_pipeline:FeaturePipeline.compute_volume_features  src/features/feature_pipeline.py:536  `def compute_volume_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_indicators  src/features/feature_pipeline.py:583  `def compute_indicators(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_trend_features  src/features/feature_pipeline.py:661  `def compute_trend_features(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_volatility_regime  src/features/feature_pipeline.py:676  `def compute_volatility_regime(self) -> None:`  - Emit three distinct volatility-rank identities (Phase-1 + FC1-D).
- features.feature_pipeline:FeaturePipeline.compute_context  src/features/feature_pipeline.py:740  `def compute_context(self) -> None:`
- features.feature_pipeline:FeaturePipeline.compute_structure_liquidity  src/features/feature_pipeline.py:768  `def compute_structure_liquidity(self) -> None:`  - Structure + liquidity with explicit swing identity split (FC1-A).
- features.feature_pipeline:FeaturePipeline.compute_canonical_price_features  src/features/feature_pipeline.py:927  `def compute_canonical_price_features(self) -> None:`  - Compute body_ratio, candle_range, body_size, price_position from OHLC.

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

