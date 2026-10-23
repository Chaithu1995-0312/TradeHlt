EPIC-86 TIER D batch 01 (wave D1): 3 flows, ~1317 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0278#1/3 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0278#1/3 (tier D) - root scripts.governance.build_crt_architecture_adjudication_v1:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_json -> write -> _auth_md -> _whw_md -> _msip_md -> _options_eval -> _decision_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_crt_architecture_adjudication_v1:main  (scripts/governance/build_crt_architecture_adjudication_v1.py:47-765)  [WINDOW 47-396 of a 719-line function: names defined above line 47 are out of view - list them under Need to see, do not guess]
   47| def main() -> int:
   48|     from config_layer.state_topology import VALID_TRANSITIONS, CRTState
   49|     from features.feature_schema import CANONICAL_FEATURES, SCHEMA_HASH, FEATURE_ORDER_HASH
   50| 
   51|     vt = {
   52|         (k.name if hasattr(k, "name") else str(k)): sorted(
   53|             x.name if hasattr(x, "name") else str(x) for x in v
   54|         )
   55|         for k, v in dict(VALID_TRANSITIONS).items()
   56|     }
   57|     states = [s.name for s in CRTState]
   58| 
   59|     funnel = load_json("docs/governance/crt_xauusd_funnel_diagnostic-2026-07-14.json") or {}
   60|     fail = load_json("docs/governance/crt_fail_reason_diagnostic-2026-07-14.json") or {}
   61|     auth_in = load_json("docs/governance/CRT_INPUT_AUTHORITY_MATRIX_V1.json") or {}
   62|     cov = load_json("docs/governance/CRT_TRANSITION_COVERAGE_MATRIX_V1.json") or {}
   63|     freeze = load_json(
   64|         "docs/governance/xauusd_crt_baseline_trace/XAUUSD_CRT_BASELINE_TRACE_V1_FREEZE.json"
   65|     ) or {}
   66|     closure = load_json("docs/governance/closure_authority_index.json") or {}
   67|     state_graph = load_json("docs/governance/crt_executable_state_graph.json") or {}
   68| 
   69|     # ── 9-state graph with evidence ──
   70|     edges_measured = {
   71|         "RANGE->SWEEP": 3390,
   72|         "RANGE->SHADOW_PENDING": 43,
   73|         "SHADOW_PENDING->SWEEP": 43,
   74|         "SWEEP->DISPLACEMENT": 315,
   75|         "SWEEP->EXPANSION": 43,  # shadow resume
   76|         "DISPLACEMENT->EXPANSION": 17,
   77|         "EXPANSION->RETEST": 17,
   78|         "RETEST->EXECUTION": 5,
   79|         "EXECUTION->RESOLUTION": 1,
   80|         "RESOLUTION->RANGE": 1,  # post-resolution reset path
   81|         "EXPANSION->EXPIRED": 0,  # measured 0 TTL
   82|         "EXPIRED->RANGE": 0,
   83|     }
   84| 
   85|     edge_records = []
   86|     edge_meta = {
   87|         ("RANGE", "SWEEP"): {
   88|             "guard": "detect_sweep then try_range_to_sweep",
   89|             "market_inputs": ["high", "low", "close", "h_ref", "l_ref"],
   90|             "state_memory": ["active_range", "sweep_event"],
   91|             "config": [],
   92|             "event": "SWEEP / SWEEP_DETECTED",
   93|         },
   94|         ("RANGE", "SHADOW_PENDING"): {
   95|             "guard": "sweep matches pending_displacement_dir",
   96|             "market_inputs": ["high", "low", "close"],
   97|             "state_memory": ["pending_displacement_*", "sweep_event"],
   98|             "config": ["pending_displacement_ttl_candles"],
   99|             "event": "SHADOW_SWEEP_DETECTED",
  100|         },
  101|         ("SHADOW_PENDING", "SWEEP"): {
  102|             "guard": "try_shadow_pending_to_expansion hop1",
  103|             "market_inputs": [],
  104|             "state_memory": ["pending_displacement_candle"],
  105|             "config": [],
  106|             "event": "STATE_TRANSITION (governed double hop)",
  107|         },
  108|         ("SWEEP", "DISPLACEMENT"): {
  109|             "guard": "try_sweep_to_displacement (move/body/wick/age)",
  110|             "market_inputs": ["open", "close", "body_ratio", "wick_size", "atr"],
  111|             "state_memory": ["sweep_event", "atr"],
  112|             "config": [
  113|                 "atr_min_displacement",
  114|                 "body_ratio_min",
  115|                 "atr_multiplier_min",
  116|                 "max_sweep_age_candles",
  117|             ],
  118|             "event": "DISPLACEMENT_CONFIRMED",
  119|         },
  120|         ("SWEEP", "EXPANSION"): {
  121|             "guard": "shadow resume hop2 (skips disp strength)",
  122|             "market_inputs": [],
  123|             "state_memory": ["pending_displacement_candle"],
  124|             "config": [],
  125|             "event": "SHADOW_EXPANSION_CONFIRMED",
  126|         },
  127|         ("DISPLACEMENT", "EXPANSION"): {
  128|             "guard": "try_displacement_to_expansion",
  129|             "market_inputs": ["open", "close"],
  130|             "state_memory": ["displacement_candle", "direction", "atr"],
  131|             "config": ["expansion_atr_min_distance"],
  132|             "event": "EXPANSION_CONFIRMED",
  133|         },
  134|         ("EXPANSION", "RETEST"): {
  135|             "guard": "try_expansion_to_retest (depth floor/ceiling/disp strength)",
  136|             "market_inputs": ["close"],
  137|             "state_memory": ["active_range", "direction", "displacement_candle", "atr"],
  138|             "config": [
  139|                 "retest_depth_max",
  140|                 "retest_atr_depth_fraction",
  141|                 "retest_min_depth_atr_fraction",
  142|                 "max_displacement_strength",
  143|             ],
  144|             "event": "RETEST_CONFIRMED / BEGIN_SOFT_CONF",
  145|         },
  146|         ("EXPANSION", "EXPIRED"): {
  147|             "guard": "TTL max_expansion_age_candles/hours after retest fail",
  148|             "market_inputs": [],
  149|             "state_memory": ["_expansion_entry_idx", "_expansion_entry_ts"],
  150|             "config": ["max_expansion_age_candles", "max_expansion_age_hours"],
  151|             "event": "EXPANSION_EXPIRED",
  152|         },
  153|         ("EXPIRED", "RANGE"): {
  154|             "guard": "one-bar soft archive reset",
  155|             "market_inputs": [],
  156|             "state_memory": [],
  157|             "config": [],
  158|             "event": "EXPANSION_TTL_RESET",
  159|         },
  160|         ("RETEST", "EXECUTION"): {
  161|             "guard": "soft-conf approve + zone + session filters",
  162|             "market_inputs": ["close", "EMA state"],
  163|             "state_memory": ["cached_features", "risk_score", "retest_candle", "active_range"],
  164|             "config": ["tier_*", "conf_*", "allowed_sessions", "session_windows"],
  165|             "event": "TRADE_OPENED path / soft conf",
  166|         },
  167|         ("EXECUTION", "RESOLUTION"): {
  168|             "guard": "trade exit via executor",
  169|             "market_inputs": ["high", "low", "close"],
  170|             "state_memory": ["active_trade"],
  171|             "config": ["exit_model", "sl/tp mults"],
  172|             "event": "TRADE_*",
  173|         },
  174|         ("RESOLUTION", "RANGE"): {
  175|             "guard": "post-resolution / post-trade reset",
  176|             "market_inputs": [],
  177|             "state_memory": [],
  178|             "config": [],
  179|             "event": "RESET",
  180|         },
  181|     }
  182| 
  183|     for fr, tos in vt.items():
  184|         for to in tos:
  185|             key = f"{fr}->{to}"
  186|             meta = edge_meta.get((fr, to), {})
  187|             edge_records.append(
  188|                 {
  189|                     "from_state": fr,
  190|                     "to_state": to,
  191|                     "in_valid_transitions": True,
  192|                     "guard_function": meta.get("guard"),
  193|                     "market_inputs_read": meta.get("market_inputs", []),
  194|                     "state_memory_read": meta.get("state_memory", []),
  195|                     "config_values_read": meta.get("config", []),
  196|                     "output_event": meta.get("event"),
  197|                     "candidate_lifecycle_effect": "single _active_candidate advances/closes",
  198|                     "reset_behavior": "many edges force reset_to_range bypassing graph",
  199|                     "observed_xauusd_full_run_count": edges_measured.get(key),
  200|                     "observed": edges_measured.get(key, 0) is not None
  201|                     and edges_measured.get(key, 0) > 0
  202|                     if key in edges_measured
  203|                     else "UNKNOWN",
  204|                     "authority_source": "state_topology.VALID_TRANSITIONS + crt_engine_v2 + funnel diagnostic",
  205|                 }
  206|             )
  207| 
  208|     # force-reset edges (not in VALID_TRANSITIONS as free graph)
  209|     force_resets = {
  210|         "from_any_via_reset_to_range": {
  211|             "note": "reset_to_range bypasses VALID_TRANSITIONS",
  212|             "observed_reset_events": 10881,
  213|             "dominant_reason_class": "HTF",
  214|             "resets_from_SWEEP": 3075,
  215|             "resets_from_DISPLACEMENT": 298,
  216|             "resets_from_EXPANSION": 43,
  217|             "resets_from_RETEST": 12,
  218|             "resets_from_EXECUTION": 4,
  219|         }
  220|     }
  221| 
  222|     graph_doc = {
  223|         "_doc": "Executable 9-state CRT graph for adjudication V1",
  224|         "generated_at_utc": STAMP,
  225|         "states": states,
  226|         "valid_transitions": vt,
  227|         "edges": edge_records,
  228|         "force_reset_surface": force_resets,
  229|         "shadow_path": {
  230|             "sequence": ["RANGE", "SHADOW_PENDING", "SWEEP", "EXPANSION"],
  231|             "skips": "body_ratio/ATR displacement strength on shadow resume",
  232|             "measured_SWEEP_to_EXPANSION_shadow": 43,
  233|         },
  234|         "single_active_candidate": True,
  235|         "source": [
  236|             "src/config_layer/state_topology.py",
  237|             "src/config_layer/crt_engine_v2.py",
  238|             "docs/governance/crt_executable_state_graph.json",
  239|             "docs/governance/crt_xauusd_funnel_diagnostic-2026-07-14.json",
  240|         ],
  241|         "prior_state_graph_artifact": "docs/governance/crt_executable_state_graph.json",
  242|     }
  243|     write("CRT_9_STATE_EXECUTABLE_GRAPH_V1.json", graph_doc)
  244| 
  245|     # ── Input authority matrix (enriched schema) ──
  246|     inputs_enriched = []
  247|     for i, raw in enumerate(auth_in.get("inputs") or []):
  248|         name = raw.get("name") or f"input_{i}"
  249|         dup = raw.get("duplication_status") or ""
  250|         if "PARALLEL" in dup:
  251|             identity = "DUPLICATE_LOCAL_IMPLEMENTATION"
  252|         elif "NAME_SHARED" in dup:
  253|             identity = "APPROXIMATE"
  254|         elif "PRIVATE" in dup or "LEGITIMATE" in dup:
  255|             identity = "NO_CANONICAL_EQUIVALENT"
  256|         elif name in ("open", "high", "low", "close") or raw.get("in_canonical_38"):
  257|             identity = "EXACT" if name in CANONICAL_FEATURES else "TRANSFORM"
  258|         elif "NOT_CONSUMED" in dup:
  259|             identity = "EXACT"
  260|         else:
  261|             identity = "UNKNOWN"
  262| 
  263|         owner = raw.get("authority_owner_today") or "OTHER"
  264|         owner_map = {
  265|             "RAW_OHLC_STREAM": "FEATURE_PIPELINE",  # raw is market input; pipeline is bulk WHAT path
  266|             "CRT_CANDLE_PROPERTY": "CRT_ENGINE",
  267|             "CRT_LOCAL_ROLLING": "CRT_ENGINE",
  268|             "CRT_LOCAL_DERIVED": "CRT_ENGINE",
  269|             "CRT_LOCAL_EWM": "CRT_ENGINE",
  270|             "CRT_STATE_MACHINE_MEMORY": "CRT_STATE_MEMORY",
  271|             "CRT_CACHE + FORMULA_REGISTRY": "CRT_ENGINE",
  272|             "CRT_LOCAL + FORMULA_REGISTRY": "CRT_ENGINE",
  273|             "FEATUREPIPELINE + BACKTEST_JOURNAL": "BACKTEST_HARNESS",
  274|         }
  275|         auth_owner = owner_map.get(owner, owner if owner in {
  276|             "MARKET_ONTOLOGY", "FEATURE_PIPELINE", "CRT_ENGINE", "CRT_STATE_MEMORY",
  277|             "CRT_CONFIG", "BACKTEST_HARNESS", "ENGINE_RUNNER", "MODEL", "SESSION_POLICY", "OTHER"
  278|         } else "OTHER")
  279| 
  280|         mig = raw.get("migration_recommendation") or ""
  281|         if "KEEP_IN_CRT" in mig or "PRIVATE" in mig:
  282|             mig_rec = "KEEP_CRT_PRIVATE_STATE"
  283|         elif "PARITY" in mig or "BIND" in mig or "CANDIDATE_FOR_MSIP" in mig:
  284|             mig_rec = "BIND_TO_CANONICAL_FEATURE"
  285|         elif "MOVE" in mig or "MSIP" in mig:
  286|             mig_rec = "MOVE_TO_INTERPRETATION_LAYER"
  287|         elif "POLICY" in mig or "CONFIG" in owner:
  288|             mig_rec = "KEEP_POLICY_CONFIG"
  289|         elif "NOT_CLAIM" in mig:
  290|             mig_rec = "MOVE_TO_INTERPRETATION_LAYER"
  291|         else:
  292|             mig_rec = "OWNER_DECISION_REQUIRED"
  293| 
  294|         conf = "PROVEN" if raw.get("observed_in_baseline_v1") or raw.get("observed_in_transition_window") else "STRONG"
  295|         if identity == "UNKNOWN":
  296|             conf = "PARTIAL"
  297| 
  298|         inputs_enriched.append(
  299|             {
  300|                 "input_id": f"CRT-IN-{i+1:03d}",
  301|                 "runtime_name": name,
  302|                 "description": raw.get("source_location") or name,
  303|                 "read_locations": [raw.get("source_location")],
  304|                 "write_production_locations": [],
  305|                 "source_class": raw.get("runtime_source_class"),
  306|                 "formula_or_semantic": raw.get("source_location"),
  307|                 "formula_id": raw.get("formula_id"),
  308|                 "fm_id": raw.get("formula_id"),
  309|                 "canonical_feature_equivalent": raw.get("canonical_equivalent"),
  310|                 "identity_relationship": identity,
  311|                 "authority_owner": auth_owner,
  312|                 "temporal_semantics": "stateful" if raw.get("stateful") else "same_bar_or_stateless",
  313|                 "stateful_or_stateless": "STATEFUL" if raw.get("stateful") else "STATELESS",
  314|                 "instrument_specific": False,
  315|                 "configurable": bool(raw.get("config_dependency")),
  316|                 "current_consumer": "CRTEngine.process_candle / StateMachine.try_*",
  317|                 "required_future_owner": auth_owner if mig_rec.startswith("KEEP") else "MARKET_ONTOLOGY_OR_MSIP",
  318|                 "migration_recommendation": mig_rec,
  319|                 "evidence": [
  320|                     "docs/governance/CRT_INPUT_AUTHORITY_MATRIX_V1.json (prior)",
  321|                     "baseline/transition traces",
  322|                     "crt_engine_v2.py",
  323|                 ],
  324|                 "confidence": conf,
  325|                 "prior_fields": raw,
  326|             }
  327|         )
  328| 
  329|     # config keys as HOW inputs
  330|     for j, ck in enumerate(auth_in.get("config_keys") or []):
  331|         inputs_enriched.append(
  332|             {
  333|                 "input_id": f"CRT-CFG-{j+1:03d}",
  334|                 "runtime_name": ck.get("config_key"),
  335|                 "description": f"CRTConfig HOW: {ck.get('role')}",
  336|                 "read_locations": ck.get("guards"),
  337|                 "write_production_locations": ["configs/production/v2_multi_2026_04.json"],
  338|                 "source_class": "CONFIG_VALUE",
  339|                 "formula_or_semantic": ck.get("role"),
  340|                 "formula_id": None,
  341|                 "fm_id": None,
  342|                 "canonical_feature_equivalent": None,
  343|                 "identity_relationship": "NO_CANONICAL_EQUIVALENT",
  344|                 "authority_owner": "CRT_CONFIG",
  345|                 "temporal_semantics": "static_per_run",
  346|                 "stateful_or_stateless": "STATELESS",
  347|                 "instrument_specific": True,  # prod multi may carry instrument routing
  348|                 "configurable": True,
  349|                 "current_consumer": "CRTEngine",
  350|                 "required_future_owner": "CRT_CONFIG",
  351|                 "migration_recommendation": "KEEP_POLICY_CONFIG",
  352|                 "evidence": ["CRTConfig", "active prod config", "fail-reason diagnostic"],
  353|                 "confidence": "PROVEN",
  354|             }
  355|         )
  356| 
  357|     auth_matrix = {
  358|         "_doc": "CRT_INPUT_AUTHORITY_MATRIX_V1 (adjudication package copy, enriched schema)",
  359|         "generated_at_utc": STAMP,
  360|         "package": "crt_architecture_adjudication_v1",
  361|         "architectural_finding": auth_in.get("architectural_finding"),
  362|         "inputs": inputs_enriched,
  363|         "summary_counts": {
  364|             "n_inputs": len(inputs_enriched),
  365|             "keep_private": sum(1 for x in inputs_enriched if x["migration_recommendation"] == "KEEP_CRT_PRIVATE_STATE"),
  366|             "keep_policy": sum(1 for x in inputs_enriched if x["migration_recommendation"] == "KEEP_POLICY_CONFIG"),
  367|             "bind_canonical": sum(1 for x in inputs_enriched if x["migration_recommendation"] == "BIND_TO_CANONICAL_FEATURE"),
  368|             "move_interpretation": sum(1 for x in inputs_enriched if x["migration_recommendation"] == "MOVE_TO_INTERPRETATION_LAYER"),
  369|         },
  370|         "msip_implications": auth_in.get("msip_implications"),
  371|     }
  372|     write("CRT_INPUT_AUTHORITY_MATRIX_V1.json", auth_matrix)
  373|     write(
  374|         "CRT_INPUT_AUTHORITY_MATRIX_V1.md",
  375|         _auth_md(auth_matrix),
  376|     )
  377|     # also refresh governance root copies (enriched)
  378|     (ROOT / "docs/governance/CRT_INPUT_AUTHORITY_MATRIX_V1.json").write_text(
  379|         json.dumps(auth_matrix, indent=2) + "\n", encoding="utf-8"
  380|     )
  381|     (ROOT / "docs/governance/CRT_INPUT_AUTHORITY_MATRIX_V1.md").write_text(
  382|         _auth_md(auth_matrix), encoding="utf-8"
  383|     )
  384| 
  385|     # ── WHAT/HOW/WHO map ──
  386|     boundaries = [
  387|         {
  388|             "producer": "FeaturePipeline",
  389|             "produced_quantity": "CANONICAL_FEATURES[38]",
  390|             "authority_layer": "WHAT",
  391|             "consumer": "BacktestRunner journal @ TRADE_OPENED",
  392|             "consumer_role": "WHO (ledger/features attach)",
  393|             "actual_binding": "timestamp lookup into feature_vectors",
  394|             "expected_governed_binding": "canonical vector for models/research",
  395|             "status": "ALIGNED",
  396|             "architectural_consequence": "38-vector is real WHAT; not CRT transition surface",
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.build_crt_architecture_adjudication_v1:_evidence_md  scripts/governance/build_crt_architecture_adjudication_v1.py:999  `def _evidence_md(e: dict) -> str:`
- scripts.governance.build_crt_architecture_adjudication_v1:_problem_md  scripts/governance/build_crt_architecture_adjudication_v1.py:1044  `def _problem_md(d: dict) -> str:`
- scripts.governance.build_crt_architecture_adjudication_v1:_next_md  scripts/governance/build_crt_architecture_adjudication_v1.py:1060  `def _next_md(d: dict) -> str:`
- scripts.governance.build_crt_architecture_adjudication_v1:sha256_file  scripts/governance/build_crt_architecture_adjudication_v1.py:22  `def sha256_file(p: Path) -> str:`
TRIVIAL (omitted, <= 4 lines): load_json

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


============================== PACKET D-0278#2/3 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0278#2/3 (tier D) - root scripts.governance.build_crt_architecture_adjudication_v1:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_json -> write -> _auth_md -> _whw_md -> _msip_md -> _options_eval -> _decision_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_crt_architecture_adjudication_v1:main  (scripts/governance/build_crt_architecture_adjudication_v1.py:47-765)  [WINDOW 367-716 of a 719-line function: names defined above line 367 are out of view - list them under Need to see, do not guess]
   47| def main() -> int:
   48|     from config_layer.state_topology import VALID_TRANSITIONS, CRTState
   49|     from features.feature_schema import CANONICAL_FEATURES, SCHEMA_HASH, FEATURE_ORDER_HASH
   50| 
   51|     vt = {
   52|         (k.name if hasattr(k, "name") else str(k)): sorted(
   53|             x.name if hasattr(x, "name") else str(x) for x in v
  ...
  367|             "bind_canonical": sum(1 for x in inputs_enriched if x["migration_recommendation"] == "BIND_TO_CANONICAL_FEATURE"),
  368|             "move_interpretation": sum(1 for x in inputs_enriched if x["migration_recommendation"] == "MOVE_TO_INTERPRETATION_LAYER"),
  369|         },
  370|         "msip_implications": auth_in.get("msip_implications"),
  371|     }
  372|     write("CRT_INPUT_AUTHORITY_MATRIX_V1.json", auth_matrix)
  373|     write(
  374|         "CRT_INPUT_AUTHORITY_MATRIX_V1.md",
  375|         _auth_md(auth_matrix),
  376|     )
  377|     # also refresh governance root copies (enriched)
  378|     (ROOT / "docs/governance/CRT_INPUT_AUTHORITY_MATRIX_V1.json").write_text(
  379|         json.dumps(auth_matrix, indent=2) + "\n", encoding="utf-8"
  380|     )
  381|     (ROOT / "docs/governance/CRT_INPUT_AUTHORITY_MATRIX_V1.md").write_text(
  382|         _auth_md(auth_matrix), encoding="utf-8"
  383|     )
  384| 
  385|     # ── WHAT/HOW/WHO map ──
  386|     boundaries = [
  387|         {
  388|             "producer": "FeaturePipeline",
  389|             "produced_quantity": "CANONICAL_FEATURES[38]",
  390|             "authority_layer": "WHAT",
  391|             "consumer": "BacktestRunner journal @ TRADE_OPENED",
  392|             "consumer_role": "WHO (ledger/features attach)",
  393|             "actual_binding": "timestamp lookup into feature_vectors",
  394|             "expected_governed_binding": "canonical vector for models/research",
  395|             "status": "ALIGNED",
  396|             "architectural_consequence": "38-vector is real WHAT; not CRT transition surface",
  397|             "evidence": "backtest_v2.py TRADE_OPENED path; baseline path verification",
  398|         },
  399|         {
  400|             "producer": "FeaturePipeline",
  401|             "produced_quantity": "CANONICAL_FEATURES[38]",
  402|             "authority_layer": "WHAT",
  403|             "consumer": "CRTEngine.process_candle",
  404|             "consumer_role": "WHO (opportunity lifecycle)",
  405|             "actual_binding": "NONE for transition guards",
  406|             "expected_governed_binding": "often assumed full-vector consumer — FALSE",
  407|             "status": "MISSING_BINDING",
  408|             "architectural_consequence": "Split authority: continuous WHAT vs CRT-local math",
  409|             "evidence": "XAUUSD baseline trace; process_candle(candle, htf_id)",
  410|         },
  411|         {
  412|             "producer": "CRTEngine local (Candle props / ATR / EMA)",
  413|             "produced_quantity": "body_ratio, wick_size, atr, emas, move",
  414|             "authority_layer": "WHAT (market math) implemented inside WHO",
  415|             "consumer": "StateMachine.try_*",
  416|             "consumer_role": "WHO",
  417|             "actual_binding": "CRT-local recompute",
  418|             "expected_governed_binding": "ontology FM-010/002/041/043/044 where applicable",
  419|             "status": "DUPLICATED_AUTHORITY",
  420|             "architectural_consequence": "MARKET_MATH_LEAK_INTO_WHO; parity unproven vs pipeline",
  421|             "evidence": "crt_engine_v2 try_sweep_to_displacement; CRT_INPUT_AUTHORITY_MATRIX",
  422|         },
  423|         {
  424|             "producer": "CRT EngineState",
  425|             "produced_quantity": "active_range, sweep_event, displacement_candle, candidate memory",
  426|             "authority_layer": "WHO private lifecycle state (not WHAT)",
  427|             "consumer": "CRTEngine",
  428|             "consumer_role": "WHO",
  429|             "actual_binding": "EngineState fields",
  430|             "expected_governed_binding": "remain private opportunity state",
  431|             "status": "LEGITIMATE_PRIVATE_STATE",
  432|             "architectural_consequence": "Must not force into MarketStateVector",
  433|             "evidence": "TelemetryCollector._active_candidate; EngineState",
  434|         },
  435|         {
  436|             "producer": "CRTConfig / production JSON",
  437|             "produced_quantity": "thresholds, TTL, sessions, conf weights",
  438|             "authority_layer": "HOW",
  439|             "consumer": "CRTEngine",
  440|             "consumer_role": "WHO",
  441|             "actual_binding": "CRTConfig fields",
  442|             "expected_governed_binding": "config-first HOW",
  443|             "status": "ALIGNED",
  444|             "architectural_consequence": "Policy recalibration is HOW, not architecture replacement",
  445|             "evidence": "v2_multi_2026_04; fail-reason active geometry",
  446|         },
  447|         {
  448|             "producer": "session_windows / allowed_sessions",
  449|             "produced_quantity": "session admission",
  450|             "authority_layer": "HOW",
  451|             "consumer": "CRT soft-conf / FILTER_REJECTED",
  452|             "consumer_role": "WHO",
  453|             "actual_binding": "CRTConfig session policy",
  454|             "expected_governed_binding": "policy filter after pattern qualification",
  455|             "status": "ALIGNED",
  456|             "architectural_consequence": "Tertiary funnel residual OFF_SESSION (12/17)",
  457|             "evidence": "funnel diagnostic FILTER_REJECTED",
  458|         },
  459|         {
  460|             "producer": "HTFBuilder + reset_lg",
  461|             "produced_quantity": "HTF range lifecycle / reset",
  462|             "authority_layer": "HOW + WHO coupling",
  463|             "consumer": "CRTEngine",
  464|             "consumer_role": "WHO",
  465|             "actual_binding": "reset_to_range force",
  466|             "expected_governed_binding": "explicit lifecycle policy",
  467|             "status": "POLICY_LEAK_INTO_WHAT",
  468|             "architectural_consequence": "HTF reset dominates candidate death (3323/3433)",
  469|             "evidence": "funnel diagnostic RESET_HTF",
  470|         },
  471|         {
  472|             "producer": "EngineRunner fusion stack",
  473|             "produced_quantity": "downstream admission",
  474|             "authority_layer": "WHO",
  475|             "consumer": "trade journal",
  476|             "consumer_role": "WHO",
  477|             "actual_binding": "optional BACKTEST_ENGINE_GATE",
  478|             "expected_governed_binding": "post-CRT admission",
  479|             "status": "ALIGNED",
  480|             "architectural_consequence": "Not primary collapse surface on measured run",
  481|             "evidence": "rejected_trades=0",
  482|         },
  483|     ]
  484| 
  485|     whw = {
  486|         "_doc": "WHAT_HOW_WHO_EXECUTABLE_BOUNDARY_MAP_V1",
  487|         "generated_at_utc": STAMP,
  488|         "definitions": {
  489|             "WHAT": "Governed market mathematics and market observables",
  490|             "HOW": "Interpretation policy and behavior-selection semantics",
  491|             "WHO": "Executable consumers and decision owners",
  492|         },
  493|         "boundaries": boundaries,
  494|         "answers": {
  495|             "where_WHAT_computed": "FeaturePipeline + candle_math/derived_math/ontology; also CRT-local parallel math",
  496|             "where_WHAT_duplicated": "CRT body_ratio/wick/atr/ema paths vs pipeline FM identities",
  497|             "where_HOW_encoded": "CRTConfig + reset/TTL/session/soft-conf policy in crt_engine_v2",
  498|             "HOW_config_driven": "most thresholds via prod config merge",
  499|             "HOW_hardcoded": "some control-flow structure / VALID_TRANSITIONS graph (STRUCTURAL)",
  500|             "WHO_reads_governed_WHAT": "Backtest journal, models (when enabled), research — not CRT transitions",
  501|             "WHO_bypasses_governed_WHAT": "CRT transition guards (local math)",
  502|             "bypass_legitimate": "partial — private lifecycle state YES; market math parallel recomputation is split authority",
  503|             "candidate_lifecycle_belongs": "WHO/CRT EngineState — not MarketStateVector",
  504|             "continuous_market_state_belongs": "WHAT + interpretation layer (MSIP shadow), independent of opportunity ownership",
  505|         },
  506|     }
  507|     write("WHAT_HOW_WHO_EXECUTABLE_BOUNDARY_MAP_V1.json", whw)
  508|     write("WHAT_HOW_WHO_EXECUTABLE_BOUNDARY_MAP_V1.md", _whw_md(whw))
  509|     (ROOT / "docs/governance/WHAT_HOW_WHO_EXECUTABLE_BOUNDARY_MAP_V1.json").write_text(
  510|         json.dumps(whw, indent=2) + "\n", encoding="utf-8"
  511|     )
  512|     (ROOT / "docs/governance/WHAT_HOW_WHO_EXECUTABLE_BOUNDARY_MAP_V1.md").write_text(
  513|         _whw_md(whw), encoding="utf-8"
  514|     )
  515| 
  516|     # ── MSIP correction ──
  517|     msip_md = _msip_md()
  518|     write("MSIP_ARCHITECTURE_CORRECTION_V1.md", msip_md)
  519|     (ROOT / "docs/governance/MSIP_ARCHITECTURE_CORRECTION_V1.md").write_text(msip_md, encoding="utf-8")
  520| 
  521|     # ── Evidence freeze ──
  522|     evidence = {
  523|         "generated_at_utc": STAMP,
  524|         "task_class": "OBSERVATION_ONLY",
  525|         "policy": {
  526|             "BASELINE_HASH_PARITY_GENERAL_REQUIREMENT": "SUPERSEDED",
  527|             "HISTORICAL_BASELINE_ARTIFACTS": "PRESERVED",
  528|             "FUTURE_ACCEPTANCE_POLICY": "TASK_CLASSIFICATION_BASED",
  529|             "ref": "docs/governance/TASK_CLASSIFICATION_BEHAVIOR_POLICY.md",
  530|         },
  531|         "baseline_trace_v1": freeze,
  532|         "funnel_full_run": {
  533|             "source": "docs/governance/crt_xauusd_funnel_diagnostic-2026-07-14.json",
  534|             "run": "results/cert_xau_phase2/run_20260711_202626_XAUUSD",
  535|             "candles": 47275,
  536|             "RANGE_TO_SWEEP": 3390,
  537|             "SWEEP_TO_DISPLACEMENT": 315,
  538|             "DISPLACEMENT_TO_EXPANSION": 17,
  539|             "SWEEP_TO_EXPANSION_shadow": 43,
  540|             "UNIQUE_EXPANSION_EPISODES": 60,
  541|             "EXPANSION_TO_RETEST": 17,
  542|             "RETEST_TO_EXECUTION": 5,
  543|             "EXECUTION_TO_RESOLUTION": 1,
  544|             "TRADE_OPENED": 1,
  545|             "RESET_HTF_candidate_deaths": "3323/3433",
  546|             "expansion_ended_by": {"retest": 17, "reset": 43, "expired": 0, "eof": 0},
  547|             "expansion_dwell": {"median": 1, "max": 346},
  548|             "occupancy_note": "4605 EXPANSION candles != 60 episodes",
  549|             "downstream_rejected_trades": 0,
  550|         },
  551|         "fail_reason_diagnostic": {
  552|             "source": "docs/governance/crt_fail_reason_diagnostic-2026-07-14.json",
  553|             "evidence_class": "DIAGNOSTIC_SAMPLE_EVIDENCE",
  554|             "not": "POPULATION_RATE_EVIDENCE",
  555|             "max_process_candles": fail.get("max_process_candles"),
  556|             "on_off_parity": fail.get("on_off_action_parity"),
  557|             "top_counts": (fail.get("fail_reason_counts") or {}).get("raw_counts"),
  558|         },
  559|         "schema": {
  560|             "CANONICAL_FEATURE_DIM": 38,
  561|             "SCHEMA_HASH": SCHEMA_HASH,
  562|             "FEATURE_ORDER_HASH": FEATURE_ORDER_HASH,
  563|             "CANONICAL_FEATURES": list(CANONICAL_FEATURES),
  564|         },
  565|         "closure_surfaces_untouched": [
  566|             s for s in (closure.get("surfaces") or []) if s.get("status") == "CLOSED"
  567|         ],
  568|     }
  569|     write("EVIDENCE_PACKAGE_INDEX.json", evidence)
  570| 
  571|     # ── Options evaluation ──
  572|     options = _options_eval()
  573|     write("OPTIONS_EVALUATION_V1.json", options)
  574| 
  575|     # ── Decision ──
  576|     decision = {
  577|         "_doc": "CRT_ARCHITECTURE_ADJUDICATION_V1 — frozen decision record",
  578|         "generated_at_utc": STAMP,
  579|         "task_class": "OBSERVATION_ONLY",
  580|         "ARCHITECTURE_DECISION": "C",
  581|         "SELECTED_OPTION": "C. SEPARATE_CONTINUOUS_MARKET_STATE_OBSERVATION_FROM_CRT_OPPORTUNITY_LIFECYCLE",
  582|         "DECISION_STATUS": "DECIDED",
  583|         "REJECTED_OPTIONS": {
  584|             "A": "Insufficient as sole next phase — collapses architectural split to threshold search",
  585|             "B": "Addresses concurrency only; leaves CRT-local WHAT duplication and continuous-state gap",
  586|             "D": (
  587|                 "Unsupported by current evidence; D requires explicit CRT-boundary reopen authority "
  588|                 "(CLOSED is not permanent impossibility). Not selected."
  589|             ),
  590|         },
  591|         "OPTION_E_REQUIRED": False,
  592|         "OPTION_E_NOTE": (
  593|             "Conditional future work may add concurrent candidates (B) or HOW recalibration (A) "
  594|             "AFTER C's shadow continuous-state layer exists; that does not change primary decision C."
  595|         ),
  596|         "OPTION_D_CLARIFICATION": (
  597|             "Boundary-scoped closure means D is not currently authorized without valid reopen "
  598|             "conditions and new evidence; it is not permanently forbidden."
  599|         ),
  600|         "DECISIVE_CRITERIA": [
  601|             "Executable dual path: governed 38-vector parallel to CRT-local transition inputs (PROVEN)",
  602|             "CRT is single-candidate opportunity lifecycle, not continuous market-state observer (PROVEN)",
  603|             "Primary collapse is lifecycle/geometry/HTF ownership, not EngineRunner rejection (PROVEN)",
  604|             "Threshold tuning alone cannot fix split WHAT authority or single-candidate monopolization (STRONG)",
  605|             "D requires explicit CRT-boundary reopen authority and is unsupported by current evidence "
  606|             "(CLOSED does not make replacement permanently impossible)",
  607|         ],
  608|         "THRESHOLD_TUNING_AUTHORIZED": False,
  609|         "IMPLEMENTATION_AUTHORIZED": False,
  610|         "NEXT_PHASE_TASK_CLASS": "OBSERVATION_ONLY then EXPLORATORY_RESEARCH (shadow only)",
  611|         "NEXT_PHASE_NAME": "MSIP_SHADOW_CONTINUOUS_STATE_LAYER_DESIGN",
  612|         "NEXT_PHASE_SCOPE": (
  613|             "Design + shadow-only continuous MarketState interpretation from governed WHAT; "
  614|             "compare bar-by-bar to CRT lifecycle outcomes; no CRT cutover; no threshold optimization program"
  615|         ),
  616|         "BEHAVIOR_CHANGE_AUTHORIZED_FOR_NEXT_PHASE": False,
  617|         "OWNER_DECISIONS_REQUIRED": [
  618|             "Which CRT-local math quantities require formal parity audit before any future binding (body_ratio/ATR/EMA)",
  619|             "Whether concurrent candidates enter roadmap only after shadow MSIP comparison exists",
  620|         ],
  621|         "REQUIRED_INVARIANTS": [
  622|             "CRT CLOSED boundary (OHLCV→TRADE_OPENED) remains unreopened unless formal reopen conditions fire",
  623|             "Canonical feature code surface CLOSED remains unreopened by this decision",
  624|             "Non-transitive closure: continuous-state layer does not inherit production authority from feature CLOSED",
  625|             "OBSERVATION_ONLY work remains behavior-neutral when hooks disabled",
  626|             "Historical baselines preserved as comparison evidence",
  627|             "No economic claims from architecture decision",
  628|             "MarketStateVector must not silently become CRT transition authority without BEHAVIOR_CHANGE_AUTHORIZED plan",
  629|         ],
  630|         "GATES": {
  631|             "GATE_1_EVIDENCE_SUFFICIENCY": "PASS",
  632|             "GATE_2_EXECUTABLE_REALITY": "PASS",
  633|             "GATE_3_AUTHORITY_MAP": "PASS",
  634|             "GATE_4_WHAT_HOW_WHO_BOUNDARIES": "PASS",
  635|             "GATE_5_ALTERNATIVE_COMPARISON": "PASS",
  636|             "GATE_6_DECISION_REVERSIBILITY": "PASS",
  637|             "GATE_7_CLOSED_BOUNDARY_COMPATIBILITY": "PASS",
  638|             "GATE_8_IMPLEMENTATION_BOUNDARY": "PASS",
  639|         },
  640|         "proven_facts": [
  641|             "CRT is a 9-state opportunity lifecycle with directed VALID_TRANSITIONS + force-reset surface",
  642|             "CRT transition guards do not use the complete 38-feature vector as primary transition surface",
  643|             "CRT includes local market math (body_ratio, wick, atr, move, emas) and private state memory",
  644|             "One active candidate lifecycle is tracked (TelemetryCollector._active_candidate)",
  645|             "XAUUSD full run: 3390 RANGE→SWEEP, 315 SWEEP→DISP, 60 expansion episodes, 17 retest, 5 exec, 1 trade",
  646|             "HTF reset dominates candidate deaths (3323/3433)",
  647|             "Expansion episodes: 17 retest / 43 reset / 0 TTL expired",
  648|             "Downstream rejected_trades=0 on measured run",
  649|             "Fail-reason sample shows depth_below_min, depth_above_ceiling, move_below_atr_min active",
  650|             "Soft-conf score gate approved 17/17; 12 FILTER_REJECTED off_session",
  651|         ],
  652|         "strong_inferences": [
  653|             {
  654|                 "claim": "Single-candidate ownership suppresses overlapping opportunity observation",
  655|                 "support": "singular _active_candidate; long expansion dwell max 346; HTF deaths",
  656|                 "unproven": "how many concurrent opportunities would have been economic",
  657|             },
  658|             {
  659|                 "claim": "Current CRT mixes continuous market observation with opportunity lifecycle ownership",
  660|                 "support": "dual OHLCV path; local math in try_*; state memory ownership",
  661|                 "unproven": "optimal split surface for every quantity",
  662|             },
  663|             {
  664|                 "claim": "Threshold recalibration alone cannot resolve architectural split authority",
  665|                 "support": "even perfect thresholds leave CRT-local WHAT vs pipeline WHAT dual implementation",
  666|                 "unproven": "instrument-specific retune magnitude of throughput change",
  667|             },
  668|             {
  669|                 "claim": "Binding CRT directly to MarketStateVector would be a consumer migration",
  670|                 "support": "CRT currently does not consume 38-vector for guards",
  671|                 "unproven": "future migration cost",
  672|             },
  673|         ],
  674|         "open_questions": [
  675|             "CRT ATR/EMA/body_ratio parity vs FeaturePipeline (decision-critical only for future BIND, not for choosing C)",
  676|             "Whether concurrent candidates should be phase-2 under CRT HOW after shadow continuous state exists",
  677|             "Session policy placement: CRT HOW vs shared policy layer",
  678|         ],
  679|         "non_problems": [
  680|             "One trade / low trade count alone does not prove architecture failure",
  681|             "Historical output hash changes are not automatic failures under BEHAVIOR_CHANGE_AUTHORIZED",
  682|             "38 features need not all be consumed by every WHO",
  683|             "CRT private lifecycle state is not automatically an authority violation",
  684|             "Downstream fusion rejection is not the measured primary collapse",
  685|             "TTL non-firing (0 expired) does not alone prove TTL should be shortened without ownership redesign",
  686|         ],
  687|         "next_phase": {
  688|             "name": "MSIP_SHADOW_CONTINUOUS_STATE_LAYER_DESIGN",
  689|             "task_class": "OBSERVATION_ONLY / EXPLORATORY_RESEARCH",
  690|             "behavior_change_authorized": False,
  691|             "entry_criteria": [
  692|                 "This adjudication package frozen and accepted",
  693|                 "CRT CLOSED remains unreopened",
  694|                 "No threshold program as primary workstream",
  695|             ],
  696|             "exit_criteria": [
  697|                 "Documented MarketStateVector dimension set bound to governed WHAT where possible",
  698|                 "Shadow comparison protocol vs CRT lifecycle outcomes defined",
  699|                 "CRT private memory explicitly out of scope of vector",
  700|                 "Implementation plan classified BEHAVIOR_CHANGE_AUTHORIZED only if CRT consumer cutover proposed later",
  701|             ],
  702|             "non_goals": [
  703|                 "Threshold optimization",
  704|                 "Trade-count maximization",
  705|                 "CRT rewrite",
  706|                 "Concurrent candidates implementation",
  707|                 "Feature certification reopening",
  708|                 "Production cutover",
  709|             ],
  710|             "rollback_comparison": "Keep current CRT path as comparison authority; shadow MSIP is additive",
  711|             "future_conditional": {
  712|                 "after_shadow_msip": ["evaluate concurrent candidates (B)", "evaluate instrument HOW recalibration (A)"],
  713|                 "never_by_default": ["replace CRT SM (D) without reopen evidence"],
  714|             },
  715|         },
  716|         "accepted_risks": [
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.build_crt_architecture_adjudication_v1:_evidence_md  scripts/governance/build_crt_architecture_adjudication_v1.py:999  `def _evidence_md(e: dict) -> str:`
- scripts.governance.build_crt_architecture_adjudication_v1:_problem_md  scripts/governance/build_crt_architecture_adjudication_v1.py:1044  `def _problem_md(d: dict) -> str:`
- scripts.governance.build_crt_architecture_adjudication_v1:_next_md  scripts/governance/build_crt_architecture_adjudication_v1.py:1060  `def _next_md(d: dict) -> str:`
- scripts.governance.build_crt_architecture_adjudication_v1:sha256_file  scripts/governance/build_crt_architecture_adjudication_v1.py:22  `def sha256_file(p: Path) -> str:`
TRIVIAL (omitted, <= 4 lines): load_json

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


============================== PACKET D-0278#3/3 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0278#3/3 (tier D) - root scripts.governance.build_crt_architecture_adjudication_v1:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_json -> write -> _auth_md -> _whw_md -> _msip_md -> _options_eval -> _decision_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_crt_architecture_adjudication_v1:main  (scripts/governance/build_crt_architecture_adjudication_v1.py:47-765)  [WINDOW 687-765 of a 719-line function: names defined above line 687 are out of view - list them under Need to see, do not guess]
   47| def main() -> int:
   48|     from config_layer.state_topology import VALID_TRANSITIONS, CRTState
   49|     from features.feature_schema import CANONICAL_FEATURES, SCHEMA_HASH, FEATURE_ORDER_HASH
   50| 
   51|     vt = {
   52|         (k.name if hasattr(k, "name") else str(k)): sorted(
   53|             x.name if hasattr(x, "name") else str(x) for x in v
  ...
  687|         "next_phase": {
  688|             "name": "MSIP_SHADOW_CONTINUOUS_STATE_LAYER_DESIGN",
  689|             "task_class": "OBSERVATION_ONLY / EXPLORATORY_RESEARCH",
  690|             "behavior_change_authorized": False,
  691|             "entry_criteria": [
  692|                 "This adjudication package frozen and accepted",
  693|                 "CRT CLOSED remains unreopened",
  694|                 "No threshold program as primary workstream",
  695|             ],
  696|             "exit_criteria": [
  697|                 "Documented MarketStateVector dimension set bound to governed WHAT where possible",
  698|                 "Shadow comparison protocol vs CRT lifecycle outcomes defined",
  699|                 "CRT private memory explicitly out of scope of vector",
  700|                 "Implementation plan classified BEHAVIOR_CHANGE_AUTHORIZED only if CRT consumer cutover proposed later",
  701|             ],
  702|             "non_goals": [
  703|                 "Threshold optimization",
  704|                 "Trade-count maximization",
  705|                 "CRT rewrite",
  706|                 "Concurrent candidates implementation",
  707|                 "Feature certification reopening",
  708|                 "Production cutover",
  709|             ],
  710|             "rollback_comparison": "Keep current CRT path as comparison authority; shadow MSIP is additive",
  711|             "future_conditional": {
  712|                 "after_shadow_msip": ["evaluate concurrent candidates (B)", "evaluate instrument HOW recalibration (A)"],
  713|                 "never_by_default": ["replace CRT SM (D) without reopen evidence"],
  714|             },
  715|         },
  716|         "accepted_risks": [
  717|             "Short-term no throughput improvement (by design)",
  718|             "Shadow dual-path cost during design",
  719|             "Delayed concurrent-candidate exploration",
  720|         ],
  721|         "unresolved_risks": [
  722|             "Parity unknown between CRT-local ATR and pipeline atr",
  723|             "Fail-reason sample not population rates",
  724|             "Instrument transfer EURUSD-validated knobs on XAUUSD still open for later HOW work",
  725|         ],
  726|     }
  727|     write("ARCHITECTURE_DECISION_RECORD_V1.json", decision)
  728|     write("ARCHITECTURE_DECISION_RECORD_V1.md", _decision_md(decision, options))
  729| 
  730|     # frozen evidence summary md
  731|     write("FROZEN_EVIDENCE_SUMMARY_V1.md", _evidence_md(evidence))
  732|     write("PROBLEM_STATEMENT_V1.md", _problem_md(decision))
  733|     write("NEXT_PHASE_BOUNDARY_V1.md", _next_md(decision))
  734| 
  735|     # package manifest
  736|     files = sorted([p for p in PKG.rglob("*") if p.is_file() and p.name != "PACKAGE_MANIFEST.json"])
  737|     file_list = []
  738|     agg = hashlib.sha256()
  739|     for p in files:
  740|         rel = str(p.relative_to(PKG)).replace("\\", "/")
  741|         h = sha256_file(p)
  742|         file_list.append({"path": rel, "sha256": h, "bytes": p.stat().st_size})
  743|         agg.update(f"{h}  {rel}\n".encode())
  744|     manifest = {
  745|         "_doc": "CRT Architecture Adjudication V1 frozen package manifest",
  746|         "generated_at_utc": STAMP,
  747|         "package_path": "docs/governance/crt_architecture_adjudication_v1",
  748|         "task_class": "OBSERVATION_ONLY",
  749|         "ARCHITECTURE_DECISION": "C",
  750|         "files": file_list,
  751|         "package_aggregate_sha256_over_files": None,  # filled after write
  752|         "implementation_authorized": False,
  753|         "threshold_tuning_authorized": False,
  754|     }
  755|     # write without aggregate first then include self? exclude manifest from aggregate
  756|     man_path = PKG / "PACKAGE_MANIFEST.json"
  757|     # compute aggregate of listed files only
  758|     manifest["package_aggregate_sha256"] = agg.hexdigest()
  759|     man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
  760| 
  761|     print("ARCHITECTURE_DECISION = C")
  762|     print("PACKAGE", PKG)
  763|     print("AGGREGATE", manifest["package_aggregate_sha256"])
  764|     print("FILES", len(file_list))
  765|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.governance.build_crt_architecture_adjudication_v1:_evidence_md  scripts/governance/build_crt_architecture_adjudication_v1.py:999  `def _evidence_md(e: dict) -> str:`
- scripts.governance.build_crt_architecture_adjudication_v1:_problem_md  scripts/governance/build_crt_architecture_adjudication_v1.py:1044  `def _problem_md(d: dict) -> str:`
- scripts.governance.build_crt_architecture_adjudication_v1:_next_md  scripts/governance/build_crt_architecture_adjudication_v1.py:1060  `def _next_md(d: dict) -> str:`
- scripts.governance.build_crt_architecture_adjudication_v1:sha256_file  scripts/governance/build_crt_architecture_adjudication_v1.py:22  `def sha256_file(p: Path) -> str:`
TRIVIAL (omitted, <= 4 lines): load_json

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


============================== PACKET D-0280 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0280 (tier D) - root scripts.governance.build_fm_ownership_matrix:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_matrix -> _computation_authority -> _semantic_status -> render_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_fm_ownership_matrix:main  (scripts/governance/build_fm_ownership_matrix.py:367-400)
  367| def main() -> int:
  368|     parser = argparse.ArgumentParser(description=__doc__)
  369|     parser.add_argument(
  370|         "--check",
  371|         action="store_true",
  372|         help="exit 1 if on-disk JSON differs from freshly built matrix (ignore generated_at)",
  373|     )
  374|     args = parser.parse_args()
  375|     matrix = build_matrix()
  376| 
  377|     if args.check:
  378|         if not _OUT_JSON.is_file():
  379|             print(f"MISSING {_OUT_JSON}", file=sys.stderr)
  380|             return 1
  381|         on_disk = json.loads(_OUT_JSON.read_text(encoding="utf-8"))
  382|         a = {**on_disk, "generated_at_utc": None}
  383|         b = {**matrix, "generated_at_utc": None}
  384|         if a != b:
  385|             print("DRIFT: fm_ownership_consumer_matrix.json is stale; regenerate.", file=sys.stderr)
  386|             return 1
  387|         print("OK: fm_ownership_consumer_matrix.json matches builder")
  388|         return 0
  389| 
  390|     _OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  391|     _OUT_JSON.write_text(json.dumps(matrix, indent=2) + "\n", encoding="utf-8")
  392|     _OUT_MD.write_text(render_md(matrix), encoding="utf-8")
  393|     print(f"Wrote {_OUT_JSON.relative_to(ROOT)}")
  394|     print(f"Wrote {_OUT_MD.relative_to(ROOT)}")
  395|     print(
  396|         f"features={matrix['summary']['feature_count']} "
  397|         f"bound={matrix['summary']['resolve_fm_bound_count']} "
  398|         f"parity={matrix['summary']['parity_floor_count']}"
  399|     )
  400|     return 0

### scripts.governance.build_fm_ownership_matrix:build_matrix  (scripts/governance/build_fm_ownership_matrix.py:233-305)
  233| def build_matrix() -> dict:
  234|     ont = load_ontology()
  235|     features: list[dict] = []
  236|     for section in _SECTIONS:
  237|         block = ont.get(section) or {}
  238|         if not isinstance(block, dict):
  239|             raise TypeError(f"{section} must be mapping")
  240|         for name, spec in block.items():
  241|             if not isinstance(spec, dict):
  242|                 raise TypeError(f"{section}.{name} must be mapping")
  243|             if "id" not in spec:
  244|                 raise KeyError(f"{section}.{name}: missing id")
  245|             if "lifecycle" not in spec:
  246|                 raise KeyError(f"{section}.{name}: missing lifecycle")
  247|             fid = spec["id"]
  248|             lineage = spec.get("lineage") or {}
  249|             tests = list(_PARITY_TESTS.get(name, []))
  250|             # drop missing files from report but keep declared intent
  251|             tests_exist = [t for t in tests if (ROOT / t).is_file()]
  252|             features.append(
  253|                 {
  254|                     "fm_id": fid,
  255|                     "name": name,
  256|                     "section": section,
  257|                     "lifecycle": spec["lifecycle"],
  258|                     "computation_class": spec.get("computation_class")
  259|                     or (
  260|                         "scalar"
  261|                         if section in ("primitives", "derived_metrics", "feature_compositions")
  262|                         else None
  263|                     ),
  264|                     "computation_authority": _computation_authority(section, spec),
  265|                     "impl": spec.get("impl"),
  266|                     "produced_by": lineage.get("produced_by"),
  267|                     "consumed_by_declared": lineage.get("consumed_by"),
  268|                     "vector_key": lineage.get("vector_key"),
  269|                     "vector_index": lineage.get("vector_index"),
  270|                     "resolve_fm_bindings": list(_RESOLVE_BINDINGS.get(fid, [])),
  271|                     "parity_tests": tests_exist,
  272|                     "semantic_status": _semantic_status(name, tests_exist),
  273|                     # Permanent invariant: feature-layer parity never grants G001 authority.
  274|                     "economic_authority": "NONE",
  275|                     "g001_status": "NOT_APPLICABLE_AT_FEATURE_LAYER",
  276|                 }
  277|             )
  278| 
  279|     features.sort(key=lambda r: r["fm_id"] or r["name"])
  280|     return {
  281|         "schema_version": 1,
  282|         "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  283|         "purpose": (
  284|             "Permanent FM ownership / consumer matrix. Semantic correctness (parity, "
  285|             "resolve_fm) is tracked per FM. Economic/G001 authority is NEVER derived "
  286|             "from this matrix — see g001_consumer_attribution.json."
  287|         ),
  288|         "invariants": [
  289|             "economic_authority is always NONE at the feature layer",
  290|             "parity_tests prove formula/PIT semantics, not expectancy",
  291|             "resolve_fm_bindings list bind phases only; series FMs stay pipeline-owned",
  292|         ],
  293|         "summary": {
  294|             "feature_count": len(features),
  295|             "resolve_fm_bound_count": sum(
  296|                 1 for f in features if f["resolve_fm_bindings"]
  297|             ),
  298|             "parity_floor_count": sum(1 for f in features if f["parity_tests"]),
  299|             "no_parity_floor_count": sum(
  300|                 1 for f in features if not f["parity_tests"]
  301|             ),
  302|         },
  303|         "consumers": _CONSUMERS,
  304|         "features": features,
  305|     }

### scripts.governance.build_fm_ownership_matrix:_computation_authority  (scripts/governance/build_fm_ownership_matrix.py:173-186)
  173| def _computation_authority(section: str, spec: dict) -> str:
  174|     if section == "primitives":
  175|         return "FORMULA_REGISTRY"
  176|     if section == "derived_metrics":
  177|         return "FORMULA_REGISTRY"
  178|     if section == "feature_compositions":
  179|         return "COMPOSITION"
  180|     if section == "rolling_indicators":
  181|         return "PIPELINE"
  182|     if section == "temporal_context":
  183|         return "CALENDAR"
  184|     if section == "structural_states":
  185|         return "STRUCTURAL_PIPELINE"
  186|     return "UNKNOWN"

### scripts.governance.build_fm_ownership_matrix:_semantic_status  (scripts/governance/build_fm_ownership_matrix.py:189-230)
  189| def _semantic_status(name: str, tests: list[str]) -> str:
  190|     if not tests:
  191|         return "NO_PARITY_FLOOR"
  192|     if name in (
  193|         "break_of_structure",
  194|         "liquidity_sweep",
  195|         "double_sweep",
  196|         "retest_flag",
  197|     ):
  198|         return "PARITY_PLUS_ORACLE_SCENARIO"
  199|     if name in ("swing_high", "swing_low", "last_swing_high_price", "last_swing_low_price"):
  200|         return "ORACLE_PARITY"
  201|     if name.startswith("macd") or name in (
  202|         "atr",
  203|         "rsi_14",
  204|         "true_range",
  205|         "ema_fast",
  206|         "ema_slow",
  207|         "volume_ratio",
  208|         "volume_spike",
  209|         "volatility_regime",
  210|     ):
  211|         return "SERIES_PARITY"
  212|     if name in ("hour_of_day", "session"):
  213|         return "TEMPORAL_PARITY"
  214|     if name in (
  215|         "body_size",
  216|         "candle_range",
  217|         "body_ratio",
  218|         "disp_strength",
  219|         "retest_depth",
  220|         "ema_spread",
  221|         "momentum_score",
  222|         "volatility_ratio",
  223|         "displacement_retrace",
  224|         "displacement_atr_ratio",
  225|         "disp_strength_atr_rescale",
  226|         "liquidity_distance",
  227|         "liquidity_pressure_score",
  228|     ):
  229|         return "SCALAR_PARITY"
  230|     return "PARITY_FLOOR_PRESENT"

### scripts.governance.build_fm_ownership_matrix:render_md  (scripts/governance/build_fm_ownership_matrix.py:308-364)
  308| def render_md(matrix: dict) -> str:
  309|     lines = [
  310|         "# FM Ownership / Consumer Matrix",
  311|         "",
  312|         f"> Generated: `{matrix['generated_at_utc']}` · schema v{matrix['schema_version']}",
  313|         ">",
  314|         f"> **Source script:** `scripts/governance/build_fm_ownership_matrix.py`",
  315|         ">",
  316|         "> **Invariant:** feature-layer `economic_authority` is always `NONE`.",
  317|         "> G001 contribution is tracked only in "
  318|         "[`g001_consumer_attribution.md`](g001_consumer_attribution.md).",
  319|         "",
  320|         "## Summary",
  321|         "",
  322|         f"- Features: **{matrix['summary']['feature_count']}**",
  323|         f"- resolve_fm bound: **{matrix['summary']['resolve_fm_bound_count']}**",
  324|         f"- With parity floor: **{matrix['summary']['parity_floor_count']}**",
  325|         f"- Without parity floor: **{matrix['summary']['no_parity_floor_count']}**",
  326|         "",
  327|         "## Consumers (runtime modules)",
  328|         "",
  329|         "| Consumer | Path | Role | Bound FMs |",
  330|         "|---|---|---|---|",
  331|     ]
  332|     for cid, c in matrix["consumers"].items():
  333|         fms = ", ".join(c.get("fm_ids") or []) or "—"
  334|         lines.append(
  335|             f"| `{cid}` | `{c['path']}` | {c['role']} | {fms} |"
  336|         )
  337|     lines += [
  338|         "",
  339|         "## Features",
  340|         "",
  341|         "| FM | Name | Section | Authority | resolve_fm | Semantic | Economic | Tests |",
  342|         "|---|---|---|---|---|---|---|---|",
  343|     ]
  344|     for f in matrix["features"]:
  345|         binds = ",".join(f["resolve_fm_bindings"]) if f["resolve_fm_bindings"] else "—"
  346|         tests = ";".join(Path(t).name for t in f["parity_tests"][:2]) or "—"
  347|         if len(f["parity_tests"]) > 2:
  348|             tests += ";…"
  349|         lines.append(
  350|             f"| {f['fm_id']} | `{f['name']}` | {f['section']} | "
  351|             f"{f['computation_authority']} | {binds} | {f['semantic_status']} | "
  352|             f"{f['economic_authority']} | {tests} |"
  353|         )
  354|     lines += [
  355|         "",
  356|         "## How to regenerate",
  357|         "",
  358|         "```bash",
  359|         "python scripts/governance/build_fm_ownership_matrix.py",
  360|         "python scripts/governance/build_fm_ownership_matrix.py --check",
  361|         "```",
  362|         "",
  363|     ]
  364|     return "\n".join(lines)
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


============================== PACKET D-0281 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0281 (tier D) - root scripts.governance.build_g001_consumer_attribution:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build -> render_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.governance.build_g001_consumer_attribution:main  (scripts/governance/build_g001_consumer_attribution.py:374-403)
  374| def main() -> int:
  375|     parser = argparse.ArgumentParser(description=__doc__)
  376|     parser.add_argument("--check", action="store_true")
  377|     args = parser.parse_args()
  378|     doc = build()
  379| 
  380|     if args.check:
  381|         if not _OUT_JSON.is_file():
  382|             print(f"MISSING {_OUT_JSON}", file=sys.stderr)
  383|             return 1
  384|         on_disk = json.loads(_OUT_JSON.read_text(encoding="utf-8"))
  385|         a = {**on_disk, "generated_at_utc": None}
  386|         b = {**doc, "generated_at_utc": None}
  387|         if a != b:
  388|             print("DRIFT: g001_consumer_attribution.json is stale; regenerate.", file=sys.stderr)
  389|             return 1
  390|         print("OK: g001_consumer_attribution.json matches builder")
  391|         return 0
  392| 
  393|     _OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  394|     _OUT_JSON.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
  395|     _OUT_MD.write_text(render_md(doc), encoding="utf-8")
  396|     print(f"Wrote {_OUT_JSON.relative_to(ROOT)}")
  397|     print(f"Wrote {_OUT_MD.relative_to(ROOT)}")
  398|     print(
  399|         f"consumers={doc['summary']['consumer_count']} "
  400|         f"ladder_gt0={doc['summary']['ladder_gt0_count']} "
  401|         f"econ_positive={doc['summary']['economic_positive_delta_count']}"
  402|     )
  403|     return 0

### scripts.governance.build_g001_consumer_attribution:build  (scripts/governance/build_g001_consumer_attribution.py:251-298)
  251| def build() -> dict:
  252|     for c in _CONSUMERS:
  253|         if c["new_authority_from_parity"] is not False:
  254|             raise AssertionError(
  255|                 f"{c['consumer_id']}: new_authority_from_parity must be False "
  256|                 "(parity never grants authority)"
  257|             )
  258|         if str(c["authority_ladder_level"]) not in _LADDER:
  259|             raise AssertionError(f"{c['consumer_id']}: bad ladder level")
  260|         # Guard: no consumer may claim ladder >= 2 without economic MEASURED positive
  261|         if c["authority_ladder_level"] >= 2:
  262|             if "MEASURED_POSITIVE" not in c["economic_status"]:
  263|                 raise AssertionError(
  264|                     f"{c['consumer_id']}: ladder>1 requires MEASURED_POSITIVE economic_status"
  265|                 )
  266| 
  267|     return {
  268|         "schema_version": 1,
  269|         "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  270|         "purpose": (
  271|             "Distinguish semantic correctness (FM parity / resolve_fm / audits) from "
  272|             "economic contribution (Î”G001). Authority ladder is explicit and non-automatic."
  273|         ),
  274|         "goal_id": "G001",
  275|         "goal_doc": "docs/architecture/goal.md",
  276|         "authority_ladder": _LADDER,
  277|         "invariants": [
  278|             "new_authority_from_parity is always false",
  279|             "ladder level >= 2 requires economic_status MEASURED_POSITIVE (none today)",
  280|             "incumbent production_influence_allowed does not imply new authority earned",
  281|             "feature-layer parity is tracked in fm_ownership_consumer_matrix.json only",
  282|         ],
  283|         "summary": {
  284|             "consumer_count": len(_CONSUMERS),
  285|             "ladder_gt0_count": sum(
  286|                 1 for c in _CONSUMERS if c["authority_ladder_level"] > 0
  287|             ),
  288|             "semantic_validated_count": sum(
  289|                 1 for c in _CONSUMERS if c["semantic_status"] == "VALIDATED"
  290|             ),
  291|             "economic_positive_delta_count": sum(
  292|                 1
  293|                 for c in _CONSUMERS
  294|                 if "MEASURED_POSITIVE" in c["economic_status"]
  295|             ),
  296|         },
  297|         "consumers": _CONSUMERS,
  298|     }

### scripts.governance.build_g001_consumer_attribution:render_md  (scripts/governance/build_g001_consumer_attribution.py:301-371)
  301| def render_md(doc: dict) -> str:
  302|     lines = [
  303|         "# G001 Consumer Attribution",
  304|         "",
  305|         f"> Generated: `{doc['generated_at_utc']}` Â· schema v{doc['schema_version']}",
  306|         ">",
  307|         f"> Goal: **{doc['goal_id']}** Â· see [`goal.md`](../architecture/goal.md)",
  308|         ">",
  309|         "> **This ledger separates semantic correctness from economic contribution.**",
  310|         "> Passing FM parity / resolve_fm / oracle tests does **not** move G001 and does",
  311|         "> **not** grant production authority (CLAUDE.md Â§6.5 Authority Ladder).",
  312|         "",
  313|         "## Authority ladder",
  314|         "",
  315|     ]
  316|     for k in sorted(doc["authority_ladder"].keys(), key=int):
  317|         lines.append(f"- **Level {k}** â€” `{doc['authority_ladder'][k]}`")
  318|     lines += [
  319|         "",
  320|         "## Summary",
  321|         "",
  322|         f"- Consumers: **{doc['summary']['consumer_count']}**",
  323|         f"- Semantic VALIDATED: **{doc['summary']['semantic_validated_count']}**",
  324|         f"- Ladder > 0: **{doc['summary']['ladder_gt0_count']}**",
  325|         f"- Economic MEASURED_POSITIVE Î”G001: **{doc['summary']['economic_positive_delta_count']}**",
  326|         "",
  327|         "## Consumers",
  328|         "",
  329|         "| Consumer | Semantic | Economic | Ladder | Prod influence | New auth from parity |",
  330|         "|---|---|---|---|---|---|",
  331|     ]
  332|     for c in doc["consumers"]:
  333|         lines.append(
  334|             f"| `{c['consumer_id']}` | {c['semantic_status']} | {c['economic_status']} | "
  335|             f"{c['authority_ladder_level']} | {c['production_influence_allowed']} | "
  336|             f"{c['new_authority_from_parity']} |"
  337|         )
  338|     lines += [
  339|         "",
  340|         "### Detail",
  341|         "",
  342|     ]
  343|     for c in doc["consumers"]:
  344|         lines += [
  345|             f"#### `{c['consumer_id']}`",
  346|             "",
  347|             f"- **Path:** `{c['path']}`",
  348|             f"- **Description:** {c['description']}",
  349|             f"- **Signals:** {', '.join(c['features_or_signals'])}",
  350|             f"- **Semantic evidence:** {', '.join(c['semantic_evidence']) or 'â€”'}",
  351|             f"- **Economic evidence:** {', '.join(c['economic_evidence']) or 'â€”'}",
  352|             f"- **Notes:** {c['economic_notes']}",
  353|             f"- **Scope:** `{c['production_influence_scope']}`",
  354|             "",
  355|         ]
  356|     lines += [
  357|         "## How to update",
  358|         "",
  359|         "1. Run a pre-registered consumer A/B (shadow) with `goal_report` / Î”G001 metrics.",
  360|         "2. Edit `_CONSUMERS` in `scripts/governance/build_g001_consumer_attribution.py`.",
  361|         "3. Set `economic_status` / evidence / ladder only from measured results.",
  362|         "4. Regenerate: `python scripts/governance/build_g001_consumer_attribution.py`",
  363|         "5. Never set `new_authority_from_parity=true`.",
  364|         "",
  365|         "## Related",
  366|         "",
  367|         "- Feature ownership: [`fm_ownership_consumer_matrix.md`](fm_ownership_consumer_matrix.md)",
  368|         "- Goal layer topic: [`docs/topics/goal-layer.md`](../topics/goal-layer.md)",
  369|         "",
  370|     ]
  371|     return "\n".join(lines)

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

