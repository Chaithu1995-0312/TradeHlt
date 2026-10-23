EPIC-86 TIER D batch 05 (wave D1): 6 flows, ~1212 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0298#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0298#1/2 (tier D) - root scripts.governance.feature_surface_query:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> FeatureSurfaceIndex.load -> _latest_lineage -> _latest_by_generated_at -> _artifact_generated_at -> _latest_closure -> _jload -> _yload
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-062: [FIX SHIPPED 2026-07-31] The feature-DAG spine was stale against schema v4.0, so `feature_surface_query --summary` reported `surface_status:

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.feature_surface_query:FeatureSurfaceIndex.load  (scripts/governance/feature_surface_query.py:269-818)  [WINDOW 269-618 of a 550-line function: names defined above line 269 are out of view - list them under Need to see, do not guess]
  269|     def load(cls, root: Path | None = None) -> "FeatureSurfaceIndex":
  270|         root = root or _ROOT
  271|         gov = root / "docs" / "governance"
  272| 
  273|         # root is honored consistently; empty candidate sets raise FileNotFoundError
  274|         # (never IndexError), and freshness comes from embedded generated_at.
  275|         lineage_path, lineage_warnings = _latest_lineage(gov)
  276|         closure_path, closure_warnings = _latest_closure(gov)
  277| 
  278|         lineage = _jload(lineage_path) or {}
  279|         closure = _jload(closure_path) or {}
  280|         identity = _jload(gov / "phase1_feature_identity_registry-2026-07-10.json") or {}
  281|         graph = _jload(gov / "phase1_run1_feature_producer_consumer_graph-2026-07-10.json") or {}
  282|         consumers = _jload(gov / "feature_consumer_binding_manifest_fc05-2026-07-10.json") or {}
  283|         dep = _jload(gov / "feature_dependency_graph_fc05-2026-07-10.json") or {}
  284|         contract = _jload(gov / "feature_contract_v1-2026-07-10.json") or {}
  285|         ont = _yload(root / "configs" / "formulas" / "market_ontology.yaml") or {}
  286|         crt_reach = _jload(gov / "crt_config_reachability.json") or {}
  287|         cfg_reach = _jload(root / "docs" / "research-readiness" / "config-reachability-report.json") or {}
  288|         rr_model = _jload(root / "models" / "rr_model.json") or {}
  289|         rr_prov = _jload(root / "models" / "rr_model.provenance.json") or {}
  290|         zone = _jload(root / "models" / "zone_registry.json") or {}
  291|         zone_prov = _jload(root / "models" / "zone_registry.provenance.json") or {}
  292| 
  293|         # schema
  294|         sys.path.insert(0, str(root / "src"))
  295|         from features.feature_schema import (  # noqa: PLC0415
  296|             CANONICAL_FEATURES,
  297|             CANONICAL_FEATURE_DIM,
  298|             FEATURE_INDEX_MAP,
  299|             SCHEMA_HASH,
  300|             FEATURE_ORDER_HASH,
  301|         )
  302| 
  303|         lineage_by = {f["name"]: f for f in (lineage.get("features") or []) if "name" in f}
  304|         closure_by = {f["name"]: f for f in (closure.get("features") or []) if "name" in f}
  305|         write_sites = graph.get("column_write_sites") or {}
  306| 
  307|         # ── L2 semantic states + resolver binding (2026-09-05) ───────────────────
  308|         # Read from the LIVE authorities, never a table here: the encoder derives its
  309|         # stateful vocabulary from the ontology at construction, and the resolver
  310|         # derives `required_when_features` from market_crt_states.yaml + the link
  311|         # registry. Re-declaring either would create the same second-source split this
  312|         # index exists to expose.
  313|         #
  314|         # An external design doc reached "13 stateful + 3 non-vector, and the resolver
  315|         # consumes all of them" by reading a stale source comment. Both halves are
  316|         # wrong, and the fix is these two blocks being derived and separately reported:
  317|         # `stateful` (does the ontology declare states for this slot?) and
  318|         # `required_when` (does any CRT state's `when:` clause NAME it?) are different
  319|         # questions with different answers, and `in_supply_set` is a THIRD question --
  320|         # resolver_supply.plan_supply hands the resolver every canonical name from the
  321|         # vector regardless of whether a predicate reads it.
  322|         semantic_state_by, semantic_state_meta = _semantic_states(root)
  323|         resolver_by, resolver_meta = _resolver_binding(root)
  324| 
  325|         # consumers from binding manifest
  326|         cons_by: dict[str, list[dict]] = {n: [] for n in CANONICAL_FEATURES}
  327|         for c in consumers.get("consumers") or []:
  328|             cname = c.get("consumer") or "?"
  329|             active = c.get("active", True)
  330|             entry = {
  331|                 "consumer": cname,
  332|                 "active": active,
  333|                 "type": c.get("type"),
  334|                 "entrypoint": c.get("entrypoint"),
  335|             }
  336|             for fname in c.get("features") or []:
  337|                 if fname in cons_by:
  338|                     cons_by[fname].append(entry)
  339| 
  340|         # identity registry: map names/aliases → identities.
  341|         # Alias targets are COLLECTED (never last-write-wins) and materialized at the
  342|         # end of load(): 1 target → by_alias, >1 → by_alias_ambiguous (fail closed).
  343|         alias_targets: dict[str, set[str]] = {}
  344| 
  345|         def _collect_alias(alias, target) -> None:
  346|             if not alias or not target or str(alias) == str(target):
  347|                 return
  348|             alias_targets.setdefault(str(alias), set()).add(str(target))
  349| 
  350|         id_by_name: dict[str, list[dict]] = {n: [] for n in CANONICAL_FEATURES}
  351|         for ident in identity.get("identities") or []:
  352|             names = [ident.get("canonical_name")] + list(ident.get("legacy_names") or [])
  353|             for n in names:
  354|                 if not n:
  355|                     continue
  356|                 if n in id_by_name:
  357|                     id_by_name[n].append(ident)
  358|                 if n in CANONICAL_FEATURES:
  359|                     for a in ident.get("legacy_names") or []:
  360|                         _collect_alias(a, n)
  361|                     _collect_alias(ident.get("canonical_name"), n)
  362| 
  363|         # ontology aliases + formulas — collisions collected, never silently overwritten
  364|         ont_by: dict[str, dict] = {}
  365|         ontology_alias_collisions: dict[str, list[str]] = {}
  366| 
  367|         def _ont_register(k: str, rec: dict) -> None:
  368|             prev = ont_by.get(k)
  369|             if prev is not None and prev.get("ontology_key") != rec.get("ontology_key"):
  370|                 ontology_alias_collisions.setdefault(k, [prev.get("ontology_key")]).append(
  371|                     rec.get("ontology_key")
  372|                 )
  373|                 return  # first registration wins; collision is EXPOSED, not resolved
  374|             ont_by[k] = rec
  375| 
  376|         for section in ("primitives", "feature_compositions", "derived_metrics"):
  377|             block = ont.get(section) or {}
  378|             if not isinstance(block, dict):
  379|                 continue
  380|             for key, item in block.items():
  381|                 if not isinstance(item, dict):
  382|                     continue
  383|                 rec = {**item, "ontology_key": key, "ontology_section": section}
  384|                 _ont_register(key, rec)
  385|                 # the vector name an ontology entry binds to, if any
  386|                 vector_name = None
  387|                 if item.get("vector_key") and str(item["vector_key"]) in CANONICAL_FEATURES:
  388|                     vector_name = str(item["vector_key"])
  389|                 for a in item.get("aliases") or []:
  390|                     _ont_register(str(a), rec)
  391|                     if str(a) in CANONICAL_FEATURES:
  392|                         vector_name = vector_name or str(a)
  393|                 if item.get("vector_key"):
  394|                     _ont_register(str(item["vector_key"]), rec)
  395|                 if vector_name:
  396|                     _collect_alias(key, vector_name)
  397|                     for a in item.get("aliases") or []:
  398|                         _collect_alias(a, vector_name)
  399| 
  400|         # config reachability → feature name. NAME-BASED join = HEURISTIC evidence by
  401|         # definition (a config key mentioning a feature name is not a proven semantic
  402|         # dependency). Matching is token-segment based: the feature's full underscore-
  403|         # segment sequence must appear as a contiguous run of the key's segments — no
  404|         # substring traps ('low' in 'allowed_sessions', 'atr' in 'exponatrial', ...).
  405|         cfg_by: dict[str, list[dict]] = {n: [] for n in CANONICAL_FEATURES}
  406|         for row in cfg_reach.get("keys") or []:
  407|             section = row.get("section")
  408|             key = row.get("key")
  409|             verdict = row.get("verdict")
  410|             for n in CANONICAL_FEATURES:
  411|                 if _cfg_key_matches(n, key):
  412|                     cfg_by[n].append({
  413|                         "section": section,
  414|                         "key": key,
  415|                         "verdict": verdict,
  416|                         "evidence": row.get("evidence"),
  417|                         "source": "config-reachability-report",
  418|                         "evidence_class": "HEURISTIC",
  419|                         "match_rule": "token_segment_run",
  420|                     })
  421| 
  422|         # CRT matrix (params that use feature-like names) — same rule, same class
  423|         crt_by: dict[str, list[dict]] = {n: [] for n in CANONICAL_FEATURES}
  424|         for row in crt_reach.get("matrix") or []:
  425|             k = str(row.get("key") or "")
  426|             for n in CANONICAL_FEATURES:
  427|                 if _cfg_key_matches(n, k):
  428|                     crt_by[n].append({
  429|                         "key": k,
  430|                         "runtime_value": row.get("runtime_value_bnbusdt"),
  431|                         "load_authority": row.get("load_authority"),
  432|                         "in_production_json": row.get("in_production_json"),
  433|                         "status": row.get("status") or row.get("reachability_status"),
  434|                         "source": "crt_config_reachability",
  435|                         "evidence_class": "HEURISTIC",
  436|                         "match_rule": "token_segment_run",
  437|                     })
  438| 
  439|         # env / override paths
  440|         overrides_global = list(crt_reach.get("environment_overrides") or [])
  441|         # known feature-surface env overrides (from pipeline)
  442|         feature_env = [
  443|             {
  444|                 "name": "TRUST_SWING_CAUSAL",
  445|                 "effect": "dual-emit research_view only; must not mutate production (FC1-A)",
  446|                 "features": ["swing_high", "swing_low"],
  447|                 "source": "feature_pipeline.compute_structure_liquidity",
  448|             },
  449|             {
  450|                 "name": "TRUST_VOLREGIME_CAUSAL",
  451|                 "effect": "dual-emit research_view; production is rolling causal (FC1-D)",
  452|                 "features": ["volatility_regime"],
  453|                 "source": "feature_pipeline.compute_volatility_regime",
  454|             },
  455|         ]
  456| 
  457|         # RR / zone exposure
  458|         zero_idx = set(rr_model.get("zero_indices") or [])
  459|         zone_mass = [0.0] * CANONICAL_FEATURE_DIM
  460|         for z in zone.get("zones") or []:
  461|             for i, w in enumerate(z.get("weights") or []):
  462|                 if i < len(zone_mass):
  463|                     zone_mass[i] += abs(float(w))
  464| 
  465|         # tests: static scan (cached)
  466|         tests_by = _scan_tests(root, CANONICAL_FEATURES)
  467| 
  468|         # active production values for matched config keys
  469|         active_cfg = _load_active_config_values(root)
  470| 
  471|         idx = cls()
  472|         idx.sources = {
  473|             "lineage": str(lineage_path.relative_to(root)).replace("\\", "/"),
  474|             "closure": str(closure_path.relative_to(root)).replace("\\", "/"),
  475|             "identity": "docs/governance/phase1_feature_identity_registry-2026-07-10.json",
  476|             "producer_consumer": "docs/governance/phase1_run1_feature_producer_consumer_graph-2026-07-10.json",
  477|             "consumer_binding": "docs/governance/feature_consumer_binding_manifest_fc05-2026-07-10.json",
  478|             "dependency": "docs/governance/feature_dependency_graph_fc05-2026-07-10.json",
  479|             "ontology": "configs/formulas/market_ontology.yaml",
  480|             "crt_reachability": "docs/governance/crt_config_reachability.json",
  481|             "config_reachability": "docs/research-readiness/config-reachability-report.json",
  482|         }
  483|         # ── artifact freshness / schema validation (loud, never silent) ──
  484|         stale_artifacts: list[dict] = []
  485|         for label, art, path in (("lineage", lineage, lineage_path), ("closure", closure, closure_path)):
  486|             a_hash = art.get("schema_hash") or (art.get("schema") or {}).get("schema_hash")
  487|             a_dim = art.get("dim") or (art.get("schema") or {}).get("dim") or art.get("canonical_feature_dim")
  488|             problems = []
  489|             if a_hash and a_hash != SCHEMA_HASH and a_hash != FEATURE_ORDER_HASH:
  490|                 problems.append(f"schema_hash {a_hash} != live {SCHEMA_HASH}")
  491|             if a_dim and int(a_dim) != CANONICAL_FEATURE_DIM:
  492|                 problems.append(f"dim {a_dim} != live {CANONICAL_FEATURE_DIM}")
  493|             if not (art.get("generated_at") or art.get("generated_at_utc")):
  494|                 problems.append("missing generated_at")
  495|             if problems:
  496|                 stale_artifacts.append({"artifact": label, "path": str(path), "problems": problems})
  497| 
  498|         idx.meta = {
  499|             "canonical_feature_dim": CANONICAL_FEATURE_DIM,
  500|             "schema_hash": SCHEMA_HASH,
  501|             "feature_order_hash": FEATURE_ORDER_HASH,
  502|             "artifact_warnings": lineage_warnings + closure_warnings,
  503|             "stale_artifacts": stale_artifacts,  # non-empty ⇒ STALE_ARTIFACT: do not treat rows as authority
  504|             "closure_verdict": (closure.get("closure_verdict") or {}),
  505|             "surface_status": (closure.get("closure_verdict") or {}).get(
  506|                 "CANONICAL_FEATURE_CODE_SURFACE_STATUS"
  507|             ),
  508|             "active_version": (closure.get("active_version")
  509|                                or open(root / "configs/production/ACTIVE_VERSION", encoding="utf-8").read().strip()),
  510|             "rr_pit_status": rr_prov.get("pit_status"),
  511|             "zone_pit_status": zone_prov.get("pit_status"),
  512|             "generated_from": "existing artifacts only — no new census",
  513|             # live-derived (not artifacts): see _semantic_states / _resolver_binding
  514|             "semantic_state": semantic_state_meta,
  515|             "resolver_binding": resolver_meta,
  516|         }
  517| 
  518|         for name in CANONICAL_FEATURES:
  519|             i = FEATURE_INDEX_MAP[name]
  520|             lin = lineage_by.get(name) or {}
  521|             clo = closure_by.get(name) or {}
  522|             identities = id_by_name.get(name) or []
  523| 
  524|             # primary FEATURE_ID + THE identity all formula metadata must come from
  525|             # (never identities[0] — order-dependent metadata can contradict the id).
  526|             feature_ids = [x.get("feature_id") for x in identities if x.get("feature_id")]
  527|             primary_ident: dict | None = None
  528|             identity_metadata_source = "none"
  529|             canonical_idents = [
  530|                 x for x in identities if x.get("status") == "CANONICAL_IMPLEMENTATION_SELECTED"
  531|             ]
  532|             if len(canonical_idents) == 1:
  533|                 primary_ident = canonical_idents[0]
  534|                 identity_metadata_source = "canonical_implementation_selected"
  535|             elif len(canonical_idents) > 1:
  536|                 identity_metadata_source = "ambiguous_multiple_canonical"
  537|             elif len(identities) == 1:
  538|                 primary_ident = identities[0]
  539|                 identity_metadata_source = "sole_identity"
  540|             elif len(identities) > 1:
  541|                 identity_metadata_source = "ambiguous_multiple_non_canonical"
  542|             primary_id = (primary_ident or {}).get("feature_id")
  543|             if not primary_id and feature_ids:
  544|                 # id shown but metadata stays None — labeled, never mixed across identities
  545|                 primary_id = feature_ids[0]
  546|             if not primary_id:
  547|                 # synthetic stable id for unregistered vector members
  548|                 primary_id = f"VEC-{name.upper()}"
  549| 
  550|             # aliases
  551|             aliases = set()
  552|             for x in identities:
  553|                 aliases.add(x.get("canonical_name"))
  554|                 aliases.update(x.get("legacy_names") or [])
  555|             if name in ont_by:
  556|                 o = ont_by[name]
  557|                 aliases.add(o.get("ontology_key"))
  558|                 aliases.update(o.get("aliases") or [])
  559|                 if o.get("vector_key"):
  560|                     aliases.add(o["vector_key"])
  561|             # reverse: ontology keys that alias TO this vector name
  562|             for k, rec in ont_by.items():
  563|                 if rec.get("vector_key") == name or name in (rec.get("aliases") or []):
  564|                     aliases.add(k)
  565|                     aliases.update(rec.get("aliases") or [])
  566|             aliases.discard(None)
  567|             aliases.discard(name)
  568| 
  569|             # formula — identity-sourced fields come ONLY from primary_ident (same
  570|             # identity as the displayed FEATURE_ID); lineage-sourced fields labeled.
  571|             _pi = primary_ident or {}
  572|             formula = {
  573|                 "formula_id": lin.get("formula_id") or _pi.get("formula_id"),
  574|                 "formula": lin.get("formula") or _pi.get("formula_definition"),
  575|                 "formula_version": _pi.get("formula_version"),
  576|                 "ontology_id": (ont_by.get(name) or {}).get("id"),
  577|                 "ontology_section": (ont_by.get(name) or {}).get("ontology_section"),
  578|                 "impl": lin.get("impl"),
  579|                 "impl_refs": lin.get("impl_refs") or [],
  580|                 "implementation_authority": _pi.get("implementation_authority"),
  581|                 "identity_metadata_source": identity_metadata_source,
  582|                 "evidence_class": "PROVEN" if (primary_ident or lin) else "HEURISTIC",
  583|             }
  584| 
  585|             # producers
  586|             producers = {
  587|                 "write_sites": write_sites.get(name) or [],
  588|                 "impl_refs": lin.get("impl_refs") or [],
  589|                 "impl": lin.get("impl"),
  590|             }
  591| 
  592|             # consumers — ONE key domain (consumer name) for both sources, so a
  593|             # binding-manifest consumer is never duplicated by its lineage twin.
  594|             consumer_list = []
  595|             seen: set[str] = set()
  596|             for entry in cons_by.get(name) or []:
  597|                 cname = str(entry["consumer"])
  598|                 if cname not in seen:
  599|                     seen.add(cname)
  600|                     consumer_list.append({**entry, "evidence_class": "PROVEN"})
  601|             for c in lin.get("consumers") or []:
  602|                 cname = str(c)
  603|                 if cname not in seen:
  604|                     seen.add(cname)
  605|                     consumer_list.append({
  606|                         "consumer": cname, "active": None, "type": "lineage_curated",
  607|                         # lineage consumers come from hand-curation + textual grep
  608|                         "evidence_class": "TEXT_REFERENCE",
  609|                     })
  610| 
  611|             # config keys + active values
  612|             config_keys = list(cfg_by.get(name) or []) + list(crt_by.get(name) or [])
  613|             active_values = []
  614|             for ck in config_keys:
  615|                 sec = ck.get("section")
  616|                 key = ck.get("key")
  617|                 if sec and key and key != "<section>":
  618|                     path = f"{sec}.{key}" if sec else key
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.feature_surface_query:_print_feature  scripts/governance/feature_surface_query.py:973  `def _print_feature(row: dict, *, fields: list[str] | None = None) -> None:`
- scripts.governance.feature_surface_query:_semantic_states  scripts/governance/feature_surface_query.py:156  `def _semantic_states(root: Path) -> tuple[dict[str, dict], dict]:`  - L2 state declarations per feature, read from `FeatureStateEncoder`.
- scripts.governance.feature_surface_query:_resolver_binding  scripts/governance/feature_surface_query.py:202  `def _resolver_binding(root: Path) -> tuple[dict[str, dict], dict]:`  - Which features the CRT resolver actually NAMES in a `when:` clause.
- scripts.governance.feature_surface_query:_cfg_key_matches  scripts/governance/feature_surface_query.py:890  `def _cfg_key_matches(feature: str, key: str | None) -> bool:`  - Token-segment match: the feature's full segment sequence must appear as a
- scripts.governance.feature_surface_query:_scan_tests  scripts/governance/feature_surface_query.py:967  `def _scan_tests(root: Path, names: Iterable[str]) -> dict:`
- scripts.governance.feature_surface_query:_load_active_config_values  scripts/governance/feature_surface_query.py:927  `def _load_active_config_values(root: Path) -> dict:`
- scripts.governance.feature_surface_query:_dig  scripts/governance/feature_surface_query.py:912  `def _dig(cfg: dict, section: str, key: str) -> Any:`
- scripts.governance.feature_surface_query:_dep_has  scripts/governance/feature_surface_query.py:903  `def _dep_has(dep: dict, name: str) -> bool:`
TRIVIAL (omitted, <= 4 lines): _latest_closure, _jload, _yload

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], ?.summary[12], cls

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


============================== PACKET D-0298#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0298#2/2 (tier D) - root scripts.governance.feature_surface_query:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> FeatureSurfaceIndex.load -> _latest_lineage -> _latest_by_generated_at -> _artifact_generated_at -> _latest_closure -> _jload -> _yload
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-062: [FIX SHIPPED 2026-07-31] The feature-DAG spine was stale against schema v4.0, so `feature_surface_query --summary` reported `surface_status:

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.feature_surface_query:FeatureSurfaceIndex.load  (scripts/governance/feature_surface_query.py:269-818)  [WINDOW 589-818 of a 550-line function: names defined above line 589 are out of view - list them under Need to see, do not guess]
  269|     def load(cls, root: Path | None = None) -> "FeatureSurfaceIndex":
  270|         root = root or _ROOT
  271|         gov = root / "docs" / "governance"
  272| 
  273|         # root is honored consistently; empty candidate sets raise FileNotFoundError
  274|         # (never IndexError), and freshness comes from embedded generated_at.
  275|         lineage_path, lineage_warnings = _latest_lineage(gov)
  ...
  589|                 "impl": lin.get("impl"),
  590|             }
  591| 
  592|             # consumers — ONE key domain (consumer name) for both sources, so a
  593|             # binding-manifest consumer is never duplicated by its lineage twin.
  594|             consumer_list = []
  595|             seen: set[str] = set()
  596|             for entry in cons_by.get(name) or []:
  597|                 cname = str(entry["consumer"])
  598|                 if cname not in seen:
  599|                     seen.add(cname)
  600|                     consumer_list.append({**entry, "evidence_class": "PROVEN"})
  601|             for c in lin.get("consumers") or []:
  602|                 cname = str(c)
  603|                 if cname not in seen:
  604|                     seen.add(cname)
  605|                     consumer_list.append({
  606|                         "consumer": cname, "active": None, "type": "lineage_curated",
  607|                         # lineage consumers come from hand-curation + textual grep
  608|                         "evidence_class": "TEXT_REFERENCE",
  609|                     })
  610| 
  611|             # config keys + active values
  612|             config_keys = list(cfg_by.get(name) or []) + list(crt_by.get(name) or [])
  613|             active_values = []
  614|             for ck in config_keys:
  615|                 sec = ck.get("section")
  616|                 key = ck.get("key")
  617|                 if sec and key and key != "<section>":
  618|                     path = f"{sec}.{key}" if sec else key
  619|                     val = _dig(active_cfg, sec, key)
  620|                     active_values.append({
  621|                         "path": path,
  622|                         "value": val,
  623|                         "verdict": ck.get("verdict") or ck.get("status"),
  624|                         "runtime_value_probe": ck.get("runtime_value"),
  625|                     })
  626|                 elif ck.get("key") and "runtime_value" in ck:
  627|                     active_values.append({
  628|                         "path": f"params/crt≈{ck['key']}",
  629|                         "value": ck.get("runtime_value"),
  630|                         "verdict": ck.get("load_authority"),
  631|                     })
  632| 
  633|             # overrides relevant to this feature
  634|             overrides = [e for e in feature_env if name in e.get("features", [])]
  635|             for eo in overrides_global:
  636|                 blob = json.dumps(eo).lower()
  637|                 if name in blob:
  638|                     overrides.append({**eo, "source": "crt_config_reachability.environment_overrides"})
  639| 
  640|             # reachability summary
  641|             reach = {
  642|                 "in_canonical_vector": True,
  643|                 "index": i,
  644|                 "has_producer": bool(producers["write_sites"] or producers["impl_refs"]),
  645|                 "n_consumers": len(consumer_list),
  646|                 "n_config_keys": len(config_keys),
  647|                 "rr_model_dim_active": i not in zero_idx if rr_model else None,
  648|                 "zone_weight_mass": zone_mass[i] if i < len(zone_mass) else None,
  649|                 "dependency_node": _dep_has(dep, name),
  650|                 "contract_v1_member": name in (contract.get("vector_members") or [])
  651|                 or name in (contract.get("features") or {}),
  652|             }
  653| 
  654|             # PIT
  655|             pit = {
  656|                 "pit_class": lin.get("pit_class") or clo.get("pit_class_effective"),
  657|                 "pit_class_census": clo.get("pit_class_census") or lin.get("pit_class"),
  658|                 "pit_class_effective": clo.get("pit_class_effective") or lin.get("pit_class"),
  659|                 "pit_note": lin.get("pit"),
  660|                 "pit_caveat": lin.get("pit_caveat"),
  661|                 "fc1a": clo.get("fc1a_overlay") or {},
  662|             }
  663| 
  664|             # closure
  665|             closure_status = {
  666|                 "code_status": clo.get("closure_status") or (clo.get("closure") or {}).get("code_status"),
  667|                 "doc_alignment": (clo.get("closure") or {}).get("doc_alignment"),
  668|                 "ontology": (clo.get("closure") or {}).get("ontology"),
  669|                 "artifact_flags": (clo.get("closure") or {}).get("artifact_flags") or [],
  670|                 "issues": (clo.get("closure") or {}).get("issues") or [],
  671|             }
  672| 
  673|             # test REFERENCES — textual \b-name\b hits in tests/, NOT behavioral coverage
  674|             test_hits = tests_by.get(name) or []
  675| 
  676|             row = {
  677|                 "FEATURE_ID": primary_id,
  678|                 "FEATURE_IDS_ALL": feature_ids or [primary_id],
  679|                 "NAME": name,
  680|                 "INDEX": i,
  681|                 "FORMULA": formula,
  682|                 "OHLCV_INPUTS": lin.get("source_ohlcv") or [],
  683|                 "ALIASES": sorted(a for a in aliases if a),
  684|                 "PRODUCERS": producers,
  685|                 "CONSUMERS": consumer_list,
  686|                 "CONFIG_KEYS": config_keys,
  687|                 "ACTIVE_VALUES": active_values,
  688|                 "OVERRIDE_PATHS": overrides,
  689|                 "PIT_STATUS": pit,
  690|                 # L2: does the ontology declare semantic states for this slot?
  691|                 "SEMANTIC_STATE": semantic_state_by.get(name) or {
  692|                     "stateful": False,
  693|                     "vector_bound": True,
  694|                     "vector_index": i,
  695|                     "states": {},
  696|                     "evidence_class": "PROVEN",
  697|                     "note": "continuous / no declared states"
  698|                     if semantic_state_meta.get("status") == "OK"
  699|                     else "encoder UNAVAILABLE — stateful status UNKNOWN, not False",
  700|                 },
  701|                 # L3: does any CRT state's `when:` clause NAME it? (≠ supplied to it)
  702|                 "RESOLVER_BINDING": resolver_by.get(name) or {
  703|                     "required_when": False if resolver_meta.get("status") == "OK" else None,
  704|                     "waived": False if resolver_meta.get("status") == "OK" else None,
  705|                     "in_supply_set": True,
  706|                     "evidence_class": "PROVEN",
  707|                     "note": None
  708|                     if resolver_meta.get("status") == "OK"
  709|                     else "resolver UNAVAILABLE — consumption UNKNOWN, not False",
  710|                 },
  711|                 "REACHABILITY": reach,
  712|                 # textual occurrences of the name in tests/ — evidence_class TEXT_REFERENCE;
  713|                 # a hit does NOT mean the feature's behavior is tested.
  714|                 "TEST_REFERENCE_HITS": test_hits,
  715|                 "CLOSURE_STATUS": closure_status,
  716|                 "IDENTITIES": [
  717|                     {
  718|                         "feature_id": x.get("feature_id"),
  719|                         "canonical_name": x.get("canonical_name"),
  720|                         "status": x.get("status"),
  721|                         "temporal_semantics": x.get("temporal_semantics"),
  722|                         "legacy_names": x.get("legacy_names"),
  723|                     }
  724|                     for x in identities
  725|                 ],
  726|                 "MODEL_EXPOSURE": {
  727|                     "rr_dim_active": i not in zero_idx if rr_model else None,
  728|                     "rr_pit_status": rr_prov.get("pit_status"),
  729|                     "zone_weight_mass": zone_mass[i] if i < len(zone_mass) else None,
  730|                     "zone_pit_status": zone_prov.get("pit_status"),
  731|                 },
  732|             }
  733|             idx.rows[name] = row
  734|             idx.by_feature_id[primary_id] = name
  735|             for fid in feature_ids:
  736|                 idx.by_feature_id[fid] = name
  737|             for a in aliases:
  738|                 _collect_alias(a, name)
  739|             _collect_alias(primary_id, name)
  740| 
  741|         # identity-only names that aren't vector members (e.g. swing_high_centered_batch).
  742|         # An identity whose feature_id is ALREADY bound to a vector member does NOT get a
  743|         # shadow row (that would duplicate the same identity under two names) — its
  744|         # canonical_name becomes an alias to the vector row instead.
  745|         for ident in identity.get("identities") or []:
  746|             cn = ident.get("canonical_name")
  747|             fid = ident.get("feature_id")
  748|             if not cn or cn in idx.rows:
  749|                 continue
  750|             if fid and fid in idx.by_feature_id:
  751|                 _collect_alias(cn, idx.by_feature_id[fid])
  752|                 continue
  753|             if fid:
  754|                 idx.by_feature_id[fid] = cn
  755|             # lightweight shadow row (first-class resolvable; not a vector member)
  756|             if cn not in idx.rows:
  757|                     idx.rows[cn] = {
  758|                         "FEATURE_ID": ident["feature_id"],
  759|                         "FEATURE_IDS_ALL": [ident["feature_id"]],
  760|                         "NAME": cn,
  761|                         "INDEX": None,
  762|                         "FORMULA": {
  763|                             "formula_id": ident.get("formula_id"),
  764|                             "formula": ident.get("formula_definition"),
  765|                             "formula_version": ident.get("formula_version"),
  766|                             "implementation_authority": ident.get("implementation_authority"),
  767|                         },
  768|                         "OHLCV_INPUTS": [],
  769|                         "ALIASES": list(ident.get("legacy_names") or []),
  770|                         "PRODUCERS": {"impl_refs": [ident.get("implementation_authority")], "write_sites": []},
  771|                         "CONSUMERS": [{"consumer": c, "active": None} for c in (ident.get("consumer_bindings") or [])],
  772|                         "CONFIG_KEYS": [],
  773|                         "ACTIVE_VALUES": [],
  774|                         "OVERRIDE_PATHS": [],
  775|                         "PIT_STATUS": {"pit_class": ident.get("temporal_semantics"), "note": "identity-registry only (not vector member)"},
  776|                         "SEMANTIC_STATE": semantic_state_by.get(cn) or {
  777|                             "stateful": False, "vector_bound": False, "vector_index": None,
  778|                             "states": {}, "evidence_class": "PROVEN",
  779|                             "note": "identity-registry only; no declared states",
  780|                         },
  781|                         "RESOLVER_BINDING": resolver_by.get(cn) or {
  782|                             "required_when": False, "waived": False, "in_supply_set": False,
  783|                             "evidence_class": "PROVEN",
  784|                             "note": "identity-registry only; not in the resolver supply set",
  785|                         },
  786|                         "REACHABILITY": {"in_canonical_vector": False},
  787|                         "TEST_REFERENCE_HITS": _scan_tests(root, [cn]).get(cn) or [],
  788|                         "CLOSURE_STATUS": {"code_status": "IDENTITY_ONLY_NOT_VECTOR"},
  789|                         "IDENTITIES": [ident],
  790|                         "MODEL_EXPOSURE": {},
  791|                         "_vector_member": False,
  792|                     }
  793| 
  794|         for n in CANONICAL_FEATURES:
  795|             idx.rows[n]["_vector_member"] = True
  796| 
  797|         # ── materialize aliases: 1 target → by_alias · >1 → AMBIGUOUS (fail closed) ──
  798|         # Row names are the primary key domain and always resolve to themselves; an
  799|         # alias that equals a row name but points elsewhere is EXPOSED as shadowing.
  800|         alias_name_shadowing: dict[str, list[str]] = {}
  801|         for a, targets in alias_targets.items():
  802|             t = sorted(x for x in targets if x and x in idx.rows)
  803|             if not t:
  804|                 continue
  805|             if a in idx.rows:
  806|                 others = [x for x in t if x != a]
  807|                 if others:
  808|                     alias_name_shadowing[a] = others
  809|                 continue  # name precedence: never override a row key
  810|             if len(t) == 1:
  811|                 idx.by_alias[a] = t[0]
  812|             else:
  813|                 idx.by_alias_ambiguous[a] = t
  814|         idx.meta["ontology_alias_collisions"] = ontology_alias_collisions
  815|         idx.meta["alias_name_shadowing"] = alias_name_shadowing
  816|         idx.meta["ambiguous_aliases"] = dict(idx.by_alias_ambiguous)
  817| 
  818|         return idx
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.feature_surface_query:_print_feature  scripts/governance/feature_surface_query.py:973  `def _print_feature(row: dict, *, fields: list[str] | None = None) -> None:`
- scripts.governance.feature_surface_query:_semantic_states  scripts/governance/feature_surface_query.py:156  `def _semantic_states(root: Path) -> tuple[dict[str, dict], dict]:`  - L2 state declarations per feature, read from `FeatureStateEncoder`.
- scripts.governance.feature_surface_query:_resolver_binding  scripts/governance/feature_surface_query.py:202  `def _resolver_binding(root: Path) -> tuple[dict[str, dict], dict]:`  - Which features the CRT resolver actually NAMES in a `when:` clause.
- scripts.governance.feature_surface_query:_cfg_key_matches  scripts/governance/feature_surface_query.py:890  `def _cfg_key_matches(feature: str, key: str | None) -> bool:`  - Token-segment match: the feature's full segment sequence must appear as a
- scripts.governance.feature_surface_query:_scan_tests  scripts/governance/feature_surface_query.py:967  `def _scan_tests(root: Path, names: Iterable[str]) -> dict:`
- scripts.governance.feature_surface_query:_load_active_config_values  scripts/governance/feature_surface_query.py:927  `def _load_active_config_values(root: Path) -> dict:`
- scripts.governance.feature_surface_query:_dig  scripts/governance/feature_surface_query.py:912  `def _dig(cfg: dict, section: str, key: str) -> Any:`
- scripts.governance.feature_surface_query:_dep_has  scripts/governance/feature_surface_query.py:903  `def _dep_has(dep: dict, name: str) -> bool:`
TRIVIAL (omitted, <= 4 lines): _latest_closure, _jload, _yload

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], ?.summary[12], cls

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


============================== PACKET D-0299 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0299 (tier D) - root scripts.governance.framework_gap_audit:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_audit -> _level_table
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.framework_gap_audit:main  (scripts/governance/framework_gap_audit.py:97-103)
   97| def main() -> int:
   98|     reg = FrameworkRegistry()
   99|     reg.load(REGISTRY)
  100|     OUT.parent.mkdir(parents=True, exist_ok=True)
  101|     OUT.write_text(build_audit(reg), encoding="utf-8")
  102|     print(f"wrote {OUT.relative_to(_ROOT)}")
  103|     return 0

### scripts.governance.framework_gap_audit:build_audit  (scripts/governance/framework_gap_audit.py:80-94)
   80| def build_audit(reg: FrameworkRegistry) -> str:
   81|     out = ["# Framework Gap Audit", "",
   82|            "> Auto-generated by `scripts/governance/framework_gap_audit.py` from "
   83|            "`data/framework_registry.jsonl`. Status is code-verified; do not hand-edit.", "",
   84|            _RETRACTED, ""]
   85|     for lvl in range(0, 7):
   86|         out += _level_table(reg, lvl)
   87|     out += ["## Prioritized action list", "",
   88|             "> Acting on any row is a SEPARATE, evidence-gated decision (CLAUDE.md §6.5 Authority "
   89|             "Ladder) — the registry surfaces gaps, it grants no authority to change behavior.", "",
   90|             "| Priority | Gap | Effort | Impact |", "|---|---|---|---|"]
   91|     for pri, gap, effort, impact in _PRIORITIES:
   92|         out.append(f"| {pri} | {gap} | {effort} | {impact} |")
   93|     out.append("")
   94|     return "\n".join(out) + "\n"

### scripts.governance.framework_gap_audit:_level_table  (scripts/governance/framework_gap_audit.py:62-77)
   62| def _level_table(reg: FrameworkRegistry, lvl: int) -> list[str]:
   63|     lines = [f"## Level {lvl}: {_LEVEL_NAMES[lvl]}", "",
   64|              "| Component | Status | Code evidence | Gap |", "|---|---|---|---|"]
   65|     recs = reg.filter(level=lvl)
   66|     # intents are meta — surface them at L0 for governance visibility
   67|     if lvl == 0:
   68|         recs = recs + [r for r in reg.records if r["type"] == "intent" and r not in recs]
   69|     for r in sorted(recs, key=lambda x: x["id"]):
   70|         ev = r["evidence"][0]["path"] if r.get("evidence") else "—"
   71|         gap = "OK" if r["status"] == "extant" and not r.get("notes") else (r.get("notes") or r["status"])
   72|         gap = gap.replace("\n", " ")
   73|         lines.append(f"| {r['id']} {r['name']} | {r['status']} | `{ev}` | {gap} |")
   74|     if lvl == 1:
   75|         for d in _ABSENT_DOMAINS:
   76|             lines.append(f"| {d} | absent | — | Not supported — no registry record |")
   77|     return lines + [""]
STUBS (callees outside this flow - signature + first docstring line only)
- governance.framework_registry:FrameworkRegistry.__init__  src/governance/framework_registry.py:102  `def __init__(self, path: "Path | str | None" = None) -> None:`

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


============================== PACKET D-0300 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0300 (tier D) - root scripts.governance.framework_registry_report:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_report -> _summary_matrix -> _gap_analysis -> _orphan_report -> _finding_coverage -> _evidence_health -> _tree
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.framework_registry_report:main  (scripts/governance/framework_registry_report.py:127-133)
  127| def main() -> int:
  128|     reg = FrameworkRegistry()
  129|     reg.load(REGISTRY)
  130|     OUT.parent.mkdir(parents=True, exist_ok=True)
  131|     OUT.write_text(build_report(reg), encoding="utf-8")
  132|     print(f"wrote {OUT.relative_to(_ROOT)}")
  133|     return 0

### scripts.governance.framework_registry_report:build_report  (scripts/governance/framework_registry_report.py:114-124)
  114| def build_report(reg: FrameworkRegistry) -> str:
  115|     out = ["# Framework Registry Report", "",
  116|            "> Auto-generated by `scripts/governance/framework_registry_report.py` from "
  117|            "`data/framework_registry.jsonl`. Deterministic — do not hand-edit; re-run the generator.", ""]
  118|     out += _summary_matrix(reg)
  119|     out += _gap_analysis(reg)
  120|     out += _orphan_report(reg)
  121|     out += _finding_coverage(reg)
  122|     out += _evidence_health(reg)
  123|     out += _tree(reg)
  124|     return "\n".join(out) + "\n"

### scripts.governance.framework_registry_report:_summary_matrix  (scripts/governance/framework_registry_report.py:30-41)
   30| def _summary_matrix(reg: FrameworkRegistry) -> list[str]:
   31|     lines = ["## 1. Summary — count per level × status", "",
   32|              "| Level | " + " | ".join(_STATUSES) + " | total |",
   33|              "|---|" + "---|" * (len(_STATUSES) + 1)]
   34|     for lvl in range(0, 7):
   35|         recs = reg.filter(level=lvl)
   36|         cells = [str(sum(1 for r in recs if r["status"] == s)) for s in _STATUSES]
   37|         lines.append(f"| {lvl} {_LEVEL_NAMES[lvl]} | " + " | ".join(cells) + f" | {len(recs)} |")
   38|     lines.append(f"| **all** | " + " | ".join(
   39|         str(sum(1 for r in reg.records if r["status"] == s)) for s in _STATUSES
   40|     ) + f" | **{len(reg.records)}** |")
   41|     return lines + [""]

### scripts.governance.framework_registry_report:_gap_analysis  (scripts/governance/framework_registry_report.py:44-55)
   44| def _gap_analysis(reg: FrameworkRegistry) -> list[str]:
   45|     lines = ["## 2. Gap analysis — empty or non-extant levels", ""]
   46|     for lvl in range(0, 7):
   47|         recs = reg.filter(level=lvl)
   48|         if not recs:
   49|             lines.append(f"- **L{lvl} {_LEVEL_NAMES[lvl]}**: EMPTY — no registered component.")
   50|             continue
   51|         non_extant = [r for r in recs if r["status"] != "extant"]
   52|         if non_extant:
   53|             tag = ", ".join(f"{r['id']}({r['status']})" for r in non_extant)
   54|             lines.append(f"- **L{lvl} {_LEVEL_NAMES[lvl]}**: {len(non_extant)}/{len(recs)} not extant — {tag}")
   55|     return lines + [""]

### scripts.governance.framework_registry_report:_orphan_report  (scripts/governance/framework_registry_report.py:58-66)
   58| def _orphan_report(reg: FrameworkRegistry) -> list[str]:
   59|     lines = ["## 3. Structural orphans (no parent and no children)", "",
   60|              "> Distinct from `status: orphaned` (runtime wiring). These are disconnected tree nodes.", ""]
   61|     orphans = reg.get_orphaned()
   62|     if not orphans:
   63|         lines.append("- none")
   64|     for r in orphans:
   65|         lines.append(f"- {r['id']} · {r['name']} (L{r['level']} {r['type']}, status={r['status']})")
   66|     return lines + [""]

### scripts.governance.framework_registry_report:_finding_coverage  (scripts/governance/framework_registry_report.py:69-81)
   69| def _finding_coverage(reg: FrameworkRegistry) -> list[str]:
   70|     lines = ["## 4. Finding coverage", ""]
   71|     linked: dict[str, list[str]] = {}
   72|     for r in reg.records:
   73|         for fid in r.get("findings") or []:
   74|             linked.setdefault(fid, []).append(r["id"])
   75|     all_findings = valid_finding_ids()
   76|     unlinked = sorted(all_findings - set(linked))
   77|     lines.append(f"- findings linked to ≥1 component: **{len(linked)}** / {len(all_findings)} total")
   78|     for fid in sorted(linked):
   79|         lines.append(f"  - {fid} → {', '.join(sorted(linked[fid]))}")
   80|     lines.append(f"- findings with **no** linked component ({len(unlinked)}): {', '.join(unlinked) or '—'}")
   81|     return lines + [""]

### scripts.governance.framework_registry_report:_evidence_health  (scripts/governance/framework_registry_report.py:84-96)
   84| def _evidence_health(reg: FrameworkRegistry) -> list[str]:
   85|     errs = reg.validate_evidence()
   86|     total = sum(len(r.get("evidence") or []) for r in reg.records)
   87|     lines = ["## 5. Evidence health", "",
   88|              f"- evidence entries: **{total}**, broken: **{len(errs)}**"]
   89|     for e in errs:
   90|         lines.append(f"  - {e}")
   91|     find_errs = reg.validate_findings()
   92|     link_errs = reg.validate_links()
   93|     lines.append(f"- finding-link errors: **{len(find_errs)}**, dangling parent/child: **{len(link_errs)}**")
   94|     for e in find_errs + link_errs:
   95|         lines.append(f"  - {e}")
   96|     return lines + [""]

### scripts.governance.framework_registry_report:_tree  (scripts/governance/framework_registry_report.py:99-111)
   99| def _tree(reg: FrameworkRegistry) -> list[str]:
  100|     lines = ["## 6. Hierarchy", "", "```"]
  101| 
  102|     def walk(node: dict, depth: int) -> None:
  103|         lines.append("  " * depth + f"{node.get('id')} · {node.get('name', '?')} ({node.get('status', '?')})")
  104|         for k in node.get("children", []):
  105|             walk(k, depth + 1)
  106| 
  107|     roots = sorted((r for r in reg.records if not r.get("parent")), key=lambda r: r["id"])
  108|     for root in roots:
  109|         walk(reg.get_tree(root["id"]), 0)
  110|     lines.append("```")
  111|     return lines + [""]
STUBS (callees outside this flow - signature + first docstring line only)
- governance.framework_registry:FrameworkRegistry.__init__  src/governance/framework_registry.py:102  `def __init__(self, path: "Path | str | None" = None) -> None:`
- governance.framework_registry:FrameworkRegistry.get_orphaned  src/governance/framework_registry.py:169  `def get_orphaned(self) -> list[dict]:`  - STRUCTURAL orphans: no parent AND no children (disconnected from the tree).
- governance.framework_registry:valid_finding_ids  src/governance/framework_registry.py:80  `def valid_finding_ids(findings_doc: "Path | str" = _FINDINGS_DOC) -> set[str]:`  - All F-NNN ids declared in the living findings doc (terminal included; existence only).
- governance.framework_registry:FrameworkRegistry.validate_links  src/governance/framework_registry.py:244  `def validate_links(self) -> list[ValidationError]:`  - No dangling parent / children ids.
- governance.framework_registry:FrameworkRegistry.get_tree  src/governance/framework_registry.py:148  `def get_tree(self, root_id: str) -> dict:`  - Recursively build a parent→children nested tree (cycle-safe).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.validate_evidence[2], ?.validate_findings[2], walk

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


============================== PACKET D-0301 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0301 (tier D) - root scripts.governance.identity_chain_check:_main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.identity_chain_check:_main  (scripts/governance/identity_chain_check.py:45-89)
   45| def _main(argv: list[str] | None = None) -> int:
   46|     ap = argparse.ArgumentParser(
   47|         prog="identity_chain_check",
   48|         description="9-invariant closed identity chain checker (report-only).",
   49|     )
   50|     ap.add_argument("--telemetry", help="path to {instrument}_crt_telemetry.jsonl")
   51|     ap.add_argument("--trades", help="path to {instrument}_trades.csv")
   52|     ap.add_argument("--layer-trace", help="path to {instrument}_layer_trace.jsonl")
   53|     ap.add_argument("--labels", help="path to research oracle labels.csv")
   54|     ap.add_argument("--bar-identity", help="path to {instrument}_bar_identity.jsonl (bridge)")
   55|     ap.add_argument("--run-manifest", help="path to the per-run run_manifest.json (F-101 layer_trace_id pointer)")
   56|     ap.add_argument("--corpus-sha256", default=None, help="optional corpus hash to bind labels to")
   57|     ap.add_argument(
   58|         "--require-all", action="store_true",
   59|         help="treat every SKIP as a violation (only a run with all 5 inputs can pass)",
   60|     )
   61|     args = ap.parse_args(argv)
   62| 
   63|     ok, outcomes = check_run(
   64|         telemetry_path=args.telemetry,
   65|         trades_path=args.trades,
   66|         layer_trace_path=args.layer_trace,
   67|         labels_path=args.labels,
   68|         bar_identity_path=args.bar_identity,
   69|         run_manifest_path=args.run_manifest,
   70|         corpus_sha256=args.corpus_sha256,
   71|         require_all=args.require_all,
   72|     )
   73|     print(f"{'INV':<4} {'NAME':<{_WIDTH}} STATUS  DETAIL")
   74|     for o in outcomes:
   75|         print(f"{o.invariant:<4} {o.name:<{_WIDTH}} {o.status:<7} {o.detail}")
   76|     n_fail = sum(1 for o in outcomes if o.status == FAIL)
   77|     n_skip = sum(1 for o in outcomes if o.status == SKIP)
   78|     n_total = len(outcomes)
   79|     verdict = "CLOSED" if ok else "VIOLATED"
   80|     if n_skip and ok:
   81|         # require_all is False here (a require_all run with any skip is never `ok`) —
   82|         # disclose partial coverage so CLOSED is never misread as "7/7 verified".
   83|         detail = f"PARTIAL - {n_skip} of {n_total} skipped, not verified"
   84|     elif n_fail == 0 and n_skip == 0:
   85|         detail = f"{n_total}/{n_total} verified"
   86|     else:
   87|         detail = f"{n_fail} fail, {n_skip} skip of {n_total} invariants"
   88|     print(f"\nidentity chain: {verdict} ({detail})")
   89|     return 0 if ok else 1
STUBS (callees outside this flow - signature + first docstring line only)
- governance.identity_chain:check_run  src/governance/identity_chain.py:617  `def check_run(`  - Run the seven invariants over the supplied stream files.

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


============================== PACKET D-0303 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0303 (tier D) - root scripts.governance.nav_reconcile:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _jsonable -> _read_infrastructure [i] -> _asset_lookups -> _resolve_asset_endpoint -> _read_ssot_inventory [i] -> _workbook_sheetnames [i] -> _preserve_sheet [i] -> _attach_confidence [i]
- Called from: scripts.governance.nav_reconcile:_compare_intent_xlsx, scripts.governance.nav_reconcile:_preserve_sheet_row, scripts.governance.nav_reconcile:_read_business, scripts.governance.nav_reconcile:_read_crt_constructors, scripts.governance.nav_reconcile:build_index

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.nav_reconcile:_read_infrastructure  (scripts/governance/nav_reconcile.py:374-431)
  374| def _read_infrastructure(path: Path) -> tuple[list[dict], list[dict], dict]:
  375|     """Read Infrastructure Inventory.xlsx (Assets + Relationships). Subsystem-level scope."""
  376|     version = _sha256_file(path) or "unknown"
  377|     assets: list[dict] = []
  378|     rels: list[dict] = []
  379|     meta = {"present": True, "file": path.name, "sha256": version, "assets": 0,
  380|             "relationships": 0,
  381|             "scope": "subsystem-level (Location is a directory, not a file census)"}
  382|     asheet = _first_present_sheet(path, ("Assets", "Subsystems", "Sheet1"))
  383|     if asheet:
  384|         n = 0
  385|         for r in _iter_sheet(path, asheet):
  386|             n += 1
  387|             aid = r.get("ID") or f"INV_{n}"
  388|             assets.append(_artifact(
  389|                 artifact_id="NAV-SUBSYS:" + str(aid), artifact_type="subsystem",
  390|                 original_path=_norm_posix(r.get("Location")),
  391|                 source_inventory=SRC_INFRA, source_version=version,
  392|                 declared_intent=r.get("Purpose"), authority_role=r.get("Authority"),
  393|                 lifecycle_observed=r.get("Status"),
  394|                 intent_confidence="declared" if r.get("Purpose") else "intent_unstated",
  395|                 classification_basis="subsystem inventory purpose",
  396|                 provenance={"asset_id": _jsonable(aid), "name": _jsonable(r.get("Name")),
  397|                             "location_is_directory": True, "inputs": _jsonable(r.get("Inputs")),
  398|                             "outputs": _jsonable(r.get("Outputs")),
  399|                             "dependencies": _jsonable(r.get("Dependencies")),
  400|                             "used_by": _jsonable(r.get("Used By")),
  401|                             "evidence": _jsonable(r.get("Evidence")),
  402|                             "architecture_layer": _jsonable(r.get("Architecture Layer")),
  403|                             "confidence": _jsonable(r.get("Confidence"))}))
  404|         meta["assets"] = n
  405|     by_id, by_name, by_composed = _asset_lookups(assets)
  406|     rsheet = _first_present_sheet(path, ("Relationships", "Dependencies", "Sheet2"))
  407|     if rsheet:
  408|         m = 0
  409|         for r in _iter_sheet(path, rsheet):
  410|             m += 1
  411|             verb = _row_get(r, "Relationship", "Type")
  412|             src_raw = _row_get(r, "Source")
  413|             tgt_raw = _row_get(r, "Target")
  414|             src_id, src_how = _resolve_asset_endpoint(src_raw, by_id, by_name, by_composed)
  415|             tgt_id, tgt_how = _resolve_asset_endpoint(tgt_raw, by_id, by_name, by_composed)
  416|             both = src_id is not None and tgt_id is not None
  417|             rels.append({
  418|                 "source": src_id, "target": tgt_id,
  419|                 "source_raw": _jsonable(src_raw), "target_raw": _jsonable(tgt_raw),
  420|                 "relationship_type": str(verb).strip() if verb else "unknown",
  421|                 "evidence": _jsonable(_row_get(r, "Evidence"))
  422|                 or "Infrastructure Inventory Relationships sheet",
  423|                 "confidence": "mechanically_observed",
  424|                 "endpoint_resolution": "exact" if both else "unresolved",
  425|                 "source_resolution": src_how, "target_resolution": tgt_how,
  426|                 "source_inventory": SRC_INFRA,
  427|             })
  428|         meta["relationships"] = m
  429|         meta["relationships_endpoints_exact"] = sum(
  430|             1 for rel in rels if rel.get("endpoint_resolution") == "exact")
  431|     return assets, rels, meta

### scripts.governance.nav_reconcile:_asset_lookups  (scripts/governance/nav_reconcile.py:340-355)
  340| def _asset_lookups(assets: list[dict]) -> tuple[dict, dict, dict]:
  341|     """Exact endpoint keys only: asset id, asset name, and '{id} {name}'."""
  342|     by_id: dict[str, str] = {}
  343|     by_name: dict[str, str] = {}
  344|     by_composed: dict[str, str] = {}
  345|     for art in assets:
  346|         prov = art.get("provenance") or {}
  347|         aid = prov.get("asset_id")
  348|         name = prov.get("name")
  349|         if aid:
  350|             by_id[str(aid)] = art["artifact_id"]
  351|         if name:
  352|             by_name[str(name)] = art["artifact_id"]
  353|         if aid and name:
  354|             by_composed["%s %s" % (aid, name)] = art["artifact_id"]
  355|     return by_id, by_name, by_composed

### scripts.governance.nav_reconcile:_resolve_asset_endpoint  (scripts/governance/nav_reconcile.py:358-371)
  358| def _resolve_asset_endpoint(raw: Any, by_id: dict, by_name: dict, by_composed: dict) -> tuple[str | None, str]:
  359|     """Resolve a relationship endpoint only on exact key equality."""
  360|     if raw is None:
  361|         return None, "missing"
  362|     text = str(raw).strip()
  363|     if not text or text in {"—", "-"}:
  364|         return None, "missing"
  365|     if text in by_id:
  366|         return by_id[text], "exact_id"
  367|     if text in by_name:
  368|         return by_name[text], "exact_name"
  369|     if text in by_composed:
  370|         return by_composed[text], "exact_id_name"
  371|     return None, "unresolved"

### scripts.governance.nav_reconcile:_read_ssot_inventory  (scripts/governance/nav_reconcile.py:434-465)
  434| def _read_ssot_inventory(ssot: Path | None) -> tuple[list[dict], dict]:
  435|     """Read an OPTIONAL Research SSOT framework inventory.jsonl (untracked prototype).
  436| 
  437|     Absent by default because researcharctitecuredocs/ is gitignored; only read when the user
  438|     passes --ssot-inventory explicitly.
  439|     """
  440|     if ssot is None:
  441|         return [], {"present": False,
  442|                     "note": "not supplied (researcharctitecuredocs is gitignored)"}
  443|     if not ssot.exists():
  444|         return [], {"present": False, "note": f"supplied path absent: {ssot}"}
  445|     version = _sha256_file(ssot) or "unknown"
  446|     arts: list[dict] = []
  447|     for line in ssot.read_text(encoding="utf-8").splitlines():
  448|         line = line.strip()
  449|         if not line:
  450|             continue
  451|         try:
  452|             rec = json.loads(line)
  453|         except Exception:
  454|             continue
  455|         p = _norm_posix(rec.get("path") or rec.get("id"))
  456|         if p is None:
  457|             continue
  458|         arts.append(_artifact(
  459|             artifact_id="NAV-SSOT:" + p, artifact_type="artifact", original_path=p,
  460|             source_inventory="research_ssot_framework", source_version=version,
  461|             declared_intent=rec.get("kind"), content_hash=rec.get("hash"),
  462|             intent_confidence="declared" if rec.get("kind") else "intent_unstated",
  463|             classification_basis="SSOT inventory record", provenance={"ssot": rec}))
  464|     return arts, {"present": True, "file": str(ssot), "sha256": version, "rows": len(arts),
  465|                   "note": "untracked prototype; supplied explicitly via --ssot-inventory"}

### scripts.governance.nav_reconcile:_workbook_sheetnames  (scripts/governance/nav_reconcile.py:483-490)
  483| def _workbook_sheetnames(path: Path) -> list[str]:
  484|     if openpyxl is None or not path.exists():
  485|         return []
  486|     wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
  487|     try:
  488|         return list(wb.sheetnames)
  489|     finally:
  490|         wb.close()

### scripts.governance.nav_reconcile:_preserve_sheet  (scripts/governance/nav_reconcile.py:493-524)
  493| def _preserve_sheet(path: Path, sheet: str, source_inventory: str, version: str,
  494|                     id_prefix: str) -> list[dict]:
  495|     """Keep every data row. Domain type stays unknown until a person confirms it."""
  496|     arts: list[dict] = []
  497|     for n, row in enumerate(_iter_sheet(path, sheet), start=1):
  498|         raw_path = None
  499|         for key in _PATH_KEYS:
  500|             raw_path = _norm_posix(_row_get(row, key))
  501|             if raw_path:
  502|                 break
  503|         declared = None
  504|         for key in _INTENT_KEYS:
  505|             declared = _row_get(row, key)
  506|             if _intent_confidence(declared) == "declared":
  507|                 break
  508|             declared = None
  509|         prov = {k: _jsonable(v) for k, v in row.items() if k}
  510|         prov["sheet"] = sheet
  511|         prov["workbook"] = path.name
  512|         arts.append(_artifact(
  513|             artifact_id="%s:%s:%d" % (id_prefix, sheet, n),
  514|             artifact_type="unknown",
  515|             original_path=raw_path,
  516|             source_inventory=source_inventory,
  517|             source_version=version,
  518|             declared_intent=declared,
  519|             intent_confidence=_intent_confidence(declared),
  520|             classification_basis="row preserved from %s/%s; domain type not confirmed" % (path.name, sheet),
  521|             lifecycle_observed=_jsonable(_row_get(row, "Status", "Freshness")),
  522|             provenance=prov,
  523|         ))
  524|     return arts

### scripts.governance.nav_reconcile:_attach_confidence  (scripts/governance/nav_reconcile.py:527-552)
  527| def _attach_confidence(path: Path, assets: list[dict]) -> tuple[list[dict], dict]:
  528|     """Join the Confidence sheet only on exact id, name, or '{id} {name}'."""
  529|     unmatched: list[dict] = []
  530|     meta = {"sheet": None, "rows": 0, "exact_matched": 0, "unmatched": 0}
  531|     sheet = _first_present_sheet(path, ("Confidence",))
  532|     if sheet is None:
  533|         return unmatched, meta
  534|     meta["sheet"] = sheet
  535|     by_id, by_name, by_composed = _asset_lookups(assets)
  536|     by_art = {a["artifact_id"]: a for a in assets}
  537|     version = _sha256_file(path) or "unknown"
  538|     n = 0
  539|     for row in _iter_sheet(path, sheet):
  540|         n += 1
  541|         key = str(_row_get(row, "Asset") or "").strip()
  542|         hit = by_id.get(key) or by_name.get(key) or by_composed.get(key)
  543|         if hit and hit in by_art:
  544|             meta["exact_matched"] += 1
  545|             by_art[hit]["provenance"]["confidence_sheet"] = _jsonable(_row_get(row, "Confidence"))
  546|             by_art[hit]["provenance"]["confidence_reason"] = _jsonable(_row_get(row, "Reason"))
  547|             by_art[hit]["provenance"]["confidence_match"] = key
  548|         else:
  549|             meta["unmatched"] += 1
  550|             unmatched.extend(_preserve_sheet_row(path, sheet, row, n, version))
  551|     meta["rows"] = n
  552|     return unmatched, meta
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.nav_reconcile:_sha256_file  scripts/governance/nav_reconcile.py:59  `def _sha256_file(path: Path) -> str | None:`
- scripts.governance.nav_reconcile:_first_present_sheet  scripts/governance/nav_reconcile.py:149  `def _first_present_sheet(path: Path, candidates: tuple[str, ...]) -> str | None:`  - Return the first sheet name among `candidates` present in the workbook.
- scripts.governance.nav_reconcile:_iter_sheet  scripts/governance/nav_reconcile.py:121  `def _iter_sheet(path: Path, sheet: str) -> Iterable[dict[str, Any]]:`  - Yield each data row of `sheet` as a header-keyed dict (header normalized).
- scripts.governance.nav_reconcile:_artifact  scripts/governance/nav_reconcile.py:211  `def _artifact(*, artifact_id: str, artifact_type: str, original_path: str | None,`  - Build one Artifact record (spec §9). All lifecycle_confirmed default to AWAITING_CONFIRMATION.
- scripts.governance.nav_reconcile:_norm_posix  scripts/governance/nav_reconcile.py:70  `def _norm_posix(p: Any) -> str | None:`  - Normalize a path to POSIX form; return None for empty/non-path values.
- scripts.governance.nav_reconcile:_row_get  scripts/governance/nav_reconcile.py:108  `def _row_get(row: dict, *names: str) -> Any:`  - Fetch a cell by exact header, then by case-insensitive header.
- scripts.governance.nav_reconcile:_intent_confidence  scripts/governance/nav_reconcile.py:99  `def _intent_confidence(declared: Any) -> str:`  - Declared only when the source cell has purpose text. Never default to declared.
- scripts.governance.nav_reconcile:_preserve_sheet_row  scripts/governance/nav_reconcile.py:555  `def _preserve_sheet_row(path: Path, sheet: str, row: dict, n: int, version: str) -> list[dict]:`  - One unmatched sheet row, same shape as `_preserve_sheet`.
TRIVIAL (omitted, <= 4 lines): _jsonable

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


============================== PACKET D-0304 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0304 (tier D) - root scripts.governance.nav_reconcile:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _preserve_sheet_row -> _read_crt_constructors [i] -> _compare_intent_xlsx [i] -> _referred_tokens [i] -> _write_jsonl [i] -> write_html [i]
- Called from: scripts.governance.nav_reconcile:_attach_confidence, scripts.governance.nav_reconcile:build_index

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.nav_reconcile:_preserve_sheet_row  (scripts/governance/nav_reconcile.py:555-571)
  555| def _preserve_sheet_row(path: Path, sheet: str, row: dict, n: int, version: str) -> list[dict]:
  556|     """One unmatched sheet row, same shape as `_preserve_sheet`."""
  557|     declared = _row_get(row, "Reason", "Notes")
  558|     prov = {k: _jsonable(v) for k, v in row.items() if k}
  559|     prov["sheet"] = sheet
  560|     prov["workbook"] = path.name
  561|     return [_artifact(
  562|         artifact_id="NAV-ROW:INFRA:%s:%d" % (sheet, n),
  563|         artifact_type="unknown",
  564|         original_path=None,
  565|         source_inventory=SRC_INFRA,
  566|         source_version=version,
  567|         declared_intent=declared if _intent_confidence(declared) == "declared" else None,
  568|         intent_confidence=_intent_confidence(declared),
  569|         classification_basis="Confidence row did not exact-match an asset id or name",
  570|         provenance=prov,
  571|     )]

### scripts.governance.nav_reconcile:_read_crt_constructors  (scripts/governance/nav_reconcile.py:574-599)
  574| def _read_crt_constructors(path: Path) -> tuple[list[dict], dict]:
  575|     """CRT Constructors rows are path records. They are not joined to other artifacts here."""
  576|     meta = {"sheet": None, "rows": 0}
  577|     sheet = _first_present_sheet(path, ("CRT Constructors",))
  578|     if sheet is None:
  579|         return [], meta
  580|     meta["sheet"] = sheet
  581|     version = _sha256_file(path) or "unknown"
  582|     arts: list[dict] = []
  583|     for n, row in enumerate(_iter_sheet(path, sheet), start=1):
  584|         raw = _norm_posix(_row_get(row, "Path"))
  585|         role = _row_get(row, "Role")
  586|         arts.append(_artifact(
  587|             artifact_id="NAV-CRTCTOR:" + (raw or "row_%d" % n),
  588|             artifact_type="code_module" if raw else "unknown",
  589|             original_path=raw,
  590|             source_inventory=SRC_INFRA,
  591|             source_version=version,
  592|             declared_intent=role if _intent_confidence(role) == "declared" else None,
  593|             authority_role=_row_get(row, "CRT Constructor Architecture"),
  594|             intent_confidence=_intent_confidence(role),
  595|             classification_basis="CRT Constructors Path cell",
  596|             provenance={k: _jsonable(v) for k, v in row.items() if k},
  597|         ))
  598|     meta["rows"] = len(arts)
  599|     return arts, meta

### scripts.governance.nav_reconcile:_compare_intent_xlsx  (scripts/governance/nav_reconcile.py:616-660)
  616| def _compare_intent_xlsx(root: Path, intent: list[dict]) -> tuple[list[dict], dict]:
  617|     """The xlsx is a second snapshot. Equal path sets are not indexed twice."""
  618|     path = root / "docs" / "research" / "RESEARCH_SCRIPTS_INTENT_TRACKER.xlsx"
  619|     meta: dict[str, Any] = {"present": path.exists(), "path": str(path)}
  620|     if not path.exists():
  621|         meta["note"] = "xlsx snapshot absent"
  622|         return [], meta
  623|     meta["sha256"] = _sha256_file(path)
  624|     xlsx_intent: dict[str, Any] = {}
  625|     sheet = _first_present_sheet(path, ("research_scripts", "Sheet1"))
  626|     meta["sheet"] = sheet
  627|     if sheet:
  628|         for row in _iter_sheet(path, sheet):
  629|             sp = _norm_posix(_row_get(row, "script_path"))
  630|             if sp:
  631|                 xlsx_intent[sp] = row.get("intent")
  632|     csv_intent = {a["original_path"]: a for a in intent if a.get("original_path")}
  633|     only_xlsx = sorted(set(xlsx_intent) - set(csv_intent))
  634|     only_csv = sorted(set(csv_intent) - set(xlsx_intent))
  635|     disagree = []
  636|     for sp, xintent in xlsx_intent.items():
  637|         art = csv_intent.get(sp)
  638|         if art is None:
  639|             continue
  640|         if (art.get("declared_intent") or None) != (xintent or None):
  641|             disagree.append(sp)
  642|             art["provenance"]["intent_xlsx"] = _jsonable(xintent)
  643|             art["provenance"]["intent_disagrees_with_xlsx"] = True
  644|     meta["rows"] = len(xlsx_intent)
  645|     meta["only_xlsx"] = len(only_xlsx)
  646|     meta["only_csv"] = len(only_csv)
  647|     meta["intent_text_disagreements"] = len(disagree)
  648|     meta["disagreement_paths"] = disagree[:20]
  649|     extras: list[dict] = []
  650|     version = meta.get("sha256") or "unknown"
  651|     for sp in only_xlsx:
  652|         extras.append(_artifact(
  653|             artifact_id="NAV-SCRIPTXLSX:" + sp, artifact_type="script", original_path=sp,
  654|             source_inventory="RESEARCH_SCRIPTS_INTENT_TRACKER.xlsx", source_version=version,
  655|             declared_intent=xlsx_intent.get(sp),
  656|             intent_confidence=_intent_confidence(xlsx_intent.get(sp)),
  657|             classification_basis="xlsx path absent from the csv snapshot",
  658|             provenance={"script_path": sp},
  659|         ))
  660|     return extras, meta

### scripts.governance.nav_reconcile:_referred_tokens  (scripts/governance/nav_reconcile.py:602-613)
  602| def _referred_tokens(cell: Any) -> list[str]:
  603|     if cell is None:
  604|         return []
  605|     text = str(cell).strip()
  606|     if text.casefold() in _NONE_REF:
  607|         return []
  608|     out: list[str] = []
  609|     for chunk in text.replace("\n", ";").split(";"):
  610|         tok = chunk.strip().strip(",")
  611|         if tok and tok.casefold() not in _NONE_REF:
  612|             out.append(tok)
  613|     return out

### scripts.governance.nav_reconcile:write_html  (scripts/governance/nav_reconcile.py:179-196)
  179| def write_html(out_dir: Path, artifacts: list[dict], relationships: list[dict],
  180|                reconciliation: dict) -> Path:
  181|     """Fill the tracked template. The page embeds the payload so file:// can open it.
  182| 
  183|     It is a view of the derived index. It does not write decisions back and it does
  184|     not reclassify an inferred candidate as a verified join.
  185|     """
  186|     template = _HTML_TEMPLATE.read_text(encoding="utf-8")
  187|     if template.count(_HTML_MARKER) != 1:
  188|         raise RuntimeError("navigator template must contain %s exactly once" % _HTML_MARKER)
  189|     blob = json.dumps(
  190|         {"artifacts": artifacts, "relationships": relationships, "reconciliation": reconciliation},
  191|         ensure_ascii=False, separators=(",", ":"))
  192|     blob = (blob.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
  193|             .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))
  194|     dest = out_dir / "index.html"
  195|     dest.write_text(template.replace(_HTML_MARKER, blob, 1), encoding="utf-8")
  196|     return dest
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.nav_reconcile:_row_get  scripts/governance/nav_reconcile.py:108  `def _row_get(row: dict, *names: str) -> Any:`  - Fetch a cell by exact header, then by case-insensitive header.
- scripts.governance.nav_reconcile:_jsonable  scripts/governance/nav_reconcile.py:92  `def _jsonable(v: Any) -> Any:`  - Make a cell safe for the derived JSON index. Datetimes become text.
- scripts.governance.nav_reconcile:_artifact  scripts/governance/nav_reconcile.py:211  `def _artifact(*, artifact_id: str, artifact_type: str, original_path: str | None,`  - Build one Artifact record (spec §9). All lifecycle_confirmed default to AWAITING_CONFIRMATION.
- scripts.governance.nav_reconcile:_intent_confidence  scripts/governance/nav_reconcile.py:99  `def _intent_confidence(declared: Any) -> str:`  - Declared only when the source cell has purpose text. Never default to declared.
- scripts.governance.nav_reconcile:_first_present_sheet  scripts/governance/nav_reconcile.py:149  `def _first_present_sheet(path: Path, candidates: tuple[str, ...]) -> str | None:`  - Return the first sheet name among `candidates` present in the workbook.
- scripts.governance.nav_reconcile:_sha256_file  scripts/governance/nav_reconcile.py:59  `def _sha256_file(path: Path) -> str | None:`
- scripts.governance.nav_reconcile:_iter_sheet  scripts/governance/nav_reconcile.py:121  `def _iter_sheet(path: Path, sheet: str) -> Iterable[dict[str, Any]]:`  - Yield each data row of `sheet` as a header-keyed dict (header normalized).
- scripts.governance.nav_reconcile:_norm_posix  scripts/governance/nav_reconcile.py:70  `def _norm_posix(p: Any) -> str | None:`  - Normalize a path to POSIX form; return None for empty/non-path values.
TRIVIAL (omitted, <= 4 lines): _write_jsonl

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

